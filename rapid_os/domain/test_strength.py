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

This module is pure: the judgement of a recorded `tests_strength` payload, its validation and the lines shown to
the person. The baseline run lives in `rapid_os.orchestration.falsification`."""

from __future__ import annotations

import re
from typing import Iterable, Mapping, Sequence

STRENGTH_LABEL = "tests_strength"
STRENGTH_CODE = "RAPID1467"
TEST_STRENGTH_RULESET_VERSION = 5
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
    return payload


def _clip(text: object, limit: int = MAX_TEXT) -> str:
    value = " ".join(str(text).split())
    return value if len(value) <= limit else value[: limit - 1] + "…"


def validate_strength_payload(raw: object) -> dict[str, object]:
    """The `strength` field of a `tests_strength` command_result, normalized; ValueError when it is not one."""
    if not isinstance(raw, Mapping):
        raise ValueError("Payload field 'command_result.strength' must be a JSON object.")
    unknown = set(raw) - {"status", "files", "criteria", "warnings", "message"}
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
    return strength_payload(status, files=files, criteria=criteria, warnings=warnings, message=message)


def strength_judgement(strength: Mapping[str, object], tests_gate: str = "gate.tests") -> tuple[str, str]:
    """`(verdict, reason)` of a recorded strength check: verdict is pass, fail, unverified or not_applicable."""
    status = strength.get("status")
    message = str(strength.get("message") or "")
    accept = f'rapid check --gate {tests_gate} --accept-weak-tests "MOTIVO"'
    if status == STATUS_UNAVAILABLE:
        return "not_applicable", message or "No hay árbol de partida donde ejecutar los tests sin la implementación."
    if status == STATUS_INCONCLUSIVE:
        return "unverified", (
            f"{STRENGTH_CODE} No se pudo saber si los tests del run fallan sin la implementación: {message} "
            f"Arregla lo que impide ejecutarlos y repite `rapid check --gate {tests_gate}`, o que una persona "
            f"acepte los tests como están en su terminal: `{accept}`."
        ).replace("  ", " ")
    files = list(strength.get("files") or [])  # type: ignore[arg-type]
    criteria = list(strength.get("criteria") or [])  # type: ignore[arg-type]
    problems = []
    if not files:
        problems.append("el run no añadió ni cambió ningún archivo de test")
    hollow = [str(f["path"]) for f in files if f["outcome"] == HOLLOW]
    if hollow:
        problems.append(
            f"{', '.join(hollow)} {'pasa' if len(hollow) == 1 else 'pasan'} también sin la implementación (no prueba"
            f"{'' if len(hollow) == 1 else 'n'} el cambio)"
        )
    untested = [str(c["id"]) for c in criteria if c["status"] == UNTESTED]
    if untested and files:
        problems.append(f"ningún test nombra {', '.join(untested)}")
    hollow_criteria = [str(c["id"]) for c in criteria if c["status"] == HOLLOW]
    if hollow_criteria:
        problems.append(f"{', '.join(hollow_criteria)} solo {'lo cubren' if len(hollow_criteria) == 1 else 'los cubren'} tests huecos")
    if not problems:
        proved = sum(1 for c in criteria if c["status"] == PROVED)
        return "pass", (
            f"Los {len(files)} archivos de test del run fallan sin la implementación"
            + (f" y cubren los {proved} criterios de aceptación." if criteria else ".")
        )
    return "fail", (
        f"{STRENGTH_CODE} Los tests del run no demuestran el cambio: {'; '.join(problems)}. Escribe tests que "
        "fallen sin la implementación y que nombren el criterio que cubren (AC1, AC2...: `test_ac1_...` o un "
        f"comentario), y repite `rapid check --gate {tests_gate}`. Si una persona acepta los tests como están, lo "
        f"decide en su terminal: `{accept}`."
    )


_OUTCOME_TEXT = {
    FALSIFIES: "falla sin la implementación",
    FAILS_TO_LOAD: "falla sin la implementación (no carga: prueba código nuevo)",
    UNATTRIBUTED: "los tests fallan sin la implementación (el runner no dice cuál)",
    HOLLOW: "HUECO: pasa también sin la implementación",
}


def strength_lines(
    strength: Mapping[str, object], criteria_texts: Sequence[str] = (), evidence_id: str | None = None,
    accepted: Mapping[str, str] | None = None,
) -> list[str]:
    """What the person reads before approving: each criterion with the tests that cover it, each test file, and
    the warnings. Plain ASCII markers ([ok], [X]) so any terminal shows them."""
    verdict, reason = strength_judgement(strength)
    where = f" ({evidence_id})" if evidence_id else ""
    headline = {
        "pass": "los tests fallan sin la implementación",
        "fail": "hay tests que no demuestran el cambio",
        "unverified": "no se pudo comprobar",
        "not_applicable": "no aplica",
    }[verdict]
    lines = [f"Fuerza de los tests{where}: {headline}"]
    if verdict in ("unverified", "not_applicable"):
        lines.append(f"  {strength.get('message') or reason}")
    files = {str(f["path"]): str(f["outcome"]) for f in strength.get("files") or []}  # type: ignore[union-attr]
    for index, item in enumerate(strength.get("criteria") or []):  # type: ignore[union-attr]
        text = criteria_texts[index] if index < len(criteria_texts) else ""
        label = f"{item['id']} {_clip(text, 60)}".rstrip()
        if item["status"] == PROVED:
            proving = [p for p in item["files"] if files.get(p) in PROVING_OUTCOMES]
            only_load = all(files.get(p) == FAILS_TO_LOAD for p in proving)
            how = "falla sin la implementación" + (" (solo porque no carga)" if only_load else "")
            lines.append(f"  [ok] {label}: {how} ({', '.join(proving)})")
        elif item["status"] == HOLLOW:
            lines.append(f"  [X]  {label}: solo tests huecos, pasan sin la implementación ({', '.join(item['files'])})")
        else:
            lines.append(f"  [X]  {label}: ningún test lo nombra")
    if files:
        lines.append("  Archivos de test del run:")
        for path, outcome in files.items():
            mark = "[X] " if outcome == HOLLOW else "[ok]"
            lines.append(f"    {mark} {path}: {_OUTCOME_TEXT[outcome]}")
    for warning in strength.get("warnings") or []:  # type: ignore[union-attr]
        lines.append(f"  Aviso: {warning}")
    if accepted:
        lines.append(f"  Aceptados como están por {accepted['reviewer']}: «{accepted['reason']}»")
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
    """The test cases in `text` with no assertion in their body (a heuristic): their names, or `línea N`.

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
            found.append(name or f"línea {start + 1}")
    return found


def diff_warnings(path: str, removed: Sequence[str], added: Sequence[str]) -> list[str]:
    """Warnings from the lines the run removed and added in a test file: fewer assertions, new skips."""
    warnings = []
    lost = sum(1 for line in removed if ASSERTION_RE.search(line)) - sum(1 for line in added if ASSERTION_RE.search(line))
    if lost > 0:
        warnings.append(f"{path}: {lost} {'aserción menos' if lost == 1 else 'aserciones menos'} que al empezar")
    skips = sum(1 for line in added if SKIP_RE.search(line)) - sum(1 for line in removed if SKIP_RE.search(line))
    if skips > 0:
        warnings.append(f"{path}: {skips} {'test saltado nuevo' if skips == 1 else 'tests saltados nuevos'} (skip)")
    return warnings
