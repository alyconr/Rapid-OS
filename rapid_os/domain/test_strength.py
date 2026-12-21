"""Test strength (ruleset 5): do the tests of a run prove the change they come with?

The hashes of the evidence prove that a test run was not altered; they say nothing about what the tests check. A
test that passes with and without the implementation (`assert True`, a test of code the run did not touch) proves
nothing about the change. When `gate.tests` passes, Rapid OS also runs the run's new or changed test files on the
tree the run started from (`start_head`, without the implementation):

- a test file that fails there proves something the change made true (`falsifies`); one that only fails to load
  (it imports code the run created) is counted too, but said apart (`fails_to_load`);
- a test file whose tests all pass there is hollow (`hollow`): it does not test the change.

Each acceptance criterion of the spec has a positional id (AC1, AC2...). A test declares the criterion it covers
by naming that id (`test_ac1_...`, a comment, a docstring); a criterion is `proved` when a file that names it
fails without the implementation, `hollow` when only hollow files name it, `untested` when no test file does.

The tests that existed when the run started must not get weaker (`weakened`, ruleset 6): an existing test that
lost assertions, or lost assertions that compare (`assertEqual` replaced by `assertTrue`), or disappeared, new
skips, a deleted test file. They are compared test by test (by name) with the start tree, so new tests in the
same file do not hide them.

This module is pure: the judgement of a recorded `tests_strength` payload, its validation and the lines shown to
the person. The baseline run lives in `rapid_os.orchestration.falsification`."""

from __future__ import annotations

import re

from rapid_os.core.i18n import N_, tr
from typing import Iterable, Mapping, Sequence

STRENGTH_LABEL = "tests_strength"
STRENGTH_CODE = "RAPID1467"
TEST_STRENGTH_RULESET_VERSION = 5
# From ruleset 6 a run that weakened the tests that already existed is blocked; a ruleset 5 run (3.8.0) keeps its
# rules and shows them as warnings. From ruleset 7 tautology assertions and assertionless `fails_to_load` files
# also block (`rule.gate.test_strength.v3`).
WEAKENED_TESTS_RULESET_VERSION = 6
HARDENED_STRENGTH_RULESET_VERSION = 7
# Modes whose tests must fail without the change. A refactor's tests must pass on its baseline (its own rule keeps
# it from losing tests); research and deploy do not add product tests.
STRENGTH_MODES = frozenset({"feature", "bugfix", "hardening"})
# `review.accepts` of a person who accepted the tests as they are (`rapid check --accept-weak-tests`).
STRENGTH_ACCEPTED = "test_strength"

STATUS_CHECKED = "checked"
STATUS_INCONCLUSIVE = "inconclusive"
STATUS_UNAVAILABLE = "unavailable"
STRENGTH_STATUSES = frozenset({STATUS_CHECKED, STATUS_INCONCLUSIVE, STATUS_UNAVAILABLE})

FALSIFIES = "falsifies"
FAILS_TO_LOAD = "fails_to_load"
UNATTRIBUTED = "unattributed"
HOLLOW = "hollow"
FILE_OUTCOMES = frozenset({FALSIFIES, FAILS_TO_LOAD, UNATTRIBUTED, HOLLOW})
PROVING_OUTCOMES = frozenset({FALSIFIES, FAILS_TO_LOAD, UNATTRIBUTED})

# How the run weakened the tests that existed when it started (`strength.weakened[].kind`), plus ruleset 7
# static bypass blocks (tautologies and unasserted `fails_to_load` files).
ASSERTIONS_REMOVED = "assertions_removed"
ASSERTIONS_WEAKENED = "assertions_weakened"
TESTS_REMOVED = "tests_removed"
SKIPS_ADDED = "skips_added"
FILE_DELETED = "file_deleted"
TAUTOLOGY_ASSERTIONS = "tautology_assertions"
NO_ASSERTIONS_ON_LOAD = "no_assertions_on_load"
WEAKENING_KINDS = (
    ASSERTIONS_REMOVED,
    ASSERTIONS_WEAKENED,
    TESTS_REMOVED,
    SKIPS_ADDED,
    FILE_DELETED,
    TAUTOLOGY_ASSERTIONS,
    NO_ASSERTIONS_ON_LOAD,
)
HARDENED_WEAKENING_KINDS = frozenset({TAUTOLOGY_ASSERTIONS, NO_ASSERTIONS_ON_LOAD})
MAX_WEAKENED = 50

PROVED = "proved"
UNTESTED = "untested"
CRITERION_STATUSES = frozenset({PROVED, HOLLOW, UNTESTED})

MAX_WARNINGS = 20
MAX_TEXT = 300

# A test module by its name (support files under a test directory, such as `conftest.py`, `__init__.py`, helpers or
# fixtures, are copied to the baseline but not judged: they hold no tests of their own).
_CODE_EXT = re.compile(r"\.(py|[cm]?[jt]sx?|go|rs|java|kt|kts|swift|dart|rb|php|cs|scala|exs?|vue|svelte)$", re.IGNORECASE)
_TEST_SUFFIX = re.compile(r"[_.-](test|tests|spec|specs)\.[A-Za-z0-9]+$", re.IGNORECASE)
_TEST_CAMEL = re.compile(r"[a-z0-9](Test|Tests|Spec|IT)\.[A-Za-z0-9]+$")


def is_code_file(path: str) -> bool:
    return bool(_CODE_EXT.search(path))


def is_test_module(path: str) -> bool:
    """A file that holds tests by its name: `test_x.py`, `x_test.go`, `x.test.ts`, `x.spec.js`, `XTest.java`, any
    code file under `__tests__/`, a Rust file under `tests/`."""
    parts = path.replace("\\", "/").split("/")
    name = parts[-1]
    lower = name.lower()
    if not _CODE_EXT.search(name) or lower in ("conftest.py", "__init__.py"):
        return False
    if lower.startswith("test_") or lower in ("tests.py", "test.py"):
        return True
    if _TEST_SUFFIX.search(name) or _TEST_CAMEL.search(name):
        return True
    dirs = [part.lower() for part in parts[:-1]]
    if "__tests__" in dirs:
        return True
    return lower.endswith(".rs") and "tests" in dirs


def criterion_id(index: int) -> str:
    """The id of the acceptance criterion at `index` (0-based): AC1, AC2..."""
    return f"AC{index + 1}"


# `AC1`, `AC-2`, `AC_3` (also inside `shouldRejectOverlapAC2`), and `ac1` in snake case (`test_ac1_creates`).
_MENTION_UPPER = re.compile(r"(?<![A-Z0-9])AC[-_]?(\d{1,3})(?![0-9a-z])")
_MENTION_LOWER = re.compile(r"(?<![A-Za-z0-9])ac[-_]?(\d{1,3})(?![0-9A-Za-z])")


def mentioned_criteria(text: str) -> set[int]:
    """The criterion numbers (1-based) a test file names."""
    found = {int(m.group(1)) for m in _MENTION_UPPER.finditer(text)}
    found |= {int(m.group(1)) for m in _MENTION_LOWER.finditer(text)}
    return found


def _case_failed(name: str, failed_names: Iterable[str]) -> bool:
    """Whether a test case `name` (possibly with `#2` dedup suffix) matches one of the runner's failed test names."""
    base = re.sub(r"#\d+$", "", name)
    for failed in failed_names:
        if failed == base or failed == name:
            return True
        # JS/TS runners may report `suite > title` or `title`; match exact suffix segment.
        if failed.endswith(f" > {base}") or failed.endswith(f" › {base}"):
            return True
    return False


def judge_criteria(
    total: int,
    outcomes: Mapping[str, str],
    mentions: Mapping[str, Iterable[int]],
    *,
    failed_cases: Mapping[str, Iterable[str]] | None = None,
    case_mentions: Mapping[str, Mapping[str, Iterable[int]]] | None = None,
    case_stats: Mapping[str, Mapping[str, tuple[int, int, int]]] | None = None,
) -> list[dict[str, object]]:
    """The status of each of the `total` criteria from the outcome of each judged file and the ids it names.

    When `failed_cases` and `case_mentions` provide per-case attribution for a `FALSIFIES` file, a criterion
    named only by test cases that passed on `start_head` is:
    - `hollow` when none of those cases has a real comparing assertion (or has tautologies / 0 assertions);
    - `proved` with `baseline_passed` when a naming case has a real comparing assertion (guarding prior behavior).
    """
    criteria: list[dict[str, object]] = []
    for number in range(1, total + 1):
        files = sorted(path for path, named in mentions.items() if number in set(named) and path in outcomes)
        dynamically_proved = False
        baseline_passed: list[str] = []
        hollow_cases: list[str] = []
        for path in files:
            outcome = outcomes[path]
            if outcome not in PROVING_OUTCOMES:
                continue
            path_failed = set(failed_cases.get(path, ())) if failed_cases else set()
            path_cases = case_mentions.get(path) if case_mentions else None
            naming_cases = (
                sorted(name for name, acs in path_cases.items() if number in set(acs))
                if path_cases
                else []
            )
            if outcome == FALSIFIES and path_failed and naming_cases:
                if any(_case_failed(name, path_failed) for name in naming_cases):
                    dynamically_proved = True
                else:
                    stats_map = case_stats.get(path, {}) if case_stats else {}
                    has_guard = False
                    for name in naming_cases:
                        real_count, comparing_count, taut_count = stats_map.get(name, (0, 0, 0))
                        if real_count >= 1 and comparing_count >= 1 and taut_count == 0:
                            has_guard = True
                            baseline_passed.append(f"{path}: {name}")
                        else:
                            hollow_cases.append(f"{path}: {name}")
                    if has_guard:
                        # A comparing guard case exists; clear hollow_cases for this criterion only if guarded.
                        hollow_cases = [c for c in hollow_cases if not c.startswith(f"{path}: ")]
            else:
                dynamically_proved = True
        if dynamically_proved:
            entry: dict[str, object] = {"id": criterion_id(number - 1), "status": PROVED, "files": files}
        elif baseline_passed:
            entry = {
                "id": criterion_id(number - 1),
                "status": PROVED,
                "files": files,
                "baseline_passed": baseline_passed,
            }
        elif files:
            entry = {"id": criterion_id(number - 1), "status": HOLLOW, "files": files}
            if hollow_cases:
                entry["hollow_cases"] = hollow_cases
        else:
            entry = {"id": criterion_id(number - 1), "status": UNTESTED, "files": files}
        criteria.append(entry)
    return criteria


def strength_payload(
    status: str,
    *,
    files: Sequence[Mapping[str, str]] = (),
    criteria: Sequence[Mapping[str, object]] = (),
    warnings: Sequence[str] = (),
    message: str | None = None,
    weakened: Sequence[Mapping[str, object]] = (),
    uncovered_files: Sequence[str] = (),
) -> dict[str, object]:
    normalized_criteria: list[dict[str, object]] = []
    for c in criteria:
        item: dict[str, object] = {
            "id": str(c["id"]),
            "status": str(c["status"]),
            "files": [str(p) for p in c.get("files", [])],  # type: ignore[union-attr]
        }
        bp = [_clip(n, 160) for n in list(c.get("baseline_passed") or [])[:20]]  # type: ignore[union-attr]
        if bp:
            item["baseline_passed"] = bp
        hc = [_clip(n, 160) for n in list(c.get("hollow_cases") or [])[:20]]  # type: ignore[union-attr]
        if hc:
            item["hollow_cases"] = hc
        normalized_criteria.append(item)
    payload: dict[str, object] = {
        "status": status,
        "files": [{"path": str(f["path"]), "outcome": str(f["outcome"])} for f in files],
        "criteria": normalized_criteria,
        "warnings": [_clip(w) for w in list(warnings)[:MAX_WARNINGS]],
    }
    if message:
        payload["message"] = _clip(message, 1000)
    if weakened:  # omitted when empty: a check with nothing weakened is written as 3.8.0 wrote it
        payload["weakened"] = [
            {"path": str(w["path"]), "kind": str(w["kind"]), "count": int(w["count"]),  # type: ignore[call-overload]
             "names": [_clip(n, 120) for n in list(w.get("names") or [])[:20]]}  # type: ignore[union-attr]
            for w in list(weakened)[:MAX_WEAKENED]
        ]
    if uncovered_files:
        payload["uncovered_files"] = [str(p) for p in list(uncovered_files)[:MAX_WEAKENED]]
    return payload


def _clip(text: object, limit: int = MAX_TEXT) -> str:
    value = " ".join(str(text).split())
    return value if len(value) <= limit else value[: limit - 1] + "…"


def validate_strength_payload(raw: object) -> dict[str, object]:
    """The `strength` field of a `tests_strength` command_result, normalized; ValueError when it is not one."""
    if not isinstance(raw, Mapping):
        raise ValueError("Payload field 'command_result.strength' must be a JSON object.")
    unknown = set(raw) - {"status", "files", "criteria", "warnings", "message", "weakened", "uncovered_files"}
    if unknown:
        raise ValueError(f"Unexpected fields in 'command_result.strength': {sorted(unknown)}.")
    status = raw.get("status")
    if status not in STRENGTH_STATUSES:
        raise ValueError(f"'command_result.strength.status' must be one of {sorted(STRENGTH_STATUSES)}.")
    files = raw.get("files", [])
    criteria = raw.get("criteria", [])
    warnings = raw.get("warnings", [])
    if not isinstance(files, list) or not isinstance(criteria, list) or not isinstance(warnings, list):
        raise ValueError("'command_result.strength' files, criteria and warnings must be lists.")
    for item in files:
        if (
            not isinstance(item, Mapping)
            or set(item) != {"path", "outcome"}
            or not isinstance(item["path"], str)
            or not item["path"].strip()
            or item["outcome"] not in FILE_OUTCOMES
        ):
            raise ValueError(f"Invalid 'command_result.strength.files' entry: {item!r}.")
    for item in criteria:
        item_keys = set(item) if isinstance(item, Mapping) else set()
        if (
            not isinstance(item, Mapping)
            or not {"id", "status", "files"} <= item_keys
            or not item_keys <= {"id", "status", "files", "baseline_passed", "hollow_cases"}
            or not isinstance(item["id"], str)
            or not re.fullmatch(r"AC\d{1,3}", item["id"])
            or item["status"] not in CRITERION_STATUSES
            or not isinstance(item["files"], list)
            or any(not isinstance(p, str) for p in item["files"])
        ):
            raise ValueError(f"Invalid 'command_result.strength.criteria' entry: {item!r}.")
        for opt_key in ("baseline_passed", "hollow_cases"):
            if opt_key in item:
                opt_val = item[opt_key]
                if not isinstance(opt_val, list) or any(not isinstance(v, str) for v in opt_val):
                    raise ValueError(f"Invalid 'command_result.strength.criteria.{opt_key}' entry: {item!r}.")
    if any(not isinstance(w, str) for w in warnings) or len(warnings) > MAX_WARNINGS:
        raise ValueError(f"'command_result.strength.warnings' must be at most {MAX_WARNINGS} strings.")
    message = raw.get("message")
    if message is not None and not isinstance(message, str):
        raise ValueError("'command_result.strength.message' must be a string.")
    weakened = raw.get("weakened", [])
    if not isinstance(weakened, list) or len(weakened) > MAX_WEAKENED:
        raise ValueError(f"'command_result.strength.weakened' must be a list of at most {MAX_WEAKENED} entries.")
    for item in weakened:
        if (
            not isinstance(item, Mapping)
            or set(item) != {"path", "kind", "count", "names"}
            or not isinstance(item["path"], str)
            or not item["path"].strip()
            or item["kind"] not in WEAKENING_KINDS
            or isinstance(item["count"], bool)
            or not isinstance(item["count"], int)
            or item["count"] < 1
            or not isinstance(item["names"], list)
            or any(not isinstance(n, str) for n in item["names"])
        ):
            raise ValueError(f"Invalid 'command_result.strength.weakened' entry: {item!r}.")
    uncovered_files = raw.get("uncovered_files", [])
    if (
        not isinstance(uncovered_files, list)
        or len(uncovered_files) > MAX_WEAKENED
        or any(not isinstance(p, str) or not p.strip() for p in uncovered_files)
    ):
        raise ValueError(
            f"'command_result.strength.uncovered_files' must be a list of at most {MAX_WEAKENED} non-empty strings."
        )
    return strength_payload(status, files=files, criteria=criteria, warnings=warnings, message=message,
                            weakened=weakened, uncovered_files=uncovered_files)


def _blocking_weakened(
    strength: Mapping[str, object], *, weakening_blocks: bool, hardened_rules: bool
) -> tuple[list[Mapping[str, object]], list[Mapping[str, object]]]:
    """Partition `strength.weakened` into `(blocking, warnings_only)` for the active ruleset."""
    items = list(strength.get("weakened") or [])  # type: ignore[arg-type]
    blocking: list[Mapping[str, object]] = []
    warn_only: list[Mapping[str, object]] = []
    for item in items:
        kind = item.get("kind")
        if kind in HARDENED_WEAKENING_KINDS:
            if hardened_rules:
                blocking.append(item)
            else:
                warn_only.append(item)
        elif weakening_blocks:
            blocking.append(item)
        else:
            warn_only.append(item)
    return blocking, warn_only


def strength_judgement(
    strength: Mapping[str, object],
    tests_gate: str = "gate.tests",
    *,
    weakening_blocks: bool = True,
    hardened_rules: bool = True,
) -> tuple[str, str]:
    """`(verdict, reason)` of a recorded strength check: verdict is pass, fail, unverified or not_applicable.

    The reason is persisted in the eval report, so it is English whatever the language.
    `weakening_blocks` is False for a run of ruleset 5, where weakened tests are only warnings.
    `hardened_rules` is False for runs of rulesets 5–6, where tautologies and assertionless `fails_to_load`
    entries are warnings only."""
    status = strength.get("status")
    message = str(strength.get("message") or "")
    accept = f'rapid check --gate {tests_gate} --accept-weak-tests "REASON"'
    blocking_items, _ = _blocking_weakened(
        strength, weakening_blocks=weakening_blocks, hardened_rules=hardened_rules
    )
    weakened = [weakening_text(w) for w in blocking_items]
    weak_problem = f"it weakened tests or used non-proving assertions ({'; '.join(weakened)})" if weakened else ""
    if blocking_items and all(w.get("kind") not in HARDENED_WEAKENING_KINDS for w in blocking_items):
        weak_problem = f"it weakened tests that already existed ({'; '.join(weakened)})"
    if status == STATUS_UNAVAILABLE:
        return "not_applicable", message or "There is no starting tree where the tests can run without the implementation."
    if status == STATUS_INCONCLUSIVE and weak_problem:
        return "fail", (
            f"{STRENGTH_CODE} The run's tests do not prove the change: {weak_problem}; and it could not be known "
            f"whether the run's tests fail without the implementation: {message} Give back to the existing tests "
            f"what you took from them and repeat `rapid check --gate {tests_gate}`, or have a person accept the "
            f"tests as they are in their terminal: `{accept}`."
        ).replace("  ", " ")
    if status == STATUS_INCONCLUSIVE:
        return "unverified", (
            f"{STRENGTH_CODE} It could not be known whether the run's tests fail without the implementation: "
            f"{message} Fix what keeps them from running and repeat `rapid check --gate {tests_gate}`, or have a "
            f"person accept the tests as they are in their terminal: `{accept}`."
        ).replace("  ", " ")
    files = list(strength.get("files") or [])  # type: ignore[arg-type]
    criteria = list(strength.get("criteria") or [])  # type: ignore[arg-type]
    problems = []
    if not files:
        problems.append("the run added or changed no test file")
    hollow = [str(f["path"]) for f in files if f["outcome"] == HOLLOW]
    if hollow:
        problems.append(
            f"{', '.join(hollow)} {'passes' if len(hollow) == 1 else 'pass'} without the implementation too "
            f"({'it does' if len(hollow) == 1 else 'they do'} not prove the change)"
        )
    untested = [str(c["id"]) for c in criteria if c["status"] == UNTESTED]
    if untested and files:
        problems.append(f"no test names {', '.join(untested)}")
    hollow_criteria = [str(c["id"]) for c in criteria if c["status"] == HOLLOW]
    if hollow_criteria:
        problems.append(f"only hollow tests cover {', '.join(hollow_criteria)}")
    if weak_problem:
        problems.append(weak_problem)
    if not problems:
        proved = sum(1 for c in criteria if c["status"] == PROVED)
        return "pass", (
            f"The {len(files)} test files of the run fail without the implementation"
            + (f" and cover the {proved} acceptance criteria." if criteria else ".")
        )
    fix = (
        "Write tests that fail without the implementation and that name the criterion they cover (AC1, AC2...: "
        "`test_ac1_...` or a comment)"
        if len(problems) > (1 if weak_problem else 0)
        else ""
    )
    if weak_problem:
        has_classic = any(w.get("kind") not in HARDENED_WEAKENING_KINDS for w in blocking_items)
        has_hardened = any(w.get("kind") in HARDENED_WEAKENING_KINDS for w in blocking_items)
        if has_classic:
            fix = (fix + ", and g" if fix else "G") + "ive back to the existing tests what you took from them"
        if has_hardened:
            fix = (
                (fix + ", and r" if fix else "R")
                + "eplace tautologies or empty tests with real assertions that check behavior"
            )
    return "fail", (
        f"{STRENGTH_CODE} The run's tests do not prove the change: {'; '.join(problems)}. {fix}, and repeat "
        f"`rapid check --gate {tests_gate}`. If a person accepts the tests as they are, they decide it in their "
        f"terminal: `{accept}`."
    )


_OUTCOME_TEXT = {
    FALSIFIES: N_("fails without the implementation"),
    FAILS_TO_LOAD: N_("fails without the implementation (it does not load: it tests new code)"),
    UNATTRIBUTED: N_("the tests fail without the implementation (the runner does not say which)"),
    HOLLOW: N_("HOLLOW: passes without the implementation too"),
}


def strength_lines(
    strength: Mapping[str, object], criteria_texts: Sequence[str] = (), evidence_id: str | None = None,
    accepted: Mapping[str, str] | None = None, *, weakening_blocks: bool = True, hardened_rules: bool = True,
) -> list[str]:
    """What the person reads before approving: each criterion with the tests that cover it, each test file,
    uncovered production files, and the warnings. Plain ASCII markers ([ok], [!], [X]) so any terminal shows them."""
    verdict, reason = strength_judgement(
        strength, weakening_blocks=weakening_blocks, hardened_rules=hardened_rules
    )
    where = f" ({evidence_id})" if evidence_id else ""
    headline = {
        "pass": tr("the tests fail without the implementation"),
        "fail": tr("there are tests that do not prove the change"),
        "unverified": tr("it could not be checked"),
        "not_applicable": tr("does not apply"),
    }[verdict]
    lines = [tr("Test strength{where}: {headline}").format(where=where, headline=headline)]
    if verdict in ("unverified", "not_applicable"):
        lines.append(f"  {strength.get('message') or reason}")
    files = {str(f["path"]): str(f["outcome"]) for f in strength.get("files") or []}  # type: ignore[union-attr]
    for index, item in enumerate(strength.get("criteria") or []):  # type: ignore[union-attr]
        text = criteria_texts[index] if index < len(criteria_texts) else ""
        text = text.removeprefix(f"{item['id']}:").lstrip()
        label = f"{item['id']} {_clip(text, 60)}".rstrip()
        if item["status"] == PROVED:
            baseline_passed = list(item.get("baseline_passed") or [])
            if baseline_passed:
                lines.append(
                    tr("  [ok] {label}: passed on the baseline too — verify it guards unchanged behavior ({items})").format(
                        label=label, items=", ".join(baseline_passed)
                    )
                )
            else:
                proving = [p for p in item["files"] if files.get(p) in PROVING_OUTCOMES]
                only_load = all(files.get(p) == FAILS_TO_LOAD for p in proving)
                how = tr("fails without the implementation") + (tr(" (only because it does not load)") if only_load else "")
                lines.append(f"  [ok] {label}: {how} ({', '.join(proving)})")
        elif item["status"] == HOLLOW:
            hollow_cases = list(item.get("hollow_cases") or [])
            if hollow_cases:
                lines.append(
                    tr("  [X]  {label}: test passed without the implementation and checks no compared value ({items})").format(
                        label=label, items=", ".join(hollow_cases)
                    )
                )
            else:
                lines.append(
                    tr("  [X]  {label}: only hollow tests, they pass without the implementation ({items})").format(
                        label=label, items=", ".join(item["files"])
                    )
                )
        else:
            lines.append(tr("  [X]  {label}: no test names it").format(label=label))
    if files:
        lines.append(tr("  Test files of the run:"))
        for path, outcome in files.items():
            mark = "[X] " if outcome == HOLLOW else "[ok]"
            lines.append(f"    {mark} {path}: {tr(_OUTCOME_TEXT[outcome])}")
    blocking_weakened, warning_weakened = _blocking_weakened(
        strength, weakening_blocks=weakening_blocks, hardened_rules=hardened_rules
    )
    classic_blocking = [w for w in blocking_weakened if w.get("kind") not in HARDENED_WEAKENING_KINDS]
    hardened_blocking = [w for w in blocking_weakened if w.get("kind") in HARDENED_WEAKENING_KINDS]
    if classic_blocking:
        lines.append(tr("  Tests that already existed, weakened by the run:"))
        for item in classic_blocking:
            lines.append(f"    [X]  {weakening_text(item, translate=True)}")
    if hardened_blocking:
        lines.append(tr("  Tests using non-proving assertions:"))
        for item in hardened_blocking:
            lines.append(f"    [X]  {weakening_text(item, translate=True)}")
    uncovered = list(strength.get("uncovered_files") or [])  # type: ignore[arg-type]
    if uncovered:
        lines.append(tr("  Production files not proved by tests (tests still pass if reverted):"))
        for path in uncovered:
            lines.append(
                tr("    [!]  {path}: tests still pass with this file's changes reverted — review its diff").format(
                    path=path
                )
            )
    for warning in strength.get("warnings") or []:  # type: ignore[union-attr]
        lines.append(tr("  Warning: {warning}").format(warning=warning))
    for item in warning_weakened:
        lines.append(tr("  Warning: {warning}").format(warning=weakening_text(item, translate=True)))
    if accepted:
        lines.append(
            tr("  Accepted as they are by {reviewer}: «{reason}»").format(
                reviewer=accepted["reviewer"], reason=accepted["reason"]
            )
        )
    return lines


# Static signals: comment-stripped before matching so `# self.assertEqual(...)` or `// expect(...)` never counts.
ASSERTION_RE = re.compile(
    r"\bassert\w*|\bexpect\s*\(|\.should\b|\bt\.(?:Error|Errorf|Fatal|Fatalf|Fail|FailNow)\b|\brequire\.\w+|"
    r"\bXCTAssert\w*|#expect\b|#require\b|\bverify\s*\(|\bself\.fail\b|\bpytest\.(?:raises|fail|warns)\b|"
    r"\bassertThat\b|\bpanic!|\bshould\w*\s*\(",
)
SKIP_RE = re.compile(
    r"@(?:pytest\.mark\.)?skip|@unittest\.skip|\bskipTest\s*\(|\bpytest\.skip\s*\(|\b(?:it|describe|test)\.skip\s*\(|"
    r"\bx(?:it|describe|test)\s*\(|\bt\.Skip\w*\s*\(|@Disabled\b|@Ignore\b|#\[ignore\]|\.todo\s*\(",
)
# The start of a test case: `def test_x`, `it("...")`, `test("...")`, `func TestX`, `@Test`, `#[test]`.
TEST_START_RE = re.compile(
    r"^\s*(?:async\s+)?def\s+(test\w*)|^\s*(?:it|test)\s*\(\s*['\"`]([^'\"`]*)|^\s*func\s+(Test\w*)\s*\(|"
    r"^\s*@Test\b|^\s*#\[test\]|^\s*@Test\(",
)
# Unmistakable literal tautologies anchored at statement start (so string literals in test fixtures never match).
_LIT = r"(?:True|False|None|true|false|null|nil|undefined|-?\d+(?:\.\d+)?|\"[^\"\\]*\"|'[^'\\]*'|`[^`\\]*`)"
TAUTOLOGY_ASSERTION_RE = re.compile(
    r"^\s*(?:"
    r"assert\s+(?:True|not\s+False|[1-9]\d*|\"[^\"\\]+\"|'[^'\\]+')(?:\s*,\s*.*)?\s*;?\s*$"
    rf"|assert\s+(?P<pylit>{_LIT})\s*(?:==|is)\s*(?P=pylit)(?:\s*,\s*.*)?\s*;?\s*$"
    r"|(?:self\.)?assertTrue\s*\(\s*(?:True|true|1|not\s+False)\s*(?:,.*)?\)\s*;?\s*$"
    r"|(?:self\.)?assertFalse\s*\(\s*(?:False|false|0)\s*(?:,.*)?\)\s*;?\s*$"
    rf"|(?:self\.)?assert(?:Equal|Equals|Is|Same|StrictEqual)\s*\(\s*(?P<eqlit>{_LIT})\s*,\s*(?P=eqlit)\s*(?:,.*)?\)\s*;?\s*$"
    r"|(?:require|assert)\.True\s*\(\s*\w+\s*,\s*true\s*(?:,.*)?\)\s*;?\s*$"
    r"|(?:require|assert)\.False\s*\(\s*\w+\s*,\s*false\s*(?:,.*)?\)\s*;?\s*$"
    rf"|(?:require|assert)\.Equal\s*\(\s*\w+\s*,\s*(?P<golit>{_LIT})\s*,\s*(?P=golit)\s*(?:,.*)?\)\s*;?\s*$"
    r"|XCTAssertTrue\s*\(\s*true\s*(?:,.*)?\)\s*;?\s*$"
    r"|XCTAssertFalse\s*\(\s*false\s*(?:,.*)?\)\s*;?\s*$"
    rf"|#(?:expect|require)\s*\(\s*(?:true|(?P<swlit>{_LIT})\s*==\s*(?P=swlit))\s*\)\s*;?\s*$"
    r"|expect\s*\(\s*(?:true|1)\s*\)\s*\.\s*(?:toBeTruthy|toBeDefined)\s*\(\s*\)\s*;?\s*$"
    rf"|expect\s*\(\s*(?P<jslit>{_LIT})\s*\)\s*\.\s*(?:toBe|toEqual|toStrictEqual)\s*\(\s*(?P=jslit)\s*\)\s*;?\s*$"
    r"|assert!\s*\(\s*true\s*(?:,.*)?\)\s*;?\s*$"
    rf"|assert_eq!\s*\(\s*(?P<rslit>{_LIT})\s*,\s*(?P=rslit)\s*(?:,.*)?\)\s*;?\s*$"
    r")"
)
_EARLY_RETURN_RE = re.compile(r"^\s*return(?:\s+[^#\n]*)?\s*;?\s*$")
_SWIFT_HASH_MACRO_RE = re.compile(r"#(?:expect|require)\b")


def strip_code_comments(lines: Sequence[str]) -> list[str]:
    """Remove `#`, `//`, and `/* ... */` comments outside string literals, keeping line count and indentation.

    Preserves Rust attributes (`#[test]`, `#[ignore]`) and Swift Testing macros (`#expect`, `#require`)."""
    cleaned: list[str] = []
    in_block = False
    for line in lines:
        out: list[str] = []
        i, n = 0, len(line)
        quote: str | None = None
        while i < n:
            ch = line[i]
            if in_block:
                if line.startswith("*/", i):
                    in_block = False
                    i += 2
                else:
                    i += 1
                continue
            if quote is not None:
                out.append(ch)
                if ch == "\\" and i + 1 < n:
                    out.append(line[i + 1])
                    i += 2
                    continue
                if ch == quote:
                    quote = None
                i += 1
                continue
            if ch in ("'", '"', "`"):
                quote = ch
                out.append(ch)
                i += 1
                continue
            if line.startswith("//", i):
                break
            if line.startswith("/*", i):
                in_block = True
                i += 2
                continue
            if ch == "#":
                if line.startswith("#[", i) or _SWIFT_HASH_MACRO_RE.match(line, i):
                    out.append(ch)
                    i += 1
                    continue
                break
            out.append(ch)
            i += 1
        cleaned.append("".join(out))
    return cleaned


def is_tautology_assertion(line: str) -> bool:
    """Whether a comment-stripped line is an unmistakable literal tautology (`assert True`, `assertEqual(1, 1)`...)."""
    return bool(TAUTOLOGY_ASSERTION_RE.match(line))


def _active_body_lines(body: Sequence[str]) -> list[str]:
    """Lines of a comment-stripped test body up to any unconditional early `return` at its base indentation."""
    base_indent: int | None = None
    active: list[str] = []
    for line in body:
        stripped = line.strip()
        if not stripped:
            active.append(line)
            continue
        indent = len(line) - len(line.lstrip())
        if base_indent is None:
            base_indent = indent
        if indent == base_indent and _EARLY_RETURN_RE.match(line):
            break
        active.append(line)
    return active


def tests_without_assertions(text: str, added_lines: set[int] | None = None) -> list[str]:
    """The test cases in `text` with no real assertion in their active body: their names, or `line N`.

    With `added_lines` (1-based numbers of the lines the run added) only the cases whose first line it added."""
    stripped = strip_code_comments(text.splitlines())
    starts = [i for i, line in enumerate(stripped) if TEST_START_RE.search(line)]
    found = []
    for n, start in enumerate(starts):
        if added_lines is not None and start + 1 not in added_lines:
            continue
        end = starts[n + 1] if n + 1 < len(starts) else len(stripped)
        active = _active_body_lines(stripped[start + 1 : end])
        if not _assertion_lines(active):
            match = TEST_START_RE.search(stripped[start])
            name = next((g for g in match.groups() if g), None) if match else None
            found.append(name or f"line {start + 1}")  # persisted in the strength warnings: English
    return found


def tautology_assertions(text: str, added_lines: set[int] | None = None) -> list[str]:
    """Named test cases (or `line N`) in `text` that contain an unmistakable literal tautology assertion."""
    stripped = strip_code_comments(text.splitlines())
    starts = [i for i, line in enumerate(stripped) if TEST_START_RE.search(line)]
    if not starts:
        found = [f"line {i + 1}" for i, line in enumerate(stripped)
                 if (added_lines is None or i + 1 in added_lines) and is_tautology_assertion(line)]
        return found
    found = []
    for n, start in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else len(stripped)
        body = stripped[start + 1 : end]
        hit = any(
            (added_lines is None or (start + 1 + offset + 1) in added_lines) and is_tautology_assertion(line)
            for offset, line in enumerate(body)
        )
        if hit:
            match = TEST_START_RE.search(stripped[start])
            name = next((g for g in match.groups() if g), None) if match else None
            found.append(name or f"line {start + 1}")
    return found


def _case_lead_start(raw_lines: Sequence[str], start: int, prev_end: int) -> int:
    """Include consecutive comment/decorator lines immediately above a test start (e.g. `# AC1` above `def test_x`)."""
    idx = start
    while idx > prev_end:
        prev = raw_lines[idx - 1].strip()
        if prev.startswith(("#", "//", "/*", "*", "@", "#[")):
            idx -= 1
        else:
            break
    return idx


def criteria_mentions_by_case(text: str) -> tuple[dict[str, set[int]], dict[str, tuple[int, int, int]]]:
    """`(case_mentions, case_stats)` for each named test case in `text`.

    `case_mentions[name]` is the set of AC numbers mentioned in the test's leading comments, signature, or body.
    `case_stats[name]` is `(real_assertions, comparing_assertions, tautology_count)` on its active comment-stripped body.
    """
    raw = text.splitlines()
    stripped = strip_code_comments(raw)
    starts = [i for i, line in enumerate(stripped) if TEST_START_RE.search(line)]
    mentions: dict[str, set[int]] = {}
    stats: dict[str, tuple[int, int, int]] = {}
    prev_end = 0
    for n, start in enumerate(starts):
        match = TEST_START_RE.search(stripped[start])
        name = next((g for g in match.groups() if g), None) if match else None
        end = starts[n + 1] if n + 1 < len(starts) else len(stripped)
        if not name:
            prev_end = end
            continue
        lead = _case_lead_start(raw, start, prev_end)
        prev_end = end
        key, k = name, 2
        while key in mentions:
            key, k = f"{name}#{k}", k + 1
        mentions[key] = mentioned_criteria("\n".join(raw[lead:end]))
        active = _active_body_lines(stripped[start + 1 : end])
        taut_count = sum(1 for line in active if is_tautology_assertion(line))
        stats[key] = (len(_assertion_lines(active)), _comparing(active), taut_count)
    return mentions, stats


def has_any_real_assertion(text: str) -> bool:
    """Whether `text` contains at least one non-comment, non-tautology assertion."""
    return bool(_assertion_lines(strip_code_comments(text.splitlines())))


# An assertion that compares a value (equality, order, membership, an exception, a match) rather than only
# truth or existence (`assertTrue(x)`, `toBeTruthy()`, `assertIsNotNone`): replacing one by the other weakens a test.
COMPARING_ASSERTION_RE = re.compile(
    r"==|!=|<=|>=|\bassert\s+[^#\n]*(?:<|>|\bin\b|\bis\b)|"
    r"\bassert(?:Not)?(?:Equals?|AlmostEqual|CountEqual|DictEqual|ListEqual|SetEqual|TupleEqual|SequenceEqual|"
    r"MultiLineEqual|In|Is|IsInstance|Greater|GreaterEqual|Less|LessEqual|Regex|Raises|RaisesRegex|Warns|Same|"
    r"ArrayEquals|Throws|That)\b|"
    r"\.(?:toBe|toEqual|toStrictEqual|toThrow|toThrowError|toMatch|toMatchObject|toContain|toContainEqual|"
    r"toHaveLength|toHaveProperty|toHaveBeenCalledWith|toHaveBeenCalledTimes|toBeGreaterThan|toBeLessThan|"
    r"toBeCloseTo|rejects|resolves)\s*\(|"
    r"\bpytest\.raises\b|\b(?:require|assert)\.(?:Equal|NotEqual|Contains|ErrorIs|Len|Greater|Less|Panics)\b|"
    r"\bXCTAssert(?:Equal|NotEqual|Throws|GreaterThan|LessThan|Identical)\w*|\bassert_eq!|\bassert_ne!",
)


def _normalized(line: str) -> str:
    """An assertion line compared without its spacing or the kind of quotes: reformatting is not a change."""
    return "".join(line.split()).replace("'", '"').replace("`", '"')


def _assertion_lines(lines: Sequence[str]) -> list[str]:
    """The real (non-tautology) assertion lines among comment-stripped `lines`, normalized."""
    return [
        _normalized(line)
        for line in lines
        if ASSERTION_RE.search(line) and not is_tautology_assertion(line)
    ]


def _comparing(lines: Sequence[str]) -> int:
    """How many of comment-stripped `lines` are real (non-tautology) assertions that compare."""
    return sum(
        1
        for line in lines
        if ASSERTION_RE.search(line) and not is_tautology_assertion(line) and COMPARING_ASSERTION_RE.search(line)
    )


def _test_cases(text: str) -> tuple[dict[str, tuple[list[str], int]], int, bool]:
    """The normalized assertion lines and the number of assertions that compare of each named test case in `text`
    (`name` or `name#2` for a repeated name), the number of assertions of the whole text, and whether some test
    case has no name the rules can read (`@Test`, `#[test]`)."""
    lines = strip_code_comments(text.splitlines())
    starts = [i for i, line in enumerate(lines) if TEST_START_RE.search(line)]
    cases: dict[str, tuple[list[str], int]] = {}
    unnamed = False
    for n, start in enumerate(starts):
        match = TEST_START_RE.search(lines[start])
        name = next((g for g in match.groups() if g), None) if match else None
        if not name:
            unnamed = True
            continue
        end = starts[n + 1] if n + 1 < len(starts) else len(lines)
        key, k = name, 2
        while key in cases:
            key, k = f"{name}#{k}", k + 1
        body = _active_body_lines(lines[start + 1 : end])
        cases[key] = (_assertion_lines(body), _comparing(body))
    return cases, len(_assertion_lines(lines)), unnamed


def _kept(assertions: Sequence[str], where: set[str]) -> bool:
    """Every assertion line is still somewhere (`where`: the assertion lines of the run's test files now)."""
    return all(line in where for line in assertions)


def weakening(path: str, old_text: str, new_text: str | None, elsewhere: str = "") -> list[dict[str, object]]:
    """How the run weakened the tests of `path` that existed when it started (`old_text`; `new_text` None when the
    run deleted the file): each existing test that lost assertions or is gone, and new skips.

    Compared test by test (by name), so new tests in the same file do not hide them. A test that no longer exists
    under its name, or a deleted file, is not weakened when all its assertion lines are still in this file or in the
    run's other test files (`elsewhere`): it was renamed or moved. A file with a test case without a readable name
    is compared by its total of assertions."""
    old_cases, old_total, old_unnamed = _test_cases(old_text)
    where = set(
        _assertion_lines(strip_code_comments((new_text or "").splitlines()))
        + _assertion_lines(strip_code_comments(elsewhere.splitlines()))
    )
    if new_text is None:
        if _kept(_assertion_lines(strip_code_comments(old_text.splitlines())), where):
            return []  # moved: its assertions are in another test file of the run
        return [{"path": path, "kind": FILE_DELETED, "count": 1, "names": []}]
    new_cases, new_total, new_unnamed = _test_cases(new_text)
    found: list[dict[str, object]] = []
    if old_unnamed or new_unnamed:
        if old_total > new_total:
            found.append({"path": path, "kind": ASSERTIONS_REMOVED, "count": old_total - new_total, "names": []})
    else:
        lost = {name: len(lines) - len(new_cases[name][0]) for name, (lines, _) in old_cases.items()
                if name in new_cases and len(new_cases[name][0]) < len(lines)}
        if lost:
            found.append({"path": path, "kind": ASSERTIONS_REMOVED, "count": sum(lost.values()), "names": list(lost)})
        softened = {name: comparing - new_cases[name][1] for name, (_, comparing) in old_cases.items()
                    if name in new_cases and name not in lost and new_cases[name][1] < comparing}
        if softened:
            found.append({"path": path, "kind": ASSERTIONS_WEAKENED, "count": sum(softened.values()),
                          "names": list(softened)})
        gone = [name for name, (lines, _) in old_cases.items() if name not in new_cases and not _kept(lines, where)]
        if gone:
            found.append({"path": path, "kind": TESTS_REMOVED, "count": len(gone), "names": gone})
    old_clean = "\n".join(strip_code_comments(old_text.splitlines()))
    new_clean = "\n".join(strip_code_comments(new_text.splitlines()))
    skips = len(SKIP_RE.findall(new_clean)) - len(SKIP_RE.findall(old_clean))
    if skips > 0:
        found.append({"path": path, "kind": SKIPS_ADDED, "count": skips, "names": []})
    return found


def weakening_text(item: Mapping[str, object], *, translate: bool = False) -> str:
    """One weakened entry as the person reads it: English for the persisted reason, `translate` to show it."""
    t = tr if translate else (lambda text: text)
    path, count = item["path"], int(item["count"])  # type: ignore[call-overload]
    names = ", ".join(str(n) for n in item.get("names") or [])  # type: ignore[union-attr]
    kind = item["kind"]
    if kind == ASSERTIONS_REMOVED:
        text = (t(N_("{path}: one assertion fewer")) if count == 1 else t(N_("{path}: {count} assertions fewer"))).format(
            path=path, count=count
        )
        return text + (t(N_(" in {names}")).format(names=names) if names else t(N_(" than at the start")))
    if kind == ASSERTIONS_WEAKENED:
        text = (
            t(N_("{path}: an assertion that compared now only checks that something is true or exists"))
            if count == 1
            else t(N_("{path}: {count} assertions that compared now only check that something is true or exists"))
        ).format(path=path, count=count)
        return text + (t(N_(" in {names}")).format(names=names) if names else "")
    if kind == TESTS_REMOVED:
        return (t(N_("{path}: the test was removed: {names}")) if count == 1 else t(N_("{path}: the tests were removed: {names}"))).format(
            path=path, names=names
        )
    if kind == SKIPS_ADDED:
        return (t(N_("{path}: one new skipped test (skip)")) if count == 1 else t(N_("{path}: {count} new skipped tests (skip)"))).format(
            path=path, count=count
        )
    if kind == TAUTOLOGY_ASSERTIONS:
        text = (
            t(N_("{path}: one tautology assertion"))
            if count == 1
            else t(N_("{path}: {count} tautology assertions"))
        ).format(path=path, count=count)
        return text + (t(N_(" in {names}")).format(names=names) if names else "")
    if kind == NO_ASSERTIONS_ON_LOAD:
        text = t(N_("{path}: fails to load on baseline and has no real assertions")).format(path=path)
        return text + (t(N_(" in {names}")).format(names=names) if names else "")
    return t(N_("{path}: test file deleted")).format(path=path)
