"""Test strength (ruleset 5): run the run's tests on the tree it started from, where they must fail.

When `rapid check --gate gate.tests` passes in a feature, bugfix or hardening run, Rapid OS builds a temporary git
worktree of `start_head` (the code without the implementation), copies there the test files the run added or
changed, runs the project's test command and reads which test files fail. A test file that passes there too does
not test the change (it is hollow). Each acceptance criterion (AC1, AC2...) is covered by the test files that name
it. The result is a `tests_strength` command_result; `rapid_os.domain.test_strength` judges it.

The temporary worktree is the one the bugfix reproduction check uses (`reproduction.baseline_tree`), always removed."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
import time
from typing import Mapping, Sequence

from rapid_os.domain.test_strength import (
    FAILS_TO_LOAD,
    FALSIFIES,
    HOLLOW,
    NO_ASSERTIONS_ON_LOAD,
    PROVING_OUTCOMES,
    STATUS_CHECKED,
    STATUS_INCONCLUSIVE,
    STATUS_UNAVAILABLE,
    STRENGTH_CODE,
    STRENGTH_LABEL,
    TAUTOLOGY_ASSERTIONS,
    UNATTRIBUTED,
    _CODE_EXT,
    criteria_mentions_by_case,
    has_any_real_assertion,
    is_test_module,
    judge_criteria,
    mentioned_criteria,
    strength_payload,
    strip_code_comments,
    tautology_assertions,
    tests_without_assertions,
    weakening,
)
from rapid_os.orchestration.check import parse_failed_test_files, parse_failed_tests
from rapid_os.orchestration.git import run_git
from rapid_os.orchestration.reproduction import (
    BaselineUnavailable,
    _log,
    _run_tests,
    _same_test_file,
    _uncounted_detail,
    baseline_tree,
    copy_run_tests,
    git_toplevel,
    is_test_path,
)
from rapid_os.orchestration.session import Session, observed_changes

# A test file that could not even be loaded: pytest's collection error (`ERROR tests/test_x.py`, no `::`) and
# unittest's failed import (`ERROR: tests.test_x (unittest.loader._FailedTest...)`).
PYTEST_LOAD_ERROR_RE = re.compile(r"^ERROR\s+([^\s:]+\.[A-Za-z0-9]+)(?:\s+-|\s*$)", re.MULTILINE)
UNITTEST_LOAD_ERROR_RE = re.compile(r"^ERROR:\s+([\w.]+)\s+\(unittest\.loader\._FailedTest(?:\.[\w.]+)?\)", re.MULTILINE)


def parse_load_errors(output: str) -> list[str]:
    """The test files the output says could not be loaded (`tests/test_x.py`, or `tests/test_x` for unittest)."""
    found = [m.group(1).replace("\\", "/") for m in PYTEST_LOAD_ERROR_RE.finditer(output)]
    found += [m.group(1).replace(".", "/") for m in UNITTEST_LOAD_ERROR_RE.finditer(output)]
    return list(dict.fromkeys(found))


@dataclass
class StrengthOutcome:
    payload: dict[str, object]
    log_path: Path | None = None
    test_files: list[str] = field(default_factory=list)

    @property
    def status(self) -> str:
        return str(self.payload["status"])


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _start_text(toplevel: Path, start_head: str, path: str) -> str | None:
    """The content of `path` on `start_head`; None when the file did not exist there."""
    shown = run_git(toplevel, "show", f"{start_head}:{path}")
    return shown.stdout if shown.returncode == 0 and shown.stdout is not None else None


def _added_lines(toplevel: Path, start_head: str, path: str) -> set[int]:
    """The 1-based numbers of the lines of `path` the run added since `start_head`."""
    diff = run_git(toplevel, "diff", "--unified=0", "--no-color", start_head, "--", path)
    numbers: set[int] = set()
    line_no = 0
    for line in (diff.stdout or "").splitlines():
        hunk = re.match(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", line)
        if hunk:
            line_no = int(hunk.group(1))
        elif line.startswith("+") and not line.startswith("+++"):
            numbers.add(line_no)
            line_no += 1
    return numbers


# Selective per-file production revert limits: keeps fast suites snappy and avoids stalling large refactors.
MAX_REVERT_FILES = 8
REVERT_SINGLE_RUN_LIMIT_S = 15.0
REVERT_TOTAL_BUDGET_S = 60.0


def _code_body_changed(old_text: str | None, new_text: str) -> bool:
    """Whether non-comment, non-blank code lines changed (comment-only edits are skipped by selective revert)."""
    new_code = [line.strip() for line in strip_code_comments(new_text.splitlines()) if line.strip()]
    if old_text is None:
        return bool(new_code)
    old_code = [line.strip() for line in strip_code_comments(old_text.splitlines()) if line.strip()]
    return old_code != new_code


def _production_code_files(toplevel: Path, start_head: str, changed: Sequence[str]) -> list[str]:
    """Changed non-test code files whose non-comment content actually changed."""
    prod: list[str] = []
    for path in changed:
        if is_test_path(path) or not _CODE_EXT.search(path):
            continue
        full = toplevel / path
        if not full.is_file():
            continue
        new_text = _read(full)
        if _code_body_changed(_start_text(toplevel, start_head, path), new_text):
            prod.append(path)
    return prod


def _failed_cases_for_judged(
    judged: Sequence[str],
    failed_by_file: Mapping[str, set[str]],
    unscoped_failed: set[str],
    case_mentions: Mapping[str, Mapping[str, set[int]]],
) -> dict[str, set[str]]:
    """Map runner-reported failed test case names onto each judged test file path."""
    matched: dict[str, set[str]] = {}
    for path in judged:
        names: set[str] = set()
        for runner_path, case_set in failed_by_file.items():
            if _same_test_file(runner_path, path):
                names |= case_set
        if unscoped_failed and path in case_mentions:
            known = {re.sub(r"#\d+$", "", k) for k in case_mentions[path]}
            names |= (unscoped_failed & known)
        if names:
            matched[path] = names
    return matched


def _safe_child(root: Path, rel_path: str) -> Path | None:
    try:
        target = (root / rel_path).resolve()
        target.relative_to(root.resolve())
        return target
    except (OSError, ValueError):
        return None


def _drop_pycache(target: Path) -> None:
    """Remove cached `.pyc` bytecode for `target` so rapid same-second edits never load stale Python bytecode."""
    if target.suffix.lower() != ".py":
        return
    cache_dir = target.parent / "__pycache__"
    if not cache_dir.is_dir():
        return
    prefix = f"{target.stem}."
    for entry in cache_dir.iterdir():
        if entry.name.startswith(prefix) and entry.suffix == ".pyc":
            try:
                entry.unlink()
            except OSError:
                pass


def _uncovered_production_files(
    toplevel: Path,
    baseline: Path,
    run_cwd: Path,
    changed: Sequence[str],
    prod_files: Sequence[str],
    test_command: Sequence[str],
    timeout: float,
    baseline_failed: int | None,
) -> list[str]:
    """Revert one changed production code file at a time against the current tree inside `baseline` and return
    those whose full revert still passes every test."""
    orig_bytes: dict[str, bytes | None] = {}
    new_bytes: dict[str, bytes] = {}
    for path in prod_files:
        base_target = _safe_child(baseline, path)
        src_target = _safe_child(toplevel, path)
        if base_target is None or src_target is None or not src_target.is_file():
            continue
        orig_bytes[path] = base_target.read_bytes() if base_target.is_file() else None
        new_bytes[path] = src_target.read_bytes()

    # Sync all non-test changed files from toplevel into baseline so baseline mirrors the full current tree.
    for path in changed:
        if is_test_path(path):
            continue
        base_target = _safe_child(baseline, path)
        src_target = _safe_child(toplevel, path)
        if base_target is None or src_target is None:
            continue
        if src_target.is_file():
            base_target.parent.mkdir(parents=True, exist_ok=True)
            base_target.write_bytes(src_target.read_bytes())
            _drop_pycache(base_target)
        elif base_target.is_file():
            base_target.unlink()
            _drop_pycache(base_target)

    uncovered: list[str] = []
    started = time.monotonic()
    for path in prod_files:
        if path not in new_bytes:
            continue
        if time.monotonic() - started >= REVERT_TOTAL_BUDGET_S:
            break
        base_target = _safe_child(baseline, path)
        if base_target is None:
            continue
        try:
            prior = orig_bytes[path]
            if prior is None:
                if base_target.is_file():
                    base_target.unlink()
            else:
                base_target.parent.mkdir(parents=True, exist_ok=True)
                base_target.write_bytes(prior)
            _drop_pycache(base_target)
            _, rev_exit, rev_counts, _ = _run_tests(test_command, run_cwd, timeout)
            if rev_counts is not None and rev_exit == 0 and rev_counts["failed"] <= (baseline_failed or 0):
                uncovered.append(path)
        finally:
            base_target.parent.mkdir(parents=True, exist_ok=True)
            base_target.write_bytes(new_bytes[path])
            _drop_pycache(base_target)
    return uncovered


def static_signals(
    toplevel: Path, start_head: str, judged: Sequence[str], deleted: Sequence[str]
) -> tuple[list[str], list[dict[str, object]]]:
    """`(warnings, weakened)` of the run's test files. Weakened (blocks in ruleset 6+): an existing test that lost
    assertions or is gone, new skips, a deleted test file; plus (blocks in ruleset 7+) literal tautology assertions.
    Warnings only: new test cases with no assertion in files that do fail on baseline."""
    warnings: list[str] = []
    weakened: list[dict[str, object]] = []
    texts = {path: _read(toplevel / path) for path in judged}

    def elsewhere(path: str) -> str:
        """The run's other test files, where a renamed or moved test keeps its assertions."""
        return "\n".join(text for other, text in texts.items() if other != path)

    for path in deleted:
        old = _start_text(toplevel, start_head, path)
        if old is not None:
            weakened.extend(weakening(path, old, None, elsewhere(path)))
    for path in judged:
        text = texts[path]
        old = _start_text(toplevel, start_head, path)
        if old is None:
            empty = tests_without_assertions(text)
            tauts = tautology_assertions(text)
        else:
            added = _added_lines(toplevel, start_head, path)
            weakened.extend(weakening(path, old, text, elsewhere(path)))
            empty = tests_without_assertions(text, added)
            tauts = tautology_assertions(text, added)
        if tauts:
            weakened.append({"path": path, "kind": TAUTOLOGY_ASSERTIONS, "count": len(tauts), "names": tauts})
        if empty:
            shown = ", ".join(empty[:5]) + (f" and {len(empty) - 5} more" if len(empty) > 5 else "")
            warnings.append(f"{path}: {'test without assertions' if len(empty) == 1 else 'tests without assertions'}: {shown}")
    return warnings, weakened


def check_test_strength(
    project_rapid_dir: Path,
    run_id: str,
    session: Session,
    test_command: Sequence[str],
    criteria_total: int,
    *,
    cwd: Path,
    timeout: float = 600,
    baseline_failed: int | None = None,
) -> StrengthOutcome:
    """Run the run's new or changed test files on `start_head` and judge each of them and each criterion.

    `baseline_failed` is the failed count of the run's own baseline (tests that already failed before the run):
    used only when the runner names no failed test file, to tell whether the run's tests failed there at all."""
    if not session.start_head:
        return StrengthOutcome(strength_payload(
            STATUS_UNAVAILABLE,
            message="The run started without a commit: there is no tree without the implementation to run its tests on.",
        ))
    cwd = Path(cwd).resolve()
    try:
        toplevel = git_toplevel(cwd)
    except BaselineUnavailable as exc:
        return StrengthOutcome(strength_payload(STATUS_INCONCLUSIVE, message=str(exc)))

    changed = observed_changes(cwd, session.start_head, session.start_untracked or (), session.start_modified or ())
    test_files = [path for path in changed if is_test_path(path)]
    judged = [path for path in test_files if is_test_module(path) and (toplevel / path).is_file()]
    deleted = [path for path in test_files if is_test_module(path) and not (toplevel / path).exists()]
    texts = {path: _read(toplevel / path) for path in judged}
    mentions = {path: mentioned_criteria(texts[path]) for path in judged}
    case_mentions: dict[str, dict[str, set[int]]] = {}
    case_stats: dict[str, dict[str, tuple[int, int, int]]] = {}
    for path in judged:
        cm, cs = criteria_mentions_by_case(texts[path])
        if cm:
            case_mentions[path] = cm
            case_stats[path] = cs
    warnings, weakened = static_signals(toplevel, session.start_head, judged, deleted)
    unknown = sorted({n for named in mentions.values() for n in named if n > criteria_total or n < 1})
    if unknown:
        warnings.append(
            f"the tests name {', '.join(f'AC{n}' for n in unknown)}, but the spec has "
            f"{criteria_total} {'criterion' if criteria_total == 1 else 'criteria'}"
        )
    if not judged:
        return StrengthOutcome(
            strength_payload(STATUS_CHECKED, criteria=judge_criteria(criteria_total, {}, {}), warnings=warnings,
                             weakened=weakened),
            test_files=test_files,
        )

    short = session.start_head[:10]
    prod_files = _production_code_files(toplevel, session.start_head, changed)
    uncovered_files: list[str] = []
    try:
        with baseline_tree(toplevel, cwd, session.start_head) as (baseline, run_cwd):
            copy_run_tests(toplevel, baseline, test_files)
            t0 = time.monotonic()
            output, exit_code, counts, uncounted = _run_tests(test_command, run_cwd, timeout)
            baseline_elapsed = time.monotonic() - t0
            if counts is None:
                log_path = _log(project_rapid_dir, run_id, "strength", output)
                return StrengthOutcome(
                    strength_payload(
                        STATUS_INCONCLUSIVE,
                        warnings=warnings,
                        weakened=weakened,
                        message=(
                            f"on the starting tree ({short}) with the run's tests, the test command exited with code "
                            f"{exit_code} without a test summary to count{_uncounted_detail(uncounted)}: it is not known whether "
                            "the tests failed or did not get to run (dependencies, services or a build step missing "
                            f"there). Log: {log_path.as_posix()}"
                        ),
                    ),
                    log_path, test_files,
                )

            load_errors = parse_load_errors(output)
            failed = parse_failed_test_files(output)
            failed_by_file, unscoped_failed = parse_failed_tests(output)
            outcomes: dict[str, str] = {}
            for path in judged:
                if any(_same_test_file(name, path) for name in load_errors):
                    outcomes[path] = FAILS_TO_LOAD
                elif any(_same_test_file(name, path) for name in failed):
                    outcomes[path] = FALSIFIES
                elif not failed and not load_errors and counts["failed"] > (baseline_failed or 0):
                    outcomes[path] = UNATTRIBUTED  # the runner counts failures but names no file (`go test`, cargo)
                else:
                    outcomes[path] = HOLLOW

            # Ruleset 7: a `fails_to_load` file could not have its assertions executed on `start_head`, so it
            # cannot be empty or leave AC-naming test cases without real assertions.
            for path in judged:
                if outcomes[path] != FAILS_TO_LOAD:
                    continue
                text = texts[path]
                if not has_any_real_assertion(text):
                    empty = tests_without_assertions(text)
                    weakened.append({
                        "path": path,
                        "kind": NO_ASSERTIONS_ON_LOAD,
                        "count": max(1, len(empty)),
                        "names": empty,
                    })
                elif path in case_mentions:
                    empty_ac_cases = [
                        name for name, acs in case_mentions[path].items()
                        if acs and case_stats[path].get(name, (0, 0, 0))[0] == 0
                    ]
                    if empty_ac_cases:
                        weakened.append({
                            "path": path,
                            "kind": NO_ASSERTIONS_ON_LOAD,
                            "count": len(empty_ac_cases),
                            "names": empty_ac_cases,
                        })

            if (
                2 <= len(prod_files) <= MAX_REVERT_FILES
                and baseline_elapsed <= REVERT_SINGLE_RUN_LIMIT_S
                and any(outcome in PROVING_OUTCOMES for outcome in outcomes.values())
            ):
                uncovered_files = _uncovered_production_files(
                    toplevel, baseline, run_cwd, changed, prod_files, test_command, timeout, baseline_failed
                )
    except BaselineUnavailable as exc:
        return StrengthOutcome(strength_payload(STATUS_INCONCLUSIVE, message=str(exc), warnings=warnings,
                                                weakened=weakened), test_files=test_files)
    log_path = _log(project_rapid_dir, run_id, "strength", output)
    failed_cases = _failed_cases_for_judged(judged, failed_by_file, unscoped_failed, case_mentions)
    payload = strength_payload(
        STATUS_CHECKED,
        files=[{"path": path, "outcome": outcomes[path]} for path in judged],
        criteria=judge_criteria(
            criteria_total,
            outcomes,
            mentions,
            failed_cases=failed_cases,
            case_mentions=case_mentions,
            case_stats=case_stats,
        ),
        warnings=warnings,
        weakened=weakened,
        uncovered_files=uncovered_files,
    )
    return StrengthOutcome(payload, log_path, test_files)


def strength_evidence_input(
    run_id: str, state_revision: int, outcome: StrengthOutcome, project_root: Path, tree: str | None
) -> dict[str, object]:
    """The `tests_strength` evidence (a command_result Rapid OS ran itself), bound to the tree the check saw."""
    try:
        log = outcome.log_path.relative_to(project_root).as_posix() if outcome.log_path else None
    except ValueError:
        log = None
    strength = outcome.payload
    files = strength["files"]
    hollow = sum(1 for f in files if f["outcome"] == HOLLOW)  # type: ignore[index]
    summary = (
        f"Test strength {strength['status']}: {len(files) - hollow} of {len(files)} test file(s) fail without the "  # type: ignore[arg-type]
        "implementation"
    )
    payload: dict[str, object] = {"label": STRENGTH_LABEL, "exit_code": 0, "strength": strength}
    if tree:
        payload["tree"] = tree
    return {
        "kind": "command_result",
        "producer": "rapid:check",
        "summary": summary,
        "state_revision": state_revision,
        "task_ids": [],
        "gate_ids": [],
        "capability_ids": ["tests.execute"],
        "payload": payload,
        "artifacts": [log] if log else [],
    }


__all__ = [
    "STRENGTH_CODE",
    "StrengthOutcome",
    "check_test_strength",
    "parse_load_errors",
    "static_signals",
    "strength_evidence_input",
]
