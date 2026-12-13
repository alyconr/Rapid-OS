"""Writes of the onboarding: the decisions, the documents and the application of both to the project.

Shared by `rapid setup` and `rapid init`, so both leave the same files. Nothing here calls
`sys.exit` or prints: every expected failure is a `SetupApplyError` with a RAPID code, and the
CLI decides how to report it.

Order of authority: a document's frontmatter says whether it is confirmed; `setup.json` is
updated in the same operation and never contradicts it.
"""

from __future__ import annotations

import json
import re
import shlex
import sys
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path
from typing import Mapping, Sequence

from rapid_os.adapters.setup_store import derive_state
from rapid_os.core.config import inspect_project_config_file, save_project_config
from rapid_os.core.context import compose_project_context
from rapid_os.core.filesystem import (
    ensure_path_within_root,
    safe_append_text,
    safe_copy_file,
    safe_write_text,
    resolve_child_path,
)
from rapid_os.core.identifiers import validate_identifier
from rapid_os.domain.agents import generate_agent_contexts
from rapid_os.domain.data_access import chosen_option, effective_stack, reconcile_data_access, resolve_choice
from rapid_os.domain.services import (
    COMPOSE_FILE_NAMES,
    DEFAULT_COMPOSE_FILE,
    ENV_EXAMPLE_FILE,
    ServiceInputError,
    active_conditions,
    check_stack_compatibility,
    merge_compose,
    merge_env_example,
    parse_services,
    render_compose,
    render_env_example,
    render_tech_stack,
    services_now,
    stack_language,
)
from rapid_os.domain.standard_stamp import stamp_standard, standard_state
from rapid_os.domain.security import (
    CI_WORKFLOW_PATH,
    ci_component_dirs,
    ci_language,
    ci_languages,
    ci_workflow_path,
    ci_workflow_state,
    effective_ai,
    has_api,
    is_ai_stack,
    render_ci_workflow,
    stamp_ci_workflow,
    render_security_standard,
    security_regions,
)
from rapid_os.domain.architecture import architecture_document, render_architecture_markdown, rules_for
from rapid_os.domain.stack_aliases import LEGACY_STACKS
from rapid_os.domain.catalog import (
    COMPONENTS,
    CUSTOM_STACK_ID,
    DOC_SITE_TOPOLOGY,
    GENERIC_STACK_ID,
    Catalog,
    SetupDocBank,
    build_generic_stack,
    macos_note,
    missing_custom_stack_sections,
)
from rapid_os.domain.project import ProjectModel
from rapid_os.domain.topology_guide import DYNAMIC_TOPOLOGIES, render_topology
from rapid_os.domain.project_docs import (
    DOC_SOURCES,
    LOST_CHARACTERS_MESSAGE,
    has_lost_characters,
    parse_doc_frontmatter,
    prepare_body,
    body_sha256,
    is_managed,
    mark_story_done,
    mark_story_open,
    bank_fingerprint,
    render_managed_doc,
    validate_doc_body,
    with_doc_status,
)
from rapid_os.orchestration.git import LINE_ENDINGS_RULE, run_git
from rapid_os.orchestration.session import git_trust_command, git_work_tree_state
from rapid_os.domain.setup import (
    ARCHETYPES,
    ARCHITECTURE_STYLES,
    DECIDED_BY,
    COMPONENT_ORDER,
    SETUP_DOC_ORDER,
    STACK_COMPONENTS,
    DocState,
    ResearchRecord,
    SetupAction,
    SetupActionKind,
    SetupState,
    SetupStateError,
    RESEARCH_TOOLS,
    StackChoice,
    merge_research,
    research_problem,
)
from rapid_os.core.i18n import N_, tr

DECISION_KEYS = (
    "stack", "topology", "archetype", "ai", "services", "data-access", "agents", "test-command", "architecture-style",
    "research-tools", "desktop-targets", "desktop-storage",
)
NO_RESEARCH_TOOLS = "none"
NO_TEST_COMMAND = "none"
AI_ANSWERS = {"yes": True, "y": True, "si": True, "sí": True, "true": True, "no": False, "n": False, "false": False}
SECURITY_TEMPLATE = ("security", "baseline.md")
BASELINE_TITLE = "# SECURITY: MANDATORY BASELINE"
# The title of the baseline written before it was in English: a security.md that carries it is still Rapid OS's.
LEGACY_BASELINE_TITLE = "# SEGURIDAD: BASE OBLIGATORIA"
MINIMAL_SECURITY_TITLE = "SECURITY STANDARD (MINIMAL)"
GITATTRIBUTES_BEGIN = "# RAPID-OS:BEGIN"
GITATTRIBUTES_END = "# RAPID-OS:END"
GITATTRIBUTES_NOTE = N_("Line endings rule added by Rapid OS: commit it in the first commit")
GITIGNORE_ENTRIES = (
    ".rapid-os/session.json",
    ".rapid-os/scratch/",
    ".rapid-os/backups/",
    # Tool artifacts: not writes of the project (see rapid_os.domain.file_changes).
    "__pycache__/",
    "*.pyc",
    ".pytest_cache/",
)


class SetupApplyError(ValueError):
    """An expected failure with a RAPID14xx code; `lines` are the full report lines."""

    def __init__(self, code: str, message: str, *, extra: Sequence[str] = ()):
        self.code = code
        self.lines = (f"{code} {message}", *extra)
        super().__init__("\n".join(self.lines))


def _fail(code: str, message: str) -> SetupApplyError:
    return SetupApplyError(code, message)


@dataclass(frozen=True)
class ApplyResult:
    written: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


# --- decisions (pure) -----------------------------------------------------------------------


def allowed_topologies(catalog: Catalog, stack_id: str) -> tuple[str, ...]:
    """Topologies a stack accepts; a stack outside the catalog accepts all but doc-site."""
    compatible = catalog.compatible_topologies(stack_id)
    if compatible is None:
        return tuple(t for t in catalog.topology_ids if t != DOC_SITE_TOPOLOGY)
    return compatible


def _identifier(value: str, label: str) -> str:
    try:
        return validate_identifier(value, label)
    except ValueError as exc:
        raise _fail("RAPID1413", str(exc)) from exc


@dataclass(frozen=True)
class StackResolution:
    """What `rapid setup set stack <id> [--component c]` fills: the stack of each component it covers."""

    stacks: dict[str, StackChoice]
    ai: bool = False
    notes: tuple[str, ...] = ()


def resolve_stack(
    stack_id: str, catalog: Catalog, *, component: str | None = None, topology: str | None = None
) -> StackResolution:
    """The components a stack id fills. A stack id of before the component catalog (`python-api`,
    `web-modern`...) maps to the stacks that replace it; `--component` restricts a stack that covers
    several components to one of them."""
    # A Markdown template without a sidecar is a stack of its own, even when its name is an old id.
    legacy = LEGACY_STACKS.get(stack_id) if stack_id not in catalog.sidecarless_stacks else None
    if legacy is not None:
        stacks = {
            c: StackChoice(sid, "catalog", legacy.profile if c == "frontend" else None)
            for c, sid in legacy.stacks.items()
        }
        covers = tuple(stacks)
        notes = (f"'{stack_id}' is a stack id of before the component catalog: it maps to {', '.join(f'{c} {s.id}' for c, s in stacks.items())}.",)
    elif stack_id == CUSTOM_STACK_ID:
        raise _fail(
            "RAPID1413",
            "The 'custom' stack comes from your own file: use 'rapid setup stack --custom --file -'.",
        )
    else:
        entry = catalog.stacks.get(stack_id)
        if entry is not None:
            source = "generic" if stack_id == GENERIC_STACK_ID else "catalog"
            covers = entry.covers or ((entry.component,) if entry.component else COMPONENTS)
        elif stack_id in catalog.sidecarless_stacks:
            source, covers = "custom", COMPONENTS
        else:
            known = sorted({*catalog.stacks, *catalog.sidecarless_stacks})
            raise _fail("RAPID1413", f"Unknown stack '{stack_id}'. Known stacks: {', '.join(known)}.")
        stacks = {c: StackChoice(stack_id, source) for c in covers}
        notes = ()
    if component is not None:
        if component not in COMPONENTS:
            raise _fail("RAPID1413", f"Unknown component '{component}'. Use one of: {', '.join(COMPONENTS)}.")
        if component not in stacks:
            raise _fail(
                "RAPID1413",
                f"Stack '{stack_id}' cannot fill the component '{component}'; it fills: {', '.join(covers)}.",
            )
        return StackResolution({component: stacks[component]}, bool(legacy and legacy.ai), notes)
    wanted = catalog.components_of(topology)
    # Legacy generic/custom choices made before a topology is known never implied a desktop client.
    if not wanted and component is None and len(covers) > 1:
        covers = tuple(c for c in covers if c != "desktop")
    fills = tuple(c for c in covers if c in wanted) or tuple(covers)
    return StackResolution({c: stacks[c] for c in fills}, bool(legacy and legacy.ai), notes)


def set_decision(
    state: SetupState,
    key: str,
    value: str | None,
    catalog: Catalog,
    agent_ids: Sequence[str],
    component: str | None = None,
    decided_by: str = "person",
    explored: bool = False,
) -> tuple[SetupState, tuple[str, ...]]:
    """Apply `rapid setup set <key> <value>` to the state. Returns the new state and notes.

    `decided_by` says who took a stack decision: the person, or the agent when the person delegated it.
    `explored`: the prototype already had an exploration session, so only `rapid prototype graduate` leaves it."""
    if key not in DECISION_KEYS:
        raise _fail("RAPID1413", f"Unknown setup key '{key}'. Use one of: {', '.join(DECISION_KEYS)}.")
    if decided_by not in DECIDED_BY:
        raise _fail("RAPID1413", f"Unknown value '{decided_by}' for --decided-by. Use one of: {', '.join(DECIDED_BY)}.")
    if decided_by != "person" and key not in ("stack", "data-access"):
        raise _fail("RAPID1413", "--decided-by only goes with 'rapid setup set stack <id>' or 'set data-access <id>'.")
    if value is None or not value.strip():
        raise _fail("RAPID1413", f"Missing value for 'rapid setup set {key}'.")
    value = value.strip()
    notes: list[str] = []

    if component is not None and key not in ("stack", "data-access"):
        raise _fail("RAPID1413", "--component only goes with 'rapid setup set stack <id>' or 'set data-access <id>'.")

    if key in ("desktop-targets", "desktop-storage"):
        from rapid_os.domain.setup import DESKTOP_STORAGE, DESKTOP_TARGETS

        if "desktop" not in state.stacks:
            raise _fail("RAPID1413", tr("Choose a desktop stack first."))
        if key == "desktop-targets":
            targets = tuple(t.strip() for t in value.split(","))
            if any(t not in DESKTOP_TARGETS for t in targets) or len(set(targets)) != len(targets):
                raise _fail("RAPID1413", tr("Choose distinct targets from windows, macos, linux."))
            return replace(state, desktop_targets=targets, finished=False), ()
        if value not in DESKTOP_STORAGE:
            raise _fail("RAPID1413", tr("Desktop storage must be none, files or sqlite."))
        return replace(state, desktop_storage=value, finished=False), ()

    if key == "data-access":
        try:
            target, choice = resolve_choice(state, catalog, value, component=component or "backend", decided_by=decided_by)
        except ValueError as exc:
            code, _, message = str(exc).partition(" ")
            raise _fail(code, message) from exc
        return replace(state, data_access={**state.data_access, target: choice}, finished=False), ()

    if key == "stack":
        stack_id = _identifier(value, "stack")
        resolution = resolve_stack(stack_id, catalog, component=component, topology=state.topology)
        taken = {c: replace(choice, decided_by=decided_by) for c, choice in resolution.stacks.items()}
        stacks = {**state.stacks, **taken}
        notes.extend(resolution.notes)
        topology = state.topology
        ids = {choice.id for choice in stacks.values()}
        macos = macos_note({choice.id for choice in taken.values()}, sys.platform)
        if macos:
            notes.append(macos)
        if topology is not None and not all(topology in allowed_topologies(catalog, sid) for sid in ids):
            notes.append(f"Topology '{topology}' does not fit stack '{stack_id}'; it is undecided again.")
            topology = None
        updated = replace(
            state,
            stacks=stacks,
            topology=topology,
            ai=True if resolution.ai else state.ai,
            finished=False,
        )
        services = state.services
        if services:
            try:
                check_stack_compatibility(services, updated.stack.id if updated.stack else None, catalog)
            except ServiceInputError:
                notes.append(f"The services do not fit stack '{stack_id}'; they are undecided again.")
                services = None
        reconciled, access_notes = reconcile_data_access(replace(updated, services=services), catalog)
        return reconciled, (*notes, *access_notes)

    if key == "topology":
        topology_id = _identifier(value, "topology")
        if topology_id not in catalog.topology_ids:
            raise _fail(
                "RAPID1413",
                f"Unknown topology '{topology_id}'. Known topologies: {', '.join(catalog.topology_ids)}.",
            )
        for decided in state.stack_ids:
            if topology_id not in allowed_topologies(catalog, decided):
                raise _fail(
                    "RAPID1402",
                    f"Stack '{decided}' and topology '{topology_id}' are incompatible. "
                    f"Compatible topologies: {', '.join(allowed_topologies(catalog, decided))}.",
                )
        return replace(state, topology=topology_id, finished=False), ()

    if key == "archetype":
        archetype = value.lower()
        if archetype not in ARCHETYPES:
            raise _fail("RAPID1413", f"Unknown archetype '{value}'. Use one of: {', '.join(ARCHETYPES)}.")
        if state.archetype == "prototype" and archetype != "prototype" and explored:
            raise _fail(
                "RAPID1461",
                "This prototype was already explored: it leaves the archetype only by graduating, which writes "
                "GRADUATION.md and reopens the documents. The person runs rapid prototype graduate in their terminal.",
            )
        updated = replace(state, archetype=archetype, finished=False)
        if archetype != "prototype":
            if state.archetype == "prototype" and state.architecture_style is None:
                # Leaving a prototype keeps its layers: migrating to modules is a decision of its own.
                updated = replace(updated, architecture_style="layered")
                return updated, (
                    tr((
                        "The architecture stays a layered monolith. To move to modular, the person runs rapid setup "
                        "set architecture-style modular in their terminal."
                    )),
                )
            return updated, ()
        # A prototype is discovered as it goes: only the brief (the hypothesis) is asked for.
        skipped = [d for d in SETUP_DOC_ORDER if d not in PROTOTYPE_DOCS and updated.doc(d).status == "pending"]
        for doc_id in skipped:
            updated = _with_doc(updated, doc_id, DocState("skipped", False, ""))
        if skipped:
            notes.append(
                tr((
                    "prototype: {skipped_list} are left skipped; the brief is the hypothesis. You can write them "
                    "whenever you want with rapid setup doc <id> --reopen."
                )).format(skipped_list=', '.join(skipped))
            )
        return updated, tuple(notes)

    if key == "architecture-style":
        style = value.lower()
        if style not in ARCHITECTURE_STYLES:
            raise _fail("RAPID1413", f"Unknown architecture style '{value}'. Use one of: {', '.join(ARCHITECTURE_STYLES)}.")
        if style == "modular" and state.archetype == "prototype":
            raise _fail(
                "RAPID1461",
                "A prototype stays a layered monolith. Graduate it first (rapid prototype graduate), then migrate.",
            )
        # The rule is rewritten by the command itself: the onboarding is not reopened.
        return replace(state, architecture_style=style), ()

    if key == "services":
        try:
            choices = parse_services(value, catalog)
            check_stack_compatibility(choices, state.stack.id if state.stack else None, catalog)
        except ServiceInputError as exc:
            raise _fail(exc.code, exc.message) from exc
        provider = state.stacks.get("baas")
        if provider is not None and any(choice.role == "database" for choice in choices):
            # Allowed (the person decides), but the app's data lives in the provider: say so.
            notes.append(
                tr((
                    "The provider {id} already gives the app's database: a separate database service is a second "
                    "data source. Keep it only if something outside the provider needs it."
                )).format(id=provider.id)
            )
        reconciled, access_notes = reconcile_data_access(replace(state, services=choices, finished=False), catalog)
        return reconciled, (*notes, *access_notes)

    if key == "ai":
        answer = value.strip().lower()
        if answer not in AI_ANSWERS:
            raise _fail("RAPID1413", f"Invalid value '{value}' for 'ai': use yes or no.")
        uses_ai = AI_ANSWERS[answer]
        if not uses_ai and is_ai_stack(state.stack_ids):
            notes.append(
                tr((
                    "The stack '{stack_ids_list}' is an AI stack: the security standard always includes the AI "
                    "section."
                )).format(stack_ids_list=', '.join(state.stack_ids))
            )
        return replace(state, ai=uses_ai, finished=False), tuple(notes)

    if key == "agents":
        agents: list[str] = []
        for part in value.split(","):
            agent = part.strip().lower()
            if not agent:
                continue
            if agent not in agent_ids:
                raise _fail("RAPID1413", f"Unknown agent '{agent}'. Use: {', '.join(agent_ids)}.")
            if agent not in agents:
                agents.append(agent)
        if not agents:
            raise _fail("RAPID1413", f"Missing agents. Use a comma-separated list of: {', '.join(agent_ids)}.")
        return replace(state, agents=tuple(agents), finished=False), ()

    if key == "research-tools":
        return replace(state, research_tools=parse_research_tools(value), finished=False), ()

    # test-command
    if value.lower() == NO_TEST_COMMAND:
        return replace(state, test_command=(), finished=False), ()
    try:
        command = tuple(shlex.split(value))
    except ValueError as exc:
        raise _fail("RAPID1413", f"Invalid test command: {exc}") from exc
    if not command:
        raise _fail("RAPID1413", "Missing test command (use 'none' for a project without one).")
    return replace(state, test_command=command, finished=False), ()


def parse_research_tools(value: str) -> tuple[str, ...]:
    """`context7,firecrawl`, one of them, or `none`."""
    if value.strip().lower() == NO_RESEARCH_TOOLS:
        return ()
    tools: list[str] = []
    for part in value.split(","):
        tool = part.strip().lower()
        if not tool:
            continue
        if tool not in RESEARCH_TOOLS:
            raise _fail(
                "RAPID1413",
                f"Unknown research tool '{tool}'. Use a comma-separated list of: {', '.join(RESEARCH_TOOLS)}, or none.",
            )
        if tool not in tools:
            tools.append(tool)
    if not tools:
        raise _fail("RAPID1413", f"Missing research tools. Use: {', '.join(RESEARCH_TOOLS)}, or none.")
    return tuple(tools)


REVIEW_NOTHING_LEFT = N_("Every draft is confirmed; there is nothing else to review")


def has_unconfirmed_drafts(state: SetupState) -> bool:
    return any(doc.status == "drafted" and not doc.confirmed for doc in state.docs.values())


def mark_drafts_reviewed(state: SetupState) -> SetupState:
    """`rapid setup review --done`: the person went through the drafts. Nothing is confirmed here:
    what they did not confirm one by one stays a draft.

    With no unconfirmed draft left (the person confirmed them all) there is nothing to record:
    the state is returned as it is, so the command succeeds without writing anything."""
    if not has_unconfirmed_drafts(state):
        return state
    return replace(state, drafts_reviewed=True)


def research_target_known(catalog: Catalog, subject: str, option_id: str) -> bool:
    """The option a research record names exists in the catalog: a stack, a service engine or a data access option."""
    if subject == "stack":
        return catalog.entry(option_id) is not None
    if subject == "service":
        return option_id in catalog.services
    return any(
        entry.data_access is not None and entry.data_access.option(option_id) is not None
        for entry in catalog.stacks.values()
    )


def record_research(
    state: SetupState,
    catalog: Catalog,
    *,
    subject: str,
    option_id: str,
    source: str,
    checked: str,
    result: str,
    note: str = "",
    component: str = "",
    today: "date | None" = None,
) -> SetupState:
    """Record what the agent checked online about one option. It only records: no decision changes or reopens."""
    try:
        record = ResearchRecord(subject=subject, id=option_id, source=source, checked=checked, result=result,
                                note=note.strip(), component=component or "")
    except SetupStateError as exc:
        raise _fail("RAPID1413", str(exc).split("research: ", 1)[-1]) from exc
    problem = research_problem(record, today=today or date.today())
    if problem:
        raise _fail("RAPID1413", problem)
    if not research_target_known(catalog, subject, option_id):
        raise _fail("RAPID1413", f"'{option_id}' is not a {subject.replace('_', ' ')} of the catalog.")
    return replace(state, research=merge_research(state.research, record))


def research_for(state: SetupState, subject: str, option_id: str, component: str = "") -> ResearchRecord | None:
    """The record of an option for a component, or the one recorded without a component."""
    exact = next((r for r in state.research if r.key == (subject, option_id, component)), None)
    return exact or next((r for r in state.research if r.key == (subject, option_id, "")), None)


def decided_options(state: SetupState) -> list[tuple[str, str, str]]:
    """(subject, id, component) of every catalog decision the agent could check online: the stacks, the services
    and the data access options."""
    options: list[tuple[str, str, str]] = []
    for component in COMPONENT_ORDER:
        choice = state.stacks.get(component)
        if choice is not None and choice.id not in (CUSTOM_STACK_ID, GENERIC_STACK_ID):
            options.append(("stack", choice.id, component))
    for service in state.services or ():
        if ("service", service.engine, "") not in options:
            options.append(("service", service.engine, ""))
    for component in sorted(state.data_access):
        options.append(("data_access", state.data_access[component].id, component))
    return options


def unverified_decisions(state: SetupState) -> list[dict[str, str]]:
    """The decisions without a research record. Listed at `rapid setup finish`; they never block it."""
    return [
        {"subject": subject, "id": option_id, **({"component": component} if component else {})}
        for subject, option_id, component in decided_options(state)
        if research_for(state, subject, option_id, component) is None
    ]


RESEARCH_SUBJECT_LABEL = {"stack": "stack", "service": "service", "data_access": "data access"}


def render_research_section(state: SetupState, catalog: Catalog) -> str:
    """`## Verification` of tech-stack.md: what was checked online, where and when, and what was not."""
    lines = []
    for subject, option_id, component in decided_options(state):
        where = f" ({component})" if component and subject != "service" else ""
        label = f"- `{option_id}`{where}, {RESEARCH_SUBJECT_LABEL[subject]}:"
        record = research_for(state, subject, option_id, component)
        if record is None:
            entry = catalog.entry(option_id) if subject == "stack" else None
            since = f" (catalog reviewed on {entry.checked})" if entry is not None and entry.checked else ""
            lines.append(f"{label} not verified{since}.")
        elif record.result == "matches":
            lines.append(f"{label} matches its official source ({record.checked}, {record.source}).")
        else:
            lines.append(f"{label} differs from its official source ({record.checked}, {record.source}): {record.note}")
    if not lines:
        return ""
    return (
        "## Verification\n"
        "What the agent checked online before deciding (`rapid setup research`). What says «not verified» rests "
        "only on the Rapid OS catalog.\n" + "\n".join(lines) + "\n"
    )


RESEARCH_HEADING = "## Verification"
# The heading of the section before tech-stack.md was in English: it is rewritten as the new one.
LEGACY_RESEARCH_HEADING = "## Verificación"
UNVERIFIED_NOTE = N_(
    "Decisions not verified online (they rest only on the catalog; record them with 'rapid setup research')"
)


def refresh_research_section(rapid_dir: Path, state: SetupState, catalog: Catalog) -> bool:
    """Rewrite only the `## Verification` section of an existing tech-stack.md (the rest of the file is the
    person's and stays as it is). Returns True when the file changed; a missing file is left alone."""
    target = Path(rapid_dir) / "standards" / "tech-stack.md"
    try:
        text = target.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    lines = text.replace("\r\n", "\n").split("\n")
    start = next(
        (i for i, line in enumerate(lines) if line.strip() in (RESEARCH_HEADING, LEGACY_RESEARCH_HEADING)), None
    )
    if start is None:
        if not state.research:
            return False  # a file without the section and nothing checked: the person's file stays as it is
        kept = lines
    else:
        end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
        kept = lines[:start] + lines[end:]
    body = "\n".join(kept).strip("\n")
    section = render_research_section(state, catalog).rstrip("\n")
    updated = (body + "\n\n" + section if section else body) + "\n"
    if updated == text:
        return False
    safe_write_text(target, updated, encoding="utf-8", backup=True, create_parents=True)
    return True


def ensure_finishable(action: SetupAction) -> None:
    """RAPID1407 unless every decision is taken (the next action is `finish` or `done`)."""
    if action.kind in (SetupActionKind.FINISH, SetupActionKind.DONE):
        return
    command = " ".join(action.payload.get("command", ()))
    hint = f" Next: {command}" if command else ""
    raise _fail("RAPID1407", f"Setup cannot finish: the decision '{action.kind.value}' is still open.{hint}")


# --- custom stack ---------------------------------------------------------------------------


def write_custom_stack(
    rapid_dir: Path, state: SetupState, catalog: Catalog, text: str
) -> SetupState:
    """Store the tech-stack.md the harness wrote (it needs Runtime, Framework and Testing)."""
    body = prepare_body(text)
    if not body:
        raise _fail("RAPID1413", "The custom stack is empty.")
    missing = missing_custom_stack_sections(body)
    if missing:
        raise _fail(
            "RAPID1409",
            f"The custom tech-stack.md is missing the section(s): {', '.join(missing)} "
            "(a '## ' heading or a '- **Name:**' line for each of Runtime, Framework and Testing).",
        )
    safe_write_text(Path(rapid_dir) / "standards" / "tech-stack.md", body, encoding="utf-8", backup=True)
    topology = state.topology
    if topology is not None and topology not in allowed_topologies(catalog, CUSTOM_STACK_ID):
        topology = None
    custom = StackChoice(CUSTOM_STACK_ID, "custom")
    return replace(
        state, stacks={c: custom for c in STACK_COMPONENTS if c != "desktop" or "desktop" in catalog.components_of(topology)}, topology=topology, data_access={}, finished=False
    )


# --- documents ------------------------------------------------------------------------------


def _doc_path(project_root: Path, bank: SetupDocBank) -> Path:
    try:
        return ensure_path_within_root(project_root, Path(project_root) / bank.file)
    except ValueError as exc:
        raise _fail("RAPID1413", str(exc)) from exc


def _read_existing(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8") if path.is_file() else None
    except (OSError, UnicodeDecodeError):
        return ""  # it exists but is not ours to read: treat it as someone's content


def _with_doc(state: SetupState, doc_id: str, doc: DocState) -> SetupState:
    return replace(state, docs={**state.docs, doc_id: doc})


def write_doc(
    project_root: Path,
    state: SetupState,
    bank: SetupDocBank,
    *,
    source: str,
    text: str,
    replace_existing: bool = False,
) -> SetupState:
    """Write `docs/<FILE>.md` with frontmatter. provided => confirmed, drafted => draft."""
    if source not in DOC_SOURCES:
        raise _fail("RAPID1413", f"Invalid source '{source}'. Use one of: {', '.join(DOC_SOURCES)}.")
    body = prepare_body(text)
    if not body:
        raise _fail("RAPID1413", f"The body of '{bank.id}' is empty.")
    if source == "drafted":
        # What a person provides is stored as is; what the agent drafts must fit the bank.
        if has_lost_characters(body):
            raise _fail("RAPID1415", tr(LOST_CHARACTERS_MESSAGE))
        issues = validate_doc_body(body, bank, active_conditions(state.services, state.stacks))
        if issues:
            raise SetupApplyError(
                issues[0].code,
                issues[0].message,
                extra=[f"{issue.code} {issue.message}" for issue in issues[1:]],
            )
    path = _doc_path(project_root, bank)
    existing = _read_existing(path)
    if source == "drafted" and not replace_existing and existing is not None and existing.strip():
        fields, _body = parse_doc_frontmatter(existing)
        if not (is_managed(fields, bank.id) and fields["source"] == "drafted"):
            raise _fail(
                "RAPID1405",
                f"{bank.file} already holds content from a person; a draft would replace it. "
                "Pass --replace to do it (the previous file is kept as .bak).",
            )
    status = "confirmed" if source == "provided" else "draft"
    rendered = render_managed_doc(bank.id, source, status, body)
    previous_fields, _previous_body = parse_doc_frontmatter(existing or "")
    if is_managed(previous_fields, bank.id) and previous_fields["source"] == "drafted":
        # An agent's draft: its previous copy must not reach the first commit.
        _write_doc_text(project_root, path, rendered)
    else:
        # What a person wrote keeps its copy in sight, beside the document.
        safe_write_text(path, rendered, encoding="utf-8", backup=True)
    doc = DocState(source, source == "provided", body_sha256(body))
    new_state = _with_doc(state, bank.id, doc)
    # A new draft is something the person has not seen yet: the review is due again.
    return replace(new_state, drafts_reviewed=False) if source == "drafted" else new_state


def import_legacy_business(
    project_root: Path, rapid_dir: Path, state: SetupState, bank: SetupDocBank, *, replace_existing: bool = False
) -> SetupState:
    """Import `standards/business.md` as a provided doc; the original is not touched."""
    if bank.id != "business":
        raise _fail("RAPID1413", "--from-legacy only applies to the 'business' document.")
    legacy = Path(rapid_dir) / "standards" / "business.md"
    text = _read_existing(legacy)
    if text is None or not text.strip():
        raise _fail("RAPID1413", "There is no .rapid-os/standards/business.md with content to import.")
    if not replace_existing and (Path(project_root) / bank.file).exists():
        raise _fail("RAPID1413", f"{bank.file} already exists. Pass --replace to import over it.")
    return write_doc(project_root, state, bank, source="provided", text=text, replace_existing=True)


def _write_doc_text(project_root: Path, path: Path, text: str) -> None:
    """Rewrite a document whose previous content is ours (a new status, or a draft replacing a draft): the previous
    copy goes to `.rapid-os/backups/` (ignored by git), not to `docs/<name>.md.<n>.bak`, which would reach the first
    commit. Content from a person keeps its copy beside the document (see `write_doc`)."""
    from rapid_os.adapters.agents.base import AGENT_BACKUP_DIR, AGENT_BACKUPS_KEPT

    safe_write_text(
        path,
        text,
        encoding="utf-8",
        backup=True,
        backup_dir=Path(project_root) / AGENT_BACKUP_DIR,
        keep_backups=AGENT_BACKUPS_KEPT,
    )


def confirm_doc(project_root: Path, state: SetupState, bank: SetupDocBank) -> SetupState:
    """A person confirms a draft: only `status` changes, the body is not touched."""
    path = _doc_path(project_root, bank)
    existing = _read_existing(path)
    fields, _body = parse_doc_frontmatter(existing or "")
    if not is_managed(fields, bank.id):
        raise _fail("RAPID1413", f"There is no document written by rapid in {bank.file} to confirm.")
    if fields.get("status") != "confirmed":
        _write_doc_text(project_root, path, with_doc_status(existing, "confirmed"))
    return _with_doc(state, bank.id, DocState(fields["source"], True, fields.get("sha256", ""), bank_fingerprint(bank)))


def skip_doc(project_root: Path, state: SetupState, bank: SetupDocBank) -> SetupState:
    existing = _read_existing(_doc_path(project_root, bank))
    fields, _body = parse_doc_frontmatter(existing or "")
    if is_managed(fields, bank.id):
        raise _fail(
            "RAPID1413",
            f"{bank.file} is already written; rapid never deletes it. Edit it or write it again instead of skipping.",
        )
    return _with_doc(state, bank.id, DocState("skipped", False, ""))


def reopen_doc(project_root: Path, state: SetupState, bank: SetupDocBank) -> SetupState:
    """skipped => pending; a confirmed draft => draft again (the person must review it again)."""
    current = state.doc(bank.id)
    if current.status == "skipped":
        return _with_doc(state, bank.id, DocState())
    path = _doc_path(project_root, bank)
    existing = _read_existing(path)
    fields, _body = parse_doc_frontmatter(existing or "")
    if is_managed(fields, bank.id):
        if fields["source"] == "provided":
            raise _fail(
                "RAPID1413",
                f"{bank.file} was provided by a person; write it again with 'rapid setup doc {bank.id} --source provided'.",
            )
        if fields.get("status") == "confirmed":
            _write_doc_text(project_root, path, with_doc_status(existing, "draft"))
        reopened = _with_doc(state, bank.id, DocState("drafted", False, fields.get("sha256", "")))
        return replace(reopened, drafts_reviewed=False)
    return state  # pending already: nothing to reopen


# --- application to the project -------------------------------------------------------------


def project_has_standards(rapid_dir: Path, config_file: Path) -> bool:
    """True when the project can already have agent files: standards plus agents in the config."""
    standards = Path(rapid_dir) / "standards"
    if not (standards / "tech-stack.md").is_file():
        return False
    result = inspect_project_config_file(config_file)
    tools = result.config.get("tools") if result.is_valid and Path(config_file).exists() else None
    return bool(tools)


def regenerate_agent_context(project_root: Path, rapid_dir: Path, config_file: Path) -> tuple[str, ...]:
    """Recompile the standards and rewrite the agent files for the configured tools."""
    result = inspect_project_config_file(config_file)
    warnings = ()
    if not result.is_valid:
        warnings = (tr("Invalid configuration in {config_file} ({status}): {error}").format(config_file=config_file, status=result.status, error=result.error),)
    full_context = compose_project_context(rapid_dir, project_root)
    generate_agent_contexts(full_context, result.config.get("tools", []), project_root)
    return warnings


@dataclass(frozen=True)
class GitSetup:
    """What `ensure_git_repository` did: a note when it created the repository, a warning when
    git is missing, neither when the folder already is inside one."""

    note: str | None = None
    warning: str | None = None


DEFAULT_GIT_BRANCH = "main"
GIT_MISSING_WARNING = N_("Install git: Rapid OS runs need it to observe the changes")


def ensure_git_repository(project_root: Path) -> GitSetup:
    """Give the project a git repository, because Rapid OS observes a run's changes with git.

    Nothing happens inside an existing work tree (a parent repository counts: repositories are
    never nested). Otherwise `git init`, then `symbolic-ref HEAD` to the branch before the first
    commit (it works on every git version, unlike `git init -b`). It makes no commit. Without
    git installed it only warns: the onboarding does not fail.
    """
    root = Path(project_root)
    state = git_work_tree_state(root)
    if state == "inside":
        return GitSetup()
    if state == "missing":
        return GitSetup(warning=tr(GIT_MISSING_WARNING))
    if state == "untrusted":
        # There is a repository git does not trust: `git init` would not fix it.
        return GitSetup(
            warning=tr("git does not trust this folder (dubious ownership). Run: {value}").format(value=git_trust_command(root))
        )
    # Always `main`, whatever `init.defaultBranch` says: Git for Windows and the harness sandbox user
    # may carry `master` in a config the person never chose, and the runs' branches start from `main`.
    branch = DEFAULT_GIT_BRANCH
    try:
        # `-c` keeps `git init` from reading any `init.defaultBranch` of the machine.
        init = run_git(root, "-c", f"init.defaultBranch={branch}", "init", "-q")
        if init.returncode != 0:
            detail = init.stderr.strip() or tr("git init failed")
            return GitSetup(warning=tr("The git repository could not be created ({detail})").format(detail=detail))
        head = run_git(root, "symbolic-ref", "HEAD", f"refs/heads/{branch}")
    except OSError:
        return GitSetup(warning=tr(GIT_MISSING_WARNING))
    if head.returncode != 0:
        # The repository exists: say what was created and what failed, not "could not create".
        detail = head.stderr.strip() or tr("git symbolic-ref HEAD failed")
        return GitSetup(
            warning=(
                tr((
                    "The git repository was created (git init), but the branch {branch} could not be set ({detail}); "
                    "HEAD stayed on the branch git chose"
                )).format(branch=branch, detail=detail)
            )
        )
    return GitSetup(
        note=tr("Git repository created on the branch {branch} (Rapid OS observes the changes with git)").format(branch=branch)
    )


def stack_gitignore_entries(state: SetupState, catalog: Catalog) -> list[str]:
    """What the decided stacks generate or install (`node_modules/`, `.next/`, `.venv/`...), without repeats."""
    entries: list[str] = []
    for stack_id in state.stack_ids:
        entry = catalog.stacks.get(stack_id)
        for item in entry.gitignore if entry is not None else ():
            if item not in entries:
                entries.append(item)
    return entries


def update_gitignore(project_root: Path, extra: Sequence[str] = (), *, create: bool = False) -> list[str]:
    """Append the session, scratch and stack entries to `.gitignore`. Returns what was added.

    An existing file only gets what is missing. A missing file is not created (that is the person's call;
    the services of an empty repository do write one for `.env`, and then this adds the stack's entries)."""
    path = Path(project_root) / ".gitignore"
    if not path.exists() and not create:
        return []
    wanted = [*GITIGNORE_ENTRIES, *(item for item in extra if item not in GITIGNORE_ENTRIES)]
    try:
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        lines = [line.strip() for line in text.splitlines()]
        missing = [
            entry
            for entry in wanted
            if entry not in lines and entry.rstrip("/") not in lines
        ]
        if missing:
            body = ("\n" if text and not text.endswith("\n") else "") + ("\n" if text else "")
            safe_append_text(path, body + "\n".join(missing) + "\n", encoding="utf-8")
        return missing
    except (OSError, UnicodeDecodeError):
        return []


def update_gitattributes(project_root: Path) -> bool:
    """Create `.gitattributes` or add a managed block to it: git must not change the bytes of `.rapid-os/`.

    Only what lies between the markers is ours. Without markers, a rule the person wrote by hand is enough and the
    block is not added. Returns whether the file changed. A file that cannot be written is
    not fatal: `rapid doctor` keeps reporting the missing rule (RAPID1436)."""
    path = Path(project_root) / ".gitattributes"
    block = f"{GITATTRIBUTES_BEGIN}\n{LINE_ENDINGS_RULE}\n{GITATTRIBUTES_END}\n"
    try:
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        begin, end = text.find(GITATTRIBUTES_BEGIN), text.find(GITATTRIBUTES_END)
        if begin != -1 and end > begin:
            after = end + len(GITATTRIBUTES_END)
            current = text[begin:after] + "\n"
            if current == block:
                return False
            safe_write_text(path, text[:begin] + block.rstrip("\n") + text[after:], encoding="utf-8")
            return True
        if any(line.strip() == LINE_ENDINGS_RULE for line in text.splitlines()):
            return False  # The person already added the rule by hand (as RAPID1436 tells them): it is satisfied.
        separator = ("\n" if not text.endswith("\n") else "") + "\n" if text else ""
        safe_append_text(path, separator + block, encoding="utf-8")
        return True
    except (OSError, UnicodeDecodeError):
        return False


def _copy_template(source: Path, target: Path, label: str) -> None:
    try:
        safe_copy_file(source, target, backup=True)
    except (OSError, ValueError) as exc:
        raise _fail("RAPID1413", tr("Could not copy {label}: {exc}").format(label=label, exc=exc)) from exc


ARCHITECTURE_TEMPLATE = "modular-monolith.md"
# A `prototype` starts as a layered monolith; `mvp` can migrate it to the modular one.
LAYERED_ARCHITECTURE_TEMPLATE = "layered-monolith.md"


# The only document a `prototype` asks for: the brief, written as the hypothesis.
PROTOTYPE_DOCS = ("brief",)


def architecture_style(state: SetupState) -> str:
    """The style the person chose; without one, `layered` for a `prototype` and `modular` otherwise."""
    if state.architecture_style is not None:
        return state.architecture_style
    return "layered" if state.archetype == "prototype" else "modular"


def _write_architecture_pair(template: Path, arch_md: Path, arch_json: Path, stacks: dict, style: str) -> None:
    """`architecture.md` from `template` and `architecture.json`, both in `style`; the previous copies as .bak."""
    try:
        body = template.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise _fail("RAPID1413", tr("Could not read the architecture rule: {exc}").format(exc=exc)) from exc
    safe_write_text(arch_md, render_architecture_markdown(body, rules_for(stacks, style)),
                    encoding="utf-8", backup=True, create_parents=True)
    safe_write_text(arch_json, json.dumps(architecture_document(stacks, style), indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8", backup=True, create_parents=True)


def rewrite_architecture(rapid_dir: Path, templates_dir: Path, state: SetupState) -> tuple[str, ...]:
    """`rapid setup set architecture-style`: rewrite the rule in the style of `state` (previous copies as .bak).
    Returns the files written; none when the stacks have no architecture rule."""
    style = architecture_style(state)
    stacks = {c: choice.id for c, choice in state.stacks.items()}
    if not architecture_document(stacks, style):
        return ()
    name = LAYERED_ARCHITECTURE_TEMPLATE if style == "layered" else ARCHITECTURE_TEMPLATE
    try:
        template = resolve_child_path(Path(templates_dir) / "architecture", name, single_segment=True)
    except ValueError as exc:
        raise _fail("RAPID1413", tr("Could not read the architecture rule: {exc}").format(exc=exc)) from exc
    if not template.is_file():
        raise _fail("RAPID1413", tr("templates/architecture/{name} was not found.").format(name=name))
    standards = Path(rapid_dir) / "standards"
    _write_architecture_pair(template, standards / "architecture.md", standards / "architecture.json", stacks, style)
    return (".rapid-os/standards/architecture.md", ".rapid-os/standards/architecture.json")


def _layout_on_disk(path: Path) -> str:
    """The layout of the `architecture.json` on disk: `modular` unless its first rule says `layered`."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return "modular"
    if isinstance(data, dict) and isinstance(data.get("rules"), list) and data["rules"]:
        data = data["rules"][0]
    return data.get("layout", "modular") if isinstance(data, dict) else "modular"
_STACK_SECTION_HEADING = "## Structure per stack"


def is_rapid_security(path: Path) -> bool:
    """True when `security.md` is one Rapid OS generated: the baseline or the minimal standard."""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    return any(title in text for title in (BASELINE_TITLE, LEGACY_BASELINE_TITLE, MINIMAL_SECURITY_TITLE))


def services_stack_entry(state: SetupState, catalog: Catalog):
    """The catalog entry of the stack the services are judged against: the project's primary stack, with the
    client of the data access option chosen (sync SQLAlchemy does not connect through asyncpg)."""
    return effective_stack(catalog.entry(state.stack.id), state) if state.stack else None


def _services_text(text: str, stack_id: str, state: SetupState, catalog: Catalog) -> str:
    """Rewrite the database lines of a stack's `tech-stack.md` from the services decision."""
    entry = catalog.entry(stack_id)
    if state.services is None or not catalog.services or (entry is not None and entry.service_roles == ()):
        return text  # undecided (`rapid init`), no catalog, or a static site: the template stays as it is
    return render_tech_stack(
        text,
        stack_language(catalog, stack_id),
        state.services,
        catalog,
        effective_stack(entry, state),
        chosen_option(state, catalog),
    )


def choice_component(state: SetupState, stack_id: str) -> str | None:
    """The first component the stack was chosen for."""
    return next((c for c in COMPONENT_ORDER if (s := state.stacks.get(c)) and s.id == stack_id), None)


def _has_separate_backend(state: SetupState, stack_id: str) -> bool:
    backend = state.stacks.get("backend")
    return backend is not None and backend.id != stack_id


def detect_python_version(project_root: Path) -> tuple[str, str]:
    """`(major.minor, where it came from)`: `.python-version`, `requires-python`, else this interpreter."""
    import re
    import sys

    root = Path(project_root)
    for relative in ("backend/.python-version", ".python-version"):
        try:
            match = re.match(r"\s*(\d+\.\d+)", (root / relative).read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            match = None
        if match:
            return match.group(1), relative
    for relative in ("backend/pyproject.toml", "pyproject.toml"):
        try:
            text = (root / relative).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        match = re.search(r"requires-python\s*=\s*[\"']\s*(?:>=|==|~=|\^)?\s*(\d+\.\d+)", text)
        if match:
            return match.group(1), f"{relative} (requires-python)"
    return f"{sys.version_info.major}.{sys.version_info.minor}", "the Python that runs Rapid OS"


def python_runtime(project_root: Path) -> str:
    """The text after `Python ` in `tech-stack.md`: the version and where it was taken from, explicit."""
    version, source = detect_python_version(project_root)
    return f"{version} (taken from {source}; edit this line if the project targets another version)"


def render_tech_stack_file(
    state: SetupState,
    catalog: Catalog,
    templates_dir: Path,
    *,
    model: ProjectModel,
    scanned: bool,
    project_root: Path | None = None,
) -> str | None:
    """The whole `tech-stack.md` of the decided stacks (one block each, the backend's first), or None
    when a stack the person wrote is among them (its file is the person's)."""
    blocks: list[str] = []
    primary = state.stack.id if state.stack else None
    for stack_id in state.stack_ids:
        choice = next(c for comp in COMPONENT_ORDER if (c := state.stacks.get(comp)) and c.id == stack_id)
        if stack_id == CUSTOM_STACK_ID:
            return None
        entry = catalog.stacks.get(stack_id)
        if stack_id == GENERIC_STACK_ID and (entry is None or not (templates_dir / "stacks" / f"{entry.template}.md").exists()):
            block = build_generic_stack(model, scanned=scanned).rstrip("\n")
        elif entry is not None or stack_id in catalog.sidecarless_stacks:
            try:
                template = resolve_child_path(
                    templates_dir / "stacks", f"{entry.template if entry is not None else _identifier(stack_id, 'stack')}.md"
                )
            except ValueError as exc:
                raise _fail("RAPID1413", str(exc)) from exc
            if not template.is_file():
                raise _fail("RAPID1413", tr("Stack template not found: {stack_id} ({template})").format(stack_id=stack_id, template=template))
            block = template.read_text(encoding="utf-8").rstrip("\n")
            if "{python_version}" in block:
                block = block.replace("{python_version}", python_runtime(project_root if project_root is not None else Path.cwd()))
            if choice_component(state, stack_id) == "frontend" and _has_separate_backend(state, stack_id):
                # The topology forbids the frontend from touching the database: it is the backend's.
                block = "\n".join(line for line in block.split("\n") if not line.startswith("- **Database:**"))
            fragments = []
            if state.ai:
                fragments.append(template.with_name(f"{template.stem}.ai.md"))
            if choice.profile:
                fragments.append(template.with_name(f"{template.stem}.{choice.profile}.md"))
            for fragment in fragments:
                if fragment.is_file():
                    block += "\n" + fragment.read_text(encoding="utf-8").strip("\n")
            if stack_id == primary:
                block = _services_text(block, stack_id, state, catalog)
        else:
            raise _fail("RAPID1413", tr("Stack template not found: {stack_id}").format(stack_id=stack_id))
        components = [c for c in COMPONENT_ORDER if state.stacks.get(c) and state.stacks[c].id == stack_id]
        marker = " ".join(f"{c}={stack_id}" for c in components)
        by_agent = [c for c in components if state.stacks[c].decided_by == "agent"]
        if by_agent:
            # The person delegated the choice: say so where the agent reads it, and keep it derivable.
            marker += " " + " ".join(f"decided_by.{c}=agent" for c in by_agent)
            block += (
                f"\n- **Decision:** the agent chose `{stack_id}` for {', '.join(by_agent)} because the person delegated "
                f"it; it is not a confirmed decision. Change it with `rapid setup set stack <id> --component {by_agent[0]}`."
            )
        blocks.append(f"{block}\n<!-- rapid-stack: {marker} -->")
    research = render_research_section(state, catalog)
    if research:
        blocks.append(research.rstrip("\n"))
    return "\n\n".join(blocks) + "\n"


def find_compose_file(project_root: Path) -> Path | None:
    for name in COMPOSE_FILE_NAMES:
        if (Path(project_root) / name).is_file():
            return Path(project_root) / name
    return None


def planned_local_environment(
    project_root: Path, state: SetupState, catalog: Catalog, scan_model: ProjectModel | None = None
) -> list[str]:
    """The files `setup finish` is going to write for the `@now` services (empty repository only)."""
    from rapid_os.domain.scanner import is_empty_repository

    if not services_now(state.services) or find_compose_file(project_root) is not None:
        return []
    if not is_empty_repository(Path(project_root)):
        return []
    return [DEFAULT_COMPOSE_FILE, ENV_EXAMPLE_FILE]


def _ensure_env_ignored(project_root: Path) -> None:
    path = Path(project_root) / ".gitignore"
    try:
        lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    except (OSError, UnicodeDecodeError):
        return
    if ".env" in (line.strip() for line in lines):
        return
    body = "\n".join(lines).rstrip("\n")
    safe_write_text(path, (body + "\n" if body else "") + ".env\n", encoding="utf-8", backup=False)


def write_local_environment(
    project_root: Path, state: SetupState, catalog: Catalog, scan_model: ProjectModel | None = None
) -> tuple[list[str], list[str]]:
    """`compose.yaml`, `.env.example` and `.env` in `.gitignore` for the `@now` services.

    Rapid OS writes them, not the agent. In an empty repository they are created; where a compose
    file already exists only the missing `@now` services are added (and the missing variables), and
    nothing that is there changes: a compose file it cannot read as YAML is left alone with a warning.
    Returns the files written (relative paths) and the warnings."""
    root = Path(project_root)
    choices = state.services or ()
    if not services_now(choices) or not catalog.services:
        return [], []
    languages = scan_model.values("language") if scan_model is not None else ()
    language = stack_language(catalog, state.stack.id if state.stack else None, ci_language_or_default(state, languages))
    stack = services_stack_entry(state, catalog)
    written: list[str] = []
    warnings: list[str] = []
    compose = find_compose_file(root)
    if compose is None:
        if not planned_local_environment(root, state, catalog, scan_model):
            return [], []
        safe_write_text(root / DEFAULT_COMPOSE_FILE, render_compose(choices, catalog), encoding="utf-8", backup=False)
        written.append(DEFAULT_COMPOSE_FILE)
    else:
        try:
            existing = compose.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return [], [f"No se pudo leer {compose.name}: Rapid OS no lo toca."]
        merged = merge_compose(existing, choices, catalog)
        if merged.warning:
            return [], [f"{compose.name}: {merged.warning}"]
        if not merged.added:
            return [], []
        safe_write_text(compose, merged.text, encoding="utf-8", backup=True)
        written.append(compose.name)
    env_path = root / ENV_EXAMPLE_FILE
    if env_path.is_file():
        try:
            current = env_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            current = None
        if current is not None:
            updated = merge_env_example(current, choices, catalog, language, stack)
            if updated != current:
                safe_write_text(env_path, updated, encoding="utf-8", backup=True)
                written.append(ENV_EXAMPLE_FILE)
    else:
        safe_write_text(env_path, render_env_example(choices, catalog, language, stack), encoding="utf-8", backup=False)
        written.append(ENV_EXAMPLE_FILE)
    _ensure_env_ignored(root)
    return written, warnings


def write_baas_environment(project_root: Path, state: SetupState) -> list[str]:
    """`.env.example` with the variables of the BaaS provider's local environment (no real secrets).

    Created in an empty repository; where the file exists only the missing variables are added."""
    from rapid_os.domain.baas import ENV_EXAMPLE_FILE as env_name
    from rapid_os.domain.baas import merge_env, render_env
    from rapid_os.domain.scanner import is_empty_repository

    provider = state.stacks.get("baas")
    if provider is None or provider.id not in ("supabase", "firebase"):
        return []
    frontend = state.stacks.get("frontend")
    frontend_id = frontend.id if frontend is not None else None
    root = Path(project_root)
    path = root / env_name
    if path.is_file():
        try:
            current = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return []
        updated = merge_env(current, provider.id, frontend_id)
        if updated == current:
            return []
        safe_write_text(path, updated, encoding="utf-8", backup=True)
    elif is_empty_repository(root):
        safe_write_text(path, render_env(provider.id, frontend_id), encoding="utf-8", backup=False)
    else:
        return []
    _ensure_env_ignored(root)
    return [env_name]


def ci_language_or_default(state: SetupState, languages) -> str:
    """The language of the connection URLs for a stack the catalog does not know (generic, custom)."""
    return ci_language(state.stack.id if state.stack else None, languages) or "typescript"


def _write_coding_rules(
    templates_dir: Path, standards: Path, archetype: str, backup_dir: Path | None = None
) -> list[Path]:
    """Copy the archetype's coding rules (with backup). Returns the files written.

    With a `backup_dir` the previous copy goes there (at most `AGENT_BACKUPS_KEPT` of it) instead of
    next to the file, so `standards/` keeps only what the agent reads."""
    try:
        archetype_dir = resolve_child_path(templates_dir / "archetypes", archetype, single_segment=True)
        rules_src = resolve_child_path(archetype_dir, "coding-rules.md", single_segment=True)
    except ValueError as exc:
        raise _fail("RAPID1413", str(exc)) from exc
    if not rules_src.exists():
        return []
    try:
        body = stamp_standard(rules_src.read_text(encoding="utf-8"), "coding-rules")
    except (OSError, UnicodeDecodeError) as exc:
        raise _fail("RAPID1413", tr("The coding rules could not be copied: {exc}").format(exc=exc)) from exc
    if backup_dir is not None:
        safe_write_text(
            standards / "coding-rules.md", body, encoding="utf-8", backup=True, backup_dir=backup_dir,
            keep_backups=_backups_kept(),
        )
    else:
        try:
            safe_write_text(standards / "coding-rules.md", body, encoding="utf-8", backup=True, create_parents=True)
        except (OSError, ValueError) as exc:
            raise _fail("RAPID1413", tr("The coding rules could not be copied: {exc}").format(exc=exc)) from exc
    return [standards / "coding-rules.md"]


def _backups_kept() -> int:
    from rapid_os.adapters.agents.base import AGENT_BACKUPS_KEPT

    return AGENT_BACKUPS_KEPT


def _service_engines(state: SetupState) -> tuple[str, ...]:
    """The engines of the decided services (`database:mongodb` -> `mongodb`): the baseline depends on them."""
    return tuple(choice.engine for choice in (state.services or ()))


def _write_security(
    templates_dir: Path,
    standards: Path,
    archetype: str,
    stack_id: "str | Sequence[str]",
    uses_ai: bool,
    backup_dir: Path | None = None,
    engines: Sequence[str] = (),
) -> tuple[Path | None, str | None]:
    """`standards/security.md`: the security baseline at the archetype's level (with backup).

    Returns the file written and a warning when the baseline template is missing and the minimal
    standard (which `rapid start hardening` requires) stands in."""
    target = standards / "security.md"
    try:
        baseline = resolve_child_path(templates_dir / SECURITY_TEMPLATE[0], SECURITY_TEMPLATE[1], single_segment=True)
        minimal = resolve_child_path(templates_dir / "archetypes", "default-security.md", single_segment=True)
    except ValueError as exc:
        raise _fail("RAPID1413", str(exc)) from exc
    if baseline.is_file():
        try:
            body = render_security_standard(
                baseline.read_text(encoding="utf-8"), archetype=archetype, stack_id=stack_id, ai=uses_ai,
                engines=engines,
            )
        except (OSError, UnicodeDecodeError) as exc:
            raise _fail("RAPID1413", tr("Could not read the security baseline: {exc}").format(exc=exc)) from exc
        body = stamp_standard(body, "security")
        if backup_dir is not None:
            safe_write_text(
                target, body, encoding="utf-8", create_parents=True, backup=True, backup_dir=backup_dir,
                keep_backups=_backups_kept(),
            )
        else:
            safe_write_text(target, body, encoding="utf-8", backup=True, create_parents=True)
        return target, None
    if not target.exists() and minimal.is_file():
        _copy_template(minimal, target, tr("the minimal security standard"))
        return target, (
            tr("templates/{value}/{value2} was not found: the minimal security standard was used.").format(value=SECURITY_TEMPLATE[0], value2=SECURITY_TEMPLATE[1])
        )
    return None, None


def refresh_archetype_files(
    project_root: Path, rapid_dir: Path, config_file: Path, templates_dir: Path, state: SetupState
) -> tuple[str, ...]:
    """`rapid setup set archetype <x> --refresh`: regenerate `security.md` and `coding-rules.md`
    from the current templates (the previous copies are kept as backups) and the agent files.

    This is how a project initialized before the security baseline gets it."""
    if state.stack is None or state.archetype not in ARCHETYPES:
        raise _fail("RAPID1413", "--refresh needs the stack and the archetype decided.")
    standards = Path(rapid_dir) / "standards"
    standards.mkdir(parents=True, exist_ok=True)
    # The previous copies go to `.rapid-os/backups/`, not next to the standards the agent reads.
    backups = Path(rapid_dir) / "backups"
    _write_coding_rules(Path(templates_dir), standards, state.archetype, backups)
    _path, warning = _write_security(
        Path(templates_dir), standards, state.archetype, state.stack_ids, effective_ai(state.stack_ids, state.ai),
        backups, _service_engines(state),
    )
    warnings = (warning,) if warning else ()
    if project_has_standards(Path(rapid_dir), Path(config_file)):
        warnings = (*warnings, *regenerate_agent_context(Path(project_root), Path(rapid_dir), Path(config_file)))
    return warnings


STANDARD_FILES = ("security.md", "coding-rules.md")


def expected_standards(templates_dir: Path, state: SetupState) -> list[tuple[str, str]]:
    """`(path under .rapid-os, content)` of each standard this version writes from a template for the project
    (H-79), stamped. Only the ones whose template exists and whose decisions (archetype, stack) are taken."""
    if state.stack is None or state.archetype not in ARCHETYPES:
        return []
    templates_dir = Path(templates_dir)
    expected: list[tuple[str, str]] = []
    try:
        baseline = resolve_child_path(templates_dir / SECURITY_TEMPLATE[0], SECURITY_TEMPLATE[1], single_segment=True)
        rules = resolve_child_path(
            resolve_child_path(templates_dir / "archetypes", state.archetype, single_segment=True),
            "coding-rules.md",
            single_segment=True,
        )
    except ValueError as exc:
        raise _fail("RAPID1413", str(exc)) from exc
    try:
        if baseline.is_file():
            body = render_security_standard(
                baseline.read_text(encoding="utf-8"), archetype=state.archetype, stack_id=state.stack_ids,
                ai=effective_ai(state.stack_ids, state.ai), engines=_service_engines(state),
            )
            expected.append(("standards/security.md", stamp_standard(body, "security")))
        if rules.is_file():
            expected.append(("standards/coding-rules.md", stamp_standard(rules.read_text(encoding="utf-8"), "coding-rules")))
    except (OSError, UnicodeDecodeError) as exc:
        raise _fail("RAPID1413", tr("A standard's template could not be read: {exc}").format(exc=exc)) from exc
    return expected


def standards_status(rapid_dir: Path, templates_dir: Path, state: SetupState) -> list[dict[str, str]]:
    """`{file, status}` of each standard Rapid OS writes from a template: `current`, `outdated` (stamped and
    not edited: `--regenerate` replaces it), `edited` (stamped, changed by the person), `unstamped` (no stamp but
    the body of this version: `--regenerate` only adds the stamp), `unmarked` (no stamp:
    an earlier version or the person; `--regenerate` writes the new one beside both as `.new`) or `missing`."""
    report = []
    for rel, content in expected_standards(templates_dir, state):
        target = Path(rapid_dir) / rel
        if not target.is_file():
            status = "missing"
        else:
            try:
                status = standard_state(target.read_text(encoding="utf-8"), content)
            except (OSError, UnicodeDecodeError):
                status = "edited"
        report.append({"file": f".rapid-os/{rel}", "status": status})
    return report


def regenerate_standards(
    project_root: Path, rapid_dir: Path, config_file: Path, templates_dir: Path, state: SetupState
) -> tuple[list[dict[str, str]], tuple[str, ...]]:
    """`rapid setup standards --regenerate` (H-79): a standard nobody edited is replaced (copy in
    `.rapid-os/backups/`), a missing one is written, and an edited or unstamped one is not touched: the new
    one goes beside it as `<file>.new`. Then the agent files are regenerated. Returns the items and warnings."""
    expected = dict(expected_standards(templates_dir, state))
    backups = Path(rapid_dir) / "backups"
    results = []
    for item in standards_status(rapid_dir, templates_dir, state):
        rel = item["file"].removeprefix(".rapid-os/")
        target = Path(rapid_dir) / rel
        status = item["status"]
        if status == "current":
            action, written = "unchanged", ""
        elif status == "unstamped":
            # The body is already this version's: add the stamp in place, nothing to compare.
            action, written = "stamped", item["file"]
            safe_write_text(target, expected[rel], encoding="utf-8", create_parents=True)
        elif status in ("edited", "unmarked"):
            action, written = "new", item["file"] + CI_NEW_SUFFIX
            safe_write_text(Path(rapid_dir) / (rel + CI_NEW_SUFFIX), expected[rel], encoding="utf-8", create_parents=True)
        else:
            action, written = ("replaced" if status == "outdated" else "written"), item["file"]
            safe_write_text(
                target, expected[rel], encoding="utf-8", create_parents=True, backup=status == "outdated",
                backup_dir=backups, keep_backups=_backups_kept(),
            )
        results.append({**item, "action": action, "written": written})
    warnings: tuple[str, ...] = ()
    if project_has_standards(Path(rapid_dir), Path(config_file)):
        warnings = regenerate_agent_context(Path(project_root), Path(rapid_dir), Path(config_file))
    return results, warnings


def planned_ci_workflows(
    project_root: Path, stack_ids: "str | Sequence[str] | None", scan_model: ProjectModel | None = None
) -> list[tuple[str, str]]:
    """`(path, language)` of the CI workflows `setup finish` would write: one per language of the
    project (the backend's first), only in an empty repository and never over one that exists."""
    from rapid_os.domain.scanner import is_empty_repository

    root = Path(project_root)
    if not is_empty_repository(root) or (root / CI_WORKFLOW_PATH).exists():
        return []  # (a project with the workflow of before is left as it is)
    ids = [stack_ids] if isinstance(stack_ids, str) else list(stack_ids or ())
    languages = scan_model.values("language") if scan_model is not None else ()
    planned = []
    for language in ci_languages(ids, languages):
        path = ci_workflow_path(language)
        if not (root / path).exists():
            planned.append((path, language))
    return planned


def planned_ci_workflow(project_root: Path, stack_id: "str | Sequence[str] | None", scan_model: ProjectModel | None = None) -> str | None:
    """The first CI workflow `setup finish` would write, or None."""
    planned = planned_ci_workflows(project_root, stack_id, scan_model)
    return planned[0][0] if planned else None


def expected_ci_workflows(
    templates_dir: Path, state: SetupState, scan_model: ProjectModel | None = None
) -> list[tuple[str, str, str]]:
    """`(path, language, content)` of each security workflow this version writes for the project: one per
    language, the backend's first, with the folders of its components (H-78) and the stamp of its content."""
    languages_scanned = scan_model.values("language") if scan_model is not None else ()
    stack_ids = list(state.stack_ids)
    component_stacks = {component: choice.id for component, choice in state.stacks.items()}
    dirs_by_language = ci_component_dirs(component_stacks, languages_scanned)
    all_languages = ci_languages(stack_ids, languages_scanned)
    workflows: list[tuple[str, str, str]] = []
    for language in all_languages:
        try:
            source = resolve_child_path(Path(templates_dir) / "ci", f"{language}-security.yml", single_segment=True)
        except ValueError as exc:
            raise _fail("RAPID1413", str(exc)) from exc
        if not source.is_file():
            continue
        try:
            body = render_ci_workflow(
                source.read_text(encoding="utf-8"),
                archetype=state.archetype or "mvp",
                primary=language == all_languages[0],
                language=language,
                stack_ids=stack_ids,
                dirs=dirs_by_language.get(language, ["."]),
            )
        except (OSError, UnicodeDecodeError) as exc:
            raise _fail("RAPID1413", tr("The security workflow could not be read: {exc}").format(exc=exc)) from exc
        workflows.append((ci_workflow_path(language), language, stamp_ci_workflow(body, language)))
    return workflows


def _write_ci_workflows(
    project_root: Path, templates_dir: Path, state: SetupState, scan_model: ProjectModel | None
) -> list[str]:
    """Write `.github/workflows/rapid-security-<language>.yml` (one per language) from
    `templates/ci/<language>-security.yml`.

    Rapid OS writes them, not the agent. Only in an empty repository and never over a workflow that
    already exists. Returns the paths relative to the project."""
    planned = {path for path, _language in planned_ci_workflows(project_root, state.stack_ids, scan_model)}
    written: list[str] = []
    for path, _language, content in expected_ci_workflows(templates_dir, state, scan_model):
        if path not in planned:
            continue
        safe_write_text(
            Path(project_root) / path, content, encoding="utf-8", backup=False, create_parents=True, allow_overwrite=False
        )
        written.append(path)
    return written


def ci_workflows_status(
    project_root: Path, templates_dir: Path, state: SetupState, scan_model: ProjectModel | None = None
) -> list[dict[str, str]]:
    """`{file, language, status}` of each security workflow of the project: `current`, `outdated` (written
    by an earlier version and not edited: `--regenerate` replaces it), `edited` (changed by the person:
    `--regenerate` writes the new one beside it as `.new`) or `missing`."""
    from rapid_os.domain.ci_legacy import LEGACY_CI_DIGESTS

    report = []
    for path, language, content in expected_ci_workflows(templates_dir, state, scan_model):
        target = Path(project_root) / path
        if not target.is_file():
            status = "missing"
        else:
            try:
                text = target.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                status = "edited"
            else:
                status = ci_workflow_state(text, content, LEGACY_CI_DIGESTS)
        report.append({"file": path, "language": language, "status": status})
    return report


CI_NEW_SUFFIX = ".new"


def regenerate_ci_workflows(
    project_root: Path, templates_dir: Path, state: SetupState, scan_model: ProjectModel | None = None
) -> list[dict[str, str]]:
    """`rapid setup ci --regenerate`: write what this version generates. A workflow nobody edited is
    replaced (its copy goes to `.rapid-os/backups/`); one the person edited is not touched and the new one
    goes beside it as `<file>.new`; a missing one is written. Returns `{file, language, status, action, written}`."""
    from rapid_os.adapters.agents.base import AGENT_BACKUP_DIR, AGENT_BACKUPS_KEPT

    expected = {path: content for path, _language, content in expected_ci_workflows(templates_dir, state, scan_model)}
    results = []
    for item in ci_workflows_status(project_root, templates_dir, state, scan_model):
        path, status = item["file"], item["status"]
        target = Path(project_root) / path
        if status == "current":
            action, written = "unchanged", ""
        elif status == "edited":
            action, written = "new", path + CI_NEW_SUFFIX
            safe_write_text(Path(project_root) / written, expected[path], encoding="utf-8", create_parents=True)
        else:
            action, written = ("replaced" if status == "outdated" else "written"), path
            safe_write_text(
                target, expected[path], encoding="utf-8", create_parents=True, backup=status == "outdated",
                backup_dir=Path(project_root) / AGENT_BACKUP_DIR, keep_backups=AGENT_BACKUPS_KEPT,
            )
        results.append({**item, "action": action, "written": written})
    return results


def render_architecture_standard(text: str, stack_id: str) -> str:
    """The modular-monolith standard for the stack ids of a project (accepts the ids of before
    the component catalog): the language-neutral rule plus the structure of each stack."""
    from rapid_os.domain.architecture import stacks_of_legacy

    return render_architecture_markdown(text, rules_for(stacks_of_legacy(stack_id)))


def _stack_key(state: SetupState) -> tuple:
    """What identifies the stack decision on disk: each component's stack id and profile."""
    return tuple(
        (c, state.stacks[c].id, state.stacks[c].profile, state.stacks[c].decided_by)
        for c in STACK_COMPONENTS
        if c in state.stacks
    )


def _stacks_differ(on_disk: SetupState, state: SetupState, tech_stack_file: Path) -> bool:
    """Whether `tech-stack.md` must be rewritten for the decided stacks.

    A file Rapid OS wrote carries its markers and says every component it covers. A file from before
    the component catalog, or one the person edited, only says what it says: a component it does not
    mention does not make it stale (the person's file is not rewritten to add it)."""
    try:
        marked = "rapid-stack:" in tech_stack_file.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        marked = True
    if marked:
        return _stack_key(on_disk) != _stack_key(state)
    return any(
        (choice.id, choice.profile, choice.decided_by)
        != ((state.stacks[c].id, state.stacks[c].profile, state.stacks[c].decided_by) if c in state.stacks else None)
        for c, choice in on_disk.stacks.items()
    )


def apply_setup(
    project_root: Path,
    rapid_dir: Path,
    config_file: Path,
    templates_dir: Path,
    state: SetupState,
    catalog: Catalog,
    *,
    scan_model: ProjectModel | None = None,
    scanned: bool = True,
    extra_tools: Sequence[str] = (),
    only_changes: bool = False,
    regenerate: bool = True,
    services_changed: bool = False,
) -> ApplyResult:
    """Copy stack, topology, archetype and security to standards, save the config, rebuild context.

    With `only_changes`, a standard whose decision the files on disk already express is left as
    it is (`rapid setup finish` must not overwrite what the person edited). `rapid init` writes
    everything, as it always did.
    """
    from rapid_os.adapters.agents import DEFAULT_AGENT_REGISTRY

    project_root, rapid_dir, templates_dir = Path(project_root), Path(rapid_dir), Path(templates_dir)
    if state.stack is None or state.archetype is None or not state.agents:
        raise _fail("RAPID1407", "Setup cannot be applied: stack, archetype and agents must be decided.")
    standards = rapid_dir / "standards"
    standards.mkdir(parents=True, exist_ok=True)
    on_disk = (
        derive_state(project_root, rapid_dir, Path(config_file), templates_dir, catalog, {})
        if only_changes
        else None
    )
    written: list[str] = []

    def rel(path: Path) -> str:
        try:
            return path.relative_to(project_root).as_posix()
        except ValueError:
            return path.as_posix()

    # Stack
    stack = state.stack
    target = standards / "tech-stack.md"
    stacks_changed = on_disk is None or _stacks_differ(on_disk, state, target)
    if stacks_changed or services_changed:
        if CUSTOM_STACK_ID in state.stack_ids and not target.is_file():
            raise _fail(
                "RAPID1413",
                "The custom stack has no tech-stack.md: run 'rapid setup stack --custom --file -'.",
            )
        model = scan_model if scan_model is not None else ProjectModel(root=project_root)
        text = render_tech_stack_file(
            state, catalog, templates_dir, model=model, scanned=scanned, project_root=project_root
        )
        if text is not None:
            if target.is_file() and text == target.read_text(encoding="utf-8"):
                pass  # nothing to rewrite
            else:
                safe_write_text(target, text, encoding="utf-8", backup=True, create_parents=True)
                written.append(rel(target))
        elif stacks_changed:
            written.append(rel(target))

    # Topology: a few topologies (fullstack-baas) are written for the frontend and the provider decided.
    topology = state.topology
    topology_target = standards / "topology.md"
    if topology is not None and (
        on_disk is None
        or on_disk.topology != topology
        or state.desktop_storage != on_disk.desktop_storage or state.desktop_targets != on_disk.desktop_targets
        or (topology in DYNAMIC_TOPOLOGIES and (stacks_changed or not topology_target.exists()))
    ):
        try:
            source = resolve_child_path(
                templates_dir / "topologies", f"{_identifier(topology, 'topology')}.md", single_segment=True
            )
        except ValueError as exc:
            raise _fail("RAPID1413", str(exc)) from exc
        if topology in DYNAMIC_TOPOLOGIES or "desktop" in state.stacks:
            try:
                guide = render_topology(
                    source.read_text(encoding="utf-8"), topology, {c: choice.id for c, choice in state.stacks.items()}
                )
            except (OSError, UnicodeDecodeError) as exc:
                raise _fail("RAPID1413", tr("Could not read the topology '{topology}': {exc}").format(topology=topology, exc=exc)) from exc
            if "desktop" in state.stacks:
                guide += (f"\n## Desktop decisions\n- Targets: {', '.join(state.desktop_targets) or 'undecided'}"
                          f"\n- Local storage: {state.desktop_storage or 'undecided'}\n")
                if state.desktop_storage == "sqlite":
                    guide += "Use a per-user SQLite database, versioned migrations, tested backups and restores.\n"
                if state.desktop_storage != "none" and topology != "desktop-only":
                    guide += "Test retries, duplicate writes, concurrent edits and reconnects against the chosen conflict policy.\n"
            safe_write_text(topology_target, guide, encoding="utf-8", backup=True, create_parents=True)
        else:
            _copy_template(source, topology_target, f"la topologia '{topology}'")
        written.append(rel(topology_target))

    # Archetype and security
    if state.archetype not in ARCHETYPES and (on_disk is None or on_disk.archetype != state.archetype):
        raise _fail("RAPID1413", tr("Unsupported archetype: '{archetype}'. Use 'mvp' or 'corporate'.").format(archetype=state.archetype))
    uses_ai = effective_ai(state.stack_ids, state.ai)
    archetype_changed = on_disk is None or on_disk.archetype != state.archetype
    if archetype_changed:
        written.extend(rel(path) for path in _write_coding_rules(templates_dir, standards, state.archetype))
    # The security baseline follows the archetype (level), the stack (API) and the AI answer; a
    # standard the person edited is only rewritten when one of those decisions changed.
    security_file = standards / "security.md"
    decision_changed = (
        archetype_changed
        or on_disk.ai != uses_ai
        or on_disk.stack is None
        or has_api(on_disk.stack_ids) != has_api(state.stack_ids)
        or security_regions(on_disk.stack_ids, _service_engines(on_disk))
        != security_regions(state.stack_ids, _service_engines(state))
    )
    # Only a standard Rapid OS wrote follows its decisions: a security.md the person wrote is theirs
    # (`rapid setup set archetype <id> --refresh` replaces it on request, keeping a backup).
    security_changed = not security_file.exists() or (decision_changed and is_rapid_security(security_file))
    security_warning: str | None = None
    if security_changed:
        security_path, security_warning = _write_security(
            templates_dir, standards, state.archetype, state.stack_ids, uses_ai, engines=_service_engines(state)
        )
        if security_path is not None:
            written.append(rel(security_path))

    # Architecture: a backend starts as a modular monolith. The text goes to the agent as a
    # standard and the machine form is what `rapid arch check` and `gate.architecture` read.
    wanted = state.stacks
    style = architecture_style(state)
    architecture = architecture_document({c: choice.id for c, choice in wanted.items()}, style)
    architecture_warning: str | None = None
    if architecture:
        arch_md, arch_json = standards / "architecture.md", standards / "architecture.json"
        template = None
        template_name = LAYERED_ARCHITECTURE_TEMPLATE if style == "layered" else ARCHITECTURE_TEMPLATE
        if stacks_changed or not arch_md.exists() or not arch_json.exists() or _layout_on_disk(arch_json) != style:
            try:
                template = resolve_child_path(templates_dir / "architecture", template_name, single_segment=True)
            except ValueError as exc:
                raise _fail("RAPID1413", tr("Could not read the architecture rule: {exc}").format(exc=exc)) from exc
            if not template.is_file():
                # A templates folder without the rule (a trimmed copy): the project goes without it.
                architecture_warning = (
                    tr((
                        "templates/architecture/{template_name} was not found: the project is left without an "
                        "architecture rule."
                    )).format(template_name=template_name)
                )
                template = None
        if template is not None:
            _write_architecture_pair(template, arch_md, arch_json, {c: choice.id for c, choice in wanted.items()}, style)
            written.extend([rel(arch_md), rel(arch_json)])

    # Local services: the containers to test the data model from the first feature.
    env_written, env_warnings = write_local_environment(project_root, state, catalog, scan_model)
    written.extend(env_written)
    for name in write_baas_environment(project_root, state):
        if name not in written:
            written.append(name)

    # CI: the security scans run from the first PR, written by Rapid OS in a new repository.
    written.extend(_write_ci_workflows(project_root, templates_dir, state, scan_model))

    # Config
    existing = inspect_project_config_file(config_file)
    previous = dict(existing.config) if existing.is_valid and Path(config_file).exists() else {}
    data = dict(previous)
    known_agents = set(DEFAULT_AGENT_REGISTRY.ids())
    tools = list(state.agents)
    # The research tools the person chose replace the ones of before; not asked yet, the ones of before stay.
    chosen_research = state.research_tools
    if chosen_research is not None:
        tools.extend(chosen_research)
    for tool in [*previous.get("tools", []), *extra_tools]:
        if chosen_research is not None and tool in RESEARCH_TOOLS:
            continue
        if isinstance(tool, str) and tool not in tools and (tool not in known_agents or tool in extra_tools):
            tools.append(tool)
    data["tools"] = tools
    if state.test_command:
        data["test_command"] = list(state.test_command)
    elif state.test_command is not None:
        data.pop("test_command", None)
    if not only_changes or data != previous or not Path(config_file).exists():
        save_project_config(data, rapid_dir, config_file)
        written.append(rel(Path(config_file)))

    warnings = tuple(w for w in (architecture_warning, security_warning, *env_warnings) if w)
    if regenerate:
        warnings = (*warnings, *regenerate_agent_context(project_root, rapid_dir, Path(config_file)))
    return ApplyResult(tuple(written), warnings)


# --- ticking a story of the brief ----------------------------------------------------------


@dataclass(frozen=True)
class StoryTick:
    """What `tick_story` did: `marked`, `already_done`, `not_found` or `unmanaged`."""

    outcome: str
    story_id: str
    file: str
    warnings: tuple[str, ...] = ()


def tick_story(
    project_root: Path, rapid_dir: Path, config_file: Path, bank: SetupDocBank, story_id: str
) -> StoryTick:
    """Tick `- [ ] <ID>:` in the brief once a run that cites the story passed.

    The one line changes and nothing else: `source` and `status` stay (a draft stays a draft),
    the frontmatter `sha256` follows the body, the previous file goes to `.rapid-os/backups`,
    and the agent files are rebuilt. A brief without `rapid-doc` frontmatter is not touched.
    """
    return _rewrite_story(project_root, rapid_dir, config_file, bank, story_id, done=True)


def reopen_story(
    project_root: Path, rapid_dir: Path, config_file: Path, bank: SetupDocBank, story_id: str
) -> StoryTick:
    """Untick `- [x] <ID>:` in the brief (`rapid setup story <ID> --reopen`): the inverse of `tick_story`.

    Used after a `git revert` of a story's code, so the story is offered again. The same one line
    changes and nothing else; the outcome is `marked`, `already_open`, `not_found` or `unmanaged`."""
    return _rewrite_story(project_root, rapid_dir, config_file, bank, story_id, done=False)


def _rewrite_story(
    project_root: Path, rapid_dir: Path, config_file: Path, bank: SetupDocBank, story_id: str, *, done: bool
) -> StoryTick:
    from rapid_os.adapters.agents.base import AGENT_BACKUP_DIR, AGENT_BACKUPS_KEPT
    from rapid_os.adapters.setup_store import load_setup_file, write_setup

    path = _doc_path(project_root, bank)
    existing = _read_existing(path)
    fields, _body = parse_doc_frontmatter(existing or "")
    if not existing or not is_managed(fields, bank.id):
        return StoryTick("unmanaged", story_id, bank.file)
    mark = mark_story_done if done else mark_story_open
    new_text, outcome, written_id = mark(existing, bank, story_id)
    if outcome != "marked":
        return StoryTick(outcome, written_id, bank.file)
    safe_write_text(
        path,
        new_text,
        encoding="utf-8",
        backup=True,
        backup_dir=Path(project_root) / AGENT_BACKUP_DIR,
        keep_backups=AGENT_BACKUPS_KEPT,
    )
    # setup.json keeps the digest of each document; a derived state reads it from the file.
    new_fields, _ = parse_doc_frontmatter(new_text)
    persisted = load_setup_file(rapid_dir)
    if persisted is not None and bank.id in persisted.docs:
        current = persisted.doc(bank.id)
        write_setup(
            rapid_dir,
            _with_doc(persisted, bank.id, replace(current, sha256=new_fields.get("sha256", ""))),
        )
    warnings: tuple[str, ...] = ()
    if project_has_standards(rapid_dir, config_file):
        warnings = regenerate_agent_context(project_root, rapid_dir, config_file)
    return StoryTick("marked", written_id, bank.file, warnings)
