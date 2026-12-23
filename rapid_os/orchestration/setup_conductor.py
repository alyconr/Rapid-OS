"""Pure conductor for the onboarding: which decision comes next.

Mirrors `orchestration/conductor.py` for runs: it reads state and returns an action, and never
touches the filesystem. Reading the state is the adapter's job (`adapters/setup_store.py`).
"""

from __future__ import annotations

import re
import shutil
import sys
from typing import Sequence

from rapid_os.domain.architecture import architecture_standard
from rapid_os.domain.catalog import (
    DOC_SITE_TOPOLOGY,
    SERVICE_ROLES,
    Catalog,
    SetupDocBank,
    SetupQuestion,
    StackEntry,
)
from rapid_os.domain.layout import CODE_COMPONENTS, component_roots
from rapid_os.domain.project import ProjectModel
from rapid_os.domain.scanner import suggest_init_choices
from rapid_os.domain.stack_aliases import LEGACY_STACKS
from rapid_os.domain.data_access import (
    data_access_action_payload,
    data_access_doc_payload,
    needs_data_access_choice,
    platform_notes,
)
from rapid_os.domain.services import active_conditions, describe_services
from rapid_os.domain.baas import BAAS_PROVIDERS, RULES_TEST_NOTE, rules_test_command
from rapid_os.domain.setup import (
    ARCHETYPES,
    RESEARCH_TOOLS,
    SERVICE_WHEN,
    SETUP_DOC_ORDER,
    SetupAction,
    SetupActionKind,
    SetupState,
)
from rapid_os.core.i18n import N_, tr

LANGUAGE_MATCH_SCORE = 10
FRAMEWORK_MATCH_SCORE = 20
DOC_CHOICES = ("provided", "drafted", "skip")
DOC_COMMAND = ("rapid", "setup", "doc", "<id>", "--source", "<provided|drafted>", "--file", "-")
STACK_COMMAND = ("rapid", "setup", "set", "stack", "<id>")
VERIFY_INSTRUCTION = (
    N_((
        "Before the person decides, check online the versions and claims of the recommended option and of the "
        "alternative in their official sources (your harness's web tools or Context7), cite the URL and the date and "
        "record it with `rapid setup research`; if something differs from the catalog, tell the person and do not "
        "change the recommendation on your own. Without web access, say so and go on."
    ))
)


def stack_instruction() -> str:
    return tr((
        "Ask the questions the brief does not answer. Recommend one option and one alternative, and explain the "
        "difference with the catalog's factors applied to this product (e.g. memory use and concurrency against "
        "development speed). "
    )) + tr(VERIFY_INSTRUCTION) + " " + tr("The person decides.")


RESEARCH_COMMAND = (
    "rapid", "setup", "research", "<id>", "--source", "<https-url>", "--date", "<YYYY-MM-DD>",
    "--result", "<matches|differs>",
)
VERIFY_DETAIL = (
    N_((
        "Check the `claims` of each option (or, without them, what the catalog says about its version) in the "
        "official sources; `checked` is the date the catalog was reviewed. Record each checked option with "
        "`command`; with `differs`, add `--note` with what the source says. Recording decides nothing."
    ))
)
DELEGATION_INSTRUCTION = (
    N_((
        "If the person delegates the decision (\"you decide\"), choose with the catalog's reasons, tell them which "
        "one you chose and why, and record the decision as taken by the agent with `--decided-by agent` (it is added "
        "to the command). A decision of the person goes without that flag. Never mark as decided by the person one "
        "they did not take."
    ))
)
DECIDED_BY_AGENT_FLAGS = ("--decided-by", "agent")
STACK_CUSTOM_COMMAND = ("rapid", "setup", "stack", "--custom", "--file", "-")
TOPOLOGY_COMMAND = ("rapid", "setup", "set", "topology", "<id>")
ARCHETYPE_COMMAND = ("rapid", "setup", "set", "archetype", "<id>")
AGENTS_COMMAND = ("rapid", "setup", "set", "agents", "<id,id>")
RESEARCH_TOOLS_COMMAND = ("rapid", "setup", "set", "research-tools", "<id,id|none>")
RESEARCH_TOOL_SUMMARIES = {
    "context7": N_("Up-to-date documentation of libraries, frameworks and SDKs (needs CONTEXT7_API_KEY)"),
    "firecrawl": N_("Web crawling and data extraction from pages (needs FIRECRAWL_API_KEY)"),
}
RESEARCH_TOOLS_NOTE = (
    N_((
        "Optional: it does not block rapid setup finish. Ask it together with the agents; without tools, the value "
        "is none. Then the person runs rapid mcp --ide all in their terminal: it writes these servers, and the "
        "database ones, in the format of each agent of the project, with the API keys as placeholders they fill in "
        "by hand."
    ))
)
TEST_COMMAND_COMMAND = ("rapid", "setup", "set", "test-command", "<cmd>")
FINISH_COMMAND = ("rapid", "setup", "finish")
REVIEW_DONE_COMMAND = ("rapid", "setup", "review", "--done")
CONFIRM_DOC_COMMAND = ("rapid", "setup", "doc", "<id>", "--confirm")
REVIEW_CONSEQUENCES = {
    "confirm": (
        N_((
            "It becomes a project rule: the agent follows it in every run without questioning it. You can turn it "
            "back into a draft with rapid setup doc <id> --reopen."
        ))
    ),
    "keep_draft": (
        N_((
            "It stays as an assumption: the agent receives it under the notice 'Assumptions drafted by the agent, "
            "not confirmed by the person', may question it, warns you at the start of each run and asks you before "
            "implementing something that depends on it. rapid start and rapid next list it as unconfirmed, and rapid "
            "validate and rapid doctor warn with RAPID1408. Confirm it whenever you want with rapid setup doc <id> "
            "--confirm."
        ))
    ),
}
ARCHETYPE_SUMMARIES = {
    "prototype": (
        "Exploration first (proof of concept, weekend prototype, hackathon): a layered monolith, no human approval, "
        "a journal of what was decided and learned; the security baseline as practice, with a floor that is never relaxed (no secrets, fake data, no production)"
    ),
    "mvp": "Speed first; includes the security baseline (OWASP ASVS L1)",
    "corporate": "Security first; includes the security baseline at OWASP ASVS L2 and SLSA Build L2",
}
# A `prototype` asks for less: the brief is the hypothesis and the test command is optional.
PROTOTYPE_BRIEF_FOCUS = (
    N_((
        "This is a prototype: the brief is the hypothesis. Ask only what the person wants to test, how they will "
        "know it worked and what is left out; a few lines are enough."
    ))
)
PROTOTYPE_TEST_NOTE = (
    N_((
        "In a prototype the test command is optional: propose the stack's, and if the person does not want tests "
        "yet, set it to none."
    ))
)
AI_COMMAND = ("rapid", "setup", "set", "ai", "<yes|no>")
SERVICES_COMMAND = ("rapid", "setup", "set", "services", "<role>:<engine>[@now|@later],...")
# The documents that come after the services decision (the agent needs the product first).
AFTER_SERVICES_DOCS = ("data-model", "architecture", "deployment")
SERVICES_INSTRUCTION = (
    N_((
        "Propose the services from the brief and the business rules, with a one-line reason for each. Check online "
        "the version of each engine you propose (`image` and `sources` in the catalog) and record it with "
        "`verify.command`. Start with the minimum: a database. Propose cache, queues or streaming only if the brief "
        "justifies them (e.g. payment webhooks with retries -> queue; bulk WhatsApp notifications -> queue), and "
        "mark them @later if the first story does not need them. The person decides; do not set anything without "
        "their answer."
    ))
)
# With a BaaS provider: it already brings the database, the auth and the storage.
BAAS_SERVICES_INSTRUCTION = (
    N_((
        "The BaaS provider already gives the database, authentication and storage: do not propose the database role "
        "(if the person asks for it, warn them that they would have two data sources and that the provider is the "
        "app's). Propose cache, queues or streaming only if the brief justifies them, with a one-line reason for "
        "each, and mark them @later if the first story does not need them; if nothing justifies them, `none`. The "
        "person decides."
    ))
)
STANDARD_INSTRUCTION = (
    N_((
        "`standard` is the structure .rapid-os/standards/architecture.md will set when the onboarding finishes (it "
        "does not exist yet). Quote its folders, its public entry point (`public_entry`), its layers and its "
        "dependency rules as they are; do not invent another public entry point or other layers. The product's own "
        "rules are added, they do not replace these."
    ))
)
AI_QUESTION = (
    N_("Will the product use AI models or agents (for example, an assistant that answers on WhatsApp)?")
)


def next_setup_action(
    state: SetupState,
    project_model: ProjectModel,
    catalog: Catalog,
    doc_banks: dict[str, SetupDocBank],
    *,
    stack_questions: Sequence[SetupQuestion] = (),
    agent_ids: Sequence[str] = (),
    proposed_test_command: Sequence[str] | None = None,
    detected_agent: str | None = None,
    legacy_business: str | None = None,
) -> SetupAction:
    """Order: stack, topology, archetype, ai, agents, test command, docs (brief, business), services, data
    access, docs (data-model, architecture, deployment), review of the drafts, finish, done.

    Everything that needs the filesystem or the environment (the proposed test command, the
    detected harness) arrives as an argument: this function reads nothing.
    """
    if state.stack is None:
        # A topology the person already chose says which component comes first; otherwise the
        # first stack can be of any component and the topology follows from it.
        components = list(catalog.components_of(state.topology))
        return _choose_stack(project_model, catalog, stack_questions, components[0] if components else None, state)
    if state.topology is None:
        return _choose_topology(state, project_model, catalog)
    for component in catalog.components_of(state.topology):
        # A finished onboarding (a project from before the component catalog included) is not reopened
        # because its topology asks for a component it never had to decide.
        if component not in state.stacks and not state.finished:
            return _choose_stack(project_model, catalog, stack_questions, component, state)
    if state.archetype is None:
        return _action(
            SetupActionKind.CHOOSE_ARCHETYPE,
            options=[{"id": a, "summary": ARCHETYPE_SUMMARIES[a]} for a in ARCHETYPES],
            recommended=None,
            command=list(ARCHETYPE_COMMAND),
        )
    if "desktop" in catalog.components_of(state.topology) and not state.finished and (not state.desktop_targets or state.desktop_storage is None):
        from rapid_os.domain.setup import DESKTOP_TARGETS, DESKTOP_STORAGE

        targets = not state.desktop_targets
        return _action(
            SetupActionKind.CHOOSE_DESKTOP,
            question=tr("Which desktop targets? Select one or more, separated by commas.") if targets
                     else tr("Which local storage should the desktop app use?"),
            options=[{"id": k} for k in (DESKTOP_TARGETS if targets else DESKTOP_STORAGE)],
            command=["rapid", "setup", "set", "desktop-targets" if targets else "desktop-storage", "<value>"],
        )
    if state.ai is None:
        # (`python-ai` and `nodejs-ai`, the ids of before the component catalog, set `ai` themselves.)
        return _action(
            SetupActionKind.CHOOSE_AI,
            question=tr(AI_QUESTION),
            options=[{"id": "yes"}, {"id": "no"}],
            recommended=None,
            command=list(AI_COMMAND),
        )
    if not state.agents:
        return _action(
            SetupActionKind.CHOOSE_AGENTS,
            options=[{"id": agent_id} for agent_id in agent_ids],
            recommended=detected_agent if detected_agent in agent_ids else None,
            command=list(AGENTS_COMMAND),
            **_research_tools_offer(state),
        )
    if state.test_command is None:
        # What the repository already has (a `package.json` with a test script, pytest) wins; in an empty
        # repository the stacks decided say how each component is tested, from the folder it lives in.
        per_component = catalog_test_commands(state, catalog)
        extra = {}
        recommended = list(proposed_test_command) if proposed_test_command else None
        if per_component and (recommended is None or ("desktop" in state.stacks and len(per_component) > 1)):
            recommended = combine_test_commands([item["command"] for item in per_component],
                                                [item.get("dir", "") for item in per_component])
        if per_component:
            extra["components"] = per_component
        if state.archetype == "prototype":
            extra["note"] = tr(PROTOTYPE_TEST_NOTE)
        provider = state.stacks.get("baas")
        if provider is not None and provider.id in BAAS_PROVIDERS:
            extra["rules_test"] = {
                "command": rules_test_command(provider.id, recommended),
                "note": tr(RULES_TEST_NOTE),
            }
        return _action(
            SetupActionKind.SET_TEST_COMMAND,
            recommended=recommended,
            command=list(TEST_COMMAND_COMMAND),
            **extra,
        )
    for doc_id in SETUP_DOC_ORDER:
        # A document that did not exist when the onboarding closed (`deployment`) reads as skipped: it can
        # be written whenever the person wants, but the finished onboarding does not ask for it.
        if state.finished and doc_id not in state.docs:
            continue
        if state.doc(doc_id).status == "pending":
            if doc_id in AFTER_SERVICES_DOCS and state.services is None:
                return _choose_services(state, catalog)
            if doc_id in AFTER_SERVICES_DOCS and needs_data_access_choice(state, catalog):
                return _action(
                    SetupActionKind.CHOOSE_DATA_ACCESS,
                    **data_access_action_payload(state, catalog),
                    verify=verify_payload("data_access", "backend"),
                )
            return _resolve_doc(doc_id, doc_banks[doc_id], legacy_business, state, catalog)
    if state.services is None:
        return _choose_services(state, catalog)
    if needs_data_access_choice(state, catalog):
        return _action(
                    SetupActionKind.CHOOSE_DATA_ACCESS,
                    **data_access_action_payload(state, catalog),
                    verify=verify_payload("data_access", "backend"),
                )
    unconfirmed = _unconfirmed_docs(state)
    if unconfirmed and not state.drafts_reviewed and not state.finished:
        return _review_drafts(unconfirmed, doc_banks)
    if not state.finished:
        from rapid_os.domain.design_rules import (DESIGN_LEVEL_SUMMARIES, LAYER_CHECKS, STACK_LANGUAGES, VERIFIERS,
                                                  supported_rules)

        optional = _research_tools_offer(state)
        backend = state.stacks.get("backend")
        options = supported_rules(backend.id) if backend else []
        if options and state.archetype != "prototype":
            language = STACK_LANGUAGES[backend.id]
            flags = [] if language == "python" else ["--language", language]
            tests = [kind for kind in options if "test" in VERIFIERS[kind].required]
            optional["design_catalog"] = {
                "options": options, "runner": "pytest" if tests else "static",
                "requires_pytest": tests,
                "levels": [{"id": level, "summary": summary} for level, summary in DESIGN_LEVEL_SUMMARIES.items()],
                "suggest": ["rapid", "arch", "suggest", "--level", "<level>", "--out", "rules.json"],
                "examples": ["rapid", "arch", "rules", *flags] if backend.id != "python-django"
                            else ["rapid", "arch", "rules", "custom"],
                "layer_checks": list(LAYER_CHECKS),
                "layer_example": ["rapid", "arch", "rules", "layer", *flags],
                "person_command": ["rapid", "setup", "set", "design-rules", "<file.json>"],
            }
        return _action(
            SetupActionKind.FINISH,
            unconfirmed_docs=unconfirmed,
            command=list(FINISH_COMMAND),
            **optional,
        )
    return _action(SetupActionKind.DONE, unconfirmed_docs=unconfirmed)


def _research_tools_offer(state: SetupState) -> dict:
    """The optional question about the research MCP servers, while the person has not answered it."""
    if state.research_tools is not None:
        return {}
    return {
        "research_tools": {
            "options": [{"id": tool, "summary": tr(RESEARCH_TOOL_SUMMARIES[tool])} for tool in RESEARCH_TOOLS],
            "command": list(RESEARCH_TOOLS_COMMAND),
            "note": tr(RESEARCH_TOOLS_NOTE),
        }
    }


def _action(kind: SetupActionKind, **payload) -> SetupAction:
    return SetupAction(kind, payload)


def _review_drafts(unconfirmed: list[str], doc_banks: dict[str, SetupDocBank]) -> SetupAction:
    """The person decides, document by document, whether a draft becomes a rule."""
    return _action(
        SetupActionKind.REVIEW_DRAFTS,
        drafts=[
            {"doc": doc_id, "file": doc_banks[doc_id].file, "title": tr(doc_banks[doc_id].title)}
            for doc_id in unconfirmed
        ],
        consequences={key: tr(text) for key, text in REVIEW_CONSEQUENCES.items()},
        commands={"confirm": list(CONFIRM_DOC_COMMAND), "done": list(REVIEW_DONE_COMMAND)},
        command=list(REVIEW_DONE_COMMAND),
    )


def _unconfirmed_docs(state: SetupState) -> list[str]:
    return [
        doc_id
        for doc_id in SETUP_DOC_ORDER
        if state.doc(doc_id).status == "drafted" and not state.doc(doc_id).confirmed
    ]


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def _stack_score(entry: StackEntry, model: ProjectModel) -> int:
    haystack = _norm(" ".join([entry.id, entry.summary, *entry.fits]))
    score = 0
    languages = {_norm(v) for v in model.values("language")}
    if _norm(entry.language) in languages:
        score += LANGUAGE_MATCH_SCORE
    for framework in sorted(set(model.values("framework"))):
        if _norm(framework) and _norm(framework) in haystack:
            score += FRAMEWORK_MATCH_SCORE
    return score


def _stack_option(entry: StackEntry, model: ProjectModel) -> dict:
    option = {
        "id": entry.id,
        "source": "generic" if entry.id == "generic" else "catalog",
        "summary": tr(entry.summary),
        "language": entry.language,
        "score": _stack_score(entry, model),
        "fits": [tr(text) for text in entry.fits],
        "avoid_if": [tr(text) for text in entry.avoid_if],
        "compatible_topologies": list(entry.compatible_topologies),
    }
    if entry.component:
        option.update(
            component=entry.component,
            covers=list(entry.covers),
            monolith=entry.monolith or len(entry.covers) > 1,
            factors={key: (tr(text) if key != "hosting_fit" else text) for key, text in entry.factors.items()},
            factor_sources={k: list(v) for k, v in entry.factor_sources.items()},
            package_manager=entry.package_manager,
            default_test_command=list(entry.default_test_command),
            supported_services=sorted(entry.supported_services or {}),
        )
    if entry.checked:
        option["checked"] = entry.checked
    if entry.claims:
        option["claims"] = list(entry.claims)
    return option


def _choose_stack(
    model: ProjectModel,
    catalog: Catalog,
    questions: Sequence[SetupQuestion],
    component: str | None = None,
    state: SetupState | None = None,
) -> SetupAction:
    """One stack per component of the topology (`component` names the one asked now)."""
    entries = catalog.options_for(component) if component else tuple(catalog.stacks.values())
    flat = [e for e in catalog.stacks.values() if not e.component and (component is None or component in e.covers)]
    if component == "baas":
        # Only the providers of the catalog: `generic` or a stack without sidecar is not a backend as a service.
        flat = []
        entries = tuple(e for e in entries if e.component == "baas")
    unique = {}
    for entry in [*entries, *flat]:
        unique.setdefault(entry.id, entry)
    options = [_stack_option(entry, model) for entry in unique.values()]
    options += [
        {
            "id": stack_id,
            "source": "custom",
            "summary": "",
            "language": "",
            "score": 0,
            "fits": [],
            "avoid_if": [],
            "compatible_topologies": [],
        }
        for stack_id in (() if component == "baas" else catalog.sidecarless_stacks)
    ]
    options.sort(key=lambda o: (-o["score"], o["source"] == "generic", o["id"]))

    suggestions = suggest_init_choices(model)
    suggestion = (suggestions.stacks or {}).get(component) if component else suggestions.stack
    suggested = suggestion.value if suggestion else None
    legacy = LEGACY_STACKS.get(suggested or "")
    if legacy is not None:
        suggested = legacy.stacks.get(component or "backend") or legacy.primary_id()
    recommended = suggested if suggested and any(o["id"] == suggested for o in options) else None
    facts = sorted({(f.category, f.value) for f in model.facts})
    command = list(STACK_COMMAND) + (["--component", component] if component else [])
    payload = dict(
        facts=[{"category": c, "value": v} for c, v in facts],
        options=options,
        recommended=recommended,
        questions=[_question(q) for q in questions],
        instruction=stack_instruction(),
        command=command,
        alt_command=list(STACK_CUSTOM_COMMAND),
        verify=verify_payload("stack", component),
    )
    if component == "baas":
        # Only the catalog's providers: there is no custom alternative for a backend as a service.
        payload.pop("alt_command")
        # The provider is chosen like any other stack; the agent recommends one and the person may delegate.
        payload["delegation"] = {
            "instruction": tr(DELEGATION_INSTRUCTION),
            "command": [*command, *DECIDED_BY_AGENT_FLAGS],
        }
    if component:
        payload["component"] = component
        payload["decided"] = {c: s.id for c, s in (state.stacks if state else {}).items()}
        if state is not None and state.topology is not None:
            payload["topology"] = state.topology
            payload["components"] = list(catalog.components_of(state.topology))
    return _action(SetupActionKind.CHOOSE_STACK, **payload)


def verify_payload(subject: str, component: str | None = None) -> dict:
    """`verify` of a choice: how the agent checks the options online and records it (`rapid setup research`)."""
    command = list(RESEARCH_COMMAND)
    if subject != "stack":
        command += ["--subject", subject]
    if component:
        command += ["--component", component]
    return {"instruction": tr(VERIFY_DETAIL), "command": command}


def _question(question: SetupQuestion) -> dict:
    data = {"id": question.id, "text": tr(question.text), "required": question.required}
    if question.options:
        data["options"] = list(question.options)
    return data


def _choose_topology(state: SetupState, model: ProjectModel, catalog: Catalog) -> SetupAction:
    stack_id = state.stack.id
    compatible = None
    for decided in state.stack_ids:
        allowed = catalog.compatible_topologies(decided)
        if allowed is None:
            allowed = tuple(t for t in catalog.topology_ids if t != DOC_SITE_TOPOLOGY)
        compatible = allowed if compatible is None else tuple(t for t in compatible if t in allowed)
    ids = sorted(compatible or ())
    suggestion = suggest_init_choices(model).topology
    recommended = catalog.default_topology_for_stack(
        stack_id, suggestion.value if suggestion else None, ids
    )
    options = []
    for topology_id in ids:
        entry = catalog.topologies.get(topology_id)
        options.append(
            {
                "id": topology_id,
                "summary": entry.summary if entry else "",
                "fits": list(entry.fits) if entry else [],
                "avoid_if": list(entry.avoid_if) if entry else [],
            }
        )
    return _action(
        SetupActionKind.CHOOSE_TOPOLOGY,
        stack=stack_id,
        stacks={c: choice.id for c, choice in state.stacks.items()},
        options=options,
        recommended=recommended,
        command=list(TOPOLOGY_COMMAND),
    )


def _choose_services(state: SetupState, catalog: Catalog) -> SetupAction:
    """The infrastructure services come from a recorded decision, not from the stack: the stack only
    suggests a minimum."""
    entry = catalog.entry(state.stack.id) if state.stack else None
    provider = state.stacks.get("baas")
    note = tr("A minimal suggestion of the stack, not a decision: the person decides.")
    suggested = list(entry.suggested_services) if entry else []
    if provider is not None:
        # The provider already brings the database, the auth and the storage, and runs them locally with its own
        # tooling (`supabase start`, the Firebase emulators): Rapid OS does not add a second database.
        suggested = []
        note = (
            tr((
                "The provider {id} already brings the database, auth and storage, and runs locally with its own CLI. "
                "Propose additional services (cache, queue) only if the brief justifies them; otherwise, `none`."
            )).format(id=provider.id)
        )
    roles = [r for r in SERVICE_ROLES if provider is None or r != "database"]
    return _action(
        SetupActionKind.CHOOSE_SERVICES,
        roles=roles,
        catalog=[
            {
                "id": s.id,
                "role": s.role,
                "image": s.image,
                "ports": list(s.ports),
                "connection_env": s.connection_env,
                "sources": list(s.sources),
            }
            for s in sorted(catalog.services.values(), key=lambda s: (SERVICE_ROLES.index(s.role), s.id))
            if s.role in roles
        ],
        suggested_services=suggested,
        suggestion_note=note,
        when_values=list(SERVICE_WHEN),
        instruction=tr(BAAS_SERVICES_INSTRUCTION) if provider is not None else tr(SERVICES_INSTRUCTION),
        verify=verify_payload("service"),
        command=list(SERVICES_COMMAND),
    )


def catalog_test_commands(state: SetupState, catalog: Catalog) -> list[dict]:
    """`{component, stack, root, command}` for each component that has tests, from the stack catalog.

    Components in their own folders (`backend/`, `frontend/`, see `layout.component_roots`) run from the
    project root with the folder in the command (`uv run --directory backend pytest`), so they work outside the
    agent's shell. A stack whose command must run inside its folder adds `dir`, its working directory."""
    chosen = {c: choice.id for c, choice in state.stacks.items() if c in CODE_COMPONENTS}
    roots = component_roots(chosen)
    items: list[dict] = []
    seen: set[str] = set()
    for component in CODE_COMPONENTS:
        stack_id = chosen.get(component)
        entry = catalog.stacks.get(stack_id or "")
        if entry is None or stack_id in seen:
            continue
        seen.add(stack_id)
        root = roots[component]
        command = entry.test_command(root)
        if command:  # `generic` knows no test command
            item = {"component": component, "stack": stack_id, "root": root, "command": command}
            if entry.test_dir(root):
                item["dir"] = entry.test_dir(root)
            items.append(item)
            if entry.native_test:
                folder, native = entry.native_test
                items.append({"component": component, "stack": stack_id, "root": root,
                              "command": list(native), "dir": f"{root}/{folder}" if root else folder})
    # A BaaS provider adds nothing: its policies or rules tests need Docker or Java, and gate.tests must pass
    # without them. They run in CI and are a person action (`rules_test` of `set_test_command`).
    return items


COMBINED_TEST_RUNNER = (
    "import shutil, subprocess, sys; "
    "codes = [subprocess.call([shutil.which(c[0]) or c[0], *c[1:]]) for c in {commands!r}]; "
    "sys.exit(1 if any(code != 0 for code in codes) else 0)"
)
# The same runner when a command runs inside its component's folder: `{commands!r}` is a list of
# `[folder, argv]` (`""` is the project root). A relative executable (`./gradlew`) is looked up in that folder.
COMBINED_TEST_RUNNER_IN_DIRS = (
    "import os, shutil, subprocess, sys; "
    "codes = [subprocess.call([(shutil.which(os.path.join(d, c[0])) if d and c[0].startswith('.') else None) "
    "or shutil.which(c[0]) or c[0], *c[1:]], cwd=d or None) for d, c in {commands!r}]; "
    "sys.exit(1 if any(code != 0 for code in codes) else 0)"
)


def _interpreter() -> str:
    """The Python that runs the combined command: `python` or `python3` when the PATH has one, else this one."""
    for name in ("python", "python3"):
        if shutil.which(name):
            return name
    return sys.executable


def combine_test_commands(commands: Sequence[Sequence[str]], dirs: Sequence[str] | None = None) -> list[str]:
    """One argv for several test commands: it runs them all and fails when any fails (no shell needed).

    Each executable is resolved with the PATH (`pnpm` is `pnpm.cmd` on Windows) and the result is 0 or 1: a
    process killed by a signal returns a negative code on POSIX, which `max()` would have hidden."""
    if dirs and any(dirs):
        # A command that runs inside its folder needs the wrapper even alone: the argv carries no working dir.
        pairs = [[d or "", list(c)] for d, c in zip(dirs, commands)]
        return [_interpreter(), "-c", COMBINED_TEST_RUNNER_IN_DIRS.format(commands=pairs)]
    if len(commands) == 1:
        return list(commands[0])
    return [_interpreter(), "-c", COMBINED_TEST_RUNNER.format(commands=[list(c) for c in commands])]


def _resolve_doc(
    doc_id: str,
    bank: SetupDocBank,
    legacy_business: str | None,
    state: SetupState | None = None,
    catalog: Catalog | None = None,
) -> SetupAction:
    command = [doc_id if token == "<id>" else token for token in DOC_COMMAND]
    extra = {"legacy_source": legacy_business} if doc_id == "business" and legacy_business else {}
    if doc_id == "brief" and state is not None and state.archetype == "prototype":
        extra["focus"] = tr(PROTOTYPE_BRIEF_FOCUS)
    conditions = active_conditions(state.services, state.stacks) if state is not None else frozenset()
    if doc_id in ("data-model", "architecture", "deployment") and state is not None and catalog is not None:
        # Only the decided services: the document describes them and invents no others.
        extra["services"] = describe_services(state.services, catalog)
        if bank.conditional_sections:
            extra["conditional_sections"] = [
                {"id": s.id, "titles": list(s.titles), "when": s.when}
                for s in bank.conditional_sections
                if s.when in conditions
            ]
    if doc_id == "data-model" and state is not None and catalog is not None:
        access = data_access_doc_payload(state, catalog)
        if access:
            extra["data_access"] = access
    if doc_id == "deployment" and state is not None and catalog is not None:
        notes = platform_notes(state, catalog)
        if notes:
            extra["platform_notes"] = notes
    if doc_id == "architecture" and state is not None:
        standard = architecture_standard(
            {component: choice.id for component, choice in state.stacks.items()},
            state.architecture_style or ("layered" if state.archetype == "prototype" else "modular"),
        )
        if standard:
            # `standards/architecture.md` is only written by `finish`: the draft cites this, not an invention.
            extra["standard"] = standard
            extra["standard_instruction"] = tr(STANDARD_INSTRUCTION)
    return _action(
        SetupActionKind.RESOLVE_DOC,
        doc=doc_id,
        target=bank.file,
        choices=list(DOC_CHOICES),
        # A question with a condition (the data model, the provider) is asked only when it holds.
        questions=[_question(q) for q in bank.questions if q.when is None or q.when in conditions],
        required_sections=[{"id": s.id, "titles": list(s.titles)} for s in bank.required_sections],
        max_chars=bank.max_chars,
        command=command,
        **extra,
    )
