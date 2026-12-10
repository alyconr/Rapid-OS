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
from typing import Sequence

from rapid_os.domain.test_strength import (
    FAILS_TO_LOAD,
    FALSIFIES,
    HOLLOW,
    STATUS_CHECKED,
    STATUS_INCONCLUSIVE,
    STATUS_UNAVAILABLE,
    STRENGTH_CODE,
    STRENGTH_LABEL,
    UNATTRIBUTED,
    is_test_module,
    judge_criteria,
    mentioned_criteria,
    strength_payload,
    tests_without_assertions,
    weakening,
)
from rapid_os.orchestration.check import parse_failed_test_files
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


def static_signals(
    toplevel: Path, start_head: str, judged: Sequence[str], deleted: Sequence[str]
) -> tuple[list[str], list[dict[str, object]]]:
    """`(warnings, weakened)` of the run's test files. Weakened (they block, RAPID1467): an existing test that lost
    assertions or is gone, new skips, a deleted test file. Warnings only: new test cases with no assertion (whether
    they test the change is what the run on the start tree tells)."""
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
        else:
            weakened.extend(weakening(path, old, text, elsewhere(path)))
            empty = tests_without_assertions(text, _added_lines(toplevel, start_head, path))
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
    mentions = {path: mentioned_criteria(_read(toplevel / path)) for path in judged}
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
    try:
        with baseline_tree(toplevel, cwd, session.start_head) as (baseline, run_cwd):
            copy_run_tests(toplevel, baseline, test_files)
            output, exit_code, counts, uncounted = _run_tests(test_command, run_cwd, timeout)
    except BaselineUnavailable as exc:
        return StrengthOutcome(strength_payload(STATUS_INCONCLUSIVE, message=str(exc), warnings=warnings,
                                                weakened=weakened), test_files=test_files)
    log_path = _log(project_rapid_dir, run_id, "strength", output)
    if counts is None:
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
    payload = strength_payload(
        STATUS_CHECKED,
        files=[{"path": path, "outcome": outcomes[path]} for path in judged],
        criteria=judge_criteria(criteria_total, outcomes, mentions),
        warnings=warnings,
        weakened=weakened,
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
