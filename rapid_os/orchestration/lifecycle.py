"""Porcelain lifecycle operations for Rapid OS intent layer (start, finish, approve, abort).

Encapsulates state orchestration, evidence recording, and eval integration
using domain models and registries without direct CLI dependence.
"""

from __future__ import annotations

from functools import wraps
from dataclasses import replace
import json
from pathlib import Path
import re
import subprocess
import sys
from typing import Any, Sequence

from rapid_os.adapters.architecture_files import has_architecture_rule
from rapid_os.adapters.architecture_files import load_config as load_architecture_rules
from rapid_os.adapters.eval_registry import EvalRegistry
from rapid_os.adapters.extras import action_extras
from rapid_os.adapters.evidence_registry import EvidenceRegistry
from rapid_os.adapters.project_snapshot import resolve_project_snapshot_path, write_project_snapshot
from rapid_os.adapters.run_registry import RunRegistry
from rapid_os.adapters.spec_registry import SpecRegistry
from rapid_os.core.ancestry import AncestryResult, find_agent_ancestor, read_ancestry
from rapid_os.core.config import load_project_config
from rapid_os.core.text import InputEncodingError, decode_utf8_input, read_stdin_text
from rapid_os.core.harness_detect import detect_harness
from rapid_os.orchestration.progress import RunView
from rapid_os.domain.evals import (
    APPROVE_VIA,
    FINISH_VIA,
    BehavioralEvaluator,
    covers_design_tests,
    contract_ruleset_version,
    EvaluationVerdict,
    REVIEW_GATE_KIND_TO_REVIEW_TYPE,
)
from rapid_os.domain.evidence import EvidenceKind, parse_evidence_ordinal
from rapid_os.domain.execution import (
    InvalidGateTransitionError,
    GateDisposition,
    GatePhase,
    GateKind,
    RunStatus,
    TaskStatus,
    WorkspaceRequirement,
)
from rapid_os.domain.execution import (
    BASELINE_WAIVER_EMPTY_REPOSITORY,
    ISOLATION_WAIVER_NO_COMMITS,
    TEST_COMMAND_FIX,
    enforce_gate_transition_preconditions,
    validate_gate_transition,
)
from rapid_os.domain.policy import ARCHITECTURE_GATE_ID, ExecutionError
from rapid_os.domain.scanner import build_project_model
from rapid_os.domain.specs import find_spec_lost_characters, lost_characters_spec_message
from rapid_os.orchestration.actions import ActionKind, NextAction
from rapid_os.orchestration.architecture_baseline import capture_snapshot
from rapid_os.orchestration.architecture_rule import final_architecture_failure
from rapid_os.orchestration.check import run_check
from rapid_os.orchestration import tree_fingerprint
from rapid_os.orchestration.conductor import (
    HUMAN_GATE_KINDS,
    _rejected_human_gate_ids,
    gate_satisfied,
    next_action,
    next_action_without_run,
    test_command_mismatch,
)
from rapid_os.orchestration.playbooks import load_playbook
from rapid_os.orchestration.git import run_git
from rapid_os.orchestration.workspace import UNINTEGRATED_FORCE_WARNING
from rapid_os.orchestration.session import (
    Session,
    clear_session,
    load_session,
    resolve_git_head,
    git_trust_command,
    git_work_tree_state,
    observed_changes,
    resolve_git_modified,
    resolve_git_untracked,
    run_changes,
    save_session,
)
from rapid_os.orchestration.workspace import WorkspaceError, create_run_worktree
from rapid_os.core.i18n import N_, tr


NOT_A_GIT_REPOSITORY_MESSAGE = (
    N_("RAPID1416 Rapid OS observes the run's changes with git and this folder is not a repository. Run: git init  (or rapid setup finish, which creates it)")
)
ISOLATION_WAIVED_NOTE = (
    N_("No isolation: the repository has no commits yet; the work happens in the current workspace and the human gates still stand.")
)
# The scaffold task is written into the run's spec, so its text never depends on the language.
SCAFFOLD_TASK_TEXT = "Minimal scaffold with a passing test"
# Its text before the English output: a spec written then still has its scaffold.
LEGACY_SCAFFOLD_TASK_TEXTS = ("Scaffold mínimo con un test que pase",)
# Modes that need existing code: in a brand-new repository they cannot start.
EMPTY_REPO_REFUSED_VERBS = {
    "bugfix": N_("fix"),
    "refactor": N_("refactor"),
    "hardening": N_("harden"),
    "deploy": N_("deploy"),
}
_TASK_PREFIX_RE = re.compile(r"^T\d+\s*[:.\-]\s*")


def has_scaffold_task(tasks) -> bool:
    return bool(tasks) and any(
        text in str(tasks[0]) for text in (SCAFFOLD_TASK_TEXT, *LEGACY_SCAFFOLD_TASK_TEXTS)
    )


def _has_local_services(project_rapid_dir) -> bool:
    """A service decided for now: the scaffold reads its connection from `.env.example`."""
    from rapid_os.adapters.setup_store import read_setup_file
    from rapid_os.domain.services import services_now

    state, _ = read_setup_file(Path(project_rapid_dir))
    return state is not None and bool(services_now(state.services))


def _data_model(project_rapid_dir) -> str | None:
    """`relational` or `documents`: what the scaffold says about the schema (None when undecided)."""
    from rapid_os.adapters.setup_store import read_setup_file
    from rapid_os.domain.services import data_model

    try:
        state, _ = read_setup_file(Path(project_rapid_dir))
    except Exception:  # an unreadable setup.json is reported by `rapid validate`, not by the scaffold
        return None
    return data_model(state.services, state.stacks) if state is not None else None


SCAFFOLD_TEST_COMMAND_HINT = f"{TEST_COMMAND_FIX} before closing it"


SCAFFOLD_ARCHITECTURE_HINT = (
    "with the structure of .rapid-os/standards/architecture.md "
    "(a sample module with its four layers and its public entry point)"
)


def _complementary_architecture_test(project_rapid_dir) -> str:
    """The test of the stack's own ecosystem (Spring Modulith, Deptrac, NetArchTest...) the rule names."""
    try:
        rules = load_architecture_rules(project_rapid_dir) or []
    except Exception:  # an unreadable rule is reported by `rapid arch check`, not by the scaffold
        return ""
    return "; ".join(dict.fromkeys(rule.complementary for rule in rules if rule.complementary))


SCAFFOLD_SERVICES_HINT = (
    "Read the configuration from .env.example (never fixed values); {schema}; "
    "the unit tests use no external services and the integration tests carry their own marker, "
    "so gate.tests passes without Docker; a multi-stage Dockerfile with a non-root user and a healthcheck"
)
# Where the schema lives, by data model: migrations for tables; validation and indexes for documents.
SCAFFOLD_SCHEMA_HINTS = {
    "relational": "the data schema goes in versioned migrations",
    "documents": (
        "there are no migrations: the shape of each document is validated when it is written (schema validation or "
        "the provider's rules) and the indexes are declared in the repository"
    ),
}
SCAFFOLD_DATA_HINT = "{schema}; read the configuration from .env.example (never fixed values)"


def with_scaffold_task(
    tasks,
    *,
    needs_test_command: bool = False,
    architecture: bool = False,
    services: bool = False,
    complementary: str = "",
    data_model: str | None = None,
    desktop: bool = False,
) -> list[str]:
    """The scaffold as the first task. Contract task ids start at T001, so the scaffold is T001
    and the written `T00n:` prefixes of the other tasks move down by one to keep matching.

    Without a `test_command` the task says how to set one: `rapid task done` needs it."""
    if has_scaffold_task(tasks):
        return list(tasks)
    renumbered = []
    for index, task in enumerate(tasks, start=2):
        text = str(task)
        renumbered.append(
            f"T{index:03d}: {text[_TASK_PREFIX_RE.match(text).end():]}" if _TASK_PREFIX_RE.match(text) else text
        )
    scaffold = f"T001: {SCAFFOLD_TASK_TEXT}"
    if desktop:
        scaffold += ". Open a working desktop window, wire a use case to a tested domain rule and document local startup"
    if architecture:
        scaffold += f" {SCAFFOLD_ARCHITECTURE_HINT}"
    if complementary:
        scaffold += f". Add as a complementary test (the gate is still rapid arch check): {complementary}"
    schema = SCAFFOLD_SCHEMA_HINTS.get(data_model or "relational")
    if services:
        scaffold += ". " + SCAFFOLD_SERVICES_HINT.format(schema=schema)
    elif data_model:  # a BaaS without local services: the schema still has its place
        scaffold += ". " + SCAFFOLD_DATA_HINT.format(schema=schema)
    if needs_test_command:
        scaffold += f". {SCAFFOLD_TEST_COMMAND_HINT}"
    return [scaffold, *renumbered]


def scaffold_notes(original, injected) -> tuple[str, ...]:
    """What the scaffold changed in the task list the agent wrote, so nobody is surprised.

    Contract task ids start at T001, so the scaffold takes T001 and the written `T00n:`
    prefixes move down: the note maps them (`T001→T002`).
    """
    moved = []
    for before, after in zip(original, injected[1:]):
        old, new = re.match(r"T\d+", str(before)), re.match(r"T\d+", str(after))
        if old and new and old.group(0) != new.group(0):
            moved.append(f"{old.group(0)}→{new.group(0)}")
    note = (
        tr("New project (no code or tests): Rapid OS added the task T001, «{SCAFFOLD_TASK_TEXT}», and the run has no baseline.").format(SCAFFOLD_TASK_TEXT=SCAFFOLD_TASK_TEXT)
    )
    if moved:
        note += tr(" Your tasks were renumbered to match the run: {moved_list}.").format(moved_list=', '.join(moved))
    return (note,)


def _author_spec_action(
    mode: str,
    playbook: Playbook,
    project_root: Path,
    project_rapid_dir: Path,
    templates_dir: Path | None,
) -> NextAction:
    """`author_spec`, with the brief's open stories as `seed` for the feature mode."""
    seed = None
    if mode == "feature":
        # Lazy: the adapters import the orchestration package.
        from rapid_os.adapters.project_docs import build_brief_seed

        seed = build_brief_seed(project_root, project_rapid_dir, templates_dir)
    return next_action_without_run(mode, playbook, seed)


def run_evaluator(contract) -> BehavioralEvaluator:
    """The evaluator of the ruleset the run was created with (ruleset 2 for runs that predate ruleset 3)."""
    return BehavioralEvaluator(ruleset_version=contract_ruleset_version(contract))


def _test_gate_ids(contract) -> list[str]:
    return [g.id for g in contract.gates if g.kind == GateKind.IMPLEMENTATION_TESTS]


def _strict(contract) -> bool:
    """Ruleset 3 and later fail closed: what cannot be compared counts as unverified."""
    return contract_ruleset_version(contract) >= 3


def _stale_verification(project_root, project_rapid_dir, sess, contract, evidence, test_cmd):
    """Code that changed after the last `gate.tests` check (None when nothing did; before ruleset 3 also when
    it cannot be told)."""
    gate_ids = _test_gate_ids(contract)
    if not gate_ids:
        return None
    cwd = Path(sess.workspace_path) if sess.workspace_path else Path(project_root)
    command = tuple(test_cmd) if isinstance(test_cmd, (list, tuple)) else None
    required = contract.design_test_ids
    if required:
        evidence = [ev for ev in evidence if covers_design_tests(ev, required)]
    return tree_fingerprint.stale_verification(
        project_rapid_dir, cwd, sess.active_run_id, gate_ids, evidence, command, strict=_strict(contract)
    )


# Modes whose run declares a change to the code; research does not (H-70).
CHANGE_MODES = frozenset({"feature", "bugfix", "refactor", "hardening", "deploy"})


def _run_diff(project_root, sess) -> list[str] | None:
    """The files the run changed outside `.rapid-os/` (start_head plus start_untracked against the current tree).

    None when it does not apply or cannot be told: research, no git starting point, or git does not answer."""
    if sess is None or sess.mode not in CHANGE_MODES:
        return None
    if not sess.start_head and sess.start_untracked is None:
        return None
    cwd = Path(sess.workspace_path) if sess.workspace_path else Path(project_root)
    return run_changes(cwd, sess.start_head, sess.start_untracked or (), sess.start_modified or ())


def unchanged_run_message(sess) -> str:
    """RAPID1441: the tree is the one the run started from, so it cannot end in PASS (H-70)."""
    start = tr("the commit {value}").format(value=sess.start_head[:12]) if sess.start_head else tr("the starting tree")
    return (
        tr("RAPID1441 The {mode} run changed nothing outside .rapid-os/: the tree is the same as when it started ({start} plus the untracked files that were already there). A {mode} run does not end in PASS without the change it declares (if it was undone, for example by restoring a file to its previous version, there is nothing left to approve). Make the change and verify again (`rapid next` gives the command), or abandon the run with `rapid abort`.").format(mode=sess.mode, start=start)
    )


def _in_affected_path(path: str, affected: str) -> bool:
    import fnmatch

    norm = affected.replace("\\", "/").strip()
    while norm.startswith("./"):
        norm = norm[2:]
    norm = norm.rstrip("/")
    if not norm or norm == ".":
        return True
    return path == norm or path.startswith(norm + "/") or fnmatch.fnmatch(path, norm)


def out_of_scope_message(project_root, project_rapid_dir, sess, changed: Sequence[str] | None) -> str | None:
    """RAPID1442 (a warning): the run changed files and none is under an affected_path of its spec (H-70)."""
    if not changed:
        return None
    try:
        contract = RunRegistry(project_root, project_rapid_dir).get_contract(sess.active_run_id)
        affected = SpecRegistry(project_root, project_rapid_dir).get_revision(
            contract.spec_id, contract.spec_revision
        ).affected_paths
    except Exception:  # a warning must never break `rapid next` or `rapid finish`
        return None
    if not affected or any(_in_affected_path(p, a) for p in changed for a in affected):
        return None
    shown = ", ".join(sorted(changed)[:5]) + (tr(" and {value} more").format(value=len(changed) - 5) if len(changed) > 5 else "")
    return (
        tr("RAPID1442 The change touches no affected_path of the spec ({affected_list}): it changed {shown}. Check that it is the change the run declares before approving it.").format(affected_list=', '.join(affected), shown=shown)
    )


def run_scope_warning(project_root: Path, project_rapid_dir: Path) -> str | None:
    """The RAPID1442 warning of the active run, for `rapid finish` to print; never raises."""
    try:
        sess = load_session(project_rapid_dir)
        if not sess or not sess.active_run_id:
            return None
        return out_of_scope_message(project_root, project_rapid_dir, sess, _run_diff(project_root, sess))
    except Exception:
        return None


def _acknowledged_test_gate_without_run(contract, state, evidence) -> str | None:
    """A test gate acknowledged (by plumbing) with no test run linked to it (ruleset 3; None before).

    A command other than test_command is recorded without the gate (H-68), so `gate.tests` can be acknowledged
    with no evidence at all: an approval must not vouch for code nothing tested."""
    if not _strict(contract):
        return None
    acknowledged = {g.id for g in state.gates if g.disposition == GateDisposition.ACKNOWLEDGED}
    for gate_id in _test_gate_ids(contract):
        if gate_id not in acknowledged:
            continue
        if not any(
            e.kind in (EvidenceKind.TEST_RESULT, EvidenceKind.COMMAND_RESULT)
            and gate_id in e.gate_ids
            and e.payload.get("expectation") != "fail"
            for e in evidence
        ):
            return gate_id
    return None


def _stale_approval(project_root, project_rapid_dir, sess, contract, evidence, gate_ids=None):
    """A human gate whose approval saw another tree than the current one (ruleset 3; None before)."""
    if not _strict(contract):
        return None
    human = [g.id for g in contract.gates if g.kind in HUMAN_GATE_KINDS]
    if gate_ids is not None:
        human = [g for g in human if g in gate_ids]
    cwd = Path(sess.workspace_path) if sess.workspace_path else Path(project_root)
    return tree_fingerprint.stale_approval(project_rapid_dir, cwd, sess.active_run_id, human, evidence)


def _accepted_command_change(evidence) -> bool:
    """A person accepted, after the latest test run, that it used another command than the baseline."""
    last_test = max(
        (parse_evidence_ordinal(e.id) for e in evidence if e.kind == EvidenceKind.TEST_RESULT), default=0
    )
    return any(
        e.kind == EvidenceKind.REVIEW
        and e.producer == "user"
        and e.payload.get("via") == FINISH_VIA
        and e.payload.get("accepts") == "test_command_mismatch"
        and parse_evidence_ordinal(e.id) > last_test
        for e in evidence
    )


def human_terminal_refusal(env_map, ancestry, is_tty, what: str, closing: str) -> str | None:
    """Why `what` cannot be done here (an agent session, an agent ancestor, no TTY), or None.

    The same checks as `rapid approve` (RAPID1310): only a person, in their own terminal, can do it."""
    if env_map.get("CLAUDE_CODE_CHILD_SESSION") == "1":
        return (
            f"RAPID1310 {what} cannot be run inside Claude Code agent session (CLAUDE_CODE_CHILD_SESSION=1). "
            + closing
        )
    agent = find_agent_ancestor(ancestry if ancestry is not None else read_ancestry())
    if agent is not None:
        return (
            f"RAPID1310 {what} cannot be run under an agent harness (ancestor process "
            f"'{agent.ancestor.name}', pid {agent.ancestor.pid}, {agent.harness}). "
            + closing
        )
    tty_active = (sys.stdin.isatty() and not stdin_is_windows_nul()) if is_tty is None else is_tty
    if not tty_active:
        return f"RAPID1310 {what} requires interactive terminal confirmation (TTY). Stdin is not a TTY."
    return None


def mismatch_warning(contract, evidence) -> str | None:
    """A sentence when the baseline and the latest test run used different commands (their counts differ)."""
    mismatch = test_command_mismatch(contract, evidence)
    if mismatch is None:
        return None
    baseline, latest = mismatch
    return (
        tr("The baseline was recorded with `{baseline}` and the last test check used `{latest}`: their counts are not comparable. Repeat the baseline or the check with the same test command.").format(baseline=baseline, latest=latest)
    )


def verification_warning(project_root: Path, project_rapid_dir: Path, run_id: str | None = None) -> str | None:
    """The command-mismatch warning of `run_id` (default: the active run), for `rapid finish` to print."""
    try:
        if run_id is None:
            sess = load_session(project_rapid_dir)
            run_id = sess.active_run_id if sess else None
        if not run_id:
            return None
        contract = RunRegistry(project_root, project_rapid_dir).get_contract(run_id)
        evidence = EvidenceRegistry(project_root, project_rapid_dir).list(run_id)
        if _accepted_command_change(evidence):
            return None  # the person accepted it, and the reason is in the evidence
        return mismatch_warning(contract, evidence)
    except Exception:  # a warning must never break `rapid finish`
        return None


def _unconfirmed_docs(project_root: Path, project_rapid_dir: Path, templates_dir: Path | None) -> tuple[dict[str, str], ...]:
    from rapid_os.adapters.project_docs import load_project_docs

    docs = load_project_docs(project_root, project_rapid_dir, templates_dir)
    return tuple({"id": doc.id, "file": doc.bank.file} for doc in docs.managed.values() if doc.unconfirmed_draft)


def _playbook(mode: str, project_rapid_dir: Path, templates_dir: Path | None, config_file: Path | None = None,
              *, harness: str | None = None):
    """The mode's playbook with the instructions of the third-party extras the project uses."""
    config = load_project_config(config_file or (project_rapid_dir / "config.json"))
    return load_playbook(mode, templates_dir=templates_dir,
                         extras=action_extras(config, project_rapid_dir.parent, harness))


def _reports_unconfirmed_docs(execute):
    """Every action of `rapid start` and `rapid next` says which drafts no person has confirmed."""

    @wraps(execute)
    def wrapper(project_root, project_rapid_dir, *args, **kwargs):
        code, result = execute(project_root, project_rapid_dir, *args, **kwargs)
        if isinstance(result, NextAction):
            pending = _unconfirmed_docs(project_root, project_rapid_dir, kwargs.get("templates_dir"))
            result = replace(result, unconfirmed_docs=pending)
        return code, result

    return wrapper


def _decorate_action(action: NextAction, sess: Session | None, contract=None) -> NextAction:
    """Tell the agent where to work when the run has an isolated worktree."""
    if contract and contract.design_rules and action.kind not in (ActionKind.DONE, ActionKind.AUTHOR_SPEC):
        notes = list(action.notes)
        if action.kind == ActionKind.IMPLEMENT_TASK:
            notes.append(tr("Every task must satisfy the design rules before `rapid task done`, even with --no-check."))
        action = replace(action, notes=(*notes, *(r.describe() for r in contract.design_rules)))
    if sess is None or not sess.workspace_path:
        return action
    if action.kind in (ActionKind.DONE, ActionKind.AUTHOR_SPEC):
        return action
    note = (
        f"Work inside the isolated worktree '{sess.workspace_path}' (edit files there); "
        "keep running rapid commands from the main repository."
    )
    return replace(
        action,
        instructions=f"{action.instructions} {note}".strip(),
        workspace_path=sess.workspace_path,
    )


@_reports_unconfirmed_docs
def execute_start(
    project_root: Path,
    project_rapid_dir: Path,
    mode: str | None = None,
    *,
    objective: str | None = None,
    spec_id: str | None = None,
    spec_file: str | None = None,
    harness: str | None = None,
    resume: bool = False,
    environ: dict[str, str] | None = None,
    config_file: Path | None = None,
    templates_dir: Path | None = None,
    stdin_content: str | None = None,
    worktree: bool = False,
) -> tuple[int, NextAction | str]:
    """Execute porcelain `rapid start` workflow.

    Returns (exit_code, NextAction | error_message).
    """
    standards_dir = project_rapid_dir / "standards"
    if not standards_dir.exists() or not standards_dir.is_dir():
        return (
            1,
            "RAPID1309 Project not initialized (.rapid-os/standards/ missing). Run 'rapid init' first.",
        )

    # Check active session
    existing_session = load_session(project_rapid_dir)
    run_reg = RunRegistry(project_root, project_rapid_dir)

    if resume:
        if not existing_session or not existing_session.active_run_id:
            return 1, "RAPID1307 No active run session found to resume."
        active_run_id = existing_session.active_run_id
        contract = run_reg.get_contract(active_run_id)
        current_state = run_reg.get_state(active_run_id)
        mode = mode or existing_session.mode
    else:
        if not mode:
            return 1, "Mode is required when starting a run (e.g. 'rapid start feature')."
        if existing_session and existing_session.active_run_id:
            try:
                active_state = run_reg.get_state(existing_session.active_run_id)
                if not active_state.status.is_terminal:
                    return (
                        1,
                        f"RAPID1308 An active non-terminal run '{existing_session.active_run_id}' ({active_state.status.value}) already exists in session. Use 'rapid next' to continue or 'rapid abort' to cancel it.",
                    )
            except Exception:
                pass

    playbook = _playbook(mode, project_rapid_dir, templates_dir, config_file,
                         harness=existing_session.harness if resume and existing_session else harness)

    # A run's changes are observed with git: without it the run could never pass.
    if not resume:
        git_state = git_work_tree_state(project_root)
        if git_state == "untrusted":
            return (
                1,
                tr("RAPID1416 git does not trust this folder (dubious ownership), so Rapid OS cannot observe the changes. Run: {value}").format(value=git_trust_command(project_root)),
            )
        if git_state != "inside":
            return 1, tr(NOT_A_GIT_REPOSITORY_MESSAGE)

    # A brand-new repository (no source code, no tests) has nothing to fix, refactor or harden,
    # and nothing to take a baseline of: only `feature` starts there, with a scaffold task.
    empty_repository = False
    baseline_waived: str | None = None
    # A repository with no commit cannot give a worktree: when the policy asks for one, the run
    # goes in the current workspace with the human gates intact (a repository with commits is
    # never waived).
    isolation_waived: str | None = None
    run_notes: tuple[str, ...] = ()
    if not resume:
        from rapid_os.domain.scanner import is_empty_repository

        empty_repository = is_empty_repository(project_root)
        if resolve_git_head(project_root) is None:
            isolation_waived = ISOLATION_WAIVER_NO_COMMITS
        if empty_repository and mode in EMPTY_REPO_REFUSED_VERBS:
            return (
                1,
                tr("RAPID1413 There is no code to {value}; use /rapid-feature").format(value=tr(EMPTY_REPO_REFUSED_VERBS[mode])),
            )

    # 1.c Ensure .rapid-os/project.json exists
    snapshot_path = resolve_project_snapshot_path(project_rapid_dir)
    if not snapshot_path.exists():
        model = build_project_model(project_root)
        write_project_snapshot(model, project_rapid_dir, backup=False)

    spec_reg = SpecRegistry(project_root, project_rapid_dir)

    if not resume:
        # 1.d Spec resolution
        resolved_spec_id: str | None = None
        if spec_id:
            rec = spec_reg.get(spec_id)
            if rec.status.value != "ready":
                return (
                    1,
                    f"Spec '{spec_id}' is in status '{rec.status.value}', expected 'ready'.",
                )
            resolved_spec_id = rec.id
            if mode == "hardening":
                from rapid_os.domain.hardening import validate_hardening_findings

                finding_error = validate_hardening_findings(
                    spec_reg.get_revision(rec.id).findings,
                    project_rapid_dir / "standards" / "security.md",
                )
                if finding_error:
                    return 1, finding_error
            if mode == "bugfix":
                from rapid_os.domain.root_cause import root_cause_error

                cause_error = root_cause_error(spec_reg.get_revision(rec.id).root_cause, project_root)
                if cause_error:
                    return 1, cause_error
            if mode == "deploy":
                from rapid_os.core.paths import TEMPLATES_DIR
                from rapid_os.domain.deploy_plan import deploy_plan_error

                plan_error = deploy_plan_error(spec_reg.get_revision(rec.id).deploy_plan, TEMPLATES_DIR)
                if plan_error:
                    return 1, plan_error
            if empty_repository and mode == "feature":
                if has_scaffold_task(spec_reg.get_revision(rec.id).implementation_tasks):
                    baseline_waived = BASELINE_WAIVER_EMPTY_REPOSITORY
        elif spec_file:
            raw_json: str
            try:
                if spec_file == "-":
                    raw_json = stdin_content if stdin_content is not None else read_stdin_text()
                else:
                    p = Path(spec_file)
                    if not p.is_absolute():
                        p = project_root / p
                    raw_json = decode_utf8_input(p.read_bytes(), f"'{spec_file}'")
            except InputEncodingError as exc:
                return 1, str(exc)

            payload = json.loads(raw_json)
            if not isinstance(payload, dict):
                return 1, "Spec file content must be a JSON object."
            # Before the scaffold task, the spec or the run: a spec whose accents became '?' in a
            # non-UTF-8 pipe (Windows PowerShell 5.1) is refused whole, never stored altered.
            lost = find_spec_lost_characters(payload)
            if lost:
                return 1, f"RAPID1415 {lost_characters_spec_message(*lost)}"

            spec_fields: dict[str, Any] = dict(payload)
            spec_fields["mode"] = mode
            if objective and "business_objective" not in spec_fields:
                spec_fields["business_objective"] = objective

            # Map possible field aliases
            if "objective" in spec_fields and "business_objective" not in spec_fields:
                spec_fields["business_objective"] = spec_fields.pop("objective")
            if "problem" in spec_fields and "problem_statement" not in spec_fields:
                spec_fields["problem_statement"] = spec_fields.pop("problem")
            if "acceptance" in spec_fields and "acceptance_criteria" not in spec_fields:
                spec_fields["acceptance_criteria"] = spec_fields.pop("acceptance")
            if "tasks" in spec_fields and "implementation_tasks" not in spec_fields:
                spec_fields["implementation_tasks"] = spec_fields.pop("tasks")

            if empty_repository and mode == "feature":
                written_tasks = list(spec_fields.get("implementation_tasks") or [])
                scaffold_config = load_project_config(config_file or (project_rapid_dir / "config.json"))
                from rapid_os.adapters.setup_store import read_setup_file
                onboarding, _ = read_setup_file(Path(project_rapid_dir))
                spec_fields["implementation_tasks"] = with_scaffold_task(
                    written_tasks,
                    needs_test_command=not scaffold_config.get("test_command"),
                    architecture=has_architecture_rule(project_rapid_dir),
                    complementary=_complementary_architecture_test(project_rapid_dir),
                    services=_has_local_services(project_rapid_dir),
                    data_model=_data_model(project_rapid_dir),
                    desktop=bool(onboarding and "desktop" in onboarding.stacks),
                )
                if not has_scaffold_task(written_tasks):
                    run_notes = scaffold_notes(written_tasks, spec_fields["implementation_tasks"])
                baseline_waived = BASELINE_WAIVER_EMPTY_REPOSITORY

            if mode == "hardening":
                from rapid_os.domain.hardening import validate_hardening_findings

                finding_error = validate_hardening_findings(
                    spec_fields.get("findings", ()),
                    project_rapid_dir / "standards" / "security.md",
                )
                if finding_error:
                    return 1, finding_error

            # Bugfix (H-67): the cause is located before the spec, and its file must exist in the repository.
            if mode == "bugfix":
                from rapid_os.domain.root_cause import root_cause_error

                cause_error = root_cause_error(spec_fields.get("root_cause"), project_root)
                if cause_error:
                    return 1, cause_error

            # Deploy: profile, platform, IaC and CI agreed with the person, and fitting the profile.
            if mode == "deploy":
                from rapid_os.core.paths import TEMPLATES_DIR
                from rapid_os.domain.deploy_plan import deploy_plan_error

                plan_error = deploy_plan_error(spec_fields.get("deploy_plan"), TEMPLATES_DIR)
                if plan_error:
                    return 1, plan_error

            existing = spec_reg.compare_existing(**spec_fields)
            if existing is None:
                created_spec = spec_reg.create(**spec_fields)
                ready_spec = spec_reg.set_status(created_spec.id, "ready")
                resolved_spec_id = ready_spec.id
            else:
                existing_record, identical = existing
                if not identical or existing_record.status.value == "archived":
                    return (
                        1,
                        f"RAPID1322 Spec '{existing_record.id}' already exists with different content "
                        f"(or is archived). Reuse it with `rapid start {mode} --spec {existing_record.id}` "
                        "or change the title/id in the spec file.",
                    )
                # Same identity and content: a previous `rapid start` created it and then failed.
                if existing_record.status.value == "draft":
                    existing_record = spec_reg.set_status(existing_record.id, "ready")
                resolved_spec_id = existing_record.id
        else:
            # Neither --spec nor --spec-file: do NOT create anything, return author_spec
            action = _author_spec_action(mode, playbook, project_root, project_rapid_dir, templates_dir)
            return 0, action

        # 1.e Run creation
        cfg = config_file or (project_rapid_dir / "config.json")
        project_cfg = load_project_config(cfg)
        env_map = environ if environ is not None else dict(sys.modules["os"].environ)
        detection = detect_harness(harness, env_map, project_cfg)

        try:
            record = run_reg.create(
                spec_id=resolved_spec_id,
                harness=detection.harness_id,
                baseline_waived=baseline_waived,
                isolation_waived=isolation_waived,
            )
        except ExecutionError as exc:
            # Expected failures (e.g. a required context source is missing for the mode).
            return 1, f"{exc.code} Cannot create run: {exc}"
        active_run_id = record.id
        contract = run_reg.get_contract(active_run_id)
        current_state = run_reg.get_state(active_run_id)

    evaluator = run_evaluator(contract)

    # Session object creation
    if resume and existing_session and existing_session.start_head:
        start_head = existing_session.start_head
    else:
        start_head = resolve_git_head(project_root)

    if resume and existing_session:
        start_untracked = existing_session.start_untracked
        start_modified = existing_session.start_modified
        workspace_path = existing_session.workspace_path
    else:
        start_untracked = resolve_git_untracked(project_root)
        start_modified = resolve_git_modified(project_root, start_head)
        workspace_path = None

    # The photo of the violations the project already has, next to the test baseline: the run is judged on
    # what it adds. A resumed run keeps the photo it started with.
    if resume and existing_session:
        start_architecture = existing_session.start_architecture
    else:
        start_architecture = capture_snapshot(project_root, project_rapid_dir)

    sess = Session(
        active_run_id=active_run_id,
        mode=mode,
        harness=contract.harness,
        start_head=start_head,
        start_untracked=start_untracked,
        workspace_path=workspace_path,
        start_architecture=start_architecture,
        start_modified=start_modified,
    )
    save_session(project_rapid_dir, sess)
    # A new run started: the mark of the previous one (RAPID1468) goes.
    from rapid_os.orchestration.fresh_session import clear_mark

    clear_mark(project_rapid_dir)

    evidence_reg = EvidenceRegistry(project_root, project_rapid_dir)

    # 1.f Workspace declaration
    if contract.workspace == WorkspaceRequirement.ISOLATED_REQUIRED:
        if sess.workspace_path is None and not worktree:
            action = NextAction(
                schema_version=1,
                run_id=active_run_id,
                mode=mode,
                kind=ActionKind.BLOCKED,
                instructions=(
                    "Execution contract requires an isolated workspace (worktree). "
                    "Workspace isolation must be established before execution: "
                    "run `rapid start --resume --worktree` to create it."
                ),
                command=("rapid", "start", "--resume", "--worktree"),
                after=None,
                awaiting_human=(),
                missing=("gate.workspace-isolation",),
                tasks_done=0,
                tasks_total=len(contract.tasks),
                outcome=None,
            )
            return 0, action

        if sess.workspace_path is None:
            try:
                created = create_run_worktree(project_root, active_run_id)
            except WorkspaceError as exc:
                return 1, str(exc)
            sess = replace(sess, workspace_path=str(created))
            save_session(project_rapid_dir, sess)

        existing_evs = evidence_reg.list(active_run_id)
        if not any(
            e.kind == EvidenceKind.WORKSPACE and e.payload.get("mode") == "isolated"
            for e in existing_evs
        ):
            evidence_reg.add(
                active_run_id,
                {
                    "kind": EvidenceKind.WORKSPACE.value,
                    "producer": "rapid:start",
                    "summary": "Workspace isolated in a git worktree",
                    "state_revision": run_reg.get_state(active_run_id).revision,
                    "task_ids": [],
                    "gate_ids": [
                        g.id for g in contract.gates if g.kind == GateKind.WORKSPACE_ISOLATION
                    ],
                    "capability_ids": ["workspace.isolated"],
                    "payload": {"mode": "isolated"},
                    "artifacts": [],
                },
                base_dir=project_root,
            )

        isolation_state = run_reg.get_state(active_run_id)
        isolation_evidence = evidence_reg.list(active_run_id)
        for iso_gate in contract.gates:
            if iso_gate.kind != GateKind.WORKSPACE_ISOLATION:
                continue
            iso_st = next((g for g in isolation_state.gates if g.id == iso_gate.id), None)
            if (
                iso_st is not None
                and iso_st.disposition == GateDisposition.PENDING
                and gate_satisfied(
                    contract, isolation_state, isolation_evidence, iso_gate.id, evaluator=evaluator
                )
            ):
                iso_ev = [e.id for e in isolation_evidence if e.kind == EvidenceKind.WORKSPACE]
                run_reg.transition_gate(
                    active_run_id,
                    iso_gate.id,
                    GateDisposition.ACKNOWLEDGED,
                    reason=f"verified by {iso_ev[-1] if iso_ev else 'evidence'} (isolated worktree)",
                )

    if contract.workspace == WorkspaceRequirement.CURRENT_ALLOWED:
        existing_evs = evidence_reg.list(active_run_id)
        has_ws_ev = any(
            e.kind == EvidenceKind.WORKSPACE and e.payload.get("mode") == "current"
            for e in existing_evs
        )
        if not has_ws_ev:
            evidence_reg.add(
                active_run_id,
                {
                    "kind": EvidenceKind.WORKSPACE.value,
                    "producer": "rapid:start",
                    "summary": "Workspace operates in current directory",
                    "state_revision": current_state.revision,
                    "task_ids": [],
                    "gate_ids": [],
                    "capability_ids": ["workspace.current"],
                    "payload": {"mode": "current"},
                    "artifacts": [],
                },
                base_dir=project_root,
            )

    # 1.g Baseline check & activation
    cfg = config_file or (project_rapid_dir / "config.json")
    project_cfg = load_project_config(cfg)
    test_cmd = project_cfg.get("test_command")
    timeout = float(project_cfg.get("check_timeout_s", 600))

    baseline_gate = next(
        (g for g in contract.gates if g.kind == GateKind.BASELINE_CHECK or g.id == "gate.baseline"),
        None,
    )

    current_state = run_reg.get_state(active_run_id)
    ev_records = evidence_reg.list(active_run_id)
    if current_state.status == RunStatus.PREPARED and baseline_gate:
        b_state = next((g for g in current_state.gates if g.id == baseline_gate.id), None)
        if b_state and b_state.disposition == GateDisposition.PENDING:
            if gate_satisfied(
                contract,
                current_state,
                ev_records,
                baseline_gate.id,
                evaluator=evaluator,
            ):
                matching_evs = [
                    e.id for e in ev_records
                    if baseline_gate.id in e.gate_ids and e.kind == EvidenceKind.TEST_RESULT
                ]
                ev_ref = matching_evs[-1] if matching_evs else "evidence"
                current_state = run_reg.transition_gate(
                    active_run_id,
                    baseline_gate.id,
                    GateDisposition.ACKNOWLEDGED,
                    reason=f"verified by {ev_ref}",
                )
                current_state = run_reg.transition_status(
                    active_run_id,
                    RunStatus.ACTIVE,
                    reason="Baseline verified and active",
                )
            elif not resume:
                if test_cmd and isinstance(test_cmd, (list, tuple)):
                    try:
                        chk_res = run_check(
                            project_root,
                            project_rapid_dir,
                            active_run_id,
                            test_cmd,
                            gate_ids=[baseline_gate.id],
                            kind="test_result",
                            test_command=test_cmd,
                            timeout=timeout,
                            cwd=Path(sess.workspace_path) if sess.workspace_path else None,
                        )
                        ev_records = evidence_reg.list(active_run_id)
                        if chk_res.exit_code == 0 and gate_satisfied(
                            contract,
                            current_state,
                            ev_records,
                            baseline_gate.id,
                            evaluator=evaluator,
                        ):
                            evidence_id = chk_res.evidence.id if chk_res.evidence else "E001"
                            current_state = run_reg.transition_gate(
                                active_run_id,
                                baseline_gate.id,
                                GateDisposition.ACKNOWLEDGED,
                                reason=f"verified by {evidence_id} (rapid:check)",
                            )
                            current_state = run_reg.transition_status(
                                active_run_id,
                                RunStatus.ACTIVE,
                                reason="Baseline verified and active",
                            )
                    except Exception:
                        pass

    # 1.g' A prepared run with no PRE_EXECUTION gate left pending (no baseline gate in low-risk
    # spikes, or the baseline and the workspace already verified) becomes active; otherwise
    # `next` would propose `start --resume` forever.
    current_state = run_reg.get_state(active_run_id)
    if current_state.status == RunStatus.PREPARED and not any(
        g.phase == GatePhase.PRE_EXECUTION and g.disposition == GateDisposition.PENDING
        for g in current_state.gates
    ):
        run_reg.transition_status(
            active_run_id,
            RunStatus.ACTIVE,
            reason="Pre-execution gates satisfied; run active",
        )

    # 1.h Return NextAction
    current_state = run_reg.get_state(active_run_id)
    ev_records = evidence_reg.list(active_run_id)
    action = next_action(
        contract,
        current_state,
        ev_records,
        playbook,
        evaluator=evaluator,
        test_command=test_cmd if isinstance(test_cmd, (list, tuple)) else None,
        workspace_ready=bool(sess.workspace_path),
    )
    if not resume and contract.isolation_waived is not None:
        run_notes = (*run_notes, tr(ISOLATION_WAIVED_NOTE))
    if run_notes:
        action = replace(action, notes=run_notes)
    return 0, _decorate_action(action, sess, contract)


@_reports_unconfirmed_docs
def execute_next(
    project_root: Path,
    project_rapid_dir: Path,
    *,
    config_file: Path | None = None,
    templates_dir: Path | None = None,
    snapshot: tuple[Session | None, RunView | None] | None = None,
) -> tuple[int, NextAction]:
    """Execute porcelain `rapid next` workflow."""
    if snapshot is None:
        sess = load_session(project_rapid_dir) or finished_run_session(project_root, project_rapid_dir)
        view = None
    else:
        sess, view = snapshot
    cfg = config_file or (project_rapid_dir / "config.json")
    project_cfg = load_project_config(cfg)
    test_cmd = project_cfg.get("test_command")

    if not sess or not sess.active_run_id:
        mode = "feature"
        playbook = _playbook(mode, project_rapid_dir, templates_dir, config_file)
        action = _author_spec_action(mode, playbook, project_root, project_rapid_dir, templates_dir)
        return 0, action

    if view is not None:
        if view.run_id != sess.active_run_id or view.report is None:
            raise ValueError("Invalid run snapshot")
        contract, current_state, ev_records = view.contract, view.state, view.evidence
    else:
        run_reg = RunRegistry(project_root, project_rapid_dir)
        try:
            contract = run_reg.get_contract(sess.active_run_id)
            current_state = run_reg.get_state(sess.active_run_id)
        except Exception:
            mode = sess.mode or "feature"
            playbook = _playbook(mode, project_rapid_dir, templates_dir, config_file)
            action = _author_spec_action(mode, playbook, project_root, project_rapid_dir, templates_dir)
            return 0, action
        ev_records = EvidenceRegistry(project_root, project_rapid_dir).list(sess.active_run_id)

    playbook = _playbook(sess.mode, project_rapid_dir, templates_dir, config_file, harness=sess.harness)
    evaluator = run_evaluator(contract)

    action = next_action(
        contract,
        current_state,
        ev_records,
        playbook,
        evaluator=evaluator,
        current_report=view.report if view else None,
        test_command=test_cmd if isinstance(test_cmd, (list, tuple)) else None,
        workspace_ready=bool(sess.workspace_path),
    )
    if action.kind == ActionKind.AWAIT_HUMAN_APPROVAL or (
        action.kind == ActionKind.FINISH and _strict(contract)
    ):
        stale = _stale_verification(project_root, project_rapid_dir, sess, contract, ev_records, test_cmd)
        approval = (
            _stale_approval(project_root, project_rapid_dir, sess, contract, ev_records)
            if stale is None and action.kind == ActionKind.FINISH
            else None
        )
        if approval is not None:
            action = replace(
                action,
                kind=ActionKind.AWAIT_HUMAN_APPROVAL,
                gate_ids=(approval.gate_id,),
                awaiting_human=(approval.gate_id,),
                instructions=approval.message(),
                command=None,
            )
        if stale is not None:
            action = replace(
                action,
                kind=ActionKind.VERIFY,
                gate_ids=(stale.gate_id,),
                instructions=stale.message(),
                command=("rapid", "check", "--gate", stale.gate_id) if stale.command else None,
            )
    if action.kind == ActionKind.AWAIT_HUMAN_APPROVAL:
        # H-70: say it before the person is asked to approve, not only when `rapid finish` refuses.
        changed = _run_diff(project_root, sess)
        if changed is not None and not changed:
            action = replace(action, notes=(*action.notes, unchanged_run_message(sess)))
        scope = out_of_scope_message(project_root, project_rapid_dir, sess, changed)
        if scope:
            action = replace(action, notes=(*action.notes, scope))
    if sess.mode == "refactor" and action.kind != ActionKind.DONE:
        warning = mismatch_warning(contract, ev_records)
        if warning:
            action = replace(action, notes=(*action.notes, warning))
    if action.kind == ActionKind.DONE:
        from rapid_os.orchestration.fresh_session import finish_note, finished_run

        # After `rapid finish`: commit and clear the context window before the next story.
        fresh = (finish_note(sess.harness),) if finished_run(project_rapid_dir) == sess.active_run_id else ()
        # The last run ended: the next thing is the next open story of the brief (the same `author_spec` + `seed`
        # a project without runs gets).
        offered = _author_spec_action("feature", _playbook("feature", project_rapid_dir, templates_dir, config_file),
                                      project_root, project_rapid_dir, templates_dir)
        if offered.seed:
            return 0, replace(
                offered,
                notes=(tr("The run '{active_run_id}' already finished ({value}); this is the next unchecked story of the brief.").format(active_run_id=sess.active_run_id, value=action.outcome or 'ended'), *fresh),
            )
        if fresh:
            action = replace(action, notes=(*action.notes, *fresh))
    return 0, _decorate_action(action, sess, contract)


def _record_closure(rapid_dir, state, bugfix=None):
    """Optional display metadata. Never used to grant approval or evaluate a run."""
    from datetime import datetime, timezone
    from rapid_os.core.filesystem import safe_write_text

    folder = rapid_dir / "runs" / state.run_id
    if folder.is_symlink() or folder.parent.is_symlink():
        return
    record = {"run_id": state.run_id, "state": state.content_digest,
              "ended_at": datetime.now(timezone.utc).isoformat(), "bugfix": bugfix}
    try:
        safe_write_text(folder / "closure.json", json.dumps(record, ensure_ascii=False, indent=2) + "\n",
                        create_parents=False, allow_overwrite=False)
    except OSError:
        pass  # A display failure cannot undo a committed transition.


def execute_finish(
    project_root: Path,
    project_rapid_dir: Path,
    *,
    config_file: Path | None = None,
    templates_dir: Path | None = None,
    accept_test_command: str | None = None,
    reviewer: str | None = None,
    is_tty: bool | None = None,
    input_func: Any = None,
    environ: dict[str, str] | None = None,
    ancestry: AncestryResult | None = None,
) -> tuple[int, EvaluationVerdict | NextAction | str]:
    """Execute porcelain `rapid finish` workflow.

    Returns (exit_code, EvaluationVerdict | NextAction | error_message).
    """
    sess = load_session(project_rapid_dir) or finished_run_session(project_root, project_rapid_dir)
    if not sess or not sess.active_run_id:
        return 1, "RAPID1307 No active run session found (.rapid-os/session.json)."

    run_id = sess.active_run_id
    run_reg = RunRegistry(project_root, project_rapid_dir)
    evidence_reg = EvidenceRegistry(project_root, project_rapid_dir)
    eval_reg = EvalRegistry(project_root, project_rapid_dir)

    contract = run_reg.get_contract(run_id)
    evaluator = run_evaluator(contract)
    current_state = run_reg.get_state(run_id)
    playbook = _playbook(sess.mode, project_rapid_dir, templates_dir, config_file, harness=sess.harness)

    cfg = config_file or (project_rapid_dir / "config.json")
    project_cfg = load_project_config(cfg)
    test_cmd = project_cfg.get("test_command")

    if current_state.status.is_terminal:
        # The run already ended: finishing again records nothing and returns the stored verdict.
        # Exit 0 only for a passing verdict; a run that ended without a report exits 1.
        reports = eval_reg.list_reports(run_id)
        if reports:
            latest = reports[-1]
            passing = latest.verdict in (EvaluationVerdict.PASS, EvaluationVerdict.PASS_WITH_WAIVERS)
            return (0 if passing else 1), latest
        done = next_action(
            contract,
            current_state,
            evidence_reg.list(run_id),
            playbook,
            evaluator=evaluator,
            test_command=test_cmd if isinstance(test_cmd, (list, tuple)) else None,
        )
        return 1, done

    # 3.a Record file_change evidence from git
    start_head = sess.start_head
    changed_files: list[str] = []
    diff_cwd = project_root
    if sess.workspace_path:
        diff_cwd = Path(sess.workspace_path)
        if not diff_cwd.is_dir():
            return (
                1,
                f"RAPID1335 Workspace '{diff_cwd}' of run '{run_id}' no longer exists. "
                "Restore it with 'git worktree add' or run 'rapid abort'.",
            )
    # A repository without commits has no start_head, but its untracked files are still changes.
    # Tool artifacts (`__pycache__`, `*.pyc`...) are not writes of the project.
    if start_head or sess.start_untracked is not None:
        changed_files = observed_changes(diff_cwd, start_head, sess.start_untracked or (), sess.start_modified or ())

    if changed_files:
        current_state = run_reg.get_state(run_id)
        evidence_reg.add(
            run_id,
            {
                "kind": EvidenceKind.FILE_CHANGE.value,
                "producer": "rapid:finish",
                "summary": f"Recorded changes across {len(changed_files)} repository file(s)",
                "state_revision": current_state.revision,
                "task_ids": [],
                "gate_ids": [],
                "capability_ids": ["repository.write"],
                "payload": {"paths": sorted(changed_files)},
                "artifacts": [],
            },
            base_dir=project_root,
        )

    # 3.b Acknowledge machine gates that satisfy gate_satisfied
    current_state = run_reg.get_state(run_id)
    ev_records = evidence_reg.list(run_id)
    contract_gates_by_id = {g.id: g for g in contract.gates}

    for g_st in current_state.gates:
        c_gate = contract_gates_by_id.get(g_st.id)
        if not c_gate:
            continue
        if c_gate.kind in HUMAN_GATE_KINDS:
            continue
        if g_st.disposition == GateDisposition.PENDING:
            if gate_satisfied(contract, current_state, ev_records, g_st.id, evaluator=evaluator):
                matching_evs = [
                    e.id for e in ev_records
                    if g_st.id in e.gate_ids or any(cap in ("tests.execute", "shell.execute") for cap in e.capability_ids)
                ]
                cite = f"verified by {', '.join(matching_evs) if matching_evs else 'evidence'}"
                current_state = run_reg.transition_gate(
                    run_id,
                    g_st.id,
                    GateDisposition.ACKNOWLEDGED,
                    reason=cite,
                )
                ev_records = evidence_reg.list(run_id)

    # 3.c Check if there are UNVERIFIED assertions, open tasks, or pending human gates
    action = next_action(
        contract,
        current_state,
        ev_records,
        playbook,
        evaluator=evaluator,
        test_command=test_cmd if isinstance(test_cmd, (list, tuple)) else None,
    )
    if action.kind != ActionKind.FINISH:
        return 0, _decorate_action(action, sess)

    # 3.d The architecture gate may have passed earlier and a violation been added since: it is
    # judged again on the final state, and a failure leaves the run open with no verdict. It goes first:
    # its message names the violation, which is more specific than "the code changed".
    if any(gate.id == ARCHITECTURE_GATE_ID for gate in contract.gates):
        failure = final_architecture_failure(diff_cwd, project_rapid_dir, contract.design_rules)
        if failure:
            return 1, failure

    # 3.e Between the last gate.tests check and now nothing may have changed the code unverified.
    stale = _stale_verification(
        project_root, project_rapid_dir, sess, contract, evidence_reg.list(run_id), test_cmd
    )
    if stale is not None:
        return 1, stale.message()

    # 3.f Ruleset 3: the code that ends the run is the code a person approved.
    approval = _stale_approval(project_root, project_rapid_dir, sess, contract, evidence_reg.list(run_id))
    if approval is not None:
        return 1, approval.message()

    # 3.f' The approvals are the person's: each signed one verifies, and a corporate project signs them all.
    from rapid_os.orchestration.approval_signing import approval_signature_refusal, signing_required

    signature_refusal = approval_signature_refusal(
        project_rapid_dir, evidence_reg.list(run_id), signing_required(project_rapid_dir, templates_dir)
    )
    if signature_refusal is not None:
        return 1, signature_refusal

    # 3.g Ruleset 3: tests run with another command than the baseline are not comparable with it. Only the person
    # can accept that, in their terminal; the acceptance stays as evidence with its reason.
    mismatch = test_command_mismatch(contract, evidence_reg.list(run_id)) if _strict(contract) else None
    if mismatch is not None and not _accepted_command_change(evidence_reg.list(run_id)):
        baseline_cmd, latest_cmd = mismatch
        blocked = (
            tr("RAPID1435 The baseline was recorded with `{baseline_cmd}` and the last test check used `{latest_cmd}`: their counts are not comparable and another command may run fewer tests. Repeat the check with the baseline's command (`rapid next` gives it), or have the person accept it in their terminal with `rapid finish --accept-test-command \"REASON\"`.").format(baseline_cmd=baseline_cmd, latest_cmd=latest_cmd)
        )
        if accept_test_command is None:
            return 1, blocked
        if not accept_test_command.strip():
            return 1, tr("RAPID1435 '--accept-test-command' needs a non-empty reason.")
        accepted = _accept_command_change(
            project_root, project_rapid_dir, run_id, evidence_reg, mismatch, accept_test_command.strip(),
            reviewer=reviewer, is_tty=is_tty, input_func=input_func, environ=environ, ancestry=ancestry,
        )
        if accepted is not None:
            return 1, accepted

    # 3.h A run that declares a change ends in PASS only with that change. `file_change` is recorded in 3.a, before
    # the refusals of 3.c-3.g: an earlier `rapid finish` with the change may have left one behind. With the tree back
    # to the starting point (the change undone) that stale evidence would give PASS (H-70): RAPID1441, the run stays
    # open. A run that never had a change has no `file_change` and ends UNVERIFIED as before.
    if _run_diff(project_root, sess) == [] and any(
        e.kind == EvidenceKind.FILE_CHANGE for e in evidence_reg.list(run_id)
    ):
        return 1, unchanged_run_message(sess)

    bugfix = None
    if sess.mode == "bugfix":
        from rapid_os.orchestration.reproduction import bugfix_handover

        cause = SpecRegistry(project_root, project_rapid_dir).get_revision(
            contract.spec_id, contract.spec_revision).root_cause
        if cause and sess.start_head:
            handover = bugfix_handover(project_rapid_dir, cause, ev_records, cwd=diff_cwd, session=sess)
            # Keep the result without copying source lines from the diff into a tracked file.
            bugfix = {key: handover[key] for key in (
                "touches_root_cause", "additional_defenses", "reproduction_accepted"
            )}

    # 3.i Transition to finished and evaluate
    finished_state = run_reg.transition_status(
        run_id,
        RunStatus.FINISHED,
        reason="Run successfully finished by rapid finish",
    )
    _record_closure(project_rapid_dir, finished_state, bugfix)
    report = eval_reg.evaluate_run(run_id, write=True)
    end_session(project_rapid_dir, run_id)
    # The next story starts in a new agent session (RAPID1468): the state is on disk, not in the chat.
    from rapid_os.orchestration.fresh_session import mark_finished

    mark_finished(project_rapid_dir, run_id)

    exit_code = 0 if report.verdict in (EvaluationVerdict.PASS, EvaluationVerdict.PASS_WITH_WAIVERS) else 1
    return exit_code, report


def _accept_command_change(
    project_root, project_rapid_dir, run_id, evidence_reg, mismatch, reason, *,
    reviewer, is_tty, input_func, environ, ancestry,
) -> str | None:
    """Record that the person accepted another test command than the baseline's; an error message, or None."""
    if environ is None:
        import os

        environ = dict(os.environ)
    refusal = human_terminal_refusal(environ, ancestry, is_tty, "Accepting another test command",
                                     tr("The acceptance must be made by a person in their own terminal."))
    if refusal:
        return refusal
    ask = input_func if input_func is not None else input
    name = (reviewer or "").strip() or _git_user_name(project_root)
    try:
        if not name:
            name = ask("Reviewer name (git config user.name is not set): ").strip()
        if not name:
            return "RAPID1331 A reviewer name is required: pass --reviewer or set 'git config user.name'."
        baseline_cmd, latest_cmd = mismatch
        typed = ask(
            tr("Run: {run_id}\nThe baseline used `{baseline_cmd}` and the last check `{latest_cmd}`: their counts are not comparable.\nIt will be recorded that {name} accepts `{latest_cmd}` with the reason «{reason}», and `rapid finish` will go on.\nDo you accept the test command? [y/N] ").format(run_id=run_id, baseline_cmd=baseline_cmd, latest_cmd=latest_cmd, name=name, reason=reason)
        )
    except EOFError:
        return "RAPID1310 Accepting another test command requires interactive terminal confirmation (TTY). Stdin was closed before the answer (EOF)."
    if not is_yes(typed):
        return tr("No change: the test command was not accepted.")
    current_state = RunRegistry(project_root, project_rapid_dir).get_state(run_id)
    evidence_reg.add(
        run_id,
        {
            "kind": EvidenceKind.REVIEW.value,
            "producer": "user",
            "summary": f"{name} accepted test command '{latest_cmd}' instead of baseline '{baseline_cmd}'",
            "state_revision": current_state.revision,
            "task_ids": [],
            "gate_ids": [],
            "capability_ids": [],
            "payload": {
                "review_type": "manual",
                "outcome": "approved",
                "reviewer": name,
                "reason": reason,
                "via": FINISH_VIA,
                "accepts": "test_command_mismatch",
            },
            "artifacts": [],
        },
        base_dir=project_root,
    )
    return None


def accept_check_command(
    project_root: Path,
    run_id: str,
    argv,
    test_command,
    reason: str,
    *,
    gate_ids,
    reviewer: str | None = None,
    cwd: Path | None = None,
    is_tty: bool | None = None,
    input_func: Any = None,
    environ: dict[str, str] | None = None,
    ancestry: AncestryResult | None = None,
) -> tuple[str | None, dict[str, str] | None]:
    """A person accepts, in their terminal, that a check of a test gate runs `argv` instead of `test_command`.

    Returns `(error, None)` when it cannot or was not accepted, `(None, {"reviewer", "reason"})` when it was."""
    from rapid_os.orchestration.check import portable_argv

    if not reason.strip():
        return tr("RAPID1440 '--accept-test-command' needs a non-empty reason."), None
    if environ is None:
        import os

        environ = dict(os.environ)
    refusal = human_terminal_refusal(environ, ancestry, is_tty, "Accepting another test command",
                                     tr("The acceptance must be made by a person in their own terminal."))
    if refusal:
        return refusal, None
    ask = input_func if input_func is not None else input
    name = (reviewer or "").strip() or _git_user_name(project_root)
    work_dir = Path(cwd) if cwd is not None else Path(project_root)
    tokens, files = portable_argv(argv, work_dir, [work_dir, Path(project_root)])
    configured = " ".join(test_command) if test_command else tr("(none)")
    listed = "".join(f"\n  {f['path']}  sha256 {f['sha256'][:16]}..." for f in files) or "\n  " + tr("(none)")
    try:
        if not name:
            name = ask("Reviewer name (git config user.name is not set): ").strip()
        if not name:
            return "RAPID1331 A reviewer name is required: pass --reviewer or set 'git config user.name'.", None
        typed = ask(
            tr("Run: {run_id}\nThe project's test_command is `{configured}`.\nThis check of {gate_ids_list} would run another command:\n  {tokens_list}\nFiles it receives as arguments (their digest is stored):{listed}\nIt will be recorded that {name} accepts this command for {gate_ids_list} with the reason «{value}».\nDo you accept the test command? [y/N] ").format(run_id=run_id, configured=configured, gate_ids_list=', '.join(gate_ids), tokens_list=' '.join(tokens), listed=listed, name=name, value=reason.strip())
        )
    except EOFError:
        return (
            "RAPID1310 Accepting another test command requires interactive terminal confirmation (TTY). "
            "Stdin was closed before the answer (EOF).",
            None,
        )
    if not is_yes(typed):
        return tr("No change: the test command was not accepted."), None
    return None, {"reviewer": name, "reason": reason.strip()}


ACCEPT_REPRODUCTION_WHAT = "Accepting an unverified reproduction (rapid task done --accept-reproduction)"
ACCEPT_REPRODUCTION_CLOSING = N_("The acceptance must be made by a person in their own terminal.")
REPRODUCTION_ACCEPTED = "reproduction_inconclusive"


def reproduction_acceptance_refusal(environ=None, ancestry=None, is_tty=None) -> str | None:
    """RAPID1310 when `--accept-reproduction` does not come from a person in their own terminal."""
    import os

    return human_terminal_refusal(
        dict(os.environ) if environ is None else environ, ancestry, is_tty,
        ACCEPT_REPRODUCTION_WHAT, tr(ACCEPT_REPRODUCTION_CLOSING),
    )


def accept_reproduction(
    project_root, project_rapid_dir, run_id, task_id, evidence_reg, outcome_message, reason, *,
    is_tty=None, input_func=None, environ=None, ancestry=None,
) -> str | None:
    """A person accepts closing the fix task of a bugfix whose baseline check was inconclusive (H-67).

    Same barriers as `--accept-test-command`: TTY, no agent session or ancestor, [s/N] after saying what is
    accepted. Recorded as `review` evidence (`via: rapid:task`, `accepts: reproduction_inconclusive`) linked to the
    task, which the hand-over and `rapid eval show` list. Returns an error message, or None when accepted."""
    if not str(reason or "").strip():
        return tr("RAPID1439 '--accept-reproduction' needs a reason: --reason \"<reason>\".")
    refusal = reproduction_acceptance_refusal(environ, ancestry, is_tty)
    if refusal:
        return refusal
    ask = input_func if input_func is not None else input
    name = _git_user_name(project_root)
    try:
        if not name:
            name = ask("Reviewer name (git config user.name is not set): ").strip()
        if not name:
            return "RAPID1331 A reviewer name is required: set 'git config user.name'."
        typed = ask(
            tr("Run:   {run_id}\nTask:  {task_id}\n{outcome_message}\nIt will be recorded that {name} accepts closing {task_id} without the reproduction having been checked on the baseline, with the reason «{value}».\nDo you accept the unchecked reproduction? [y/N] ").format(run_id=run_id, task_id=task_id, outcome_message=outcome_message, name=name, value=reason.strip())
        )
    except EOFError:
        return f"RAPID1310 {ACCEPT_REPRODUCTION_WHAT} requires interactive terminal confirmation (TTY). Stdin was closed before the answer (EOF)."
    if not is_yes(typed):
        return tr("No change: {task_id} is still in progress.").format(task_id=task_id)
    current_state = RunRegistry(project_root, project_rapid_dir).get_state(run_id)
    evidence_reg.add(
        run_id,
        {
            "kind": EvidenceKind.REVIEW.value,
            "producer": "user",
            "summary": f"{name} accepted closing {task_id} with an inconclusive reproduction check",
            "state_revision": current_state.revision,
            "task_ids": [task_id],
            "gate_ids": [],
            "capability_ids": [],
            "payload": {
                "review_type": "manual",
                "outcome": "approved",
                "reviewer": name,
                "reason": reason.strip(),
                "via": "rapid:task",
                "accepts": REPRODUCTION_ACCEPTED,
            },
            "artifacts": [],
        },
        base_dir=project_root,
    )
    return None


ACCEPT_WEAK_TESTS_WHAT = "Accepting tests that do not prove the change (rapid check --accept-weak-tests)"


def weak_tests_acceptance_refusal(reason, environ=None, ancestry=None, is_tty=None) -> str | None:
    """Why `--accept-weak-tests` cannot be used here (an agent, no TTY, no real reason), or None. Checked before the
    tests run, so a refusal costs nothing."""
    import os

    refusal = human_terminal_refusal(
        dict(os.environ) if environ is None else environ, ancestry, is_tty,
        ACCEPT_WEAK_TESTS_WHAT, tr("The acceptance must be made by a person in their own terminal."),
    )
    if refusal:
        return refusal
    if not is_real_reason(reason):
        return (
            tr("RAPID1467 --accept-weak-tests needs a reason that explains the decision: at least {MIN_REASON_LENGTH} characters that are not just yes/no (received: «{value}»). Nothing changed.").format(MIN_REASON_LENGTH=MIN_REASON_LENGTH, value=str(reason or '').strip())
        )
    return None


def accept_weak_tests(
    project_root, project_rapid_dir, run_id, evidence_reg, strength_lines_text, reason, *,
    reviewer=None, input_func=None,
) -> str | None:
    """A person accepts, in their terminal, the tests of the run as they are although the strength check says they
    do not prove the change (or could not tell). Recorded as `review` evidence (`via: rapid:check`, `accepts:
    test_strength`) after the strength check it answers; a later check needs a new decision. Returns an error
    message, or None when accepted. The terminal checks are `weak_tests_acceptance_refusal`, done before."""
    ask = input_func if input_func is not None else input
    name = (reviewer or "").strip() or _git_user_name(project_root)
    try:
        if not name:
            name = ask("Reviewer name (git config user.name is not set): ").strip()
        if not name:
            return "RAPID1331 A reviewer name is required: pass --reviewer or set 'git config user.name'."
        typed = ask(
            tr("Run: {run_id}\n{strength_lines_text}\nIt will be recorded that {name} accepts these tests as they are with the reason «{value}»; the run's verdict will be pass_with_waivers at best.\nDo you accept the tests as they are? [y/N] ").format(run_id=run_id, strength_lines_text=strength_lines_text, name=name, value=reason.strip())
        )
    except EOFError:
        return f"RAPID1310 {ACCEPT_WEAK_TESTS_WHAT} requires interactive terminal confirmation (TTY). Stdin was closed before the answer (EOF)."
    if not is_yes(typed):
        return tr("No change: the tests were not accepted.")
    current_state = RunRegistry(project_root, project_rapid_dir).get_state(run_id)
    evidence_reg.add(
        run_id,
        {
            "kind": EvidenceKind.REVIEW.value,
            "producer": "user",
            "summary": f"{name} accepted the run's tests as they are (test strength)",
            "state_revision": current_state.revision,
            "task_ids": [],
            "gate_ids": [],
            "capability_ids": [],
            "payload": {
                "review_type": "manual",
                "outcome": "approved",
                "reviewer": name,
                "reason": reason.strip(),
                "via": "rapid:check",
                "accepts": "test_strength",
            },
            "artifacts": [],
        },
        base_dir=project_root,
    )
    return None


def _git_user_name(project_root: Path) -> str | None:
    try:
        proc = run_git(project_root, "config", "user.name")
    except OSError:
        return None
    name = proc.stdout.strip() if proc.returncode == 0 else ""
    return name or None


YES_ANSWERS = frozenset({"s", "si", "sí", "y", "yes"})


def is_yes(answer: str | None) -> bool:
    """`s`, `si`, `sí`, `y` or `yes` (any case, quotes ignored); anything else, Enter included, is no."""
    if answer is None:
        return False
    return answer.strip().strip("'\"“”‘’").strip().lower() in YES_ANSWERS


NO_ANSWERS = frozenset({"n", "no"})
MIN_REASON_LENGTH = 10


def is_real_reason(reason: str | None) -> bool:
    """A reason for `--reject` / `--waive` that explains something (H-81): at least MIN_REASON_LENGTH
    characters, and not made only of yes/no answers ("S", "si si si si si" or "no, no, no" are not reasons)."""
    text = str(reason or "").strip()
    if len(text) < MIN_REASON_LENGTH:
        return False
    words = [w.strip("'\"“”‘’.,;:!¡?¿").lower() for w in text.split()]
    return not all(not w or w in YES_ANSWERS or w in NO_ANSWERS for w in words)


def _pending_human_gate_ids(project_rapid_dir: Path, project_root: Path) -> list[str] | None:
    """Pending human gates of the active run that can still be approved (not rejected); None without a run."""
    sess = load_session(project_rapid_dir)
    if not sess or not sess.active_run_id:
        return None
    run_reg = RunRegistry(project_root, project_rapid_dir)
    contract = run_reg.get_contract(sess.active_run_id)
    state = run_reg.get_state(sess.active_run_id)
    evidence = EvidenceRegistry(project_root, project_rapid_dir).list(sess.active_run_id)
    rejected = set(_rejected_human_gate_ids(contract, evidence))
    kinds = {g.id: g.kind for g in contract.gates}
    return [
        g.id for g in state.gates
        if kinds.get(g.id) in HUMAN_GATE_KINDS and g.disposition == GateDisposition.PENDING and g.id not in rejected
    ]


def latest_strength(evidence) -> tuple[object | None, dict[str, str] | None]:
    """The latest `tests_strength` check of the run and the person's acceptance after it (`--accept-weak-tests`)."""
    from rapid_os.domain.test_strength import STRENGTH_ACCEPTED, STRENGTH_LABEL

    check = None
    accepted = None
    for ev in evidence:
        payload = ev.payload or {}
        if (
            ev.kind == EvidenceKind.COMMAND_RESULT
            and ev.producer == "rapid:check"
            and payload.get("label") == STRENGTH_LABEL
            and isinstance(payload.get("strength"), dict)
        ):
            check, accepted = ev, None
        elif (
            check is not None
            and ev.kind == EvidenceKind.REVIEW
            and ev.producer == "user"
            and payload.get("via") == "rapid:check"
            and payload.get("accepts") == STRENGTH_ACCEPTED
        ):
            accepted = {"reviewer": str(payload.get("reviewer", "")), "reason": str(payload.get("reason", ""))}
    return check, accepted


def strength_summary_lines(project_root, project_rapid_dir, run_id, contract, criteria) -> list[str]:
    """The "Fuerza de los tests" block of the approval summary and `rapid next` (ruleset 5+); [] when it does not
    apply. Never raises."""
    from rapid_os.domain.evals import hardened_strength_rules, weakened_tests_block
    from rapid_os.domain.test_strength import strength_lines

    if getattr(contract, "test_strength_criteria", None) is None:
        return []
    try:
        check, accepted = latest_strength(EvidenceRegistry(project_root, project_rapid_dir).list(run_id))
    except Exception:
        return []
    if check is None:
        return [tr("Test strength: not checked yet (`rapid check --gate gate.tests` checks it)")]
    return strength_lines(
        check.payload["strength"],
        list(criteria or ()),
        check.id,
        accepted,
        weakening_blocks=weakened_tests_block(contract),
        hardened_rules=hardened_strength_rules(contract),
    )


def approval_summary(project_root: Path, project_rapid_dir: Path, run_id: str, gate_id: str) -> str:
    """What the person approves: run, gate, acceptance criteria, business rules, tasks and gate results.

    The same picture `rapid next` hands over in `await_human_approval` (H-56); never raises."""
    from rapid_os.adapters.spec_registry import SpecRegistry
    from rapid_os.orchestration.progress import evidence_note, gate_label, run_progress

    lines = [f"Run:   {run_id}", f"Gate:  {gate_id}"]
    try:
        run_reg = RunRegistry(project_root, project_rapid_dir)
        contract = run_reg.get_contract(run_id)
        revision = SpecRegistry(project_root, project_rapid_dir).get_revision(contract.spec_id, contract.spec_revision)
        lines.append(tr("Acceptance criteria:"))
        lines.extend(f"  - {c}" for c in revision.acceptance_criteria or [tr("(the spec has no acceptance criteria)")])
        if revision.business_rules:
            lines.append(tr("Business rules:"))
            lines.extend(f"  - {rule}" for rule in revision.business_rules)
        progress = run_progress(project_root, project_rapid_dir, run_reg, run_id)
        tasks = progress["tasks"]
        finished = sum(1 for t in tasks if t["status"] in ("done", "skipped"))
        lines.append(tr("Tasks: {finished}/{tasks_count} finished").format(finished=finished, tasks_count=len(tasks)))
        lines.extend(f"  {t['id']} [{t['status']}] {t['title']}{evidence_note(t)}" for t in tasks)
        for gate in progress["gates"]:
            if gate["id"] in ("gate.tests", ARCHITECTURE_GATE_ID, "gate.deploy-verification"):
                if gate.get("status") == "pending" and gate.get("last_evidence_result") == "PASS":
                    # A machine gate is acknowledged by `rapid finish` (step 3.b); approving already requires its
                    # last check to be on the current tree (RAPID1433/RAPID1432), so this PASS is what is approved.
                    ids = ", ".join(gate.get("evidence_ids") or []) or tr("evidence")
                    lines.append(tr("{gate} PASS ({ids}), recorded at finish").format(gate=gate["id"], ids=ids))
                else:
                    lines.append(f"{gate['id']} [{gate_label(gate)}]{evidence_note(gate)}")
        lines.extend(strength_summary_lines(project_root, project_rapid_dir, run_id, contract, revision.acceptance_criteria))
    except Exception as exc:  # the summary informs; it never blocks the decision
        lines.append(tr("(the full summary could not be put together: {exc})").format(exc=exc))
    return "\n".join(lines)


def _list_pending_human_gates(project_rapid_dir: Path, project_root: Path) -> tuple[int, str]:
    sess = load_session(project_rapid_dir)
    if not sess or not sess.active_run_id:
        return 1, "RAPID1307 No active run session found (.rapid-os/session.json)."
    run_reg = RunRegistry(project_root, project_rapid_dir)
    evidence_reg = EvidenceRegistry(project_root, project_rapid_dir)
    contract = run_reg.get_contract(sess.active_run_id)
    state = run_reg.get_state(sess.active_run_id)
    rejected = set(_rejected_human_gate_ids(contract, evidence_reg.list(sess.active_run_id)))
    kinds = {g.id: g.kind for g in contract.gates}

    lines = []
    for g_st in state.gates:
        kind = kinds.get(g_st.id)
        if kind not in HUMAN_GATE_KINDS or g_st.disposition != GateDisposition.PENDING:
            continue
        flags = "waivable" if g_st.waivable else "not waivable"
        if g_st.id in rejected:
            flags += ", rejected (changes_requested): run 'rapid abort'"
        lines.append(f"  {g_st.id}  [{kind.value}]  {flags}")
    if not lines:
        return 0, f"No pending human gates for run '{sess.active_run_id}'."
    header = f"Pending human gates for run '{sess.active_run_id}':"
    footer = (
        "Approve with: rapid approve <gate-id> and answer s   (waive: --waive --reason TEXT; reject: --reject --reason TEXT)"
    )
    return 0, "\n".join([header, *lines, footer])


def unverified_reason(report, project_root: Path | str) -> str | None:
    """Why an UNVERIFIED report has no write observation, or None when that is not the cause.

    Only when the verdict is `unverified` and `capability.repository.write.observed` did not
    pass: the folder is not a git repository, or git works and the run changed no project file.
    """
    if report.verdict.value != "unverified":
        return None
    observed = next(
        (a for a in report.assertions if a.id == "capability.repository.write.observed"), None
    )
    if observed is None or observed.status.value != "unverified":
        return None
    git_state = git_work_tree_state(project_root)
    if git_state == "untrusted":
        return tr("No file changes were observed: git does not trust this folder (dubious ownership)")
    if git_state != "inside":
        return tr("No file changes were observed: the folder is not a git repository")
    return (
        tr("No file changes were observed: git works but the run changed no project file (outside .rapid-os/ and tool artifacts)")
    )


def stdin_is_windows_nul() -> bool:
    """True when stdin is the Windows NUL device, which reports `isatty() == True`.

    A console is the only character device where `GetConsoleMode` succeeds, so a character
    device that fails it is NUL: no person is there to confirm, and the TTY check must say so
    before the ledger is touched. False everywhere else and whenever it cannot be told.
    """
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        import msvcrt

        file_type_char = 2
        handle = ctypes.c_void_p(msvcrt.get_osfhandle(sys.stdin.fileno()))
        kernel32 = ctypes.windll.kernel32
        if kernel32.GetFileType(handle) != file_type_char:
            return False
        return not kernel32.GetConsoleMode(handle, ctypes.byref(ctypes.c_uint32()))
    except Exception:
        return False


UNDO_APPROVAL_HINT = (
    N_("To undo it: `rapid abort` before `rapid finish`; after `rapid finish`, `git revert` and a new run (guide: docs/guides/undo-approval.md).")
)
AFTER_LAST_APPROVAL = (
    N_("Next: `rapid finish` (or /rapid-next in your agent). After finish the run can no longer be canceled.")
)


def after_last_approval(sess) -> str:
    """What comes after the last approval (H-88). With a worktree, a plain `rapid finish` leaves the change
    uncommitted in it (observed in talleres-rc2): the step that integrates it is `rapid finish --merge`."""
    if sess is not None and getattr(sess, "workspace_path", None):
        return (
            tr("Next: `rapid finish --merge` (it commits on rapid/{active_run_id} and merges after your [y/N]). After finish the run can no longer be canceled.").format(active_run_id=sess.active_run_id)
        )
    return tr(AFTER_LAST_APPROVAL)


def execute_approve(
    project_root: Path,
    project_rapid_dir: Path,
    gate_id: str | None = None,
    *,
    reviewer: str | None = None,
    reject: bool = False,
    waive: bool = False,
    reason: str | None = None,
    is_tty: bool | None = None,
    input_func: Any = None,
    environ: dict[str, str] | None = None,
    ancestry: AncestryResult | None = None,
    templates_dir: Path | None = None,
) -> tuple[int, str]:
    """Execute porcelain `rapid approve` workflow.

    Without `gate_id` it lists the pending human gates (read-only). With a gate it approves,
    waives (`waive`, waivable gates only) or rejects it (`reject`: review outcome
    `changes_requested`, which leaves the gate FAIL for the rest of the run).
    """
    if reject and waive:
        return 1, "RAPID1330 '--reject' and '--waive' cannot be combined."
    if (reject or waive) and not gate_id:
        return 1, "RAPID1330 '--reject' and '--waive' require a gate id (see 'rapid approve')."

    if environ is not None:
        env_map = environ
    else:
        import os

        env_map = dict(os.environ)

    if not gate_id:
        # One pending human gate and a person at a terminal: that is the gate to decide. Otherwise
        # (several gates, or an agent / no TTY asking) a read-only listing, as before.
        pending = _pending_human_gate_ids(project_rapid_dir, project_root)
        if pending is not None and len(pending) == 1 and not human_terminal_refusal(
            env_map, ancestry, is_tty, "Human gate approval", ""
        ):
            gate_id = pending[0]
        else:
            return _list_pending_human_gates(project_rapid_dir, project_root)

    # An agent harness among the ancestors means an agent (or a script it spawned) is asking, even
    # if it dropped the session variables and found a pty. Unreadable ancestry never rejects.
    # The TTY check comes before touching the ledger so every mutating case fails the same way.
    refusal = human_terminal_refusal(
        env_map, ancestry, is_tty, "Human gate approval", tr("The approval must be made by a person in their own terminal.")
    )
    if refusal:
        return 1, refusal
    # After the barriers: an agent gets RAPID1310 whatever reason it passes, or none. One message for a
    # missing reason and for one that explains nothing.
    if (reject or waive) and not is_real_reason(reason):
        flag = "--reject" if reject else "--waive"
        return 1, (
            tr("RAPID1333 {flag} needs a reason (--reason) that explains the decision: at least {MIN_REASON_LENGTH} characters that are not just yes/no (received: «{value}»). Nothing changed.").format(flag=flag, MIN_REASON_LENGTH=MIN_REASON_LENGTH, value=str(reason or '').strip())
        )
    raw_input_func = input_func if input_func is not None else input
    no_terminal = (
        "RAPID1310 Human gate approval requires interactive terminal confirmation (TTY). "
        "Stdin was closed before the answer (EOF)."
    )

    def ask_input(prompt: str) -> str | None:
        # On Windows a stdin redirected to NUL reports isatty() == True; EOF means no terminal.
        try:
            return raw_input_func(prompt)
        except EOFError:
            return None

    sess = load_session(project_rapid_dir)
    if not sess or not sess.active_run_id:
        return 1, "RAPID1307 No active run session found (.rapid-os/session.json)."

    run_id = sess.active_run_id
    run_reg = RunRegistry(project_root, project_rapid_dir)
    evidence_reg = EvidenceRegistry(project_root, project_rapid_dir)

    contract = run_reg.get_contract(run_id)
    current_state = run_reg.get_state(run_id)

    gate = next((g for g in contract.gates if g.id == gate_id), None)
    if not gate:
        pending = [
            g.id for g in current_state.gates
            if g.disposition == GateDisposition.PENDING
            and any(c.id == g.id and c.kind in HUMAN_GATE_KINDS for c in contract.gates)
        ]
        return 1, (
            f"RAPID1332 Gate '{gate_id}' not found in contract. Pending gates for run '{run_id}': "
            + (", ".join(pending) if pending else "none")
        )

    gate_st = next((g for g in current_state.gates if g.id == gate_id), None)
    if not gate_st:
        return 1, f"RAPID1332 Gate '{gate_id}' not found in state."

    if gate.kind not in HUMAN_GATE_KINDS:
        return 1, f"RAPID1332 Gate '{gate_id}' is a machine gate ({gate.kind.value}); manual approval is only for human review gates."

    # Ruleset 3: an approved gate whose code changed since is approved again (same gate, new tree).
    reapproval = (
        gate_st.disposition == GateDisposition.ACKNOWLEDGED
        and not reject
        and not waive
        and _stale_approval(project_root, project_rapid_dir, sess, contract, evidence_reg.list(run_id), [gate_id])
        is not None
    )
    if gate_st.disposition != GateDisposition.PENDING and not reapproval:
        return (
            1,
            f"RAPID1332 Gate '{gate_id}' is already {gate_st.disposition.value}; nothing to do. {tr(UNDO_APPROVAL_HINT)}",
        )

    if gate_id in _rejected_human_gate_ids(contract, evidence_reg.list(run_id)):
        return (
            1,
            f"RAPID1332 Gate '{gate_id}' was rejected (changes_requested) and stays FAIL for this run. "
            f"Run 'rapid abort' and start a new run. {tr(UNDO_APPROVAL_HINT)}",
        )

    if waive:
        try:
            validate_gate_transition(
                gate_st.disposition,
                GateDisposition.WAIVED,
                waivable=gate_st.waivable,
                reason=reason or "",
            )
        except InvalidGateTransitionError as exc:
            return 1, f"RAPID1333 {exc}"

    if not reject and not reapproval:
        # Approve/waive modify the gate: refuse early, before writing review evidence, when the
        # run is not active or tasks are still open.
        try:
            enforce_gate_transition_preconditions(current_state, gate_st)
        except ExecutionError as exc:
            message = f"{exc.code} {exc}"
            # RAPID1014 names the open tasks for machines; add the sentence a person can act on.
            for task in current_state.tasks:
                if task.status.value == "in_progress":
                    message += (
                        tr("\n{id} is still in progress; wait for the agent to run `rapid task done {id}`.").format(id=task.id)
                    )
            return 1, message

    if not reject:
        # An approval vouches for the code as it is: if it changed after the last test check, run it again.
        approve_cfg = load_project_config(Path(project_rapid_dir) / "config.json")
        stale = _stale_verification(
            project_root, project_rapid_dir, sess, contract, evidence_reg.list(run_id), approve_cfg.get("test_command")
        )
        if stale is not None:
            return 1, stale.message()
        unchecked = _acknowledged_test_gate_without_run(contract, current_state, evidence_reg.list(run_id))
        if unchecked is not None:
            return 1, (
                tr("RAPID1432 The gate '{unchecked}' is acknowledged but has no test execution: nothing verified the code that would be approved. Run `rapid check --gate {unchecked}` (it runs the configured test_command) and repeat the approval.").format(unchecked=unchecked)
            )

    reviewer_name = reviewer.strip() if reviewer and reviewer.strip() else None
    if reviewer_name is None:
        reviewer_name = _git_user_name(project_root)
    if reviewer_name is None:
        answer = ask_input("Reviewer name (git config user.name is not set): ")
        if answer is None:
            return 1, no_terminal
        reviewer_name = answer.strip()
    if not reviewer_name:
        return 1, "RAPID1331 A reviewer name is required: pass --reviewer or set 'git config user.name'."

    # The approval (or rejection) is signed with the person's SSH key: required in a corporate project, and done in
    # any project where this person set up signing. Checked before the question, so a refusal changes nothing.
    signer = None
    if not waive:
        from rapid_os.core.paths import TEMPLATES_DIR
        from rapid_os.orchestration.approval_signing import approval_signer, signing_required

        signer, signing_refusal = approval_signer(
            signing_required(project_rapid_dir, templates_dir or TEMPLATES_DIR)
        )
        if signing_refusal:
            return 1, signing_refusal

    # The person decides with [s/N] on what they see: the phrase did not stop an agent with a pty (the TTY,
    # the ancestry check, the Claude Code hooks and the recorded reviewer do) and only cost the person work.
    # H-81: approve only approves. An answer that is not yes (Enter, N, anything else) changes nothing: a stray
    # "S" typed after an empty answer once became the reason of a rejection. Rejecting is its own command.
    summary = approval_summary(project_root, project_rapid_dir, run_id, gate_id)
    if waive:
        question = (
            tr("Gate:    {gate_id}\nReason:  «{value}»\nConsequence: {gate_id} is waived; the run's verdict will be pass_with_waivers at best.\nDo you waive {gate_id} with the reason «{value}»? [y/N] ").format(gate_id=gate_id, value=str(reason).strip())
        )
    elif reject:
        question = (
            tr("Gate:    {gate_id}\nReason:  «{value}»\nConsequence: {gate_id} stays in FAIL for this run; then comes `rapid abort` and a new run that addresses the reason.\nDo you reject {gate_id} with the reason «{value}»? [y/N] ").format(gate_id=gate_id, value=str(reason).strip())
        )
    else:
        question = tr("Do you approve {gate_id}? [y/N] ").format(gate_id=gate_id)
    answer = ask_input(f"{summary}\n{question}")
    if answer is None:
        return 1, no_terminal
    if not is_yes(answer):
        if waive or reject:
            return 1, tr("No change: {gate_id} stays as it was.").format(gate_id=gate_id)
        state_word = tr("stays as it was") if reapproval else tr("is still pending")
        return 1, (
            tr("No change: {gate_id} {state_word} (only «y» approves). If you meant to reject it: rapid approve {gate_id} --reject --reason \"<reason>\"").format(gate_id=gate_id, state_word=state_word)
        )

    if waive:
        try:
            run_reg.transition_gate(
                run_id,
                gate_id,
                GateDisposition.WAIVED,
                reason=f"{reason} (waived by {reviewer_name})",
            )
        except ExecutionError as exc:
            return 1, f"{exc.code} {exc}"
        return 0, f"Gate '{gate_id}' dispensado (waived)."

    review_type = REVIEW_GATE_KIND_TO_REVIEW_TYPE.get(gate.kind, "manual")
    outcome = "changes_requested" if reject else "approved"
    # The tree this person approved: `rapid finish` refuses to end the run if the code changes after it.
    approved_tree = None
    snapshot = tree_fingerprint.working_tree_snapshot(
        Path(sess.workspace_path) if sess.workspace_path else Path(project_root)
    )
    if snapshot is not None:
        approved_tree = tree_fingerprint.save_snapshot(project_rapid_dir, run_id, snapshot)
    summary = f"Gate {gate_id} {outcome} by {reviewer_name}"
    if reject:
        summary = f"{summary}: {str(reason).strip()}"

    signed: dict[str, str] = {}
    if signer is not None:
        from rapid_os.domain.evidence import compute_evidence_set_digest
        from rapid_os.domain.signing import approval_statement
        from rapid_os.orchestration.approval_signing import sign_approval

        statement = approval_statement(
            run_id=run_id,
            contract_digest=contract.contract_digest,
            gate_id=gate_id,
            outcome=outcome,
            reviewer=reviewer_name,
            reason=str(reason).strip() if reject else None,
            tree=approved_tree,
            evidence_set_digest=compute_evidence_set_digest(run_id, evidence_reg.list(run_id)),
        )
        signature, sign_refusal = sign_approval(signer, statement)
        if sign_refusal:
            return 1, sign_refusal
        signed = {"signature": signature, "signer": signer.principal}

    evidence_reg.add(
        run_id,
        {
            "kind": EvidenceKind.REVIEW.value,
            "producer": "user",
            "summary": summary,
            "state_revision": current_state.revision,
            "task_ids": [],
            "gate_ids": [gate_id],
            "capability_ids": [],
            "payload": {
                "review_type": review_type,
                "outcome": outcome,
                "reviewer": reviewer_name,
                **({"reason": str(reason).strip()} if reject else {}),
                "via": APPROVE_VIA,
                **({"tree": approved_tree} if approved_tree else {}),
                **signed,
            },
            "artifacts": [],
        },
        base_dir=project_root,
    )

    if reject:
        return 0, tr("Gate '{gate_id}' rejected (changes_requested). Run 'rapid abort' and start a new run.").format(gate_id=gate_id)
    if reapproval:
        return 0, tr("Gate '{gate_id}' approved again on the current code.\n{value}").format(gate_id=gate_id, value=after_last_approval(sess))

    try:
        run_reg.transition_gate(
            run_id,
            gate_id,
            GateDisposition.ACKNOWLEDGED,
            reason=reason or f"Approved by {reviewer_name}",
        )
    except ExecutionError as exc:
        return 1, f"{exc.code} {exc}"
    message = tr("Gate '{gate_id}' approved and acknowledged.").format(gate_id=gate_id)
    try:
        after = run_reg.get_state(run_id)
        kinds = {g.id: g.kind for g in contract.gates}
        still_pending = [
            g.id for g in after.gates if kinds.get(g.id) in HUMAN_GATE_KINDS and g.disposition == GateDisposition.PENDING
        ]
    except Exception:  # the hint must never turn an approval into an error
        still_pending = ["?"]
    if not still_pending:
        message += f"\n{after_last_approval(sess)}"
    return 0, message


def execute_attach(
    project_root: Path,
    project_rapid_dir: Path,
    path: str,
    label: str,
    task_id: str | None = None,
) -> tuple[int, str]:
    """Execute porcelain `rapid attach`: record a file as `artifact` evidence (producer rapid:attach).

    The evidence is linked to `task_id`, or to the only in_progress task when omitted, so it
    backs the task assertion (research spikes have no mandatory tests).
    """
    sess = load_session(project_rapid_dir)
    if not sess or not sess.active_run_id:
        return 1, "RAPID1307 No active run session found (.rapid-os/session.json)."
    if not label or not str(label).strip():
        return 1, "RAPID1336 A non-empty '--label' is required to attach an artifact."

    roots = [Path(project_root).resolve()]
    if sess.workspace_path:
        roots.append(Path(sess.workspace_path).resolve())

    candidate = Path(path)
    candidates = [candidate] if candidate.is_absolute() else [r / candidate for r in roots]
    source = next((c.resolve() for c in candidates if c.is_file()), None)
    if source is None:
        return 1, f"RAPID1336 File to attach not found: '{path}'."

    base_dir = next((r for r in roots if source.is_relative_to(r)), None)
    if base_dir is None:
        return 1, f"RAPID1336 File to attach must live inside the project or the run workspace: '{path}'."
    relative = source.relative_to(base_dir).as_posix()
    if relative.startswith(".rapid-os/"):
        return 1, "RAPID1336 Files under .rapid-os/ cannot be attached."

    run_id = sess.active_run_id
    run_reg = RunRegistry(project_root, project_rapid_dir)
    evidence_reg = EvidenceRegistry(project_root, project_rapid_dir)
    try:
        state = run_reg.get_state(run_id)
        linked_tasks: list[str] = []
        if task_id:
            if not any(t.id == task_id for t in state.tasks):
                return 1, f"RAPID1336 Task '{task_id}' not found in run '{run_id}'."
            linked_tasks = [task_id]
        else:
            in_progress = [t.id for t in state.tasks if t.status == TaskStatus.IN_PROGRESS]
            if len(in_progress) == 1:
                linked_tasks = in_progress
        evidence = evidence_reg.add(
            run_id,
            {
                "kind": EvidenceKind.ARTIFACT.value,
                "producer": "rapid:attach",
                "summary": f"Attached {relative}: {str(label).strip()}",
                "state_revision": state.revision,
                "task_ids": linked_tasks,
                "gate_ids": [],
                "capability_ids": [],
                "payload": {"label": str(label).strip()},
                "artifacts": [relative],
            },
            base_dir=base_dir,
        )
    except Exception as exc:
        return 1, f"RAPID1336 Could not attach '{relative}': {exc}"
    suffix = f" (task {linked_tasks[0]})" if linked_tasks else ""
    return 0, f"Attached '{relative}' as evidence {evidence.id}{suffix}."


def finished_run_session(project_root: Path, project_rapid_dir: Path, *, view: RunView | None = None) -> Session | None:
    """With no session, the last run when `rapid finish` ended it: `finish` again returns its verdict and `next`
    says it is done (or offers the next story), as when the session still pointed at it (H-35). None for a run
    that was aborted or never finished, and when there are no runs."""
    from rapid_os.orchestration.check import _run_mode
    from rapid_os.orchestration.progress import last_run_id

    run_reg = RunRegistry(project_root, project_rapid_dir)
    run_id = view.run_id if view else last_run_id(run_reg, project_rapid_dir)
    if not run_id:
        return None
    try:
        contract = view.contract if view else run_reg.get_contract(run_id)
        state = view.state if view else run_reg.get_state(run_id)
        if state.status != RunStatus.FINISHED:
            return None
        registry = EvalRegistry(project_root, project_rapid_dir)
        if not (registry.snapshot_verdict(contract, view.evidence) if view else registry.list_reports(run_id)):
            return None
    except Exception:
        if view:
            raise
        return None
    return Session(
        active_run_id=run_id,
        mode=_run_mode(project_root, project_rapid_dir, contract) or "feature",
        harness=contract.harness,
    )


def end_session(project_rapid_dir: Path, run_id: str) -> None:
    """The run ended: `.rapid-os/session.json` and its tree snapshots go (H-35, H-75). The run, its evidence and its
    verdict stay in the ledger; `rapid status` shows it as the last run."""
    clear_session(project_rapid_dir)
    tree_fingerprint.discard_snapshots(project_rapid_dir, run_id)


def execute_abort(
    project_root: Path,
    project_rapid_dir: Path,
    *,
    reason: str | None = None,
) -> tuple[int, str]:
    """Execute porcelain `rapid abort` workflow."""
    sess = load_session(project_rapid_dir)
    if not sess or not sess.active_run_id:
        return 1, "RAPID1307 No active run session found (.rapid-os/session.json)."

    run_id = sess.active_run_id
    run_reg = RunRegistry(project_root, project_rapid_dir)
    try:
        current_state = run_reg.get_state(run_id)
        was_terminal = current_state.status.is_terminal
        if not was_terminal:
            cancelled = run_reg.transition_status(
                run_id,
                RunStatus.CANCELLED,
                reason=reason or "Aborted by rapid abort",
            )
            _record_closure(project_rapid_dir, cancelled)
    except Exception as exc:
        end_session(project_rapid_dir, run_id)
        return 1, f"Error aborting run '{run_id}': {exc}"

    end_session(project_rapid_dir, run_id)
    if was_terminal:
        # H-85: the run had already ended; abort cancelled nothing and must not say it did.
        try:
            reports = EvalRegistry(project_root, project_rapid_dir).list_reports(run_id)
        except Exception:  # the message must never turn a cleanup into an error
            reports = ()
        outcome = reports[-1].verdict.value.upper() if reports else current_state.status.value
        message = (
            tr("The run '{run_id}' already finished with {outcome}; only the session was cleaned (nothing was canceled). To undo what it integrated: git revert its commits and a new run (guide: docs/guides/undo-approval.md).").format(run_id=run_id, outcome=outcome)
        )
    else:
        message = tr("Run '{run_id}' canceled and session cleaned.").format(run_id=run_id)
    if sess.workspace_path:
        message += (
            tr(" The worktree \"{workspace_path}\" (branch rapid/{run_id}) is kept; if you no longer need it: git worktree remove \"{workspace_path}\". {UNINTEGRATED_FORCE_WARNING}").format(workspace_path=sess.workspace_path, run_id=run_id, UNINTEGRATED_FORCE_WARNING=tr(UNINTEGRATED_FORCE_WARNING))
        )
    return 0, message
