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
# rules and shows them as warnings.
WEAKENED_TESTS_RULESET_VERSION = 6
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

# How the run weakened the tests that existed when it started (`strength.weakened[].kind`).
ASSERTIONS_REMOVED = "assertions_removed"
ASSERTIONS_WEAKENED = "assertions_weakened"
TESTS_REMOVED = "tests_removed"
SKIPS_ADDED = "skips_added"
FILE_DELETED = "file_deleted"
WEAKENING_KINDS = (ASSERTIONS_REMOVED, ASSERTIONS_WEAKENED, TESTS_REMOVED, SKIPS_ADDED, FILE_DELETED)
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


def judge_criteria(
    total: int, outcomes: Mapping[str, str], mentions: Mapping[str, Iterable[int]]
) -> list[dict[str, object]]:
    """The status of each of the `total` criteria from the outcome of each judged file and the ids it names."""
    criteria = []
    for number in range(1, total + 1):
        files = sorted(path for path, named in mentions.items() if number in set(named) and path in outcomes)
        if any(outcomes[path] in PROVING_OUTCOMES for path in files):
            status = PROVED
        elif files:
            status = HOLLOW
        else:
            status = UNTESTED
        criteria.append({"id": criterion_id(number - 1), "status": status, "files": files})
    return criteria


def strength_payload(
    status: str,
    *,
    files: Sequence[Mapping[str, str]] = (),
    criteria: Sequence[Mapping[str, object]] = (),
    warnings: Sequence[str] = (),
    message: str | None = None,
    weakened: Sequence[Mapping[str, object]] = (),
) -> dict[str, object]:
    payload: dict[str, object] = {
        "status": status,
        "files": [{"path": str(f["path"]), "outcome": str(f["outcome"])} for f in files],
        "criteria": [
            {"id": str(c["id"]), "status": str(c["status"]), "files": [str(p) for p in c.get("files", [])]}  # type: ignore[union-attr]
            for c in criteria
        ],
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
    return payload


def _clip(text: object, limit: int = MAX_TEXT) -> str:
    value = " ".join(str(text).split())
    return value if len(value) <= limit else value[: limit - 1] + "…"


def validate_strength_payload(raw: object) -> dict[str, object]:
    """The `strength` field of a `tests_strength` command_result, normalized; ValueError when it is not one."""
    if not isinstance(raw, Mapping):
        raise ValueError("Payload field 'command_result.strength' must be a JSON object.")
    unknown = set(raw) - {"status", "files", "criteria", "warnings", "message", "weakened"}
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
        if (
            not isinstance(item, Mapping)
            or set(item) != {"id", "status", "files"}
            or not isinstance(item["id"], str)
            or not re.fullmatch(r"AC\d{1,3}", item["id"])
            or item["status"] not in CRITERION_STATUSES
            or not isinstance(item["files"], list)
            or any(not isinstance(p, str) for p in item["files"])
        ):
            raise ValueError(f"Invalid 'command_result.strength.criteria' entry: {item!r}.")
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
    return strength_payload(status, files=files, criteria=criteria, warnings=warnings, message=message,
                            weakened=weakened)


def strength_judgement(
    strength: Mapping[str, object], tests_gate: str = "gate.tests", *, weakening_blocks: bool = True
) -> tuple[str, str]:
    """`(verdict, reason)` of a recorded strength check: verdict is pass, fail, unverified or not_applicable.

    The reason is persisted in the eval report, so it is English whatever the language.
    `weakening_blocks` is False for a run of ruleset 5, where weakened tests are only warnings."""
    status = strength.get("status")
    message = str(strength.get("message") or "")
    accept = f'rapid check --gate {tests_gate} --accept-weak-tests "REASON"'
    weakened = [weakening_text(w) for w in strength.get("weakened") or []] if weakening_blocks else []  # type: ignore[union-attr]
    weak_problem = f"it weakened tests that already existed ({'; '.join(weakened)})" if weakened else ""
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
        fix = (fix + ", and g" if fix else "G") + "ive back to the existing tests what you took from them"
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
    accepted: Mapping[str, str] | None = None, *, weakening_blocks: bool = True,
) -> list[str]:
    """What the person reads before approving: each criterion with the tests that cover it, each test file, and
    the warnings. Plain ASCII markers ([ok], [X]) so any terminal shows them."""
    verdict, reason = strength_judgement(strength, weakening_blocks=weakening_blocks)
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
        label = f"{item['id']} {_clip(text, 60)}".rstrip()
        if item["status"] == PROVED:
            proving = [p for p in item["files"] if files.get(p) in PROVING_OUTCOMES]
            only_load = all(files.get(p) == FAILS_TO_LOAD for p in proving)
            how = tr("fails without the implementation") + (tr(" (only because it does not load)") if only_load else "")
            lines.append(f"  [ok] {label}: {how} ({', '.join(proving)})")
        elif item["status"] == HOLLOW:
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
    weakened = strength.get("weakened") or []
    if weakened and weakening_blocks:
        lines.append(tr("  Tests that already existed, weakened by the run:"))
        for item in weakened:  # type: ignore[union-attr]
            lines.append(f"    [X]  {weakening_text(item, translate=True)}")
    for warning in strength.get("warnings") or []:  # type: ignore[union-attr]
        lines.append(tr("  Warning: {warning}").format(warning=warning))
    if weakened and not weakening_blocks:  # ruleset 5: the run keeps the rules it started with
        for item in weakened:  # type: ignore[union-attr]
            lines.append(tr("  Warning: {warning}").format(warning=weakening_text(item, translate=True)))
    if accepted:
        lines.append(
            tr("  Accepted as they are by {reviewer}: «{reason}»").format(
                reviewer=accepted["reviewer"], reason=accepted["reason"]
            )
        )
    return lines


# Static signals (warnings only: they never decide the gate).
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


def tests_without_assertions(text: str, added_lines: set[int] | None = None) -> list[str]:
    """The test cases in `text` with no assertion in their body (a heuristic): their names, or `line N`.

    With `added_lines` (1-based numbers of the lines the run added) only the cases whose first line it added."""
    lines = text.splitlines()
    starts = [i for i, line in enumerate(lines) if TEST_START_RE.search(line)]
    found = []
    for n, start in enumerate(starts):
        if added_lines is not None and start + 1 not in added_lines:
            continue
        end = starts[n + 1] if n + 1 < len(starts) else len(lines)
        body = "\n".join(lines[start:end])
        if not ASSERTION_RE.search(body.split("\n", 1)[1] if "\n" in body else ""):
            match = TEST_START_RE.search(lines[start])
            name = next((g for g in match.groups() if g), None) if match else None
            found.append(name or f"line {start + 1}")  # persisted in the strength warnings: English
    return found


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
    """The assertion lines among `lines`, normalized."""
    return [_normalized(line) for line in lines if ASSERTION_RE.search(line)]


def _comparing(lines: Sequence[str]) -> int:
    """How many of `lines` (as written, before normalizing) are assertions that compare."""
    return sum(1 for line in lines if ASSERTION_RE.search(line) and COMPARING_ASSERTION_RE.search(line))


def _test_cases(text: str) -> tuple[dict[str, tuple[list[str], int]], int, bool]:
    """The normalized assertion lines and the number of assertions that compare of each named test case in `text`
    (`name` or `name#2` for a repeated name), the number of assertions of the whole text, and whether some test
    case has no name the rules can read (`@Test`, `#[test]`)."""
    lines = text.splitlines()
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
        body = lines[start + 1:end]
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
    where = set(_assertion_lines((new_text or "").splitlines()) + _assertion_lines(elsewhere.splitlines()))
    if new_text is None:
        if _kept(_assertion_lines(old_text.splitlines()), where):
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
    skips = len(SKIP_RE.findall(new_text)) - len(SKIP_RE.findall(old_text))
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
    return t(N_("{path}: test file deleted")).format(path=path)
