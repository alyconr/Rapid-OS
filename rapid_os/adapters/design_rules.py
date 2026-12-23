"""Resolve project policy and discover protected sources on each verification."""

import os
from pathlib import Path

from rapid_os.adapters.native_design import analyze
from rapid_os.adapters.architecture_files import load_config
from rapid_os.adapters.setup_store import read_setup_file
from rapid_os.core.config import load_project_config
from rapid_os.core.filesystem import resolve_child_path
from rapid_os.core.i18n import tr
from rapid_os.domain.design_rules import (STACK_LANGUAGES, DesignReport, DesignRule, evaluate_design,
                                          parse_rules, supports_rule)
from rapid_os.domain.design_scope import matches_scope
from rapid_os.domain.evidence import RunEvidence
from rapid_os.domain.execution import ExecutionContract, RunState
from rapid_os.domain.policy import InvalidTaskTransitionError
from rapid_os.domain.python_design import DesignViolation


def project_rules(rapid_dir: Path) -> tuple[DesignRule, ...]:
    config = load_project_config(rapid_dir / "config.json", strict=True)
    return parse_rules(config.get("design_rules", ()))


def validate_profile(rapid_dir: Path, rules: tuple[DesignRule, ...]) -> None:
    state, error = read_setup_file(rapid_dir)
    if error:
        raise ValueError(error)
    backend = state.stacks.get("backend") if state else None
    profiles = load_config(rapid_dir) or ()
    for rule in rules:
        if not (backend and supports_rule(backend.id, rule)
                and any(p.language == STACK_LANGUAGES[backend.id] and p.component == "backend" for p in profiles)):
            raise ValueError(f"{rule.kind} requires a compatible {rule.language or 'python'} backend and its architecture.json.")


def _discover(root, scopes, errors):
    """Prune unrelated trees and never descend through symlinks or directory junctions."""
    pending = [root]
    while pending:
        folder = pending.pop()
        try:
            with os.scandir(folder) as entries:
                for entry in entries:
                    path = Path(entry.path)
                    relative = path.relative_to(root).as_posix()
                    file_match = any(matches_scope(s, relative, language=lang) for s, lang in scopes)
                    directory_match = (not entry.name.startswith(".") and entry.name not in ("__pycache__", "node_modules")
                                       and any(matches_scope(s, relative, language=lang, directory=True)
                                               for s, lang in scopes))
                    if not file_match and not directory_match:
                        continue
                    if entry.is_symlink() or (directory_match and entry.is_dir() and path.resolve() != path):
                        errors.append(DesignViolation("scope", relative, 1, relative,
                                                      tr("cannot safely inspect this design scope")))
                    elif directory_match and entry.is_dir():
                        pending.append(path)
                    elif file_match and entry.is_file():
                        yield relative
        except (OSError, RuntimeError):
            relative = folder.relative_to(root).as_posix()
            errors.append(DesignViolation("scope", relative, 1, relative,
                                          tr("cannot safely inspect this design scope")))


def design_report(root: Path, rules: tuple[DesignRule, ...]):
    root = Path(root).resolve()
    paths = {s.split(":")[0] for rule in rules for s in rule.symbols}
    scopes = sorted({(rule.scope, rule.language) for rule in rules if rule.scope})
    errors = []
    if scopes:
        paths.update(_discover(root, scopes, errors))
    sources = {}
    for relative in sorted(paths):
        try:
            path = resolve_child_path(root, relative)
            if path.is_file():
                sources[relative] = path.read_text(encoding="utf-8-sig")
                continue
        except (ValueError, OSError, RuntimeError):
            pass
        if any(matches_scope(scope, relative, language=lang) for scope, lang in scopes):
            errors.append(DesignViolation("scope", relative, 1, relative, tr("missing or unreadable source file")))
    report = evaluate_design(rules, sources, analyze=lambda lang, texts: analyze(root, lang, texts))
    report.violations.extend(sorted(errors, key=lambda v: v.file))
    return report


def design_violations(root: Path, rules: tuple[DesignRule, ...]):
    return design_report(root, rules).violations


class TaskDesignError(InvalidTaskTransitionError):
    default_code = "RAPID1420"

    def __init__(self, message, violations=()):
        super().__init__(message)
        self.violations = violations


def check_design_guard(workspace: Path, rapid_dir: Path, contract: ExecutionContract) -> None:
    from rapid_os.adapters.design_guard import guard_violations

    problems = guard_violations(workspace, rapid_dir, contract.design_rules, contract.design_guard)
    if problems:
        raise TaskDesignError(tr("Protected design inputs have changed."), problems)


def check_task_design(workspace: Path, rapid_dir: Path, contract: ExecutionContract) -> DesignReport:
    """Read the frozen selectors against the run's current working directory."""
    check_design_guard(workspace, rapid_dir, contract)
    report = design_report(workspace, contract.design_rules)
    if report.violations:
        raise TaskDesignError(tr("Design rules failed. Correct the findings and retry task completion."),
                              report.violations)
    return report


def require_task_design(
    contract: ExecutionContract, state: RunState, task_id: str, workspace: Path | None, rapid_dir: Path,
    evidence: RunEvidence | None,
) -> None:
    """Guard the state transition itself, including the lower-level run task command."""
    from rapid_os.domain.evals import covers_design_tests

    if workspace is None:
        raise TaskDesignError(tr("Design rules require verification with `rapid task done {task_id}`.").format(
            task_id=task_id))
    check_task_design(workspace, rapid_dir, contract)
    required = contract.design_test_ids
    if required and (
        evidence is None or evidence.run_id != contract.run_id or evidence.contract_digest != contract.contract_digest
        or evidence.state_revision != state.revision or evidence.task_ids != (task_id,) or evidence.gate_ids
        or evidence.payload.get("test_command") is not True or evidence.payload.get("exit_code") != 0
        or not covers_design_tests(evidence, required)
    ):
        raise TaskDesignError(tr(
            "Missing design test evidence for {task_id}. Run `rapid task done {task_id}` again."
        ).format(task_id=task_id))
