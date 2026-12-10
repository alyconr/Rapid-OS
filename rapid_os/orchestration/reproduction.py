"""Bugfix (H-67): the reproduction test must fail where the bug lives, not only pass where the fix is.

When the fix task of a bugfix run is closed, Rapid OS builds a temporary git worktree with the tree of the run's
baseline (`start_head`) plus the test files the run added or changed, runs the project's test command there and
requires it to fail; on the current tree it must pass (the usual `task done` check). The result is its own
evidence (`reproduction_holds`). A test that passes on the baseline does not reproduce the bug: the task stays open.
The temporary worktree is always removed."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from typing import Sequence

from rapid_os.domain.execution import TaskContract
from rapid_os.orchestration.check import (
    parse_failed_test_files,
    parse_test_summary,
    run_test_command,
    sum_summaries,
)
from rapid_os.orchestration.git import run_git
from rapid_os.orchestration.session import Session, observed_changes
from rapid_os.orchestration.workspace import DEPENDENCY_DIRS, LOCAL_FILES, REPRODUCTION_WORKTREE_PREFIX
from rapid_os.core.i18n import N_, tr

REPRODUCTION_LABEL = "reproduction_holds"
REPRODUCTION_CODE = "RAPID1439"

# `DEPENDENCY_DIRS` (linked, never copied) and `LOCAL_FILES` (copied) are the ones the run's worktree uses.

_TEST_DIRS = {"test", "tests", "__tests__", "spec", "specs", "testing", "e2e", "integration_tests", "test_integration"}
_TEST_SUFFIX = re.compile(r"[_.-](test|tests|spec|specs)\.[A-Za-z0-9]+$", re.IGNORECASE)
_TEST_CAMEL = re.compile(r"[a-z0-9](Test|Tests|Spec|IT)\.[A-Za-z0-9]+$")


def is_test_path(path: str) -> bool:
    """A test file by its path: under a test directory, or named like one (`test_x.py`, `x.test.ts`, `XTest.java`)."""
    parts = path.replace("\\", "/").split("/")
    name = parts[-1]
    if any(part.lower() in _TEST_DIRS for part in parts[:-1]):
        return True
    lower = name.lower()
    return (
        lower.startswith("test_")
        or lower.startswith("test.")
        or lower in ("conftest.py", "tests.py", "test.py")
        or bool(_TEST_SUFFIX.search(name))
        or bool(_TEST_CAMEL.search(name))
    )


def reproduction_task_id(tasks: Sequence[TaskContract]) -> str | None:
    """The task that writes the red test: the first one that says it reproduces, else the first task (older specs)."""
    for task in tasks:
        if "reproduc" in task.description.casefold():
            return task.id
    return tasks[0].id if tasks else None


def fix_task_id(tasks: Sequence[TaskContract]) -> str | None:
    """The task that corrects the cause: the one right after the reproduction task."""
    repro = reproduction_task_id(tasks)
    ids = [task.id for task in tasks]
    if repro is None or ids.index(repro) + 1 >= len(ids):
        return None
    return ids[ids.index(repro) + 1]


@dataclass
class ReproductionOutcome:
    # holds: on the baseline tree the run's tests make more tests fail than fail without them (and, when the runner
    # names them, one of the failing tests is the run's); not_reproduced: they do not, only other tests fail, or no
    # test changed; inconclusive: an output without a test summary to count; unavailable: there is no baseline tree
    # to build (no commit at start). The exit code alone never proves a reproduction.
    status: str
    message: str
    test_files: list[str] = field(default_factory=list)
    exit_code: int | None = None
    counts: dict[str, int] | None = None
    log_path: Path | None = None
    baseline_failed: int | None = None
    failed_tests: list[str] = field(default_factory=list)


def _same_test_file(named: str, test_file: str) -> bool:
    """A failed test the runner names (`tests/test_x.py`, `tests/test_x` for unittest) is in a file of the run.

    Paths may be relative to another directory than the repository root: one must end with the other."""
    def stem(path: str) -> str:
        path = path.replace("\\", "/").strip("/")
        name = path.rsplit("/", 1)[-1]
        return path[: len(path) - len(name)] + (name.split(".", 1)[0] if "." in name else name)

    a, b = stem(named), stem(test_file)
    return a == b or a.endswith("/" + b) or b.endswith("/" + a)


def baseline_failed_count(evidence) -> int | None:
    """Failed tests of the run's own baseline (`gate.baseline`, taken at start on the tree without the run's tests),
    when that evidence counted them; None otherwise."""
    for ev in reversed(list(evidence)):
        payload = ev.payload or {}
        if "gate.baseline" in ev.gate_ids and "failed" in payload and payload.get("counted"):
            return int(payload["failed"])
    return None


def _run_tests(test_command: Sequence[str], cwd: Path, timeout: float) -> tuple[str, int, dict[str, int] | None, list[str]]:
    """Run `test_command` as `rapid check --gate gate.tests` does (same argv, no shell, a combined command one
    component at a time): `(output, exit_code, counts, uncounted)`.

    `counts` adds up every runner's summary; it is None when there is nothing to count, and also when a component
    of a combined command printed no summary (`uncounted` names it): that part did not get to run its tests, so a
    total without it would say "0 fallidos" about tests that never ran."""
    try:
        output, exit_code, components = run_test_command(test_command, cwd, timeout)
    except FileNotFoundError:
        return f"Command not found: {test_command[0]}\n", 127, None, []
    except subprocess.TimeoutExpired:
        return f"Timed out after {timeout}s\n", 124, None, []
    if components is None:
        return output, exit_code, parse_test_summary(output), []
    uncounted = [str(item["command"]) for item in components if not item["counted"]]
    if uncounted:
        return output, exit_code, None, uncounted
    return output, exit_code, sum_summaries(components), []


def _uncounted_detail(uncounted: Sequence[str], *, translate: bool = False) -> str:
    """English for the persisted strength payload; `translate` for a message that is only shown."""
    if not uncounted:
        return ""
    t = tr if translate else (lambda text: text)
    commands = ", ".join(f"`{command}`" for command in uncounted)
    return (
        t(N_(" ({commands} gave no test summary: that part of the command did not get to run its tests)"))
        if len(uncounted) == 1
        else t(N_(" ({commands} gave no test summaries: that part of the command did not get to run its tests)"))
    ).format(commands=commands)


def _log(project_rapid_dir: Path, run_id: str, name: str, output: str) -> Path:
    checks_dir = Path(project_rapid_dir) / "scratch" / "checks" / run_id
    checks_dir.mkdir(parents=True, exist_ok=True)
    log_path = checks_dir / f"{name}-{len(list(checks_dir.glob(name + '-*.log'))) + 1}.log"
    log_path.write_text(output, encoding="utf-8")
    return log_path


def _link_dir(target: Path, link: Path) -> bool:
    try:
        link.parent.mkdir(parents=True, exist_ok=True)
        if os.name == "nt":
            import _winapi

            _winapi.CreateJunction(str(target), str(link))
        else:
            os.symlink(target, link, target_is_directory=True)
        return True
    except (OSError, AttributeError):
        return False


def _unlink_dir(link: Path) -> None:
    """Remove a junction or symlink without touching what it points to."""
    try:
        if os.name == "nt":
            os.rmdir(link)  # a junction: removes the link only
        else:
            os.unlink(link)
    except OSError:
        pass


def _prepare_local_environment(toplevel: Path, cwd: Path, baseline: Path) -> list[Path]:
    """Link dependency directories and copy ignored local files of `cwd` and its subdirectories into the baseline.

    Returns the links created, which must be removed before the worktree is."""
    links: list[Path] = []
    sources = [cwd]
    try:
        sources += sorted(
            d for d in cwd.iterdir()
            if d.is_dir() and not d.is_symlink() and d.name not in DEPENDENCY_DIRS and d.name not in (".git", ".rapid-os")
        )
    except OSError:
        pass
    for source in sources:
        try:
            mirror = baseline / source.relative_to(toplevel)
        except ValueError:
            continue
        if not mirror.is_dir():
            continue
        for name in DEPENDENCY_DIRS:
            if (source / name).is_dir() and not (mirror / name).exists() and _link_dir(source / name, mirror / name):
                links.append(mirror / name)
        for name in LOCAL_FILES:
            if (source / name).is_file() and not (mirror / name).exists():
                try:
                    shutil.copy2(source / name, mirror / name)
                except OSError:
                    pass
    return links


def check_reproduction(
    project_rapid_dir: Path,
    run_id: str,
    session: Session,
    test_command: Sequence[str],
    *,
    cwd: Path,
    timeout: float = 600,
    baseline_failed: int | None = None,
) -> ReproductionOutcome:
    """Run `test_command` on the baseline tree plus the run's new or changed tests: they must make tests fail there.

    `baseline_failed` is the failed count of the run's own baseline (`baseline_failed_count`); without it the
    baseline tree is also run without the run's tests to get it."""
    if not session.start_head:
        return ReproductionOutcome(
            "unavailable",
            tr("The run started without a commit, so there is no baseline tree to check that the reproduction test fails; the check was not made."),
        )
    cwd = Path(cwd).resolve()
    try:
        toplevel = git_toplevel(cwd)
    except BaselineUnavailable as exc:
        return ReproductionOutcome("unavailable", str(exc))

    changed = observed_changes(cwd, session.start_head, session.start_untracked or (), session.start_modified or ())
    test_files = [path for path in changed if is_test_path(path)]
    if not test_files:
        return ReproductionOutcome(
            "not_reproduced",
            tr("{REPRODUCTION_CODE} The run added or changed no test file: there is no reproduction test to check against the baseline. Write the test that reproduces the bug (it must run the root_cause code) and record it with `rapid check --expect fail`.").format(REPRODUCTION_CODE=REPRODUCTION_CODE),
        )

    try:
        with baseline_tree(toplevel, cwd, session.start_head) as (baseline, run_cwd):
            return _reproduce(project_rapid_dir, run_id, session, test_command, test_files, toplevel, baseline,
                              run_cwd, timeout, baseline_failed)
    except BaselineUnavailable as exc:
        return ReproductionOutcome("unavailable", str(exc), test_files)


def _reproduce(project_rapid_dir, run_id, session, test_command, test_files, toplevel, baseline, run_cwd, timeout,
               baseline_failed) -> ReproductionOutcome:
    short = session.start_head[:10]
    files = ", ".join(test_files)

    if baseline_failed is None:
        # The run's baseline evidence has no count: count the baseline tree without the run's tests.
        base_output, _, base_counts, base_uncounted = _run_tests(test_command, run_cwd, timeout)
        base_log = _log(project_rapid_dir, run_id, "reproduction-baseline", base_output)
        if base_counts is None:
            return ReproductionOutcome(
                "inconclusive",
                tr("{REPRODUCTION_CODE} On the baseline tree ({short}) and without the run's tests, the test command gave no test summary to count{value}, so there is nothing to compare with: it is not known whether the reproduction test fails there. The fix task is not closed. Check the log: {base_log}").format(REPRODUCTION_CODE=REPRODUCTION_CODE, short=short, value=_uncounted_detail(base_uncounted, translate=True), base_log=base_log),
                test_files, None, None, base_log,
            )
        baseline_failed = base_counts["failed"]

    copy_run_tests(toplevel, baseline, test_files)
    output, exit_code, counts, uncounted = _run_tests(test_command, run_cwd, timeout)
    log_path = _log(project_rapid_dir, run_id, "reproduction", output)
    if counts is None:
        return ReproductionOutcome(
            "inconclusive",
            tr("{REPRODUCTION_CODE} On the baseline tree ({short}) with {files}, the test command exited with code {exit_code} without a test summary to count{value}: it is not known whether the reproduction test failed or the tests did not get to run (dependencies, services or a build step missing there), so the fix task is not closed. Check the log: {log_path}").format(REPRODUCTION_CODE=REPRODUCTION_CODE, short=short, files=files, exit_code=exit_code, value=_uncounted_detail(uncounted, translate=True), log_path=log_path),
            test_files, exit_code, counts, log_path, baseline_failed,
        )
    failed_tests = parse_failed_test_files(output)
    ours = [name for name in failed_tests if any(_same_test_file(name, f) for f in test_files)]
    if counts["failed"] <= baseline_failed:
        return ReproductionOutcome(
            "not_reproduced",
            tr("{REPRODUCTION_CODE} On the baseline tree ({short}) the run's tests ({files}) make no more tests fail: {failed} failed with them and {baseline_failed} without them. The test does not reproduce the bug, so the fix task is not closed. It must run the root_cause code (if the cause is in an adapter, in infrastructure or in the database, with an integration test and the services up, not with doubles of the faulty component) and fail without the fix. Log: {log_path}").format(REPRODUCTION_CODE=REPRODUCTION_CODE, short=short, files=files, failed=counts['failed'], baseline_failed=baseline_failed, log_path=log_path),
            test_files, exit_code, counts, log_path, baseline_failed, failed_tests,
        )
    if failed_tests and not ours:
        return ReproductionOutcome(
            "not_reproduced",
            tr("{REPRODUCTION_CODE} On the baseline tree ({short}) other tests fail on the baseline, not the reproduction one: {failed_tests_list} (the run's tests are {files}). The fix task is not closed. Log: {log_path}").format(REPRODUCTION_CODE=REPRODUCTION_CODE, short=short, failed_tests_list=', '.join(failed_tests), files=files, log_path=log_path),
            test_files, exit_code, counts, log_path, baseline_failed, failed_tests,
        )
    return ReproductionOutcome(
        "holds",
        tr("The reproduction test fails on the baseline tree ({short}): {failed} failed with the run's tests ({files}) against {baseline_failed} without them").format(short=short, failed=counts['failed'], files=files, baseline_failed=baseline_failed)
        + (f" ({', '.join(ours)})" if ours else "")
        + tr(", and it passes on the current one."),
        test_files, exit_code, counts, log_path, baseline_failed, failed_tests,
    )


class BaselineUnavailable(Exception):
    """The tree the run started from cannot be built (no repository root, `git worktree add` failed)."""


def git_toplevel(cwd: Path) -> Path:
    top = run_git(cwd, "rev-parse", "--show-toplevel")
    if top.returncode != 0:
        raise BaselineUnavailable(f"git could not give the root of the repository: {top.stderr.strip()}")
    return Path(top.stdout.strip()).resolve()


@contextmanager
def baseline_tree(toplevel: Path, cwd: Path, start_head: str):
    """A temporary worktree of `start_head` with the local environment of `cwd` (dependency directories linked,
    ignored local files copied): yields `(baseline_root, run_cwd)`, where `run_cwd` mirrors `cwd`. Always removed.

    Raises BaselineUnavailable when the worktree cannot be created."""
    temp_root = Path(tempfile.mkdtemp(prefix=REPRODUCTION_WORKTREE_PREFIX))
    baseline = temp_root / "baseline"
    links: list[Path] = []
    added = False
    try:
        proc = run_git(toplevel, "-c", "core.longpaths=true", "worktree", "add", "--detach", str(baseline), start_head)
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout).strip().splitlines()
            raise BaselineUnavailable(
                f"The baseline worktree could not be created: {detail[-1] if detail else 'unknown error'}"
            )
        added = True
        links = _prepare_local_environment(toplevel, cwd, baseline)
        try:
            run_cwd = baseline / cwd.relative_to(toplevel)
        except ValueError:
            run_cwd = baseline
        yield baseline, run_cwd
    finally:
        for link in links:
            _unlink_dir(link)
        if added:
            run_git(toplevel, "worktree", "remove", "--force", str(baseline))
        shutil.rmtree(temp_root, ignore_errors=True)
        run_git(toplevel, "worktree", "prune")


def copy_run_tests(toplevel: Path, baseline: Path, test_files: Sequence[str]) -> None:
    """Put the run's version of each test file in the baseline tree; a test file the run deleted is removed."""
    for path in test_files:
        source, target = toplevel / path, baseline / path
        if source.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
        elif target.exists():
            target.unlink()  # the run deleted it: the baseline run must not have it either


def reproduction_evidence_input(run_id: str, task_id: str, state_revision: int, outcome: ReproductionOutcome, project_root: Path) -> dict[str, object]:
    """The `reproduction_holds` evidence of the fix task (a command_result that passed)."""
    try:
        log = outcome.log_path.relative_to(project_root).as_posix() if outcome.log_path else None
    except ValueError:
        log = None
    summary = (
        f"Reproduction holds: on the baseline tree the run's tests make {(outcome.counts or {}).get('failed', 0)} "
        f"tests fail against {outcome.baseline_failed or 0} without them, and they pass on the current tree"
    )
    return {
        "kind": "command_result",
        "producer": "rapid:check",
        "summary": summary,
        "state_revision": state_revision,
        "task_ids": [task_id],
        "gate_ids": [],
        "capability_ids": ["shell.execute"],
        "payload": {"label": REPRODUCTION_LABEL, "exit_code": 0},
        "artifacts": [log] if log else [],
    }


MAX_CAUSE_DIFF_LINES = 60
NOT_AT_CAUSE_WARNING = N_("the fix does not touch the declared cause")


def _diff_numstat(cwd: Path, start_head: str) -> dict[str, tuple[int, int]]:
    proc = run_git(cwd, "diff", "--numstat", start_head)
    stats: dict[str, tuple[int, int]] = {}
    if proc.returncode != 0:
        return stats
    for line in proc.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) == 3:
            added = int(parts[0]) if parts[0].isdigit() else 0
            removed = int(parts[1]) if parts[1].isdigit() else 0
            stats[parts[2].replace("\\", "/")] = (added, removed)
    return stats


def bugfix_handover(project_rapid_dir: Path, cause, evidence, *, cwd: Path, session: Session | None) -> dict[str, object]:
    """What the person needs to approve a bugfix: the declared cause, the diff lines that change it, the other
    production changes (additional defenses, listed apart) and the `reproduction_holds` evidence.

    `touches_root_cause` is False when the diff does not change the root_cause file: `warning` says so."""
    holds = [ev.id for ev in evidence if (ev.payload or {}).get("label") == REPRODUCTION_LABEL]
    accepted = accepted_reproductions(evidence)
    handover: dict[str, object] = {
        "root_cause": {**cause.to_dict(), "location": cause.location},
        "reproduction_holds": holds[-1] if holds else None,
        "reproduction_accepted": accepted[-1] if accepted else None,
        "fix_at_cause": [],
        "additional_defenses": [],
        "touches_root_cause": False,
    }
    start_head = session.start_head if session is not None else None
    if not start_head:
        handover["warning"] = tr("without a starting commit the run's diff cannot be read")
        return handover
    cwd = Path(cwd)
    top = run_git(cwd, "rev-parse", "--show-toplevel")
    toplevel = Path(top.stdout.strip()).resolve() if top.returncode == 0 else cwd.resolve()
    try:
        prefix = Path(cwd).resolve().relative_to(toplevel).as_posix()
    except ValueError:
        prefix = "."
    cause_path = cause.file if prefix in ("", ".") else f"{prefix}/{cause.file}"

    diff = run_git(toplevel, "diff", "--unified=0", start_head, "--", cause_path)
    lines = [
        line for line in (diff.stdout or "").splitlines()
        if line.startswith("@@") or (line[:1] in "+-" and not line.startswith(("+++", "---")))
    ]
    handover["touches_root_cause"] = any(line[:1] in "+-" for line in lines)
    if len(lines) > MAX_CAUSE_DIFF_LINES:
        lines = lines[:MAX_CAUSE_DIFF_LINES] + [tr("… ({value} more lines: git diff {value2} -- {cause_path})").format(value=len(lines) - MAX_CAUSE_DIFF_LINES, value2=start_head[:10], cause_path=cause_path)]
    handover["fix_at_cause"] = lines

    stats = _diff_numstat(toplevel, start_head)
    defenses = []
    for path in observed_changes(cwd, start_head, session.start_untracked or (), session.start_modified or ()):
        if path == cause_path or is_test_path(path):
            continue
        added, removed = stats.get(path, (None, None))
        if added is None and (toplevel / path).is_file():  # a new file git does not track yet: all its lines
            try:
                added, removed = len((toplevel / path).read_text(encoding="utf-8", errors="replace").splitlines()), 0
            except OSError:
                pass
        defenses.append({"file": path, "added": added, "removed": removed})
    handover["additional_defenses"] = defenses
    if not handover["touches_root_cause"]:
        handover["warning"] = f"{tr(NOT_AT_CAUSE_WARNING)} ({cause.location})"
    return handover


def handover_lines(handover: dict[str, object]) -> list[str]:
    cause = handover["root_cause"]
    lines = [
        tr("Root cause: {location}").format(location=cause['location']),
        tr("  How it was found: {how_found}").format(how_found=cause['how_found']),
        tr("  Explanation: {explanation}").format(explanation=cause['explanation']),
    ]
    if handover.get("warning"):
        lines.append(tr("WARNING: {warning}.").format(warning=handover["warning"]))
    if handover["fix_at_cause"]:
        lines.append(tr("Fix at the cause ({file}):").format(file=cause['file']))
        lines.extend(f"  {line}" for line in handover["fix_at_cause"])
    defenses = handover["additional_defenses"]
    lines.append(tr("Additional defenses (outside the cause):") if defenses else tr("Additional defenses: none"))
    for item in defenses:
        counts = "" if item["added"] is None else f" (+{item['added']} −{item['removed']})"
        lines.append(f"  - {item['file']}{counts}")
    holds = handover.get("reproduction_holds")
    accepted = handover.get("reproduction_accepted")
    if holds:
        lines.append(tr("Reproduction: the test fails on the baseline and passes now (evidence: {holds})").format(holds=holds))
    elif accepted:
        lines.append(
            tr("Reproduction: not checked on the baseline; {reviewer} accepted it: «{reason}» (evidence: {evidence_id})").format(reviewer=accepted['reviewer'], reason=accepted['reason'], evidence_id=accepted['evidence_id'])
        )
    else:
        lines.append(tr("Reproduction: no reproduction_holds evidence"))
    return lines


def accepted_reproductions(evidence) -> list[dict[str, str]]:
    """The reproductions a person accepted without the baseline check (`--accept-reproduction`)."""
    found = []
    for ev in evidence:
        payload = ev.payload or {}
        if ev.kind.value == "review" and payload.get("accepts") == "reproduction_inconclusive":
            found.append({
                "evidence_id": ev.id,
                "task_id": ev.task_ids[0] if ev.task_ids else "",
                "reviewer": str(payload.get("reviewer", "")),
                "reason": str(payload.get("reason", "")),
            })
    return found
