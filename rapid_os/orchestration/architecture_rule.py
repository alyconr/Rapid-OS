"""Where `rapid arch check` finds the architecture rule, and whether the run demands it.

A run in a git worktree analyses the worktree's code, but the ledger and the rule live in the
main project: the worktree has no `.rapid-os/`. So, when the rule is not in the current
directory and there is an active run whose contract has `gate.architecture`, the rule is read
from the project the session belongs to. A run that demands the gate never passes without a rule.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from rapid_os.adapters.architecture_files import config_path, load_config
from rapid_os.adapters.design_rules import design_violations, project_rules, validate_profile
from rapid_os.adapters.design_guard import guard_violations
from rapid_os.adapters.run_registry import RunRegistry
from rapid_os.core.i18n import N_, tr
from rapid_os.domain.architecture import ArchitectureConfig, ArchitectureConfigError
from rapid_os.domain.design_rules import DesignRule
from rapid_os.domain.policy import ARCHITECTURE_GATE_ID
from rapid_os.orchestration.git import run_git
from rapid_os.orchestration.session import load_session

# Shown through tr().
RUN_DEMANDS_RULE_MESSAGE = N_("RAPID1420 the run demands gate.architecture and there is no architecture.json")
FINAL_CHECK_CODE = "RAPID1422"


@dataclass(frozen=True)
class ArchitectureRule:
    configs: tuple[ArchitectureConfig, ...]
    source: Path | None  # the architecture.json that was read
    run_demands_gate: bool
    design_rules: tuple[DesignRule, ...] = ()
    guard_findings: tuple = ()

    @property
    def config(self) -> ArchitectureConfig | None:
        """The first rule (the backend's): kept for callers that look at one."""
        return self.configs[0] if self.configs else None


def _main_project_rapid_dir(current_dir: Path) -> Path | None:
    """`.rapid-os` of the main project when `current_dir` is a linked git worktree, else None."""
    try:
        proc = run_git(current_dir, "rev-parse", "--git-common-dir")
    except OSError:
        return None
    if proc.returncode != 0 or not proc.stdout.strip():
        return None
    common = (current_dir / proc.stdout.strip()).resolve()
    own_git = (current_dir / ".git").resolve()
    if common.name != ".git" or common == own_git:
        return None
    return common.parent / ".rapid-os"


main_project_rapid_dir = _main_project_rapid_dir


def _active_contract(rapid_dir: Path):
    """Use the frozen policy of an open run, including when called from its worktree."""
    try:
        session = load_session(rapid_dir)
        if session is None or not session.active_run_id:
            return None
        registry = RunRegistry(rapid_dir.parent, rapid_dir)
        contract = registry.get_contract(session.active_run_id)
        if not registry.get_state(session.active_run_id).status.is_terminal:
            return contract
    except Exception as exc:
        raise ArchitectureConfigError(f"RAPID1420 Cannot read active policy: {exc}") from exc
    return None


def resolve_architecture_rule(current_dir: Path, project_rapid_dir: Path) -> ArchitectureRule:
    """The rule to check against. Raises `ArchitectureConfigError` when the file is invalid."""
    current_dir, project_rapid_dir = Path(current_dir), Path(project_rapid_dir)
    main_rapid_dir = _main_project_rapid_dir(current_dir)
    directory = project_rapid_dir
    contract = _active_contract(directory)
    if not contract and main_rapid_dir and main_rapid_dir != directory:
        contract = _active_contract(main_rapid_dir)
        if contract:
            directory = main_rapid_dir
    demands = bool(contract and any(g.id == ARCHITECTURE_GATE_ID for g in contract.gates))
    try:
        rules = contract.design_rules if demands else project_rules(directory)
        if rules and not demands:
            validate_profile(directory, rules)
    except ValueError as exc:
        raise ArchitectureConfigError(f"RAPID1420 Invalid design_rules: {exc}") from exc
    findings = ()
    if demands and contract.design_guard:
        findings = tuple(guard_violations(current_dir, directory, rules, contract.design_guard))
    elif config_path(project_rapid_dir).is_file():
        directory = project_rapid_dir
    if config_path(directory).is_file():
        return ArchitectureRule(tuple(load_config(directory) or ()), config_path(directory), demands, rules, findings)
    return ArchitectureRule((), None, demands, rules, findings)


def final_architecture_failure(current_dir: Path, project_rapid_dir: Path,
                               design_rules: tuple[DesignRule, ...] | None = None) -> str | None:
    """Runs the architecture check again over the code as it is now; None when it holds.

    `rapid finish` calls it before the verdict: `gate.architecture` may have passed earlier in the
    run and a violation been added afterwards. The message lists every violation (RAPID1422)."""
    # Late imports: the check itself is a use case of its own and this module is imported by the CLI.
    from rapid_os.adapters.architecture_files import collect_sources
    from rapid_os.domain.architecture import check_architecture
    from rapid_os.orchestration.arch_delegate import run_delegate

    try:
        rule = resolve_architecture_rule(current_dir, project_rapid_dir)
    except ArchitectureConfigError as exc:
        return f"{FINAL_CHECK_CODE} rapid finish no da PASS: {exc}"
    if not rule.configs:
        return f"{FINAL_CHECK_CODE} " + tr("rapid finish does not give PASS: {reason}").format(reason=tr(RUN_DEMANDS_RULE_MESSAGE))
    # Late import: the baseline module imports this one.
    from rapid_os.orchestration.architecture_baseline import active_baseline, classify

    baseline = active_baseline(current_dir, project_rapid_dir)
    frozen = rule.design_rules if design_rules is None else design_rules
    lines = [v.to_line() for v in (*rule.guard_findings, *design_violations(current_dir, frozen))]
    for config in rule.configs:
        if config.delegate:
            result = run_delegate(config.delegate, current_dir)
            if not result.ok:
                lines.append(result.output or tr("{delegate} did not pass").format(delegate=config.delegate))
            continue
        report = check_architecture(config, collect_sources(current_dir, config))
        # Only what the run added counts: the violations the project already had are debt, not a verdict.
        new, _previous = (
            classify(report.violations, baseline, Path(current_dir)) if baseline is not None else (report.violations, [])
        )
        lines.extend(violation.to_line() for violation in new)
    if not lines:
        return None
    return (
        f"{FINAL_CHECK_CODE} "
        + tr("rapid finish does not give PASS: gate.architecture fails on the final state of the run ({count} new "
             "problem(s)); the run stays open.").format(count=len(lines))
        + "\n" + "\n".join(lines)
        + "\n" + tr("Fix the violations and run `rapid finish` again.")
    )
