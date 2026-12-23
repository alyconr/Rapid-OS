from dataclasses import dataclass
from enum import Enum
import json
from pathlib import Path
import re
from typing import Iterable, Mapping

from rapid_os.domain.capabilities import (
    CANONICAL_CAPABILITY_IDS,
    CapabilityRequirement,
    CapabilityRequirementResolver,
    validate_capability_id,
)
from rapid_os.domain.evidence import (
    EvidenceError,
    EvidenceKind,
    InvalidEvidenceReferenceError,
    RunEvidence,
    compute_evidence_set_digest,
    parse_evidence_ordinal,
    validate_evidence_id,
)
from rapid_os.domain.execution import (
    ExecutionContract,
    ExecutionError,
    GateDisposition,
    GateKind,
    GateRequirement,
    GateState,
    RunState,
    RunStatus,
    TaskState,
    TaskStatus,
    validate_run_id,
    verify_run_state_against_contract,
)
from rapid_os.domain.harnesses import HarnessCapabilityError
from rapid_os.domain.policy import sha256_canonical_json
from rapid_os.domain.test_strength import (
    HARDENED_STRENGTH_RULESET_VERSION,
    STRENGTH_ACCEPTED,
    STRENGTH_CODE,
    STRENGTH_LABEL,
    TEST_STRENGTH_RULESET_VERSION,
    WEAKENED_TESTS_RULESET_VERSION,
    strength_judgement,
)


EVALUATION_REPORT_SCHEMA_VERSION = 1
SUPPORTED_RULESET_VERSIONS: tuple[int, ...] = (1, 2, 3, 4, 5, 6, 7)
BEHAVIORAL_RULESET_VERSION = 7
# From ruleset 4 each evidence record carries the digest of the one before it (RAPID1452 when the chain breaks).
# Its behavioral rules are those of ruleset 3.
CHAINED_EVIDENCE_RULESET_VERSION = 4
# Ruleset 5 adds the strength of the tests (rapid_os.domain.test_strength): the rules of ruleset 3, the evidence chain
# of ruleset 4, and rule.gate.test_strength.v1. Ruleset 6 replaces it with rule.gate.test_strength.v2: a run that
# weakened the tests that already existed is blocked too. Ruleset 7 replaces it with rule.gate.test_strength.v3:
# tautology assertions, assertionless `fails_to_load` files, and per-case hollow ACs also block.
# The ruleset of a run whose contract does not record one (created before ruleset 3).
LEGACY_RULESET_VERSION = 2

# The producer of every check Rapid OS runs itself; only it can satisfy a test gate in ruleset 3.
CHECK_PRODUCER = "rapid:check"
# The start of the reason of a strength assertion that a new `rapid check --gate gate.tests` settles.
STRENGTH_RECHECK = f"{STRENGTH_CODE} The strength of the tests was not checked on"
# The same start in the eval reports written before the reasons were in English.
LEGACY_STRENGTH_RECHECK = f"{STRENGTH_CODE} La fuerza de los tests no se comprobó sobre"
# Who wrote a review (`payload.via`): `rapid approve`, or `rapid finish` accepting another test command.
# `rapid evidence add` refuses it, so in ruleset 3 only those commands can satisfy a human gate.
APPROVE_VIA = "rapid:approve"
FINISH_VIA = "rapid:finish"

SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")
ASSERTION_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
EVAL_REPORT_FILE_RE = re.compile(r"^(?P<num>\d{4,})\.json$")

ASSERTION_CATEGORIES = frozenset(
    {
        "lifecycle",
        "task",
        "gate",
        "capability",
    }
)

NON_OBSERVABLE_CAPABILITY_IDS = frozenset(
    {
        "context.consume",
        "repository.read",
    }
)

TASK_EVIDENCE_KINDS = frozenset(
    {
        EvidenceKind.COMMAND_RESULT,
        EvidenceKind.TEST_RESULT,
        EvidenceKind.FILE_CHANGE,
        EvidenceKind.GIT_RESULT,
        EvidenceKind.TOOL_INVOCATION,
        EvidenceKind.DELEGATION,
        EvidenceKind.ARTIFACT,
    }
)

REVIEW_GATE_KIND_TO_REVIEW_TYPE: Mapping[GateKind, str] = {
    GateKind.PEER_REVIEW: "peer",
    GateKind.SECURITY_REVIEW: "security",
    GateKind.MIGRATION_REVIEW: "migration",
    GateKind.MANUAL_APPROVAL: "manual",
    GateKind.FINAL_VERIFICATION: "final",
}

HUMAN_GATE_KINDS: frozenset[GateKind] = frozenset(
    REVIEW_GATE_KIND_TO_REVIEW_TYPE.keys()
)


class EvaluationError(ValueError):
    """Base domain error for Phase 6 Behavioral Evaluation operations (RAPID1221-RAPID1239)."""

    default_code = "RAPID1221"

    def __init__(
        self,
        message: str,
        *,
        code: str | None = None,
        path: Path | str | None = None,
    ):
        super().__init__(message)
        self.code = code or self.default_code
        self.path = path


class InvalidEvaluationReportError(EvaluationError):
    default_code = "RAPID1221"


class EvaluationReportDigestMismatchError(EvaluationError):
    default_code = "RAPID1222"


class EvaluationBindingMismatchError(EvaluationError):
    default_code = "RAPID1223"


class UnsafeEvaluationPathError(EvaluationError):
    default_code = "RAPID1224"


class EvaluationUnverifiedError(EvaluationError):
    default_code = "RAPID1225"


class EvaluationFailedError(EvaluationError):
    default_code = "RAPID1226"


class EvaluationReportNotFoundError(EvaluationError):
    default_code = "RAPID1228"


class EvaluationOverwriteError(EvaluationError):
    default_code = "RAPID1229"


def _validate_sha256(
    value: object,
    label: str,
    error_cls=InvalidEvaluationReportError,
) -> str:
    if not isinstance(value, str) or not SHA256_HEX_RE.match(value):
        raise error_cls(
            f"Invalid {label} '{value}': must be a 64-character lowercase hex SHA-256 digest."
        )
    return value


def format_eval_report_file_name(revision: int) -> str:
    """Format 1-based evaluation report revision as `0001.json`, `0002.json`, ..."""
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
        raise InvalidEvaluationReportError(
            f"Invalid evaluation report revision '{revision}': must be a positive integer."
        )
    return f"{revision:04d}.json"


def is_canonical_eval_report_file_name(name: str) -> bool:
    """Return True if `name` is a canonical evaluation report filename (`0001.json`, ...)."""
    if not isinstance(name, str):
        return False
    match = EVAL_REPORT_FILE_RE.match(name)
    if not match:
        return False
    raw = match.group("num")
    num = int(raw)
    return num >= 1 and raw == f"{num:04d}"


def parse_eval_report_revision(name_or_rev: object) -> int:
    if isinstance(name_or_rev, int) and not isinstance(name_or_rev, bool):
        if name_or_rev < 1:
            raise InvalidEvaluationReportError(
                f"Invalid evaluation report revision '{name_or_rev}': must be >= 1."
            )
        return name_or_rev
    if isinstance(name_or_rev, str):
        cleaned = name_or_rev.strip()
        if cleaned.endswith(".json"):
            if not is_canonical_eval_report_file_name(cleaned):
                raise InvalidEvaluationReportError(
                    f"Invalid evaluation report filename '{name_or_rev}'."
                )
            return int(cleaned[:-5])
        if cleaned.isdigit():
            rev = int(cleaned)
            if rev >= 1:
                return rev
    raise InvalidEvaluationReportError(
        f"Invalid evaluation report revision '{name_or_rev}'."
    )


@dataclass(frozen=True)
class BehavioralRule:
    id: str
    category: str
    version: int
    description: str

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "category": self.category,
            "version": self.version,
            "description": self.description,
        }


DEFAULT_BEHAVIORAL_RULESET_V1: tuple[BehavioralRule, ...] = (
    BehavioralRule(
        id="rule.run.lifecycle.v1",
        category="lifecycle",
        version=1,
        description="Run status FINISHED is PASS; FAILED or CANCELLED is FAIL; PREPARED, ACTIVE, or BLOCKED is UNVERIFIED.",
    ),
    BehavioralRule(
        id="rule.task.evidence.v1",
        category="task",
        version=1,
        description="Tasks in DONE require at least one non-failing execution evidence item linked via task_ids; SKIPPED tasks are NOT_APPLICABLE; incomplete tasks are UNVERIFIED.",
    ),
    BehavioralRule(
        id="rule.gate.disposition.v1",
        category="gate",
        version=1,
        description="Pending gates are always UNVERIFIED; waived gates are WAIVED; acknowledged gates require valid gate-specific evidence to PASS and remain UNVERIFIED without evidence.",
    ),
    BehavioralRule(
        id="rule.gate.implementation_tests.v1",
        category="gate",
        version=1,
        description="IMPLEMENTATION_TESTS gates require ACKNOWLEDGED disposition plus artifact-backed TEST_RESULT evidence with exit_code == 0 and failed == 0.",
    ),
    BehavioralRule(
        id="rule.gate.baseline_check.v1",
        category="gate",
        version=1,
        description="BASELINE_CHECK gates require ACKNOWLEDGED disposition plus artifact-backed COMMAND_RESULT or TEST_RESULT evidence with exit_code == 0 (and failed == 0 for TEST_RESULT).",
    ),
    BehavioralRule(
        id="rule.gate.workspace_isolation.v1",
        category="gate",
        version=1,
        description="WORKSPACE_ISOLATION gates require ACKNOWLEDGED disposition plus WORKSPACE evidence with mode == 'isolated'.",
    ),
    BehavioralRule(
        id="rule.gate.review.v1",
        category="gate",
        version=1,
        description="Review gates require ACKNOWLEDGED disposition plus REVIEW evidence matching review_type with outcome == 'approved' (changes_requested or rejected produces FAIL).",
    ),
    BehavioralRule(
        id="rule.gate.multi_evidence_conservative.v1",
        category="gate",
        version=1,
        description="When multiple evidence items apply to a gate, any explicit failure dominates passing evidence (any FAIL -> FAIL, else any PASS -> PASS, else UNVERIFIED).",
    ),
    BehavioralRule(
        id="rule.capability.observation.v1",
        category="capability",
        version=1,
        description="Observable required capabilities must be backed by matching non-failing evidence; context.consume and repository.read are NOT_APPLICABLE in Evidence Engine v1.",
    ),
    BehavioralRule(
        id="rule.verdict.precedence.v1",
        category="verdict",
        version=1,
        description="Overall verdict precedence: lifecycle FAIL or any required FAIL -> FAIL; else any required UNVERIFIED -> UNVERIFIED; else any required WAIVED -> PASS_WITH_WAIVERS; else PASS.",
    ),
)

DEFAULT_BEHAVIORAL_RULESET_V2: tuple[BehavioralRule, ...] = (
    BehavioralRule(
        id="rule.run.lifecycle.v1",
        category="lifecycle",
        version=1,
        description="Run status FINISHED is PASS; FAILED or CANCELLED is FAIL; PREPARED, ACTIVE, or BLOCKED is UNVERIFIED.",
    ),
    BehavioralRule(
        id="rule.task.evidence.v2",
        category="task",
        version=2,
        description="Tasks in DONE require at least one non-failing execution evidence item linked via task_ids; expected failure evidence confirming reproduction does not count as failing; SKIPPED tasks are NOT_APPLICABLE; incomplete tasks are UNVERIFIED.",
    ),
    BehavioralRule(
        id="rule.task.reproduction.v2",
        category="task",
        version=2,
        description="Expected failure evidence (expectation='fail') generates a reproduction assertion in PASS if exit_code != 0 or failed > 0, and in FAIL otherwise.",
    ),
    BehavioralRule(
        id="rule.gate.disposition.v1",
        category="gate",
        version=1,
        description="Pending gates are always UNVERIFIED; waived gates are WAIVED; acknowledged gates require valid gate-specific evidence to PASS and remain UNVERIFIED without evidence.",
    ),
    BehavioralRule(
        id="rule.gate.implementation_tests.v2",
        category="gate",
        version=2,
        description="IMPLEMENTATION_TESTS gates require ACKNOWLEDGED disposition plus artifact-backed TEST_RESULT evidence with exit_code == 0 and failed == 0 (evidence with expectation='fail' does not apply).",
    ),
    BehavioralRule(
        id="rule.gate.baseline_check.v2",
        category="gate",
        version=2,
        description="BASELINE_CHECK gates require ACKNOWLEDGED disposition plus artifact-backed COMMAND_RESULT or TEST_RESULT evidence with exit_code == 0 (and failed == 0 for TEST_RESULT; evidence with expectation='fail' does not apply).",
    ),
    BehavioralRule(
        id="rule.gate.workspace_isolation.v1",
        category="gate",
        version=1,
        description="WORKSPACE_ISOLATION gates require ACKNOWLEDGED disposition plus WORKSPACE evidence with mode == 'isolated'.",
    ),
    BehavioralRule(
        id="rule.gate.review.v2",
        category="gate",
        version=2,
        description="Human review gates require ACKNOWLEDGED disposition plus approved REVIEW evidence produced by 'user', 'ci:*', or 'external:*'; review evidence produced by 'harness:*' leaves human gates UNVERIFIED.",
    ),
    BehavioralRule(
        id="rule.gate.multi_evidence_conservative.v1",
        category="gate",
        version=1,
        description="When multiple evidence items apply to a gate, any explicit failure dominates passing evidence (any FAIL -> FAIL, else any PASS -> PASS, else UNVERIFIED).",
    ),
    BehavioralRule(
        id="rule.capability.observation.v2",
        category="capability",
        version=2,
        description="Observable required capabilities must be backed by matching non-failing evidence (confirmed reproduction failures do not count as failing); context.consume and repository.read are NOT_APPLICABLE in Evidence Engine v1.",
    ),
    BehavioralRule(
        id="rule.verdict.precedence.v1",
        category="verdict",
        version=1,
        description="Overall verdict precedence: lifecycle FAIL or any required FAIL -> FAIL; else any required UNVERIFIED -> UNVERIFIED; else any required WAIVED -> PASS_WITH_WAIVERS; else PASS.",
    ),
)

_V3_REPLACED_RULES: Mapping[str, BehavioralRule] = {
    "rule.gate.implementation_tests.v2": BehavioralRule(
        id="rule.gate.implementation_tests.v3",
        category="gate",
        version=3,
        description="IMPLEMENTATION_TESTS gates require ACKNOWLEDGED disposition plus artifact-backed TEST_RESULT evidence with exit_code == 0 and failed == 0, produced by 'rapid:check', with counted == true or test_command == true, passed + failed > 0 when counted, and a recorded tree; any other passing evidence leaves the gate UNVERIFIED (evidence with expectation='fail' does not apply).",
    ),
    "rule.gate.baseline_check.v2": BehavioralRule(
        id="rule.gate.baseline_check.v3",
        category="gate",
        version=3,
        description="BASELINE_CHECK gates require ACKNOWLEDGED disposition plus evidence that satisfies rule.gate.implementation_tests.v3; a COMMAND_RESULT or any other passing evidence leaves the gate UNVERIFIED (exit_code != 0 or failed > 0 is FAIL).",
    ),
    "rule.gate.review.v2": BehavioralRule(
        id="rule.gate.review.v3",
        category="gate",
        version=3,
        description="Human review gates require ACKNOWLEDGED disposition plus approved REVIEW evidence produced by 'user' and written by 'rapid approve' (payload via == 'rapid:approve'); any other review leaves human gates UNVERIFIED (changes_requested or rejected produces FAIL).",
    ),
}

DEFAULT_BEHAVIORAL_RULESET_V3: tuple[BehavioralRule, ...] = tuple(
    _V3_REPLACED_RULES.get(rule.id, rule) for rule in DEFAULT_BEHAVIORAL_RULESET_V2
)

TEST_STRENGTH_RULE = BehavioralRule(
    id="rule.gate.test_strength.v1",
    category="gate",
    version=1,
    description=(
        "A run whose contract records test_strength_criteria (ruleset 5: feature, bugfix or hardening with a required "
        "IMPLEMENTATION_TESTS gate) requires a 'tests_strength' command_result produced by 'rapid:check' after the "
        "gate's latest passing test run and on its tree: every new or changed test file must fail on the tree the run "
        "started from (start_head) and every acceptance criterion AC1..ACn must be named by such a file. A hollow "
        "test file, no test file, or a criterion without a failing test is FAIL; an inconclusive check or no check is "
        "UNVERIFIED; a run without a start commit is NOT_APPLICABLE; a person's acceptance after the check (review "
        "with accepts 'test_strength' via 'rapid:check' by 'user') or a waived test gate is WAIVED."
    ),
)

DEFAULT_BEHAVIORAL_RULESET_V5: tuple[BehavioralRule, ...] = DEFAULT_BEHAVIORAL_RULESET_V3 + (TEST_STRENGTH_RULE,)

TEST_STRENGTH_RULE_V2 = BehavioralRule(
    id="rule.gate.test_strength.v2",
    category="gate",
    version=2,
    description=(
        "rule.gate.test_strength.v1, and the tests that existed when the run started must not be weaker: an existing "
        "test (by name) with fewer assertion lines, or fewer assertions that compare a value, an existing test whose "
        "assertion lines are no longer in any test file of the run, more skips, or a deleted test file whose "
        "assertions are nowhere else (the 'weakened' entries of the 'tests_strength' check) is FAIL, also when the "
        "check is otherwise inconclusive. A person's acceptance after the check is WAIVED, as in v1."
    ),
)

DEFAULT_BEHAVIORAL_RULESET_V6: tuple[BehavioralRule, ...] = DEFAULT_BEHAVIORAL_RULESET_V3 + (TEST_STRENGTH_RULE_V2,)

TEST_STRENGTH_RULE_V3 = BehavioralRule(
    id="rule.gate.test_strength.v3",
    category="gate",
    version=3,
    description=(
        "rule.gate.test_strength.v2, hardened against static and file-umbrella bypasses: comments and dead code after "
        "an unconditional top-level return are ignored when counting assertions, literal tautologies ('assert True', "
        "'assertEqual(1, 1)', ...) and 'fails_to_load' test files without real assertions block (FAIL), and per-test "
        "failure attribution marks criteria covered only by non-comparing baseline-passing test cases as hollow (FAIL). "
        "A person's acceptance after the check is WAIVED, as in v1 and v2."
    ),
)

DEFAULT_BEHAVIORAL_RULESET_V7: tuple[BehavioralRule, ...] = DEFAULT_BEHAVIORAL_RULESET_V3 + (TEST_STRENGTH_RULE_V3,)

BEHAVIORAL_RULESETS: Mapping[int, tuple[BehavioralRule, ...]] = {
    1: DEFAULT_BEHAVIORAL_RULESET_V1,
    2: DEFAULT_BEHAVIORAL_RULESET_V2,
    3: DEFAULT_BEHAVIORAL_RULESET_V3,
    4: DEFAULT_BEHAVIORAL_RULESET_V3,
    5: DEFAULT_BEHAVIORAL_RULESET_V5,
    6: DEFAULT_BEHAVIORAL_RULESET_V6,
    7: DEFAULT_BEHAVIORAL_RULESET_V7,
}

DEFAULT_BEHAVIORAL_RULESET: tuple[BehavioralRule, ...] = DEFAULT_BEHAVIORAL_RULESET_V3


def is_deploy_verify_label(label: object) -> bool:
    """Whether a check's command label is `rapid deploy verify` (`rapid.exe` on Windows, any extra flags)."""
    if not isinstance(label, str):
        return False
    tokens = label.split()
    if len(tokens) < 3 or tokens[0].lower() not in ("rapid", "rapid.exe"):
        return False
    return tokens[1:3] == ["deploy", "verify"]


def contract_ruleset_version(contract: object) -> int:
    """The ruleset a run is evaluated with: the one its contract records, or 2 for older runs."""
    recorded = getattr(contract, "ruleset_version", None)
    return recorded if recorded in SUPPORTED_RULESET_VERSIONS else LEGACY_RULESET_VERSION


def weakened_tests_block(contract: object) -> bool:
    """Whether weakening the tests that already existed blocks the run (ruleset 6 and later); a ruleset 5 run shows
    them as warnings."""
    return contract_ruleset_version(contract) >= WEAKENED_TESTS_RULESET_VERSION


def hardened_strength_rules(contract: object) -> bool:
    """Whether tautology assertions and assertionless `fails_to_load` files block the run (ruleset 7 and later)."""
    return contract_ruleset_version(contract) >= HARDENED_STRENGTH_RULESET_VERSION


def evidence_chain_required(contract: object) -> bool:
    """Whether the run's evidence records must chain (ruleset 4 and later); older runs are read as before."""
    return contract_ruleset_version(contract) >= CHAINED_EVIDENCE_RULESET_VERSION


def covers_design_tests(ev: RunEvidence, required: frozenset[str]) -> bool:
    """Only a complete, observed check may provide the tree used for final verification."""
    return (ev.kind == EvidenceKind.TEST_RESULT and ev.producer == CHECK_PRODUCER
            and bool(ev.payload.get("tree")) and ev.payload.get("expectation") != "fail"
            and required.issubset(ev.payload.get("design_tests", ())))


def test_evidence_ineligibility(evidence: RunEvidence) -> str | None:
    """Why a passing test run cannot satisfy a test gate in ruleset 3, or None when it can."""
    if evidence.producer != CHECK_PRODUCER:
        return (
            "the evidence {id} was written by '{producer}', not by 'rapid check': only a check that Rapid OS ran counts for a test gate".format(id=evidence.id, producer=evidence.producer)
        )
    if evidence.kind != EvidenceKind.TEST_RESULT:
        return "the evidence {id} is a command without a test summary, not a test execution".format(id=evidence.id)
    counted = evidence.payload.get("counted") is True
    if not counted and evidence.payload.get("test_command") is not True:
        return (
            "the output of the check {id} had no test summary (pytest, unittest, vitest, jest, cargo test, go test -v) and its command is not the project's test_command".format(id=evidence.id)
        )
    if counted and int(evidence.payload["passed"]) + int(evidence.payload["failed"]) == 0:  # type: ignore[arg-type]
        return "the check {id} ran no test (0 passed, 0 failed)".format(id=evidence.id)
    if not evidence.payload.get("tree"):
        return "the check {id} did not store the working tree it verified".format(id=evidence.id)
    if not evidence.artifacts:
        return "the check {id} has no log".format(id=evidence.id)
    return None


def compute_ruleset_digest(
    rules: Iterable[BehavioralRule] | None = None,
    *,
    version: int = BEHAVIORAL_RULESET_VERSION,
) -> str:
    """Compute canonical SHA-256 digest of the active behavioral evaluation ruleset."""
    if rules is None:
        rules = BEHAVIORAL_RULESETS.get(version, DEFAULT_BEHAVIORAL_RULESET_V2)
    ordered = sorted(rules, key=lambda r: r.id)
    payload = {
        "ruleset_version": version,
        "rules": [r.to_dict() for r in ordered],
    }
    return sha256_canonical_json(payload)


DEFAULT_BEHAVIORAL_RULESET_V1_DIGEST = compute_ruleset_digest(
    DEFAULT_BEHAVIORAL_RULESET_V1,
    version=1,
)
DEFAULT_BEHAVIORAL_RULESET_V2_DIGEST = compute_ruleset_digest(
    DEFAULT_BEHAVIORAL_RULESET_V2,
    version=2,
)
DEFAULT_BEHAVIORAL_RULESET_V3_DIGEST = compute_ruleset_digest(
    DEFAULT_BEHAVIORAL_RULESET_V3,
    version=3,
)
DEFAULT_BEHAVIORAL_RULESET_V4_DIGEST = compute_ruleset_digest(
    DEFAULT_BEHAVIORAL_RULESET_V3,
    version=4,
)
DEFAULT_BEHAVIORAL_RULESET_DIGEST = DEFAULT_BEHAVIORAL_RULESET_V4_DIGEST


class EvalAssertionStatus(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    UNVERIFIED = "unverified"
    WAIVED = "waived"
    NOT_APPLICABLE = "not_applicable"

    @classmethod
    def coerce(cls, value: object) -> "EvalAssertionStatus":
        if isinstance(value, cls):
            return value
        if isinstance(value, str):
            normalized = value.strip().lower()
            for member in cls:
                if member.value == normalized:
                    return member
        raise InvalidEvaluationReportError(
            f"Invalid EvalAssertionStatus '{value}': expected one of {[m.value for m in cls]}."
        )


class EvaluationVerdict(str, Enum):
    PASS = "pass"
    PASS_WITH_WAIVERS = "pass_with_waivers"
    FAIL = "fail"
    UNVERIFIED = "unverified"

    @classmethod
    def coerce(cls, value: object) -> "EvaluationVerdict":
        if isinstance(value, cls):
            return value
        if isinstance(value, str):
            normalized = value.strip().lower()
            for member in cls:
                if member.value == normalized:
                    return member
        raise InvalidEvaluationReportError(
            f"Invalid EvaluationVerdict '{value}': expected one of {[m.value for m in cls]}."
        )


CANONICAL_EVAL_ASSERTION_KEYS = frozenset(
    {
        "id",
        "category",
        "subject_id",
        "required",
        "status",
        "reason",
        "evidence_ids",
    }
)


@dataclass(frozen=True)
class EvalAssertion:
    id: str
    category: str
    subject_id: str
    required: bool
    status: EvalAssertionStatus
    reason: str
    evidence_ids: tuple[str, ...] = ()

    def __post_init__(self):
        if (
            not isinstance(self.id, str)
            or not self.id.strip()
            or self.id != self.id.strip()
            or not ASSERTION_ID_RE.match(self.id)
        ):
            raise InvalidEvaluationReportError(
                f"Invalid EvalAssertion.id '{self.id}'."
            )
        if (
            not isinstance(self.category, str)
            or self.category not in ASSERTION_CATEGORIES
        ):
            raise InvalidEvaluationReportError(
                f"Invalid EvalAssertion.category '{self.category}': expected one of {sorted(ASSERTION_CATEGORIES)}."
            )
        if (
            not isinstance(self.subject_id, str)
            or not self.subject_id.strip()
            or self.subject_id != self.subject_id.strip()
        ):
            raise InvalidEvaluationReportError(
                f"Invalid EvalAssertion.subject_id '{self.subject_id}'."
            )
        if not isinstance(self.required, bool):
            raise InvalidEvaluationReportError(
                "EvalAssertion.required must be a boolean."
            )
        object.__setattr__(
            self,
            "status",
            EvalAssertionStatus.coerce(self.status),
        )
        if not isinstance(self.reason, str) or not self.reason.strip():
            raise InvalidEvaluationReportError(
                f"EvalAssertion.reason for '{self.id}' must be a non-empty string."
            )
        object.__setattr__(self, "reason", self.reason.strip())

        if isinstance(self.evidence_ids, (str, bytes)) or not isinstance(
            self.evidence_ids, Iterable
        ):
            raise InvalidEvaluationReportError(
                f"EvalAssertion.evidence_ids for '{self.id}' must be a sequence of evidence IDs."
            )
        normalized_ev_ids: list[str] = []
        seen_ev_ids: set[str] = set()
        for raw_ev in self.evidence_ids:
            try:
                validated_ev = validate_evidence_id(
                    raw_ev,
                    f"EvalAssertion '{self.id}' evidence_id",
                )
            except EvidenceError as exc:
                raise InvalidEvaluationReportError(str(exc)) from exc
            if validated_ev not in seen_ev_ids:
                seen_ev_ids.add(validated_ev)
                normalized_ev_ids.append(validated_ev)
        normalized_ev_ids.sort(key=parse_evidence_ordinal)
        object.__setattr__(self, "evidence_ids", tuple(normalized_ev_ids))

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "category": self.category,
            "subject_id": self.subject_id,
            "required": self.required,
            "status": self.status.value,
            "reason": self.reason,
            "evidence_ids": list(self.evidence_ids),
        }

    @classmethod
    def from_dict(cls, payload: Mapping[str, object]) -> "EvalAssertion":
        if not isinstance(payload, Mapping):
            raise InvalidEvaluationReportError(
                "EvalAssertion payload must be a JSON object."
            )
        unknown = set(payload.keys()) - CANONICAL_EVAL_ASSERTION_KEYS
        if unknown:
            raise InvalidEvaluationReportError(
                f"Unexpected fields in EvalAssertion: {sorted(unknown)}."
            )
        missing = CANONICAL_EVAL_ASSERTION_KEYS - set(payload.keys())
        if missing:
            raise InvalidEvaluationReportError(
                f"Missing required fields in EvalAssertion: {sorted(missing)}."
            )
        return cls(
            id=payload["id"],  # type: ignore[arg-type]
            category=payload["category"],  # type: ignore[arg-type]
            subject_id=payload["subject_id"],  # type: ignore[arg-type]
            required=payload["required"],  # type: ignore[arg-type]
            status=EvalAssertionStatus.coerce(payload["status"]),
            reason=payload["reason"],  # type: ignore[arg-type]
            evidence_ids=payload["evidence_ids"],  # type: ignore[arg-type]
        )


def compute_evaluation_verdict(
    assertions: Iterable[EvalAssertion],
) -> EvaluationVerdict:
    """Compute overall `EvaluationVerdict` from `assertions` according to Phase 6 precedence rules."""
    assertion_tuple = tuple(assertions)
    if not assertion_tuple:
        raise InvalidEvaluationReportError(
            "EvaluationReport must contain at least one assertion."
        )

    for item in assertion_tuple:
        if (
            item.id == "run.lifecycle"
            and item.status == EvalAssertionStatus.FAIL
        ):
            return EvaluationVerdict.FAIL

    if any(
        item.required and item.status == EvalAssertionStatus.FAIL
        for item in assertion_tuple
    ):
        return EvaluationVerdict.FAIL

    if any(
        item.required and item.status == EvalAssertionStatus.UNVERIFIED
        for item in assertion_tuple
    ):
        return EvaluationVerdict.UNVERIFIED

    if any(
        item.required and item.status == EvalAssertionStatus.WAIVED
        for item in assertion_tuple
    ):
        return EvaluationVerdict.PASS_WITH_WAIVERS

    return EvaluationVerdict.PASS


CANONICAL_EVALUATION_REPORT_KEYS = frozenset(
    {
        "schema_version",
        "run_id",
        "contract_digest",
        "state_revision",
        "state_digest",
        "evidence_set_digest",
        "ruleset_version",
        "ruleset_digest",
        "extra_capability_ids",
        "assertions",
        "verdict",
        "report_digest",
    }
)


@dataclass(frozen=True)
class EvaluationReport:
    schema_version: int
    run_id: str
    contract_digest: str
    state_revision: int
    state_digest: str
    evidence_set_digest: str
    ruleset_version: int
    ruleset_digest: str
    assertions: tuple[EvalAssertion, ...]
    verdict: EvaluationVerdict
    extra_capability_ids: tuple[str, ...] = ()
    report_digest: str = ""

    def __post_init__(self):
        if (
            isinstance(self.schema_version, bool)
            or not isinstance(self.schema_version, int)
            or self.schema_version != EVALUATION_REPORT_SCHEMA_VERSION
        ):
            raise InvalidEvaluationReportError(
                f"Unsupported EvaluationReport schema_version '{self.schema_version}': expected {EVALUATION_REPORT_SCHEMA_VERSION}."
            )
        try:
            validated_run_id = validate_run_id(
                self.run_id,
                "EvaluationReport.run_id",
            )
        except ExecutionError as exc:
            raise InvalidEvaluationReportError(str(exc)) from exc
        object.__setattr__(self, "run_id", validated_run_id)

        object.__setattr__(
            self,
            "contract_digest",
            _validate_sha256(
                self.contract_digest,
                "EvaluationReport.contract_digest",
                InvalidEvaluationReportError,
            ),
        )
        if (
            isinstance(self.state_revision, bool)
            or not isinstance(self.state_revision, int)
            or self.state_revision < 1
        ):
            raise InvalidEvaluationReportError(
                f"Invalid EvaluationReport.state_revision '{self.state_revision}': must be a positive integer."
            )
        object.__setattr__(
            self,
            "state_digest",
            _validate_sha256(
                self.state_digest,
                "EvaluationReport.state_digest",
                InvalidEvaluationReportError,
            ),
        )
        object.__setattr__(
            self,
            "evidence_set_digest",
            _validate_sha256(
                self.evidence_set_digest,
                "EvaluationReport.evidence_set_digest",
                InvalidEvaluationReportError,
            ),
        )
        if (
            isinstance(self.ruleset_version, bool)
            or not isinstance(self.ruleset_version, int)
            or self.ruleset_version not in SUPPORTED_RULESET_VERSIONS
        ):
            raise InvalidEvaluationReportError(
                f"Unsupported EvaluationReport ruleset_version '{self.ruleset_version}': expected one of {sorted(SUPPORTED_RULESET_VERSIONS)}."
            )
        object.__setattr__(
            self,
            "ruleset_digest",
            _validate_sha256(
                self.ruleset_digest,
                "EvaluationReport.ruleset_digest",
                InvalidEvaluationReportError,
            ),
        )

        if isinstance(
            self.extra_capability_ids, (str, bytes, Mapping)
        ) or not isinstance(self.extra_capability_ids, Iterable):
            raise InvalidEvaluationReportError(
                "EvaluationReport.extra_capability_ids must be a sequence of canonical capability IDs."
            )
        seen_extra_caps: set[str] = set()
        for raw_cap in self.extra_capability_ids:
            try:
                validated_cap = validate_capability_id(
                    raw_cap,
                    "EvaluationReport.extra_capability_ids",
                )
            except HarnessCapabilityError as exc:
                raise InvalidEvaluationReportError(str(exc)) from exc
            seen_extra_caps.add(validated_cap)
        object.__setattr__(
            self,
            "extra_capability_ids",
            tuple(sorted(seen_extra_caps)),
        )

        if isinstance(self.assertions, (str, bytes)) or not isinstance(
            self.assertions, Iterable
        ):
            raise InvalidEvaluationReportError(
                "EvaluationReport.assertions must be a non-empty sequence of EvalAssertion items."
            )
        normalized_assertions: list[EvalAssertion] = []
        seen_assertion_ids: set[str] = set()
        for item in self.assertions:
            assertion_obj = (
                item
                if isinstance(item, EvalAssertion)
                else EvalAssertion.from_dict(item)  # type: ignore[arg-type]
            )
            if assertion_obj.id in seen_assertion_ids:
                raise InvalidEvaluationReportError(
                    f"Duplicate assertion ID '{assertion_obj.id}' in EvaluationReport."
                )
            seen_assertion_ids.add(assertion_obj.id)
            normalized_assertions.append(assertion_obj)

        if not normalized_assertions:
            raise InvalidEvaluationReportError(
                "EvaluationReport.assertions must contain at least one assertion."
            )
        if not any(a.id == "run.lifecycle" for a in normalized_assertions):
            raise InvalidEvaluationReportError(
                "EvaluationReport.assertions must include 'run.lifecycle'."
            )
        object.__setattr__(self, "assertions", tuple(normalized_assertions))

        coerced_verdict = EvaluationVerdict.coerce(self.verdict)
        expected_verdict = compute_evaluation_verdict(self.assertions)
        if coerced_verdict != expected_verdict:
            raise InvalidEvaluationReportError(
                f"EvaluationReport.verdict '{coerced_verdict.value}' is inconsistent with assertions (expected '{expected_verdict.value}')."
            )
        object.__setattr__(self, "verdict", coerced_verdict)

        computed_digest = self._compute_report_digest()
        if self.report_digest:
            validated_digest = _validate_sha256(
                self.report_digest,
                "EvaluationReport.report_digest",
                EvaluationReportDigestMismatchError,
            )
            if validated_digest != computed_digest:
                raise EvaluationReportDigestMismatchError(
                    f"EvaluationReport 'report_digest' mismatch for run '{self.run_id}'."
                )
        object.__setattr__(self, "report_digest", computed_digest)

    def _canonical_digest_payload(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "run_id": self.run_id,
            "contract_digest": self.contract_digest,
            "state_revision": self.state_revision,
            "state_digest": self.state_digest,
            "evidence_set_digest": self.evidence_set_digest,
            "ruleset_version": self.ruleset_version,
            "ruleset_digest": self.ruleset_digest,
            "extra_capability_ids": list(self.extra_capability_ids),
            "assertions": [a.to_dict() for a in self.assertions],
            "verdict": self.verdict.value,
        }

    def _compute_report_digest(self) -> str:
        return sha256_canonical_json(self._canonical_digest_payload())

    def to_dict(self) -> dict[str, object]:
        return {
            **self._canonical_digest_payload(),
            "report_digest": self.report_digest,
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, object],
        *,
        verify_digest: bool = True,
    ) -> "EvaluationReport":
        if not isinstance(payload, Mapping):
            raise InvalidEvaluationReportError(
                "EvaluationReport payload must be a JSON object."
            )
        unknown = set(payload.keys()) - CANONICAL_EVALUATION_REPORT_KEYS
        if unknown:
            raise InvalidEvaluationReportError(
                f"Unexpected fields in EvaluationReport: {sorted(unknown)}."
            )
        missing = CANONICAL_EVALUATION_REPORT_KEYS - set(payload.keys())
        if missing:
            raise InvalidEvaluationReportError(
                f"Missing required fields in EvaluationReport: {sorted(missing)}."
            )
        raw_extra_caps = payload["extra_capability_ids"]
        if not isinstance(raw_extra_caps, list):
            raise InvalidEvaluationReportError(
                "EvaluationReport 'extra_capability_ids' must be a JSON list."
            )
        raw_assertions = payload["assertions"]
        if not isinstance(raw_assertions, list):
            raise InvalidEvaluationReportError(
                "EvaluationReport 'assertions' must be a JSON list."
            )
        raw_digest = str(payload["report_digest"]) if verify_digest else ""
        return cls(
            schema_version=payload["schema_version"],  # type: ignore[arg-type]
            run_id=payload["run_id"],  # type: ignore[arg-type]
            contract_digest=payload["contract_digest"],  # type: ignore[arg-type]
            state_revision=payload["state_revision"],  # type: ignore[arg-type]
            state_digest=payload["state_digest"],  # type: ignore[arg-type]
            evidence_set_digest=payload["evidence_set_digest"],  # type: ignore[arg-type]
            ruleset_version=payload["ruleset_version"],  # type: ignore[arg-type]
            ruleset_digest=payload["ruleset_digest"],  # type: ignore[arg-type]
            assertions=tuple(
                EvalAssertion.from_dict(item) for item in raw_assertions
            ),
            verdict=EvaluationVerdict.coerce(payload["verdict"]),
            extra_capability_ids=tuple(raw_extra_caps),  # type: ignore[arg-type]
            report_digest=raw_digest,
        )

    @classmethod
    def from_json(
        cls,
        raw: str,
        *,
        verify_digest: bool = True,
    ) -> "EvaluationReport":
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise InvalidEvaluationReportError(
                f"Invalid EvaluationReport JSON: {exc.msg}"
            ) from exc
        if not isinstance(payload, Mapping):
            raise InvalidEvaluationReportError(
                "EvaluationReport JSON root must be an object."
            )
        return cls.from_dict(payload, verify_digest=verify_digest)


def _is_evidence_item_failure(
    evidence: RunEvidence,
    ruleset_version: int = BEHAVIORAL_RULESET_VERSION,
) -> bool:
    """Return True if `evidence` records an explicit execution or verification failure."""
    if ruleset_version >= 2 and evidence.payload.get("expectation") == "fail":
        if evidence.kind == EvidenceKind.TEST_RESULT:
            exit_code = int(evidence.payload["exit_code"])  # type: ignore[arg-type]
            failed = int(evidence.payload["failed"])  # type: ignore[arg-type]
            if exit_code != 0 or failed > 0:
                return False
        elif evidence.kind == EvidenceKind.COMMAND_RESULT:
            exit_code = int(evidence.payload["exit_code"])  # type: ignore[arg-type]
            if exit_code != 0:
                return False

    if evidence.kind == EvidenceKind.COMMAND_RESULT:
        return int(evidence.payload["exit_code"]) != 0  # type: ignore[arg-type]
    if evidence.kind == EvidenceKind.TEST_RESULT:
        return (
            int(evidence.payload["exit_code"]) != 0  # type: ignore[arg-type]
            or int(evidence.payload["failed"]) > 0  # type: ignore[arg-type]
        )
    if evidence.kind == EvidenceKind.REVIEW:
        return str(evidence.payload["outcome"]) in {
            "changes_requested",
            "rejected",
        }
    if evidence.kind in {
        EvidenceKind.TOOL_INVOCATION,
        EvidenceKind.DELEGATION,
    }:
        return str(evidence.payload["outcome"]) == "failure"
    return False


class BehavioralEvaluator:
    """Pure, deterministic domain evaluator over `ExecutionContract`, `RunState`, and `RunEvidence`."""

    def __init__(
        self,
        *,
        ruleset: tuple[BehavioralRule, ...] = DEFAULT_BEHAVIORAL_RULESET,
        ruleset_version: int = BEHAVIORAL_RULESET_VERSION,
        requirement_resolver: CapabilityRequirementResolver | None = None,
    ):
        if ruleset_version not in SUPPORTED_RULESET_VERSIONS:
            raise InvalidEvaluationReportError(
                f"Unsupported ruleset version {ruleset_version}; supported versions are {sorted(SUPPORTED_RULESET_VERSIONS)}."
            )
        self.ruleset_version = ruleset_version
        if ruleset is DEFAULT_BEHAVIORAL_RULESET:
            self.ruleset = BEHAVIORAL_RULESETS.get(ruleset_version, DEFAULT_BEHAVIORAL_RULESET_V2)
        else:
            self.ruleset = tuple(ruleset)
        self.ruleset_digest = compute_ruleset_digest(
            self.ruleset,
            version=self.ruleset_version,
        )
        self.requirement_resolver = (
            requirement_resolver or CapabilityRequirementResolver()
        )

    def evaluate(
        self,
        contract: ExecutionContract,
        state: RunState,
        evidence: Iterable[RunEvidence] = (),
        *,
        extra_capability_requirements: Iterable[CapabilityRequirement | Mapping[str, object] | str] = (),
        hardening_findings: Iterable[Mapping[str, object]] = (),
        acceptance_criteria: Iterable[str] = (),
    ) -> EvaluationReport:
        if not isinstance(contract, ExecutionContract):
            raise EvaluationBindingMismatchError(
                "BehavioralEvaluator.evaluate requires an ExecutionContract instance."
            )
        if not isinstance(state, RunState):
            raise EvaluationBindingMismatchError(
                "BehavioralEvaluator.evaluate requires a RunState instance."
            )
        if contract.run_id != state.run_id:
            raise EvaluationBindingMismatchError(
                f"RunState run_id '{state.run_id}' does not match ExecutionContract run_id '{contract.run_id}'."
            )
        try:
            verify_run_state_against_contract(state, contract)
        except ExecutionError as exc:
            raise EvaluationBindingMismatchError(str(exc)) from exc

        raw_evidence = tuple(evidence)
        valid_task_ids = {t.id for t in contract.tasks}
        valid_gate_ids = {g.id for g in contract.gates}

        for ev in raw_evidence:
            if not isinstance(ev, RunEvidence):
                raise EvaluationBindingMismatchError(
                    "BehavioralEvaluator.evaluate requires RunEvidence instances."
                )
            if ev.run_id != contract.run_id:
                raise EvaluationBindingMismatchError(
                    f"Evidence '{ev.id}' belongs to run '{ev.run_id}', expected '{contract.run_id}'."
                )
            if ev.contract_digest != contract.contract_digest:
                raise EvaluationBindingMismatchError(
                    f"Evidence '{ev.id}' contract_digest '{ev.contract_digest}' does not match ExecutionContract digest '{contract.contract_digest}'."
                )
            if ev.state_revision > state.revision:
                raise EvaluationBindingMismatchError(
                    f"Evidence '{ev.id}' references state_revision s{ev.state_revision} > evaluated RunState s{state.revision}."
                )
            if ev.producer.startswith("harness:"):
                declared_harness = ev.producer[len("harness:") :]
                if declared_harness != contract.harness:
                    raise EvaluationBindingMismatchError(
                        f"Evidence '{ev.id}' producer '{ev.producer}' does not match contract harness '{contract.harness}'."
                    )
            for tid in ev.task_ids:
                if tid not in valid_task_ids:
                    raise InvalidEvidenceReferenceError(
                        f"Evidence '{ev.id}' references unknown task '{tid}'."
                    )
            for gid in ev.gate_ids:
                if gid not in valid_gate_ids:
                    raise InvalidEvidenceReferenceError(
                        f"Evidence '{ev.id}' references unknown gate '{gid}'."
                    )
            for cid in ev.capability_ids:
                if cid not in CANONICAL_CAPABILITY_IDS:
                    raise InvalidEvidenceReferenceError(
                        f"Evidence '{ev.id}' references unknown capability '{cid}'."
                    )

        ordered_evidence = tuple(
            sorted(raw_evidence, key=lambda item: parse_evidence_ordinal(item.id))
        )
        evidence_set_digest = compute_evidence_set_digest(
            contract.run_id,
            ordered_evidence,
        )

        assertions: list[EvalAssertion] = []

        # 1. Run Lifecycle Assertion
        assertions.append(self._evaluate_lifecycle(contract, state))

        # 2. Task Evidence Assertions (in contract task order)
        task_state_by_id: dict[str, TaskState] = {
            t.id: t for t in state.tasks
        }
        for contract_task in contract.tasks:
            task_state = task_state_by_id.get(contract_task.id)
            if task_state is None:
                raise EvaluationBindingMismatchError(
                    f"RunState s{state.revision} is missing contract task '{contract_task.id}'."
                )
            assertions.extend(
                self._evaluate_task(task_state, ordered_evidence)
            )

        # 3. Required Gate Evidence Assertions (in contract gate order)
        gate_state_by_id: dict[str, GateState] = {
            g.id: g for g in state.gates
        }
        for contract_gate in contract.gates:
            if not contract_gate.required:
                continue
            gate_state = gate_state_by_id.get(contract_gate.id)
            if gate_state is None:
                raise EvaluationBindingMismatchError(
                    f"RunState s{state.revision} is missing required contract gate '{contract_gate.id}'."
                )
            assertions.append(
                self._evaluate_gate(
                    contract_gate,
                    gate_state,
                    ordered_evidence,
                    design_tests=contract.design_test_ids if contract.design_rules else None,
                )
            )

        # 4. Capability Observation Assertions (derived via Phase 5 CapabilityRequirementResolver)
        if extra_capability_requirements is None:
            raw_extra_reqs: Iterable[object] = ()
        elif isinstance(
            extra_capability_requirements, (str, bytes, Mapping)
        ) or not isinstance(extra_capability_requirements, Iterable):
            raise InvalidEvidenceReferenceError(
                "extra_capability_requirements must be an iterable of capability IDs or CapabilityRequirement items."
            )
        else:
            raw_extra_reqs = tuple(extra_capability_requirements)

        extra_cap_set: set[str] = set()
        try:
            for item in raw_extra_reqs:
                if isinstance(item, str):
                    extra_cap_set.add(
                        validate_capability_id(
                            item,
                            "extra capability requirement",
                        )
                    )
                elif isinstance(item, CapabilityRequirement):
                    if not item.required:
                        raise InvalidEvidenceReferenceError(
                            f"Extra capability requirement '{item.capability_id}' cannot set required=False."
                        )
                    extra_cap_set.add(
                        validate_capability_id(
                            item.capability_id,
                            "extra capability requirement",
                        )
                    )
                elif isinstance(item, Mapping):
                    req_obj = CapabilityRequirement.from_dict(item)
                    if not req_obj.required:
                        raise InvalidEvidenceReferenceError(
                            f"Extra capability requirement '{req_obj.capability_id}' cannot set required=False."
                        )
                    extra_cap_set.add(req_obj.capability_id)
                else:
                    raise InvalidEvidenceReferenceError(
                        f"Invalid extra capability requirement '{item}': expected capability ID string or CapabilityRequirement."
                    )
            normalized_extra_ids = tuple(sorted(extra_cap_set))
            capability_requirements = self.requirement_resolver.derive(
                contract,
                extra_requirements=normalized_extra_ids,
            )
        except HarnessCapabilityError as exc:
            raise InvalidEvidenceReferenceError(str(exc)) from exc

        for cap_req in capability_requirements:
            assertions.append(
                self._evaluate_capability(cap_req, ordered_evidence)
            )

        # 5. Ruleset 5: the tests of the run must fail without its implementation and cover its criteria.
        if (
            self.ruleset_version >= TEST_STRENGTH_RULESET_VERSION
            and getattr(contract, "test_strength_criteria", None) is not None
        ):
            strength = self._evaluate_test_strength(contract, gate_state_by_id, ordered_evidence)
            if strength is not None:
                assertions.append(strength)

        findings = tuple(hardening_findings)
        if findings:
            assertions.append(
                self._evaluate_hardening_findings(
                    contract, findings, tuple(acceptance_criteria), ordered_evidence
                )
            )

        verdict = compute_evaluation_verdict(assertions)

        return EvaluationReport(
            schema_version=EVALUATION_REPORT_SCHEMA_VERSION,
            run_id=contract.run_id,
            contract_digest=contract.contract_digest,
            state_revision=state.revision,
            state_digest=state.content_digest,
            evidence_set_digest=evidence_set_digest,
            ruleset_version=self.ruleset_version,
            ruleset_digest=self.ruleset_digest,
            assertions=tuple(assertions),
            verdict=verdict,
            extra_capability_ids=normalized_extra_ids,
        )

    def _evaluate_test_strength(
        self,
        contract: ExecutionContract,
        gate_state_by_id: Mapping[str, GateState],
        evidence: tuple[RunEvidence, ...],
    ) -> "EvalAssertion | None":
        """rule.gate.test_strength.v1 on the latest `tests_strength` check of the run's test gate."""
        gate = next(
            (g for g in contract.gates if g.kind == GateKind.IMPLEMENTATION_TESTS and g.required), None
        )
        gate_state = gate_state_by_id.get(gate.id) if gate is not None else None
        if gate is None or gate_state is None:
            return None

        def assertion(status: EvalAssertionStatus, reason: str, ids: tuple[str, ...] = ()) -> EvalAssertion:
            return EvalAssertion(
                id=f"gate.{gate.id}.strength",
                category="gate",
                subject_id=gate.id,
                required=True,
                status=status,
                reason=reason,
                evidence_ids=ids,
            )

        if gate_state.disposition == GateDisposition.WAIVED:
            return assertion(EvalAssertionStatus.WAIVED, f"Gate '{gate.id}' was explicitly waived.")
        latest_test = next(
            (
                ev for ev in reversed(evidence)
                if ev.kind == EvidenceKind.TEST_RESULT
                and gate.id in ev.gate_ids
                and ev.producer == CHECK_PRODUCER
                and ev.payload.get("expectation") != "fail"
                and int(ev.payload.get("exit_code", 1)) == 0  # type: ignore[arg-type]
            ),
            None,
        )
        if latest_test is None:
            return assertion(
                EvalAssertionStatus.UNVERIFIED,
                "{STRENGTH_RECHECK} no check of '{id}' that passed: it is checked with `rapid check --gate {id}`.".format(STRENGTH_RECHECK=STRENGTH_RECHECK, id=gate.id),
            )
        checks = [
            ev for ev in evidence
            if ev.kind == EvidenceKind.COMMAND_RESULT
            and ev.producer == CHECK_PRODUCER
            and ev.payload.get("label") == STRENGTH_LABEL
            and isinstance(ev.payload.get("strength"), Mapping)
            and parse_evidence_ordinal(ev.id) > parse_evidence_ordinal(latest_test.id)
        ]
        check = checks[-1] if checks else None
        if check is None or (
            check.payload.get("tree") and latest_test.payload.get("tree")
            and check.payload["tree"] != latest_test.payload["tree"]
        ):
            return assertion(
                EvalAssertionStatus.UNVERIFIED,
                "{STRENGTH_RECHECK} the last execution of '{id}' ({id2}): repeat `rapid check --gate {id}`.".format(STRENGTH_RECHECK=STRENGTH_RECHECK, id=gate.id, id2=latest_test.id),
                (latest_test.id,),
            )
        verdict, reason = strength_judgement(  # type: ignore[arg-type]
            check.payload["strength"], gate.id,
            weakening_blocks=self.ruleset_version >= WEAKENED_TESTS_RULESET_VERSION,
            hardened_rules=self.ruleset_version >= HARDENED_STRENGTH_RULESET_VERSION,
        )
        ids = (latest_test.id, check.id)
        if verdict in ("fail", "unverified"):
            accepted = next(
                (
                    ev for ev in reversed(evidence)
                    if ev.kind == EvidenceKind.REVIEW
                    and ev.producer == "user"
                    and ev.payload.get("via") == CHECK_PRODUCER
                    and ev.payload.get("accepts") == STRENGTH_ACCEPTED
                    and parse_evidence_ordinal(ev.id) > parse_evidence_ordinal(check.id)
                ),
                None,
            )
            if accepted is not None:
                return assertion(
                    EvalAssertionStatus.WAIVED,
                    "{value} accepted the tests as they are: «{value2}» ({reason})".format(value=accepted.payload.get('reviewer'), value2=accepted.payload.get('reason'), reason=reason),
                    ids + (accepted.id,),
                )
        status = {
            "pass": EvalAssertionStatus.PASS,
            "fail": EvalAssertionStatus.FAIL,
            "unverified": EvalAssertionStatus.UNVERIFIED,
            "not_applicable": EvalAssertionStatus.NOT_APPLICABLE,
        }[verdict]
        return assertion(status, reason, ids)

    def _evaluate_hardening_findings(
        self,
        contract: ExecutionContract,
        findings: tuple[Mapping[str, object], ...],
        acceptance_criteria: tuple[str, ...],
        evidence: tuple[RunEvidence, ...],
    ) -> EvalAssertion:
        missing_criteria = []
        for finding in findings:
            finding_id = str(finding.get("id", ""))
            cwe = str(finding.get("cwe", ""))
            if not any(
                marker and re.search(rf"(?<![\w-]){re.escape(marker)}(?![\w-])", criterion, re.IGNORECASE)
                for criterion in acceptance_criteria
                for marker in (finding_id, cwe)
            ):
                finding_label = finding_id or cwe or "finding without id"
                missing_criteria.append(f"{finding_label} ({cwe})")
        task_ids = {task.id for task in contract.tasks}
        linked_evidence = tuple(
            item.id for item in evidence
            if item.task_ids and any(task_id in task_ids for task_id in item.task_ids)
            and item.kind in TASK_EVIDENCE_KINDS
        )
        if missing_criteria:
            status = EvalAssertionStatus.FAIL
            reason = "There is no acceptance criterion that cites each finding: " + ", ".join(missing_criteria)
        elif not linked_evidence:
            status = EvalAssertionStatus.UNVERIFIED
            reason = "The criteria cite every finding, but there is no evidence linked to tasks that backs them."
        else:
            status = EvalAssertionStatus.PASS
            reason = "Each of the {findings_count} findings is cited by an acceptance criterion with task evidence.".format(findings_count=len(findings))
        return EvalAssertion(
            id="hardening.findings",
            category="task",
            subject_id=contract.run_id,
            required=True,
            status=status,
            reason=reason,
            evidence_ids=linked_evidence,
        )

    def _evaluate_lifecycle(
        self,
        contract: ExecutionContract,
        state: RunState,
    ) -> EvalAssertion:
        if state.status == RunStatus.FINISHED:
            return EvalAssertion(
                id="run.lifecycle",
                category="lifecycle",
                subject_id=contract.run_id,
                required=True,
                status=EvalAssertionStatus.PASS,
                reason="Run reached terminal status 'finished'.",
                evidence_ids=(),
            )
        if state.status in {RunStatus.FAILED, RunStatus.CANCELLED}:
            return EvalAssertion(
                id="run.lifecycle",
                category="lifecycle",
                subject_id=contract.run_id,
                required=True,
                status=EvalAssertionStatus.FAIL,
                reason=f"Run is in terminal failure status '{state.status.value}'.",
                evidence_ids=(),
            )
        return EvalAssertion(
            id="run.lifecycle",
            category="lifecycle",
            subject_id=contract.run_id,
            required=True,
            status=EvalAssertionStatus.UNVERIFIED,
            reason=f"Run is in non-terminal status '{state.status.value}'.",
            evidence_ids=(),
        )

    def _evaluate_task(
        self,
        task_state: TaskState,
        ordered_evidence: tuple[RunEvidence, ...],
    ) -> list[EvalAssertion]:
        assertion_id = f"task.{task_state.id}.evidence"
        linked = [
            ev
            for ev in ordered_evidence
            if task_state.id in ev.task_ids and ev.kind in TASK_EVIDENCE_KINDS
        ]
        ev_ids = tuple(ev.id for ev in linked)
        assertions: list[EvalAssertion] = []

        if task_state.status == TaskStatus.SKIPPED:
            assertions.append(
                EvalAssertion(
                    id=assertion_id,
                    category="task",
                    subject_id=task_state.id,
                    required=False,
                    status=EvalAssertionStatus.NOT_APPLICABLE,
                    reason=f"Task '{task_state.id}' was skipped.",
                    evidence_ids=ev_ids,
                )
            )
            return assertions

        if task_state.status == TaskStatus.DONE:
            if not linked:
                assertions.append(
                    EvalAssertion(
                        id=assertion_id,
                        category="task",
                        subject_id=task_state.id,
                        required=True,
                        status=EvalAssertionStatus.UNVERIFIED,
                        reason=f"Task '{task_state.id}' is marked done without linked execution evidence.",
                        evidence_ids=(),
                    )
                )
            else:
                failing = [
                    ev for ev in linked
                    if _is_evidence_item_failure(ev, ruleset_version=self.ruleset_version)
                ]
                if failing:
                    assertions.append(
                        EvalAssertion(
                            id=assertion_id,
                            category="task",
                            subject_id=task_state.id,
                            required=True,
                            status=EvalAssertionStatus.FAIL,
                            reason=f"Task '{task_state.id}' has failing linked execution evidence ({', '.join(ev.id for ev in failing)}).",
                            evidence_ids=ev_ids,
                        )
                    )
                else:
                    assertions.append(
                        EvalAssertion(
                            id=assertion_id,
                            category="task",
                            subject_id=task_state.id,
                            required=True,
                            status=EvalAssertionStatus.PASS,
                            reason=f"Task '{task_state.id}' completion is backed by execution evidence ({', '.join(ev_ids)}).",
                            evidence_ids=ev_ids,
                        )
                    )
        else:
            assertions.append(
                EvalAssertion(
                    id=assertion_id,
                    category="task",
                    subject_id=task_state.id,
                    required=True,
                    status=EvalAssertionStatus.UNVERIFIED,
                    reason=f"Task '{task_state.id}' is in status '{task_state.status.value}' and not yet completed.",
                    evidence_ids=ev_ids,
                )
            )

        if self.ruleset_version >= 2:
            expected_fail_ev = [
                ev for ev in linked
                if ev.payload.get("expectation") == "fail"
                and ev.kind in (EvidenceKind.TEST_RESULT, EvidenceKind.COMMAND_RESULT)
            ]
            if expected_fail_ev:
                repro_ev_ids = tuple(ev.id for ev in expected_fail_ev)
                reproduced = False
                for ev in expected_fail_ev:
                    if ev.kind == EvidenceKind.TEST_RESULT:
                        exit_code = int(ev.payload["exit_code"])
                        failed = int(ev.payload["failed"])
                        if exit_code != 0 or failed > 0:
                            reproduced = True
                            break
                    elif ev.kind == EvidenceKind.COMMAND_RESULT:
                        exit_code = int(ev.payload["exit_code"])
                        if exit_code != 0:
                            reproduced = True
                            break
                if reproduced:
                    assertions.append(
                        EvalAssertion(
                            id=f"reproduction.{task_state.id}",
                            category="task",
                            subject_id=task_state.id,
                            required=True,
                            status=EvalAssertionStatus.PASS,
                            reason=f"Expected failure confirmed reproduction for task '{task_state.id}'.",
                            evidence_ids=repro_ev_ids,
                        )
                    )
                else:
                    assertions.append(
                        EvalAssertion(
                            id=f"reproduction.{task_state.id}",
                            category="task",
                            subject_id=task_state.id,
                            required=True,
                            status=EvalAssertionStatus.FAIL,
                            reason=f"Expected failure did not reproduce for task '{task_state.id}' (tests/command succeeded).",
                            evidence_ids=repro_ev_ids,
                        )
                    )

        return assertions

    def _evaluate_gate(
        self,
        contract_gate: GateRequirement,
        gate_state: GateState,
        ordered_evidence: tuple[RunEvidence, ...],
        design_tests: frozenset[str] | None = None,
    ) -> EvalAssertion:
        assertion_id = f"gate.{contract_gate.id}.evidence"
        linked = [
            ev for ev in ordered_evidence if contract_gate.id in ev.gate_ids
        ]
        all_linked_ids = tuple(ev.id for ev in linked)

        if gate_state.disposition == GateDisposition.WAIVED:
            return EvalAssertion(
                id=assertion_id,
                category="gate",
                subject_id=contract_gate.id,
                required=contract_gate.required,
                status=EvalAssertionStatus.WAIVED,
                reason=f"Gate '{contract_gate.id}' was explicitly waived.",
                evidence_ids=all_linked_ids,
            )

        if gate_state.disposition == GateDisposition.PENDING:
            return EvalAssertion(
                id=assertion_id,
                category="gate",
                subject_id=contract_gate.id,
                required=contract_gate.required,
                status=EvalAssertionStatus.UNVERIFIED,
                reason=f"Gate '{contract_gate.id}' disposition is 'pending' (not yet acknowledged).",
                evidence_ids=all_linked_ids,
            )

        # GateDisposition.ACKNOWLEDGED — declaration alone is never PASS
        relevant_ids: list[str] = []
        fail_ids: list[str] = []
        pass_ids: list[str] = []

        for ev in linked:
            if design_tests and contract_gate.kind == GateKind.IMPLEMENTATION_TESTS:
                if not covers_design_tests(ev, design_tests):
                    continue
            if design_tests is not None and contract_gate.kind == GateKind.ARCHITECTURE_CHECK:
                if (ev.producer != CHECK_PRODUCER or not ev.payload.get("tree")
                        or ev.payload.get("label") not in ("rapid arch check", "rapid arch check --new-only")):
                    continue
            item_status = self._classify_gate_evidence_item(contract_gate.kind, ev)
            if item_status is None:
                continue
            relevant_ids.append(ev.id)
            if item_status == EvalAssertionStatus.FAIL:
                fail_ids.append(ev.id)
            elif item_status == EvalAssertionStatus.PASS:
                pass_ids.append(ev.id)

        evidence_ids = tuple(relevant_ids) if relevant_ids else all_linked_ids

        if fail_ids:
            return EvalAssertion(
                id=assertion_id,
                category="gate",
                subject_id=contract_gate.id,
                required=contract_gate.required,
                status=EvalAssertionStatus.FAIL,
                reason=f"Gate '{contract_gate.id}' has failing evidence ({', '.join(fail_ids)}).",
                evidence_ids=evidence_ids,
            )

        if pass_ids:
            return EvalAssertion(
                id=assertion_id,
                category="gate",
                subject_id=contract_gate.id,
                required=contract_gate.required,
                status=EvalAssertionStatus.PASS,
                reason=f"Gate '{contract_gate.id}' is acknowledged and verified by evidence ({', '.join(pass_ids)}).",
                evidence_ids=evidence_ids,
            )

        if self.ruleset_version >= 3 and contract_gate.kind in (GateKind.IMPLEMENTATION_TESTS, GateKind.BASELINE_CHECK):
            why = next(
                (
                    test_evidence_ineligibility(ev)
                    for ev in reversed(linked)
                    if ev.payload.get("expectation") != "fail"
                    and ev.kind in (EvidenceKind.TEST_RESULT, EvidenceKind.COMMAND_RESULT)
                ),
                None,
            )
            if why:
                return EvalAssertion(
                    id=assertion_id,
                    category="gate",
                    subject_id=contract_gate.id,
                    required=contract_gate.required,
                    status=EvalAssertionStatus.UNVERIFIED,
                    reason="RAPID1432 The gate '{id}' has no verifiable test execution: {why}.".format(id=contract_gate.id, why=why),
                    evidence_ids=evidence_ids,
                )

        if self.ruleset_version >= 3 and contract_gate.kind in HUMAN_GATE_KINDS:
            unapproved = [
                ev for ev in linked
                if ev.kind == EvidenceKind.REVIEW
                and str(ev.payload.get("review_type")) == REVIEW_GATE_KIND_TO_REVIEW_TYPE.get(contract_gate.kind)
            ]
            if unapproved:
                return EvalAssertion(
                    id=assertion_id,
                    category="gate",
                    subject_id=contract_gate.id,
                    required=contract_gate.required,
                    status=EvalAssertionStatus.UNVERIFIED,
                    reason=(
                        "The human gate '{id}' only counts with the approval of `rapid approve {id}` in a person's terminal; {id2} was written by '{producer}' another way.".format(id=contract_gate.id, id2=unapproved[-1].id, producer=unapproved[-1].producer)
                    ),
                    evidence_ids=all_linked_ids,
                )

        if self.ruleset_version >= 2 and contract_gate.kind in HUMAN_GATE_KINDS:
            harness_reviews = [
                ev for ev in linked
                if ev.kind == EvidenceKind.REVIEW
                and str(ev.payload.get("review_type")) == REVIEW_GATE_KIND_TO_REVIEW_TYPE.get(contract_gate.kind)
                and ev.producer.startswith("harness:")
            ]
            if harness_reviews:
                harness_producer = harness_reviews[0].producer
                return EvalAssertion(
                    id=assertion_id,
                    category="gate",
                    subject_id=contract_gate.id,
                    required=contract_gate.required,
                    status=EvalAssertionStatus.UNVERIFIED,
                    reason=f"Review evidence for human gate '{contract_gate.id}' cannot be produced by harness '{harness_producer}'.",
                    evidence_ids=all_linked_ids,
                )

        return EvalAssertion(
            id=assertion_id,
            category="gate",
            subject_id=contract_gate.id,
            required=contract_gate.required,
            status=EvalAssertionStatus.UNVERIFIED,
            reason=f"Gate '{contract_gate.id}' is acknowledged in RunState but lacks qualifying verification evidence.",
            evidence_ids=evidence_ids,
        )

    def _classify_gate_evidence_item(
        self,
        gate_kind: GateKind,
        evidence: RunEvidence,
    ) -> EvalAssertionStatus | None:
        if self.ruleset_version >= 3 and gate_kind in (GateKind.IMPLEMENTATION_TESTS, GateKind.BASELINE_CHECK):
            if evidence.payload.get("expectation") == "fail":
                return None
            if evidence.kind == EvidenceKind.TEST_RESULT:
                if int(evidence.payload["exit_code"]) != 0 or int(evidence.payload["failed"]) > 0:  # type: ignore[arg-type]
                    return EvalAssertionStatus.FAIL
            elif evidence.kind == EvidenceKind.COMMAND_RESULT:
                if int(evidence.payload["exit_code"]) != 0:  # type: ignore[arg-type]
                    return EvalAssertionStatus.FAIL
            else:
                return None
            if test_evidence_ineligibility(evidence) is None:
                return EvalAssertionStatus.PASS
            return EvalAssertionStatus.UNVERIFIED

        if gate_kind == GateKind.IMPLEMENTATION_TESTS:
            if self.ruleset_version >= 2 and evidence.payload.get("expectation") == "fail":
                return None
            if evidence.kind != EvidenceKind.TEST_RESULT:
                return None
            exit_code = int(evidence.payload["exit_code"])  # type: ignore[arg-type]
            failed = int(evidence.payload["failed"])  # type: ignore[arg-type]
            if exit_code != 0 or failed > 0:
                return EvalAssertionStatus.FAIL
            if len(evidence.artifacts) >= 1:
                return EvalAssertionStatus.PASS
            return EvalAssertionStatus.UNVERIFIED

        if gate_kind == GateKind.BASELINE_CHECK:
            if self.ruleset_version >= 2 and evidence.payload.get("expectation") == "fail":
                return None
            if evidence.kind == EvidenceKind.COMMAND_RESULT:
                exit_code = int(evidence.payload["exit_code"])  # type: ignore[arg-type]
                if exit_code != 0:
                    return EvalAssertionStatus.FAIL
                if len(evidence.artifacts) >= 1:
                    return EvalAssertionStatus.PASS
                return EvalAssertionStatus.UNVERIFIED
            if evidence.kind == EvidenceKind.TEST_RESULT:
                exit_code = int(evidence.payload["exit_code"])  # type: ignore[arg-type]
                failed = int(evidence.payload["failed"])  # type: ignore[arg-type]
                if exit_code != 0 or failed > 0:
                    return EvalAssertionStatus.FAIL
                if len(evidence.artifacts) >= 1:
                    return EvalAssertionStatus.PASS
                return EvalAssertionStatus.UNVERIFIED
            return None

        if gate_kind == GateKind.ARCHITECTURE_CHECK:
            # `rapid check --gate gate.architecture -- rapid arch check`: a command that passed.
            if self.ruleset_version >= 2 and evidence.payload.get("expectation") == "fail":
                return None
            if evidence.kind != EvidenceKind.COMMAND_RESULT:
                return None
            if int(evidence.payload["exit_code"]) != 0:  # type: ignore[arg-type]
                return EvalAssertionStatus.FAIL
            return EvalAssertionStatus.PASS if len(evidence.artifacts) >= 1 else EvalAssertionStatus.UNVERIFIED

        if gate_kind == GateKind.DEPLOY_VERIFICATION:
            # Only `rapid check --gate gate.deploy-verification -- rapid deploy verify` counts: any other command
            # that exits 0 says nothing about the deployment artifacts.
            if self.ruleset_version >= 2 and evidence.payload.get("expectation") == "fail":
                return None
            if (
                evidence.kind != EvidenceKind.COMMAND_RESULT
                or evidence.producer != CHECK_PRODUCER
                or not is_deploy_verify_label(evidence.payload.get("label"))
            ):
                return None
            if int(evidence.payload["exit_code"]) != 0:  # type: ignore[arg-type]
                return EvalAssertionStatus.FAIL
            return EvalAssertionStatus.PASS if len(evidence.artifacts) >= 1 else EvalAssertionStatus.UNVERIFIED

        if gate_kind == GateKind.WORKSPACE_ISOLATION:
            if evidence.kind != EvidenceKind.WORKSPACE:
                return None
            mode = str(evidence.payload["mode"])
            if mode == "isolated":
                return EvalAssertionStatus.PASS
            return EvalAssertionStatus.FAIL

        expected_review_type = REVIEW_GATE_KIND_TO_REVIEW_TYPE.get(gate_kind)
        if expected_review_type is not None:
            if evidence.kind != EvidenceKind.REVIEW:
                return None
            if str(evidence.payload["review_type"]) != expected_review_type:
                return None
            if self.ruleset_version >= 2 and evidence.producer.startswith("harness:"):
                return EvalAssertionStatus.UNVERIFIED
            outcome = str(evidence.payload["outcome"])
            if self.ruleset_version >= 3 and outcome == "approved" and not (
                evidence.producer == "user" and evidence.payload.get("via") == APPROVE_VIA
            ):
                return EvalAssertionStatus.UNVERIFIED
            if outcome == "approved":
                return EvalAssertionStatus.PASS
            if outcome in {"changes_requested", "rejected"}:
                return EvalAssertionStatus.FAIL
            return EvalAssertionStatus.UNVERIFIED

        return None

    def _evaluate_capability(
        self,
        requirement: CapabilityRequirement,
        ordered_evidence: tuple[RunEvidence, ...],
    ) -> EvalAssertion:
        cap_id = requirement.capability_id
        assertion_id = f"capability.{cap_id}.observed"

        if cap_id in NON_OBSERVABLE_CAPABILITY_IDS:
            return EvalAssertion(
                id=assertion_id,
                category="capability",
                subject_id=cap_id,
                required=False,
                status=EvalAssertionStatus.NOT_APPLICABLE,
                reason=f"Capability '{cap_id}' is not objectively observable by Evidence Engine v1.",
                evidence_ids=(),
            )

        relevant_ids: list[str] = []
        fail_ids: list[str] = []
        pass_ids: list[str] = []

        for ev in ordered_evidence:
            item_status = self._classify_capability_evidence_item(cap_id, ev)
            if item_status is None:
                continue
            relevant_ids.append(ev.id)
            if item_status == EvalAssertionStatus.FAIL:
                fail_ids.append(ev.id)
            elif item_status == EvalAssertionStatus.PASS:
                pass_ids.append(ev.id)

        evidence_ids = tuple(relevant_ids)
        if fail_ids:
            return EvalAssertion(
                id=assertion_id,
                category="capability",
                subject_id=cap_id,
                required=True,
                status=EvalAssertionStatus.FAIL,
                reason=f"Required capability '{cap_id}' ({requirement.source}) observed failing evidence ({', '.join(fail_ids)}).",
                evidence_ids=evidence_ids,
            )

        if pass_ids:
            return EvalAssertion(
                id=assertion_id,
                category="capability",
                subject_id=cap_id,
                required=True,
                status=EvalAssertionStatus.PASS,
                reason=f"Required capability '{cap_id}' ({requirement.source}) observed in evidence ({', '.join(pass_ids)}).",
                evidence_ids=evidence_ids,
            )

        return EvalAssertion(
            id=assertion_id,
            category="capability",
            subject_id=cap_id,
            required=True,
            status=EvalAssertionStatus.UNVERIFIED,
            reason=f"Required capability '{cap_id}' ({requirement.source}) has no qualifying observation evidence.",
            evidence_ids=evidence_ids,
        )

    def _classify_capability_evidence_item(
        self,
        capability_id: str,
        evidence: RunEvidence,
    ) -> EvalAssertionStatus | None:
        if capability_id == "repository.write":
            if evidence.kind == EvidenceKind.FILE_CHANGE:
                return EvalAssertionStatus.PASS
            return None

        if capability_id == "workspace.current":
            if evidence.kind != EvidenceKind.WORKSPACE:
                return None
            if str(evidence.payload["mode"]) == "current":
                return EvalAssertionStatus.PASS
            if "workspace.current" in evidence.capability_ids:
                return EvalAssertionStatus.FAIL
            return None

        if capability_id == "workspace.isolated":
            if evidence.kind != EvidenceKind.WORKSPACE:
                return None
            if str(evidence.payload["mode"]) == "isolated":
                return EvalAssertionStatus.PASS
            if "workspace.isolated" in evidence.capability_ids:
                return EvalAssertionStatus.FAIL
            return None

        if capability_id == "tests.execute":
            if evidence.kind != EvidenceKind.TEST_RESULT:
                return None
            exit_code = int(evidence.payload["exit_code"])  # type: ignore[arg-type]
            failed = int(evidence.payload["failed"])  # type: ignore[arg-type]
            if exit_code == 0 and failed == 0:
                return EvalAssertionStatus.PASS
            if self.ruleset_version >= 2 and evidence.payload.get("expectation") == "fail":
                return None
            return EvalAssertionStatus.FAIL

        if capability_id == "shell.execute":
            if evidence.kind != EvidenceKind.COMMAND_RESULT:
                return None
            exit_code = int(evidence.payload["exit_code"])  # type: ignore[arg-type]
            if exit_code == 0:
                return EvalAssertionStatus.PASS
            if self.ruleset_version >= 2 and evidence.payload.get("expectation") == "fail":
                return None
            return EvalAssertionStatus.FAIL

        if capability_id == "git.inspect":
            if (
                evidence.kind == EvidenceKind.GIT_RESULT
                and str(evidence.payload["operation"]) == "inspect"
            ):
                return EvalAssertionStatus.PASS
            return None

        if capability_id == "git.modify":
            if (
                evidence.kind == EvidenceKind.GIT_RESULT
                and str(evidence.payload["operation"]) == "modify"
            ):
                return EvalAssertionStatus.PASS
            return None

        if capability_id == "mcp.invoke":
            if evidence.kind != EvidenceKind.TOOL_INVOCATION:
                return None
            if str(evidence.payload["outcome"]) == "success":
                return EvalAssertionStatus.PASS
            return EvalAssertionStatus.FAIL

        if capability_id == "subagents.delegate":
            if evidence.kind != EvidenceKind.DELEGATION:
                return None
            if str(evidence.payload["outcome"]) == "success":
                return EvalAssertionStatus.PASS
            return EvalAssertionStatus.FAIL

        return None
