import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from rapid_os.adapters.agents import DEFAULT_AGENT_REGISTRY
from rapid_os.core.config import (
    CONFIG_STATUS_INVALID_JSON,
    CONFIG_STATUS_INVALID_SCHEMA,
    CONFIG_STATUS_IO_ERROR,
    CONFIG_STATUS_MISSING,
    DEFAULT_PROJECT_CONFIG,
    inspect_project_config_file,
)
from rapid_os.core.context import STANDARDS_PRIORITY, compose_project_context
from rapid_os.domain.context import (
    DEFAULT_CONTEXT_POLICY,
    CompiledContext,
    ContextBudgetExceededError,
    ContextCompiler,
    ContextPolicy,
    ContextRequest,
    ContextRequiredSourceMissingError,
    ContextSource,
)
from rapid_os.adapters.capability_lock import (
    build_capability_lock,
    load_capability_lock,
)
from rapid_os.adapters.eval_registry import EvalRegistry
from rapid_os.adapters.evidence_registry import EvidenceRegistry
from rapid_os.adapters.execution_policy import load_execution_policy
from rapid_os.adapters.harness_registry import (
    BUILTIN_HARNESS_PROFILES,
    HarnessRegistry,
)
from rapid_os.adapters.run_registry import RunRegistry
from rapid_os.adapters.spec_registry import SpecRegistry
from rapid_os.core.filesystem import ensure_path_within_root
from rapid_os.core.paths import TEMPLATES_DIR
from rapid_os.domain.catalog import CatalogError, is_generic_stack, load_catalog
from rapid_os.domain.capabilities import (
    HarnessCapabilityError,
    HarnessIdentityError,
    HarnessProfile,
    validate_harness_id,
)
from rapid_os.domain.evals import EvaluationError
from rapid_os.domain.evidence import EvidenceError
from rapid_os.domain.execution import (
    DuplicateRunIdentityError,
    ExecutionError,
    RunRecord,
    RunState,
    RunStatus,
    enforce_run_transition_preconditions,
    format_state_file_name,
    is_canonical_state_file_name,
    validate_run_id,
    verify_initial_run_state,
    verify_run_state_transition,
)
from rapid_os.domain.project import PROJECT_MODEL_SCHEMA_VERSION, ProjectModel
from rapid_os.domain.setup import RESEARCH_TOOLS
from rapid_os.domain.specs import (
    DuplicateSpecIdentityError,
    SpecRecord,
    SpecRegistryError,
    format_revision_dir_name,
    is_canonical_revision_dir_name,
    validate_spec_id,
)
from rapid_os.core.i18n import tr


INFO = "info"
WARNING = "warning"
ERROR = "error"

KNOWN_RESEARCH_TOOLS = RESEARCH_TOOLS
REQUIRED_TEMPLATE_DIRS = ("stacks", "topologies", "archetypes", "mcp")
REQUIRED_STANDARD_FILES = ("tech-stack.md", "topology.md")
OPTIONAL_STANDARD_FILES = ("security.md", "business.md", "coding-rules.md")

PLACEHOLDER_PATTERNS = (
    re.compile(r"\{\{[^}\n]+\}\}"),
    re.compile(r"<TODO>", re.IGNORECASE),
    re.compile(r"\bTODO\b"),
    re.compile(r"YOUR_API_KEY_HERE"),
    re.compile(r"REPLACE_ME"),
    re.compile(r"\[(PASSWORD|PROJECT-ID|PROJECT_ID)\]", re.IGNORECASE),
)


@dataclass(frozen=True)
class Diagnostic:
    level: str
    code: str
    message: str
    path: Path | None = None
    hint: str | None = None

    def to_dict(self):
        return {
            "level": self.level,
            "code": self.code,
            "message": self.message,
            "path": str(self.path) if self.path else None,
            "hint": self.hint,
        }


@dataclass(frozen=True)
class ValidationReport:
    diagnostics: tuple[Diagnostic, ...] = ()

    @property
    def has_errors(self):
        return any(diagnostic.level == ERROR for diagnostic in self.diagnostics)

    @property
    def has_warnings(self):
        return any(diagnostic.level == WARNING for diagnostic in self.diagnostics)

    def counts(self):
        return {
            INFO: sum(1 for diagnostic in self.diagnostics if diagnostic.level == INFO),
            WARNING: sum(
                1 for diagnostic in self.diagnostics if diagnostic.level == WARNING
            ),
            ERROR: sum(1 for diagnostic in self.diagnostics if diagnostic.level == ERROR),
        }

    def extend(self, diagnostics: Iterable[Diagnostic]):
        return ValidationReport(self.diagnostics + tuple(diagnostics))

    def merge(self, *reports):
        diagnostics = list(self.diagnostics)
        for report in reports:
            diagnostics.extend(report.diagnostics)
        return ValidationReport(tuple(diagnostics))

    def exit_code(self, strict=False):
        if self.has_errors or (strict and self.has_warnings):
            return 1
        return 0

    def to_dict(self, strict=False):
        return {
            "ok": self.exit_code(strict=strict) == 0,
            "summary": self.counts(),
            "diagnostics": [
                diagnostic.to_dict() for diagnostic in self.diagnostics
            ],
        }


@dataclass(frozen=True)
class ContextInspection:
    report: ValidationReport
    context: str
    included_sections: tuple[str, ...]
    selected_tools: tuple[str, ...]

    def to_dict(self, strict=False, include_context=True):
        data = self.report.to_dict(strict=strict)
        data["context"] = {
            "included_sections": list(self.included_sections),
            "selected_tools": list(self.selected_tools),
            "length": len(self.context),
            "preview": self.context if include_context else None,
        }
        return data


def detect_placeholders(content: str):
    matches = []
    for pattern in PLACEHOLDER_PATTERNS:
        matches.extend(match.group(0) for match in pattern.finditer(content))
    return tuple(sorted(set(matches)))


def validate_templates(templates_dir: Path):
    diagnostics = [
        Diagnostic(
            INFO,
            "RAPID100",
            f"Using templates directory: {templates_dir}",
            templates_dir,
        )
    ]

    if not templates_dir.exists():
        diagnostics.append(
            Diagnostic(
                ERROR,
                "RAPID101",
                "Templates directory does not exist.",
                templates_dir,
            )
        )
        return ValidationReport(tuple(diagnostics))

    if not templates_dir.is_dir():
        diagnostics.append(
            Diagnostic(
                ERROR,
                "RAPID102",
                "Templates path is not a directory.",
                templates_dir,
            )
        )
        return ValidationReport(tuple(diagnostics))

    for dirname in REQUIRED_TEMPLATE_DIRS:
        directory = templates_dir / dirname
        if not directory.exists():
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID103",
                    f"Required template directory missing: {dirname}",
                    directory,
                )
            )
            continue
        if not directory.is_dir():
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID104",
                    f"Required template path is not a directory: {dirname}",
                    directory,
                )
            )
            continue
        if dirname in ("stacks", "topologies") and not list(directory.glob("*.md")):
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID105",
                    f"Required template directory has no Markdown templates: {dirname}",
                    directory,
                )
            )

    for template_file in _iter_template_files(templates_dir):
        diagnostics.extend(_validate_template_file(template_file))

    try:
        catalog = load_catalog(templates_dir)
    except CatalogError as exc:
        diagnostics.append(
            Diagnostic(ERROR, "RAPID1401", str(exc).removeprefix("RAPID1401 "), templates_dir)
        )
    else:
        for folder, ids in (
            ("stacks", catalog.sidecarless_stacks),
            ("topologies", catalog.sidecarless_topologies),
        ):
            for template_id in ids:
                diagnostics.append(
                    Diagnostic(
                        WARNING,
                        "RAPID1412",
                        f"Template '{template_id}.md' has no .json sidecar; treating it as "
                        "compatible with every topology except doc-site.",
                        templates_dir / folder / f"{template_id}.json",
                    )
                )

    return ValidationReport(tuple(diagnostics))


def validate_project(
    project_rapid_dir: Path,
    current_dir: Path,
    config_file: Path,
    templates_dir: Path,
    registry=DEFAULT_AGENT_REGISTRY,
):
    template_report = validate_templates(templates_dir)
    standards_report = validate_project_standards(project_rapid_dir)
    config_report = validate_project_config(config_file, registry)
    config_result = inspect_project_config_file(config_file)
    if config_result.is_valid and not config_result.config.get("test_command"):
        config_report = config_report.extend(
            (
                Diagnostic(
                    WARNING,
                    "RAPID1301",
                    "No 'test_command' configured in project config (.rapid-os/config.json).",
                    config_file,
                    hint="Configure 'test_command' as an argv list in .rapid-os/config.json or rerun 'rapid init --test-command <cmd>' to enable automatic baseline test execution.",
                ),
            )
        )
    compatibility_report = validate_stack_topology(project_rapid_dir, templates_dir)
    context_report = validate_composed_context(project_rapid_dir, current_dir)
    intelligence_report = validate_project_intelligence(project_rapid_dir, current_dir)
    spec_registry_report = validate_spec_registry(project_rapid_dir, current_dir)
    execution_policy_report = validate_execution_policy(project_rapid_dir, current_dir)
    run_registry_report = validate_run_registry(project_rapid_dir, current_dir)
    harness_registry_report = validate_harness_registry(project_rapid_dir, current_dir)
    capability_lock_report = validate_capability_lock(project_rapid_dir, current_dir)
    evidence_registry_report = validate_evidence_registry(
        project_rapid_dir,
        current_dir,
    )
    eval_registry_report = validate_eval_registry(
        project_rapid_dir,
        current_dir,
    )
    docs_report = validate_project_docs(project_rapid_dir, current_dir, templates_dir)
    return template_report.merge(
        standards_report,
        config_report,
        compatibility_report,
        context_report,
        intelligence_report,
        spec_registry_report,
        execution_policy_report,
        run_registry_report,
        harness_registry_report,
        capability_lock_report,
        evidence_registry_report,
        eval_registry_report,
        docs_report,
    )


def validate_project_docs(
    project_rapid_dir: Path, current_dir: Path, templates_dir: Path | None = None
):
    """setup.json validity (RAPID1400/1406) and the onboarding documents (RAPID1403/1404/1408/1410)."""
    # Lazy: the adapters import this module.
    from rapid_os.adapters.project_docs import load_project_docs
    from rapid_os.domain.project_docs import bank_fingerprint, normalize_body, validate_doc_body
    from rapid_os.domain.services import active_conditions

    root, rapid_dir = _resolve_root_and_rapid_dir(project_rapid_dir, current_dir)
    docs = load_project_docs(root, rapid_dir, templates_dir)
    setup_file = rapid_dir / "setup.json"
    diagnostics = []

    if docs.setup_error is not None:
        diagnostics.append(
            Diagnostic(ERROR, "RAPID1406", docs.setup_error.removeprefix("RAPID1406 "), setup_file)
        )
    elif docs.setup_state is not None:
        diagnostics.append(Diagnostic(INFO, "RAPID1400", tr("Setup is valid"), setup_file))

    for doc_id, doc in docs.managed.items():
        if doc.unconfirmed_draft:
            diagnostics.append(
                Diagnostic(
                    WARNING,
                    "RAPID1408",
                    f"Document '{doc_id}' ({doc.bank.file}) is a draft that no person has confirmed; "
                    "it reaches the agent as an assumption.",
                    doc.path,
                )
            )
        if doc.source == "drafted":
            # What a person pasted is not validated; what the agent drafted is.
            conditions = active_conditions(
                docs.setup_state.services if docs.setup_state else None,
                docs.setup_state.stacks if docs.setup_state else None,
            )
            recorded = docs.setup_state.doc(doc_id).confirmed_bank if docs.setup_state else ""
            # A person confirmed it against sections that have changed since (or before they were recorded): updating
            # Rapid OS must not turn a confirmed document into a failure of `validate --strict`.
            older_bank = not doc.unconfirmed_draft and recorded != bank_fingerprint(doc.bank)
            for issue in validate_doc_body(doc.body, doc.bank, conditions):
                if older_bank and issue.code == "RAPID1403":
                    diagnostics.append(
                        Diagnostic(
                            INFO,
                            issue.code,
                            f"{issue.message} It was confirmed before that section was required.",
                            doc.path,
                            hint=f"To bring it up to date, run 'rapid setup doc {doc_id} --reopen'.",
                        )
                    )
                else:
                    diagnostics.append(Diagnostic(WARNING, issue.code, issue.message, doc.path))

    business = docs.managed.get("business")
    legacy = rapid_dir / "standards" / "business.md"
    if business is not None and legacy.is_file():
        try:
            legacy_text = legacy.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            legacy_text = None
        if legacy_text is not None and normalize_body(legacy_text) != normalize_body(business.body):
            diagnostics.append(
                Diagnostic(
                    WARNING,
                    "RAPID1410",
                    f"standards/business.md and {business.bank.file} differ; {business.bank.file} "
                    "wins and the legacy standard is left out of the context.",
                    legacy,
                )
            )

    return ValidationReport(tuple(diagnostics))


def _resolve_root_and_rapid_dir(
    project_rapid_dir: Path,
    current_dir: Path | None = None,
) -> tuple[Path, Path]:
    raw_dir = Path(project_rapid_dir)
    if (
        current_dir is None
        and raw_dir.name != ".rapid-os"
        and (raw_dir / ".rapid-os").exists()
    ):
        root = raw_dir
        rapid_dir = raw_dir / ".rapid-os"
    else:
        rapid_dir = raw_dir
        root = Path(current_dir) if current_dir is not None else rapid_dir.parent
    return root, rapid_dir


def validate_evidence_registry(
    project_rapid_dir: Path,
    current_dir: Path | None = None,
    *,
    run_id: str | None = None,
) -> ValidationReport:
    """Validate optional `.rapid-os/evidence/` registry using RAPID1200-RAPID1219 codes."""
    root, rapid_dir = _resolve_root_and_rapid_dir(project_rapid_dir, current_dir)
    evidence_dir = rapid_dir / "evidence"

    if rapid_dir.is_symlink() or evidence_dir.is_symlink():
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID1204",
                    "Evidence registry root cannot be a symlink.",
                    evidence_dir,
                ),
            )
        )

    try:
        ensure_path_within_root(root, evidence_dir)
    except ValueError as exc:
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID1204",
                    f"Evidence registry root escapes project root: {exc}",
                    evidence_dir,
                ),
            )
        )

    if not evidence_dir.exists():
        if run_id is None:
            return ValidationReport(())
        try:
            validated_id = validate_run_id(run_id)
            run_reg = RunRegistry(root, rapid_dir)
            run_reg.get(validated_id)
            run_reg.get_contract(validated_id)
        except ExecutionError as exc:
            return ValidationReport(
                (
                    Diagnostic(
                        ERROR,
                        "RAPID1203",
                        str(exc),
                        exc.path or (rapid_dir / "runs" / str(run_id)),
                    ),
                )
            )
        return ValidationReport(
            (
                Diagnostic(
                    INFO,
                    "RAPID1200",
                    f"Evidence registry valid for run '{validated_id}' (0 record(s)).",
                    evidence_dir / validated_id,
                ),
            )
        )

    if not evidence_dir.is_dir():
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID1204",
                    "Evidence registry path is not a directory.",
                    evidence_dir,
                ),
            )
        )

    diagnostics: list[Diagnostic] = []
    registry = EvidenceRegistry(root, rapid_dir)
    target_run_ids: list[str] = []

    if run_id is not None:
        try:
            target_run_ids.append(validate_run_id(run_id))
        except ExecutionError as exc:
            return ValidationReport(
                (
                    Diagnostic(
                        ERROR,
                        "RAPID1203",
                        str(exc),
                        evidence_dir / str(run_id),
                    ),
                )
            )
    else:
        try:
            entries = sorted(evidence_dir.iterdir(), key=lambda p: p.name)
        except OSError as exc:
            return ValidationReport(
                (
                    Diagnostic(
                        ERROR,
                        "RAPID1204",
                        f"Evidence registry directory could not be read: {exc}",
                        evidence_dir,
                    ),
                )
            )
        for entry in entries:
            if entry.is_symlink():
                diagnostics.append(
                    Diagnostic(
                        ERROR,
                        "RAPID1204",
                        f"Run evidence directory '{entry.name}' cannot be a symlink.",
                        entry,
                    )
                )
                continue
            if not entry.is_dir():
                diagnostics.append(
                    Diagnostic(
                        ERROR,
                        "RAPID1202",
                        f"Unexpected non-directory entry '{entry.name}' in evidence registry.",
                        entry,
                    )
                )
                continue
            try:
                validated_id = validate_run_id(entry.name)
                target_run_ids.append(validated_id)
            except ExecutionError as exc:
                diagnostics.append(
                    Diagnostic(
                        ERROR,
                        "RAPID1203",
                        str(exc),
                        entry,
                    )
                )

    total_records = 0
    valid_runs = 0
    for target_id in target_run_ids:
        try:
            _, _, _, verified_records, orphan_dirs = registry._scan_run_evidence(
                target_id
            )
            total_records += len(verified_records)
            valid_runs += 1
            for orphan_dir in orphan_dirs:
                diagnostics.append(
                    Diagnostic(
                        WARNING,
                        "RAPID1209",
                        (
                            f"Trailing evidence artifact '{orphan_dir.name}' detected for run '{target_id}' has no matching record '{orphan_dir.name}.json' (orphan directory). "
                            "The previous evidence write may have been interrupted. "
                            "Resolve or inspect the orphan before adding new evidence."
                        ),
                        orphan_dir,
                    )
                )

        except EvidenceError as exc:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    exc.code,
                    str(exc),
                    exc.path or (evidence_dir / target_id),
                )
            )
        except ExecutionError as exc:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID1203",
                    f"Evidence run binding failed for '{target_id}': {exc}",
                    exc.path or (evidence_dir / target_id),
                )
            )

    has_errors = any(d.level == ERROR for d in diagnostics)
    if not has_errors:
        diagnostics.insert(
            0,
            Diagnostic(
                INFO,
                "RAPID1200",
                f"Evidence registry valid ({total_records} record(s) across {valid_runs} run(s)).",
                evidence_dir if run_id is None else (evidence_dir / target_run_ids[0]),
            ),
        )
    return ValidationReport(tuple(diagnostics))


def validate_eval_registry(
    project_rapid_dir: Path,
    current_dir: Path | None = None,
    *,
    run_id: str | None = None,
) -> ValidationReport:
    """Validate optional `.rapid-os/evals/` registry using RAPID1220-RAPID1239 codes."""
    root, rapid_dir = _resolve_root_and_rapid_dir(project_rapid_dir, current_dir)
    evals_dir = rapid_dir / "evals"

    if rapid_dir.is_symlink() or evals_dir.is_symlink():
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID1224",
                    "Eval registry root cannot be a symlink.",
                    evals_dir,
                ),
            )
        )

    try:
        ensure_path_within_root(root, evals_dir)
    except ValueError as exc:
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID1224",
                    f"Eval registry root escapes project root: {exc}",
                    evals_dir,
                ),
            )
        )

    if not evals_dir.exists():
        if run_id is None:
            return ValidationReport(())
        try:
            validated_id = validate_run_id(run_id)
            run_reg = RunRegistry(root, rapid_dir)
            run_reg.get(validated_id)
            run_reg.get_contract(validated_id)
        except ExecutionError as exc:
            return ValidationReport(
                (
                    Diagnostic(
                        ERROR,
                        "RAPID1223",
                        str(exc),
                        exc.path or (rapid_dir / "runs" / str(run_id)),
                    ),
                )
            )
        return ValidationReport(
            (
                Diagnostic(
                    INFO,
                    "RAPID1220",
                    f"Eval registry valid for run '{validated_id}' (0 report(s)).",
                    evals_dir / validated_id,
                ),
            )
        )

    if not evals_dir.is_dir():
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID1224",
                    "Eval registry path is not a directory.",
                    evals_dir,
                ),
            )
        )

    diagnostics: list[Diagnostic] = []
    registry = EvalRegistry(root, rapid_dir)
    target_run_ids: list[str] = []

    if run_id is not None:
        try:
            target_run_ids.append(validate_run_id(run_id))
        except ExecutionError as exc:
            return ValidationReport(
                (
                    Diagnostic(
                        ERROR,
                        "RAPID1223",
                        str(exc),
                        evals_dir / str(run_id),
                    ),
                )
            )
    else:
        try:
            entries = sorted(evals_dir.iterdir(), key=lambda p: p.name)
        except OSError as exc:
            return ValidationReport(
                (
                    Diagnostic(
                        ERROR,
                        "RAPID1224",
                        f"Eval registry directory could not be read: {exc}",
                        evals_dir,
                    ),
                )
            )
        for entry in entries:
            if entry.is_symlink():
                diagnostics.append(
                    Diagnostic(
                        ERROR,
                        "RAPID1224",
                        f"Run evals directory '{entry.name}' cannot be a symlink.",
                        entry,
                    )
                )
                continue
            if not entry.is_dir():
                diagnostics.append(
                    Diagnostic(
                        ERROR,
                        "RAPID1221",
                        f"Unexpected non-directory entry '{entry.name}' in eval registry.",
                        entry,
                    )
                )
                continue
            try:
                validated_id = validate_run_id(entry.name)
                target_run_ids.append(validated_id)
            except ExecutionError as exc:
                diagnostics.append(
                    Diagnostic(
                        ERROR,
                        "RAPID1223",
                        str(exc),
                        entry,
                    )
                )

    total_reports = 0
    valid_runs = 0
    for target_id in target_run_ids:
        try:
            report_entries = registry.list_report_entries(target_id)
            total_reports += len(report_entries)
            valid_runs += 1
            if report_entries:
                latest_rev, latest_path, _, is_stale = report_entries[-1]
                if is_stale:
                    diagnostics.append(
                        Diagnostic(
                            WARNING,
                            "RAPID1227",
                            f"Stored EvaluationReport '{latest_path.name}' (revision {latest_rev}) for run '{target_id}' is stale relative to current run state or evidence set.",
                            latest_path,
                        )
                    )
        except EvaluationError as exc:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    exc.code,
                    str(exc),
                    exc.path or (evals_dir / target_id),
                )
            )
        except (ExecutionError, EvidenceError) as exc:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID1223",
                    f"Evaluation run/evidence binding failed for '{target_id}': {exc}",
                    getattr(exc, "path", None) or (evals_dir / target_id),
                )
            )
        except SpecRegistryError as exc:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    exc.code,
                    f"Evaluation of run '{target_id}' could not read its spec: {exc}",
                    getattr(exc, "path", None) or (evals_dir / target_id),
                )
            )
        except Exception as exc:  # a broken artifact is a diagnostic, never a traceback of `rapid validate`
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID1223",
                    f"Evaluation of run '{target_id}' failed unexpectedly: {type(exc).__name__}: {exc}",
                    evals_dir / target_id,
                )
            )

    has_errors = any(d.level == ERROR for d in diagnostics)
    if not has_errors:
        diagnostics.insert(
            0,
            Diagnostic(
                INFO,
                "RAPID1220",
                f"Eval registry valid ({total_reports} report(s) across {valid_runs} run(s)).",
                evals_dir if run_id is None else (evals_dir / target_run_ids[0]),
            ),
        )
    return ValidationReport(tuple(diagnostics))



def validate_harness_registry(
    project_rapid_dir: Path | None = None,
    current_dir: Path | None = None,
) -> ValidationReport:
    """Validate built-in harness profiles and optional `.rapid-os/harnesses/` registry using RAPID1100-RAPID1106 codes."""
    builtin_diagnostics: list[Diagnostic] = []
    for builtin_id, builtin_profile in sorted(BUILTIN_HARNESS_PROFILES.items()):
        try:
            validated_id = validate_harness_id(builtin_id, "builtin harness id")
            reconstructed = HarnessProfile.from_dict(
                builtin_profile.to_dict(),
                verify_digest=True,
                require_digest=True,
            )
            if reconstructed.id != validated_id:
                raise HarnessIdentityError(
                    f"Built-in HarnessProfile.id '{reconstructed.id}' does not match registry key '{validated_id}'."
                )
        except HarnessCapabilityError as exc:
            builtin_diagnostics.append(
                Diagnostic(
                    ERROR,
                    exc.code,
                    f"Invalid built-in harness profile '{builtin_id}': {exc}",
                )
            )

    if project_rapid_dir is None:
        if not builtin_diagnostics:
            builtin_diagnostics.append(
                Diagnostic(
                    INFO,
                    "RAPID1100",
                    f"Harness capability registry valid ({len(BUILTIN_HARNESS_PROFILES)} built-in profile(s)).",
                )
            )
        return ValidationReport(tuple(builtin_diagnostics))

    root, rapid_dir = _resolve_root_and_rapid_dir(project_rapid_dir, current_dir)
    harnesses_dir = rapid_dir / "harnesses"
    if not harnesses_dir.exists() and not harnesses_dir.is_symlink():
        return ValidationReport(tuple(builtin_diagnostics))

    if rapid_dir.is_symlink() or harnesses_dir.is_symlink():
        return ValidationReport(
            tuple(
                builtin_diagnostics
                + [
                    Diagnostic(
                        ERROR,
                        "RAPID1105",
                        "Harness registry root cannot be a symlink.",
                        harnesses_dir,
                    )
                ]
            )
        )

    try:
        ensure_path_within_root(root, harnesses_dir)
    except ValueError as exc:
        return ValidationReport(
            tuple(
                builtin_diagnostics
                + [
                    Diagnostic(
                        ERROR,
                        "RAPID1105",
                        f"Harness registry root escapes project root: {exc}",
                        harnesses_dir,
                    )
                ]
            )
        )

    if not harnesses_dir.is_dir():
        return ValidationReport(
            tuple(
                builtin_diagnostics
                + [
                    Diagnostic(
                        ERROR,
                        "RAPID1105",
                        "Harness registry path is not a directory.",
                        harnesses_dir,
                    )
                ]
            )
        )

    try:
        entries = sorted(harnesses_dir.iterdir(), key=lambda p: p.name)
    except OSError as exc:
        return ValidationReport(
            tuple(
                builtin_diagnostics
                + [
                    Diagnostic(
                        ERROR,
                        "RAPID1105",
                        f"Harness registry directory could not be read: {exc}",
                        harnesses_dir,
                    )
                ]
            )
        )

    diagnostics: list[Diagnostic] = list(builtin_diagnostics)
    valid_profiles = 0
    registry_helper = HarnessRegistry(root, rapid_dir)

    for entry in entries:
        if entry.is_symlink():
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID1105",
                    f"Harness profile entry '{entry.name}' cannot be a symlink.",
                    entry,
                )
            )
            continue

        try:
            ensure_path_within_root(root, entry)
        except ValueError as exc:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID1105",
                    f"Harness profile entry '{entry.name}' escapes project root: {exc}",
                    entry,
                )
            )
            continue

        if not entry.is_file() or not entry.name.endswith(".json"):
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID1102",
                    f"Unexpected non-profile entry '{entry.name}' inside .rapid-os/harnesses.",
                    entry,
                )
            )
            continue

        stem = entry.name[:-5]
        try:
            validated_stem = validate_harness_id(stem, "harness profile filename")
        except HarnessCapabilityError as exc:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    exc.code,
                    str(exc),
                    entry,
                )
            )
            continue

        try:
            registry_helper._read_project_profile_file(entry, validated_stem)
            valid_profiles += 1
        except HarnessCapabilityError as exc:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    exc.code,
                    str(exc),
                    exc.path or entry,
                )
            )

    if not any(d.level == ERROR for d in diagnostics):
        diagnostics.insert(
            0,
            Diagnostic(
                INFO,
                "RAPID1100",
                f"Harness capability registry valid ({valid_profiles} project profile(s), {len(BUILTIN_HARNESS_PROFILES)} built-in).",
                harnesses_dir,
            ),
        )

    return ValidationReport(tuple(diagnostics))


def validate_capability_lock(
    project_rapid_dir: Path,
    current_dir: Path | None = None,
) -> ValidationReport:
    """Validate optional `.rapid-os/capabilities.lock` when present using RAPID1100, RAPID1105, RAPID1111, and RAPID1112 codes."""
    root, rapid_dir = _resolve_root_and_rapid_dir(project_rapid_dir, current_dir)
    lock_file = rapid_dir / "capabilities.lock"
    if not lock_file.exists() and not lock_file.is_symlink():
        return ValidationReport(())

    if rapid_dir.is_symlink() or lock_file.is_symlink():
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID1105",
                    "Capabilities lock file cannot be a symlink.",
                    lock_file,
                ),
            )
        )

    try:
        ensure_path_within_root(root, lock_file)
    except ValueError as exc:
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID1105",
                    f"Capabilities lock file escapes project root: {exc}",
                    lock_file,
                ),
            )
        )

    if not lock_file.is_file():
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID1105",
                    "Capabilities lock path is not a regular file.",
                    lock_file,
                ),
            )
        )

    try:
        lock = load_capability_lock(root, rapid_dir)
    except HarnessCapabilityError as exc:
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    exc.code,
                    str(exc),
                    exc.path or lock_file,
                ),
            )
        )

    diagnostics: list[Diagnostic] = [
        Diagnostic(
            INFO,
            "RAPID1100",
            f"Capabilities lock valid ({len(lock.profiles)} profile(s)).",
            lock_file,
        )
    ]

    try:
        expected_lock = build_capability_lock(HarnessRegistry(root, rapid_dir))
        if lock.content_digest != expected_lock.content_digest:
            diagnostics.append(
                Diagnostic(
                    WARNING,
                    "RAPID1112",
                    "capabilities.lock is stale against active harness profiles; run 'rapid harness lock' to refresh.",
                    lock_file,
                )
            )
    except HarnessCapabilityError:
        # Active profile errors are reported by validate_harness_registry.
        pass

    return ValidationReport(tuple(diagnostics))


def validate_execution_policy(
    project_rapid_dir: Path,
    current_dir: Path | None = None,
) -> ValidationReport:
    """Validate optional `.rapid-os/policy.json` when present using RAPID1000-RAPID1008 codes."""
    root, rapid_dir = _resolve_root_and_rapid_dir(project_rapid_dir, current_dir)
    policy_file = rapid_dir / "policy.json"
    if not policy_file.exists() and not policy_file.is_symlink():
        return ValidationReport(())

    try:
        load_execution_policy(root, rapid_dir)
    except ExecutionError as exc:
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    exc.code,
                    str(exc),
                    exc.path or policy_file,
                ),
            )
        )

    return ValidationReport(
        (
            Diagnostic(
                INFO,
                "RAPID1000",
                "Execution policy configuration is valid.",
                policy_file,
            ),
        )
    )


def validate_run_registry(
    project_rapid_dir: Path,
    current_dir: Path | None = None,
) -> ValidationReport:
    """Validate optional `.rapid-os/runs/` registry when present using RAPID1000-RAPID1014 codes."""
    root, rapid_dir = _resolve_root_and_rapid_dir(project_rapid_dir, current_dir)
    runs_dir = rapid_dir / "runs"
    if not runs_dir.exists() and not runs_dir.is_symlink():
        return ValidationReport(())

    if runs_dir.is_symlink():
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID1008",
                    "Run registry root cannot be a symlink.",
                    runs_dir,
                ),
            )
        )

    try:
        ensure_path_within_root(root, runs_dir)
    except ValueError as exc:
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID1008",
                    f"Run registry root escapes project root: {exc}",
                    runs_dir,
                ),
            )
        )

    if not runs_dir.is_dir():
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID1008",
                    "Run registry path is not a directory.",
                    runs_dir,
                ),
            )
        )

    try:
        entries = sorted(runs_dir.iterdir(), key=lambda p: p.name)
    except OSError as exc:
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID1008",
                    f"Run registry directory could not be read: {exc}",
                    runs_dir,
                ),
            )
        )

    diagnostics: list[Diagnostic] = []
    valid_runs = 0
    registry_helper = RunRegistry(root, rapid_dir)
    spec_registry = SpecRegistry(root, rapid_dir)

    for run_entry in entries:
        if run_entry.is_symlink():
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID1008",
                    f"Run entry '{run_entry.name}' cannot be a symlink.",
                    run_entry,
                )
            )
            continue

        try:
            ensure_path_within_root(root, run_entry)
        except ValueError as exc:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID1008",
                    f"Run entry '{run_entry.name}' escapes project root: {exc}",
                    run_entry,
                )
            )
            continue

        if not run_entry.is_dir():
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID1001",
                    f"Unexpected non-directory entry '{run_entry.name}' inside .rapid-os/runs.",
                    run_entry,
                )
            )
            continue

        try:
            validate_run_id(run_entry.name)
        except ExecutionError as exc:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    exc.code,
                    str(exc),
                    run_entry,
                )
            )
            continue

        try:
            record = registry_helper._read_run_record_from_dir(run_entry, run_entry.name)
        except ExecutionError as exc:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    exc.code,
                    str(exc),
                    exc.path or (run_entry / "run.json"),
                )
            )
            continue

        run_has_error = False

        # Validate contract + context snapshots
        contract = None
        try:
            contract = registry_helper._read_and_verify_contract_from_dir(run_entry, record)
        except ExecutionError as exc:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    exc.code,
                    str(exc),
                    exc.path or (run_entry / "contract.json"),
                )
            )
            run_has_error = True

        # Validate spec binding against SpecRegistry if present
        if (rapid_dir / "specs").exists():
            try:
                pinned_rev = spec_registry.get_revision(
                    record.spec_id,
                    revision=record.spec_revision,
                )
                if (
                    contract is not None
                    and not pinned_rev.matches_content_digest(contract.spec_content_digest)
                ):
                    diagnostics.append(
                        Diagnostic(
                            ERROR,
                            "RAPID1003",
                            f"Run '{record.id}' contract spec_content_digest does not match pinned spec '{record.spec_id}@r{record.spec_revision}'.",
                            run_entry / "contract.json",
                        )
                    )
                    run_has_error = True
            except SpecRegistryError as exc:
                diagnostics.append(
                    Diagnostic(
                        ERROR,
                        "RAPID1003",
                        f"Run '{record.id}' is bound to invalid or missing spec '{record.spec_id}@r{record.spec_revision}': {exc}",
                        exc.path or (run_entry / "run.json"),
                    )
                )
                run_has_error = True

        # Validate states directory & full 1..current_state_revision sequence
        states_dir = run_entry / "states"
        if states_dir.is_symlink():
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID1008",
                    f"States path for run '{record.id}' cannot be a symlink.",
                    states_dir,
                )
            )
            continue

        if not states_dir.exists() or not states_dir.is_dir():
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID1011",
                    f"Missing 'states' directory for run '{record.id}'.",
                    states_dir,
                )
            )
            continue

        try:
            state_entries = sorted(states_dir.iterdir(), key=lambda p: p.name)
        except OSError as exc:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID1008",
                    f"States directory for run '{record.id}' could not be read: {exc}",
                    states_dir,
                )
            )
            continue

        canonical_state_files: dict[int, Path] = {}
        for state_entry in state_entries:
            if state_entry.is_symlink():
                diagnostics.append(
                    Diagnostic(
                        ERROR,
                        "RAPID1008",
                        f"State entry '{state_entry.name}' in run '{record.id}' cannot be a symlink.",
                        state_entry,
                    )
                )
                run_has_error = True
                continue

            if not state_entry.is_file() or not is_canonical_state_file_name(state_entry.name):
                diagnostics.append(
                    Diagnostic(
                        WARNING,
                        "RAPID1011",
                        f"Orphan or non-canonical state entry '{state_entry.name}' in run '{record.id}'.",
                        state_entry,
                    )
                )
                continue

            rev_num = int(state_entry.stem)
            canonical_state_files[rev_num] = state_entry

        verified_states: dict[int, RunState] = {}
        for expected_rev in range(1, record.current_state_revision + 1):
            expected_file = states_dir / format_state_file_name(expected_rev)
            if expected_rev not in canonical_state_files:
                diagnostics.append(
                    Diagnostic(
                        ERROR,
                        "RAPID1011",
                        f"Missing required historical state snapshot '{expected_file.name}' (expected 1..{record.current_state_revision}) for run '{record.id}'.",
                        expected_file,
                    )
                )
                run_has_error = True
                continue

            try:
                state_obj = registry_helper._read_and_verify_state_file(
                    record.id,
                    expected_rev,
                    expected_file,
                    contract=contract,
                )
                if expected_rev == 1:
                    verify_initial_run_state(state_obj)
                elif (expected_rev - 1) in verified_states:
                    verify_run_state_transition(
                        verified_states[expected_rev - 1],
                        state_obj,
                    )
                verified_states[expected_rev] = state_obj
            except ExecutionError as exc:
                diagnostics.append(
                    Diagnostic(
                        ERROR,
                        exc.code,
                        str(exc),
                        exc.path or expected_file,
                    )
                )
                run_has_error = True

        # Check for future/unreferenced canonical state files > current_state_revision
        for rev_num, state_file in sorted(canonical_state_files.items()):
            if rev_num <= record.current_state_revision:
                continue
            try:
                registry_helper._read_and_verify_state_file(
                    record.id,
                    rev_num,
                    state_file,
                    contract=contract,
                )
            except ExecutionError as exc:
                diagnostics.append(
                    Diagnostic(
                        ERROR,
                        exc.code,
                        str(exc),
                        exc.path or state_file,
                    )
                )
                run_has_error = True
                continue

            diagnostics.append(
                Diagnostic(
                    WARNING,
                    "RAPID1011",
                    f"Future or unreferenced state snapshot '{state_file.name}' exceeds current_state_revision ({record.current_state_revision}) for run '{record.id}'.",
                    state_file,
                )
            )

        if not run_has_error:
            valid_runs += 1

    if not any(d.level == ERROR for d in diagnostics):
        diagnostics.insert(
            0,
            Diagnostic(
                INFO,
                "RAPID1000",
                f"Run registry valid ({valid_runs} run(s)).",
                runs_dir,
            ),
        )

    return ValidationReport(tuple(diagnostics))



def validate_spec_registry(
    project_rapid_dir: Path,
    current_dir: Path | None = None,
) -> ValidationReport:
    """Validate optional `.rapid-os/specs/` registry when present using RAPID800-RAPID809 codes."""
    raw_dir = Path(project_rapid_dir)
    if (
        current_dir is None
        and raw_dir.name != ".rapid-os"
        and (raw_dir / ".rapid-os").exists()
    ):
        root = raw_dir
        rapid_dir = raw_dir / ".rapid-os"
    else:
        rapid_dir = raw_dir
        root = Path(current_dir) if current_dir is not None else rapid_dir.parent

    specs_dir = rapid_dir / "specs"
    if not specs_dir.exists() and not specs_dir.is_symlink():
        return ValidationReport(())

    if specs_dir.is_symlink():
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID808",
                    "Spec registry root cannot be a symlink.",
                    specs_dir,
                ),
            )
        )

    try:
        ensure_path_within_root(root, specs_dir)
    except ValueError as exc:
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID808",
                    f"Spec registry root escapes project root: {exc}",
                    specs_dir,
                ),
            )
        )

    if not specs_dir.is_dir():
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID808",
                    "Spec registry path is not a directory.",
                    specs_dir,
                ),
            )
        )

    try:
        entries = sorted(specs_dir.iterdir(), key=lambda p: p.name)
    except OSError as exc:
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID808",
                    f"Spec registry directory could not be read: {exc}",
                    specs_dir,
                ),
            )
        )

    diagnostics: list[Diagnostic] = []
    valid_specs = 0
    registry_helper = SpecRegistry(root, rapid_dir)

    for spec_entry in entries:
        if spec_entry.is_symlink():
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID808",
                    f"Spec entry '{spec_entry.name}' cannot be a symlink.",
                    spec_entry,
                )
            )
            continue

        try:
            ensure_path_within_root(root, spec_entry)
        except ValueError as exc:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID808",
                    str(exc),
                    spec_entry,
                )
            )
            continue

        if not spec_entry.is_dir():
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID801",
                    f"Unexpected non-directory entry '{spec_entry.name}' in spec registry.",
                    spec_entry,
                )
            )
            continue

        try:
            validate_spec_id(spec_entry.name, "spec directory")
        except DuplicateSpecIdentityError as exc:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID806",
                    str(exc),
                    spec_entry,
                )
            )
            continue

        record_file = spec_entry / "spec.json"
        if record_file.is_symlink():
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID808",
                    f"Spec record '{record_file}' cannot be a symlink.",
                    record_file,
                )
            )
            continue
        if not record_file.exists():
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID801",
                    f"Spec record 'spec.json' missing for '{spec_entry.name}'.",
                    record_file,
                )
            )
            continue
        if not record_file.is_file():
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID808",
                    f"Spec record '{record_file}' is not a regular file.",
                    record_file,
                )
            )
            continue

        try:
            raw_record = record_file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID808",
                    f"Spec record '{record_file}' could not be read: {exc}",
                    record_file,
                )
            )
            continue

        try:
            record_payload = json.loads(raw_record)
        except json.JSONDecodeError as exc:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID801",
                    f"Spec record is invalid JSON: {exc.msg}",
                    record_file,
                )
            )
            continue

        if not isinstance(record_payload, dict):
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID801",
                    "Spec record must be a JSON object.",
                    record_file,
                )
            )
            continue

        if "id" in record_payload and isinstance(record_payload["id"], str):
            try:
                validate_spec_id(record_payload["id"], "SpecRecord.id")
            except DuplicateSpecIdentityError as exc:
                diagnostics.append(
                    Diagnostic(
                        ERROR,
                        "RAPID806",
                        str(exc),
                        record_file,
                    )
                )
                continue
            if record_payload["id"] != spec_entry.name:
                diagnostics.append(
                    Diagnostic(
                        ERROR,
                        "RAPID806",
                        f"Spec record id '{record_payload['id']}' does not match directory '{spec_entry.name}'.",
                        record_file,
                    )
                )
                continue

        try:
            record = SpecRecord.from_dict(record_payload)
        except SpecRegistryError as exc:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    exc.code,
                    str(exc),
                    record_file,
                )
            )
            continue

        revisions_dir = spec_entry / "revisions"
        if revisions_dir.is_symlink():
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID808",
                    f"Revisions path '{revisions_dir}' cannot be a symlink.",
                    revisions_dir,
                )
            )
            continue

        if not revisions_dir.exists() or not revisions_dir.is_dir():
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID802",
                    f"Revisions directory missing for spec '{record.id}' (current_revision={record.current_revision}).",
                    revisions_dir,
                )
            )
            continue

        spec_has_error = False
        expected_revisions = range(1, record.current_revision + 1)
        expected_rev_names: set[str] = set()

        for rev_num in expected_revisions:
            rev_name = format_revision_dir_name(rev_num)
            expected_rev_names.add(rev_name)
            rev_entry = revisions_dir / rev_name

            if rev_entry.is_symlink():
                diagnostics.append(
                    Diagnostic(
                        ERROR,
                        "RAPID808",
                        f"Revision entry '{rev_name}' cannot be a symlink.",
                        rev_entry,
                    )
                )
                spec_has_error = True
                continue

            if not rev_entry.exists() or not rev_entry.is_dir():
                if rev_num == record.current_revision:
                    msg = (
                        f"Current revision r{rev_num} ({rev_name}) directory missing "
                        f"for spec '{record.id}'."
                    )
                else:
                    msg = (
                        f"Required historical revision r{rev_num} ({rev_name}) directory missing "
                        f"for spec '{record.id}' (current_revision={record.current_revision})."
                    )
                diagnostics.append(
                    Diagnostic(
                        ERROR,
                        "RAPID802",
                        msg,
                        rev_entry,
                    )
                )
                spec_has_error = True
                continue

            try:
                registry_helper._read_and_verify_revision_dir(
                    record.id,
                    rev_num,
                    rev_entry,
                )
            except SpecRegistryError as exc:
                diag_path = Path(exc.path) if exc.path is not None else rev_entry
                diagnostics.append(
                    Diagnostic(
                        ERROR,
                        exc.code,
                        str(exc),
                        diag_path,
                    )
                )
                spec_has_error = True

        try:
            rev_entries = sorted(revisions_dir.iterdir(), key=lambda p: p.name)
        except OSError as exc:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID808",
                    f"Revisions directory '{revisions_dir}' could not be read: {exc}",
                    revisions_dir,
                )
            )
            continue

        for rev_entry in rev_entries:
            if rev_entry.name in expected_rev_names:
                continue

            if rev_entry.is_symlink():
                diagnostics.append(
                    Diagnostic(
                        ERROR,
                        "RAPID808",
                        f"Revision entry '{rev_entry.name}' cannot be a symlink.",
                        rev_entry,
                    )
                )
                spec_has_error = True
                continue

            if not rev_entry.is_dir() or not is_canonical_revision_dir_name(
                rev_entry.name
            ):
                diagnostics.append(
                    Diagnostic(
                        WARNING,
                        "RAPID809",
                        f"Orphan or non-canonical revision entry '{rev_entry.name}' in spec '{record.id}'.",
                        rev_entry,
                    )
                )
                continue

            diagnostics.append(
                Diagnostic(
                    WARNING,
                    "RAPID809",
                    f"Orphan or unreferenced revision directory '{rev_entry.name}' exceeds current_revision ({record.current_revision}) for spec '{record.id}'.",
                    rev_entry,
                )
            )

        if not spec_has_error:
            valid_specs += 1

    if not any(d.level == ERROR for d in diagnostics):
        diagnostics.insert(
            0,
            Diagnostic(
                INFO,
                "RAPID800",
                f"Spec registry valid ({valid_specs} spec(s)).",
                specs_dir,
            ),
        )

    return ValidationReport(tuple(diagnostics))


def validate_project_intelligence(
    project_rapid_dir: Path,
    current_dir: Path | None = None,
) -> ValidationReport:
    """Validate optional `.rapid-os/project.json` snapshot when present using RAPID6xx codes."""
    snapshot_file = Path(project_rapid_dir) / "project.json"
    if not snapshot_file.exists():
        return ValidationReport(())

    try:
        raw_content = snapshot_file.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID602",
                    f"Project intelligence snapshot could not be read: {exc}",
                    snapshot_file,
                ),
            )
        )

    try:
        payload = json.loads(raw_content)
    except json.JSONDecodeError as exc:
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID601",
                    f"Project intelligence snapshot is invalid JSON: {exc.msg}",
                    snapshot_file,
                ),
            )
        )

    if not isinstance(payload, dict):
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID604",
                    "Project intelligence snapshot must be a JSON object.",
                    snapshot_file,
                ),
            )
        )

    schema_version = payload.get("schema_version")
    if (
        isinstance(schema_version, bool)
        or not isinstance(schema_version, int)
        or schema_version != PROJECT_MODEL_SCHEMA_VERSION
    ):
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID603",
                    f"Unsupported project intelligence schema_version '{schema_version}': expected {PROJECT_MODEL_SCHEMA_VERSION}.",
                    snapshot_file,
                ),
            )
        )

    try:
        root = Path(current_dir) if current_dir is not None else Path(project_rapid_dir).parent
        model = ProjectModel.from_dict(payload, root=root)
    except ValueError as exc:
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID604",
                    f"Project intelligence snapshot schema is invalid: {exc}",
                    snapshot_file,
                ),
            )
        )

    return ValidationReport(
        (
            Diagnostic(
                INFO,
                "RAPID600",
                f"Project intelligence snapshot valid ({len(model.facts)} fact(s)).",
                snapshot_file,
            ),
        )
    )


def validate_project_standards(project_rapid_dir: Path):
    diagnostics = []
    standards_dir = project_rapid_dir / "standards"

    if not project_rapid_dir.exists():
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID200",
                    "Rapid OS project directory is missing. Run 'rapid init' first.",
                    project_rapid_dir,
                ),
            )
        )

    if not standards_dir.exists():
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID201",
                    "Project standards directory is missing.",
                    standards_dir,
                ),
            )
        )

    for filename in REQUIRED_STANDARD_FILES:
        path = standards_dir / filename
        if not path.exists():
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID202",
                    f"Required standard missing: {filename}",
                    path,
                )
            )
            continue
        diagnostics.extend(_validate_markdown_context_file(path, required=True))

    for filename in OPTIONAL_STANDARD_FILES:
        path = standards_dir / filename
        # The business rules live in docs/BUSINESS_RULES.md once the onboarding wrote them there.
        if filename == "business.md" and (standards_dir.parent.parent / "docs" / "BUSINESS_RULES.md").is_file():
            if path.exists():
                diagnostics.extend(_validate_markdown_context_file(path, required=False))
            continue
        if not path.exists():
            diagnostics.append(
                Diagnostic(
                    WARNING,
                    "RAPID203",
                    f"Optional standard missing: {filename}",
                    path,
                )
            )
            continue
        diagnostics.extend(_validate_markdown_context_file(path, required=False))

    # Only stacks with a backend get the architecture rule: nothing to warn about when it is absent.
    architecture = standards_dir / "architecture.md"
    if architecture.exists():
        diagnostics.extend(_validate_markdown_context_file(architecture, required=False))

    return ValidationReport(tuple(diagnostics))


def validate_project_config(config_file: Path, registry=DEFAULT_AGENT_REGISTRY):
    diagnostics = []
    config_result = inspect_project_config_file(config_file)

    if config_result.status == CONFIG_STATUS_MISSING:
        diagnostics.append(
            Diagnostic(
                WARNING,
                "RAPID300",
                "Project config missing; Rapid OS will use default tools.",
                config_file,
            )
        )
        config = config_result.config
    elif config_result.status == CONFIG_STATUS_INVALID_JSON:
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID301",
                    f"Project config is invalid JSON: {config_result.error}",
                    config_file,
                ),
            )
        )
    elif config_result.status == CONFIG_STATUS_IO_ERROR:
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID302",
                    f"Project config could not be read: {config_result.error}",
                    config_file,
                ),
            )
        )
    elif config_result.status == CONFIG_STATUS_INVALID_SCHEMA:
        if config_result.error and "Tool ids" in config_result.error:
            return ValidationReport(
                (
                    Diagnostic(
                        ERROR,
                        "RAPID305",
                        config_result.error,
                        config_file,
                    ),
                )
            )
        return ValidationReport(
            (
                Diagnostic(
                    ERROR,
                    "RAPID303",
                    config_result.error or "Project config field 'tools' must be a list.",
                    config_file,
                ),
            )
        )
    else:
        config = config_result.config

    if "design_rules" in config:
        from rapid_os.domain.design_rules import parse_rules

        try:
            parse_rules(config["design_rules"])
        except ValueError as exc:
            diagnostics.append(Diagnostic(ERROR, "RAPID303", str(exc), config_file))

    tools = config.get("tools", [])

    if not tools:
        diagnostics.append(
            Diagnostic(
                WARNING,
                "RAPID304",
                "No tools are selected in project config.",
                config_file,
            )
        )

    adapter_ids = set(registry.ids())
    known_tools = adapter_ids | set(KNOWN_RESEARCH_TOOLS)

    for tool in tools:
        if not isinstance(tool, str):
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID305",
                    "Tool ids in project config must be strings.",
                    config_file,
                )
            )
            continue
        if tool in KNOWN_RESEARCH_TOOLS:
            diagnostics.append(
                Diagnostic(
                    INFO,
                    "RAPID306",
                    f"Known research tool selected: {tool}",
                    config_file,
                )
            )
            continue
        if tool not in known_tools:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID307",
                    f"Unknown tool reference: {tool}",
                    config_file,
                    hint=(
                        "Use registered agents or known research tools: "
                        + ", ".join(sorted(known_tools))
                    ),
                )
            )
            continue
        diagnostics.extend(_validate_adapter_render_contract(tool, registry, config_file))

    return ValidationReport(tuple(diagnostics))


def validate_stack_topology(project_rapid_dir: Path, templates_dir: Path | None = None):
    standards_dir = project_rapid_dir / "standards"
    stack_file = standards_dir / "tech-stack.md"
    topology_file = standards_dir / "topology.md"

    if not stack_file.exists() or not topology_file.exists():
        return ValidationReport(())

    try:
        stack_content = stack_file.read_text(encoding="utf-8")
        topology_content = topology_file.read_text(encoding="utf-8")
    except OSError:
        return ValidationReport(())

    stack = infer_stack(stack_content)
    topology = infer_topology(topology_content)
    diagnostics = []

    if stack:
        diagnostics.append(
            Diagnostic(INFO, "RAPID400", f"Detected stack: {stack}", stack_file)
        )
    if topology:
        diagnostics.append(
            Diagnostic(
                INFO,
                "RAPID401",
                f"Detected topology: {topology}",
                topology_file,
            )
        )

    try:
        catalog = load_catalog(templates_dir if templates_dir is not None else TEMPLATES_DIR)
    except CatalogError:
        # RAPID1401 is reported by validate_templates; skip compatibility checks here.
        catalog = None

    if catalog is not None and stack and topology and catalog.is_compatible(stack, topology) is False:
        if topology == "doc-site":
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID403",
                    "doc-site topology should use docs-modern stack.",
                    stack_file,
                )
            )
        elif catalog.compatible_topologies(stack) == ("doc-site",):
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID402",
                    f"{stack} stack should use doc-site topology.",
                    topology_file,
                )
            )
        else:
            entry = catalog.entry(stack)
            if topology == "front-end-only" and entry is not None and entry.component == "backend":
                message = (
                    f"{stack} stack requires backend/database capabilities and conflicts with "
                    f"{topology} topology."
                )
            else:
                compatible = ", ".join(catalog.compatible_topologies(stack))
                message = f"{stack} is not compatible with {topology} (compatible: {compatible})."
            diagnostics.append(Diagnostic(ERROR, "RAPID404", message, stack_file))
    if topology == "fullstack-baas" and stack == "python-ai":
        diagnostics.append(
            Diagnostic(
                WARNING,
                "RAPID405",
                "fullstack-baas is tuned for integrated web apps; verify this Python AI pairing is intentional.",
                stack_file,
            )
        )

    return ValidationReport(tuple(diagnostics))


def validate_composed_context(project_rapid_dir: Path, current_dir: Path):
    diagnostics = []
    context = compose_project_context(project_rapid_dir, current_dir)

    if not context.strip():
        diagnostics.append(
            Diagnostic(
                ERROR,
                "RAPID500",
                "Assembled project context is empty.",
                project_rapid_dir / "standards",
            )
        )
        return ValidationReport(tuple(diagnostics))

    diagnostics.append(
        Diagnostic(
            INFO,
            "RAPID501",
            f"Assembled project context length: {len(context)} characters.",
            project_rapid_dir,
        )
    )

    placeholders = detect_placeholders(context)
    if placeholders:
        diagnostics.append(
            Diagnostic(
                WARNING,
                "RAPID502",
                "Assembled project context contains unresolved placeholders: "
                + ", ".join(placeholders),
                project_rapid_dir,
            )
        )

    return ValidationReport(tuple(diagnostics))


def inspect_project_context(
    project_rapid_dir: Path,
    current_dir: Path,
    config_file: Path,
):
    context = compose_project_context(project_rapid_dir, current_dir)
    diagnostics = list(validate_project_standards(project_rapid_dir).diagnostics)
    config_report = validate_project_config(config_file)
    diagnostics.extend(
        diagnostic for diagnostic in config_report.diagnostics if diagnostic.level == ERROR
    )
    diagnostics.extend(validate_composed_context(project_rapid_dir, current_dir).diagnostics)
    selected_tools = _read_selected_tools(config_file)

    return ContextInspection(
        report=ValidationReport(tuple(diagnostics)),
        context=context,
        included_sections=_included_context_sections(project_rapid_dir, current_dir),
        selected_tools=tuple(selected_tools),
    )


def validate_compiled_context(
    compiled: CompiledContext,
    load_errors=(),
) -> ValidationReport:
    """Validate a CompiledContext and any source load errors using RAPID7xx codes."""
    diagnostics: list[Diagnostic] = []

    for load_error in load_errors or ():
        err_path = getattr(load_error, "path", None)
        path_obj = Path(err_path) if err_path else None
        source_id = getattr(load_error, "source_id", "unknown")
        err_msg = getattr(load_error, "message", str(load_error))
        err_code = getattr(load_error, "code", None) or "RAPID704"
        diagnostics.append(
            Diagnostic(
                ERROR,
                err_code,
                f"Context source '{source_id}' could not be read: {err_msg}",
                path_obj,
            )
        )

    for skipped in compiled.manifest.skipped:
        if skipped.required:
            path_obj = Path(skipped.path) if skipped.path else None
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID701",
                    f"Required context source missing or empty: {skipped.source_id} ({skipped.reason})",
                    path_obj,
                )
            )

    for conflict in compiled.manifest.conflicts:
        diagnostics.append(
            Diagnostic(
                WARNING,
                "RAPID703",
                (
                    f"Context conflict detected in '{conflict.category}' between "
                    f"{', '.join(conflict.sources)} (winner: {conflict.winner}): {conflict.reason}"
                ),
            )
        )

    diagnostics.append(
        Diagnostic(
            INFO,
            "RAPID700",
            (
                f"Context compiled ({compiled.manifest.compiled_chars}/"
                f"{compiled.manifest.budget_max_chars} chars, "
                f"{len(compiled.manifest.selected)} fragment(s))."
            ),
        )
    )

    return ValidationReport(tuple(diagnostics))


def validate_context_compilation(
    request: ContextRequest | dict | None,
    sources: Iterable[ContextSource] = (),
    project_model: ProjectModel | None = None,
    policy: ContextPolicy = DEFAULT_CONTEXT_POLICY,
    load_errors=(),
) -> ValidationReport:
    """Compile and validate context, emitting RAPID700-RAPID705 diagnostics."""
    diagnostics: list[Diagnostic] = []

    for load_error in load_errors or ():
        err_path = getattr(load_error, "path", None)
        path_obj = Path(err_path) if err_path else None
        source_id = getattr(load_error, "source_id", "unknown")
        err_msg = getattr(load_error, "message", str(load_error))
        err_code = getattr(load_error, "code", None) or "RAPID704"
        diagnostics.append(
            Diagnostic(
                ERROR,
                err_code,
                f"Context source '{source_id}' could not be read: {err_msg}",
                path_obj,
            )
        )

    resolved_request: ContextRequest | None = None
    if isinstance(request, ContextRequest):
        resolved_request = request
    elif isinstance(request, dict):
        try:
            resolved_request = ContextRequest(**request)
        except (TypeError, ValueError) as exc:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID705",
                    f"Invalid ContextRequest: {exc}",
                )
            )
            return ValidationReport(tuple(diagnostics))
    else:
        diagnostics.append(
            Diagnostic(
                ERROR,
                "RAPID705",
                "Invalid ContextRequest: request must be a ContextRequest instance.",
            )
        )
        return ValidationReport(tuple(diagnostics))

    compiler = ContextCompiler()
    try:
        compiled = compiler.compile(
            request=resolved_request,
            sources=tuple(sources),
            project_model=project_model,
            policy=policy,
        )
    except ContextRequiredSourceMissingError as exc:
        if exc.manifest is not None:
            for skipped in exc.manifest.skipped:
                if skipped.required:
                    path_obj = Path(skipped.path) if skipped.path else None
                    diagnostics.append(
                        Diagnostic(
                            ERROR,
                            "RAPID701",
                            f"Required context source missing or empty: {skipped.source_id} ({skipped.reason})",
                            path_obj,
                        )
                    )
            for conflict in exc.manifest.conflicts:
                diagnostics.append(
                    Diagnostic(
                        WARNING,
                        "RAPID703",
                        (
                            f"Context conflict detected in '{conflict.category}' between "
                            f"{', '.join(conflict.sources)} (winner: {conflict.winner}): {conflict.reason}"
                        ),
                    )
                )
        else:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID701",
                    f"Required context source missing: {exc}",
                )
            )
        return ValidationReport(tuple(diagnostics))
    except ContextBudgetExceededError as exc:
        diagnostics.append(
            Diagnostic(
                ERROR,
                "RAPID702",
                f"Context budget exceeded by required sources: {exc}",
            )
        )
        return ValidationReport(tuple(diagnostics))
    except ValueError as exc:
        diagnostics.append(
            Diagnostic(
                ERROR,
                "RAPID705",
                f"Invalid ContextRequest or context sources: {exc}",
            )
        )
        return ValidationReport(tuple(diagnostics))

    compiled_report = validate_compiled_context(compiled, load_errors=())
    return ValidationReport(tuple(diagnostics)).merge(compiled_report)


def infer_stack(content: str):
    if is_generic_stack(content):
        return "generic"
    marked = re.search(r"<!--\s*rapid-stack:\s*(?:\w+)=([\w-]+)", content)
    if marked:
        return marked.group(1)
    normalized = content.lower()
    if "python api" in normalized:
        return "python-api"
    if "modern docs" in normalized or "docusaurus" in normalized:
        return "docs-modern"
    if "python ai agent" in normalized or "fastapi" in normalized:
        return "python-ai"
    if "nodejs ai agent" in normalized or "bun.js" in normalized:
        return "nodejs-ai"
    if "creative & motion" in normalized:
        return "frontend-creative"
    if "modern web" in normalized or "next.js" in normalized:
        return "web-modern"
    return None


# A topology page names itself (`<!-- rapid-topology: mobile-backend -->`): read before any phrase, so a page
# that mentions "BaaS" or "backend only" in passing is not taken for another topology.
_TOPOLOGY_MARKER = re.compile(r"<!--\s*rapid-topology:\s*([a-z0-9-]+)\s*-->")


def infer_topology(content: str):
    marker = _TOPOLOGY_MARKER.search(content)
    if marker:
        return marker.group(1)
    normalized = content.lower()
    if "documentation site" in normalized or "docusaurus.config" in normalized:
        return "doc-site"
    if "backend only" in normalized or "frontend:** none" in normalized:
        return "backend-only"
    if "frontend only" in normalized or "backend:** none" in normalized:
        return "front-end-only"
    if "serverless" in normalized or "baas" in normalized:
        return "fullstack-baas"
    if "separated frontend" in normalized or "decoupled" in normalized:
        return "fullstack-separated"
    return None


def _iter_template_files(templates_dir: Path):
    for directory_name in REQUIRED_TEMPLATE_DIRS:
        directory = templates_dir / directory_name
        if directory.exists() and directory.is_dir():
            yield from sorted(path for path in directory.rglob("*") if path.is_file())


def _validate_template_file(path: Path):
    diagnostics = []
    try:
        content = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return (
            Diagnostic(
                ERROR,
                "RAPID106",
                "Template file is not valid UTF-8.",
                path,
            ),
        )
    except OSError as exc:
        return (
            Diagnostic(
                ERROR,
                "RAPID107",
                f"Template file could not be read: {exc}",
                path,
            ),
        )

    if not content.strip():
        diagnostics.append(
            Diagnostic(WARNING, "RAPID108", "Template file is empty.", path)
        )

    if path.suffix.lower() == ".json":
        try:
            json.loads(content)
        except json.JSONDecodeError as exc:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID109",
                    f"Template JSON is invalid: {exc.msg}",
                    path,
                )
            )

    # Shipped templates may intentionally carry substitution tokens such as [PASSWORD].
    # RAPID110 is for templates authored in a project, not Rapid's own source templates.
    placeholders = detect_placeholders(content) if not path.is_relative_to(TEMPLATES_DIR) else ()
    if placeholders:
        diagnostics.append(
            Diagnostic(
                WARNING,
                "RAPID110",
                "Template contains unresolved placeholders: "
                + ", ".join(placeholders),
                path,
            )
        )

    return tuple(diagnostics)


def _validate_markdown_context_file(path: Path, required: bool):
    diagnostics = []
    try:
        content = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return (
            Diagnostic(
                ERROR,
                "RAPID204",
                "Standard file is not valid UTF-8.",
                path,
            ),
        )
    except OSError as exc:
        return (
            Diagnostic(
                ERROR,
                "RAPID205",
                f"Standard file could not be read: {exc}",
                path,
            ),
        )

    if required and not content.strip():
        diagnostics.append(
            Diagnostic(ERROR, "RAPID206", "Required standard file is empty.", path)
        )
    elif not content.strip():
        diagnostics.append(
            Diagnostic(WARNING, "RAPID207", "Optional standard file is empty.", path)
        )

    placeholders = detect_placeholders(content)
    if placeholders:
        diagnostics.append(
            Diagnostic(
                WARNING,
                "RAPID208",
                "Standard file contains unresolved placeholders: "
                + ", ".join(placeholders),
                path,
            )
        )

    return tuple(diagnostics)


def _validate_adapter_render_contract(tool: str, registry, path: Path):
    diagnostics = []
    try:
        adapter = registry.get(tool)
    except KeyError:
        return (
            Diagnostic(
                ERROR,
                "RAPID308",
                f"Selected agent has no registered adapter: {tool}",
                path,
            ),
        )

    try:
        rendered = adapter.render("Rapid OS validation context")
    except Exception as exc:
        return (
            Diagnostic(
                ERROR,
                "RAPID309",
                f"Adapter '{tool}' failed to render validation context: {exc}",
                path,
            ),
        )

    for output in adapter.outputs:
        relative_path = output.relative_path
        if relative_path not in rendered:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID310",
                    f"Adapter '{tool}' did not render declared output: {relative_path.as_posix()}",
                    path,
                )
            )
        if relative_path.is_absolute() or ".." in relative_path.parts:
            diagnostics.append(
                Diagnostic(
                    ERROR,
                    "RAPID311",
                    f"Adapter '{tool}' declares unsafe output path: {relative_path.as_posix()}",
                    path,
                )
            )

    return tuple(diagnostics)


def _read_selected_tools(config_file: Path):
    result = inspect_project_config_file(config_file)
    if not result.is_valid:
        return ()
    tools = result.config.get("tools", [])
    return tuple(tool for tool in tools if isinstance(tool, str))


def _included_context_sections(project_rapid_dir: Path, current_dir: Path):
    sections = []
    standards_dir = project_rapid_dir / "standards"
    for filename in STANDARDS_PRIORITY:
        if (standards_dir / filename).exists():
            sections.append(filename)
    if (current_dir / "references" / "VISION_CONTEXT.md").exists():
        sections.append("references/VISION_CONTEXT.md")
    return tuple(sections)
