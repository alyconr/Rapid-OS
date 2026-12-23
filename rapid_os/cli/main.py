import argparse
import contextlib
import json
import shutil
import os
import shlex
import subprocess
import sys
from pathlib import Path

from rapid_os import __version__
from rapid_os.adapters.agents import DEFAULT_AGENT_REGISTRY
from rapid_os.core.harness_detect import detect_harness
from rapid_os.domain.security import CI_ADDED_NOTE, CI_PLANNED_NOTE, CI_WORKFLOW_PREFIX
from rapid_os.orchestration.git import person_action_lines, person_actions

from rapid_os.adapters.mcp.install import SUPPORTED_MCP_IDES
from rapid_os.adapters.mcp import (
    leftover_legacy_file,
    render_mcp_install_content,
    resolve_mcp_install_target,
    resolve_supported_mcp_scopes,
    write_mcp_install_target,
)
from rapid_os.core.config import (
    ProjectConfigError,
    inspect_project_config_file,
    load_project_config,
    save_project_config,
)
from rapid_os.core.context import compose_project_context
from rapid_os.core.filesystem import (
    check_node_installed,
    create_backup,
    resolve_child_path,
    safe_append_text,
    safe_copy_file,
    safe_rmtree_child,
    safe_write_text,
)
from rapid_os.core.identifiers import (
    validate_identifier,
    validate_remote_package_reference,
)
from rapid_os.core.output import (
    ensure_utf8_stdio,
    print_error,
    print_step,
    print_success,
    print_warning,
)
from rapid_os.core.paths import (
    CONFIG_FILE,
    CURRENT_DIR,
    PROJECT_RAPID_DIR,
    RAPID_HOME,
    SCRIPT_DIR,
    TEMPLATES_DIR,
)
from rapid_os.adapters.capability_lock import (
    load_capability_lock,
    write_capability_lock,
)
from rapid_os.adapters.context_sources import ContextSourceLoader
from rapid_os.adapters.eval_registry import EvalRegistry
from rapid_os.adapters.evidence_registry import EvidenceRegistry
from rapid_os.adapters.execution_policy import (
    load_execution_policy,
    write_default_execution_policy,
)
from rapid_os.adapters.harness_registry import HarnessRegistry
from rapid_os.adapters.project_snapshot import write_project_snapshot
from rapid_os.adapters.run_registry import RunRegistry
from rapid_os.adapters.spec_registry import SpecRegistry
from rapid_os.core.process import run_npx_skills_add
from rapid_os.core.text import (
    INPUT_ENCODING_CODE,
    MOJIBAKE_CODE,
    InputEncodingError,
    decode_utf8_input,
    display_command,
    find_mojibake,
    read_stdin_text,
    read_text_best_effort,
)
from rapid_os.domain.agents import generate_agent_contexts
from rapid_os.adapters.project_commands import propose_test_command
from rapid_os.domain.catalog import (
    GENERIC_STACK_ID,
    CatalogError,
    build_generic_stack,
    load_catalog,
)
from rapid_os.domain.capabilities import (
    HARNESS_PROFILE_SCHEMA_VERSION,
    CapabilityResolver,
    CompatibilityStatus,
)
from rapid_os.domain.context import (
    ContextBudgetExceededError,
    ContextCompiler,
    ContextManifest,
    ContextRequest,
    ContextRequiredSourceMissingError,
)
from rapid_os.domain.evals import (
    EVALUATION_REPORT_SCHEMA_VERSION,
    EvaluationError,
    EvaluationFailedError,
    EvaluationReport,
    EvaluationUnverifiedError,
    EvaluationVerdict,
    InvalidEvaluationReportError,
)
from rapid_os.domain.evidence import (
    RUN_EVIDENCE_SCHEMA_VERSION,
    EvidenceError,
    EvidenceKind,
    InvalidRunEvidenceError,
    RunEvidence,
    compute_evidence_set_digest,
)
from rapid_os.domain.execution import (
    TEST_COMMAND_FIX,
    EXECUTION_POLICY_SCHEMA_VERSION,
    RUN_SCHEMA_VERSION,
    ExecutionError,
    GateKind,
    InvalidExecutionPolicyError,
    InvalidGateTransitionError,
    InvalidRunRecordError,
    InvalidSpecBindingError,
    InvalidTaskTransitionError,
    RunStatus,
    TaskStatus,
)
from rapid_os.domain.harnesses import (
    CapabilityLockError,
    HarnessCapabilityError,
    IncompatibleHarnessError,
    InvalidCapabilityResolutionError,
)
from rapid_os.domain.mcp import build_mcp_config
from rapid_os.domain.project import ProjectModel
from rapid_os.domain.scanner import (
    build_project_model,
    scan_project,
    suggest_init_choices,
)
from rapid_os.domain.scope import (
    ScopeSpec,
    normalize_mode,
    parse_list,
    write_scope_artifacts,
)
from rapid_os.domain.specs import (
    SPEC_SCHEMA_VERSION,
    InvalidRevisionManifestError,
    SpecMode,
    SpecRegistryError,
    SpecRevision,
    SpecStatus,
    spec_revision_from_scope,
)
from rapid_os.domain.validation import (
    ERROR,
    INFO,
    WARNING,
    Diagnostic,
    ValidationReport,
    inspect_project_context,
    validate_capability_lock,
    validate_composed_context,
    validate_eval_registry,
    validate_evidence_registry,
    validate_execution_policy,
    validate_harness_registry,
    validate_project,
    validate_project_config,
    validate_project_intelligence,
    validate_project_standards,
    validate_run_registry,
    validate_spec_registry,
    validate_stack_topology,
    validate_templates,
)
from rapid_os.core import i18n
from rapid_os.core.i18n import N_, tr


EXIT_TOKENS = {"0", "q", "quit", "exit", "salir", "cancelar"}
SUPPORTED_ARCHETYPES = ("prototype", "mvp", "corporate")

def is_exit_token(value):
    return value.strip().lower() in EXIT_TOKENS


def prompt_input(message, input_fn=None):
    input_fn = input if input_fn is None else input_fn
    try:
        value = input_fn(message).strip()
    except (EOFError, StopIteration):
        return None
    if is_exit_token(value):
        return None
    return value


def prompt_yes_no(message, default=False, input_fn=None):
    suffix = " [Y/n]: " if default else " [y/N]: "
    while True:
        value = prompt_input(message + suffix, input_fn=input_fn)
        if value is None:
            return None
        if not value:
            return default
        normalized = value.lower()
        if normalized in {"y", "yes", "s", "si", "sí"}:
            return True
        if normalized in {"n", "no"}:
            return False
        print_warning(tr("Invalid answer. Use y/n, or 0 to cancel."))


def prompt_menu(title, options, input_fn=None):
    print(f"\n{title}")
    for index, label in enumerate(options, 1):
        print(f" {index}) {label}")
    print(" 0) exit")

    while True:
        value = prompt_input(tr("Option: "), input_fn=input_fn)
        if value is None:
            return None
        if value.isdigit():
            index = int(value) - 1
            if 0 <= index < len(options):
                return index
        print_warning(tr("Invalid option. Use a number from the list, or 0 to exit."))


def parse_agent_selection(agent_sel):
    selected_tools = []
    if not agent_sel or not agent_sel.strip():
        return ["cursor"]

    name_map = {
        "1": "cursor",
        "cursor": "cursor",
        "2": "claude",
        "claude": "claude",
        "3": "antigravity",
        "antigravity": "antigravity",
        "4": "vscode",
        "vscode": "vscode",
        "5": "codex",
        "codex": "codex",
        "6": "opencode",
        "opencode": "opencode",
        "7": "pi",
        "pi": "pi",
    }
    parts = [part.strip().lower() for part in agent_sel.split(",")]
    for part in parts:
        tool_name = name_map.get(part)
        if tool_name and tool_name not in selected_tools:
            selected_tools.append(tool_name)
    return selected_tools or ["cursor"]


def _load_config_with_warning(config_file=CONFIG_FILE):
    result = inspect_project_config_file(config_file)
    if not result.is_valid:
        print_warning(
            tr("Invalid configuration in {config_file} ({status}): {error}").format(config_file=config_file, status=result.status, error=result.error)
        )
    return result.config


def regenerate_context():
    """Compile the standards and generate them ONLY for the selected tools."""
    from rapid_os.domain.agents import generate_project_contexts

    generate_project_contexts(CURRENT_DIR, PROJECT_RAPID_DIR, _load_config_with_warning(CONFIG_FILE))


def print_scan_summary(scan, suggestions, stack_override=None):
    print("\nRapid OS detected:")
    for category, label in (
        ("language", "Language"),
        ("framework", "Framework"),
        ("package_manager", "Package manager"),
        ("testing", "Testing"),
        ("docker", "Docker"),
        ("monorepo", "Monorepo"),
        ("database", "Database"),
        ("deploy_provider", "Deploy provider"),
    ):
        values = scan.values(category)
        if values:
            print(f"- {label}: {', '.join(values)}")
        else:
            print(f"- {label}: none detected")

    if suggestions.has_any() or stack_override:
        print("\nSuggested init choices:")
        if stack_override:
            print(f"- Stack: {stack_override} (--stack)")
        elif suggestions.stack:
            print(f"- Stack: {suggestions.stack.value}")
        if suggestions.topology:
            print(f"- Topology: {suggestions.topology.value}")


def confirm_scan_suggestions(scan, suggestions, stack_override=None):
    if not suggestions.has_any():
        return False

    print_scan_summary(scan, suggestions, stack_override)
    try:
        response = input("\nUse these suggestions? [Y/n]: ").strip().lower()
    except EOFError:
        response = "n"
    return response != "n"


# Pi reads the project's .pi/prompts, .pi/mcp.json and .pi/extensions only after the person trusts the project
# (https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/security.md).
PI_TRUST_CODE = "RAPID1456"
# Codex runs a new or changed project hook only after the person trusts it in /hooks
# (https://developers.openai.com/codex/hooks, "Review and trust hooks").
CODEX_HOOKS_TRUST_CODE = "RAPID1457"

INIT_DOCS_PENDING_MESSAGE = N_("Complete the documentation with /rapid-init or rapid setup next")


def _init_pending_message(selected_tools):
    """Codex invokes skills with `$`, every other harness with `/`."""
    others = [tool for tool in selected_tools if tool in DEFAULT_AGENT_REGISTRY.ids() and tool != "codex"]
    if "codex" not in selected_tools:
        return tr(INIT_DOCS_PENDING_MESSAGE)
    if not others:
        return tr(INIT_DOCS_PENDING_MESSAGE).replace("/rapid-init", "$rapid-init")
    return tr(INIT_DOCS_PENDING_MESSAGE).replace("/rapid-init", tr("/rapid-init (or $rapid-init in Codex)"))
RAPID_NOT_ON_PATH_MESSAGE = (
    N_((
        "RAPID1414 The shortcuts and hooks run rapid from the agent's shell, and rapid is not on the PATH. Install "
        "it with the installer or with pipx."
    ))
)


def _warn_if_rapid_not_on_path():
    """RAPID1414: shortcuts and hooks run `rapid` from the agent's shell. Warning only."""
    if shutil.which("rapid") is None:
        print_warning(tr(RAPID_NOT_ON_PATH_MESSAGE))
        return True
    return False


def _read_doc_file(path_str):
    """`(text, "")` for a readable file, `(None, reason)` otherwise. Never raises."""
    if not path_str:
        return None, tr("The path is empty.")
    local_path = Path(path_str).expanduser()
    if local_path.is_dir():
        return None, tr("'{local_path}' is a directory, not a file.").format(local_path=local_path)
    if not local_path.is_file():
        return None, tr("The file '{local_path}' does not exist.").format(local_path=local_path)
    try:
        text = local_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        return None, tr("Could not read '{local_path}': {exc}").format(local_path=local_path, exc=exc)
    if not text.strip():
        return None, tr("'{local_path}' is empty.").format(local_path=local_path)
    return text, ""


def _read_multiline(message):
    """Text typed in the terminal; two empty lines in a row (or EOF) end it."""
    print(message)
    lines = []
    blanks = 0
    while True:
        try:
            line = input()
        except (EOFError, StopIteration):
            break
        blanks = blanks + 1 if not line.strip() else 0
        if blanks >= 2:
            break
        lines.append(line)
    return "\n".join(lines).strip("\n")


def _ask_init_doc(bank):
    """What to do with one onboarding document: `(status, text)`.

    Without more input (EOF) the document stays pending: leaving it for the agent is the safe
    answer, so a piped `rapid init` never fails here nor invents anything.
    """

    def ask(message):
        try:
            return input(message).strip()
        except (EOFError, StopIteration):
            return None

    while True:
        print(f"\n📄 {tr(bank.title)} ({bank.file})")
        print(tr(" 1) Paste or import a file (.md, .txt)"))
        print(tr(" 2) Write it here (finish with two empty lines)"))
        print(tr(" 3) Leave it to your agent (/rapid-init)"))
        print(tr(" 4) Skip"))
        choice = ask(tr("Option [3]: "))
        if choice in (None, "", "3"):
            return "pending", None
        if choice == "4":
            return "skipped", None
        if choice == "1":
            while True:
                raw = ask(tr("📂 File path (.md, .txt; 0 to go back): "))
                if raw is None or is_exit_token(raw):
                    break
                cleaned = raw.replace("'", "").replace('"', "")
                text, reason = _read_doc_file(cleaned)
                if text is not None:
                    print_success(tr("Read successfully: {name}").format(name=Path(cleaned).name))
                    return "provided", text
                print_warning(tr("{reason} Try another path.").format(reason=reason))
        elif choice == "2":
            text = _read_multiline(tr("Write {value} (two empty lines to finish):").format(value=tr(bank.title).lower()))
            if text.strip():
                return "provided", text
            print_warning(tr("You did not write anything."))
        else:
            print_warning(tr("Invalid option. Use 1, 2, 3 or 4."))


def _collect_init_docs(args, banks, kept):
    """`{doc_id: (status, text)}`; status is provided, pending, skipped or keep (already resolved)."""
    from rapid_os.domain.setup import SETUP_DOC_ORDER

    business_file = getattr(args, "business_file", None)
    business_text = None
    if business_file:
        business_text, reason = _read_doc_file(business_file.replace("'", "").replace('"', ""))
        if business_text is None:
            print_error(f"RAPID1413 --business-file: {reason}")

    choices = {}
    for doc_id in SETUP_DOC_ORDER:
        if doc_id == "business" and business_text is not None:
            choices[doc_id] = ("provided", business_text)
        elif doc_id in kept:
            print(tr("ℹ️  {file} is already resolved; it is kept.").format(file=banks[doc_id].file))
            choices[doc_id] = ("keep", None)
        elif getattr(args, "skip_docs", False):
            choices[doc_id] = ("skipped", None)
        elif getattr(args, "yes", False) or doc_id == "deployment":
            # The deployment document is optional and the platform comes with /rapid-init.
            choices[doc_id] = ("pending", None)
        else:
            if not choices:
                print(tr("\n--- PROJECT DOCUMENTATION ---"))
            choices[doc_id] = _ask_init_doc(banks[doc_id])
    return choices


def _init_doc_banks():
    """Question banks of the onboarding documents; `{}` when the templates do not carry them."""
    from rapid_os.domain.catalog import load_setup_doc_banks

    if not (TEMPLATES_DIR / "setup" / "docs").is_dir():
        return {}
    try:
        return load_setup_doc_banks(TEMPLATES_DIR)
    except CatalogError as exc:
        print_error(str(exc))


def init_project(args):
    from dataclasses import replace as dc_replace

    from rapid_os.adapters.setup_store import read_setup, write_setup
    from rapid_os.domain.setup import DocState, SetupState, SetupStateError, StackChoice
    from rapid_os.orchestration.setup_apply import (
        SetupApplyError,
        apply_setup,
        resolve_stack,
        update_gitignore,
        write_doc,
    )

    print_step(tr("Initializing Rapid OS..."))

    def safe_prompt(prompt_msg: str, default: str = "", flag_hint: str = "") -> str:
        try:
            val = input(prompt_msg)
            return val.strip()
        except (EOFError, StopIteration):
            if getattr(args, "yes", False):
                return default
            if not sys.stdin.isatty():
                print_error(
                    tr((
                        "RAPID1302 Interactive input required but stdin is not a terminal. Use {value} to run 'rapid "
                        "init' unattended."
                    )).format(value=flag_hint or '--yes')
                )
                sys.exit(1)
            return default

    scan = None
    suggestions = None
    use_suggestions = False

    if not getattr(args, "no_scan", False):
        scan = scan_project(CURRENT_DIR)
        suggestions = suggest_init_choices(scan)
        if suggestions.has_any():
            if getattr(args, "yes", False):
                use_suggestions = True
            else:
                use_suggestions = confirm_scan_suggestions(scan, suggestions, args.stack)
        else:
            print_scan_summary(scan, suggestions, args.stack)

    standards_dest = PROJECT_RAPID_DIR / "standards"
    standards_dest.mkdir(parents=True, exist_ok=True)

    # 1. Stack
    suggested_stack = suggestions.stack.value if suggestions and suggestions.stack else None
    if args.stack:
        stack_name = args.stack
    elif use_suggestions and suggested_stack:
        stack_name = suggested_stack
    elif getattr(args, "yes", False):
        stack_name = suggested_stack or GENERIC_STACK_ID
    else:
        stacks_path = TEMPLATES_DIR / "stacks"
        if not stacks_path.exists():
            print_error(tr("Templates not found in {stacks_path}").format(stacks_path=stacks_path))
            return
        try:
            menu_catalog = load_catalog(TEMPLATES_DIR)
        except CatalogError as exc:
            print_error(str(exc))
            return
        stacks = sorted({*menu_catalog.stacks, *menu_catalog.sidecarless_stacks})
        if not stacks:
            print_error(tr("No stack templates were found in {stacks_path}").format(stacks_path=stacks_path))
            return
        print(tr("\n🛠  CHOOSE A TECH STACK:"))
        for i, s in enumerate(stacks, 1):
            print(f" {i}) {s}")
        val = safe_prompt(tr("Option: "), default="1", flag_hint="--stack <name>")
        try:
            idx = int(val) - 1
            stack_name = stacks[idx] if 0 <= idx < len(stacks) else stacks[0]
        except (ValueError, IndexError):
            stack_name = stacks[0]

    try:
        catalog = load_catalog(TEMPLATES_DIR)
    except CatalogError as exc:
        print_error(str(exc))
        return

    try:
        stack_name = validate_identifier(stack_name, "stack")
        resolution = resolve_stack(
            stack_name, catalog, topology=getattr(args, "topology", None)
        )
    except (ValueError, SetupApplyError) as exc:
        print_error(" ".join(getattr(exc, "lines", None) or (str(exc),)))
        return

    # 2. Topología
    topologies_path = TEMPLATES_DIR / "topologies"
    if not topologies_path.exists():
        topologies_path.mkdir(parents=True, exist_ok=True)
    # The numbered menu keeps its historical order (option 1 is doc-site); later topologies follow it.
    menu_order = ("doc-site", "front-end-only", "fullstack-baas", "fullstack-separated")
    topos = sorted(
        (f.stem for f in topologies_path.glob("*.md")),
        key=lambda name: (menu_order.index(name) if name in menu_order else len(menu_order), name),
    )
    topo_name = None
    explicit_topology = getattr(args, "topology", None)

    if explicit_topology:
        topo_name = explicit_topology
    else:
        suggested_topology = (
            suggestions.topology.value if suggestions and suggestions.topology else None
        )
        if use_suggestions and suggested_topology in topos:
            topo_name = suggested_topology
        elif getattr(args, "yes", False):
            topo_name = catalog.default_topology_for_stack(stack_name, suggested_topology, topos)
        elif topos:
            print(tr("\n🏗️  CHOOSE A TOPOLOGY:"))
            for i, t in enumerate(topos, 1):
                print(f" {i}) {t}")
            val = safe_prompt(tr("Option: "), default="1", flag_hint="--topology <id>")
            try:
                idx = int(val) - 1
                topo_name = topos[idx] if 0 <= idx < len(topos) else topos[0]
            except (ValueError, IndexError):
                topo_name = topos[0]

    # 3. Arquetipo
    explicit_archetype = getattr(args, "archetype", None)
    if explicit_archetype:
        try:
            archetype = validate_identifier(explicit_archetype, "archetype")
        except ValueError as exc:
            print_error(str(exc))
            return
        if archetype not in SUPPORTED_ARCHETYPES:
            print_error(
                tr("Unsupported archetype: '{archetype}'. Use 'prototype', 'mvp' or 'corporate'.").format(archetype=archetype)
            )
            return
    elif getattr(args, "yes", False):
        archetype = "mvp"
    else:
        print(tr("\n📊 CHOOSE AN ARCHETYPE:"))
        print(tr(" 1) mvp        (Speed)"))
        print(tr(" 2) corporate  (Security)"))
        print(tr(" 3) prototype  (Exploration: proof of concept, hackathon)"))
        sel = safe_prompt(tr("Option [1]: "), default="1", flag_hint="--archetype {prototype,mvp,corporate}")
        archetype = {"2": "corporate", "3": "prototype"}.get(sel, "mvp")
    _refuse_archetype_change_on_init(archetype)

    # 4. Agentes
    explicit_agents = getattr(args, "agents", None)
    if explicit_agents:
        selected_tools = parse_agent_selection(explicit_agents)
    elif getattr(args, "yes", False):
        selected_tools = ["cursor"]
    else:
        print(tr("\n🤖 CHOOSE YOUR AGENTS (comma-separated):"))
        print(" 1) Cursor (.cursorrules)")
        print(" 2) Claude Code (CLAUDE.md)")
        print(" 3) Google Antigravity (.agent/rules)")
        print(" 4) VS Code / Copilot (INSTRUCTIONS.md)")
        print(" 5) Codex (AGENTS.md)")
        print(" 6) OpenCode (AGENTS.md)")
        print(" 7) Pi (AGENTS.md)")
        agent_sel = safe_prompt(tr("Option [1]: "), default="1", flag_hint=tr("--agents <list>"))
        selected_tools = parse_agent_selection(agent_sel)

    # 5. Herramientas de Investigación (Research)
    if not getattr(args, "yes", False):
        print(tr("\n🔍 RESEARCH CAPABILITIES (optional):"))
        print(tr(" 1) Context7 (up-to-date library documentation)"))
        print(tr(" 2) Firecrawl (web crawling and data extraction)"))
        res_sel = safe_prompt(tr("Option (e.g. 1,2, or Enter for none): "), default="", flag_hint="--yes")

        if res_sel:
            parts = res_sel.split(",")
            if "1" in parts and "context7" not in selected_tools:
                selected_tools.append("context7")
            if "2" in parts and "firecrawl" not in selected_tools:
                selected_tools.append("firecrawl")

    # 6. Test Command
    configured_test_cmd: list[str] | None = None
    explicit_test_cmd = getattr(args, "test_command", None)
    if explicit_test_cmd:
        configured_test_cmd = shlex.split(explicit_test_cmd)
    else:
        proposed_cmd = None
        if scan is not None:
            scan_model = scan.to_model() if hasattr(scan, "to_model") else scan
            proposed_cmd = propose_test_command(scan_model.root, scan_model)
        if proposed_cmd is not None:
            cmd_display = " ".join(proposed_cmd)
            if getattr(args, "yes", False):
                configured_test_cmd = proposed_cmd
            else:
                print(tr("\n🧪 TEST COMMAND DETECTED: {cmd_display}").format(cmd_display=cmd_display))
                ans = safe_prompt(tr("Use this test command? [{cmd_display}] [Y/n]: ").format(cmd_display=cmd_display), default="y", flag_hint="--test-command '<cmd>'")
                if ans.lower() != "n":
                    configured_test_cmd = proposed_cmd
                else:
                    custom_input = safe_prompt(tr("Write the test command (or Enter to skip): "), default="", flag_hint="--test-command '<cmd>'")
                    if custom_input:
                        configured_test_cmd = shlex.split(custom_input)

    # 7. Documentación del proyecto (brief, negocio, modelo de datos, arquitectura)
    banks = _init_doc_banks()
    kept = {}
    if banks:
        try:
            previous = read_setup(
                CURRENT_DIR, PROJECT_RAPID_DIR, CONFIG_FILE, TEMPLATES_DIR, catalog, banks
            )
            kept = {
                doc_id: previous.state.doc(doc_id)
                for doc_id in banks
                if previous.state.doc(doc_id).status != "pending"
            }
        except SetupStateError:
            kept = {}
    doc_choices = _collect_init_docs(args, banks, kept) if banks else {}

    # Same state and same writes as `rapid setup`: nothing below is specific to init.
    registry_ids = set(DEFAULT_AGENT_REGISTRY.ids())
    docs = {}
    for doc_id, (status, _text) in doc_choices.items():
        if status == "keep":
            docs[doc_id] = kept[doc_id]
        elif status == "skipped":
            docs[doc_id] = DocState("skipped", False, "")
        elif status == "pending":
            docs[doc_id] = DocState()
    state = SetupState(
        stacks=resolution.stacks,
        ai=True if resolution.ai else None,
        topology=topo_name,
        archetype=archetype,
        agents=tuple(tool for tool in selected_tools if tool in registry_ids),
        test_command=tuple(configured_test_cmd or ()),
        docs=docs,
    )
    scan_model = (
        (scan.to_model() if hasattr(scan, "to_model") else scan) if scan is not None else None
    )
    try:
        for doc_id, (status, text) in doc_choices.items():
            if status == "provided":
                state = write_doc(CURRENT_DIR, state, banks[doc_id], source="provided", text=text)
                print_success(tr("{file} created").format(file=banks[doc_id].file))
        apply_setup(
            CURRENT_DIR,
            PROJECT_RAPID_DIR,
            CONFIG_FILE,
            TEMPLATES_DIR,
            state,
            catalog,
            scan_model=scan_model,
            scanned=scan is not None,
            extra_tools=tuple(tool for tool in selected_tools if tool not in registry_ids),
            regenerate=False,
        )
    except SetupApplyError as exc:
        print_error(" ".join(exc.lines))
        return
    pending_docs = [doc_id for doc_id, doc in state.docs.items() if doc.status == "pending"]
    if banks:
        state = dc_replace(state, finished=not pending_docs)
        write_setup(PROJECT_RAPID_DIR, state)
    # Update .gitignore if present in project root
    gitignore_path = CURRENT_DIR / ".gitignore"
    do_update = False
    if gitignore_path.exists():
        if getattr(args, "yes", False):
            do_update = True
        else:
            ans = safe_prompt(
                tr((
                    "\nAdd session files, scratch and tool artifacts (__pycache__, *.pyc, .pytest_cache) to "
                    ".gitignore? [Y/n]: "
                )),
                default="y",
                flag_hint="--yes",
            )
            do_update = ans.lower() != "n"
        if do_update:
            update_gitignore(CURRENT_DIR)

    if explicit_agents or not getattr(args, "yes", False):
        _sync_installed_extras(state.agents, regenerate=False, manage_gitignore=do_update)
    regenerate_context()
    installed_agent_hooks = _offer_shortcuts(args, selected_tools, safe_prompt)
    installed_agent_hooks = _install_hooks_for_init(args, selected_tools) or installed_agent_hooks
    if installed_agent_hooks:
        _warn_if_rapid_not_on_path()

    from rapid_os.orchestration import setup_apply as _setup_apply

    _ensure_git_repository_for_setup(_setup_apply)
    if _setup_apply.update_gitattributes(CURRENT_DIR):
        print(f"{tr(_setup_apply.GITATTRIBUTES_NOTE)}: .gitattributes")

    print(tr("\n🚀 Rapid OS is active!"))
    if pending_docs:
        print(_init_pending_message(selected_tools))


def _install_hooks_for_init(args, selected_tools):
    """`rapid init --hooks`: only with the explicit flag, never as a side effect of --shortcuts."""
    if not getattr(args, "hooks", False):
        return False
    from rapid_os.adapters import agent_hooks
    from rapid_os.adapters.shortcut_installer import ShortcutError

    try:
        plans = _plan_agent_hooks("install", tuple(selected_tools))
        for plan in plans:
            agent_hooks.apply_plan(CURRENT_DIR, plan)
    except ShortcutError as exc:
        print_warning(str(exc))
        return False
    for plan in plans:
        label = agent_hooks.TARGETS[plan.harness].label
        print_success(tr("{label} hooks: {action} ({value}).").format(label=label, action=plan.action, value=plan.path.as_posix()))
    return True


def _offer_shortcuts(args, selected_tools, prompt):
    """Offer the /rapid-<mode> shortcuts at the end of `rapid init`.

    Never prompts unattended: --yes and non-interactive stdin only install with --shortcuts.
    """
    from rapid_os.adapters.shortcut_installer import ShortcutError, resolve_harness_ids

    accepted = getattr(args, "shortcuts", False)
    if not accepted and not getattr(args, "yes", False) and sys.stdin.isatty():
        answer = prompt(
            tr("\nInstall the /rapid-<mode> shortcuts for your agents? [y/N]: "),
            default="n",
            flag_hint="--shortcuts",
        )
        accepted = answer.lower() in {"y", "yes", "s", "si", "sí"}
    if not accepted:
        print(tr("\nTip: 'rapid shortcuts install' creates the /rapid-<mode> commands in your agents."))
        return False
    try:
        harness_ids = resolve_harness_ids(None, selected_tools)
        _warn_folder_overlaps(harness_ids)
        plan, written = _install_shortcuts(harness_ids, dry_run=False)
    except ShortcutError as exc:
        print_warning(str(exc))
        return False
    print_success(tr("Shortcuts installed: {written_count} file(s) written.").format(written_count=len(written)))
    for warning in plan.warnings:
        print_warning(warning)
    return True


def manage_skills(args):
    """Gestor Híbrido de Skills (Local + Vercel CLI)."""
    action = args.action
    skill_name = args.name

    if action is None:
        choice = prompt_menu(
            "RAPID SKILLS",
            ("list", "install local template", "add remote skill"),
        )
        if choice is None:
            print_warning(tr("Operation cancelled."))
            return
        action = ("list", "install", "add")[choice]

    if action in {"install", "add"} and not skill_name:
        prompt = (
            tr("Name of the local template: ")
            if action == "install"
            else "Nombre remoto (ej. vercel-labs/agent-skills): "
        )
        skill_name = prompt_input(prompt)
        if skill_name is None:
            print_warning(tr("Operation cancelled."))
            return

    # MODO 1: LISTAR LOCALES + AYUDA REMOTA
    if action == "list":
        print(tr("\n🧰 LOCAL SKILLS (Templates):"))
        skills_source = TEMPLATES_DIR / "skills"
        if skills_source.exists():
            for s in sorted([d.name for d in skills_source.iterdir() if d.is_dir()]):
                print(f" - {s}")
        else:
            print(tr(" (There are no local templates in templates/skills)"))

        print(tr("\n🌐 REMOTE SKILLS (Vercel Marketplace):"))
        print(
            tr(" Use 'rapid skill add <name>' to install thousands of community skills.")
        )
        print(tr(" E.g.: rapid skill add vercel-labs/agent-skills"))
        return

    # MODO 2: INSTALAR REMOTO (VERCEL CLI)
    if action == "add":
        if not skill_name or not str(skill_name).strip():
            print_error(tr("Give the name (e.g. vercel-labs/agent-skills)."))
            return

        try:
            validated_skill = validate_remote_package_reference(
                skill_name,
                label="remote skill",
            )
        except ValueError as exc:
            print_error(tr("Invalid remote skill reference: {exc}").format(exc=exc))
            return

        if not check_node_installed():
            print_error(tr("You need Node.js (npx) to install remote skills."))
            return

        print_step(tr("Calling Vercel Skills to install '{validated_skill}'...").format(validated_skill=validated_skill))
        try:
            run_npx_skills_add(validated_skill, runner=subprocess.run)
            print_success(tr("Skill '{validated_skill}' installed.").format(validated_skill=validated_skill))
        except (subprocess.CalledProcessError, OSError, ValueError):
            print_error(tr("The remote installation failed."))
        return

    # MODO 3: INSTALAR LOCAL (RAPID TEMPLATES)
    if action == "install":
        if not skill_name or not str(skill_name).strip():
            print_error(tr("Give the name of the local template."))
            return

        try:
            safe_skill_name = validate_identifier(skill_name, "local skill")
            src_skill = resolve_child_path(
                TEMPLATES_DIR / "skills",
                safe_skill_name,
                single_segment=True,
            )
        except ValueError as exc:
            print_error(tr("Unsafe or invalid local skill name: {exc}").format(exc=exc))
            return

        if not src_skill.exists() or not src_skill.is_dir():
            print_error(
                tr("Template '{safe_skill_name}' does not exist. Use 'add' to search remotely.").format(safe_skill_name=safe_skill_name)
            )
            return

        config = _load_config_with_warning(CONFIG_FILE)
        tools = config.get("tools", ["cursor", "claude", "antigravity"])

        targets = []
        if "cursor" in tools:
            targets.append(CURRENT_DIR / ".cursor" / "skills")
        if "claude" in tools:
            targets.append(CURRENT_DIR / ".claude" / "skills")
        if "antigravity" in tools:
            targets.append(CURRENT_DIR / ".agent" / "skills")

        resolved_targets = []
        try:
            for target_root in targets:
                target_path = resolve_child_path(
                    target_root,
                    safe_skill_name,
                    single_segment=True,
                )
                resolved_targets.append((target_root, target_path))
        except ValueError as exc:
            print_error(tr("Unsafe destination path for a local skill: {exc}").format(exc=exc))
            return

        print_step(tr("Installing local template '{safe_skill_name}'...").format(safe_skill_name=safe_skill_name))
        for target_root, target_path in resolved_targets:
            try:
                target_root.mkdir(parents=True, exist_ok=True)
                if target_path.exists() or target_path.is_symlink():
                    safe_rmtree_child(target_root, target_path)
                shutil.copytree(src_skill, target_path)
                print(f"  -> {target_root.name}/{safe_skill_name}")
            except ValueError as exc:
                print_error(tr("Containment error while installing a local skill: {exc}").format(exc=exc))
                return
            except OSError as e:
                print_warning(f"Error: {e}")

        print_success(tr("Local skill enabled."))


MCP_ALL_IDES = "all"


def _print_mcp_error(message: str) -> None:
    """Like print_error, without leaving: the other editors are still written, and the command exits 1 at the end."""
    print(f"❌ {message}")


def _mcp_ides(value: str) -> list[str]:
    """`--ide`: one editor, a comma-separated list, or `all` (the project's agents that take MCP servers)."""
    if value.strip().lower() == MCP_ALL_IDES:
        tools = _load_config_with_warning(CONFIG_FILE).get("tools", []) if CONFIG_FILE.exists() else []
        ides = [ide for ide in SUPPORTED_MCP_IDES if ide in tools]
        if not ides:
            raise ValueError(
                "RAPID1413 --ide all takes the agents of .rapid-os/config.json, and it names none that take MCP "
                f"servers. Name the editors: --ide <{','.join(SUPPORTED_MCP_IDES)}>."
            )
        return ides
    ides: list[str] = []
    for part in value.split(","):
        ide = part.strip().lower()
        if not ide:
            continue
        if ide not in SUPPORTED_MCP_IDES:
            raise ValueError(
                f"RAPID1413 Unknown editor '{ide}'. Use one of: {', '.join(SUPPORTED_MCP_IDES)}, a comma-separated "
                f"list of them, or {MCP_ALL_IDES}."
            )
        if ide not in ides:
            ides.append(ide)
    if not ides:
        raise ValueError(f"RAPID1413 Missing editor. Use one of: {', '.join(SUPPORTED_MCP_IDES)}, or {MCP_ALL_IDES}.")
    return ides


def generate_mcp_config(args):
    """`rapid mcp`: write the MCP servers of the project in the format of one editor or several.

    Returns 1 when an editor could not be written (the others are written all the same), else None."""
    print_step(tr("Configuring MCP..."))
    requested = getattr(args, "ide", None)
    scope = getattr(args, "scope", None)
    if requested:
        try:
            ides = _mcp_ides(requested)
        except ValueError as exc:
            _print_mcp_error(str(exc))
            return 1
    else:
        ide_options = SUPPORTED_MCP_IDES
        ide_choice = prompt_menu("Selecciona IDE/editor MCP", ide_options)
        if ide_choice is None:
            print_warning(tr("MCP configuration cancelled."))
            return
        ides = [ide_options[ide_choice]]

    scopes: dict[str, str] = {}
    if len(ides) == 1 and not scope:
        scope_options = resolve_supported_mcp_scopes(ides[0])
        scope_choice = prompt_menu(
            tr("Choose the MCP scope for {value}").format(value=ides[0]),
            scope_options,
        )
        if scope_choice is None:
            print_warning(tr("MCP configuration cancelled."))
            return
        scopes[ides[0]] = scope_options[scope_choice]
    else:
        for ide in ides:
            supported = resolve_supported_mcp_scopes(ide)
            # Several editors at once ask nothing: each takes the project file, or the only one it has.
            scopes[ide] = scope or ("project" if "project" in supported else supported[0])

    topo_file = PROJECT_RAPID_DIR / "standards" / "topology.md"
    if not topo_file.exists():
        choice = prompt_menu(
            tr("No Rapid OS initialization was found for MCP."),
            ("continue with a minimal MCP setup", "cancel"),
        )
        if choice != 0:
            print_warning(tr("MCP configuration cancelled."))
            return
        safe_write_text(
            topo_file,
            "# Topology\n\nMinimal MCP setup for standalone rapid mcp usage.\n",
            encoding="utf-8",
            backup=True,
            create_parents=True,
        )
        if not CONFIG_FILE.exists():
            save_project_config({"tools": []}, PROJECT_RAPID_DIR, CONFIG_FILE)

    topo_content = topo_file.read_text(encoding="utf-8")
    config = _load_config_with_warning(CONFIG_FILE)
    tools = config.get("tools", [])
    mcp_config = build_mcp_config(topo_content, tools, CURRENT_DIR, TEMPLATES_DIR)

    for warning in mcp_config.warnings:
        print_warning(warning.message)

    failed = False
    for ide in ides:
        try:
            target = resolve_mcp_install_target(ide, scopes[ide], CURRENT_DIR)
            rendered_content = render_mcp_install_content(target, mcp_config)
            written_path = write_mcp_install_target(target, rendered_content)
        except ValueError as exc:
            _print_mcp_error(f"{ide}: {exc}" if len(ides) > 1 else str(exc))
            failed = True
            continue
        print_success(tr("MCP configuration ({ide}, {value}): {written_path}").format(ide=ide, value=scopes[ide], written_path=written_path))
        legacy = leftover_legacy_file(target)
        if legacy is not None:
            print_warning(
                tr((
                    "{legacy} is Antigravity's old file and was not touched; Antigravity uses {written_path}. If it "
                    "has servers you want to keep, copy them to the new one."
                )).format(legacy=legacy, written_path=written_path)
            )
    return 1 if failed else None


def scope_feature(args):
    print("\n🔭 SCOPE WIZARD")
    print("Modo:")
    print(" 1) new feature")
    print(" 2) refactor")
    print(" 3) bugfix")
    print(" 4) legacy hardening")
    print(tr("Tip: use commas or semicolons for list answers."))

    spec = ScopeSpec(
        initiative_name=input(tr("Initiative name: ")).strip(),
        mode=normalize_mode(input(tr("Mode [1]: ")).strip()),
        business_objective=input(tr("Business goal: ")).strip(),
        problem_statement=input(tr("Problem to solve: ")).strip(),
        scope=parse_list(input(tr("Scope: ")).strip()),
        out_of_scope=parse_list(input(tr("Out of scope: ")).strip()),
        actors_users=parse_list(input(tr("Actors/users: ")).strip()),
        main_flow=parse_list(input(tr("Main flow: ")).strip()),
        edge_cases=parse_list(input(tr("Edge cases: ")).strip()),
        business_rules=parse_list(input(tr("Business rules: ")).strip()),
        technical_constraints=parse_list(input(tr("Technical constraints: ")).strip()),
        affected_files_modules=parse_list(
            input(tr("Affected files/modules, if known: ")).strip()
        ),
        data_impact=input(tr("Data impact: ")).strip(),
        acceptance_criteria=parse_list(input(tr("Acceptance criteria: ")).strip()),
        testing_strategy=parse_list(input(tr("Test strategy: ")).strip()),
        implementation_tasks=parse_list(input(tr("Implementation tasks: ")).strip()),
    )

    for target in write_scope_artifacts(spec, CURRENT_DIR):
        print_success(tr("{name} created").format(name=target.name))

    if getattr(args, "register", False):
        try:
            registry = SpecRegistry(CURRENT_DIR, PROJECT_RAPID_DIR)
            explicit_spec_id = getattr(args, "spec_id", None)
            rev_input = spec_revision_from_scope(
                spec,
                spec_id=explicit_spec_id,
                revision=1,
            )
            created_record = registry.create(rev_input)
            requested_status = getattr(args, "status", None)
            if requested_status == "ready":
                created_record = registry.set_status(
                    created_record.id,
                    SpecStatus.READY,
                )
            print_success(
                tr("Spec '{id}' registered (r{current_revision}, status={value})").format(id=created_record.id, current_revision=created_record.current_revision, value=created_record.status.value)
            )
        except SpecRegistryError as exc:
            print(f"{exc.code} {exc}", file=sys.stderr)
            sys.exit(1)
        except ValueError as exc:
            print(f"RAPID801 {exc}", file=sys.stderr)
            sys.exit(1)
    return 0


DEPLOY_ACTIONS = ("recommend", "scaffold", "verify")


def deploy_assistant(args):
    """Print the deployment template of a platform. Writes nothing: the project document is
    `docs/DEPLOYMENT.md`, which the onboarding (or `rapid setup doc deployment --reopen`) writes.

    `recommend`, `scaffold` and `verify` are the deploy run's subcommands (/rapid-deploy)."""
    if getattr(args, "target", None) in DEPLOY_ACTIONS and not getattr(args, "target_option", None):
        return deploy_action(args.target, args)
    deploy_dir = TEMPLATES_DIR / "deploy"
    available = sorted({p.stem.removesuffix(".es") for p in deploy_dir.glob("*.md")})
    raw_target = getattr(args, "target_option", None) or getattr(args, "target", None)
    if not raw_target:
        print(tr("RAPID1413 Give the platform with --target. Available: {available_list}.").format(available_list=', '.join(available)), file=sys.stderr)
        sys.exit(1)
    try:
        target = validate_identifier(raw_target, "deploy target")
        language = i18n.current_language()
        template_name = f"{target}.es.md" if language == "es" else f"{target}.md"
        tpl = resolve_child_path(deploy_dir, template_name, single_segment=True)
        if language == "es" and not tpl.is_file():
            tpl = resolve_child_path(deploy_dir, f"{target}.md", single_segment=True)
    except ValueError as exc:
        print_error(str(exc))
        return
    if not tpl.is_file():
        print(
            tr("RAPID1413 Unknown platform '{target}'. Available: {available_list}.").format(target=target, available_list=', '.join(available)),
            file=sys.stderr,
        )
        sys.exit(1)
    print(read_text_best_effort(tpl).rstrip("\n"))
    print(tr("\nTo leave the project document (docs/DEPLOYMENT.md): rapid setup doc deployment --reopen"))
    return 0


def deploy_action(action, args):
    """`rapid deploy recommend|scaffold|verify`. Rapid OS generates and verifies; it never deploys."""
    from rapid_os.orchestration import deploy, deploy_artifacts

    as_json = getattr(args, "json", False)
    try:
        if action == "recommend":
            needs = [item.strip() for item in (getattr(args, "needs", None) or "").split(",") if item.strip()]
            result = deploy.recommend_for_project(
                CURRENT_DIR, PROJECT_RAPID_DIR, TEMPLATES_DIR, profile=getattr(args, "profile", None), needs=needs
            )
            if as_json:
                print(json.dumps(result, ensure_ascii=False, indent=2))
            else:
                for line in deploy.recommend_lines(result):
                    print(line)
            return 0
        if in_rapid_home():
            print(tr(NOT_A_PROJECT_MESSAGE).format(rapid_dir=PROJECT_RAPID_DIR), file=sys.stderr)
            sys.exit(1)
        run = deploy_artifacts.active_deploy_run(CURRENT_DIR, PROJECT_RAPID_DIR)
        if action == "scaffold":
            result = deploy_artifacts.scaffold(run, TEMPLATES_DIR)
            lines = deploy_artifacts.scaffold_lines(result)
            exit_code = 0
        else:
            result = deploy_artifacts.verify(run, TEMPLATES_DIR)
            lines = deploy_artifacts.verify_lines(result)
            exit_code = 0 if result["passed"] else 1
            for item in result["checks"]:
                if item["status"] == "SKIPPED":
                    print(f"WARNING {item['detail']} ({tr(item['check'])})", file=sys.stderr)
    except deploy.DeployError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
    if as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for line in lines:
            print(line)
    if exit_code:
        if as_json:
            print(tr("{VERIFY_CODE} The deployment verification failed.").format(VERIFY_CODE=deploy_artifacts.VERIFY_CODE), file=sys.stderr)
        sys.exit(exit_code)
    return 0


def add_visual_reference(args):
    path_value = args.path
    if not path_value:
        path_value = prompt_input("Image path (0 to cancel): ")
        if path_value is None:
            print_warning(tr("Visual reference cancelled."))
            return

    src = Path(path_value)
    if not src.exists() or not src.is_file():
        print_error(tr("The image does not exist"))
        return

    try:
        dest = resolve_child_path(
            CURRENT_DIR / "references", src.name, single_segment=True
        )
    except ValueError as exc:
        print_error(str(exc))
        return

    safe_copy_file(src, dest, backup=False, create_parents=True)
    desc = input(tr("Image description: "))
    meta = dest.parent / "VISION_CONTEXT.md"
    safe_append_text(
        meta,
        f"\n- **{src.name}**: {desc}",
        encoding="utf-8",
        create_parents=True,
    )
    print_success(tr("Reference added"))
    regenerate_context()


def refine_standard(args):
    path = Path(args.file)
    if not path.exists():
        print_error(tr("The file does not exist"))
        return
    print(
        tr("Prompt for the AI: ACT AS ARCHITECT. REFINE:\n\n{value}").format(value=read_text_best_effort(path))
    )


def generate_prompt(args):
    """Generate an optimized prompt from the project context."""
    if not PROJECT_RAPID_DIR.exists():
        print_error(tr("No Rapid OS project was found. Run 'rapid init' first."))
        return

    print(tr("\n🔮 PROMPT GENERATOR"))
    print(tr(" 1) New project (Start)"))
    print(tr(" 2) Refactoring (Refine)"))

    try:
        option = input(tr("Option [1]: ")).strip()
    except EOFError:
        option = "1"

    is_refactor = option == "2"

    # 1. Analizar Contexto
    context_files = []
    if (PROJECT_RAPID_DIR / "standards" / "business.md").exists():
        context_files.append("business.md (Reglas de Negocio)")
    if (PROJECT_RAPID_DIR / "standards" / "tech-stack.md").exists():
        context_files.append(tr("tech-stack.md (Tech stack)"))

    specs_path = CURRENT_DIR / "SPECS.md"
    has_specs = specs_path.exists()
    if has_specs:
        context_files.append("SPECS.md (Especificaciones)")

    skills = []
    for d in [CURRENT_DIR / ".cursor" / "skills", CURRENT_DIR / ".agent" / "skills"]:
        if d.exists():
            skills.extend([s.name for s in d.iterdir() if d.is_dir()])

    # 2. Construir Prompt
    prompt = "# 🧠 SYSTEM PROMPT: ACT AS SENIOR SOFTWARE ARCHITECT\n\n"
    prompt += tr("## PROJECT CONTEXT\n")
    prompt += tr((
        "You are working in a **Rapid OS** environment. You must STRICTLY follow the rule files in "
        "`.rapid-os/standards/`.\n\n"
    ))

    if context_files:
        prompt += "### 📂 FUENTES DE VERDAD ACTIVAS:\n"
        for f in context_files:
            prompt += f"- {f}\n"

    if skills:
        prompt += tr("\n### 🛠️ AVAILABLE SKILLS:\n")
        prompt += tr("You have access to specialized tools: {skills_list}. Use them if needed.\n").format(skills_list=', '.join(skills))

    if is_refactor:
        prompt += tr("\n## 🎯 GOAL: REFACTORING\n")
        prompt += (
            tr("1.  **ANALYSIS**: Read `business.md` and compare it with the current code.\n")
        )
        prompt += tr("2.  **DETECTION**: Find violations of the new rules.\n")
        prompt += tr("3.  **PLAN**: List the changes before making them.\n")
        prompt += tr("4.  **ACTION**: Refactor, putting maintainability and compliance with the rules first.\n")
    else:
        prompt += tr("\n## 🚀 GOAL: PROJECT START\n")
        if has_specs:
            prompt += (
                tr("Implement the feature described in **SPECS.md** step by step.\n")
            )
        else:
            prompt += tr("Lay out the initial project following `tech-stack.md`.\n")
        prompt += tr("- Create the folder structure first.\n")
        prompt += tr("- Set up the base environment.\n")

    prompt += "\n## 🛡️ REGLAS DE ORO\n"
    prompt += tr("1. Do not invent rules that contradict `business.md`.\n")
    prompt += tr("2. If information is missing, ASK.\n")
    prompt += tr("3. Use Clean Architecture and SOLID principles.\n")

    print("\n" + "=" * 50)
    print(tr("✂️  COPY THIS PROMPT INTO YOUR AGENT (CURSOR/CLAUDE)"))
    print("=" * 50 + "\n")
    print(prompt)
    print("\n" + "=" * 50)


def render_validation_report(report, json_output=False, strict=False, actions=None):
    if json_output:
        payload = report.to_dict(strict=strict)
        if actions:
            payload["person_actions"] = actions
        print(json.dumps(payload, indent=2))
        return report.exit_code(strict=strict)

    for diagnostic in report.diagnostics:
        line = f"[{diagnostic.level}] {diagnostic.code} {diagnostic.message}"
        if diagnostic.path:
            line += f" ({diagnostic.path})"
        print(line)
        if diagnostic.hint:
            print(f"  hint: {diagnostic.hint}")

    counts = report.counts()
    print(
        "Summary: "
        f"{counts[INFO]} info, {counts[WARNING]} warning, {counts[ERROR]} error"
    )
    for line in person_action_lines(actions or []):
        print(line)
    return report.exit_code(strict=strict)


def validate_command(args):
    report = validate_project(
        PROJECT_RAPID_DIR,
        CURRENT_DIR,
        CONFIG_FILE,
        TEMPLATES_DIR,
        DEFAULT_AGENT_REGISTRY,
    )
    from rapid_os.orchestration.session import validate_session
    session_report = validate_session(PROJECT_RAPID_DIR, CURRENT_DIR)
    report = report.merge(session_report, _journal_report())
    sys.exit(render_validation_report(report, args.json, args.strict))


def _journal_report():
    """RAPID1459: the journal of `rapid note` has an entry that cannot be read or does not chain."""
    from rapid_os.domain.journal import JOURNAL_CHAIN_CODE, JournalError
    from rapid_os.orchestration.journal import entries_path, verified_entries

    try:
        verified_entries(PROJECT_RAPID_DIR)
    except JournalError as exc:
        return ValidationReport((
            Diagnostic(
                ERROR, JOURNAL_CHAIN_CODE,
                f"The journal does not hold: {exc}. A note was changed, removed or inserted by hand.",
                entries_path(PROJECT_RAPID_DIR),
                hint="Restore .rapid-os/journal/entries.jsonl from git (`git checkout -- .rapid-os/journal/`). "
                "Notes are added only with `rapid note`.",
            ),
        ))
    return ValidationReport(tuple(_seal_diagnostics()))


def _seal_diagnostics() -> list:
    """RAPID1465: a seal of the journal that does not hold. RAPID1466: a closed exploration of a corporate project
    without a seal. RAPID1453: seals that cannot be verified here (no ssh-keygen)."""
    from rapid_os.domain.journal import JournalError
    from rapid_os.domain.journal_seal import SEAL_CODE, UNSEALED_CODE
    from rapid_os.domain.signing import SIGNING_SETUP_CODE
    from rapid_os.orchestration.journal_seal import check_seals, seals_path

    if not PROJECT_RAPID_DIR.is_dir():
        return []
    try:
        check = check_seals(PROJECT_RAPID_DIR)
    except JournalError as exc:
        if exc.code != SEAL_CODE:
            return []  # a broken chain is RAPID1459, reported above
        return [Diagnostic(ERROR, SEAL_CODE, f"The seals of the journal cannot be read: {exc}.",
                           seals_path(PROJECT_RAPID_DIR),
                           hint="Restore .rapid-os/journal/seals.jsonl from git (`git checkout -- .rapid-os/journal/`).")]
    found = [
        Diagnostic(
            ERROR, SEAL_CODE,
            f"The seal of the journal at {seal.entry_id} (signer {seal.signer}, {seal.sealed_at}) does not hold: "
            f"{reason}. The journal or .rapid-os/allowed_signers changed after the person sealed it.",
            seals_path(PROJECT_RAPID_DIR),
            hint="Restore .rapid-os/journal/ and .rapid-os/allowed_signers from git. If the change is legitimate, "
            "the person seals the journal again with `rapid note seal` in their terminal.",
        )
        for seal, reason in check.broken
    ]
    if check.unverified:
        found.append(Diagnostic(
            WARNING, SIGNING_SETUP_CODE,
            "The journal has seals, and ssh-keygen (OpenSSH) is not on the PATH: they cannot be verified here.",
            seals_path(PROJECT_RAPID_DIR),
            hint="Install the OpenSSH client (Windows: optional feature 'OpenSSH Client').",
        ))
    elif _current_archetype() == "corporate":
        from rapid_os.domain.explore import ExploreError
        from rapid_os.orchestration.explore import list_sessions

        try:
            closed = [s for s in list_sessions(PROJECT_RAPID_DIR) if not s.active]
        except ExploreError:
            closed = []
        unsealed = [s.id for s in closed if not check.sealed(s.id)]
        if unsealed:
            found.append(Diagnostic(
                WARNING, UNSEALED_CODE,
                f"Closed exploration(s) without a seal: {', '.join(unsealed)}. In a corporate project a run starts "
                "from an exploration (`rapid start <mode> --from-exploration`) only once the person sealed its notes.",
                seals_path(PROJECT_RAPID_DIR),
                hint="Review JOURNAL.md and seal it in your own terminal: rapid note seal.",
            ))
    return found


def note_command(args):
    """`rapid note <kind> "<text>"` and `rapid note list`."""
    from rapid_os.domain.journal import JournalError, JournalSummary
    from rapid_os.orchestration.journal import add_note, verified_entries

    as_json = getattr(args, "json", False)
    if args.kind == "seal":
        return _note_seal(as_json)
    try:
        if args.kind == "list":
            entries = verified_entries(PROJECT_RAPID_DIR)
            if args.filter_kind:
                entries = [e for e in entries if e.kind == args.filter_kind]
            if args.session:
                entries = [e for e in entries if e.session_id == args.session]
            if as_json:
                print(json.dumps(JournalSummary(tuple(entries)).to_dict(), ensure_ascii=False, indent=2))
                return 0
            if not entries:
                print("No notes yet. Add one with: rapid note <decision|learning|dead-end|debt|question> \"...\"")
            for entry in entries:
                files = f"  [{', '.join(entry.files)}]" if entry.files else ""
                print(f"{entry.id}  {entry.kind:<9} {entry.created_at}  {entry.author}: {entry.text}{files}")
            return 0
        if not PROJECT_RAPID_DIR.is_dir():
            print("RAPID907 No Rapid OS project in this folder: run rapid init or rapid setup first.", file=sys.stderr)
            sys.exit(1)
        session = _active_exploration()
        session_id, code_root = _note_context(session)
        entry = add_note(
            CURRENT_DIR, PROJECT_RAPID_DIR, kind=args.kind, text=args.text or "", files=args.file or (),
            session_id=session_id, work_root=code_root,
        )
        if session is not None:
            from rapid_os.orchestration.explore import after_note

            after_note(CURRENT_DIR, PROJECT_RAPID_DIR, session)
    except JournalError as exc:
        print(f"{exc.code} {exc}", file=sys.stderr)
        sys.exit(1)
    if as_json:
        print(json.dumps(entry.to_dict(), ensure_ascii=False, indent=2))
    else:
        print_success(f"{entry.id} {entry.kind}: {entry.text}")
    return 0


def _note_context(exploration):
    """The id and the code folder of a note: the active exploration's, else the active run's, else the checkout.
    A session that cannot be read, or a worktree that is gone, never loses the note."""
    from rapid_os.orchestration.explore import work_root

    if exploration is not None:
        return exploration.id, work_root(CURRENT_DIR, exploration)
    from rapid_os.orchestration.session import load_session
    from rapid_os.orchestration.workspace import WorkspaceError, resolve_workspace_cwd

    try:
        run = load_session(PROJECT_RAPID_DIR)
    except (OSError, ValueError):
        run = None
    if run is None:
        return "", CURRENT_DIR
    try:
        return run.active_run_id, resolve_workspace_cwd(CURRENT_DIR, PROJECT_RAPID_DIR)
    except WorkspaceError:
        return run.active_run_id, CURRENT_DIR


def _note_seal(as_json):
    """`rapid note seal`: the person signs the last entry of the journal with their SSH key, in their terminal."""
    from rapid_os.domain.journal import JournalError
    from rapid_os.domain.signing import SIGNING_SETUP_CODE, SigningError
    from rapid_os.orchestration.journal_seal import seal_journal
    from rapid_os.orchestration.lifecycle import human_terminal_refusal

    if not PROJECT_RAPID_DIR.is_dir():
        print("RAPID907 No Rapid OS project in this folder: run rapid init or rapid setup first.", file=sys.stderr)
        sys.exit(1)
    refusal = human_terminal_refusal(
        dict(os.environ), None, sys.stdin.isatty(), "Sealing the journal (rapid note seal)",
        "The person vouches for the journal with their own SSH key, in their own terminal.",
    )
    if refusal:
        print(refusal, file=sys.stderr)
        sys.exit(1)
    config, problem = _journal_signer()
    if problem:
        print(f"{SIGNING_SETUP_CODE} {problem} Nothing changed.", file=sys.stderr)
        sys.exit(1)
    try:
        seal = seal_journal(PROJECT_RAPID_DIR, config, reason="note seal")
    except (JournalError, SigningError) as exc:
        print(f"{exc.code} {exc}", file=sys.stderr)
        sys.exit(1)
    if as_json:
        print(json.dumps(seal.to_dict(), ensure_ascii=False, indent=2))
    else:
        print_success(f"Journal sealed up to {seal.entry_id} by {seal.signer} (.rapid-os/journal/seals.jsonl). "
                      "Commit it with the journal.")
    return 0


def _journal_signer():
    """`(config, None)` to seal the journal, or `(None, why not)`."""
    from rapid_os.adapters import ssh_signing

    config = ssh_signing.load_signing_config()
    if config is None:
        return None, ("Signing is not set up on this machine: run `rapid signing setup` in your own terminal and "
                      "commit .rapid-os/allowed_signers.")
    missing = [p for p in (config.key, config.public_key) if not p.exists()]
    if missing:
        return None, f"The signing key {missing[0]} no longer exists: run `rapid signing setup` again."
    if ssh_signing.find_ssh_keygen() is None:
        return None, "ssh-keygen (OpenSSH) is not on the PATH, so the journal cannot be sealed here."
    return config, None


def _active_exploration():
    """The active `rapid explore` session, or None (also when a session file cannot be read)."""
    from rapid_os.domain.explore import ExploreError
    from rapid_os.orchestration.explore import active_session

    try:
        return active_session(PROJECT_RAPID_DIR)
    except ExploreError:
        return None


def _no_active_run():
    from rapid_os.orchestration.session import load_session

    sess = load_session(PROJECT_RAPID_DIR)
    return not sess or not sess.active_run_id


def explore_command(args):
    """`rapid explore start|status|extend|end`: the free session of a prototype."""
    from rapid_os.domain.explore import ExploreError
    from rapid_os.domain.journal import JournalError
    from rapid_os.orchestration import explore

    as_json = getattr(args, "json", False)
    action = args.explore_action
    testing = getattr(args, "testing", None)
    if testing and action != "start":
        print(tr("RAPID1413 --testing only applies to explore start."), file=sys.stderr)
        sys.exit(1)
    if not PROJECT_RAPID_DIR.is_dir():
        print("RAPID907 No Rapid OS project in this folder: run rapid init or rapid setup first.", file=sys.stderr)
        sys.exit(1)
    try:
        if action == "status":
            view = explore.explore_view(CURRENT_DIR, PROJECT_RAPID_DIR)
            if as_json:
                print(json.dumps(view.to_dict(), ensure_ascii=False, indent=2))
            else:
                for line in view.lines():
                    print(line)
            return 0
        if action == "start":
            if not _no_active_run():
                print("RAPID1460 A run is active: finish or abort it before exploring.", file=sys.stderr)
                sys.exit(1)
            from rapid_os.orchestration.workspace import WorkspaceError

            if testing == "adaptive":
                if not as_json and sys.stdin.isatty():
                    try:
                        testing = input(tr("Testing strategy (tdd/off): ")).strip().lower()
                    except EOFError:
                        testing = ""
                if testing not in ("off", "tdd"):
                    raise ExploreError(tr("Choose --testing tdd or --testing off before starting."), "RAPID1413")
            # In mvp and corporate the exploration's code is not governed: it lives in a worktree of its own.
            try:
                session = explore.start_exploration(
                    CURRENT_DIR, PROJECT_RAPID_DIR, hypothesis=args.text or "", timebox=args.timebox or "",
                    isolated=_current_archetype() != "prototype", testing=testing or "off",
                )
            except WorkspaceError as exc:
                print(str(exc), file=sys.stderr)
                sys.exit(1)
            result = session.to_dict()
            message = f"{session.id} started: {session.hypothesis} (--testing {session.testing})" + (
                f" (timebox until {session.deadline})" if session.deadline else ""
            ) + (f"\nWorktree: {session.workspace_path} (branch {session.branch}); run rapid from this checkout."
                 if session.workspace_path else "")
        elif action == "clean":
            done = explore.clean_exploration(
                CURRENT_DIR, PROJECT_RAPID_DIR, args.text or "", force=getattr(args, "force", False),
                delete_branch=getattr(args, "delete_branch", False),
            )
            result = {"id": args.text, "done": done}
            message = " ".join(done)
        elif action == "extend":
            session = explore.extend_exploration(PROJECT_RAPID_DIR, args.text or "")
            result = session.to_dict()
            message = f"{session.id} extended until {session.deadline}"
        else:  # end
            session, note = explore.end_exploration(
                CURRENT_DIR, PROJECT_RAPID_DIR, outcome=args.outcome, conclusion=args.conclusion or ""
            )
            result = {**session.to_dict(), "note": note.to_dict()}
            message = f"{session.id} ended ({session.outcome}); recorded as {note.id} in JOURNAL.md"
    except (ExploreError, JournalError) as exc:
        print(f"{exc.code} {exc}", file=sys.stderr)
        sys.exit(1)
    if as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print_success(message)
    return 0


def prototype_command(args):
    """`rapid prototype summary` (DEMO.md) and `rapid prototype graduate` (a person, in their terminal)."""
    from rapid_os.domain.explore import ExploreError
    from rapid_os.domain.journal import JournalError
    from rapid_os.orchestration import prototype

    as_json = getattr(args, "json", False)
    if not PROJECT_RAPID_DIR.is_dir():
        print("RAPID907 No Rapid OS project in this folder: run rapid init or rapid setup first.", file=sys.stderr)
        sys.exit(1)
    if args.prototype_action == "summary":
        out = args.out or prototype.DEMO_FILE
        try:
            target = resolve_child_path(CURRENT_DIR, out)
        except ValueError as exc:
            print(f"RAPID1413 --out must be a path inside the project: {exc}", file=sys.stderr)
            sys.exit(1)
        try:
            path, facts = prototype.write_summary(CURRENT_DIR, PROJECT_RAPID_DIR, out=str(target.relative_to(CURRENT_DIR)),
                                                  session_id=args.session or "")
        except (ExploreError, JournalError) as exc:
            print(f"{exc.code} {exc}", file=sys.stderr)
            sys.exit(1)
        rel = path.relative_to(CURRENT_DIR).as_posix()
        if as_json:
            print(json.dumps({
                "schema_version": 1,
                "file": rel,
                "sessions": [s.to_dict() for s in facts.sessions],
                "commits": list(facts.commits),
                "notes": len(facts.entries),
                "violations": list(facts.violations),
            }, ensure_ascii=False, indent=2))
        else:
            print_success(f"{rel} written: {len(facts.sessions)} session(s), {len(facts.entries)} note(s).")
        return 0

    from rapid_os.orchestration.lifecycle import human_terminal_refusal

    refusal = human_terminal_refusal(
        dict(os.environ), None, sys.stdin.isatty(), "Graduating a prototype (rapid prototype graduate)",
        "The person decides that a prototype becomes a product, in their own terminal.",
    )
    if refusal:
        print(refusal, file=sys.stderr)
        sys.exit(1)
    print(tr((
        "rapid prototype graduate moves this project to mvp: governed runs with tests and human approval. The "
        "architecture stays layered (now checked by gate.architecture), coding-rules.md and security.md are "
        "regenerated (copies in .rapid-os/backups/) and the skipped documents are asked for again."
    )))
    answer = input(tr("Graduate the prototype? [y/N]: ")).strip().lower()
    if answer not in ("s", "si", "sí", "y", "yes"):
        print("Nothing changed.")
        return 0
    try:
        result = prototype.graduate(CURRENT_DIR, PROJECT_RAPID_DIR, CONFIG_FILE, TEMPLATES_DIR)
    except (prototype.PrototypeError, ExploreError, JournalError) as exc:
        print(f"{exc.code} {exc}", file=sys.stderr)
        sys.exit(1)
    for warning in result.warnings:
        print(f"WARNING {warning}", file=sys.stderr)
    regenerate_context()
    print_success(f"The project is an mvp now. Read GRADUATION.md (recorded as {result.note_id} in JOURNAL.md).")
    _seal_after_graduation()
    if result.reopened:
        print(f"Next: /rapid-init drafts {', '.join(result.reopened)} from JOURNAL.md and GRADUATION.md; then "
              "review the drafts and run rapid setup finish.")
    else:
        print("Next: rapid setup finish, then /rapid-feature.")
    return 0


def _seal_after_graduation():
    """Graduating seals the journal of the prototype with the person's key, when signing is set up here."""
    from rapid_os.adapters import ssh_signing
    from rapid_os.domain.journal import JournalError
    from rapid_os.domain.signing import SigningError
    from rapid_os.orchestration.journal_seal import seal_journal

    if ssh_signing.load_signing_config() is None:
        print("The journal is not sealed: signing is not set up on this machine. Once it is "
              "(`rapid signing setup`), seal it with `rapid note seal`.")
        return
    config, problem = _journal_signer()
    if problem:
        print(f"WARNING RAPID1453 The journal is not sealed: {problem}", file=sys.stderr)
        return
    try:
        seal = seal_journal(PROJECT_RAPID_DIR, config, reason="prototype graduate")
    except (JournalError, SigningError) as exc:
        print(f"WARNING {exc.code} The journal is not sealed: {exc}. Seal it later with `rapid note seal`.",
              file=sys.stderr)
        return
    print_success(f"Journal sealed up to {seal.entry_id} by {seal.signer} (.rapid-os/journal/seals.jsonl).")


def _print_explore_next(as_json):
    from rapid_os.domain.explore import ExploreError
    from rapid_os.orchestration.explore import explore_view

    try:
        view = explore_view(CURRENT_DIR, PROJECT_RAPID_DIR)
    except ExploreError as exc:
        print(f"{exc.code} {exc}", file=sys.stderr)
        sys.exit(1)
    if as_json:
        print(json.dumps(view.to_dict(), ensure_ascii=False, indent=2))
    else:
        for line in view.lines():
            print(line)
    return 0


def _agent_shortcuts_or_hooks_installed():
    """True when the project has /rapid-<mode> shortcuts or Rapid OS hooks that call `rapid`."""
    from rapid_os.adapters.agent_hooks import installed_targets
    from rapid_os.adapters.shortcut_installer import ShortcutError, list_entries, resolve_harness_ids

    if installed_targets(CURRENT_DIR):
        return True
    try:
        tools = load_project_config(CONFIG_FILE).get("tools", [])
        entries, _skipped = list_entries(
            CURRENT_DIR, resolve_harness_ids(None, tools), TEMPLATES_DIR
        )
    except (ShortcutError, OSError, ValueError):
        return False
    return any(entry.state in ("installed", "outdated") for entry in entries)


TEST_COMMAND_MISSING_CODE = "RAPID1426"


def _test_command_found(command) -> bool:
    """Whether `command[0]` can be run: on the PATH (Windows tries `.cmd` and `.exe` too) or relative to the project."""
    first = str(command[0])
    return bool(shutil.which(first)) or (CURRENT_DIR / first).exists()


def _missing_test_command_message():
    """RAPID1426 text when the project's `test_command` cannot be run, with the catalog's proposal; else None."""
    config = _load_config_with_warning(CONFIG_FILE) if Path(CONFIG_FILE).exists() else {}
    command = config.get("test_command")
    if not isinstance(command, list) or not command or _test_command_found(command):
        return None
    message = (
        tr((
            "{TEST_COMMAND_MISSING_CODE} test_command ('{value}') cannot run: '{value2}' is not on the PATH, so "
            "`rapid task done` and the baseline will fail with \"command not found\"."
        )).format(TEST_COMMAND_MISSING_CODE=TEST_COMMAND_MISSING_CODE, value=display_command(command), value2=command[0])
    )
    items = _catalog_test_command_items()
    if items:
        per_component = "; ".join(f"{item['component']}: {display_command(item['command'])}" for item in items)
        message += (
            tr((
                " For this project's stacks the catalog proposes {per_component}. Apply it with `rapid setup set "
                "test-command --recommended`."
            )).format(per_component=per_component)
        )
    else:
        message += tr(" Fix it with `rapid setup set test-command '<command>'`.")
    return message


def _catalog_test_command_items(state=None, catalog=None):
    """`{component, stack, root, command}` the catalog proposes for the decided stacks (empty when it has none)."""
    from rapid_os.adapters.setup_store import read_setup_file
    from rapid_os.orchestration.setup_conductor import catalog_test_commands

    if state is None:
        state, _error = read_setup_file(PROJECT_RAPID_DIR)
    if state is None or not state.stacks:
        return []
    if catalog is None:
        try:
            catalog = _load_setup_inputs()[0]
        except SystemExit:
            return []
    return catalog_test_commands(state, catalog)


def _mojibake_diagnostics():
    """RAPID1425: specs and onboarding documents that hold UTF-8 text read as cp1252 (`Ã³` for `ó`)."""
    found = []

    def strings(value):
        if isinstance(value, str):
            yield value
        elif isinstance(value, dict):
            for item in value.values():
                yield from strings(item)
        elif isinstance(value, (list, tuple)):
            for item in value:
                yield from strings(item)

    try:
        registry = SpecRegistry(CURRENT_DIR, PROJECT_RAPID_DIR)
        for record in registry.list_specs():
            revision = registry.get_revision(record.id, revision=record.current_revision)
            sample = next((s for s in (find_mojibake(t) for t in strings(revision.to_dict())) if s), None)
            if sample:
                found.append(
                    Diagnostic(
                        WARNING,
                        MOJIBAKE_CODE,
                        tr((
                            "The spec '{id}' (r{current_revision}) contains \"{sample}\": UTF-8 read as cp1252. "
                            "Stored specs are not rewritten (the registry has fingerprints): create a new revision "
                            "with the right text (`rapid spec revise`). A revision fixes the text but not the id; if "
                            "the id came out altered too, a new spec is needed."
                        )).format(id=record.id, current_revision=record.current_revision, sample=sample),
                        PROJECT_RAPID_DIR / "specs" / record.id,
                    )
                )
    except Exception:  # a broken registry is reported by its own validation
        pass
    docs_dir = CURRENT_DIR / "docs"
    if docs_dir.is_dir():
        for path in sorted(docs_dir.glob("*.md")):
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            if "rapid-doc:" not in text[:400]:
                continue  # only the documents of the onboarding
            sample = find_mojibake(text)
            if sample:
                found.append(
                    Diagnostic(
                        WARNING,
                        MOJIBAKE_CODE,
                        tr((
                            "{name} contains \"{sample}\": UTF-8 read as cp1252. Rewrite it with `rapid setup doc "
                            "<id> --source drafted --replace --file <path>` from a UTF-8 file."
                        )).format(name=path.name, sample=sample),
                        path,
                    )
                )
    return found


def _ci_workflow_diagnostics():
    """RAPID1443: a security workflow that this version would write differently (H-78). Warning when an
    earlier version wrote it and nobody edited it (regenerating replaces it); info when the person edited it
    (regenerating writes the new one beside it as `.new`). Only workflows that exist are looked at."""
    from rapid_os.adapters.setup_store import read_setup_file
    from rapid_os.domain.security import CI_WORKFLOW_PREFIX
    from rapid_os.orchestration import setup_apply as apply

    workflows_dir = CURRENT_DIR / Path(CI_WORKFLOW_PREFIX).parent
    if not any(workflows_dir.glob(Path(CI_WORKFLOW_PREFIX).name + "-*.yml")):
        return []
    state, _error = read_setup_file(PROJECT_RAPID_DIR)
    if state is None or not state.stacks:
        return []
    try:
        items = apply.ci_workflows_status(CURRENT_DIR, TEMPLATES_DIR, state)
    except apply.SetupApplyError:
        return []
    found = []
    for item in items:
        path = CURRENT_DIR / item["file"]
        if item["status"] == "outdated":
            found.append(Diagnostic(
                WARNING, "RAPID1443",
                tr((
                    "{file} was generated by an earlier version of Rapid OS and does not audit what this version "
                    "audits (dependencies in each component's folder, scanners that do not block one another)."
                )).format(file=item['file']),
                path, hint=tr("Run '{CI_REGENERATE_COMMAND}': it replaces it (copy in .rapid-os/backups/).").format(CI_REGENERATE_COMMAND=CI_REGENERATE_COMMAND),
            ))
        elif item["status"] == "edited":
            found.append(Diagnostic(
                INFO, "RAPID1443",
                tr("{file} does not match the one this version of Rapid OS generates, and it was edited.").format(file=item['file']),
                path, hint=tr((
                    "'{CI_REGENERATE_COMMAND}' does not overwrite it: it writes the new one next to it as .new so "
                    "you can compare them."
                )).format(CI_REGENERATE_COMMAND=CI_REGENERATE_COMMAND),
            ))
    return found


STANDARDS_REGENERATE_COMMAND = "rapid setup standards --regenerate"
STANDARDS_OUTDATED_CODE = "RAPID1444"


def _macos_diagnostics():
    """RAPID1451: the project has an iOS stack and this system is not macOS, where its tests and builds run."""
    from rapid_os.adapters.setup_store import read_setup_file
    from rapid_os.domain.catalog import MACOS_CODE, macos_note

    state, _error = read_setup_file(PROJECT_RAPID_DIR)
    if state is None:
        return []
    note = macos_note(state.stack_ids, sys.platform)
    if note is None:
        return []
    return [Diagnostic(
        WARNING, MACOS_CODE, note.removeprefix(f"{MACOS_CODE} "), PROJECT_RAPID_DIR / "setup.json",
        hint=tr("Use a Mac with Xcode, or a macOS runner in CI, for 'swift test' and to build the app."),
    )]


def _standards_diagnostics():
    """RAPID1444: a standard (security.md, coding-rules.md) that this version would write differently (H-79).
    Warning when Rapid OS wrote it and nobody edited it (regenerating replaces it) or when it has no stamp (an
    earlier version wrote it before the stamp, or the person did; regenerating writes the new one as `.new`);
    info when the person edited a stamped one. Only standards that exist are looked at."""
    from rapid_os.adapters.setup_store import read_setup_file
    from rapid_os.orchestration import setup_apply as apply

    if not (PROJECT_RAPID_DIR / "standards").is_dir():
        return []
    state, _error = read_setup_file(PROJECT_RAPID_DIR)
    if state is None:
        return []
    try:
        items = apply.standards_status(PROJECT_RAPID_DIR, TEMPLATES_DIR, state)
    except apply.SetupApplyError:
        return []
    found = []
    for item in items:
        path = CURRENT_DIR / item["file"]
        pending_new = path.with_name(path.name + ".new")
        if pending_new.is_file():
            # The person still has to decide: until the `.new` is renamed and regenerated, the agent reads the old one.
            found.append(Diagnostic(
                INFO, STANDARDS_OUTDATED_CODE,
                tr((
                    "{file}.new is still next to {file}: compare it and rename it, or delete it. Meanwhile the agent "
                    "reads the old one."
                )).format(file=item['file']),
                pending_new,
                hint=tr("After renaming it, run '{STANDARDS_REGENERATE_COMMAND}' to regenerate AGENTS.md/CLAUDE.md.").format(STANDARDS_REGENERATE_COMMAND=STANDARDS_REGENERATE_COMMAND),
            ))
        if item["status"] == "outdated":
            found.append(Diagnostic(
                WARNING, STANDARDS_OUTDATED_CODE,
                tr((
                    "{file} was written by an earlier version of Rapid OS and this version would write it "
                    "differently (for example, new supply-chain rules): the agent does not see them."
                )).format(file=item['file']),
                path, hint=tr((
                    "Run '{STANDARDS_REGENERATE_COMMAND}': it replaces it (copy in .rapid-os/backups/) and "
                    "regenerates AGENTS.md/CLAUDE.md."
                )).format(STANDARDS_REGENERATE_COMMAND=STANDARDS_REGENERATE_COMMAND),
            ))
        elif item["status"] == "unmarked":
            found.append(Diagnostic(
                WARNING, STANDARDS_OUTDATED_CODE,
                tr((
                    "{file} does not match the one this version of Rapid OS writes and has no Rapid OS mark (an "
                    "earlier version than 3.2.0rc5 wrote it, or the person did): the agent does not see the new "
                    "rules."
                )).format(file=item['file']),
                path, hint=tr((
                    "'{STANDARDS_REGENERATE_COMMAND}' does not overwrite it: it writes the new one next to it as "
                    ".new so you can compare them."
                )).format(STANDARDS_REGENERATE_COMMAND=STANDARDS_REGENERATE_COMMAND),
            ))
        elif item["status"] == "unstamped":
            found.append(Diagnostic(
                INFO, STANDARDS_OUTDATED_CODE,
                tr("{file} is already the one this version of Rapid OS writes; it only lacks the Rapid OS mark.").format(file=item['file']),
                path, hint=tr("'{STANDARDS_REGENERATE_COMMAND}' adds the mark in place (the content does not change).").format(STANDARDS_REGENERATE_COMMAND=STANDARDS_REGENERATE_COMMAND),
            ))
        elif item["status"] == "edited":
            found.append(Diagnostic(
                INFO, STANDARDS_OUTDATED_CODE,
                tr("{file} does not match the one this version of Rapid OS writes, and it was edited.").format(file=item['file']),
                path, hint=tr((
                    "'{STANDARDS_REGENERATE_COMMAND}' does not overwrite it: it writes the new one next to it as "
                    ".new so you can compare them."
                )).format(STANDARDS_REGENERATE_COMMAND=STANDARDS_REGENERATE_COMMAND),
            ))
    return found


def _current_archetype():
    """The archetype of the project: the one in `.rapid-os/setup.json`, else read from its coding rules."""
    from rapid_os.adapters.setup_store import read_setup_file
    from rapid_os.domain.setup import ARCHETYPES

    state, _error = read_setup_file(PROJECT_RAPID_DIR)
    if state is not None and state.archetype in ARCHETYPES:
        return state.archetype
    rules = PROJECT_RAPID_DIR / "standards" / "coding-rules.md"
    try:
        text = rules.read_text(encoding="utf-8").upper()
    except (OSError, UnicodeDecodeError):
        return "mvp"
    if "PROTOTYPE" in text:
        return "prototype"
    return "corporate" if "CORPORATE" in text else "mvp"


def _sync_installed_extras(harnesses, *, regenerate=True, manage_gitignore=True):
    """Only project-writing entry points discover tools. Leave read-only commands and previews alone."""
    from rapid_os.adapters import extras
    from rapid_os.domain.agents import generate_project_contexts

    if not CONFIG_FILE.is_file() or in_rapid_home():
        return
    config = _load_config_with_warning(CONFIG_FILE)
    if not set(harnesses).intersection(config.get("tools", ())):
        return
    updated, notes = extras.sync_project(
        config, CURRENT_DIR, Path.home(), TEMPLATES_DIR, manage_gitignore=manage_gitignore,
    )
    for note in notes:
        print(f"NOTE {note}", file=sys.stderr)
    if updated == config:
        return
    save_project_config(updated, PROJECT_RAPID_DIR, CONFIG_FILE)
    if regenerate:
        with contextlib.redirect_stdout(sys.stderr):
            generate_project_contexts(CURRENT_DIR, PROJECT_RAPID_DIR, updated, preserve_edits=True)
    print(tr("Project extras: {listed}.").format(
        listed=", ".join(extras.project_extras(updated)) or tr("none")), file=sys.stderr)


def _extras_diagnostics(in_project):
    """RAPID1323: an extra the project uses that is missing for the user (or CodeGraph without an index);
    RAPID1324: a copy of ponytail that `rapid extras` installed and a newer Rapid OS bundles differently."""
    from rapid_os.adapters import extras

    diagnostics = []
    try:
        bundle = extras.load_ponytail(TEMPLATES_DIR)
    except extras.ExtrasError:
        return diagnostics
    home = Path.home()
    states = {h: extras.ponytail_state(home, h, bundle) for h in DEFAULT_AGENT_REGISTRY.ids()}
    for harness_id, state in states.items():
        if state == "outdated":
            diagnostics.append(Diagnostic(
                WARNING, "RAPID1324",
                tr((
                    "ponytail for {harness_id} was installed by an earlier version of Rapid OS and differs from the "
                    "current copy (commit {value})."
                )).format(harness_id=harness_id, value=bundle.commit[:12]),
                hint=tr("Run 'rapid extras install ponytail --harness {harness_id}'.").format(harness_id=harness_id),
            ))
    if not in_project or not CONFIG_FILE.exists():
        return diagnostics
    config = _load_config_with_warning(CONFIG_FILE)
    listed = config.get("extras")
    used = extras.project_extras(config)
    unknown = [n for n in listed if n not in extras.EXTRAS] if isinstance(listed, list) else []
    if listed is not None and (not isinstance(listed, list) or unknown):
        diagnostics.append(Diagnostic(
            WARNING, "RAPID1323",
            tr("'extras' in .rapid-os/config.json has values Rapid OS does not know ({value}); they are ignored.").format(value=unknown or listed),
            CONFIG_FILE, hint=tr("Use a list with {EXTRAS_list} ('rapid extras use <extra>').").format(EXTRAS_list=', '.join(extras.EXTRAS)),
        ))
    if "ponytail" in used and not any(states.get(h) in ("installed", "outdated", "unmanaged") for h in states):
        diagnostics.append(Diagnostic(
            WARNING, "RAPID1323",
            tr((
                "The project uses ponytail (its rules are in the agent files) but the skill is not installed for "
                "your user."
            )),
            CONFIG_FILE, hint=tr("Run 'rapid extras install ponytail --harness <id>'."),
        ))
    if "codegraph" in used:
        if extras.resolve_codegraph() is None:
            diagnostics.append(Diagnostic(
                WARNING, "RAPID1323",
                tr("The project uses CodeGraph but 'codegraph' is not on the PATH."),
                CONFIG_FILE, hint=tr("Run 'rapid extras install codegraph --harness <id>'."),
            ))
        if not extras.has_codegraph_index(CURRENT_DIR):
            diagnostics.append(Diagnostic(
                INFO, "RAPID1323",
                tr("The project uses CodeGraph but is not indexed (.codegraph/ is missing)."),
                CURRENT_DIR, hint=tr("Run 'codegraph init' at the root of the project."),
            ))
    return diagnostics


LANGUAGE_SOURCE_TEXT = {
    i18n.SOURCE_ENV: N_("environment variable {variable}"),
    i18n.SOURCE_PROJECT: N_("project: {path}"),
    i18n.SOURCE_USER: N_("user configuration: {path}"),
    i18n.SOURCE_DEFAULT: N_("default"),
}


def _language_source_text(source):
    path = i18n.project_config_file() if source == i18n.SOURCE_PROJECT else i18n.user_config_file()
    return tr(LANGUAGE_SOURCE_TEXT[source]).format(variable=i18n.LANGUAGE_ENV, path=path)


def _language_diagnostic():
    language, source = i18n.resolve_language()
    return Diagnostic(
        INFO,
        "RAPID910",
        tr("Language: {language} ({source})").format(language=language, source=_language_source_text(source)),
        i18n.project_config_file() if source == i18n.SOURCE_PROJECT else i18n.user_config_file(),
    )


def _write_language(path, language, *, project):
    data = {}
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            print(tr("RAPID1413 {path} could not be read ({exc}); nothing was written.").format(path=path, exc=exc),
                  file=sys.stderr)
            sys.exit(1)
        if not isinstance(data, dict):
            print(tr("RAPID1413 {path} is not a JSON object; nothing was written.").format(path=path), file=sys.stderr)
            sys.exit(1)
    data["language"] = language
    if project:
        save_project_config(data, PROJECT_RAPID_DIR, path)
    else:
        safe_write_text(path, json.dumps(data, indent=2) + "\n", encoding="utf-8", create_parents=True)


def config_command(args):
    """`rapid config language [en|es] [--project] [--json]`: show or store the language of the output."""
    if getattr(args, "config_action", None) != "language":
        print(tr("RAPID1413 A config subcommand is required (language)."), file=sys.stderr)
        sys.exit(1)
    value = getattr(args, "value", None)
    if value is not None:
        language = i18n.normalize_language(value)
        if language is None:
            print(
                tr("RAPID1413 Unsupported language '{value}'. Use one of: {languages}.").format(
                    value=value, languages=", ".join(i18n.SUPPORTED_LANGUAGES)
                ),
                file=sys.stderr,
            )
            sys.exit(1)
        if args.project:
            if not PROJECT_RAPID_DIR.is_dir() or in_rapid_home():
                print(
                    tr((
                        "RAPID1413 --project stores the language in .rapid-os/config.json: run it inside a Rapid OS "
                        "project."
                    )),
                    file=sys.stderr,
                )
                sys.exit(1)
            path = i18n.project_config_file()
        else:
            path = i18n.user_config_file()
        _write_language(path, language, project=args.project)
        i18n.reset_language_cache()
    elif args.project:
        print(tr("RAPID1413 --project needs a language: rapid config language es --project."), file=sys.stderr)
        sys.exit(1)
    language, source = i18n.resolve_language()
    if args.json:
        print(json.dumps({
            "schema_version": 1,
            "language": language,
            "source": source,
            "user_config": str(i18n.user_config_file()),
            "project_config": str(i18n.project_config_file()),
        }, indent=2))
        return 0
    if value is not None:
        print(tr("Language saved in {path}.").format(path=path))
    print(tr("Language: {language} ({source})").format(language=language, source=_language_source_text(source)))
    if value is not None and source != (i18n.SOURCE_PROJECT if args.project else i18n.SOURCE_USER):
        print(tr("It does not apply here: {source} takes precedence.").format(source=_language_source_text(source)))
    if value is not None:
        print(tr("The /rapid-* shortcuts already installed keep their language: run `rapid shortcuts install` again "
                 "(with --global for the user's)."))
    return 0


def doctor_command(args):
    not_a_project = in_rapid_home()
    diagnostics = [
        Diagnostic(INFO, "RAPID900", f"Current directory: {CURRENT_DIR}", CURRENT_DIR),
        Diagnostic(INFO, "RAPID901", f"Rapid home: {RAPID_HOME}", RAPID_HOME),
        Diagnostic(INFO, "RAPID902", f"Script directory: {SCRIPT_DIR}", SCRIPT_DIR),
        Diagnostic(INFO, "RAPID903", f"Templates directory: {TEMPLATES_DIR}", TEMPLATES_DIR),
        Diagnostic(
            INFO,
            "RAPID904",
            f"Project Rapid OS directory: {PROJECT_RAPID_DIR}",
            PROJECT_RAPID_DIR,
        ),
        Diagnostic(INFO, "RAPID905", f"Config file: {CONFIG_FILE}", CONFIG_FILE),
        _language_diagnostic(),
    ]

    if CONFIG_FILE.exists() and not not_a_project:
        loaded_cfg = _load_config_with_warning(CONFIG_FILE)
        def_harness = loaded_cfg.get("default_harness")
        t_cmd = loaded_cfg.get("test_command")
        harness_str = def_harness if def_harness else f"(not set) {_harness_resolution_text(loaded_cfg)}"
        test_cmd_str = json.dumps(t_cmd) if t_cmd else "(not set)"
        diagnostics.append(
            Diagnostic(INFO, "RAPID908", f"Default harness: {harness_str}", CONFIG_FILE)
        )
        diagnostics.append(
            Diagnostic(INFO, "RAPID909", f"Test command: {test_cmd_str}", CONFIG_FILE)
        )

    security_file = PROJECT_RAPID_DIR / "standards" / "security.md"
    if security_file.is_file() and not not_a_project:
        from rapid_os.domain.security import security_mentions_asvs

        try:
            security_text = security_file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            security_text = None
        if security_text is not None and not security_mentions_asvs(security_text) and _current_archetype() != "prototype":
            diagnostics.append(
                Diagnostic(
                    WARNING,
                    "RAPID1421",
                    tr((
                        "standards/security.md does not mention OWASP ASVS: the project was initialized before the "
                        "security baseline."
                    )),
                    security_file,
                    hint=tr((
                        "Run 'rapid setup set archetype {value} --refresh' to regenerate security.md and "
                        "coding-rules.md (a .bak copy is kept)."
                    )).format(value=_current_archetype()),
                )
            )

    if not not_a_project:
        diagnostics.extend(_ci_workflow_diagnostics())
        diagnostics.extend(_standards_diagnostics())
        diagnostics.extend(_macos_diagnostics())

    from rapid_os.core.ancestry import find_agent_ancestor, read_ancestry

    ancestry = read_ancestry()
    harness_ancestor = find_agent_ancestor(ancestry)
    if ancestry.error:
        diagnostics.append(
            Diagnostic(
                WARNING,
                "RAPID1319",
                f"Process ancestry could not be read ({ancestry.error}); 'rapid approve' cannot look for "
                "an agent harness among its parent processes and relies on the TTY and "
                "CLAUDE_CODE_CHILD_SESSION checks only.",
            )
        )
    elif harness_ancestor is not None:
        diagnostics.append(
            Diagnostic(
                INFO,
                "RAPID1319",
                f"Running under the agent harness '{harness_ancestor.harness}' (ancestor process "
                f"'{harness_ancestor.ancestor.name}', pid {harness_ancestor.ancestor.pid}): "
                "'rapid approve' is refused here (RAPID1310); run it in your own terminal.",
            )
        )

    from rapid_os.adapters.agent_hooks import installed_targets

    hook_targets = installed_targets(CURRENT_DIR)
    if shutil.which("rapid") is None:
        for target in hook_targets:
            diagnostics.append(
                Diagnostic(
                    WARNING,
                    "RAPID1339",
                    f"{target.label} hooks are installed in {target.path.as_posix()} but 'rapid' is not on PATH; "
                    f"the hooks cannot start ({target.label} {target.without_rapid}) and the run is not enforced.",
                    CURRENT_DIR / target.path,
                    hint=f"Install Rapid OS where {target.label} can find it (for example 'pipx install "
                    "git+https://github.com/alyconr/Rapid-OS.git') or add its scripts directory to PATH.",
                )
            )
    if any(target.harness == "codex" for target in hook_targets):
        diagnostics.append(
            Diagnostic(
                INFO,
                CODEX_HOOKS_TRUST_CODE,
                "Codex runs the Rapid OS hooks of .codex/hooks.json only in a trusted project and once you trust "
                "them; after each change to that file (for example `rapid shortcuts install --hooks`) review them again.",
                CURRENT_DIR / ".codex" / "hooks.json",
                hint="Open Codex in this folder, run /hooks and trust the 'rapid hook' entries.",
            )
        )

    if not not_a_project:
        missing_test_command = _missing_test_command_message()
        if missing_test_command:
            diagnostics.append(
                Diagnostic(WARNING, TEST_COMMAND_MISSING_CODE, missing_test_command.removeprefix(TEST_COMMAND_MISSING_CODE + " "), CONFIG_FILE)
            )
        diagnostics.extend(_mojibake_diagnostics())
        from rapid_os.adapters.shortcut_installer import detect_scope_duplicates
        from rapid_os.domain.shortcuts import detect_folder_overlaps

        # The agents chosen in this project, the ones setup generates shortcuts for: with every harness of the
        # registry the warning would show up in any project. Without a configured project there is nothing to compare.
        # The names of the /rapid-* Rapid OS generates: a folder of another harness that holds them is an overlap for
        # a chosen reader (Cursor reads .claude/skills) even before the reader's own shortcuts are installed.
        from rapid_os.domain.shortcuts import SHORTCUT_NAMES

        chosen_agents = _load_config_with_warning(CONFIG_FILE).get("tools", []) if CONFIG_FILE.exists() else []
        for overlap in detect_folder_overlaps(chosen_agents, CURRENT_DIR, shortcut_names=SHORTCUT_NAMES):
            diagnostics.append(Diagnostic(WARNING, "RAPID1321", overlap.message.removeprefix("RAPID1321 ")))

        for duplicate in detect_scope_duplicates(Path.home(), CURRENT_DIR, DEFAULT_AGENT_REGISTRY.ids(), TEMPLATES_DIR):
            diagnostics.append(Diagnostic(WARNING, "RAPID1321", duplicate.message.removeprefix("RAPID1321 ")))

        diagnostics.extend(_shortcut_language_diagnostics(chosen_agents))

        pi_protected = [p for p in (".pi/prompts", ".pi/mcp.json", ".pi/extensions") if (CURRENT_DIR / p).exists()]
        if "pi" in chosen_agents and pi_protected:
            diagnostics.append(
                Diagnostic(
                    INFO,
                    PI_TRUST_CODE,
                    f"Pi loads {', '.join(pi_protected)} only once you trust this project; until then the /rapid-* "
                    "prompts, the Rapid OS hooks and the project MCP servers do not work in Pi.",
                    CURRENT_DIR / ".pi",
                    hint="Open Pi in this folder and run /trust (the decision is saved in ~/.pi/agent/trust.json).",
                )
            )

        diagnostics.extend(_signing_diagnostics())
        diagnostics.extend(_client_secret_diagnostics())
        diagnostics.extend(_layered_mvp_diagnostics())
        diagnostics.extend(_expired_timebox_diagnostics())

        from rapid_os.orchestration.git import LINE_ENDINGS_RULE, line_endings_repair, line_endings_rule_missing

        if PROJECT_RAPID_DIR.exists() and line_endings_rule_missing(CURRENT_DIR):
            diagnostics.append(
                Diagnostic(
                    WARNING,
                    "RAPID1436",
                    tr((
                        "This project is in git and the rule '{LINE_ENDINGS_RULE}' is missing from .gitattributes: "
                        "with core.autocrlf git changes the line endings of the evidence and a clone fails with "
                        "RAPID1205."
                    )).format(LINE_ENDINGS_RULE=LINE_ENDINGS_RULE),
                    CURRENT_DIR / ".gitattributes",
                    hint=(
                        tr((
                            "Run 'rapid setup finish' to add it (with open decisions, add that line to "
                            ".gitattributes by hand). {LINE_ENDINGS_REPAIR}"
                        )).format(LINE_ENDINGS_REPAIR=line_endings_repair())
                    ),
                )
            )

        if sys.platform == "win32":
            from rapid_os.orchestration.git import run_git
            from rapid_os.adapters.evidence_registry import EvidenceRegistry

            try:
                enabled = run_git(CURRENT_DIR, "config", "--get", "core.longpaths")
                longpaths = enabled.returncode == 0 and enabled.stdout.strip().lower() in ("true", "yes", "on", "1")
                evidence_registry = EvidenceRegistry(CURRENT_DIR, PROJECT_RAPID_DIR)
                runs_dir = PROJECT_RAPID_DIR / "runs"
                evidence = (
                    entry
                    for run_dir in runs_dir.iterdir() if run_dir.is_dir()
                    for entry in evidence_registry.list(run_dir.name)
                ) if runs_dir.is_dir() else ()
                long_paths = [
                    CURRENT_DIR / artifact
                    for entry in evidence
                    for artifact in entry.artifacts
                    if len(Path(artifact).as_posix()) > 200
                ]
                if long_paths and not longpaths:
                    diagnostics.append(Diagnostic(
                        WARNING,
                        "RAPID1340",
                        f"Evidence paths exceed 200 characters from the repository root ({len(long_paths)} path(s)); Windows git long paths are not enabled.",
                        long_paths[0],
                        hint="Run 'git config core.longpaths true' in this repository and retry worktree operations.",
                    ))
            except Exception:
                pass

    if shutil.which("rapid") is None and _agent_shortcuts_or_hooks_installed():
        diagnostics.append(
            Diagnostic(
                WARNING,
                "RAPID1414",
                tr(RAPID_NOT_ON_PATH_MESSAGE).removeprefix("RAPID1414 "),
                CURRENT_DIR,
                hint="Install Rapid OS with the installer or with 'pipx install git+https://github.com/alyconr/Rapid-OS.git'.",
            )
        )

    diagnostics.extend(_extras_diagnostics(not not_a_project))

    if not check_node_installed():
        diagnostics.append(
            Diagnostic(
                WARNING,
                "RAPID906",
                "Node.js/npx is not available. Remote skills and some MCP flows may not work.",
            )
        )

    report = ValidationReport(tuple(diagnostics)).merge(validate_templates(TEMPLATES_DIR))

    if not_a_project:
        report = report.extend(
            (
                Diagnostic(
                    INFO,
                    "RAPID907",
                    tr((
                        "You are not in a project: the .rapid-os of this directory is the Rapid OS installation "
                        "({RAPID_HOME}). Go to your project's folder to diagnose it."
                    )).format(RAPID_HOME=RAPID_HOME),
                    PROJECT_RAPID_DIR,
                ),
            )
        )
    elif PROJECT_RAPID_DIR.exists():
        report = report.merge(
            validate_project_standards(PROJECT_RAPID_DIR),
            validate_project_config(CONFIG_FILE, DEFAULT_AGENT_REGISTRY),
            validate_stack_topology(PROJECT_RAPID_DIR, TEMPLATES_DIR),
            validate_composed_context(PROJECT_RAPID_DIR, CURRENT_DIR),
            validate_project_intelligence(PROJECT_RAPID_DIR, CURRENT_DIR),
            validate_spec_registry(PROJECT_RAPID_DIR, CURRENT_DIR),
            validate_execution_policy(PROJECT_RAPID_DIR, CURRENT_DIR),
            validate_run_registry(PROJECT_RAPID_DIR, CURRENT_DIR),
            validate_harness_registry(PROJECT_RAPID_DIR, CURRENT_DIR),
            validate_capability_lock(PROJECT_RAPID_DIR, CURRENT_DIR),
            validate_evidence_registry(PROJECT_RAPID_DIR, CURRENT_DIR),
            validate_eval_registry(PROJECT_RAPID_DIR, CURRENT_DIR),
            _journal_report(),
        )
    else:
        report = report.extend(
            (
                Diagnostic(
                    INFO,
                    "RAPID907",
                    "No Rapid OS project detected in the current directory.",
                    PROJECT_RAPID_DIR,
                ),
            )
        )

    sys.exit(
        render_validation_report(report, args.json, args.strict, actions=person_actions(CURRENT_DIR))
    )


def inspect_context_command(args):
    inspection = inspect_project_context(PROJECT_RAPID_DIR, CURRENT_DIR, CONFIG_FILE)

    if args.json:
        print(
            json.dumps(
                inspection.to_dict(
                    strict=False,
                    include_context=not args.summary,
                ),
                indent=2,
            )
        )
        sys.exit(inspection.report.exit_code())

    render_validation_report(inspection.report)
    print("\nIncluded sections:")
    if inspection.included_sections:
        for section in inspection.included_sections:
            print(f"- {section}")
    else:
        print("- none")

    print("\nSelected tools:")
    if inspection.selected_tools:
        for tool in inspection.selected_tools:
            print(f"- {tool}")
    else:
        print("- none")

    print(f"\nContext length: {len(inspection.context)} characters")
    if not args.summary:
        print("\n--- Context Preview ---")
        print(inspection.context)

    sys.exit(inspection.report.exit_code())


SCAN_CATEGORY_LABELS = (
    ("language", "Languages"),
    ("framework", "Frameworks"),
    ("package_manager", "Package Managers"),
    ("docker", "Docker"),
    ("testing", "Testing"),
    ("monorepo", "Monorepo"),
    ("database", "Databases"),
    ("deploy_provider", "Deployment"),
)


def render_project_intelligence_summary(model, verbose=False) -> str:
    lines = ["Rapid OS Project Intelligence"]
    if not model.facts:
        lines.append("")
        lines.append("No project facts detected.")
        return "\n".join(lines)

    rendered_categories = set()
    for category, heading in SCAN_CATEGORY_LABELS:
        facts = model.facts_for(category)
        if not facts:
            continue
        rendered_categories.add(category)
        lines.append("")
        lines.append(heading)
        for fact in facts:
            lines.append(
                f"  {fact.value:<22} {fact.confidence.value:<8} ({fact.detector})"
            )
            if verbose:
                for item in fact.evidence:
                    lines.append(
                        f"    - {item.portable_path()}: {item.reason} [{item.source_type.value}]"
                    )

    for category in model.categories():
        if category in rendered_categories:
            continue
        facts = model.facts_for(category)
        lines.append("")
        lines.append(category.replace("_", " ").title())
        for fact in facts:
            lines.append(
                f"  {fact.value:<22} {fact.confidence.value:<8} ({fact.detector})"
            )
            if verbose:
                for item in fact.evidence:
                    lines.append(
                        f"    - {item.portable_path()}: {item.reason} [{item.source_type.value}]"
                    )

    return "\n".join(lines)


def scan_command(args):
    model = build_project_model(CURRENT_DIR)
    snapshot_path = None
    if getattr(args, "write", False):
        snapshot_path = write_project_snapshot(
            model,
            PROJECT_RAPID_DIR,
            backup=True,
        )

    if getattr(args, "json", False):
        print(model.to_json(indent=2))
        return 0

    print(
        render_project_intelligence_summary(
            model,
            verbose=getattr(args, "verbose", False),
        )
    )
    if snapshot_path is not None:
        print_success(tr("Snapshot written to: {snapshot_path}").format(snapshot_path=snapshot_path))
    return 0


def render_context_manifest(manifest: ContextManifest) -> str:
    lines = [
        "Rapid OS Context Manifest",
        "",
        f"Mode: {manifest.mode}",
        f"Harness: {manifest.harness or 'default'}",
        f"Budget: {manifest.compiled_chars} / {manifest.budget_max_chars} chars"
        + (
            f" (esenciales {manifest.essential_chars} × {manifest.budget_margin:g})"
            if manifest.essential_chars is not None
            else ""
        ),
        "",
        "SELECTED",
    ]
    if manifest.selected:
        for entry in manifest.selected:
            chars_label = f"{entry.chars} chars"
            lines.append(
                f"  {entry.source_id:<22} {entry.priority_label:<9} {chars_label:<12} {entry.reason}"
            )
    else:
        lines.append("  none")

    lines.append("")
    lines.append("SKIPPED")
    if manifest.skipped:
        for entry in manifest.skipped:
            chars_label = f"{entry.chars} chars"
            lines.append(
                f"  {entry.source_id:<22} {entry.priority_label:<9} {chars_label:<12} {entry.reason}"
            )
    else:
        lines.append("  none")

    lines.append("")
    lines.append("CONFLICTS")
    if manifest.conflicts:
        for conflict in manifest.conflicts:
            lines.append(
                f"  {conflict.category:<21} {', '.join(conflict.sources)} -> winner: {conflict.winner} ({conflict.reason})"
            )
    else:
        lines.append("  none")

    return "\n".join(lines)


def context_command(args):
    """Compile task-specific context (read-only: never writes files, never prompts)."""
    try:
        request_kwargs = {
            "mode": getattr(args, "mode", None) or "general",
            "objective": getattr(args, "objective", None) or "",
            "tags": tuple(getattr(args, "tag", None) or ()),
            "affected_paths": tuple(getattr(args, "path", None) or ()),
            "constraints": tuple(getattr(args, "constraint", None) or ()),
            "max_chars": getattr(args, "max_chars", None),
            "spec_id": getattr(args, "spec", None),
            "spec_revision": getattr(args, "spec_revision", None),
        }
        if request_kwargs["spec_id"] and request_kwargs["max_chars"] is None:
            # The context of a spec gets the budget its run would get: the essential sources plus a margin.
            from rapid_os.domain.context import RUN_BUDGET_MARGIN

            request_kwargs["budget_margin"] = RUN_BUDGET_MARGIN
        if getattr(args, "harness", None):
            request_kwargs["harness"] = args.harness
        request = ContextRequest(**request_kwargs)
    except ValueError as exc:
        code = getattr(exc, "code", None) or "RAPID705"
        print(
            tr("{code} Invalid context request: {exc}").format(code=code, exc=exc),
            file=sys.stderr,
        )
        sys.exit(1)

    discovery = ContextSourceLoader().load(
        CURRENT_DIR, PROJECT_RAPID_DIR, request=request
    )
    if discovery.load_errors:
        for err in discovery.load_errors:
            err_code = getattr(err, "code", None) or "RAPID704"
            print(
                tr("{err_code} Could not read the context source {source_id} ({path}): {message}").format(err_code=err_code, source_id=err.source_id, path=err.path, message=err.message),
                file=sys.stderr,
            )
        sys.exit(1)

    try:
        compiled = ContextCompiler().compile(
            request=request,
            sources=discovery.sources,
            project_model=discovery.project_model,
        )
    except ContextRequiredSourceMissingError as exc:
        if exc.manifest is not None:
            for entry in exc.manifest.skipped:
                if entry.required:
                    print(
                        f"RAPID701 {entry.source_id}: {entry.reason}",
                        file=sys.stderr,
                    )
        else:
            print(f"RAPID701 {exc}", file=sys.stderr)
        sys.exit(1)
    except ContextBudgetExceededError as exc:
        print(f"RAPID702 {exc}", file=sys.stderr)
        sys.exit(1)
    except ValueError as exc:
        print(f"RAPID705 {exc}", file=sys.stderr)
        sys.exit(1)

    # Diagnostics go to stderr so stdout stays machine-readable in --json mode.
    for conflict in compiled.manifest.conflicts:
        print(
            tr("RAPID703 Context conflict in '{category}': {sources_list} ({winner} wins)").format(category=conflict.category, sources_list=', '.join(conflict.sources), winner=conflict.winner),
            file=sys.stderr,
        )

    if getattr(args, "json", False):
        print(compiled.to_json(indent=2))
        return 0
    if getattr(args, "manifest", False):
        print(render_context_manifest(compiled.manifest))
        return 0

    print(compiled.content, end="")
    return 0


def _prompt_with_default(prompt_label: str, default_value: str = "") -> str:
    try:
        raw = input(prompt_label).strip()
    except (EOFError, StopIteration):
        raw = ""
    return raw if raw else default_value


def _prompt_list_with_default(
    prompt_label: str,
    default_items: tuple[str, ...] = (),
) -> tuple[str, ...]:
    try:
        raw = input(prompt_label).strip()
    except (EOFError, StopIteration):
        raw = ""
    if not raw:
        return tuple(default_items)
    return tuple(parse_list(raw))


SPEC_AUTHORING_SCALAR_FIELDS = (
    "title",
    "mode",
    "business_objective",
    "problem_statement",
    "data_impact",
)

SPEC_AUTHORING_LIST_FIELDS = (
    "scope",
    "out_of_scope",
    "actors_users",
    "main_flow",
    "edge_cases",
    "business_rules",
    "technical_constraints",
    "affected_paths",
    "acceptance_criteria",
    "testing_strategy",
    "implementation_tasks",
    "tags",
)


def _extract_non_interactive_spec_fields(args) -> dict[str, object]:
    """Extract explicitly supplied CLI authoring flags without prompting."""
    fields: dict[str, object] = {}
    for scalar_name in SPEC_AUTHORING_SCALAR_FIELDS:
        val = getattr(args, scalar_name, None)
        if val is not None:
            fields[scalar_name] = val
    for list_name in SPEC_AUTHORING_LIST_FIELDS:
        val = getattr(args, list_name, None)
        if val is not None:
            fields[list_name] = tuple(val)
    raw_findings = getattr(args, "finding_json", None)
    if raw_findings is not None:
        fields["findings"] = tuple(json.loads(item) for item in raw_findings)
    raw_root_cause = getattr(args, "root_cause_json", None)
    if raw_root_cause is not None:
        fields["root_cause"] = json.loads(raw_root_cause)
    raw_deploy_plan = getattr(args, "deploy_plan_json", None)
    if raw_deploy_plan is not None:
        fields["deploy_plan"] = json.loads(raw_deploy_plan)
    raw_rules = getattr(args, "design_rule_json", None)
    if raw_rules is not None:
        fields["design_rules"] = [json.loads(rule) for rule in raw_rules]
    return fields


def _has_non_interactive_spec_flags(args, *, is_create: bool = False) -> bool:
    for name in SPEC_AUTHORING_SCALAR_FIELDS + SPEC_AUTHORING_LIST_FIELDS:
        if getattr(args, name, None) is not None:
            return True
    if any(getattr(args, name, None) is not None
           for name in ("finding_json", "root_cause_json", "deploy_plan_json", "design_rule_json")):
        return True
    if is_create:
        if getattr(args, "status", None) is not None:
            return True
        if getattr(args, "export_legacy", False):
            return True
    if getattr(args, "json", False):
        return True
    return False


def _collect_spec_wizard_fields(
    *,
    explicit_id: str | None = None,
    base_revision: SpecRevision | None = None,
) -> dict[str, object]:
    is_revise = base_revision is not None
    header = "✏️  SPEC REVISE WIZARD" if is_revise else "📐 SPEC WIZARD (v3 Registry)"
    print(f"\n{header}")
    print("Modo:")
    print(" 1) feature")
    print(" 2) refactor")
    print(" 3) bugfix")
    print(" 4) hardening")
    print(" 5) research")
    print(tr("Tip: use commas or semicolons for list answers."))

    resolved_id = explicit_id
    if not is_revise and not resolved_id:
        raw_id = _prompt_with_default(tr("Spec ID (Enter to derive it from the name): "), "")
        if raw_id:
            resolved_id = raw_id

    default_title = base_revision.title if base_revision else ""
    default_mode = base_revision.mode.value if base_revision else SpecMode.FEATURE.value
    title = _prompt_with_default(tr("Initiative name: "), default_title)
    mode_input = _prompt_with_default(tr("Mode [1]: "), default_mode)
    mode = SpecMode.coerce(mode_input) if mode_input else SpecMode.FEATURE

    business_objective = _prompt_with_default(
        tr("Business goal: "),
        base_revision.business_objective if base_revision else "",
    )
    problem_statement = _prompt_with_default(
        tr("Problem to solve: "),
        base_revision.problem_statement if base_revision else "",
    )
    scope = _prompt_list_with_default(
        tr("Scope: "),
        base_revision.scope if base_revision else (),
    )
    out_of_scope = _prompt_list_with_default(
        tr("Out of scope: "),
        base_revision.out_of_scope if base_revision else (),
    )
    actors_users = _prompt_list_with_default(
        tr("Actors/users: "),
        base_revision.actors_users if base_revision else (),
    )
    main_flow = _prompt_list_with_default(
        tr("Main flow: "),
        base_revision.main_flow if base_revision else (),
    )
    edge_cases = _prompt_list_with_default(
        tr("Edge cases: "),
        base_revision.edge_cases if base_revision else (),
    )
    business_rules = _prompt_list_with_default(
        tr("Business rules: "),
        base_revision.business_rules if base_revision else (),
    )
    technical_constraints = _prompt_list_with_default(
        tr("Technical constraints: "),
        base_revision.technical_constraints if base_revision else (),
    )
    affected_paths = _prompt_list_with_default(
        tr("Affected files/modules, if known: "),
        base_revision.affected_paths if base_revision else (),
    )
    data_impact = _prompt_with_default(
        tr("Data impact: "),
        base_revision.data_impact if base_revision else "",
    )
    acceptance_criteria = _prompt_list_with_default(
        tr("Acceptance criteria: "),
        base_revision.acceptance_criteria if base_revision else (),
    )
    testing_strategy = _prompt_list_with_default(
        tr("Testing strategy: "),
        base_revision.testing_strategy if base_revision else (),
    )
    implementation_tasks = _prompt_list_with_default(
        tr("Implementation tasks: "),
        base_revision.implementation_tasks if base_revision else (),
    )
    tags = _prompt_list_with_default(
        "Tags: ",
        base_revision.tags if base_revision else (),
    )

    payload: dict[str, object] = {
        "title": title,
        "mode": mode,
        "business_objective": business_objective,
        "problem_statement": problem_statement,
        "scope": scope,
        "out_of_scope": out_of_scope,
        "actors_users": actors_users,
        "main_flow": main_flow,
        "edge_cases": edge_cases,
        "business_rules": business_rules,
        "technical_constraints": technical_constraints,
        "affected_paths": affected_paths,
        "data_impact": data_impact,
        "acceptance_criteria": acceptance_criteria,
        "testing_strategy": testing_strategy,
        "implementation_tasks": implementation_tasks,
        "tags": tags,
    }
    if resolved_id is not None:
        payload["spec_id"] = resolved_id
    return payload


def render_spec_show_text(
    record,
    revision: SpecRevision,
    artifact_paths: dict[str, str],
) -> str:
    scope_summary = ", ".join(revision.scope) if revision.scope else "none"
    paths_summary = (
        ", ".join(revision.affected_paths) if revision.affected_paths else "none"
    )
    tags_summary = ", ".join(revision.tags) if revision.tags else "none"
    lines = [
        f"ID:               {record.id}",
        f"Status:           {record.status.value}",
        f"Current Revision: r{record.current_revision}",
        f"Revision:         r{revision.revision}",
        f"Title:            {revision.title}",
        f"Mode:             {revision.mode.value}",
        f"Business Obj:     {revision.business_objective or 'none'}",
        f"Problem:          {revision.problem_statement or 'none'}",
        f"Scope:            {scope_summary}",
        f"Affected Paths:   {paths_summary}",
        f"Tags:             {tags_summary}",
        "Findings:",
    ]
    if revision.findings:
        lines.extend(
            f"  - {item.id}: {item.title} | {item.cwe} | {item.cvss_v4_vector} | {item.severity} | {item.standard_ref}"
            for item in revision.findings
        )
    else:
        lines.append("  none")
    lines.append("Artifacts:")
    for name in ("requirements.md", "tasks.md", "acceptance.md"):
        if name in artifact_paths:
            lines.append(f"  - {artifact_paths[name]}")
    return "\n".join(lines)


def spec_command(args):
    """Execute `rapid spec` subcommands (`create`, `list`, `show`, `revise`, `status`, `export-legacy`)."""
    action = getattr(args, "spec_action", None) or getattr(args, "action", None)
    try:
        registry = SpecRegistry(CURRENT_DIR, PROJECT_RAPID_DIR)

        if action == "list":
            records = registry.list_specs()
            status_filter = getattr(args, "status", None)
            if status_filter is not None:
                coerced_filter = SpecStatus.coerce(status_filter)
                records = tuple(
                    rec for rec in records if rec.status == coerced_filter
                )
            if getattr(args, "json", False):
                payload = {
                    "schema_version": SPEC_SCHEMA_VERSION,
                    "specs": [rec.to_dict() for rec in records],
                }
                print(json.dumps(payload, indent=2))
                return 0
            if not records:
                print("No specs registered.")
                return 0
            for rec in records:
                print(
                    f"{rec.id:<25} {rec.status.value:<10} r{rec.current_revision}"
                )
            return 0

        if action == "show":
            spec_id = getattr(args, "spec_id", None) or getattr(args, "id", None)
            rev_arg = getattr(args, "revision", None)
            record = registry.get(spec_id)
            revision = registry.get_revision(spec_id, revision=rev_arg)
            artifact_paths = registry.get_artifact_paths(
                spec_id,
                revision=revision.revision,
            )
            if getattr(args, "json", False):
                payload = {
                    "schema_version": SPEC_SCHEMA_VERSION,
                    "id": record.id,
                    "status": record.status.value,
                    "current_revision": record.current_revision,
                    "spec": record.to_dict(),
                    "record": record.to_dict(),
                    "revision": revision.to_dict(),
                    "artifacts": artifact_paths,
                }
                print(json.dumps(payload, indent=2))
                return 0
            print(render_spec_show_text(record, revision, artifact_paths))
            return 0

        if action == "create":
            explicit_id = getattr(args, "spec_id", None) or getattr(
                args, "id", None
            )
            if _has_non_interactive_spec_flags(args, is_create=True):
                fields = _extract_non_interactive_spec_fields(args)
                raw_title = str(fields.get("title") or "").strip()
                if not raw_title:
                    raise InvalidRevisionManifestError(
                        "Spec 'title' (--title) is required in non-interactive mode."
                    )
                if explicit_id is not None:
                    fields["spec_id"] = explicit_id
            else:
                fields = _collect_spec_wizard_fields(explicit_id=explicit_id)

            created_record = registry.create(**fields)
            requested_status = getattr(args, "status", None)
            if requested_status == "ready":
                created_record = registry.set_status(
                    created_record.id,
                    SpecStatus.READY,
                )
            elif requested_status is not None and requested_status != "draft":
                raise InvalidRevisionManifestError(
                    f"Invalid initial spec status '{requested_status}': only 'draft' or 'ready' are allowed on create."
                )

            written_legacy = ()
            if getattr(args, "export_legacy", False):
                written_legacy = registry.export_legacy(
                    created_record.id,
                    CURRENT_DIR,
                    revision=created_record.current_revision,
                )

            if getattr(args, "json", False):
                created_rev = registry.get_revision(
                    created_record.id,
                    revision=created_record.current_revision,
                )
                payload = {
                    **created_record.to_dict(),
                    "spec": created_record.to_dict(),
                    "revision": created_rev.to_dict(),
                }
                if written_legacy:
                    payload["legacy_exports"] = [
                        target.name for target in written_legacy
                    ]
                print(json.dumps(payload, indent=2))
                return 0

            print_success(
                tr("Spec '{id}' created (r{current_revision}, status={value})").format(id=created_record.id, current_revision=created_record.current_revision, value=created_record.status.value)
            )
            for target in written_legacy:
                print_success(tr("{name} exported").format(name=target.name))
            return 0

        if action == "revise":
            spec_id = getattr(args, "spec_id", None) or getattr(args, "id", None)
            record = registry.get(spec_id)
            current_rev = registry.get_revision(spec_id, record.current_revision)
            if _has_non_interactive_spec_flags(args, is_create=False):
                fields = _extract_non_interactive_spec_fields(args)
            else:
                fields = _collect_spec_wizard_fields(
                    explicit_id=record.id,
                    base_revision=current_rev,
                )
                fields.pop("spec_id", None)

            updated_record = registry.revise(spec_id, **fields)
            if getattr(args, "json", False):
                updated_rev = registry.get_revision(
                    updated_record.id,
                    revision=updated_record.current_revision,
                )
                payload = {
                    **updated_record.to_dict(),
                    "spec": updated_record.to_dict(),
                    "revision": updated_rev.to_dict(),
                }
                print(json.dumps(payload, indent=2))
                return 0

            print_success(
                tr("Spec '{id}' updated to r{current_revision} (status={value})").format(id=updated_record.id, current_revision=updated_record.current_revision, value=updated_record.status.value)
            )
            return 0

        if action == "status":
            spec_id = getattr(args, "spec_id", None) or getattr(args, "id", None)
            target_status = getattr(args, "status", None)
            updated_record = registry.set_status(spec_id, target_status)
            if getattr(args, "json", False):
                print(updated_record.to_json(indent=2))
                return 0
            print_success(
                f"Spec '{updated_record.id}' status -> {updated_record.status.value} (r{updated_record.current_revision})"
            )
            return 0

        if action == "export-legacy":
            spec_id = getattr(args, "spec_id", None) or getattr(args, "id", None)
            rev_arg = getattr(args, "revision", None)
            written = registry.export_legacy(
                spec_id,
                CURRENT_DIR,
                revision=rev_arg,
            )
            for target in written:
                print_success(tr("{name} exported").format(name=target.name))
            return 0

        print(tr("RAPID801 A 'rapid spec' subcommand is required."), file=sys.stderr)
        sys.exit(1)
    except SpecRegistryError as exc:
        print(f"{exc.code} {exc}", file=sys.stderr)
        sys.exit(1)
    except ValueError as exc:
        print(f"RAPID801 {exc}", file=sys.stderr)
        sys.exit(1)


def render_policy_show_text(policy, source: str) -> str:
    waivable_str = (
        ", ".join(policy.waivable_gate_ids)
        if policy.waivable_gate_ids
        else "none"
    )
    extra_gates_str = (
        ", ".join(policy.extra_required_gate_ids)
        if policy.extra_required_gate_ids
        else "none"
    )
    workspace_str = ", ".join(
        f"{k}={v}" for k, v in policy.workspace_by_risk.items()
    )
    return "\n".join(
        [
            "Rapid OS Execution Policy",
            f"Source:                 {source}",
            f"Schema Version:         {policy.schema_version}",
            f"Minimum Classification: {policy.minimum_classification.value}",
            f"Minimum Risk:           {policy.minimum_risk.label}",
            f"Workspace by Risk:      {workspace_str}",
            f"Waivable Gate IDs:      {waivable_str}",
            f"Extra Required Gates:   {extra_gates_str}",
            f"Policy Digest:          {policy.digest}",
        ]
    )


def policy_command(args):
    """Execute `rapid policy` subcommands (`show`, `init`)."""
    action = getattr(args, "policy_action", None) or getattr(
        args, "action", None
    )
    try:
        if action == "show":
            policy, source = load_execution_policy(
                CURRENT_DIR,
                PROJECT_RAPID_DIR,
            )
            if getattr(args, "json", False):
                payload = {
                    **policy.to_dict(),
                    "source": source,
                    "policy_digest": policy.content_digest(),
                    "policy": policy.to_dict(),
                }
                print(json.dumps(payload, indent=2))
                return 0
            print(render_policy_show_text(policy, source))
            return 0

        if action == "init":
            written_path = write_default_execution_policy(
                CURRENT_DIR,
                PROJECT_RAPID_DIR,
            )
            policy, source = load_execution_policy(
                CURRENT_DIR,
                PROJECT_RAPID_DIR,
            )
            if getattr(args, "json", False):
                payload = {
                    **policy.to_dict(),
                    "source": source,
                    "path": written_path.relative_to(CURRENT_DIR).as_posix(),
                    "policy_digest": policy.content_digest(),
                    "policy": policy.to_dict(),
                }
                print(json.dumps(payload, indent=2))
                return 0
            print_success(tr("Execution policy initialized in: {written_path}").format(written_path=written_path))
            return 0

        print(tr("RAPID1005 A 'rapid policy' subcommand is required."), file=sys.stderr)
        sys.exit(1)
    except ExecutionError as exc:
        print(f"{exc.code} {exc}", file=sys.stderr)
        sys.exit(1)
    except ValueError as exc:
        print(f"RAPID1005 {exc}", file=sys.stderr)
        sys.exit(1)


def render_run_show_text(
    record,
    contract,
    state,
    artifact_paths: dict[str, str],
) -> str:
    done_or_skipped = sum(1 for t in state.tasks if t.status.is_terminal)
    total_tasks = len(state.tasks)
    lines = [
        f"ID:                    {record.id}",
        f"Status:                {state.status.value} (s{state.revision})",
        f"Spec:                  {record.spec_id} (r{record.spec_revision})",
        f"Spec Content Digest:   {contract.spec_content_digest}",
        f"Harness:               {contract.harness}",
        f"Classification:        {contract.classification.value}",
        f"Risk:                  {contract.risk.label}",
        f"Workspace Requirement: {contract.workspace.value}",
        f"Policy Source:         {contract.policy_source}",
        f"Policy Digest:         {contract.policy_digest}",
        f"Project Model Digest:  {contract.project_model_digest}",
        f"Context Digest:        {contract.context_digest}",
        f"Contract Digest:       {contract.contract_digest}",
        "Reasons:",
    ]
    if contract.decision.reasons:
        for reason in contract.decision.reasons:
            lines.append(f"  - {reason}")
    else:
        lines.append("  - none")

    lines.append("Risk Signals:")
    if contract.risk_signals:
        for sig in contract.risk_signals:
            lines.append(
                f"  - {sig.id} ({sig.level.label}, source={sig.source}): {sig.reason}"
            )
    else:
        lines.append("  - none")

    lines.append(f"Tasks ({done_or_skipped}/{total_tasks} terminal):")
    if state.tasks:
        for task in state.tasks:
            task_line = f"  - {task.id} [{task.status.value}] {task.description}"
            if task.reason:
                task_line += f" (reason: {task.reason})"
            lines.append(task_line)
    else:
        lines.append("  - none")

    lines.append("Required Gates:")
    if state.gates:
        contract_gates_by_id = {g.id: g for g in contract.gates}
        for gate in state.gates:
            c_gate = contract_gates_by_id.get(gate.id)
            gate_reason = gate.reason or (c_gate.reason if c_gate else "")
            lines.append(
                f"  - {gate.id} ({gate.kind.value}, {gate.phase.value}, waivable={str(gate.waivable).lower()}) -> {gate.disposition.value}"
            )
            if gate_reason:
                lines.append(f"    reason: {gate_reason}")
    else:
        lines.append("  - none")

    lines.append("Artifacts:")
    for name in (
        "run.json",
        "contract.json",
        "context.md",
        "context-manifest.json",
        "state.json",
    ):
        if name in artifact_paths:
            lines.append(f"  - {artifact_paths[name]}")
    return "\n".join(lines)


def run_command(args):
    """Execute `rapid run` subcommands (`create`, `list`, `show`, `status`, `task`, `gate`)."""
    action = getattr(args, "run_action", None) or getattr(args, "action", None)
    try:
        registry = RunRegistry(CURRENT_DIR, PROJECT_RAPID_DIR)

        if action == "list":
            status_filter = getattr(args, "status", None)
            records = registry.list_runs(status=status_filter)
            run_items = []
            for rec in records:
                contract = registry.get_contract(rec.id)
                state = registry.get_state(rec.id)
                run_items.append((rec, contract, state))

            if getattr(args, "json", False):
                payload = {
                    "schema_version": RUN_SCHEMA_VERSION,
                    "runs": [
                        {
                            **rec.to_dict(),
                            "status": state.status.value,
                            "classification": contract.classification.value,
                            "risk": contract.risk.label,
                            "workspace": contract.workspace.value,
                            "harness": contract.harness,
                            "spec_content_digest": contract.spec_content_digest,
                        }
                        for rec, contract, state in run_items
                    ],
                }
                print(json.dumps(payload, indent=2))
                return 0

            if not run_items:
                print("No runs registered.")
                return 0

            for rec, contract, state in run_items:
                print(
                    f"{rec.id:<32} {state.status.value:<10} {contract.classification.value:<14} {contract.risk.label:<9} r{rec.spec_revision} s{rec.current_state_revision}"
                )
            return 0

        if action == "show":
            run_id = getattr(args, "run_id", None) or getattr(args, "id", None)
            state_rev = getattr(args, "state_revision", None)
            record = registry.get(run_id)
            contract = registry.get_contract(run_id)
            state = registry.get_state(run_id, revision=state_rev)
            artifact_paths = registry.get_artifact_paths(
                run_id,
                state_revision=state.revision,
            )
            if getattr(args, "json", False):
                payload = {
                    "schema_version": RUN_SCHEMA_VERSION,
                    **record.to_dict(),
                    "status": state.status.value,
                    "classification": contract.classification.value,
                    "risk": contract.risk.label,
                    "workspace": contract.workspace.value,
                    "harness": contract.harness,
                    "spec_content_digest": contract.spec_content_digest,
                    "policy_source": contract.policy_source,
                    "policy_digest": contract.policy_digest,
                    "project_model_digest": contract.project_model_digest,
                    "context_digest": contract.context_digest,
                    "context_manifest_digest": contract.context_manifest_digest,
                    "reasons": list(contract.decision.reasons),
                    "risk_signals": [s.to_dict() for s in contract.risk_signals],
                    "tasks": [t.to_dict() for t in state.tasks],
                    "gates": [g.to_dict() for g in state.gates],
                    "run": record.to_dict(),
                    "record": record.to_dict(),
                    "contract": contract.to_dict(),
                    "state": state.to_dict(),
                    "artifacts": artifact_paths,
                }
                print(json.dumps(payload, indent=2))
                return 0
            print(render_run_show_text(record, contract, state, artifact_paths))
            return 0

        if action == "create":
            spec_id = getattr(args, "spec", None)
            if not spec_id or not str(spec_id).strip():
                raise InvalidSpecBindingError(
                    "Option '--spec' is required to create a run."
                )
            config = _load_config_with_warning(CONFIG_FILE)
            detection = detect_harness(
                getattr(args, "harness", None),
                os.environ,
                config,
            )
            if detection.source == "fallback" and detection.warning:
                print(detection.warning, file=sys.stderr)

            record = registry.create(
                spec_id=spec_id,
                spec_revision=getattr(args, "spec_revision", None),
                run_id=getattr(args, "run_id", None),
                harness=detection.harness_id,
                classification=getattr(args, "classification", None),
                risk=getattr(args, "risk", None),
            )
            contract = registry.get_contract(record.id)
            state = registry.get_state(record.id)
            artifact_paths = registry.get_artifact_paths(record.id)

            if getattr(args, "json", False):
                payload = {
                    **record.to_dict(),
                    "status": state.status.value,
                    "classification": contract.classification.value,
                    "risk": contract.risk.label,
                    "workspace": contract.workspace.value,
                    "harness": contract.harness,
                    "harness_source": detection.source,
                    "spec_content_digest": contract.spec_content_digest,
                    "run": record.to_dict(),
                    "contract": contract.to_dict(),
                    "state": state.to_dict(),
                    "artifacts": artifact_paths,
                }
                print(json.dumps(payload, indent=2))
                return 0
            print_success(
                tr((
                    "Run '{id}' created (spec={spec_id}@r{spec_revision}, status={value}, class={value2}, "
                    "risk={label})"
                )).format(id=record.id, spec_id=record.spec_id, spec_revision=record.spec_revision, value=state.status.value, value2=contract.classification.value, label=contract.risk.label)
            )
            return 0

        if action == "status":
            run_id = getattr(args, "run_id", None) or getattr(args, "id", None)
            target_status = getattr(args, "status", None)
            reason = getattr(args, "reason", None) or ""
            next_state = registry.transition_status(
                run_id,
                target_status,
                reason=reason,
            )
            updated_record = registry.get(run_id)
            if getattr(args, "json", False):
                payload = {
                    **updated_record.to_dict(),
                    "status": next_state.status.value,
                    "run": updated_record.to_dict(),
                    "state": next_state.to_dict(),
                }
                print(json.dumps(payload, indent=2))
                return 0
            print_success(
                f"Run '{updated_record.id}' status -> {next_state.status.value} (s{next_state.revision})"
            )
            return 0

        if action == "task":
            run_id = getattr(args, "run_id", None) or getattr(args, "id", None)
            task_id = getattr(args, "task_id", None)
            target_status = getattr(args, "status", None)
            reason = getattr(args, "reason", None) or ""
            next_state = registry.transition_task(
                run_id,
                task_id,
                target_status,
                reason=reason,
            )
            updated_record = registry.get(run_id)
            if getattr(args, "json", False):
                payload = {
                    **updated_record.to_dict(),
                    "status": next_state.status.value,
                    "run": updated_record.to_dict(),
                    "state": next_state.to_dict(),
                }
                print(json.dumps(payload, indent=2))
                return 0
            print_success(
                f"Run '{updated_record.id}' task '{task_id}' -> {target_status} (s{next_state.revision})"
            )
            return 0

        if action == "gate":
            run_id = getattr(args, "run_id", None) or getattr(args, "id", None)
            gate_id = getattr(args, "gate_id", None)
            disposition = getattr(args, "disposition", None)
            reason = getattr(args, "reason", None) or ""
            from rapid_os.orchestration.conductor import HUMAN_GATE_KINDS

            gate_kind = next((g.kind for g in registry.get_contract(run_id).gates if g.id == gate_id), None)
            if gate_kind in HUMAN_GATE_KINDS:
                # A human gate is a person's decision, typed in their own terminal: plumbing cannot make it.
                print(
                    tr((
                        "RAPID1431 '{gate_id}' is a human gate ({value}): `rapid run gate` cannot change it. A "
                        "person approves it with `rapid approve {gate_id}` in their own terminal (or waives it with "
                        "`--waive --reason TEXT`, or rejects it with `--reject --reason TEXT`)."
                    )).format(gate_id=gate_id, value=gate_kind.value),
                    file=sys.stderr,
                )
                sys.exit(1)
            next_state = registry.transition_gate(
                run_id,
                gate_id,
                disposition,
                reason=reason,
            )
            updated_record = registry.get(run_id)
            if getattr(args, "json", False):
                payload = {
                    **updated_record.to_dict(),
                    "status": next_state.status.value,
                    "run": updated_record.to_dict(),
                    "state": next_state.to_dict(),
                }
                print(json.dumps(payload, indent=2))
                return 0
            print_success(
                f"Run '{updated_record.id}' gate '{gate_id}' -> {disposition} (s{next_state.revision})"
            )
            return 0

        print(tr("RAPID1001 A 'rapid run' subcommand is required."), file=sys.stderr)
        sys.exit(1)
    except ExecutionError as exc:
        print(f"{exc.code} {exc}", file=sys.stderr)
        sys.exit(1)
    except SpecRegistryError as exc:
        print(f"RAPID1003 {exc}", file=sys.stderr)
        sys.exit(1)
    except ValueError as exc:
        print(f"RAPID1001 {exc}", file=sys.stderr)
        sys.exit(1)


def render_harness_show_text(resolved) -> str:
    profile = resolved.profile
    lines = [
        f"ID:             {resolved.id}",
        f"Source:         {resolved.source}",
        f"Profile Digest: {resolved.profile_digest}",
        "Capabilities:",
    ]
    if profile.capabilities:
        for cap in profile.capabilities:
            lines.append(
                f"  - {cap.capability_id:<22} {cap.status.value:<12} ({cap.reason})"
            )
    else:
        lines.append("  - none")
    return "\n".join(lines)


def render_capability_resolution_text(resolution, *, run_id: str = "") -> str:
    lines = []
    if run_id:
        lines.append(f"Run:               {run_id}")
    lines.extend(
        [
            f"Harness:           {resolution.harness_id}",
            f"Profile Source:    {resolution.profile_source}",
            f"Profile Digest:    {resolution.profile_digest}",
            f"Contract Digest:   {resolution.contract_digest}",
            f"Resolution Digest: {resolution.resolution_digest}",
            f"Compatibility:     {resolution.status.value.upper()} ({resolution.status.value})",
            "",
            "Required:",
        ]
    )
    if resolution.requirements:
        for req in resolution.requirements:
            lines.append(
                f"  {req.capability_id} (source={req.source}, reason={req.reason})"
            )
    else:
        lines.append("  none")

    lines.append("")
    lines.append("Satisfied:")
    if resolution.satisfied:
        for cap_id in resolution.satisfied:
            lines.append(f"  {cap_id}")
    else:
        lines.append("  none")

    lines.append("")
    lines.append("Missing:")
    if resolution.missing:
        for cap_id in resolution.missing:
            lines.append(f"  {cap_id}")
    else:
        lines.append("  none")

    lines.append("")
    lines.append("Unknown:")
    if resolution.unknown:
        for cap_id in resolution.unknown:
            lines.append(f"  {cap_id}")
    else:
        lines.append("  none")

    return "\n".join(lines)


def harness_command(args):
    """Execute `rapid harness` subcommands (`list`, `show`, `init`, `lock`, `resolve`)."""
    action = getattr(args, "harness_action", None) or getattr(args, "action", None)
    try:
        registry = HarnessRegistry(CURRENT_DIR, PROJECT_RAPID_DIR)

        if action == "list":
            profiles = registry.list_profiles()
            if getattr(args, "json", False):
                payload = {
                    "schema_version": HARNESS_PROFILE_SCHEMA_VERSION,
                    "profiles": [
                        {
                            "id": item.id,
                            "source": item.source,
                            "profile_digest": item.profile_digest,
                            "content_digest": item.profile_digest,
                            "capabilities": [
                                cap.to_dict() for cap in item.profile.capabilities
                            ],
                            "profile": item.profile.to_dict(),
                        }
                        for item in profiles
                    ],
                }
                print(json.dumps(payload, indent=2))
                return 0

            for item in profiles:
                print(
                    f"{item.id:<20} {item.source:<36} {item.profile_digest[:12]}"
                )
            return 0

        if action == "show":
            harness_id = getattr(args, "harness_id", None) or getattr(args, "id", None)
            resolved = registry.resolve_active_profile(harness_id)
            if getattr(args, "json", False):
                payload = {
                    "schema_version": HARNESS_PROFILE_SCHEMA_VERSION,
                    "id": resolved.id,
                    "source": resolved.source,
                    "profile_digest": resolved.profile_digest,
                    "content_digest": resolved.profile_digest,
                    "capabilities": [
                        cap.to_dict() for cap in resolved.profile.capabilities
                    ],
                    "profile": resolved.profile.to_dict(),
                }
                print(json.dumps(payload, indent=2))
                return 0
            print(render_harness_show_text(resolved))
            return 0

        if action == "init":
            harness_id = getattr(args, "harness_id", None) or getattr(args, "id", None)
            path = registry.initialize_project_profile(harness_id)
            resolved = registry.resolve_active_profile(harness_id)
            if getattr(args, "json", False):
                payload = {
                    "schema_version": HARNESS_PROFILE_SCHEMA_VERSION,
                    "id": resolved.id,
                    "source": resolved.source,
                    "path": resolved.source,
                    "profile_digest": resolved.profile_digest,
                    "content_digest": resolved.profile_digest,
                    "capabilities": [
                        cap.to_dict() for cap in resolved.profile.capabilities
                    ],
                    "profile": resolved.profile.to_dict(),
                }
                print(json.dumps(payload, indent=2))
                return 0
            print_success(tr("Harness profile '{id}' written to: {path}").format(id=resolved.id, path=path))
            return 0

        if action == "lock":
            lock_obj, lock_path = write_capability_lock(
                CURRENT_DIR,
                PROJECT_RAPID_DIR,
                registry=registry,
            )
            if getattr(args, "json", False):
                print(lock_obj.to_json(indent=2))
                return 0
            print_success(
                tr("Capabilities lock written to: {lock_path} ({profiles_count} profiles)").format(lock_path=lock_path, profiles_count=len(lock_obj.profiles))
            )
            return 0

        if action == "resolve":
            run_id = getattr(args, "run", None) or getattr(args, "run_id", None)
            if not run_id or not str(run_id).strip():
                raise InvalidCapabilityResolutionError(
                    "Option '--run' is required to resolve harness capabilities."
                )
            run_registry = RunRegistry(CURRENT_DIR, PROJECT_RAPID_DIR)
            record = run_registry.get(run_id)
            contract = run_registry.get_contract(record.id)

            if getattr(args, "locked", False):
                lock_obj = load_capability_lock(CURRENT_DIR, PROJECT_RAPID_DIR)
                locked_entry = lock_obj.get_profile(contract.harness)
                target_profile = locked_entry.profile
                target_source = locked_entry.source
            else:
                resolved = registry.resolve_active_profile(contract.harness)
                target_profile = resolved.profile
                target_source = resolved.source

            extra_reqs = tuple(getattr(args, "require", None) or ())
            resolution = CapabilityResolver().resolve(
                contract,
                target_profile,
                profile_source=target_source,
                extra_requirements=extra_reqs,
            )

            if getattr(args, "json", False):
                print(resolution.to_json(indent=2))
            else:
                print(render_capability_resolution_text(resolution, run_id=record.id))

            if (
                getattr(args, "require_compatible", False)
                and resolution.status != CompatibilityStatus.COMPATIBLE
            ):
                raise IncompatibleHarnessError(
                    f"Harness '{resolution.harness_id}' is not compatible with run '{record.id}' (status={resolution.status.value}). "
                    "Declare or verify required capabilities in '.rapid-os/harnesses/' or select a compatible harness."
                )
            return 0

        print(
            tr("RAPID1102 A 'rapid harness' subcommand is required (use: list, show, init, lock, resolve)."),
            file=sys.stderr,
        )
        sys.exit(1)
    except HarnessCapabilityError as exc:
        print(f"{exc.code} {exc}", file=sys.stderr)
        sys.exit(1)
    except ExecutionError as exc:
        print(f"{exc.code} {exc}", file=sys.stderr)
        sys.exit(1)
    except ValueError as exc:
        code = getattr(exc, "code", None) or "RAPID1102"
        print(f"{code} {exc}", file=sys.stderr)
        sys.exit(1)


def render_evidence_show_text(evidence: RunEvidence) -> str:
    lines = [
        f"Evidence: {evidence.id}",
        f"Run: {evidence.run_id}",
        f"Kind: {evidence.kind.value}",
        f"Producer: {evidence.producer}",
        f"Summary: {evidence.summary}",
        f"Contract Digest: {evidence.contract_digest}",
        f"State Revision: s{evidence.state_revision} ({evidence.state_digest})",
        f"Content Digest: {evidence.content_digest}",
        f"Tasks: {', '.join(evidence.task_ids) if evidence.task_ids else 'none'}",
        f"Gates: {', '.join(evidence.gate_ids) if evidence.gate_ids else 'none'}",
        f"Capabilities: {', '.join(evidence.capability_ids) if evidence.capability_ids else 'none'}",
        "",
        "Payload:",
    ]
    for key, val in sorted(evidence.payload.items()):
        lines.append(f"  {key}: {json.dumps(val, ensure_ascii=False)}")

    lines.append("")
    lines.append("Artifacts:")
    if evidence.artifacts:
        for art in evidence.artifacts:
            lines.append(
                f"  {art.path} ({art.size_bytes} bytes, sha256={art.sha256[:12]})"
            )
    else:
        lines.append("  none")
    return "\n".join(lines)


DEFAULT_RUN_HELP = "Target run identifier (default: the active run or, without one, the last one closed)."


def _default_run_id(*, error, as_json):
    """The run a read-only command means without `--run`: the active one or, without it, the last one closed.

    The text output starts with `Run: <id>`; the JSON output already carries `run_id`. Without runs, `error`."""
    from rapid_os.domain.execution import RunStatus
    from rapid_os.orchestration.session import load_session

    registry = RunRegistry(CURRENT_DIR, PROJECT_RAPID_DIR)
    session = load_session(PROJECT_RAPID_DIR)
    run_id = None
    if session and session.active_run_id and registry.exists(session.active_run_id):
        if not registry.get_state(session.active_run_id).status.is_terminal:
            run_id = session.active_run_id
    if run_id is None:
        closed = [record.id for record in registry.list_runs() if registry.get_state(record.id).status.is_terminal]
        if not closed:
            raise error
        # Runs keep no clock and their ids sort by spec: `run.json` is rewritten with each state. A fresh clone has
        # similar times, so the id breaks ties; the `Run:` line says which one was taken.
        run_id = max(closed, key=lambda item: ((registry.runs_dir / item / "run.json").stat().st_mtime_ns, item))
    if not as_json:
        print(f"Run: {run_id}")
    return run_id


def evidence_command(args):
    """Execute `rapid evidence` subcommands (`list`, `show`, `add`, `verify`)."""
    action = getattr(args, "evidence_action", None) or getattr(args, "action", None)
    try:
        registry = EvidenceRegistry(CURRENT_DIR, PROJECT_RAPID_DIR)

        if action == "list":
            run_id = getattr(args, "run", None) or getattr(args, "run_id", None)
            if not run_id or not str(run_id).strip():
                run_id = _default_run_id(
                    error=InvalidRunEvidenceError("No runs to list evidence for: pass --run or start one with 'rapid start'."),
                    as_json=getattr(args, "json", False),
                )
            records = registry.list(run_id)
            set_digest = compute_evidence_set_digest(run_id, records)
            if getattr(args, "json", False):
                payload = {
                    "schema_version": RUN_EVIDENCE_SCHEMA_VERSION,
                    "run_id": run_id,
                    "evidence_set_digest": set_digest,
                    "records": [rec.to_dict() for rec in records],
                }
                print(json.dumps(payload, indent=2, ensure_ascii=False))
                return 0

            if not records:
                print(f"No evidence records found for run '{run_id}'.")
                return 0
            for rec in records:
                print(
                    f"{rec.id:<8} s{rec.state_revision:<4} {rec.kind.value:<18} {rec.producer:<22} {rec.summary}"
                )
            return 0

        if action == "show":
            run_id = getattr(args, "run", None) or getattr(args, "run_id", None)
            evidence_id = getattr(args, "evidence_id", None) or getattr(
                args, "id", None
            )
            if not run_id or not str(run_id).strip():
                raise InvalidRunEvidenceError(
                    "Option '--run' is required to show an evidence record."
                )
            if not evidence_id or not str(evidence_id).strip():
                raise InvalidRunEvidenceError(
                    "Argument '<evidence-id>' is required to show an evidence record."
                )
            record_obj = registry.get(run_id, evidence_id)
            if getattr(args, "json", False):
                print(record_obj.to_json(indent=2))
                return 0
            print(render_evidence_show_text(record_obj))
            return 0

        if action == "add":
            run_id = getattr(args, "run", None) or getattr(args, "run_id", None)
            input_file = getattr(args, "input", None)
            if not run_id or not str(run_id).strip():
                raise InvalidRunEvidenceError(
                    "Option '--run' is required to add evidence."
                )
            if not input_file or not str(input_file).strip():
                raise InvalidRunEvidenceError(
                    "Option '--input' is required to add evidence."
                )
            input_path = Path(input_file)
            if not input_path.is_absolute():
                input_path = CURRENT_DIR / input_path
            added = registry.add(run_id, input_path, external=True)
            if getattr(args, "json", False):
                print(added.to_json(indent=2))
                return 0
            print_success(
                tr("Evidence '{id}' ({value}) recorded for run '{run_id}'.").format(id=added.id, value=added.kind.value, run_id=added.run_id)
            )
            return 0

        if action == "verify":
            run_id = getattr(args, "run", None) or getattr(args, "run_id", None)
            if not run_id or not str(run_id).strip():
                run_id = _default_run_id(
                    error=InvalidRunEvidenceError("No runs to verify evidence for: pass --run or start one with 'rapid start'."),
                    as_json=getattr(args, "json", False),
                )
            records = registry.verify(run_id)
            orphans = registry.orphan_artifact_dirs(run_id)
            set_digest = compute_evidence_set_digest(run_id, records)
            if getattr(args, "json", False):
                payload = {
                    "schema_version": RUN_EVIDENCE_SCHEMA_VERSION,
                    "ok": True,
                    "run_id": run_id,
                    "record_count": len(records),
                    "evidence_set_digest": set_digest,
                    "records": [rec.to_dict() for rec in records],
                    "orphan_artifact_dirs": [p.name for p in orphans],
                }
                print(json.dumps(payload, indent=2, ensure_ascii=False))
                return 0

            print(
                f"Evidence verified for run '{run_id}': {len(records)} record(s), digest={set_digest}"
            )
            for orphan in orphans:
                print(
                    f"RAPID1209 Trailing evidence artifact {orphan.name} detected (orphan evidence artifact directory: {orphan.name}). "
                    "The previous evidence write may have been interrupted. "
                    "Resolve or inspect the orphan before adding new evidence.",
                    file=sys.stderr,
                )
            return 0

        print(
            tr("RAPID1202 A 'rapid evidence' subcommand is required (use: list, show, add, verify)."),
            file=sys.stderr,
        )
        sys.exit(1)
    except EvidenceError as exc:
        print(f"{exc.code} {exc}", file=sys.stderr)
        sys.exit(1)
    except ExecutionError as exc:
        print(f"{exc.code} {exc}", file=sys.stderr)
        sys.exit(1)
    except ValueError as exc:
        code = getattr(exc, "code", None) or "RAPID1202"
        print(f"{code} {exc}", file=sys.stderr)
        sys.exit(1)


def render_evaluation_report_text(
    report: EvaluationReport,
    *,
    stale: bool = False,
) -> str:
    extra_caps_text = (
        ", ".join(report.extra_capability_ids)
        if report.extra_capability_ids
        else "none"
    )
    lines = [
        f"Run: {report.run_id}",
        f"Contract Digest: {report.contract_digest}",
        f"State Revision: s{report.state_revision} ({report.state_digest})",
        f"Evidence Set Digest: {report.evidence_set_digest}",
        f"Ruleset: v{report.ruleset_version} ({report.ruleset_digest})",
        f"Extra Capabilities: {extra_caps_text}",
        f"Report Digest: {report.report_digest}",
        f"Verdict: {report.verdict.value.upper()}",
    ]
    if stale:
        lines.append("Stale: YES (RAPID1227)")
        try:
            evidence = EvidenceRegistry(CURRENT_DIR, PROJECT_RAPID_DIR).list(report.run_id)
            reported_ids = [
                eid for assertion in report.assertions for eid in assertion.evidence_ids
            ]
            reported_numbers = [
                int(eid[1:]) for eid in reported_ids
                if len(eid) > 1 and eid[1:].isdigit()
            ]
            latest_reported = max(reported_numbers, default=0)
            added = [
                item.id for item in evidence
                if len(item.id) > 1 and item.id[1:].isdigit()
                and int(item.id[1:]) > latest_reported
            ]
            if added:
                lines.append("Changed since report: evidence added " + ", ".join(added) + ".")
            else:
                lines.append("Changed since report: the evidence set digest no longer matches.")
        except Exception:
            lines.append("Changed since report: the evidence set digest no longer matches.")
        lines.append(f"Resolve by running 'rapid eval run --run {report.run_id} --write' for a fresh report.")

    lines.append("")
    lines.append("Assertions:")
    for item in report.assertions:
        req_tag = "required" if item.required else "optional"
        ev_str = (
            f" [evidence: {', '.join(item.evidence_ids)}]"
            if item.evidence_ids
            else ""
        )
        lines.append(
            f"  {item.id:<40} {item.status.value.upper():<16} ({req_tag}) {item.reason}{ev_str}"
        )
    return "\n".join(lines)


def eval_command(args):
    """Execute `rapid eval` subcommands (`run`, `list`, `show`)."""
    action = getattr(args, "eval_action", None) or getattr(args, "action", None)
    try:
        registry = EvalRegistry(CURRENT_DIR, PROJECT_RAPID_DIR)

        if action == "run":
            run_id = getattr(args, "run", None) or getattr(args, "run_id", None)
            if not run_id or not str(run_id).strip():
                raise InvalidEvaluationReportError(
                    "Option '--run' is required to evaluate a run."
                )
            extra_reqs = tuple(getattr(args, "require", None) or ())
            ruleset_version = getattr(args, "ruleset", None)
            report = registry.evaluate_run(
                run_id,
                extra_capability_requirements=extra_reqs,
                write=bool(getattr(args, "write", False)),
                ruleset_version=ruleset_version,
            )

            if getattr(args, "json", False):
                print(report.to_json(indent=2))
            else:
                print(render_evaluation_report_text(report))

            if getattr(args, "require_pass", False):
                if report.verdict == EvaluationVerdict.UNVERIFIED:
                    raise EvaluationUnverifiedError(
                        f"Evaluation for run '{report.run_id}' is unverified (verdict={report.verdict.value}). "
                        "One or more required assertions lack verified evidence; attach qualifying evidence with 'rapid evidence add' and re-run evaluation."
                    )
                if report.verdict == EvaluationVerdict.FAIL:
                    raise EvaluationFailedError(
                        f"Evaluation for run '{report.run_id}' failed (verdict={report.verdict.value}). "
                        "Inspect failing assertions in the evaluation report and resolve the underlying failures."
                    )
            return 0

        if action == "list":
            run_id = getattr(args, "run", None) or getattr(args, "run_id", None)
            if not run_id or not str(run_id).strip():
                raise InvalidEvaluationReportError(
                    "Option '--run' is required to list evaluation reports."
                )
            entries = registry.list_report_entries(run_id)
            if getattr(args, "json", False):
                payload = {
                    "schema_version": EVALUATION_REPORT_SCHEMA_VERSION,
                    "run_id": run_id,
                    "reports": [
                        {
                            "revision": rev_num,
                            "file": rep_path.name,
                            "verdict": rep_obj.verdict.value,
                            "state_revision": rep_obj.state_revision,
                            "state_digest": rep_obj.state_digest,
                            "evidence_set_digest": rep_obj.evidence_set_digest,
                            "ruleset_version": rep_obj.ruleset_version,
                            "ruleset_digest": rep_obj.ruleset_digest,
                            "extra_capability_ids": list(
                                rep_obj.extra_capability_ids
                            ),
                            "report_digest": rep_obj.report_digest,
                            "stale": is_stale,
                        }
                        for rev_num, rep_path, rep_obj, is_stale in entries
                    ],
                }
                print(json.dumps(payload, indent=2, ensure_ascii=False))
                return 0

            if not entries:
                print(f"No evaluation reports found for run '{run_id}'.")
                return 0
            for rev_num, rep_path, rep_obj, is_stale in entries:
                stale_label = "STALE" if is_stale else "CURRENT"
                print(
                    f"{rep_path.name:<12} rev={rev_num:<4} s{rep_obj.state_revision:<4} {rep_obj.verdict.value.upper():<18} {stale_label:<8} {rep_obj.report_digest[:12]}"
                )
            return 0

        if action == "show":
            run_id = getattr(args, "run", None) or getattr(args, "run_id", None)
            if not run_id or not str(run_id).strip():
                run_id = _default_run_id(
                    error=InvalidEvaluationReportError("No runs to show an evaluation report for: pass --run or start one with 'rapid start'."),
                    as_json=getattr(args, "json", False),
                )
            revision = getattr(args, "revision", None)
            report = registry.get_report(run_id, revision=revision)
            stale = registry.is_report_stale(report)
            if getattr(args, "json", False):
                print(report.to_json(indent=2))
                return 0
            print(render_evaluation_report_text(report, stale=stale))
            # What a person accepted outside the evaluated evidence (the report itself is digest-bound).
            for line in _person_acceptance_lines(run_id):
                print(line)
            return 0

        print(
            tr("RAPID1221 A 'rapid eval' subcommand is required (use: run, list, show)."),
            file=sys.stderr,
        )
        sys.exit(1)
    except EvaluationError as exc:
        print(f"{exc.code} {exc}", file=sys.stderr)
        sys.exit(1)
    except EvidenceError as exc:
        print(f"{exc.code} {exc}", file=sys.stderr)
        sys.exit(1)
    except HarnessCapabilityError as exc:
        print(f"{exc.code} {exc}", file=sys.stderr)
        sys.exit(1)
    except ExecutionError as exc:
        print(f"{exc.code} {exc}", file=sys.stderr)
        sys.exit(1)
    except ValueError as exc:
        code = getattr(exc, "code", None) or "RAPID1221"
        print(f"{code} {exc}", file=sys.stderr)
        sys.exit(1)


def _person_acceptance_lines(run_id: str) -> list[str]:
    """`rapid eval show`: the acceptances a person recorded (another test command, an unverified reproduction)."""
    try:
        evidence = EvidenceRegistry(CURRENT_DIR, PROJECT_RAPID_DIR).list(run_id)
    except Exception:
        return []
    lines = []
    for ev in evidence:
        payload = ev.payload or {}
        if ev.kind.value != "review" or not payload.get("accepts"):
            continue
        what = {
            "reproduction_inconclusive": tr("reproduction not checked at the baseline ({task_ids_list})").format(task_ids_list=', '.join(ev.task_ids)),
            "test_command_mismatch": tr("a different test command than the baseline's"),
        }.get(str(payload["accepts"]), str(payload["accepts"]))
        lines.append(tr("Accepted by {value}: {what}, reason \"{value2}\" ({id})").format(value=payload.get('reviewer'), what=what, value2=payload.get('reason', ''), id=ev.id))
    return lines


def finished_run_session(root, rapid_dir):
    from rapid_os.orchestration.lifecycle import finished_run_session as last_finished

    return last_finished(root, rapid_dir)


def check_command(args):
    """Execute rapid check command."""
    import subprocess
    from rapid_os.adapters.design_rules import TaskDesignError
    from rapid_os.orchestration.session import load_session
    from rapid_os.orchestration.check import refused_gate_message, run_check

    raw_argv = getattr(args, "argv", None) or []
    argv = list(raw_argv)
    if argv and argv[0] == "--":
        argv = argv[1:]
    config = load_project_config(CONFIG_FILE)
    test_cmd = config.get("test_command")
    test_cmd = list(test_cmd) if isinstance(test_cmd, (list, tuple)) and test_cmd else None
    accept_reason = getattr(args, "accept_test_command", None)
    if not argv:
        # Without argv Rapid OS runs the configured test_command itself (H-61): the agent quotes nothing.
        if test_cmd is None:
            print(
                tr((
                    "RAPID1301 `rapid check` without a command runs the project's test_command, and none is "
                    "configured. {TEST_COMMAND_FIX}, or pass the command after `--` (rapid check -- <argv...>)."
                )).format(TEST_COMMAND_FIX=tr(TEST_COMMAND_FIX)),
                file=sys.stderr,
            )
            sys.exit(1)
        if accept_reason is not None:
            print(
                tr((
                    "RAPID1440 `--accept-test-command` accepts a command other than test_command: pass it after "
                    "`--`. Without a command, `rapid check` already runs the configured one."
                )),
                file=sys.stderr,
            )
            sys.exit(1)
        argv = list(test_cmd)

    session = load_session(PROJECT_RAPID_DIR) or finished_run_session(CURRENT_DIR, PROJECT_RAPID_DIR)
    if not session or not session.active_run_id:
        print("RAPID1307 No active run session found (.rapid-os/session.json).", file=sys.stderr)
        sys.exit(1)

    run_id = session.active_run_id
    registry = RunRegistry(CURRENT_DIR, PROJECT_RAPID_DIR)
    try:
        current_state = registry.get_state(run_id)
        contract = registry.get_contract(run_id)
    except Exception as exc:
        print(f"RAPID1304 Run '{run_id}' not found: {exc}", file=sys.stderr)
        sys.exit(1)

    if current_state.status.is_terminal:
        print(
            tr("RAPID1342 The run {run_id} already ended ({value}); start a new one with rapid start.").format(run_id=run_id, value=current_state.status.value),
            file=sys.stderr,
        )
        sys.exit(1)

    task_arg = getattr(args, "task", None)
    task_ids = [task_arg] if task_arg else []
    gate_arg = getattr(args, "gate", None)
    gate_ids = [gate_arg] if gate_arg else []
    expect = getattr(args, "expect", "pass")

    if expect == "fail":
        if gate_arg:
            print(
                "RAPID1320 'rapid check --expect fail' cannot be bound to a gate (--gate). "
                "Expected failures must be linked exclusively to a task.",
                file=sys.stderr,
            )
            sys.exit(1)
        if not task_ids:
            in_prog = [t.id for t in current_state.tasks if t.status == TaskStatus.IN_PROGRESS]
            if len(in_prog) == 1:
                task_ids = [in_prog[0]]
            else:
                print(
                    "RAPID1320 'rapid check --expect fail' must be bound to a task via --task or "
                    f"require exactly one task in_progress (found {len(in_prog)}).",
                    file=sys.stderr,
                )
                sys.exit(1)
        gate_ids = []
    else:
        # Default binding when neither --task nor --gate is passed
        if not task_ids and not gate_ids:
            if current_state.status == RunStatus.PREPARED:
                gate_ids = ["gate.baseline"]
            elif current_state.status == RunStatus.ACTIVE:
                in_prog = [t.id for t in current_state.tasks if t.status == TaskStatus.IN_PROGRESS]
                if len(in_prog) == 1:
                    task_ids = [in_prog[0]]
                else:
                    terminal_tasks = [
                        t for t in current_state.tasks
                        if t.status in (TaskStatus.DONE, TaskStatus.SKIPPED)
                    ]
                    if len(terminal_tasks) == len(current_state.tasks):
                        test_gates = [g.id for g in contract.gates if g.kind == GateKind.IMPLEMENTATION_TESTS]
                        gate_ids = test_gates or ["gate.tests"]

    kind = getattr(args, "kind", None)
    if kind == "test":
        kind = "test_result"
    elif kind == "command":
        kind = "command_result"

    timeout = float(config.get("check_timeout_s", 600))
    try:
        check_cwd = _run_workspace_cwd()
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
    test_gate_ids = {g.id for g in contract.gates if g.kind in (GateKind.BASELINE_CHECK, GateKind.IMPLEMENTATION_TESTS)}
    accepted = None
    if accept_reason is not None:
        from rapid_os.orchestration.lifecycle import accept_check_command

        if test_cmd is not None and argv == test_cmd:
            print(tr("The command is the project's test_command: there is nothing to accept."), file=sys.stderr)
        elif not set(gate_ids) & test_gate_ids:
            print(
                tr((
                    "RAPID1440 `--accept-test-command` only applies to a check of gate.tests or gate.baseline "
                    "(`rapid check --gate gate.tests --accept-test-command \"REASON\" -- <command>`)."
                )),
                file=sys.stderr,
            )
            sys.exit(1)
        else:
            refusal, accepted = accept_check_command(
                CURRENT_DIR, run_id, argv, test_cmd, accept_reason,
                gate_ids=[g for g in gate_ids if g in test_gate_ids],
                reviewer=getattr(args, "reviewer", None),
                cwd=check_cwd,
            )
            if refusal is not None:
                print(refusal, file=sys.stderr)
                sys.exit(1)
    weak_reason = getattr(args, "accept_weak_tests", None)
    if weak_reason is not None:
        refusal = _weak_tests_refusal(weak_reason, contract, gate_ids, expect, getattr(args, "json", False))
        if refusal:
            print(refusal, file=sys.stderr)
            sys.exit(1)
    try:
        res = run_check(
            CURRENT_DIR,
            PROJECT_RAPID_DIR,
            run_id,
            argv,
            task_ids=task_ids,
            gate_ids=gate_ids,
            kind=kind,
            test_command=test_cmd,
            timeout=timeout,
            expect=expect,
            cwd=check_cwd,
            accepted=accepted,
        )
    except TaskDesignError as exc:
        print(f"{exc.code} {exc}", file=sys.stderr)
        for violation in exc.violations:
            print(violation.to_line(), file=sys.stderr)
        sys.exit(1)
    except FileNotFoundError:
        print(f"Command not found: '{argv[0]}'", file=sys.stderr)
        sys.exit(1)
    except subprocess.TimeoutExpired:
        print(f"Command timed out after {timeout}s: {' '.join(argv)}", file=sys.stderr)
        sys.exit(1)
    except Exception as exc:
        print(f"Error executing check: {exc}", file=sys.stderr)
        sys.exit(1)

    strength = None
    if expect != "fail" and res.exit_code == 0 and res.evidence is not None:
        strength = _test_strength_after_check(
            res, contract, session, run_id, test_cmd, check_cwd, timeout, weak_reason, getattr(args, "reviewer", None)
        )

    if expect == "fail":
        if getattr(args, "json", False):
            payload = {
                "run_id": res.run_id,
                "argv": list(res.argv),
                "exit_code": res.exit_code,
                "log_path": str(res.log_path.relative_to(CURRENT_DIR)).replace("\\", "/"),
                "kind": res.kind,
                "passed": res.passed,
                "failed": res.failed,
                "skipped": res.skipped,
                "evidence_id": res.evidence.id if res.evidence else None,
            }
            print(json.dumps(payload, indent=2))
            sys.exit(0 if res.evidence is not None else 1)

        if res.evidence is None:
            print(f"Check expected failure, but command succeeded (exit code {res.exit_code})", file=sys.stderr)
            sys.exit(1)

        print_success(f"Expected failure confirmed (evidence {res.evidence.id})")
        return 0

    if getattr(args, "json", False):
        payload = {
            "run_id": res.run_id,
            "argv": list(res.argv),
            "exit_code": res.exit_code,
            "log_path": str(res.log_path.relative_to(CURRENT_DIR)).replace("\\", "/"),
            "kind": res.kind,
            "passed": res.passed,
            "failed": res.failed,
            "skipped": res.skipped,
            "evidence_id": res.evidence.id if res.evidence else None,
            "refused_gates": list(res.refused_gates),
            "components": [dict(part) for part in res.components],
        }
        if strength is not None:
            payload["strength"] = {k: v for k, v in strength.items() if k != "lines"}
        if res.refused_gates:
            payload["code"] = "RAPID1440"
            payload["message"] = refused_gate_message(res.argv, res.refused_gates, res.evidence)
        print(json.dumps(payload, indent=2))
        if res.exit_code != 0:
            sys.exit(res.exit_code)
        if strength is not None and strength.get("refusal"):
            sys.exit(1)
        sys.exit(1 if res.refused_gates and gate_arg else 0)

    if res.exit_code != 0:
        print(f"Check failed with exit code {res.exit_code}", file=sys.stderr)
        print(f"Log: {res.log_path}", file=sys.stderr)
        if res.output:
            lines = res.output.strip().splitlines()
            tail = "\n".join(lines[-10:])
            print(f"Tail:\n{tail}", file=sys.stderr)
        sys.exit(res.exit_code)

    if res.refused_gates:
        # H-68: the check ran and is recorded, but it says nothing about gate.tests or gate.baseline.
        print(f"Check recorded (evidence {res.evidence.id if res.evidence else 'recorded'}), without "
              f"{', '.join(res.refused_gates)}.")
        print(refused_gate_message(res.argv, res.refused_gates, res.evidence), file=sys.stderr)
        # An explicit `--gate` asked for something that did not happen; the default binding did not.
        if gate_arg:
            sys.exit(1)
        return 0
    print_success(f"Check passed (evidence {res.evidence.id if res.evidence else 'recorded'})")
    if res.not_a_test_run:
        print(
            tr((
                "WARNING RAPID1432 `--kind test` is not enough: the output had no test summary (pytest, unittest, "
                "vitest, jest, cargo test, go test -v) and the command is not the project's test_command. It was "
                "stored as command_result and does not satisfy gate.tests or gate.baseline. Run the project's test "
                "command (`rapid next` gives it)."
            )),
            file=sys.stderr,
        )
    elif res.kind == "test_result":
        print(f"Tests: {res.passed} passed, {res.failed} failed, {res.skipped} skipped"
              + ("" if res.counted else tr(" (no test summary in the output; the count comes from the exit code)")))
        for part in res.components:  # H-66: each component of a combined test command, or each runner
            label = part.get("command") or part.get("runner")
            count = (f"{part['passed']} passed, {part['failed']} failed, {part['skipped']} skipped"
                     if part.get("counted", True) else tr("no test summary"))
            print(f"  {label}: {count}")
    elif res.tests_expected:
        print(
            tr((
                "WARNING No test count could be read from the output: it was stored as command_result, without a "
                "count. A refactor compares that count with the baseline; use the test command (`rapid check` "
                "without a command)."
            )),
            file=sys.stderr,
        )
    if strength is not None:
        print("\n".join(strength["lines"]))
        if strength.get("note"):
            print(strength["note"])
        if strength.get("refusal"):
            print(strength["refusal"], file=sys.stderr)
            sys.exit(1)
        if strength.get("accepted"):
            print(tr("Tests accepted as they are; the run's verdict will be at most pass_with_waivers."))
        elif strength["verdict"] in ("fail", "unverified"):
            print(f"WARNING {strength['reason']}", file=sys.stderr)
    return 0


def _strength_handover(run_id, contract, acceptance):
    """`(lines, payload)` of the latest test strength check for `rapid next` in await_human_approval (ruleset 5+)."""
    from rapid_os.orchestration.lifecycle import strength_summary_lines
    from rapid_os.orchestration.progress import strength_payload

    lines = strength_summary_lines(CURRENT_DIR, PROJECT_RAPID_DIR, run_id, contract, acceptance)
    if not lines:
        return [], None
    return lines, strength_payload(contract, EvidenceRegistry(CURRENT_DIR, PROJECT_RAPID_DIR).list(run_id))


def _weak_tests_refusal(reason, contract, gate_ids, expect, as_json) -> str | None:
    """Why `rapid check --accept-weak-tests` cannot go on (checked before the tests run), or None."""
    from rapid_os.orchestration.lifecycle import weak_tests_acceptance_refusal

    tests_gates = {g.id for g in contract.gates if g.kind == GateKind.IMPLEMENTATION_TESTS}
    if contract.test_strength_criteria is None:
        return tr("RAPID1467 This run does not check test strength: there is nothing to accept.")
    if expect == "fail" or not set(gate_ids) & tests_gates:
        return (
            tr((
                "RAPID1467 --accept-weak-tests only applies to the check of the tests gate (`rapid check --gate "
                "{value} --accept-weak-tests \"REASON\"`)."
            )).format(value=sorted(tests_gates)[0] if tests_gates else 'gate.tests')
        )
    if as_json:
        return tr("RAPID1467 --accept-weak-tests asks in the terminal: it cannot be combined with --json.")
    return weak_tests_acceptance_refusal(reason)


def _test_strength_after_check(res, contract, session, run_id, test_cmd, check_cwd, timeout, weak_reason, reviewer):
    """Ruleset 5+: after a passing check of the test gate, run the run's tests on the tree it started from and
    record the `tests_strength` evidence. None when the run does not judge test strength or the check was not
    the test gate's. With `weak_reason`, a person may accept tests that do not prove the change."""
    from rapid_os.domain.evals import contract_ruleset_version, hardened_strength_rules, weakened_tests_block
    from rapid_os.domain.test_strength import TEST_STRENGTH_RULESET_VERSION, strength_judgement, strength_lines

    if contract.test_strength_criteria is None or contract_ruleset_version(contract) < TEST_STRENGTH_RULESET_VERSION:
        return None
    tests_gates = {g.id for g in contract.gates if g.kind == GateKind.IMPLEMENTATION_TESTS}
    gate = next((g for g in res.evidence.gate_ids if g in tests_gates), None)
    if gate is None or res.kind != "test_result" or not test_cmd:
        return None
    from rapid_os.adapters.spec_registry import SpecRegistry
    from rapid_os.orchestration.falsification import check_test_strength, strength_evidence_input
    from rapid_os.orchestration.lifecycle import accept_weak_tests
    from rapid_os.orchestration.reproduction import baseline_failed_count

    evidence_reg = EvidenceRegistry(CURRENT_DIR, PROJECT_RAPID_DIR)
    registry = RunRegistry(CURRENT_DIR, PROJECT_RAPID_DIR)
    print(tr("Checking that the run's tests fail without the implementation..."), file=sys.stderr)
    outcome = check_test_strength(
        PROJECT_RAPID_DIR, run_id, session, test_cmd, contract.test_strength_criteria,
        cwd=Path(check_cwd) if check_cwd is not None else CURRENT_DIR, timeout=timeout,
        baseline_failed=baseline_failed_count(evidence_reg.list(run_id)),
    )
    evidence = evidence_reg.add(
        run_id,
        strength_evidence_input(
            run_id, registry.get_state(run_id).revision, outcome, CURRENT_DIR, res.evidence.payload.get("tree")
        ),
        base_dir=CURRENT_DIR,
    )
    blocks = weakened_tests_block(contract)
    hardened = hardened_strength_rules(contract)
    verdict, reason = strength_judgement(outcome.payload, gate, weakening_blocks=blocks, hardened_rules=hardened)
    try:
        criteria = SpecRegistry(CURRENT_DIR, PROJECT_RAPID_DIR).get_revision(
            contract.spec_id, contract.spec_revision
        ).acceptance_criteria
    except Exception:  # the texts only label the lines
        criteria = ()
    lines = strength_lines(
        outcome.payload, list(criteria or ()), evidence.id, weakening_blocks=blocks, hardened_rules=hardened
    )
    result = {
        "evidence_id": evidence.id,
        "gate": gate,
        "verdict": verdict,
        "reason": reason,
        "status": outcome.payload["status"],
        "files": outcome.payload["files"],
        "criteria": outcome.payload["criteria"],
        "warnings": outcome.payload["warnings"],
        "weakened": outcome.payload.get("weakened", []),
        **({"uncovered_files": outcome.payload["uncovered_files"]} if outcome.payload.get("uncovered_files") else {}),
        "lines": lines,
    }
    if weak_reason is not None:
        if verdict in ("fail", "unverified"):
            refusal = accept_weak_tests(
                CURRENT_DIR, PROJECT_RAPID_DIR, run_id, evidence_reg, "\n".join(lines), weak_reason, reviewer=reviewer
            )
            result["accepted"] = refusal is None
            if refusal:
                result["refusal"] = refusal
        else:
            result["note"] = tr("The tests already show the change: there is nothing to accept.")
    return result


def task_command(args):
    """Execute rapid task start|done|skip command."""
    from rapid_os.adapters.design_rules import TaskDesignError
    from rapid_os.orchestration.session import load_session
    from rapid_os.orchestration.check import MODES_WITHOUT_TESTS, run_check

    action = getattr(args, "task_action", None)
    if not action:
        print(tr("RAPID1306 A task subcommand is required (start, done, skip)."), file=sys.stderr)
        sys.exit(1)

    session = load_session(PROJECT_RAPID_DIR) or finished_run_session(CURRENT_DIR, PROJECT_RAPID_DIR)
    if not session or not session.active_run_id:
        print("RAPID1307 No active run session found (.rapid-os/session.json).", file=sys.stderr)
        sys.exit(1)

    run_id = session.active_run_id
    registry = RunRegistry(CURRENT_DIR, PROJECT_RAPID_DIR)
    evidence_reg = EvidenceRegistry(CURRENT_DIR, PROJECT_RAPID_DIR)

    try:
        run_record = registry.get(run_id)
        current_state = registry.get_state(run_id)
    except Exception as exc:
        print(f"RAPID1304 Run '{run_id}' not found: {exc}", file=sys.stderr)
        sys.exit(1)

    target_task_id = getattr(args, "task_id", None)
    reason = getattr(args, "reason", None) or ""

    if action == "start":
        if not target_task_id:
            # find first pending task
            pending = [t for t in current_state.tasks if t.status == TaskStatus.PENDING]
            if not pending:
                print("RAPID1306 No pending tasks found to start.", file=sys.stderr)
                sys.exit(1)
            target_task_id = pending[0].id

        try:
            next_state = registry.transition_task(
                run_id,
                target_task_id,
                TaskStatus.IN_PROGRESS,
                reason=reason or f"Started task {target_task_id}",
            )
        except Exception as exc:
            print(f"RAPID1306 Error transitioning task: {exc}", file=sys.stderr)
            sys.exit(1)

        if getattr(args, "json", False):
            print(json.dumps({
                "run_id": run_id,
                "task_id": target_task_id,
                "status": "in_progress",
                "revision": next_state.revision,
            }, indent=2))
            return 0
        print_success(f"Task '{target_task_id}' -> in_progress (s{next_state.revision})")
        return 0

    elif action == "done":
        if not target_task_id:
            in_prog = [t for t in current_state.tasks if t.status == TaskStatus.IN_PROGRESS]
            if len(in_prog) == 0:
                print("RAPID1306 No task is currently in_progress. Specify task ID.", file=sys.stderr)
                sys.exit(1)
            if len(in_prog) > 1:
                print("RAPID1306 Multiple tasks are in_progress. Specify task ID explicitly.", file=sys.stderr)
                sys.exit(1)
            target_task_id = in_prog[0].id

        def design_failed(error, log_path=None):
            if getattr(args, "json", False):
                print(json.dumps({
                    "run_id": run_id, "task_id": target_task_id, "ok": False,
                    "status": next((t.status.value for t in current_state.tasks if t.id == target_task_id), None),
                    "revision": current_state.revision, "code": error.code, "error": str(error),
                    "violations": [v.to_dict() for v in error.violations],
                    **({"log_path": str(log_path)} if log_path else {}),
                }, indent=2, ensure_ascii=False))
            else:
                print(f"{error.code} {target_task_id}: {error}", file=sys.stderr)
                for violation in error.violations:
                    print(violation.to_line(), file=sys.stderr)
                if log_path:
                    print(f"Log: {log_path}", file=sys.stderr)
            sys.exit(1)

        try:
            contract = registry.get_contract(run_id)
        except ExecutionError as exc:
            print(f"{exc.code} {exc}", file=sys.stderr)
            sys.exit(1)

        # Run check unless --no-check. A research spike has no tests to run (often no code yet): closing a task
        # there is the same as with --no-check, and any `rapid check` evidence of the task counts as it always does.
        no_check = getattr(args, "no_check", False)
        research_note = None
        # Bugfix (H-67): closing the fix task needs the suite green on the current tree AND the reproduction test
        # failing on the baseline tree; --no-check does not skip either.
        fixing = False
        if session.mode == "bugfix":
            from rapid_os.orchestration.reproduction import fix_task_id

            fixing = target_task_id == fix_task_id(contract.tasks)
            if fixing and no_check:
                print(
                    tr((
                        "Note: '{target_task_id}' is the bugfix's fix task: the tests run even if you pass "
                        "--no-check."
                    )).format(target_task_id=target_task_id),
                    file=sys.stderr,
                )
                no_check = False
        accept_repro = getattr(args, "accept_reproduction", False)
        if accept_repro:
            # Only the person, in their own terminal, for the fix task of a bugfix: refused before running anything.
            from rapid_os.orchestration.lifecycle import reproduction_acceptance_refusal

            if not fixing:
                print(
                    tr("RAPID1439 --accept-reproduction only applies to the fix task of a bugfix run."),
                    file=sys.stderr,
                )
                sys.exit(1)
            if not str(reason or "").strip():
                print(tr("RAPID1439 '--accept-reproduction' needs a reason: --reason \"<reason>\"."), file=sys.stderr)
                sys.exit(1)
            refusal = reproduction_acceptance_refusal()
            if refusal:
                print(refusal, file=sys.stderr)
                sys.exit(1)
        design_only = no_check and bool(contract.design_test_ids)
        if design_only:
            print(tr("Design tests are mandatory for {task_id} even with --no-check.").format(
                task_id=target_task_id), file=sys.stderr)
            no_check = False
        if not no_check and session.mode in MODES_WITHOUT_TESTS:
            no_check = True
            has_check_evidence = any(
                record.producer == "rapid:check" and target_task_id in record.task_ids
                for record in evidence_reg.list(run_id)
            )
            research_note = (
                tr("Note: in research 'task done' does not run test_command; the task '{target_task_id}' is closed ").format(target_task_id=target_task_id)
                + (tr("with the 'rapid check' evidence it already has.") if has_check_evidence else tr("as with --no-check (UNVERIFIED)."))
            )
        task_cwd = None
        task_evidence = None
        if not no_check or contract.design_rules:
            try:
                task_cwd = _run_workspace_cwd()
            except ValueError as exc:
                print(str(exc), file=sys.stderr)
                sys.exit(1)
        if not no_check:
            config = load_project_config(CONFIG_FILE)
            test_cmd = config.get("test_command")
            if not test_cmd or not isinstance(test_cmd, (list, tuple)):
                print(
                    tr("RAPID1301 No test_command configured in .rapid-os/config.json to verify the task. {fix}").format(
                        fix=tr(TEST_COMMAND_FIX)
                    ),
                    file=sys.stderr,
                )
                sys.exit(1)

            timeout = float(config.get("check_timeout_s", 600))
            try:
                res = run_check(
                    CURRENT_DIR,
                    PROJECT_RAPID_DIR,
                    run_id,
                    test_cmd,
                    task_ids=[target_task_id],
                    kind=EvidenceKind.TEST_RESULT.value,
                    test_command=test_cmd,
                    timeout=timeout,
                    cwd=task_cwd,
                    task_verification="design" if design_only else "full",
                )
            except TaskDesignError as exc:
                design_failed(exc)
            if res.exit_code != 0:
                if contract.design_test_ids:
                    diagnostics = [line.partition("RAPID1420 ")[2] for line in res.output.splitlines()
                                   if "RAPID1420 " in line]
                    if diagnostics:
                        design_failed(TaskDesignError("\n".join(diagnostics)), res.log_path)
                print(f"Verification tests failed for task '{target_task_id}' (exit {res.exit_code}). Log: {res.log_path}", file=sys.stderr)
                sys.exit(res.exit_code)
            task_evidence = res.evidence
            if fixing:
                from rapid_os.orchestration.reproduction import (
                    baseline_failed_count,
                    check_reproduction,
                    reproduction_evidence_input,
                )

                outcome = check_reproduction(
                    PROJECT_RAPID_DIR, run_id, session, test_cmd, cwd=Path(task_cwd), timeout=timeout,
                    baseline_failed=baseline_failed_count(evidence_reg.list(run_id)),
                )
                if outcome.status == "inconclusive" and accept_repro:
                    from rapid_os.orchestration.lifecycle import accept_reproduction

                    refused = accept_reproduction(
                        CURRENT_DIR, PROJECT_RAPID_DIR, run_id, target_task_id, evidence_reg, outcome.message,
                        reason or "",
                    )
                    if refused:
                        print(refused, file=sys.stderr)
                        sys.exit(1)
                    print(tr("Reproduction accepted without checking; {target_task_id} is closed.").format(target_task_id=target_task_id))
                elif outcome.status == "holds":
                    evidence_reg.add(
                        run_id,
                        reproduction_evidence_input(
                            run_id, target_task_id, registry.get_state(run_id).revision, outcome, CURRENT_DIR
                        ),
                        base_dir=CURRENT_DIR,
                    )
                    print(outcome.message)
                elif outcome.status == "unavailable":
                    print(f"WARNING {outcome.message}", file=sys.stderr)
                else:
                    print(outcome.message, file=sys.stderr)
                    if outcome.status == "inconclusive":
                        print(
                            tr((
                                "If the person reviews the log and accepts the reproduction without checking, they "
                                "decide it in their terminal: rapid task done {target_task_id} --accept-reproduction "
                                "--reason \"<reason>\""
                            )).format(target_task_id=target_task_id),
                            file=sys.stderr,
                        )
                    elif accept_repro:
                        print(tr("--accept-reproduction only applies when the check is inconclusive."), file=sys.stderr)
                    sys.exit(1)
        try:
            next_state = registry.transition_task(
                run_id,
                target_task_id,
                TaskStatus.DONE,
                reason=reason or f"Completed task {target_task_id}",
                design_workspace=task_cwd,
                task_evidence=task_evidence,
            )
        except TaskDesignError as exc:
            design_failed(exc)
        except Exception as exc:
            print(f"RAPID1306 Error transitioning task: {exc}", file=sys.stderr)
            sys.exit(1)

        if research_note:
            print(research_note, file=sys.stderr)
        elif no_check:
            print(
                f"Warning: task '{target_task_id}' marked done with --no-check; "
                "assertion remains UNVERIFIED and 'rapid next' will require verification.",
                file=sys.stderr,
            )

        if getattr(args, "json", False):
            print(json.dumps({
                "run_id": run_id,
                "task_id": target_task_id,
                "status": "done",
                "revision": next_state.revision,
            }, indent=2))
            return 0
        print_success(f"Task '{target_task_id}' -> done (s{next_state.revision})")
        return 0

    elif action == "skip":
        if not target_task_id:
            print("RAPID1306 Task ID is required to skip a task.", file=sys.stderr)
            sys.exit(1)
        if not reason:
            print("RAPID1306 Reason is required (--reason) to skip a task.", file=sys.stderr)
            sys.exit(1)

        try:
            next_state = registry.transition_task(
                run_id,
                target_task_id,
                TaskStatus.SKIPPED,
                reason=reason,
            )
        except Exception as exc:
            print(f"RAPID1306 Error transitioning task: {exc}", file=sys.stderr)
            sys.exit(1)

        if getattr(args, "json", False):
            print(json.dumps({
                "run_id": run_id,
                "task_id": target_task_id,
                "status": "skipped",
                "reason": reason,
                "revision": next_state.revision,
            }, indent=2))
            return 0
        print_success(f"Task '{target_task_id}' -> skipped (s{next_state.revision})")
        return 0

    print("RAPID1306 Unknown task action.", file=sys.stderr)
    sys.exit(1)


def _run_workspace_cwd():
    """Directory where run commands execute (the run's worktree, else the project root)."""
    from rapid_os.orchestration.workspace import resolve_workspace_cwd

    return resolve_workspace_cwd(CURRENT_DIR, PROJECT_RAPID_DIR)


def attach_command(args):
    """Execute rapid attach command."""
    from rapid_os.orchestration.lifecycle import execute_attach

    code, msg = execute_attach(
        CURRENT_DIR, PROJECT_RAPID_DIR, args.path, args.label, task_id=getattr(args, "task", None)
    )
    if code != 0:
        print(msg, file=sys.stderr)
        sys.exit(code)
    print_success(msg)
    return 0


def _print_unconfirmed_docs(action):
    """One line for the person: what is still an assumption and the command that changes it."""
    if action.unconfirmed_docs:
        documents = ", ".join(f"{doc['id']} ({doc['file']})" for doc in action.unconfirmed_docs)
        print(tr("Unconfirmed drafts: {documents}. To confirm one: rapid setup doc <id> --confirm").format(documents=documents))


def _refuse_foreign_worktree() -> None:
    """RAPID1450: `rapid start` and `rapid next` run from the person's checkout or the run's worktree."""
    from rapid_os.orchestration.workspace import foreign_worktree_message

    message = foreign_worktree_message(CURRENT_DIR)
    if message:
        print(message, file=sys.stderr)
        sys.exit(1)


def start_command(args):
    """Execute rapid start command."""
    from rapid_os.orchestration.lifecycle import execute_start

    _refuse_foreign_worktree()
    mode = getattr(args, "mode", None)
    resume = getattr(args, "resume", False)
    if not mode and not resume:
        print("RAPID1306 Mode is required when starting a run (e.g. 'rapid start feature'). Use --resume to continue an existing session.", file=sys.stderr)
        sys.exit(1)

    exploring = _active_exploration() if not resume else None
    if exploring is not None:
        print(
            f"RAPID1460 Exploration session {exploring.id} is active: a run cannot start while it explores. End it "
            "with `rapid explore end --outcome validated|refuted|open` (its code stays in "
            f"{exploring.branch or 'the checkout'}), then start the run.",
            file=sys.stderr,
        )
        sys.exit(1)
    if not resume and _current_archetype() == "prototype":
        from rapid_os.domain.explore import ARCHETYPE_MISMATCH_CODE

        print(
            f"{ARCHETYPE_MISMATCH_CODE} This project is a prototype: it has no governed runs. Explore with "
            '`rapid explore start "<hypothesis>"` (or /rapid-explore) and record with `rapid note`. To use runs, '
            "the person graduates it to mvp in their terminal: rapid prototype graduate.",
            file=sys.stderr,
        )
        sys.exit(1)

    objective = getattr(args, "objective", None)
    spec_id = getattr(args, "spec", None)
    spec_file = getattr(args, "spec_file", None)
    harness = getattr(args, "harness", None)

    from_exploration = getattr(args, "from_exploration", None)
    exploration = None
    if from_exploration:
        if resume:
            print("RAPID1413 --from-exploration goes with a new run (rapid start <mode>), not with --resume.",
                  file=sys.stderr)
            sys.exit(1)
        from rapid_os.domain.explore import ExploreError
        from rapid_os.domain.journal import JournalError
        from rapid_os.orchestration.explore import exploration_context

        try:
            exploration = exploration_context(CURRENT_DIR, PROJECT_RAPID_DIR, from_exploration)
        except (ExploreError, JournalError) as exc:
            print(f"{exc.code} {exc}", file=sys.stderr)
            sys.exit(1)
        if _current_archetype() == "corporate":
            refusal = _unsealed_exploration_refusal(str(exploration["id"]))
            if refusal:
                print(refusal, file=sys.stderr)
                sys.exit(1)

    if not resume:
        # Before the baseline: a test command that does not exist would only show up as "command not found" later.
        missing_test_command = _missing_test_command_message()
        if missing_test_command:
            print(f"WARNING {missing_test_command}", file=sys.stderr)

    code, res = execute_start(
        CURRENT_DIR,
        PROJECT_RAPID_DIR,
        mode,
        objective=objective,
        spec_id=spec_id,
        spec_file=spec_file,
        harness=harness,
        resume=resume,
        config_file=CONFIG_FILE,
        templates_dir=TEMPLATES_DIR,
        worktree=getattr(args, "worktree", False),
    )
    if code != 0:
        print(res, file=sys.stderr)
        sys.exit(code)

    if exploration is not None:
        from dataclasses import replace as dc_replace

        from rapid_os.orchestration.actions import ActionKind

        if res.kind == ActionKind.AUTHOR_SPEC:
            res = dc_replace(res, exploration=exploration)
        elif res.run_id:
            try:
                _link_run_to_exploration(CURRENT_DIR, PROJECT_RAPID_DIR, res.run_id, exploration["id"])
                res = dc_replace(res, notes=(*res.notes, tr("The run {run_id} starts from the exploration {id} (decision note in JOURNAL.md).").format(run_id=res.run_id, id=exploration['id'])))
            except ValueError as exc:  # a broken journal does not undo the run
                print(f"WARNING the run was not linked to {exploration['id']} in the journal: {exc}", file=sys.stderr)

    if getattr(args, "json", False):
        print(json.dumps(res.to_dict(), indent=2))
        return 0

    cmd_str = f" -> {' '.join(res.command)}" if res.command else ""
    print(f"Next: {res.kind.value}{cmd_str}")
    if res.exploration:
        print(tr("Exploration {id} ({outcome}): {hypothesis}").format(id=res.exploration['id'], outcome=res.exploration['outcome'], hypothesis=res.exploration['hypothesis']))
        print(f"  {res.exploration['guidance']}")
    for note in res.notes:
        print(tr("Note: {note}").format(note=note))
    _print_unconfirmed_docs(res)
    return 0


def _unsealed_exploration_refusal(session_id):
    """Why a corporate run cannot start from this exploration (RAPID1466, RAPID1465, RAPID1453), or None."""
    from rapid_os.domain.journal import JournalError
    from rapid_os.domain.journal_seal import UNSEALED_CODE
    from rapid_os.domain.signing import SIGNING_SETUP_CODE
    from rapid_os.orchestration.journal_seal import check_seals

    try:
        check = check_seals(PROJECT_RAPID_DIR)
    except JournalError as exc:
        return f"{exc.code} {exc}"
    if check.sealed(session_id):
        return None
    if check.unverified:
        return (f"{SIGNING_SETUP_CODE} The seals of the journal cannot be verified here: ssh-keygen (OpenSSH) is not "
                "on the PATH. Install the OpenSSH client and repeat.")
    return (
        f"{UNSEALED_CODE} Exploration {session_id} is not sealed. In a corporate project a run starts from an "
        "exploration only once the person vouched for its notes: review JOURNAL.md and run `rapid note seal` in "
        "your own terminal, then repeat."
    )


def _link_run_to_exploration(project_root, rapid_dir, run_id: str, session_id: str):
    """A `decision` note: the run starts from that exploration. The session is closed, so the note is the project's."""
    from rapid_os.orchestration.journal import add_note

    return add_note(project_root, rapid_dir, kind="decision",
                    text=f"The run {run_id} starts from the exploration {session_id}: its code comes in through the run's gates.")


def _load_setup_inputs():
    """Catalog, doc banks and stack questions; a broken sidecar is reported as RAPID1401."""
    from rapid_os.domain.catalog import load_catalog, load_setup_doc_banks, load_stack_questions

    try:
        return (
            load_catalog(TEMPLATES_DIR),
            load_setup_doc_banks(TEMPLATES_DIR),
            load_stack_questions(TEMPLATES_DIR),
        )
    except CatalogError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)


def _format_setup_action(action) -> list[str]:
    data = action.to_dict()
    kind = data["kind"]
    lines = [f"Setup next: {kind}"]
    if kind == "choose_stack":
        if data.get("component"):
            lines.append(f"Component: {data['component']}")
        facts = ", ".join(f"{f['category']}={f['value']}" for f in data["facts"]) or "none detected"
        top = ", ".join(f"{o['id']} ({o['score']})" for o in data["options"][:4])
        lines += [f"Detected: {facts}", f"Options: {top}", f"Recommended: {data['recommended'] or 'none'}"]
    elif kind == "choose_topology":
        lines += [
            f"Stack: {data['stack']}",
            f"Options: {', '.join(o['id'] for o in data['options'])}",
            f"Recommended: {data['recommended'] or 'none'}",
        ]
    elif kind in ("choose_archetype", "choose_agents"):
        lines.append(f"Options: {', '.join(o['id'] for o in data['options'])}")
    elif kind in ("choose_ai", "choose_desktop"):
        lines += [data["question"], f"Options: {', '.join(o['id'] for o in data['options'])}", f"Command: {' '.join(data['command'])}"]
    elif kind == "choose_services":
        suggested = ", ".join(data["suggested_services"]) or "none"
        engines = ", ".join(f"{e['role']}:{e['id']}" for e in data["catalog"])
        lines += [
            f"Roles: {', '.join(data['roles'])}",
            f"Engines: {engines}",
            f"Suggested by the stack (a minimum, not a decision): {suggested}",
            data["instruction"],
            f"Command: {' '.join(data['command'])}",
        ]
    elif kind == "choose_data_access":
        lines += [
            f"Component: {data['component']} ({data['engine']}, {data['model']})",
            f"Options: {', '.join(o['id'] for o in data['options'])}",
            f"Recommended: {data['recommended']}",
            data["instruction"],
            f"Command: {' '.join(data['command'])}",
        ]
    elif kind == "set_test_command":
        proposed = display_command(data["recommended"]) if data["recommended"] else "none detected"
        lines.append(f"Suggested test command: {proposed}")
    elif kind == "resolve_doc":
        if data.get("legacy_source"):
            lines.append(
                f"Legacy source: {data['legacy_source']} (import with: rapid setup doc {data['doc']} --from-legacy)"
            )
        lines += [
            f"Document: {data['doc']} -> {data['target']}",
            f"Choices: {', '.join(data['choices'])} (max {data['max_chars']} chars)",
            f"Command: {' '.join(data['command'])}",
        ]
    elif kind == "review_drafts":
        lines += [f"Draft: {d['doc']} -> {d['file']} ({d['title']})" for d in data["drafts"]]
        lines += [
            f"If confirmed: {data['consequences']['confirm']}",
            f"If kept as a draft: {data['consequences']['keep_draft']}",
            f"Confirm one: {' '.join(data['commands']['confirm'])}",
            f"When done: {' '.join(data['commands']['done'])}",
        ]
    elif data.get("unconfirmed_docs"):
        lines.append(f"Unconfirmed drafts: {', '.join(data['unconfirmed_docs'])}")
    design = data.get("design_catalog")
    if design:
        lines += [f"Design level {level['id']}: {level['summary']}" for level in design["levels"]]
        lines.append(f"Optional design rules: {', '.join(design['options'])}. "
                     f"Rules with a test field require pytest. See {' '.join(design['examples'])}. "
                     f"Preview project rules with {' '.join(design['suggest'])}. "
                     f"To cover new files, see {' '.join(design['layer_example'])}. "
                     f"In your terminal: {' '.join(design['person_command'])}")
    research = data.get("research_tools")
    if research:
        lines += [
            f"Research tools (optional): {', '.join(o['id'] for o in research['options'])}",
            f"Command: {' '.join(research['command'])}",
        ]
    return lines


LOCAL_SERVICES_FILES = ("compose.yaml", ".env.example")
LOCAL_SERVICES_NOTE = N_("Local services added by Rapid OS: review them before starting them")
LOCAL_SERVICES_PLANNED_NOTE = N_("Rapid OS will write it at `setup finish` (services @now)")

SETUP_SUBCOMMANDS = "next, show, set, stack, doc, review, research, story, finish, ci, standards"


def _read_setup_input(source):
    """Text from `--file -` (stdin) or from a file path. RAPID1413 when it cannot be read."""
    from rapid_os.orchestration.setup_apply import SetupApplyError

    if not source:
        raise SetupApplyError("RAPID1413", "Missing --file (use '-' to read the text from stdin).")
    try:
        if source == "-":
            return read_stdin_text()
        path = Path(source)
        if not path.is_file():
            raise SetupApplyError("RAPID1413", f"'{source}' is not a file.")
        return decode_utf8_input(path.read_bytes(), f"'{source}'")
    except InputEncodingError as exc:
        raise SetupApplyError(INPUT_ENCODING_CODE, str(exc).removeprefix(f"{INPUT_ENCODING_CODE} ")) from exc
    except OSError as exc:
        raise SetupApplyError("RAPID1413", f"Cannot read the text from '{source}': {exc}") from exc


def _setup_doc_mode(args):
    """The one thing `rapid setup doc` was asked to do, or RAPID1413."""
    from rapid_os.orchestration.setup_apply import SetupApplyError

    flags = [
        name
        for name in ("skip", "confirm", "reopen", "from_legacy")
        if getattr(args, name, False)
    ]
    writes = bool(getattr(args, "source", None) or getattr(args, "file", None))
    if len(flags) + (1 if writes else 0) != 1:
        raise SetupApplyError(
            "RAPID1413",
            "Choose exactly one of: --source <provided|drafted> --file <path|->, --skip, --confirm, "
            "--reopen or --from-legacy.",
        )
    if flags:
        return flags[0]
    if not (getattr(args, "source", None) and getattr(args, "file", None)):
        raise SetupApplyError("RAPID1413", "Writing a document needs both --source and --file.")
    return "write"


def _refuse_archetype_change_on_init(archetype: str) -> None:
    """`rapid init` over a project with a setup.json follows the same rules as `rapid setup set archetype`."""
    from rapid_os.adapters.setup_store import read_setup_file
    from rapid_os.orchestration.lifecycle import human_terminal_refusal

    previous, _error = read_setup_file(PROJECT_RAPID_DIR)
    if previous is None or previous.archetype in (None, archetype):
        return
    if previous.archetype == "prototype" and _prototype_was_explored():
        print_error(
            "RAPID1461 This prototype was already explored: it leaves the archetype only by graduating. "
            "The person runs rapid prototype graduate in their terminal."
        )
    if _enters_prototype(previous, "archetype", archetype):
        refusal = human_terminal_refusal(
            dict(os.environ), None, sys.stdin.isatty(),
            "Turning a governed project into a prototype (it drops the human approvals)",
            "Only the person decides it, in their own terminal.",
        )
        if refusal:
            print_error(refusal)


def _enters_prototype(state, key, value) -> bool:
    """`setup set archetype prototype` on a project already governed (mvp or corporate, onboarding done once)."""
    from rapid_os.orchestration import setup_apply as apply

    return (
        key == "archetype"
        and (value or "").strip().lower() == "prototype"
        and state.archetype not in (None, "prototype")
        and apply.project_has_standards(PROJECT_RAPID_DIR, CONFIG_FILE)
    )


def _prototype_was_explored() -> bool:
    """Any exploration session, open or closed, even one that cannot be read."""
    from rapid_os.orchestration.explore import sessions_dir

    folder = sessions_dir(PROJECT_RAPID_DIR)
    return folder.is_dir() and any(folder.glob("E*.json"))


def _setup_write(args, action_name, state, catalog, doc_banks):
    """Run one writing subcommand. Returns `(new_state, summary, notes, touched_docs)`."""
    from rapid_os.adapters.setup_store import write_setup
    from rapid_os.domain.project_docs import LOST_CHARACTERS_MESSAGE, has_lost_characters
    from rapid_os.orchestration import setup_apply as apply

    if action_name == "set":
        key = getattr(args, "key", None)
        refresh = getattr(args, "refresh", False)
        if refresh and key != "archetype":
            raise apply.SetupApplyError("RAPID1413", "--refresh only goes with 'rapid setup set archetype <id>'.")
        value = getattr(args, "value", None)
        shown = value.strip() if value else value
        recommended = getattr(args, "recommended", False)
        if recommended and key == "data-access" and not value:
            from rapid_os.domain.data_access import recommended_id

            value = shown = recommended_id(state, catalog, getattr(args, "component", None) or "backend")
            if value is None:
                raise apply.SetupApplyError(
                    "RAPID1413",
                    tr((
                        "There is no data access option to recommend: the component needs a stack with 'data_access' "
                        "and a decided database service."
                    )),
                )
        elif recommended:
            if key != "test-command" or value:
                raise apply.SetupApplyError(
                    "RAPID1413",
                    "--recommended only goes with 'rapid setup set test-command' or 'set data-access' and takes no value.",
                )
            from rapid_os.orchestration.setup_conductor import combine_test_commands

            items = _catalog_test_command_items(state, catalog)
            if not items:
                raise apply.SetupApplyError(
                    "RAPID1413",
                    "The catalog has no test command for the stacks decided so far; use "
                    "'rapid setup set test-command <cmd>'.",
                )
            command = combine_test_commands([item["command"] for item in items],
                                            [item.get("dir", "") for item in items])
            value, shown = shlex.join(command), display_command(command)
        if key == "design-rules":
            from rapid_os.domain.design_rules import parse_rules, supports_rule
            from rapid_os.orchestration.lifecycle import human_terminal_refusal

            try:
                document = json.loads(_read_setup_input(value))
                rules = parse_rules(document["design_rules"] if isinstance(document, dict)
                                    and set(document) == {"design_rules"} else document)
                backend = state.stacks.get("backend")
                if rules and (not backend or any(not supports_rule(backend.id, rule) for rule in rules)):
                    raise ValueError("Select a compatible backend and design rule language. Named patterns require python-fastapi.")
                config = load_project_config(CONFIG_FILE, strict=True)
            except ValueError as exc:
                raise apply.SetupApplyError("RAPID1413", f"Invalid design_rules: {exc}") from exc
            refusal = human_terminal_refusal(
                dict(os.environ), None, sys.stdin.isatty(), "Changing project design rules",
                "The person selects the mandatory rules in their own terminal.",
            )
            if refusal:
                raise apply.SetupApplyError("RAPID1310", refusal.partition(" ")[2])
            config["design_rules"] = [r.to_dict() for r in rules]
            save_project_config(config, PROJECT_RAPID_DIR, CONFIG_FILE)
            return state, f"Saved {len(rules)} design rule(s) for future runs.", (), False
        if key == "architecture-style" or _enters_prototype(state, key, value):
            from rapid_os.orchestration.lifecycle import human_terminal_refusal

            refusal = human_terminal_refusal(
                dict(os.environ), None, sys.stdin.isatty(),
                "Changing the architecture style" if key == "architecture-style"
                else "Turning a governed project into a prototype (it drops the human approvals)",
                "The person decides how the code is organized, in their own terminal." if key == "architecture-style"
                else "Only the person decides it, in their own terminal.",
            )
            if refusal:
                raise apply.SetupApplyError("RAPID1310", refusal.partition(" ")[2])
        new_state, notes = apply.set_decision(
            state,
            key,
            value,
            catalog,
            DEFAULT_AGENT_REGISTRY.ids(),
            component=getattr(args, "component", None),
            decided_by=getattr(args, "decided_by", None) or "person",
            explored=key == "archetype" and _prototype_was_explored(),
        )
        write_setup(PROJECT_RAPID_DIR, new_state)
        summary = f"Setup: {key} = {shown}"
        if key == "architecture-style":
            written = apply.rewrite_architecture(PROJECT_RAPID_DIR, TEMPLATES_DIR, new_state)
            if written:
                summary += tr(" (architecture.md and architecture.json rewritten; previous copies as .bak)")
            from rapid_os.domain.journal import JournalError
            from rapid_os.orchestration.journal import add_note

            try:
                add_note(CURRENT_DIR, PROJECT_RAPID_DIR, kind="decision",
                         text=f"The architecture moves to {new_state.architecture_style} (rapid setup set architecture-style).")
            except JournalError as exc:
                print(f"WARNING {exc.code} the decision was not added to the journal: {exc}", file=sys.stderr)
            if new_state.architecture_style == "modular":
                notes = (*notes, tr((
                    "Next step: a `rapid start refactor` run (or /rapid-refactor) with the spec \"move to a modular "
                    "monolith\"; its gate.architecture checks the new rule."
                )))
        if getattr(args, "decided_by", None) == "agent":
            summary += tr(" (decided by the agent: the person delegated)")
        if refresh:
            for warning in apply.refresh_archetype_files(
                CURRENT_DIR, PROJECT_RAPID_DIR, CONFIG_FILE, TEMPLATES_DIR, new_state
            ):
                print(f"WARNING {warning}", file=sys.stderr)
            summary += tr(" (security.md and coding-rules.md regenerated; previous copies as .bak)")
        return new_state, summary, notes, False

    if action_name == "stack":
        if not getattr(args, "custom", False):
            raise apply.SetupApplyError(
                "RAPID1413", "Use 'rapid setup stack --custom --file -' (a catalog stack: 'rapid setup set stack <id>')."
            )
        text = _read_setup_input(getattr(args, "file", None))
        new_state = apply.write_custom_stack(PROJECT_RAPID_DIR, state, catalog, text)
        write_setup(PROJECT_RAPID_DIR, new_state)
        return new_state, "Setup: stack = custom (.rapid-os/standards/tech-stack.md)", (), False

    if action_name == "review":
        if not getattr(args, "done", False):
            raise apply.SetupApplyError(
                "RAPID1413", "Use 'rapid setup review --done' once you went through the drafts."
            )
        if not apply.has_unconfirmed_drafts(state):
            # Everything was confirmed (or there was never a draft): succeed, change nothing.
            return state, tr(apply.REVIEW_NOTHING_LEFT), (), False
        new_state = apply.mark_drafts_reviewed(state)
        write_setup(PROJECT_RAPID_DIR, new_state)
        return new_state, "Setup: drafts reviewed (what was not confirmed stays a draft)", (), False

    if action_name == "research":
        option_id = getattr(args, "option_id", None) or ""
        subject = getattr(args, "subject", None) or "stack"
        new_state = apply.record_research(
            state,
            catalog,
            subject=subject,
            option_id=option_id,
            source=getattr(args, "source", None) or "",
            checked=getattr(args, "date", None) or "",
            result=getattr(args, "result", None) or "",
            note=getattr(args, "note", None) or "",
            component=getattr(args, "component", None) or "",
        )
        write_setup(PROJECT_RAPID_DIR, new_state)
        if new_state.finished and apply.refresh_research_section(PROJECT_RAPID_DIR, new_state, catalog):
            print(tr("Updated: .rapid-os/standards/tech-stack.md (## Verification; previous copy in .rapid-os/backups/)"))
        record = apply.research_for(new_state, subject, option_id, getattr(args, "component", None) or "")
        summary = f"Setup: research {subject} {option_id} = {record.result} ({record.checked}, {record.source})"
        notes = ()
        if record.result == "differs":
            notes = (
                f"'{option_id}' differs from the catalog: {record.note} Tell the person; the recommendation "
                "and the decisions do not change on their own.",
            )
        return new_state, summary, notes, False

    if action_name == "doc":
        doc_id = getattr(args, "doc_id", None)
        bank = doc_banks.get(doc_id)
        if bank is None:
            raise apply.SetupApplyError(
                "RAPID1413", f"Unknown document '{doc_id}'. Use one of: {', '.join(doc_banks)}."
            )
        mode = _setup_doc_mode(args)
        replace_existing = getattr(args, "replace", False)
        if replace_existing and mode not in ("write", "from_legacy"):
            raise apply.SetupApplyError("RAPID1413", "--replace only goes with writing a document or --from-legacy.")
        if mode == "write":
            text = _read_setup_input(args.file)
            if args.source == "provided" and has_lost_characters(text):
                # What a person pastes is stored as is; they are only told.
                print(f"WARNING RAPID1415 {tr(LOST_CHARACTERS_MESSAGE)}.", file=sys.stderr)
            new_state = apply.write_doc(
                CURRENT_DIR, state, bank, source=args.source, text=text, replace_existing=replace_existing
            )
            summary = f"Setup: {bank.file} written ({args.source})"
        elif mode == "from_legacy":
            new_state = apply.import_legacy_business(
                CURRENT_DIR, PROJECT_RAPID_DIR, state, bank, replace_existing=replace_existing
            )
            summary = f"Setup: {bank.file} imported from .rapid-os/standards/business.md"
        elif mode == "confirm":
            new_state = apply.confirm_doc(CURRENT_DIR, state, bank)
            summary = f"Setup: {bank.file} confirmed"
        elif mode == "skip":
            new_state = apply.skip_doc(CURRENT_DIR, state, bank)
            summary = f"Setup: {bank.id} skipped"
        else:
            new_state = apply.reopen_doc(CURRENT_DIR, state, bank)
            summary = f"Setup: {bank.id} reopened"
        write_setup(PROJECT_RAPID_DIR, new_state)
        return new_state, summary, (), True

    raise apply.SetupApplyError("RAPID1413", f"Unknown setup subcommand '{action_name}'.")


def _ensure_git_repository_for_setup(apply):
    """Rapid OS observes a run's changes with git: the onboarding gives the project a repository."""
    git = apply.ensure_git_repository(CURRENT_DIR)
    if git.note:
        print(git.note)
    if git.warning:
        print(f"WARNING {git.warning}", file=sys.stderr)


def arch_command(args):
    """Check imports and any mandatory design rules without running the application."""
    from rapid_os.adapters.architecture_files import collect_sources, config_path
    from rapid_os.adapters.design_rules import design_report
    from rapid_os.domain.architecture import ArchitectureConfigError, check_architecture
    from rapid_os.orchestration.arch_delegate import run_delegate
    from rapid_os.orchestration.architecture_baseline import active_baseline, classify, previous_debt_line
    from rapid_os.orchestration.architecture_rule import RUN_DEMANDS_RULE_MESSAGE, resolve_architecture_rule

    as_json = getattr(args, "json", False)
    new_only = getattr(args, "new_only", False)

    def fail(message):
        if as_json:
            print(json.dumps({"schema_version": 1, "ok": False, "error": message}, indent=2))
        else:
            print(message, file=sys.stderr)
        sys.exit(1)

    # In a run's worktree the rule is read from the main project; the code judged is always the
    # current directory's.
    try:
        rule = resolve_architecture_rule(CURRENT_DIR, PROJECT_RAPID_DIR)
    except ArchitectureConfigError as exc:
        fail(str(exc))
    configs = rule.configs
    if not configs:
        if rule.run_demands_gate:
            # The run needs this gate: with no rule to check, it must not look satisfied.
            fail(tr(RUN_DEMANDS_RULE_MESSAGE))
        warning = (
            tr("There is no {value}: this project has no architecture rule to check.").format(value=config_path(PROJECT_RAPID_DIR).relative_to(CURRENT_DIR).as_posix())
        )
        if as_json:
            print(json.dumps({"schema_version": 1, "ok": True, "warning": warning, "violations": []}, indent=2))
        else:
            print(f"WARNING {warning}")
        return 0

    reports = []
    delegated = []
    for config in configs:
        if config.delegate:
            delegated.append((config, run_delegate(config.delegate, CURRENT_DIR)))
            continue
        reports.append((config, check_architecture(config, collect_sources(CURRENT_DIR, config))))
    violations = [v for _c, r in reports for v in r.violations]
    skipped = [line for _c, r in reports for line in r.skipped]
    warnings = [line for _c, r in reports for line in r.warnings]
    delegate_failed = [(c, d) for c, d in delegated if not d.ok]
    # What the project had when the run started is debt; only `--new-only` lets it through (the gate uses it).
    baseline = active_baseline(CURRENT_DIR, PROJECT_RAPID_DIR)
    new_violations, previous_violations = classify(violations, baseline, CURRENT_DIR)
    # Explicit design rules are obligatory even when their files predate this run.
    design = design_report(CURRENT_DIR, rule.design_rules)
    design.violations.extend(rule.guard_findings)
    new_violations.extend(design.violations)
    violations.extend(design.violations)
    blocking = new_violations if new_only else violations
    ok = not blocking and not delegate_failed
    checked = sum(r.checked_files for _c, r in reports)
    modules = sorted({m for _c, r in reports for m in r.modules})
    if as_json:
        payload = {
            "schema_version": 1,
            "ok": ok,
            "language": configs[0].language,
            "modules": modules,
            "checked_files": checked,
            "violations": [
                {**v.to_dict(), "status": "new" if v in new_violations else "previous"} for v in violations
            ],
            "new_only": new_only,
            "counts": {"new": len(new_violations), "previous": len(previous_violations)},
            "baseline": baseline.run_id if baseline is not None else None,
            "skipped": skipped,
            "warnings": warnings,
        }
        if rule.design_rules:
            payload["design_rules"] = [r.to_dict() for r in rule.design_rules]
        if design.coverage:
            payload["design_coverage"] = design.coverage
        if delegated:
            payload["delegated"] = [
                {"tool": c.delegate, "ok": d.ok, "missing": d.missing, "output": d.output} for c, d in delegated
            ]
        if len(configs) > 1:
            payload["rules"] = [
                {"component": c.component, "language": c.language, "modules_root": c.modules_root} for c in configs
            ]
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        for line in skipped + warnings:
            print(f"WARNING {line}")
        for item in design.coverage:
            print(tr("Design scope {scope} ({kind}) covers {files} Python file(s).").format(**item))
        for violation in blocking:
            print(violation.to_line())
        if new_only and previous_violations:
            for violation in previous_violations:
                print(tr("(previous) {value}").format(value=violation.to_line()))
            print(previous_debt_line(previous_violations, baseline))
        for config, result in delegated:
            if result.output:
                print(result.output, file=sys.stderr if not result.ok else sys.stdout)
            if result.ok:
                print(tr("Architecture OK according to {delegate}.").format(delegate=config.delegate))
        if not blocking and not delegate_failed:
            if checked and new_only and previous_violations:
                print(tr("No new violations: {checked} file(s) in {modules_count} module(s).").format(checked=checked, modules_count=len(modules)))
            elif checked:
                print(tr("Architecture OK: {checked} file(s) in {modules_count} module(s).").format(checked=checked, modules_count=len(modules)))
            elif not delegated:
                roots = ", ".join(c.modules_root for c in configs)
                print(tr("No modules in {roots}/ yet: nothing to check.").format(roots=roots))
        elif blocking:
            print(tr("{blocking_count} architecture violation(s) (rule in .rapid-os/standards/architecture.md).").format(blocking_count=len(blocking)))
    return 0 if ok else 1


def _doc_summary(doc_id, doc):
    """`brief=drafted (draft)`: a drafted document says whether a person confirmed it."""
    if doc["status"] != "drafted":
        return f"{doc_id}={doc['status']}"
    return f"{doc_id}=drafted ({'confirmed' if doc['confirmed'] else 'draft'})"


def _harness_resolution_text(loaded_cfg):
    """How the harness is resolved for this project, so `doctor` explains it instead of guessing."""
    tools = loaded_cfg.get("tools") or []
    chosen = f"Agents chosen in 'tools': {', '.join(tools)}. " if tools else ""
    return (
        f"{chosen}The harness of a command is resolved in this order: --harness, RAPID_HARNESS, the Claude Code "
        "marker (CLAUDE_CODE_CHILD_SESSION), the agent among the parent processes (Claude Code, Codex, OpenCode, Pi), "
        "default_harness, a single entry in 'tools'; with several in 'tools' and nothing else to decide, the first "
        "of 'tools' (RAPID1300); cursor only when 'tools' is empty"
    )


CI_STATUS_TEXT = {
    "current": N_("up to date"),
    "outdated": N_("generated by an earlier version of Rapid OS, not changed by the person"),
    "edited": N_("edited by the person (or not written by Rapid OS)"),
    "missing": "no existe",
}
CI_REGENERATE_COMMAND = "rapid setup ci --regenerate"


def _setup_ci_command(state, project_model, as_json, regenerate):
    """`rapid setup ci`: the state of the security workflows; with --regenerate, write what this version
    generates (H-78). An edited workflow is never overwritten: the new one goes beside it as `.new`."""
    from rapid_os.orchestration import setup_apply as apply

    if regenerate:
        items = apply.regenerate_ci_workflows(CURRENT_DIR, TEMPLATES_DIR, state, project_model)
    else:
        items = apply.ci_workflows_status(CURRENT_DIR, TEMPLATES_DIR, state, project_model)
    if as_json:
        print(json.dumps({"workflows": items}, indent=2))
        return 0
    if not items:
        print(tr("The project has no Rapid OS security workflows (no stack with a CI language)."))
        return 0
    for item in items:
        line = f"{item['file']}: {tr(CI_STATUS_TEXT[item['status']])}"
        action = item.get("action")
        if action == "replaced":
            line += tr(" -> replaced (copy in .rapid-os/backups/)")
        elif action == "written":
            line += tr(" -> written")
        elif action == "new":
            line += (
                tr((
                    " -> not touched; the new one is in {written}: compare them, carry your changes to the new one "
                    "and rename it to the workflow's name"
                )).format(written=item['written'])
            )
        print(line)
    if not regenerate and any(item["status"] != "current" for item in items):
        print(tr((
            "Run '{CI_REGENERATE_COMMAND}' to regenerate them (an edited workflow is not overwritten: the new one is "
            "left next to it as .new)."
        )).format(CI_REGENERATE_COMMAND=CI_REGENERATE_COMMAND))
    return 0


STANDARD_STATUS_TEXT = {
    "current": N_("up to date"),
    "outdated": N_("written by an earlier version of Rapid OS, not changed by the person"),
    "edited": N_("edited by the person"),
    "unmarked": N_("without the Rapid OS mark (a version earlier than 3.2.0rc5, or written by the person)"),
    "unstamped": N_("the same as this version's, it only lacks the Rapid OS mark"),
    "missing": "no existe",
}


def _setup_standards_command(state, as_json, regenerate):
    """`rapid setup standards`: the state of the standards Rapid OS writes from templates; with --regenerate,
    write what this version generates (H-79). An edited or unstamped standard is never overwritten."""
    from rapid_os.orchestration import setup_apply as apply

    warnings: tuple[str, ...] = ()
    if regenerate:
        # Writing the agent files reports each one on stdout: with --json that goes to stderr.
        quiet = contextlib.redirect_stdout(sys.stderr) if as_json else contextlib.nullcontext()
        with quiet:
            items, warnings = apply.regenerate_standards(
                CURRENT_DIR, PROJECT_RAPID_DIR, CONFIG_FILE, TEMPLATES_DIR, state
            )
    else:
        items = apply.standards_status(PROJECT_RAPID_DIR, TEMPLATES_DIR, state)
    for warning in warnings:
        print(f"WARNING: {warning}", file=sys.stderr)
    if as_json:
        print(json.dumps({"standards": items}, indent=2))
        return 0
    if not items:
        print(tr("No standards to regenerate: the stack or the archetype is missing (rapid setup)."))
        return 0
    for item in items:
        line = f"{item['file']}: {tr(STANDARD_STATUS_TEXT[item['status']])}"
        action = item.get("action")
        if action == "replaced":
            line += tr(" -> replaced (copy in .rapid-os/backups/)")
        elif action == "written":
            line += tr(" -> written")
        elif action == "stamped":
            line += tr(" -> mark added (the content does not change)")
        elif action == "new":
            line += (
                tr((
                    " -> not touched; the new one is in {written}: compare them, carry your changes to the new one "
                    "and rename it to the standard's name; after renaming it, run `{STANDARDS_REGENERATE_COMMAND}` "
                    "again to regenerate AGENTS.md/CLAUDE.md"
                )).format(written=item['written'], STANDARDS_REGENERATE_COMMAND=STANDARDS_REGENERATE_COMMAND)
            )
        print(line)
    if regenerate and any(item.get("action") in ("replaced", "written") for item in items):
        print(tr("AGENTS.md / CLAUDE.md regenerated with the new standards."))
    if not regenerate and any(item["status"] != "current" for item in items):
        print(
            tr((
                "Run '{STANDARDS_REGENERATE_COMMAND}' to regenerate them (an edited one, or one without the mark, is "
                "not overwritten: the new one is left next to it as .new)."
            )).format(STANDARDS_REGENERATE_COMMAND=STANDARDS_REGENERATE_COMMAND)
        )
    return 0


def _setup_story_command(args):
    """`rapid setup story <ID> --reopen`: untick one story of the brief, the inverse of what `finish` does."""
    from rapid_os.orchestration import setup_apply as apply

    as_json = getattr(args, "json", False)

    def fail(message):
        if as_json:
            print(json.dumps({"schema_version": 1, "ok": False, "error": message}, indent=2))
        else:
            print(message, file=sys.stderr)
        sys.exit(1)

    if not getattr(args, "reopen", False):
        fail("RAPID1413 Use 'rapid setup story <ID> --reopen' (the only thing this subcommand does).")
    _catalog, doc_banks, _questions = _load_setup_inputs()
    brief = doc_banks.get("brief")
    if brief is None:
        fail("RAPID1413 This project has no product brief to reopen a story in.")
    try:
        result = apply.reopen_story(CURRENT_DIR, PROJECT_RAPID_DIR, CONFIG_FILE, brief, args.story_id)
    except (OSError, apply.SetupApplyError) as exc:
        fail(tr("RAPID1413 I could not reopen {value} in {file} ({exc})").format(value=args.story_id.upper(), file=brief.file, exc=exc))
    shown = result.story_id.upper()
    if result.outcome == "not_found":
        fail(tr("RAPID1413 {value} does not exist in the stories of {file}; nothing changed").format(value=args.story_id.upper(), file=brief.file))
    if result.outcome == "unmanaged":
        fail(tr("RAPID1413 {file} has no rapid-doc frontmatter, so it is left as it is; uncheck {shown} by hand").format(file=brief.file, shown=shown))
    for warning in result.warnings:
        print(f"WARNING {warning}", file=sys.stderr)
    if result.outcome == "marked":
        message = tr("{shown} reopened in {file} (only that line changed)").format(shown=shown, file=brief.file)
    else:
        message = tr("{shown} was already unchecked in {file}; nothing changed").format(shown=shown, file=brief.file)
    if as_json:
        print(json.dumps({"schema_version": 1, "ok": True, "story": shown, "outcome": result.outcome,
                          "file": brief.file}, indent=2))
    else:
        print(message)
    return 0


def setup_command(args):
    """Execute rapid setup. next and show are read-only; set, stack, doc and finish write."""
    from dataclasses import replace as dc_replace

    from rapid_os.adapters.project_docs import legacy_business_source
    from rapid_os.adapters.setup_store import read_setup, write_setup
    from rapid_os.domain.setup import SetupActionKind, SetupStateError
    from rapid_os.orchestration import setup_apply as apply
    from rapid_os.orchestration.setup_conductor import next_setup_action

    action_name = getattr(args, "setup_action", None)
    if action_name == "next" and in_rapid_home():
        print(tr(NOT_A_PROJECT_MESSAGE).format(rapid_dir=PROJECT_RAPID_DIR), file=sys.stderr)
        sys.exit(1)
    if not action_name:
        print(tr("RAPID1413 A setup subcommand is required ({SETUP_SUBCOMMANDS}).").format(SETUP_SUBCOMMANDS=SETUP_SUBCOMMANDS), file=sys.stderr)
        sys.exit(1)

    if action_name == "story":
        return _setup_story_command(args)

    catalog, doc_banks, stack_questions = _load_setup_inputs()
    try:
        project_model = scan_project(CURRENT_DIR).to_model()
        snapshot = read_setup(
            CURRENT_DIR,
            PROJECT_RAPID_DIR,
            CONFIG_FILE,
            TEMPLATES_DIR,
            catalog,
            doc_banks,
            project_model,
        )
    except SetupStateError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)

    as_json = getattr(args, "json", False)
    if action_name == "show":
        state = snapshot.state.to_dict()
        design_rules = load_project_config(CONFIG_FILE).get("design_rules")
        if design_rules:
            state["design_rules"] = design_rules
        if as_json:
            print(json.dumps({"origin": snapshot.origin, "state": state}, indent=2))
            return 0
        stack = ", ".join(
            f"{c}={choice['id']}" + (tr(" (agent)") if choice.get("decided_by") == "agent" else "")
            for c, choice in state["stacks"].items()
        ) or "-"
        docs = ", ".join(_doc_summary(k, v) for k, v in state["docs"].items()) or "-"
        test_command = " ".join(state["test_command"]) if state["test_command"] else "-"
        print(f"Setup state ({snapshot.origin}): finished={str(state['finished']).lower()}")
        print(f"Stack: {stack}  Topology: {state['topology'] or '-'}  Archetype: {state['archetype'] or '-'}")
        print(f"Agents: {', '.join(state['agents']) or '-'}  Test command: {test_command}")
        print(f"Docs: {docs}")
        if design_rules:
            print("design_rules = " + json.dumps(design_rules, ensure_ascii=False))
        return 0

    if action_name == "ci":
        if args.design:
            from rapid_os.orchestration.design_ci import install_design_workflow

            try:
                workflow = install_design_workflow(CURRENT_DIR, TEMPLATES_DIR, args.regenerate)
            except (OSError, ValueError) as exc:
                print(f"RAPID1420 {exc}", file=sys.stderr)
                sys.exit(1)
            if as_json:
                print(json.dumps({"workflows": [workflow]}, indent=2))
            else:
                print(f"{workflow['file']} ({workflow['status']}) -> {workflow['action']} {workflow['written']}")
                print(tr("Review the workflow and set RAPID_OS_COMMIT to a trusted full commit before enabling it."))
            return 0
        return _setup_ci_command(snapshot.state, project_model, as_json, getattr(args, "regenerate", False))
    if action_name == "standards":
        return _setup_standards_command(snapshot.state, as_json, getattr(args, "regenerate", False))

    def next_action(state):
        return next_setup_action(
            state,
            project_model,
            catalog,
            doc_banks,
            stack_questions=stack_questions,
            agent_ids=DEFAULT_AGENT_REGISTRY.ids(),
            proposed_test_command=snapshot.proposed_test_command,
            detected_agent=snapshot.detected_agent,
            legacy_business=legacy_business_source(CURRENT_DIR, PROJECT_RAPID_DIR, doc_banks["business"]),
        )

    added_files: list[dict[str, str]] = []
    unverified: list[dict[str, str]] = []

    def report_added(result):
        """Files Rapid OS wrote on its own (not the agent): the person should look at them."""
        for workflow in result.written:
            if workflow.startswith(CI_WORKFLOW_PREFIX):
                added_files.append({"file": workflow, "note": tr(CI_ADDED_NOTE)})
                print(f"{tr(CI_ADDED_NOTE)}: {workflow}")
        for name in result.written:
            if name in LOCAL_SERVICES_FILES or name.endswith(".yaml") and name.startswith(("compose", "docker-compose")):
                added_files.append({"file": name, "note": tr(LOCAL_SERVICES_NOTE)})
                print(f"{tr(LOCAL_SERVICES_NOTE)}: {name}")

    def install_agent_hooks(final_state):
        """Each chosen agent with hooks (Claude Code, Cursor, Codex) gets them in the project.

        Claude Code gets the hooks but not a copy of the skills: they are installed once for the user
        (`rapid shortcuts install --global`); copying them here too would show every /rapid-* twice."""
        from rapid_os.adapters import agent_hooks
        from rapid_os.adapters.shortcut_installer import ShortcutError

        for harness in agent_hooks.HOOK_HARNESSES:
            if harness not in final_state.agents:
                continue
            try:
                plan = agent_hooks.plan_install(CURRENT_DIR, harness)
                agent_hooks.apply_plan(CURRENT_DIR, plan)
            except ShortcutError as exc:
                print(f"WARNING {exc}", file=sys.stderr)
                continue
            note = tr(HOOKS_ADDED_NOTE) if harness == "claude" else _hooks_added_note(harness)
            added_files.append({"file": plan.path.as_posix(), "note": note})
            print(f"{note}: {plan.path.as_posix()}")

    def write_section():
        """The writing subcommands. Returns `(state, summary)`."""
        if action_name == "finish":
            state = snapshot.state
            apply.ensure_finishable(next_action(state))
            # Every `finish`, not only the first: it is what RAPID1416 tells the person to run
            # when the repository was removed after the onboarding.
            _ensure_git_repository_for_setup(apply)
            # Also every `finish`: it is what RAPID1436 tells the person to run in a project without the rule.
            if apply.update_gitattributes(CURRENT_DIR):
                added_files.append({"file": ".gitattributes", "note": tr(apply.GITATTRIBUTES_NOTE)})
                print(f"{tr(apply.GITATTRIBUTES_NOTE)}: .gitattributes")
            if not state.finished:
                result = apply.apply_setup(
                    CURRENT_DIR,
                    PROJECT_RAPID_DIR,
                    CONFIG_FILE,
                    TEMPLATES_DIR,
                    state,
                    catalog,
                    scan_model=project_model,
                    scanned=True,
                    only_changes=True,
                )
                for warning in result.warnings:
                    print(f"WARNING {warning}", file=sys.stderr)
                report_added(result)
                apply.update_gitignore(CURRENT_DIR, apply.stack_gitignore_entries(state, catalog))
                state = dc_replace(state, finished=True)
                write_setup(PROJECT_RAPID_DIR, state)
                install_agent_hooks(state)
            _sync_installed_extras(state.agents)
            apply.refresh_research_section(PROJECT_RAPID_DIR, state, catalog)
            unverified.extend(apply.unverified_decisions(state))
            if unverified:
                listed = ", ".join(
                    item["id"] + (f" ({item['component']})" if item.get("component") else "") for item in unverified
                )
                print(f"NOTE {tr(apply.UNVERIFIED_NOTE)}: {listed}", file=sys.stderr)
            return state, "Setup finished.", ()
        state, summary, notes, touched_docs = _setup_write(
            args, action_name, snapshot.state, catalog, doc_banks
        )
        for note in notes:
            print(f"NOTE {note}", file=sys.stderr)
        if action_name == "set" and snapshot.state.finished and not state.finished:
            # The onboarding is over: a later decision takes effect now and does not reopen it.
            pending = next_action(state).kind
            # A project finished before the catalog had data access keeps going: another decision does not ask
            # it. Changing the stack or the services does, like any other decision they reopen.
            legacy_project = (
                pending == SetupActionKind.CHOOSE_DATA_ACCESS
                and not snapshot.state.data_access
                and getattr(args, "key", None) not in ("stack", "services")
            )
            if legacy_project or pending in (SetupActionKind.FINISH, SetupActionKind.DONE):
                result = apply.apply_setup(
                    CURRENT_DIR,
                    PROJECT_RAPID_DIR,
                    CONFIG_FILE,
                    TEMPLATES_DIR,
                    state,
                    catalog,
                    scan_model=project_model,
                    scanned=True,
                    only_changes=True,
                    services_changed=getattr(args, "key", None) in ("services", "data-access"),
                )
                for warning in result.warnings:
                    print(f"WARNING {warning}", file=sys.stderr)
                report_added(result)
                apply.update_gitignore(CURRENT_DIR, apply.stack_gitignore_entries(state, catalog))
                state = dc_replace(state, finished=True)
                write_setup(PROJECT_RAPID_DIR, state)
                if getattr(args, "key", None) == "agents":
                    _sync_installed_extras(state.agents)
        if touched_docs and apply.project_has_standards(PROJECT_RAPID_DIR, CONFIG_FILE):
            for warning in apply.regenerate_agent_context(CURRENT_DIR, PROJECT_RAPID_DIR, CONFIG_FILE):
                print(f"WARNING {warning}", file=sys.stderr)
        return state, summary, notes

    def planned_files(action, current_state):
        """During the review of the drafts, the workflow that `finish` is going to write."""
        if action.kind != SetupActionKind.REVIEW_DRAFTS or current_state.stack is None:
            return []
        planned = [
            {"file": path, "note": tr(CI_PLANNED_NOTE)}
            for path, _language in apply.planned_ci_workflows(CURRENT_DIR, current_state.stack_ids, project_model)
        ]
        for name in apply.planned_local_environment(CURRENT_DIR, current_state, catalog, project_model):
            planned.append({"file": name, "note": tr(LOCAL_SERVICES_PLANNED_NOTE)})
        return planned

    summary = None
    notes = ()
    state = snapshot.state
    if action_name != "next":
        # JSON mode keeps stdout for the JSON alone: the agent files report on stderr.
        quiet = contextlib.redirect_stdout(sys.stderr) if as_json else contextlib.nullcontext()
        try:
            with quiet:
                state, summary, notes = write_section()
        except apply.SetupApplyError as exc:
            print("\n".join(exc.lines), file=sys.stderr)
            sys.exit(1)
        except OSError as exc:
            print(f"RAPID1413 Cannot write the setup files: {exc}", file=sys.stderr)
            sys.exit(1)

    action = next_action(state)
    # What only the person can do (the harness cannot): offered once the onboarding is over.
    actions = person_actions(CURRENT_DIR) if action.kind == SetupActionKind.DONE else []
    if as_json:
        payload = action.to_dict()
        if notes:
            payload["notes"] = list(notes)
        if actions:
            payload["person_actions"] = actions
        if added_files:
            payload["added_files"] = added_files
        if unverified:
            payload["unverified"] = unverified
        planned = planned_files(action, state)
        if planned:
            payload["planned_files"] = planned
        print(json.dumps(payload, indent=2))
        return 0
    if summary:
        print(summary)
    print("\n".join(_format_setup_action(action)))
    for line in person_action_lines(actions):
        print(line)
    for item in planned_files(action, state):
        print(f"{item['note']}: {item['file']}")
    return 0


def next_command(args):
    """Execute rapid next command."""
    from rapid_os.orchestration.lifecycle import execute_next

    _refuse_foreign_worktree()
    if PROJECT_RAPID_DIR.is_dir() and _no_active_run() and (
        _current_archetype() == "prototype" or _active_exploration() is not None
    ):
        return _print_explore_next(getattr(args, "json", False))
    code, action = execute_next(
        CURRENT_DIR,
        PROJECT_RAPID_DIR,
        config_file=CONFIG_FILE,
        templates_dir=TEMPLATES_DIR,
    )
    if code != 0:
        sys.exit(code)

    findings = ()
    acceptance: list[str] | None = None
    business_rules: list[str] = []
    commands: list[dict[str, object]] = []
    bugfix: dict[str, object] | None = None
    deploy: dict[str, object] | None = None
    strength_lines: list[str] = []
    strength_payload: dict[str, object] | None = None
    if action.kind.value == "await_human_approval" and action.run_id:
        try:
            contract = RunRegistry(CURRENT_DIR, PROJECT_RAPID_DIR).get_contract(action.run_id)
            revision = SpecRegistry(CURRENT_DIR, PROJECT_RAPID_DIR).get_revision(contract.spec_id, contract.spec_revision)
            acceptance = list(revision.acceptance_criteria)
            business_rules = list(revision.business_rules)
            if action.mode == "hardening":
                findings = revision.findings
            strength_lines, strength_payload = _strength_handover(action.run_id, contract, acceptance)
        except Exception:
            findings, acceptance, business_rules, revision = (), None, [], None
        commands = approval_commands(action.gate_ids or action.awaiting_human)
        if action.mode == "bugfix" and revision is not None and revision.root_cause is not None:
            bugfix = _bugfix_handover(action.run_id, revision.root_cause)
        if action.mode == "deploy" and revision is not None and revision.deploy_plan is not None:
            from rapid_os.orchestration.deploy import deploy_handover

            deploy = deploy_handover(revision.deploy_plan)
    if getattr(args, "json", False):
        payload = action.to_dict()
        if findings:
            payload["action"]["findings"] = [item.to_dict() for item in findings]
        if action.kind.value == "await_human_approval":
            payload["action"]["acceptance"] = acceptance
            if business_rules:
                payload["action"]["business_rules"] = business_rules
            payload["action"]["commands"] = commands
            if strength_payload is not None:
                payload["action"]["test_strength"] = strength_payload
        if bugfix is not None:
            payload["action"]["bugfix"] = bugfix
        if deploy is not None:
            payload["action"]["deploy"] = deploy
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    if action.kind.value == "await_human_approval":
        for gate_id in action.gate_ids or action.awaiting_human:
            print(f"Next: await_human_approval -> rapid approve {gate_id}")
        if acceptance is not None:
            print(tr("Acceptance criteria (acceptance.md of the run's revision):"))
            for criterion in acceptance or [tr("(the spec has no acceptance criteria)")]:
                print(f"  - {criterion}")
        if business_rules:
            print(tr("Business rules:"))
            for rule in business_rules:
                print(f"  - {rule}")
        for line in strength_lines:
            print(line)
        for item in commands:
            label = tr("Approve") if item["id"] == "approve" else tr("Reject")
            print(f"{label}: {item['display']}")
            print(f"  -> {item['consequence']}")
        if findings:
            print(tr("Hardening findings:"))
            for item in findings:
                print(f"  {item.id}: {item.title} | {item.cwe} | {item.cvss_v4_vector} | {item.severity} | {item.standard_ref}")
        if bugfix is not None:
            from rapid_os.orchestration.reproduction import handover_lines

            for line in handover_lines(bugfix):
                print(line)
        if deploy is not None:
            from rapid_os.orchestration.deploy import deploy_handover_lines

            for line in deploy_handover_lines(deploy):
                print(line)
    else:
        cmd_str = f" -> {' '.join(action.command)}" if action.command else ""
        print(f"Next: {action.kind.value}{cmd_str}")
    for note in action.notes:
        print(tr("Note: {note}").format(note=note))
    _print_unconfirmed_docs(action)
    return 0


def _bugfix_handover(run_id: str, cause) -> dict[str, object] | None:
    """The bugfix hand-over of `rapid next` (H-67); None when it cannot be read (the hand-over still goes on)."""
    from rapid_os.orchestration.reproduction import bugfix_handover
    from rapid_os.orchestration.session import load_session

    try:
        evidence = EvidenceRegistry(CURRENT_DIR, PROJECT_RAPID_DIR).list(run_id)
        return bugfix_handover(
            PROJECT_RAPID_DIR, cause, evidence, cwd=Path(_run_workspace_cwd()), session=load_session(PROJECT_RAPID_DIR)
        )
    except Exception:
        return None


REJECT_REASON_PLACEHOLDER = N_("<reason>")


def approval_commands(gate_ids) -> list[dict[str, object]]:
    """What the person can do with each pending human gate, and what follows: approve or reject.

    The agent hands both over; the person decides and runs them in their own terminal."""
    gate_ids = list(gate_ids)
    after_approve = (
        tr("allows `rapid finish`")
        if len(gate_ids) == 1
        else tr("allows `rapid finish` once every pending human gate is approved")
    )
    commands: list[dict[str, object]] = []
    for gate_id in gate_ids:
        commands.append(
            {
                "id": "approve",
                "gate_id": gate_id,
                "command": ["rapid", "approve", gate_id],
                "display": f"rapid approve {gate_id}",
                "consequence": (
                    tr((
                        "Run `rapid approve {gate_id}` in your terminal and answer y: approving {gate_id} "
                        "{after_approve}."
                    )).format(gate_id=gate_id, after_approve=after_approve)
                ),
            }
        )
        commands.append(
            {
                "id": "reject",
                "gate_id": gate_id,
                "command": ["rapid", "approve", gate_id, "--reject", "--reason", tr(REJECT_REASON_PLACEHOLDER)],
                "display": f'rapid approve {gate_id} --reject --reason "{tr(REJECT_REASON_PLACEHOLDER)}"',
                "consequence": (
                    tr((
                        "Rejecting leaves {gate_id} in FAIL for this run; then comes `rapid abort` and a new run "
                        "that addresses the reason."
                    )).format(gate_id=gate_id)
                ),
            }
        )
    return commands


STORY_TAG_PREFIX = "story:"
NO_BASELINE_LINE = N_("No baseline: new project")
HOOKS_ADDED_NOTE = (
    N_((
        "Rapid OS installed the Claude Code hooks (Stop, PreToolUse) in the project; the /rapid-* shortcuts were not "
        "copied here (install them once for your user with `rapid shortcuts install --global --harness claude`)"
    ))
)


def _hooks_added_note(harness):
    from rapid_os.adapters.agent_hooks import TARGETS

    target = TARGETS[harness]
    note = tr("Rapid OS installed the {label} hooks ({events_list}) in the project").format(label=target.label, events_list=', '.join(target.events))
    if harness == "codex":
        note += tr("; Codex runs them once you trust them with /hooks")
    elif harness == "vscode":
        note += tr("; Copilot runs them in a trusted folder")
    elif harness == "pi":
        note += tr("; Pi loads the extension once you trust the project with /trust")
    elif harness == "opencode":
        note += tr("; OpenCode loads the plugin when it opens the project")
    return note


NO_COMMIT_LINE = N_("Rapid OS does not commit: review the changes and commit them yourself")
NO_ISOLATION_LINE = N_("No isolation: the repository has no commits yet")


def _baseline_waived(run_id):
    """True when the run was created without `gate.baseline` (a brand-new project)."""
    try:
        return RunRegistry(CURRENT_DIR, PROJECT_RAPID_DIR).get_contract(run_id).baseline_waived is not None
    except Exception:
        return False


def _run_story_ids(run_id):
    """The brief stories a run's spec cites with the tag `story:<ID>` (SpecRevision has no field)."""
    try:
        contract = RunRegistry(CURRENT_DIR, PROJECT_RAPID_DIR).get_contract(run_id)
        revision = SpecRegistry(CURRENT_DIR, PROJECT_RAPID_DIR).get_revision(
            contract.spec_id, revision=contract.spec_revision
        )
    except Exception:  # a suggestion must never break `rapid finish`
        return []
    return [
        tag[len(STORY_TAG_PREFIX):].strip()
        for tag in revision.tags
        if tag.lower().startswith(STORY_TAG_PREFIX) and tag[len(STORY_TAG_PREFIX):].strip()
    ]


def _story_lines(run_id, verdict, tick=True):
    """Lines about the brief's stories that the finished run covered.

    With a PASS verdict, `rapid finish` ticks the story in the brief (the one line, with a
    backup); `--no-tick`, a PASS with waivers or a brief Rapid OS does not manage leave it to
    the person, who gets a suggestion. Without a pass, the story waits for the run to pass.
    A spec tags a story in lower case: the id is shown the way the brief writes it.
    """
    from rapid_os.adapters.project_docs import load_banks
    from rapid_os.orchestration import setup_apply

    story_ids = _run_story_ids(run_id)
    if not story_ids:
        return []
    brief = load_banks(TEMPLATES_DIR).get("brief")
    brief_file = brief.file if brief is not None else "docs/PRODUCT_BRIEF.md"
    lines = []
    for story_id in story_ids:
        shown = story_id.upper()
        if verdict == "pass" and tick and brief is not None:
            try:
                result = setup_apply.tick_story(CURRENT_DIR, PROJECT_RAPID_DIR, CONFIG_FILE, brief, story_id)
            except (OSError, setup_apply.SetupApplyError) as exc:
                lines.append(tr("I could not check {shown} in {brief_file} ({exc}); check it by hand").format(shown=shown, brief_file=brief_file, exc=exc))
                continue
            for warning in result.warnings:
                print(f"WARNING {warning}", file=sys.stderr)
            if result.outcome == "marked":
                lines.append(tr("{story_id} checked as done in {brief_file}").format(story_id=result.story_id, brief_file=brief_file))
            elif result.outcome == "already_done":
                lines.append(tr("{story_id} was already checked in {brief_file}; nothing changed").format(story_id=result.story_id, brief_file=brief_file))
            elif result.outcome == "not_found":
                lines.append(tr("{shown} does not exist in the stories of {brief_file}; nothing changed").format(shown=shown, brief_file=brief_file))
            else:
                lines.append(
                    tr("{brief_file} has no rapid-doc frontmatter, so it is left as it is; check {shown} by hand").format(brief_file=brief_file, shown=shown)
                )
        elif verdict in ("pass", "pass_with_waivers"):
            lines.append(tr("Check {shown} as done in {brief_file}").format(shown=shown, brief_file=brief_file))
        elif tick:
            lines.append(tr("{shown} will be checked when the run passes").format(shown=shown))
    return lines


def _client_secret_diagnostics() -> list:
    """RAPID1458: an `.env` file git tracks or would not ignore. RAPID1463: an API key a client can read."""
    from rapid_os.adapters.setup_store import read_setup_file
    from rapid_os.domain.client_secrets import CLIENT_SECRET_CODE
    from rapid_os.orchestration.client_secrets import ENV_FILES_CODE, env_file_problems, scan_project

    found = []
    tracked, unignored = env_file_problems(CURRENT_DIR)
    if tracked:
        found.append(Diagnostic(
            WARNING, ENV_FILES_CODE,
            f"git tracks {', '.join(tracked)}: an .env file holds the project's secrets and must not be committed.",
            CURRENT_DIR / tracked[0],
            hint="Add `.env*` to .gitignore (keep `!.env.example`), run `git rm --cached <file>` and rotate the keys "
            "it held: they are in the history.",
        ))
    if unignored:
        found.append(Diagnostic(
            WARNING, ENV_FILES_CODE,
            f"{', '.join(unignored)} is not ignored by git: the next `git add .` would commit its secrets.",
            CURRENT_DIR / unignored[0],
            hint="Add `.env*` and `!.env.example` to .gitignore.",
        ))
    state, _error = read_setup_file(PROJECT_RAPID_DIR) if PROJECT_RAPID_DIR.is_dir() else (None, None)
    stacks = {c: choice.id for c, choice in state.stacks.items()} if state is not None else {}
    secrets = scan_project(CURRENT_DIR, stacks)
    if secrets:
        shown = "; ".join(item.message() for item in secrets[:5])
        more = tr(" (and {value} more)").format(value=len(secrets) - 5) if len(secrets) > 5 else ""
        found.append(Diagnostic(
            WARNING, CLIENT_SECRET_CODE,
            f"An API key a client can read: {shown}{more}. The code and the public variables of a frontend or an app "
            "reach every user.",
            CURRENT_DIR / secrets[0].path,
            hint="Call that service from the backend or from a provider function, keep its key in a server-side "
            "variable (without the public prefix), and rotate any key that was committed or deployed.",
        ))
    return found


def _expired_timebox_diagnostics() -> list:
    """RAPID1464 (INFO): the active exploration session is past its timebox. It warns, never stops."""
    from datetime import datetime, timezone

    from rapid_os.domain.explore import EXPIRED_TIMEBOX_CODE, ExploreError, remaining
    from rapid_os.orchestration.explore import active_session, sessions_dir

    if not sessions_dir(PROJECT_RAPID_DIR).is_dir():
        return []
    try:
        session = active_session(PROJECT_RAPID_DIR)
    except ExploreError:
        return []  # an unreadable session is reported by `rapid explore status` (RAPID1460)
    left = remaining(session, datetime.now(timezone.utc)) if session is not None else None
    if left is None or left.total_seconds() > 0:
        return []
    return [Diagnostic(
        INFO, EXPIRED_TIMEBOX_CODE,
        f"The timebox of exploration session {session.id} ended at {session.deadline}: {session.hypothesis}",
        sessions_dir(PROJECT_RAPID_DIR) / f"{session.id}.json",
        hint="Summarize it with rapid prototype summary (DEMO.md), extend it with rapid explore extend <duration>, "
        "or close it with rapid explore end --outcome validated|refuted|open --conclusion \"...\".",
    )]


def _layered_mvp_diagnostics() -> list:
    """RAPID1462 (INFO): an mvp or corporate project still organized as a layered monolith."""
    from rapid_os.adapters.architecture_files import config_path, load_config
    from rapid_os.domain.architecture import ArchitectureConfigError
    from rapid_os.domain.prototype import LAYERED_MVP_CODE

    if not PROJECT_RAPID_DIR.is_dir() or _current_archetype() == "prototype":
        return []
    try:
        configs = load_config(PROJECT_RAPID_DIR) or []
    except (ArchitectureConfigError, OSError, ValueError):
        return []
    if not any(getattr(c, "layout", "modular") == "layered" for c in configs):
        return []
    return [Diagnostic(
        INFO, LAYERED_MVP_CODE,
        "The project is organized as a layered monolith (it graduated from a prototype). gate.architecture checks "
        "the direction between layers; as the product grows, a modular monolith groups the code by business "
        "capability.",
        config_path(PROJECT_RAPID_DIR),
        hint="When the person decides it: rapid setup set architecture-style modular (in their terminal), then a "
        "refactor run to move the code. Staying layered is a valid decision.",
    )]


def _signing_diagnostics() -> list:
    """RAPID1455: allowed_signers changed and not committed. RAPID1453: a project that signs and cannot here."""
    from rapid_os.adapters import ssh_signing
    from rapid_os.domain.signing import (
        ALLOWED_SIGNERS_CHANGED_CODE,
        ALLOWED_SIGNERS_FILE,
        SIGNING_SETUP_CODE,
    )
    from rapid_os.orchestration.approval_signing import SETUP_HINT, signing_required

    found = []
    if not PROJECT_RAPID_DIR.is_dir():
        return found
    allowed = PROJECT_RAPID_DIR / ALLOWED_SIGNERS_FILE
    if allowed.exists():
        try:
            from rapid_os.orchestration.git import run_git

            changed = run_git(CURRENT_DIR, "status", "--porcelain", "--", str(allowed))
            dirty = changed.returncode == 0 and bool(str(changed.stdout).strip())
        except OSError:
            dirty = False
        if dirty:
            found.append(Diagnostic(
                WARNING,
                ALLOWED_SIGNERS_CHANGED_CODE,
                ".rapid-os/allowed_signers has changes that are not committed: the keys it lists decide which "
                "signed approvals verify, and git is their witness.",
                allowed,
                hint="Review the change (`git diff .rapid-os/allowed_signers`); commit it if it is yours, restore "
                "it (`git checkout -- .rapid-os/allowed_signers`) if it is not.",
            ))
    config = ssh_signing.load_signing_config()
    required = signing_required(PROJECT_RAPID_DIR, TEMPLATES_DIR)
    if required and config is None:
        found.append(Diagnostic(
            WARNING, SIGNING_SETUP_CODE,
            "This corporate project signs every approval with the person's SSH key, and signing is not set up on "
            "this machine: `rapid approve` refuses until it is.",
            PROJECT_RAPID_DIR, hint=SETUP_HINT,
        ))
    elif (required or config is not None) and ssh_signing.find_ssh_keygen() is None:
        found.append(Diagnostic(
            WARNING, SIGNING_SETUP_CODE,
            "Approvals are signed in this project, and ssh-keygen (OpenSSH) is not on the PATH: they cannot be "
            "signed or verified here.",
            PROJECT_RAPID_DIR, hint="Install the OpenSSH client (Windows: optional feature 'OpenSSH Client').",
        ))
    return found


def _git_config(key: str) -> str | None:
    from rapid_os.orchestration.git import run_git

    try:
        result = run_git(CURRENT_DIR, "config", key)
    except OSError:
        return None
    value = result.stdout.strip()
    return value or None


def signing_command(args):
    """`rapid signing setup|status|remove`: the SSH key that signs this person's approvals."""
    from rapid_os.adapters import ssh_signing
    from rapid_os.domain.signing import (
        ALLOWED_SIGNERS_FILE,
        SIGNING_SETUP_CODE,
        SigningError,
        add_allowed_signer,
        parse_allowed_signers,
        parse_public_key,
        validate_principal,
    )
    from rapid_os.orchestration.lifecycle import human_terminal_refusal

    action = getattr(args, "signing_action", None)
    allowed = PROJECT_RAPID_DIR / ALLOWED_SIGNERS_FILE
    config = ssh_signing.load_signing_config()

    if action == "status":
        ssh_keygen = ssh_signing.find_ssh_keygen()
        signers = parse_allowed_signers(allowed.read_text(encoding="utf-8")) if allowed.is_file() else []
        listed = False
        if config is not None and config.public_key.is_file():
            try:
                key = parse_public_key(config.public_key.read_text(encoding="utf-8"))
                listed = any(s.principal == config.principal and s.key == key for s in signers)
            except SigningError:
                listed = False
        status = {
            "ssh_keygen": ssh_keygen,
            "key": str(config.key) if config else None,
            "principal": config.principal if config else None,
            "allowed_signers": str(allowed) if allowed.is_file() else None,
            "signers": [s.principal for s in signers],
            "this_key_is_allowed": listed,
            "ready": bool(ssh_keygen and config and config.key.exists() and listed),
        }
        if getattr(args, "json", False):
            print(json.dumps(status, indent=2, ensure_ascii=False))
            return 0
        print(f"ssh-keygen:       {ssh_keygen or 'not found (install the OpenSSH client)'}")
        print(f"Signing key:      {status['key'] or 'not set up (rapid signing setup)'}")
        print(f"Principal:        {status['principal'] or '-'}")
        print(f"allowed_signers:  {', '.join(status['signers']) if signers else 'none in this project'}")
        print(f"Ready to sign:    {'yes' if status['ready'] else 'no'}")
        return 0

    refusal = human_terminal_refusal(
        dict(os.environ), None, sys.stdin.isatty(), "Setting up approval signing (rapid signing)",
        "Only the person who approves sets up the key that signs their approvals, in their own terminal.",
    )
    if refusal:
        print(refusal, file=sys.stderr)
        return 1

    if action == "remove":
        if ssh_signing.remove_signing_config():
            print_success(
                "This machine no longer signs your approvals. Your key stays in .rapid-os/allowed_signers, so the "
                "approvals you signed still verify; remove its line there (and commit) to stop trusting it."
            )
        else:
            print("Signing was not set up on this machine; nothing changed.")
        return 0

    # setup
    if ssh_signing.find_ssh_keygen() is None:
        print(f"{SIGNING_SETUP_CODE} ssh-keygen (OpenSSH) is not on the PATH: install the OpenSSH client "
              "(Windows: optional feature 'OpenSSH Client'; Linux: openssh-client) and repeat.", file=sys.stderr)
        return 1
    if not PROJECT_RAPID_DIR.is_dir():
        print(f"{SIGNING_SETUP_CODE} There is no .rapid-os/ here: run `rapid signing setup` in your project.",
              file=sys.stderr)
        return 1
    if getattr(args, "key", None):
        given = Path(args.key).expanduser()
        private = given.with_name(given.name[:-4]) if given.name.endswith(".pub") else given
    else:
        private = ssh_signing.default_key()
    public = private.with_name(private.name + ".pub") if private else None
    if private is None or not private.is_file() or public is None or not public.is_file():
        print(
            f"{SIGNING_SETUP_CODE} No SSH key with both halves was found"
            + (f" at {private}" if private else " in ~/.ssh (id_ed25519, id_ecdsa, id_ed25519_sk, id_ecdsa_sk)")
            + ". Create one with a passphrase (`ssh-keygen -t ed25519`) or a FIDO key "
            "(`ssh-keygen -t ed25519-sk`), or pass --key <path.pub>.",
            file=sys.stderr,
        )
        return 1
    try:
        key = parse_public_key(public.read_text(encoding="utf-8"))
        principal = validate_principal(getattr(args, "principal", None) or _git_config("user.email") or "")
    except SigningError as exc:
        print(f"{exc.code} {exc} Pass --principal <email> if `git config user.email` is not set.", file=sys.stderr)
        return 1

    current = allowed.read_text(encoding="utf-8") if allowed.is_file() else ""
    updated, added = add_allowed_signer(current, principal, key)
    if added:
        allowed.write_text(updated, encoding="utf-8", newline="\n")
    ssh_signing.save_signing_config(ssh_signing.SigningConfig(private, principal))
    print_success(f"Your approvals will be signed with {private} as {principal}.")
    if added:
        print(f"Added your public key to {allowed.relative_to(CURRENT_DIR).as_posix()}. Commit it: git is its "
              "witness, and `rapid doctor` warns while it has changes that are not committed (RAPID1455).")
    else:
        print("Your public key was already in .rapid-os/allowed_signers.")
    print("Use a key with a passphrase or a FIDO key: a key without one, in a loaded ssh-agent, can also be used "
          "by an agent that runs as you.")
    return 0


def finish_command(args):
    from rapid_os.orchestration.workspace import (
        FORCE_BEFORE_MERGE_WARNING,
        UNINTEGRATED_FORCE_WARNING,
        integrated_worktree_removal,
        uncommitted_source_changes,
    )

    """Execute rapid finish command."""
    from rapid_os.orchestration.actions import NextAction
    from rapid_os.orchestration.lifecycle import (
        execute_finish,
        run_scope_warning,
        unverified_reason,
        verification_warning,
    )
    from rapid_os.orchestration.session import load_session
    from rapid_os.orchestration.git import run_git

    sess = load_session(PROJECT_RAPID_DIR)
    # H-70: computed before finish (a merge may remove the worktree); printed whatever finish answers.
    scope_warning = run_scope_warning(CURRENT_DIR, PROJECT_RAPID_DIR)
    if scope_warning:
        print(f"WARNING {scope_warning}", file=sys.stderr)
    merge_requested = getattr(args, "merge", False)
    if merge_requested:
        if not sess or not sess.active_run_id or not sess.workspace_path:
            print(tr("RAPID1341 --merge requires an active run with a worktree."), file=sys.stderr)
            sys.exit(1)
        if not sys.stdin.isatty():
            print(tr("RAPID1341 --merge requires a written confirmation in an interactive terminal."), file=sys.stderr)
            sys.exit(1)
        # The same barrier as `rapid approve`: an agent with a pty is refused before anything is evaluated.
        from rapid_os.orchestration.lifecycle import human_terminal_refusal

        refusal = human_terminal_refusal(
            dict(os.environ), None, True, "Merging a run (rapid finish --merge)",
            tr("A person must confirm the merge in their own terminal."),
        )
        if refusal:
            print(refusal, file=sys.stderr)
            sys.exit(1)

    run_id = sess.active_run_id if sess else None
    workspace = Path(sess.workspace_path) if sess and sess.workspace_path else None
    merge_message = f"Complete run {run_id}" if run_id else ""
    merge_criteria: tuple[str, ...] = ()
    if sess and sess.active_run_id and sess.workspace_path:
        try:
            contract = RunRegistry(CURRENT_DIR, PROJECT_RAPID_DIR).get_contract(run_id)
            revision = SpecRegistry(CURRENT_DIR, PROJECT_RAPID_DIR).get_revision(
                contract.spec_id, revision=contract.spec_revision
            )
            merge_message = revision.title
            merge_criteria = tuple(revision.acceptance_criteria)
        except Exception:
            pass

    code, result = execute_finish(
        CURRENT_DIR,
        PROJECT_RAPID_DIR,
        config_file=CONFIG_FILE,
        templates_dir=TEMPLATES_DIR,
        accept_test_command=getattr(args, "accept_test_command", None),
        reviewer=getattr(args, "reviewer", None),
    )
    if isinstance(result, str):
        print(result, file=sys.stderr)
        sys.exit(code)

    if isinstance(result, NextAction):
        if workspace:
            output = sys.stderr if getattr(args, "json", False) else sys.stdout
            print(tr("The work is in {workspace}, branch rapid/{run_id}.").format(workspace=workspace, run_id=run_id), file=output)
        if getattr(args, "json", False):
            print(json.dumps(result.to_dict(), indent=2))
            sys.exit(1 if result.kind.value != "done" else code)
        if result.kind.value == "done":
            outcome = result.outcome or "ended"
            print(
                f"Run '{result.run_id}' already ended ({outcome}); no new evidence recorded.",
                file=sys.stderr if code else sys.stdout,
            )
            sys.exit(code)
        if result.kind.value == "await_human_approval":
            print("Cannot finish yet. Human approval is pending:")
            for gate_id in result.gate_ids or result.awaiting_human:
                print(f"Next: await_human_approval -> rapid approve {gate_id}")
            sys.exit(1)
        cmd_str = f" -> {' '.join(result.command)}" if result.command else ""
        print(f"Cannot finish yet. Next: {result.kind.value}{cmd_str}")
        sys.exit(code or 1)

    report_passes = code == 0 and result.verdict.value == "pass"
    merge_succeeded = False
    output = sys.stderr if getattr(args, "json", False) else sys.stdout

    merge_declined_reason = None
    merge_failure_reason = None
    merge_status_lines = None
    merge_commit_created = False
    merge_commit_description = None
    merge_closure_steps = []

    if workspace and workspace.is_dir() and merge_requested and report_passes:
        work_status = run_git(workspace, "status", "--short")
        if work_status.returncode:
            merge_failure_reason = (
                tr("the state of the worktree could not be read: ") + work_status.stderr.strip()
            )
        else:
            merge_status_lines = work_status.stdout.splitlines()
            print(tr("Changes that will go into the commit (git -C \"{workspace}\" status --short):").format(workspace=workspace), file=output)
            if merge_status_lines:
                for line in merge_status_lines:
                    print(f"  {line}", file=output)
            else:
                print(tr("  (no changes)"), file=output)

            artifact_names = {"__pycache__", "node_modules", ".venv", "dist", "build"}
            has_artifacts = False
            for line in merge_status_lines:
                path = line[3:].strip().strip('"').replace("\\", "/")
                if any(part in artifact_names or part.endswith(".pyc") for part in path.split("/")):
                    has_artifacts = True
                    break
            if has_artifacts:
                print(
                    tr("WARNING: There may be build/cache artifacts; add them to .gitignore before confirming."),
                    file=output,
                )

            from rapid_os.orchestration.lifecycle import is_yes

            print(tr("Run:   {run_id} (verdict PASS)").format(run_id=run_id), file=output)
            print(f"Spec:  {merge_message}", file=output)
            if merge_criteria:
                print(tr("Acceptance criteria:"), file=output)
                for criterion in merge_criteria:
                    print(f"  - {criterion}", file=output)
            print(
                tr((
                    "These changes will be committed on the branch rapid/{run_id} and merged into the source "
                    "checkout."
                )).format(run_id=run_id),
                file=output,
            )
            try:
                answer = input(tr("Integrate the run {run_id}? [y/N] ").format(run_id=run_id))
            except EOFError:
                merge_declined_reason = tr("no confirmation was received")
            else:
                if not is_yes(answer):
                    merge_declined_reason = tr("the commit and merge were not confirmed")

            if merge_declined_reason is None:
                source = CURRENT_DIR
                try:
                    branch = run_git(workspace, "branch", "--show-current")
                    source_branch = run_git(source, "branch", "--show-current")
                    source_status = run_git(source, "status", "--porcelain")
                    if branch.returncode or branch.stdout.strip() != f"rapid/{run_id}":
                        raise RuntimeError(tr("The worktree is not on the branch rapid/{run_id}.").format(run_id=run_id))
                    source_changes = uncommitted_source_changes(source_status.stdout, source)
                    if source_status.returncode or source_changes:
                        dirty = ", ".join(source_changes)
                        raise RuntimeError(
                            tr((
                                "The source checkout has uncommitted changes; no merge was done. Resolve them first: "
                                "{value}"
                            )).format(value=dirty or source_status.stderr.strip())
                        )

                    if merge_status_lines:
                        added = run_git(workspace, "add", "-A")
                        if added.returncode:
                            raise RuntimeError(added.stderr.strip())
                        committed = run_git(workspace, "commit", "-m", merge_message)
                        if committed.returncode:
                            raise RuntimeError(committed.stderr.strip() or committed.stdout.strip())
                        merge_commit_created = True

                    commit_info = run_git(workspace, "log", "-1", "--format=%h%x09%s")
                    if commit_info.returncode:
                        raise RuntimeError(commit_info.stderr.strip() or tr("The run's commit could not be read."))
                    merge_commit_description = commit_info.stdout.strip()
                    merged = run_git(source, "merge", f"rapid/{run_id}")
                    if merged.returncode:
                        raise RuntimeError(merged.stderr.strip() or merged.stdout.strip())

                    short_hash, _, subject = merge_commit_description.partition("\t")
                    if merge_commit_created:
                        print(
                            tr("Commit {short_hash} ({subject}) created on rapid/{run_id} and merged into {value}.").format(short_hash=short_hash, subject=subject, run_id=run_id, value=source_branch.stdout.strip()),
                            file=output,
                        )
                    else:
                        print(
                            tr((
                                "No new commit was created; {short_hash} ({subject}) was merged from rapid/{run_id} "
                                "into {value}."
                            )).format(short_hash=short_hash, subject=subject, run_id=run_id, value=source_branch.stdout.strip()),
                            file=output,
                        )
                    print(tr("Worktree kept; everything is integrated, so you can remove it with:"), file=output)
                    for line in integrated_worktree_removal(workspace, run_id):
                        print(f"  {line}", file=output)
                    merge_succeeded = True
                except Exception as exc:
                    merge_failure_reason = str(exc) or tr("the commit or the merge failed")

        if not merge_succeeded:
            removal = integrated_worktree_removal(workspace, run_id)
            if merge_commit_created:
                merge_closure_steps = [
                    f'git -C "{CURRENT_DIR}" merge rapid/{run_id}',
                    *removal,
                ]
            elif merge_status_lines == []:
                merge_closure_steps = [
                    tr("There are no uncommitted changes in the worktree; no add or commit is needed."),
                    f'git -C "{CURRENT_DIR}" merge rapid/{run_id}',
                    *removal,
                ]
            else:
                merge_closure_steps = [
                    f'git -C "{workspace}" add -A',
                    f'git -C "{workspace}" commit -m "{merge_message}"',
                    f'git -C "{CURRENT_DIR}" merge rapid/{run_id}',
                    *removal,
                ]
            merge_closure_steps.append(tr(FORCE_BEFORE_MERGE_WARNING))
    elif workspace and workspace.is_dir():
        if merge_requested and code == 0 and result.verdict.value != "pass":
            print(
                tr("--merge did not integrate the worktree: the verdict was {value}.").format(value=result.verdict.value.upper()),
                file=output,
            )
        print(tr("The work is in {workspace}, branch rapid/{run_id}.").format(workspace=workspace, run_id=run_id), file=output)
        print(tr(UNINTEGRATED_FORCE_WARNING), file=output)
    if workspace and workspace.is_dir() and report_passes and not merge_requested:
        status = run_git(workspace, "status", "--porcelain")
        if status.returncode == 0 and status.stdout.strip():
            manual_message = merge_message or f"Complete run {run_id}"
            print(tr("Worktree with uncommitted changes: {workspace}").format(workspace=workspace), file=output)
            print(tr("Closing the worktree by hand:"), file=output)
            print(f'  git -C "{workspace}" add -A', file=output)
            print(f'  git -C "{workspace}" commit -m "{manual_message}"', file=output)
            print(f'  git -C "{CURRENT_DIR}" merge rapid/{run_id}', file=output)
            for line in integrated_worktree_removal(workspace, run_id):
                print(f"  {line}", file=output)
            print(tr(FORCE_BEFORE_MERGE_WARNING), file=output)

    quiet = contextlib.redirect_stdout(sys.stderr) if getattr(args, "json", False) else contextlib.nullcontext()
    with quiet:
        suggestions = _story_lines(
            result.run_id, result.verdict.value, tick=not getattr(args, "no_tick", False)
        )
    no_baseline = _baseline_waived(result.run_id)
    command_warning = verification_warning(CURRENT_DIR, PROJECT_RAPID_DIR, result.run_id)
    if command_warning:
        print(f"WARNING {command_warning}", file=sys.stderr)
    reason = unverified_reason(result, CURRENT_DIR)
    revision = len(EvalRegistry(CURRENT_DIR, PROJECT_RAPID_DIR).list_reports(result.run_id))
    if getattr(args, "json", False):
        payload = result.to_dict()
        if reason:
            payload["unverified_reason"] = reason
        print(json.dumps(payload, indent=2))
        if reason:
            print(reason, file=sys.stderr)
        if merge_requested and report_passes and not merge_succeeded:
            print(
                f"Evaluation report {revision:04d} for run '{result.run_id}': verdict {result.verdict.value.upper()}",
                file=sys.stderr,
            )
            merge_reason = merge_declined_reason or merge_failure_reason or tr("the merge was not completed")
            print(tr("Not integrated: {merge_reason}. The run did finish.").format(merge_reason=merge_reason), file=sys.stderr)
            print(tr("Closing the worktree by hand:"), file=sys.stderr)
            for line in merge_closure_steps:
                print(f"  {line}" if line.startswith("git ") else line, file=sys.stderr)
        if no_baseline:
            print(tr(NO_BASELINE_LINE), file=sys.stderr)
        for line in suggestions:
            print(line, file=sys.stderr)
        if not merge_succeeded and not merge_requested:
            print(tr(NO_COMMIT_LINE), file=sys.stderr)
        sys.exit(1 if merge_failure_reason or merge_declined_reason else code)

    print(
        f"Evaluation report {revision:04d} for run '{result.run_id}': "
        f"verdict {result.verdict.value.upper()}"
    )
    if reason:
        print(reason)
    if no_baseline:
        print(tr(NO_BASELINE_LINE))
    if merge_requested and report_passes and not merge_succeeded:
        merge_reason = merge_declined_reason or merge_failure_reason or tr("the merge was not completed")
        print(tr("Not integrated: {merge_reason}. The run did finish.").format(merge_reason=merge_reason))
        print(tr("Closing the worktree by hand:"))
        for line in merge_closure_steps:
            print(f"  {line}" if line.startswith("git ") else line)
    for line in suggestions:
        print(line)
    if not merge_succeeded and not merge_requested:
        print(tr(NO_COMMIT_LINE))
    # A declined merge is a cancellation: the run is finished, but what was asked (--merge) was not done.
    sys.exit(1 if merge_failure_reason or merge_declined_reason else code)

def approve_command(args):
    """Execute rapid approve command."""
    from rapid_os.orchestration.lifecycle import execute_approve

    gate_id = getattr(args, "gate_id", None)
    reviewer = getattr(args, "reviewer", None)
    reject = getattr(args, "reject", False)
    waive = getattr(args, "waive", False)
    reason = getattr(args, "reason", None)

    code, msg = execute_approve(
        CURRENT_DIR,
        PROJECT_RAPID_DIR,
        gate_id,
        reviewer=reviewer,
        reject=reject,
        waive=waive,
        reason=reason,
        templates_dir=TEMPLATES_DIR,
    )
    if code != 0:
        print(msg, file=sys.stderr)
        sys.exit(code)

    if gate_id:
        print_success(msg)
    else:
        print(msg)
    return 0


def pi_ui_command(args):
    from rapid_os.adapters.pi_ui import manage

    try:
        result = manage(CURRENT_DIR, args.ui_action, args.dry_run)
        if args.ui_action == "install" and not args.dry_run and not result["conflict"]:
            _sync_installed_extras(("pi",))
    except (OSError, ValueError) as exc:
        print(f"RAPID1338 {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        labels = {
            "create": tr("create"), "update": tr("update"), "remove": tr("remove"),
            "skip": tr("skip"), "conflict": tr("conflict"), "unchanged": tr("unchanged"),
            "installed": tr("installed"), "missing": tr("missing"), "outdated": tr("outdated"),
            "unmanaged": tr("unmanaged"),
        }
        for item in result["files"]:
            label = item["state"] if args.ui_action == "status" else item["action"]
            print(f"{'[dry-run] ' if args.dry_run else ''}{labels[label]:<15} {item['path']}")
        if result["conflict"]:
            print(tr("Pi UI conflict. Nothing written. Review the edited files."), file=sys.stderr)
        elif args.ui_action == "install" and not args.dry_run:
            print(tr("Pi UI installed. Review project trust with /trust, then /reload and /rapid."))
    return 1 if result["conflict"] else 0


def status_command(args):
    """Execute rapid status command."""
    from rapid_os.orchestration.progress import (
        active_run_status, last_run_id, progress_lines, read_run_view, run_progress, strength_payload, view_progress,
    )
    from rapid_os.orchestration.session import load_session

    if getattr(args, "full", False):
        from rapid_os.orchestration.ui_state import full_status

        if not args.json:
            print(tr("rapid status --full requires --json."), file=sys.stderr)
            sys.exit(2)
        payload = full_status(CURRENT_DIR, PROJECT_RAPID_DIR, TEMPLATES_DIR, _current_archetype)
        action = payload["next_action"]
        if action and action["kind"] == "await_human_approval":
            action["commands"] = approval_commands(action.get("gate_ids") or payload["awaiting_human"])
        print(json.dumps(payload, ensure_ascii=False))
        return 0

    sess = load_session(PROJECT_RAPID_DIR)
    actions = person_actions(CURRENT_DIR)
    if not sess or not sess.active_run_id:
        last_run_reg = RunRegistry(CURRENT_DIR, PROJECT_RAPID_DIR)
        last_id = last_run_id(last_run_reg, PROJECT_RAPID_DIR)
        last_progress = None
        if last_id:
            try:
                last_progress = run_progress(CURRENT_DIR, PROJECT_RAPID_DIR, last_run_reg, last_id)
            except Exception:
                last_progress = None
        exploration = _active_exploration() if PROJECT_RAPID_DIR.is_dir() else None
        if getattr(args, "json", False):
            payload = {"session": None, "run": None}
            if exploration is not None:
                payload["exploration"] = exploration.to_dict()
            if last_progress is not None:
                payload["last_run"] = last_progress
            if actions:
                payload["person_actions"] = actions
            print(json.dumps(payload, indent=2, ensure_ascii=False))
            return 0
        if exploration is not None:
            from datetime import datetime, timezone

            from rapid_os.domain.explore import describe_remaining, remaining

            left = remaining(exploration, datetime.now(timezone.utc))
            print(f"Exploration:   {exploration.id} ({describe_remaining(left)}): {exploration.hypothesis}")
        print("No active run session found (.rapid-os/session.json).")
        if last_progress is not None:
            print(f"Last Run:      {last_progress['run_id']} ({last_progress['status']})")
            for line in progress_lines(last_progress):
                print(line)
        for line in person_action_lines(actions):
            print(line)
        return 0

    run_reg = RunRegistry(CURRENT_DIR, PROJECT_RAPID_DIR)
    eval_reg = EvalRegistry(CURRENT_DIR, PROJECT_RAPID_DIR)

    try:
        view = read_run_view(CURRENT_DIR, PROJECT_RAPID_DIR, run_reg, sess.active_run_id)
        contract, state = view.contract, view.state
    except Exception as exc:
        print(f"RAPID1304 Run '{sess.active_run_id}' not found: {exc}", file=sys.stderr)
        sys.exit(1)

    reports = eval_reg.list_reports(sess.active_run_id)
    last_verdict = reports[-1].verdict.value if reports else None
    progress = view_progress(view)
    try:
        strength = None if view.evidence_error else strength_payload(contract, view.evidence)
    except Exception:
        # Preserve ordinary status even when the optional test-strength record is malformed.
        strength = None

    if getattr(args, "json", False):
        payload = {
            "session": sess.to_dict(),
            "run": active_run_status(view, sess.mode, progress, last_verdict, strength),
        }
        if actions:
            payload["person_actions"] = actions
        print(json.dumps(payload, indent=2))
        return 0

    print(f"Session Run:   {view.run_id} ({state.status.value}, s{state.revision})")
    print(f"Mode/Harness:  {sess.mode} / {contract.harness}")
    for line in progress_lines(progress):
        print(line)
    if contract.baseline_waived is not None:
        print(f"Baseline:      {tr(NO_BASELINE_LINE)}")
    if contract.isolation_waived is not None:
        print(tr("Isolation:     {NO_ISOLATION_LINE}").format(NO_ISOLATION_LINE=tr(NO_ISOLATION_LINE)))
    if strength is not None:
        print(f"Test strength: {_status_strength_line(strength)}")
    if last_verdict:
        print(f"Last Verdict:  {last_verdict.upper()}")
    for line in person_action_lines(actions):
        print(line)
    return 0


def _status_strength_line(strength):
    if strength.get("evidence_id") is None:
        return tr("not checked yet (rapid check --gate gate.tests)")
    if strength.get("accepted"):
        return tr("accepted as they are by {value} ({evidence_id})").format(value=strength['accepted'].get('reviewer') or tr("the person"), evidence_id=strength['evidence_id'])
    if strength.get("verdict") == "pass":
        return tr("the tests show the change ({evidence_id})").format(evidence_id=strength['evidence_id'])
    return f"{strength.get('verdict', 'unverified').upper()} ({strength['evidence_id']}): {strength.get('reason', '')}"


def abort_command(args):
    """Execute rapid abort command."""
    from rapid_os.orchestration.lifecycle import execute_abort

    reason = getattr(args, "reason", None)
    code, msg = execute_abort(
        CURRENT_DIR,
        PROJECT_RAPID_DIR,
        reason=reason,
    )
    if code != 0:
        print(msg, file=sys.stderr)
        sys.exit(code)

    print_success(msg)
    return 0


def show_guide():
    print(f"📘 RAPID OS v{__version__} - GOVERNANCE LOOP & CLI GUIDE")
    print("")
    print("Recommended Porcelain Workflow (Agent/Intent Layer):")
    print("  1. start        -> rapid start <mode> [--spec-file <path>|-] [--spec <id>] [writes state]")
    print("  2. next         -> rapid next [--json] (determine deterministic next action) [read-only]")
    print("  3. task start   -> rapid task start [<task-id>] [writes state]")
    print("  4. task done    -> rapid task done [<task-id>] [--no-check] (verifies with test_command) [writes state]")
    print("  5. check        -> rapid check [--task <id>] [--gate <id>] -- <argv...> [writes state]")
    print("  6. approve      -> rapid approve <gate-id> (interactive review gate confirmation) [writes state]")
    print("  7. finish       -> rapid finish [--json] (records file_change, checks machine gates, evaluates) [writes state]")
    print("  8. status/abort -> rapid status (read-only) | rapid abort [--reason <text>] [writes state]")
    print("")
    print("Recommended Plumbing Governance Workflow:")
    print("  1. scan       -> rapid scan [--write] (inspect & snapshot repository facts)")
    print("  2. spec       -> rapid spec create ... --status ready (author immutable spec revision)")
    print("  3. context    -> rapid context --spec <spec-id> (compile task-aware budgeted context)")
    print("  4. policy/run -> rapid policy show | rapid run create --spec <spec-id> (govern execution contract & state)")
    print("  5. harness    -> rapid harness resolve --run <run-id> (resolve declared harness capability compatibility)")
    print("  6. evidence   -> rapid evidence add --run <run-id> --input <file> (record SHA-256 verified evidence)")
    print("  7. eval       -> rapid eval run --run <run-id> [--write] [--require-pass] (evaluate behavioral ruleset)")
    print("  8. validate   -> rapid validate [--strict] (verify end-to-end project & registry integrity)")
    print("")
    print("Core Porcelain Commands:")
    print("  start           -> Begin or resume intent workflow session [writes state]")
    print("  next            -> Compute deterministic next action and suggested command [read-only]")
    print("  check           -> Execute command/test and record verified evidence [writes state]")
    print("  task            -> Transition task state (start, done, skip) [writes state]")
    print("  finish          -> Record repo changes, verify machine gates, and evaluate run [writes state]")
    print("  approve         -> Interactively approve human review gate [writes state]")
    print("  status          -> Display active session and run progress [read-only]")
    print("  abort           -> Cancel active run and clear session [writes state]")
    print("")
    print("Core Plumbing Commands:")
    print("  init            -> Initialize project standards and agent rule files [writes state]")
    print("  scan            -> Inspect project intelligence (read-only; --write persists .rapid-os/project.json)")
    print("  context         -> Compile task-selective context [read-only]")
    print("  spec            -> Manage Spec Registry v3 (list/show read-only; create/revise/status/export-legacy write)")
    print("  policy          -> Manage Execution Policy v3 (show read-only; init writes .rapid-os/policy.json)")
    print("  run             -> Manage Run Contracts & Lifecycle v3 (list/show read-only; create/status/task/gate write)")
    print("  harness         -> Manage Harness Capability Registry v3 (list/show/resolve read-only; init/lock write)")
    print("  evidence        -> Manage Evidence Engine v3 (list/show/verify read-only; add writes append-only records)")
    print("  eval            -> Run Behavioral Evals v3 (list/show/run read-only; run --write persists report)")
    print("  validate        -> Validate project standards, config, and v3 registries [read-only]")
    print("  doctor          -> Diagnose local installation and project health [read-only]")
    print("  inspect-context -> Preview assembled v2 project context [read-only]")
    print("")
    print("Project & Legacy Compatibility Commands:")
    print("  skill           -> List or install local/remote agent skills (list read-only; install/add write)")
    print("  mcp             -> Generate editor-specific MCP server configuration [writes state]")
    print("  vision          -> Add visual reference image to references/ [writes state]")
    print("  deploy          -> Print the deployment template of a platform [read-only]")
    print("  refine          -> Print AI refinement prompt for a standards file [read-only]")
    print("  scope           -> Legacy singleton SPECS.md/TASKS.md/ACCEPTANCE.md wizard (--register adds to v3 specs)")
    print("  prompt          -> Generate starter/refactor prompt from standards (legacy compatibility) [read-only]")


def _add_spec_authoring_arguments(subparser, *, is_create: bool = False):
    if is_create:
        subparser.add_argument("--id", dest="spec_id", help="Explicit spec slug ID (derived from --title if omitted).")
    subparser.add_argument("--title", help="Human-readable spec title.")
    subparser.add_argument("--mode", help="Spec mode: feature, bugfix, refactor, hardening, research, or deploy.")
    subparser.add_argument(
        "--objective",
        "--business-objective",
        dest="business_objective",
        help="Business objective for the spec.",
    )
    subparser.add_argument(
        "--problem",
        "--problem-statement",
        dest="problem_statement",
        help="Problem statement addressed by the spec.",
    )
    subparser.add_argument("--scope", action="append", help="In-scope item (repeatable).")
    subparser.add_argument(
        "--out-of-scope",
        dest="out_of_scope",
        action="append",
        help="Out-of-scope item (repeatable).",
    )
    subparser.add_argument(
        "--actor",
        "--actors-users",
        dest="actors_users",
        action="append",
        help="Actor or user role (repeatable).",
    )
    subparser.add_argument(
        "--main-flow",
        "--flow",
        dest="main_flow",
        action="append",
        help="Main flow step (repeatable).",
    )
    subparser.add_argument(
        "--edge-case",
        dest="edge_cases",
        action="append",
        help="Edge case to handle (repeatable).",
    )
    subparser.add_argument(
        "--business-rule",
        "--rule",
        dest="business_rules",
        action="append",
        help="Business rule (repeatable).",
    )
    subparser.add_argument(
        "--technical-constraint",
        "--constraint",
        dest="technical_constraints",
        action="append",
        help="Technical constraint (repeatable).",
    )
    subparser.add_argument(
        "--affected-path",
        dest="affected_paths",
        action="append",
        help="Repository-relative affected path (repeatable).",
    )
    subparser.add_argument("--data-impact", dest="data_impact", help="Data or schema impact description.")
    subparser.add_argument(
        "--acceptance",
        "--acceptance-criteria",
        dest="acceptance_criteria",
        action="append",
        help="Verifiable acceptance criterion (repeatable).",
    )
    subparser.add_argument(
        "--testing",
        "--testing-strategy",
        dest="testing_strategy",
        action="append",
        help="Testing strategy item (repeatable).",
    )
    subparser.add_argument(
        "--task",
        "--implementation-task",
        dest="implementation_tasks",
        action="append",
        help="Implementation task (repeatable; becomes T001, T002, ... in Run contracts).",
    )
    subparser.add_argument("--tag", dest="tags", action="append", help="Spec classification tag (repeatable).")
    subparser.add_argument(
        "--finding-json", dest="finding_json", action="append",
        help="Structured hardening finding as a JSON object (repeatable).",
    )
    subparser.add_argument(
        "--root-cause-json", dest="root_cause_json",
        help='Root cause of a bugfix spec as a JSON object: {"file", "symbol" or "line", "how_found", "explanation"}.',
    )
    subparser.add_argument(
        "--design-rule-json", dest="design_rule_json", action="append",
        help="An executable feature design rule as JSON (repeatable). See rapid arch rules.",
    )
    subparser.add_argument(
        "--deploy-plan-json", dest="deploy_plan_json",
        help='Deployment plan of a deploy spec as a JSON object: {"profile", "platform", "iac", "ci", "environments", ...}.',
    )
    if is_create:
        subparser.add_argument(
            "--status",
            choices=["draft", "ready"],
            help="Initial authoring status (default: draft).",
        )
        subparser.add_argument(
            "--export-legacy",
            dest="export_legacy",
            action="store_true",
            help="Also export root SPECS.md, TASKS.md, and ACCEPTANCE.md.",
        )
    subparser.add_argument("--json", action="store_true", help="Emit pure JSON output on stdout.")


def _display_shortcut_path(root, relative, scope):
    if scope != "global":
        return relative.as_posix()
    try:
        user_path = (Path(root) / relative).resolve()
        home = Path.home().resolve()
        return "~/" + user_path.relative_to(home).as_posix()
    except (OSError, ValueError):
        return (Path(root) / relative).resolve().as_posix()


def _shortcut_entry_json(planned, *, root=None, scope="project"):
    return {
        "path": _display_shortcut_path(root or CURRENT_DIR, planned.path, scope),
        "shortcut": planned.shortcut,
        "harnesses": list(planned.harnesses),
        "action": planned.action,
    }


def _skipped_json(skipped):
    return [
        {"shortcut": s.shortcut, "mode": s.mode, "code": s.code, "reason": s.reason}
        for s in skipped
    ]


def _warn_folder_overlaps(harness_ids, shortcut_names=()):
    """RAPID1321: warn (stderr) when the selection leaves a /rapid-* in two folders a tool reads.

    Informational only: it never changes the exit code or what is written.
    """
    from rapid_os.domain.shortcuts import detect_folder_overlaps

    overlaps = detect_folder_overlaps(harness_ids, CURRENT_DIR, shortcut_names=shortcut_names)
    for overlap in overlaps:
        print(f"WARNING {overlap.message}", file=sys.stderr)
    return overlaps


def _warn_scope_duplicates(harness_ids):
    """RAPID1321: warn (stderr) when a /rapid-* is installed both for the user and in this project."""
    from rapid_os.adapters.shortcut_installer import detect_scope_duplicates

    duplicates = detect_scope_duplicates(Path.home(), CURRENT_DIR, harness_ids, TEMPLATES_DIR)
    for duplicate in duplicates:
        print(f"WARNING {duplicate.message}", file=sys.stderr)
    return duplicates


def _install_shortcuts(harness_ids, *, dry_run, scope="project", only=None):
    """Plan and (unless dry_run) write shortcuts. Returns (plan, written paths).

    With `scope="global"` the files go under the user's home directory.
    """
    from rapid_os.adapters.shortcut_installer import apply_plan, build_plan

    root = Path.home() if scope == "global" else CURRENT_DIR
    plan = build_plan(root, harness_ids, TEMPLATES_DIR, scope=scope, only=only)
    written = () if dry_run else apply_plan(root, plan)
    return plan, written


def _plan_agent_hooks(action, harness_ids):
    """Plan the hook files of the selected harnesses that have hooks; RAPID1337/RAPID1338 when it cannot apply."""
    from rapid_os.adapters import agent_hooks
    from rapid_os.adapters.shortcut_installer import ShortcutError

    harnesses = [h for h in agent_hooks.HOOK_HARNESSES if h in harness_ids]
    if not harnesses:
        raise ShortcutError(
            "RAPID1337",
            "--hooks needs a harness with Rapid OS hooks: select one with --harness <id> "
            "(or add it to 'tools' in .rapid-os/config.json).",
        )
    plan = agent_hooks.plan_install if action == "install" else agent_hooks.plan_remove
    return [plan(CURRENT_DIR, harness) for harness in harnesses]


def hook_command(args):
    """Execute rapid hook stop|pre-tool [--harness <id>]: read the harness's hook JSON on stdin.

    Never fails the agent: internal errors, invalid stdin or a missing project produce no output
    and exit 0 (see rapid_os.orchestration.hook_runtime).
    """
    from rapid_os.orchestration.hook_runtime import run_hook

    event = getattr(args, "hook_event", None)
    if not event:
        print("Usage: rapid hook {stop,pre-tool} [--harness <id>]  (reads the hook JSON from stdin)", file=sys.stderr)
        return 0
    try:
        raw_bytes = sys.stdin.buffer.read()
        raw_stdin = raw_bytes.decode("utf-8-sig", errors="replace")
    except Exception:
        raw_bytes, raw_stdin = b"", ""
    code, output = run_hook(
        event, raw_stdin, os.environ, templates_dir=TEMPLATES_DIR, raw_bytes=raw_bytes,
        harness=getattr(args, "hook_harness", None) or "claude",
    )
    if output:
        sys.stdout.write(output + "\n")
        sys.stdout.flush()
    sys.exit(code)


SHORTCUT_LANGUAGE_CODE = "RAPID1344"
LANGUAGE_NAMES = {"en": "English", "es": "Spanish"}


def _shortcut_language_diagnostics(chosen_agents) -> list:
    """RAPID1344: the /rapid-* installed in the project or for the user are those of another language."""
    from rapid_os.adapters.shortcut_installer import detect_other_language

    language = i18n.current_language()
    diagnostics = []
    places = (
        (CURRENT_DIR, list(chosen_agents), "project", "this project", ""),
        (Path.home(), [h for h in DEFAULT_AGENT_REGISTRY.ids() if DEFAULT_AGENT_REGISTRY.get(h).global_skills_root],
         "global", "your user folder", "--global "),
    )
    for root, harness_ids, scope, where, flag in places:
        for harness, installed in detect_other_language(root, harness_ids, TEMPLATES_DIR, scope=scope, language=language):
            diagnostics.append(
                Diagnostic(
                    WARNING,
                    SHORTCUT_LANGUAGE_CODE,
                    f"The /rapid-* shortcuts of {harness} in {where} are in {LANGUAGE_NAMES[installed]}, and the "
                    f"language in effect is {LANGUAGE_NAMES.get(language, language)}.",
                    hint=f"Install them again in the language in effect: rapid shortcuts install {flag}--harness {harness}",
                )
            )
    return diagnostics


def shortcuts_command(args):
    """Execute rapid shortcuts install|list|remove."""
    from rapid_os.adapters.shortcut_installer import (
        ShortcutError,
        apply_removal,
        list_entries,
        plan_removal,
        resolve_harness_ids,
    )

    action = getattr(args, "shortcuts_action", None)
    if not action:
        print(tr("RAPID1318 A shortcuts subcommand is required (install, list, remove)."), file=sys.stderr)
        sys.exit(1)

    as_json = getattr(args, "json", False)
    dry_run = getattr(args, "dry_run", False)
    scope = "global" if getattr(args, "global_scope", False) else "project"
    only = getattr(args, "only", None)
    root = Path.home() if scope == "global" else CURRENT_DIR

    try:
        if scope == "global" and getattr(args, "hooks", False) and not (PROJECT_RAPID_DIR.is_dir() and not in_rapid_home()):
            raise ShortcutError(
                "RAPID1413",
                tr((
                    "--hooks writes the hooks into the project (.claude/settings.json, .cursor/hooks.json, "
                    ".codex/hooks.json...): run this command inside a Rapid OS project (the folder with .rapid-os/), "
                    "or drop --hooks to install only the global skills."
                )),
            )
        if scope == "global" and not getattr(args, "harness", None):
            raise ShortcutError("RAPID1413", "--global needs --harness <id>: there is no project config to choose the harnesses from.")
        # A missing config would otherwise yield the generic default tools; only an explicit
        # --harness or a project config may decide where shortcut files are written.
        config_tools = (
            _load_config_with_warning(CONFIG_FILE).get("tools", [])
            if scope == "project" and Path(CONFIG_FILE).exists()
            else []
        )
        harness_ids = resolve_harness_ids(getattr(args, "harness", None), config_tools)

        if action == "install":
            from rapid_os.adapters import agent_hooks

            hooks_plans = _plan_agent_hooks("install", harness_ids) if getattr(args, "hooks", False) else None
            plan, written = _install_shortcuts(harness_ids, dry_run=dry_run, scope=scope, only=only)
            if scope == "project" and not dry_run:
                _sync_installed_extras(harness_ids)
            overlaps = _warn_folder_overlaps(
                harness_ids, (item.shortcut for item in plan.files)
            ) if scope == "project" else []
            if hooks_plans is not None and not dry_run:
                for hooks_plan in hooks_plans:
                    agent_hooks.apply_plan(CURRENT_DIR, hooks_plan)
            duplicates = [] if dry_run else _warn_scope_duplicates(harness_ids)
            if as_json:
                payload = {
                    "schema_version": 1,
                    "command": "install",
                    "dry_run": dry_run,
                    **({"scope": "global"} if scope == "global" else {}),
                    "harnesses": list(plan.harnesses),
                    "files": [_shortcut_entry_json(f, root=root, scope=scope) for f in plan.files],
                    "skipped": _skipped_json(plan.skipped),
                    "warnings": [
                        *plan.warning_objects,
                        *(o.to_dict() for o in overlaps),
                        *(d.to_dict() for d in duplicates),
                    ],
                }
                if hooks_plans is not None:
                    payload["hooks"] = [p.to_dict() for p in hooks_plans]
                print(json.dumps(payload, indent=2, ensure_ascii=False))
                return 0
            prefix = "[dry-run] " if dry_run else ""
            for planned in plan.files:
                owners = ",".join(planned.harnesses)
                path_text = _display_shortcut_path(root, planned.path, scope)
                print(f"{prefix}{planned.action:<9} {path_text} [{owners}]")
            for hooks_plan in hooks_plans or ():
                print(f"{prefix}{hooks_plan.action:<9} {hooks_plan.path.as_posix()} [hooks: {', '.join(hooks_plan.events)}]")
            if not dry_run and any(p.harness == "codex" and p.action in ("create", "update") for p in hooks_plans or ()):
                print(f"NOTE {CODEX_HOOKS_TRUST_CODE} Codex runs the new hooks once you trust them: open Codex here and run /hooks.", file=sys.stderr)
            changed = sum(1 for f in plan.files if f.action != "unchanged")
            print(tr("{prefix}{changed} file(s) to write, {value} unchanged.").format(prefix=prefix, changed=changed, value=len(plan.files) - changed))
            for warning in plan.warnings:
                print(f"WARNING {warning}", file=sys.stderr)
            return 0

        if action == "list":
            entries, skipped = list_entries(root, harness_ids, TEMPLATES_DIR, scope=scope, only=only)
            overlaps = _warn_folder_overlaps(harness_ids) if scope == "project" else []
            if as_json:
                payload = {
                    "schema_version": 1,
                    "command": "list",
                    "harnesses": list(harness_ids),
                    "shortcuts": [
                        {"harness": e.harness, "shortcut": e.shortcut,
                         "path": _display_shortcut_path(root, e.path, scope), "state": e.state}
                        for e in entries
                    ],
                    "skipped": _skipped_json(skipped),
                }
                if overlaps:
                    payload["warnings"] = [o.to_dict() for o in overlaps]
                print(json.dumps(payload, indent=2, ensure_ascii=False))
                return 0
            for e in entries:
                print(f"{e.state:<10} {e.harness:<12} {_display_shortcut_path(root, e.path, scope)}")
            for s in skipped:
                print(tr("skipped    {shortcut}: {code} {reason}").format(shortcut=s.shortcut, code=s.code, reason=s.reason))
            return 0

        # remove
        from rapid_os.adapters import agent_hooks

        hooks_plans = _plan_agent_hooks("remove", harness_ids) if getattr(args, "hooks", False) else None
        entries = plan_removal(root, harness_ids, TEMPLATES_DIR, scope=scope, only=only)
        removed = () if dry_run else apply_removal(root, entries)
        if hooks_plans is not None and not dry_run:
            for hooks_plan in hooks_plans:
                agent_hooks.apply_plan(CURRENT_DIR, hooks_plan)
        warnings = [
            f"RAPID1317 {_display_shortcut_path(root, e.path, scope)} has no generated marker; left untouched."
            for e in entries if e.action == "skip_unmarked"
        ]
        if as_json:
            payload = {
                "schema_version": 1,
                "command": "remove",
                "dry_run": dry_run,
                "harnesses": list(harness_ids),
                "files": [
                    {"path": _display_shortcut_path(root, e.path, scope), "shortcut": e.shortcut,
                     "harnesses": list(e.harnesses), "action": e.action}
                    for e in entries
                ],
                "warnings": warnings,
            }
            if hooks_plans is not None:
                payload["hooks"] = [p.to_dict() for p in hooks_plans]
            print(json.dumps(payload, indent=2, ensure_ascii=False))
            return 0
        prefix = "[dry-run] " if dry_run else ""
        for e in entries:
            if e.action != "absent":
                print(f"{prefix}{e.action:<13} {_display_shortcut_path(root, e.path, scope)}")
        for hooks_plan in hooks_plans or ():
            if hooks_plan.action != "absent":
                print(f"{prefix}{hooks_plan.action:<13} {hooks_plan.path.as_posix()} [hooks: {', '.join(hooks_plan.events)}]")
        print(tr("{prefix}{value} file(s) to remove.").format(prefix=prefix, value=sum(1 for e in entries if e.action == 'remove')))
        for warning in warnings:
            print(f"WARNING {warning}", file=sys.stderr)
        return 0
    except ShortcutError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)


def _extras_install(names, harness_ids, *, dry_run, home, templates_dir, out):
    """Install the named extras for the user; returns (files, warnings, commands) for the report."""
    from rapid_os.adapters import extras

    files, warnings, commands = [], [], []
    if "ponytail" in names:
        bundle = extras.load_ponytail(templates_dir)
        supported, unsupported = extras.ponytail_harnesses(harness_ids)
        warnings.extend(extras.unsupported_ponytail_warning(h) for h in unsupported)
        planned, plan_warnings = extras.plan_ponytail(home, supported, bundle)
        warnings.extend(plan_warnings)
        if not dry_run:
            extras.apply_ponytail(home, planned)
        files.extend(planned)
    if "codegraph" in names:
        pin = extras.load_codegraph_pin(templates_dir)
        targets, without = extras.codegraph_targets(pin, harness_ids)
        warnings.extend(f"{extras.EXTRA_REQUEST_CODE} codegraph: no target for {h}; skipped." for h in without)
        if targets:
            npm = extras.resolve_npm()
            codegraph = extras.resolve_codegraph(npm_prefix=extras.npm_global_prefix(npm) if npm else None)
            if extras.codegraph_version(codegraph) == pin.version:
                # Reinstalling the same version fails on Windows while an agent runs the CodeGraph MCP server
                # (its files are locked), and changes nothing anyway.
                print(tr("CodeGraph {version} is already installed; npm install is skipped.").format(version=pin.version), file=out)
            else:
                if npm is None and not dry_run:
                    raise extras.ExtrasError(
                        "RAPID906", tr((
                            "CodeGraph is installed with npm and Node.js/npm is not available: install Node.js (LTS) "
                            "and run the command again."
                        ))
                    )
                npm_argv = extras.npm_install_argv(npm or "npm", pin)
                commands.append(npm_argv)
                codegraph = None
                if not dry_run:
                    print(f"$ {' '.join(npm_argv)}", file=out)
                    extras.run_codegraph_step(npm_argv, "npm install")
                    codegraph = extras.resolve_codegraph(npm_prefix=extras.npm_global_prefix(npm))
            if dry_run:
                commands.append(extras.codegraph_install_argv(codegraph or "codegraph", targets))
            else:
                if codegraph is None:
                    raise extras.ExtrasError(
                        extras.CODEGRAPH_FAILED_CODE,
                        "npm installed CodeGraph but 'codegraph' is not on the PATH: open a new terminal (or add npm's "
                        "global folder, 'npm prefix -g', to the PATH) and run the command again.",
                    )
                install_argv = extras.codegraph_install_argv(codegraph, targets)
                commands.append(install_argv)
                print(f"$ {' '.join(install_argv)}", file=out)
                extras.run_codegraph_step(install_argv, "codegraph install")
    return files, warnings, commands


def extras_command(args):
    """Execute rapid extras list|install|remove|use (third-party tools installed only when asked)."""
    from rapid_os.adapters import extras
    from rapid_os.adapters.shortcut_installer import ShortcutError, apply_removal, resolve_harness_ids

    action = getattr(args, "extras_action", None)
    if not action:
        print(tr("{EXTRA_REQUEST_CODE} An extras subcommand is required (list, install, remove, use).").format(EXTRA_REQUEST_CODE=extras.EXTRA_REQUEST_CODE), file=sys.stderr)
        sys.exit(1)
    as_json = getattr(args, "json", False)
    dry_run = getattr(args, "dry_run", False)
    home = Path.home()
    prefix = "[dry-run] " if dry_run else ""

    def shown(relative):
        return _display_shortcut_path(home, relative, "global")

    try:
        if action == "list":
            harness_ids = resolve_harness_ids(getattr(args, "harness", None) or DEFAULT_AGENT_REGISTRY.ids(), None)
            bundle = extras.load_ponytail(TEMPLATES_DIR)
            pin = extras.load_codegraph_pin(TEMPLATES_DIR)
            npm = extras.resolve_npm()
            codegraph = extras.resolve_codegraph(npm_prefix=extras.npm_global_prefix(npm) if npm else None)
            version = extras.codegraph_version(codegraph)
            cli_state = "missing" if version is None else ("installed" if version == pin.version else "outdated")
            rows = []
            for harness_id in harness_ids:
                rows.append({"extra": "ponytail", "harness": harness_id,
                             "state": extras.ponytail_state(home, harness_id, bundle)})
                registered = extras.codegraph_registered(home, harness_id) if harness_id in pin.targets else None
                rows.append({"extra": "codegraph", "harness": harness_id,
                             "state": "unchecked" if registered is None else ("registered" if registered else "missing")})
            if as_json:
                print(json.dumps({
                    "schema_version": 1, "command": "list",
                    "ponytail": {"commit": bundle.commit},
                    "codegraph": {"version": pin.version, "installed_version": version, "cli": cli_state},
                    "entries": rows,
                }, indent=2, ensure_ascii=False))
                return 0
            print(tr("ponytail  (bundled copy, commit {value})").format(value=bundle.commit[:12]))
            for row in rows:
                if row["extra"] == "ponytail":
                    print(f"  {row['state']:<11} {row['harness']}")
            print(tr("codegraph (pinned version {version}; CLI: {cli_state}{value})").format(version=pin.version, cli_state=cli_state, value=f' {version}' if version else ''))
            for row in rows:
                if row["extra"] == "codegraph":
                    print(f"  {row['state']:<11} {row['harness']}")
            return 0

        names = extras.validate_extra_names(getattr(args, "names", None))

        if action == "use":
            if in_rapid_home() or not CONFIG_FILE.is_file():
                raise extras.ExtrasError(
                    extras.EXTRA_REQUEST_CODE,
                    tr((
                        "'rapid extras use' writes the project's .rapid-os/config.json: run it in a Rapid OS project "
                        "(after 'rapid init' or 'rapid setup')."
                    )),
                )
            config = load_project_config(CONFIG_FILE, strict=True)
            off = getattr(args, "off", False)
            updated, notes = extras.sync_project(
                config, CURRENT_DIR, home, TEMPLATES_DIR, discover=False,
                enable=() if off else names, disable=names if off else (),
            )
            chosen = list(extras.project_extras(updated))
            changed = updated != config
            if changed:
                save_project_config(updated, PROJECT_RAPID_DIR, CONFIG_FILE)
                quiet = contextlib.redirect_stdout(sys.stderr) if as_json else contextlib.nullcontext()
                with quiet:
                    regenerate_context()
            if as_json:
                print(json.dumps({"schema_version": 1, "command": "use", "extras": chosen, "changed": changed,
                                  "notes": notes}, indent=2, ensure_ascii=False))
            else:
                listed = ", ".join(chosen) if chosen else tr("none")
                print(tr("Project extras: {listed}.").format(listed=listed) + (tr(" Agent files regenerated.") if changed else tr(" No changes.")))
                for note in notes:
                    print(note)
            return 0

        if not getattr(args, "harness", None):
            raise ShortcutError("RAPID1312", "Pass --harness <id> (repeatable): extras install for your user, not for a project.")
        harness_ids = resolve_harness_ids(args.harness, None)

        if action == "install":
            files, warnings, commands = _extras_install(
                names, harness_ids, dry_run=dry_run, home=home, templates_dir=TEMPLATES_DIR,
                out=sys.stderr if as_json else sys.stdout,
            )
            if not dry_run:
                _sync_installed_extras(harness_ids)
            if as_json:
                print(json.dumps({
                    "schema_version": 1, "command": "install", "dry_run": dry_run, "extras": list(names),
                    "harnesses": list(harness_ids),
                    "files": [{"path": shown(f.path), "skill": f.shortcut, "harnesses": list(f.harnesses),
                               "action": f.action} for f in files],
                    "commands": commands, "warnings": warnings,
                }, indent=2, ensure_ascii=False))
                return 0
            for planned in files:
                print(f"{prefix}{planned.action:<9} {shown(planned.path)} [{','.join(planned.harnesses)}]")
            if dry_run:
                for argv in commands:
                    print(f"{prefix}$ {' '.join(argv)}")
            for warning in warnings:
                print(f"WARNING {warning}", file=sys.stderr)
            if "codegraph" in names and not dry_run and commands:
                print(tr("CodeGraph registered. Restart the agent. Run 'rapid setup finish' in other configured projects."))
            if "ponytail" in names and not dry_run:
                print(tr("ponytail installed. Run 'rapid setup finish' to refresh other configured projects."))
            return 0

        # remove
        entries, warnings, commands = [], [], []
        if "ponytail" in names:
            bundle = extras.load_ponytail(TEMPLATES_DIR)
            supported, _unsupported = extras.ponytail_harnesses(harness_ids)
            entries = list(extras.plan_ponytail_removal(home, supported, bundle))
            if not dry_run:
                apply_removal(home, entries)
            warnings.extend(
                f"RAPID1317 {shown(e.path)} has no rapid extras marker; left untouched." for e in entries if e.action == "skip_unmarked"
            )
        if "codegraph" in names:
            pin = extras.load_codegraph_pin(TEMPLATES_DIR)
            targets, _without = extras.codegraph_targets(pin, harness_ids)
            npm = extras.resolve_npm()
            codegraph = extras.resolve_codegraph(npm_prefix=extras.npm_global_prefix(npm) if npm else None)
            if targets and codegraph is None:
                warnings.append(f"{extras.CODEGRAPH_FAILED_CODE} 'codegraph' is not installed: there is no registration to remove.")
            elif targets:
                argv = extras.codegraph_uninstall_argv(codegraph, targets)
                commands.append(argv)
                if not dry_run:
                    extras.run_codegraph_step(argv, "codegraph uninstall")
        # Removal is user-scoped. Keep shared project rules and indexes untouched.
        if as_json:
            print(json.dumps({
                "schema_version": 1, "command": "remove", "dry_run": dry_run, "extras": list(names),
                "harnesses": list(harness_ids),
                "files": [{"path": shown(e.path), "skill": e.shortcut, "harnesses": list(e.harnesses),
                           "action": e.action} for e in entries],
                "commands": commands, "warnings": warnings,
            }, indent=2, ensure_ascii=False))
            return 0
        for e in entries:
            if e.action != "absent":
                print(f"{prefix}{e.action:<13} {shown(e.path)}")
        for argv in commands:
            print(f"{prefix}$ {' '.join(argv)}")
        if "codegraph" in names:
            print(tr("The npm package is still installed; to remove it: npm uninstall -g @colbymchenry/codegraph"))
        for warning in warnings:
            print(f"WARNING {warning}", file=sys.stderr)
        return 0
    except ShortcutError as exc:
        if as_json:
            print(json.dumps({"schema_version": 1, "ok": False, "error": str(exc)}, indent=2, ensure_ascii=False))
        else:
            print(str(exc), file=sys.stderr)
        sys.exit(1)
    except ProjectConfigError as exc:
        print(f"RAPID303 {exc}", file=sys.stderr)
        sys.exit(1)


def create_parser():
    parser = argparse.ArgumentParser(
        prog="rapid",
        description=(
            f"Rapid OS {__version__} — Deterministic project intelligence, task-aware context compilation, "
            "spec governance, execution contracts, harness capabilities, and behavioral evaluations."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"Rapid OS {__version__}",
        help="Print the Rapid OS version and exit.",
    )
    subparsers = parser.add_subparsers(dest="command")

    init = subparsers.add_parser(
        "init",
        help="Initialize .rapid-os/ standards and agent context files (writes state).",
        description="Initialize .rapid-os/ standards, config.json, and agent instruction files in the current directory (writes state with .bak backups).",
    )
    init.add_argument("--stack", help="Explicit stack template name (overrides scanner suggestion).")
    init.add_argument(
        "--archetype",
        type=str.lower,
        choices=list(SUPPORTED_ARCHETYPES),
        help="Engineering archetype: prototype, mvp or corporate.",
    )
    init.add_argument("--topology", help="Explicit topology template name (e.g. fullstack-separated, microservices).")
    init.add_argument("--agents", help="Comma-separated agent names or numeric options (e.g. cursor,claude or 1,2).")
    init.add_argument(
        "-y",
        "--yes",
        dest="yes",
        action="store_true",
        help="Accept default values without interactive prompting and skip business rules import.",
    )
    init.add_argument("--test-command", dest="test_command", help="Explicit test command string to store in config (e.g. 'python -m pytest').")
    init.add_argument("--no-scan", action="store_true", help="Skip local project scanner during initialization.")
    init.add_argument(
        "--hooks",
        action="store_true",
        help="Also install the Rapid OS hooks of the selected agents; independent of --shortcuts.",
    )
    init.add_argument(
        "--shortcuts",
        action="store_true",
        help="Install the /rapid-<mode> shortcuts for the selected agents without asking (writes state).",
    )
    init.add_argument(
        "--business-file",
        dest="business_file",
        metavar="PATH",
        help="Import this file as docs/BUSINESS_RULES.md, provided by a person and stored as is (writes state).",
    )
    init.add_argument(
        "--skip-docs",
        dest="skip_docs",
        action="store_true",
        help="Skip the project documents (brief, business rules, data model, architecture) instead of leaving them pending.",
    )

    scan = subparsers.add_parser(
        "scan",
        help="Scan repository and build deterministic ProjectModel (read-only unless --write).",
        description="Scan the current repository and emit normalized ProjectFact records. Read-only unless --write is passed to persist .rapid-os/project.json.",
    )
    scan.add_argument("--json", action="store_true", help="Emit pure ProjectModel JSON on stdout.")
    scan.add_argument("--write", action="store_true", help="Persist .rapid-os/project.json snapshot (with backup).")
    scan.add_argument("--verbose", action="store_true", help="Include per-fact evidence provenance in text output.")

    context = subparsers.add_parser(
        "context",
        help="Compile task-specific, budgeted context with provenance (read-only).",
        description="Compile task-relevant context from ProjectModel, standards, and ready specs. Always read-only (never writes files).",
    )
    context.add_argument("action", choices=["compile"], nargs="?", help="Optional explicit 'compile' action.")
    context.add_argument("--mode", default="general", help="Task mode: feature, bugfix, refactor, hardening, research, deploy, or general.")
    context.add_argument("--harness", help="Target harness identifier (e.g. codex, claude, cursor, vscode, antigravity, opencode, pi).")
    context.add_argument("--objective", help="Task objective for relevance ranking.")
    context.add_argument("--max-chars", type=int, help="Maximum character budget for compiled Markdown.")
    context.add_argument("--constraint", action="append", help="Explicit task constraint (repeatable).")
    context.add_argument("--tag", action="append", help="Task tag for source selection (repeatable).")
    context.add_argument("--path", action="append", help="Affected relative path (repeatable).")
    context.add_argument("--spec", help="Ready spec ID from .rapid-os/specs/<id>/ to include.")
    context.add_argument("--spec-revision", type=int, help="Pinned spec revision number.")
    context.add_argument("--json", action="store_true", help="Emit pure CompiledContext JSON on stdout.")
    context.add_argument("--manifest", action="store_true", help="Print human-readable ContextManifest summary.")

    spec = subparsers.add_parser(
        "spec",
        help="Manage Spec Registry v3 in .rapid-os/specs/ (list/show read-only; create/revise/status/export-legacy write).",
        description=(
            "Manage immutable multi-spec revisions under .rapid-os/specs/<spec-id>/. "
            "Read-only actions: list, show. State-writing actions: create, revise, status, export-legacy."
        ),
    )
    spec_subparsers = spec.add_subparsers(dest="spec_action")

    spec_create = spec_subparsers.add_parser(
        "create",
        help="Create a new spec and revision r1 (writes .rapid-os/specs/<id>/).",
        description="Create a new spec record and immutable revision 0001 under .rapid-os/specs/<spec-id>/ (writes state).",
    )
    _add_spec_authoring_arguments(spec_create, is_create=True)

    spec_list = spec_subparsers.add_parser(
        "list",
        help="List registered specs in deterministic ID order (read-only).",
        description="List registered specs from .rapid-os/specs/ in deterministic ID order (read-only).",
    )
    spec_list.add_argument(
        "--status",
        choices=["draft", "ready", "archived"],
        help="Filter specs by authoring status.",
    )
    spec_list.add_argument("--json", action="store_true", help="Emit pure JSON output on stdout.")

    spec_show = spec_subparsers.add_parser(
        "show",
        help="Show a spec and its current or pinned revision (read-only).",
        description="Display a spec record and revision details without modifying any files (read-only).",
    )
    spec_show.add_argument("spec_id", help="Spec identifier.")
    spec_show.add_argument("--revision", type=int, help="Specific revision number (defaults to current_revision).")
    spec_show.add_argument("--json", action="store_true", help="Emit pure JSON output on stdout.")

    spec_revise = spec_subparsers.add_parser(
        "revise",
        help="Create next immutable spec revision and reset status to draft (writes state).",
        description="Create immutable revision current_revision + 1 and reset spec status to draft (writes state).",
    )
    spec_revise.add_argument("spec_id", help="Spec identifier to revise.")
    _add_spec_authoring_arguments(spec_revise, is_create=False)

    spec_status = spec_subparsers.add_parser(
        "status",
        help="Transition spec authoring status: draft, ready, or archived (writes state).",
        description="Transition a spec's authoring lifecycle status in .rapid-os/specs/<id>/spec.json (writes state).",
    )
    spec_status.add_argument("spec_id", help="Spec identifier.")
    spec_status.add_argument("status", help="Target status: draft, ready, or archived.")
    spec_status.add_argument("--json", action="store_true", help="Emit pure JSON output on stdout.")

    spec_export = spec_subparsers.add_parser(
        "export-legacy",
        help="Export a spec revision to root SPECS.md, TASKS.md, and ACCEPTANCE.md (writes state).",
        description="Export a spec revision to legacy root SPECS.md, TASKS.md, and ACCEPTANCE.md files with .bak backups (writes state).",
    )
    spec_export.add_argument("spec_id", help="Spec identifier to export.")
    spec_export.add_argument("--revision", type=int, help="Specific revision number to export.")

    policy = subparsers.add_parser(
        "policy",
        help="Inspect or initialize Execution Policy in .rapid-os/policy.json (show read-only; init writes).",
        description=(
            "Inspect the active execution policy or initialize .rapid-os/policy.json. "
            "Read-only actions: show. State-writing actions: init."
        ),
    )
    policy_subparsers = policy.add_subparsers(dest="policy_action")

    policy_show = policy_subparsers.add_parser(
        "show",
        help="Show effective execution policy and digest (read-only).",
        description="Display the active execution policy (default or .rapid-os/policy.json) without modifying files (read-only).",
    )
    policy_show.add_argument("--json", action="store_true", help="Emit pure JSON output on stdout.")

    policy_init = policy_subparsers.add_parser(
        "init",
        help="Write default .rapid-os/policy.json without overwriting existing files (writes state).",
        description="Initialize .rapid-os/policy.json with default execution policy rules (writes state; never overwrites).",
    )
    policy_init.add_argument("--json", action="store_true", help="Emit pure JSON output on stdout.")

    run = subparsers.add_parser(
        "run",
        help="Manage Execution Contracts & Run State Ledger in .rapid-os/runs/ (list/show read-only; create/status/task/gate write).",
        description=(
            "Create immutable ExecutionContract snapshots and append-only RunState revisions under .rapid-os/runs/<run-id>/. "
            "Read-only actions: list, show. State-writing actions: create, status, task, gate."
        ),
    )
    run_subparsers = run.add_subparsers(dest="run_action")

    run_create = run_subparsers.add_parser(
        "create",
        help="Create a governed Run bound to a ready Spec revision (writes .rapid-os/runs/<run-id>/).",
        description="Evaluate policy, compile context, and persist an immutable ExecutionContract and initial RunState s1 (writes state).",
    )
    run_create.add_argument("--spec", help="Ready spec identifier to bind.")
    run_create.add_argument("--spec-revision", dest="spec_revision", type=int, help="Pinned spec revision number.")
    run_create.add_argument("--id", dest="run_id", help="Explicit run identifier (defaults to <spec>-r<rev>-run-<NNN>).")
    run_create.add_argument(
        "--harness",
        default=None,
        help="Target harness identifier bound to the contract (default: auto-detected, fallback cursor).",
    )
    run_create.add_argument("--classification", help="Optional classification override (cannot downgrade policy).")
    run_create.add_argument("--risk", help="Optional risk level override (cannot downgrade policy).")
    run_create.add_argument("--json", action="store_true", help="Emit pure JSON output on stdout.")

    run_list = run_subparsers.add_parser(
        "list",
        help="List registered runs in deterministic ID order (read-only).",
        description="List runs from .rapid-os/runs/ in deterministic ID order without modifying files (read-only).",
    )
    run_list.add_argument("--status", help="Filter runs by current RunStatus.")
    run_list.add_argument("--json", action="store_true", help="Emit pure JSON output on stdout.")

    run_show = run_subparsers.add_parser(
        "show",
        help="Show a run's contract, tasks, gates, and state (read-only).",
        description="Display a run record, immutable contract, and current or historical state revision (read-only).",
    )
    run_show.add_argument("run_id", help="Run identifier.")
    run_show.add_argument("--state-revision", dest="state_revision", type=int, help="Historical state revision to inspect.")
    run_show.add_argument("--json", action="store_true", help="Emit pure JSON output on stdout.")

    run_status = run_subparsers.add_parser(
        "status",
        help="Append a new state revision transitioning run lifecycle status (writes state).",
        description="Append a new RunState snapshot transitioning run status (active, blocked, finished, failed, cancelled) (writes state).",
    )
    run_status.add_argument("run_id", help="Run identifier.")
    run_status.add_argument("status", help="Target run status: active, blocked, finished, failed, or cancelled.")
    run_status.add_argument("--reason", help="Optional reason for the transition.")
    run_status.add_argument("--json", action="store_true", help="Emit pure JSON output on stdout.")

    run_task = run_subparsers.add_parser(
        "task",
        help="Append a new state revision transitioning a task status (writes state).",
        description="Append a new RunState snapshot transitioning a task (T001, ...) while the run is active (writes state).",
    )
    run_task.add_argument("run_id", help="Run identifier.")
    run_task.add_argument("task_id", help="Task identifier (e.g. T001).")
    run_task.add_argument("status", help="Target task status: in_progress, done, blocked, or skipped.")
    run_task.add_argument("--reason", help="Optional reason for the task transition.")
    run_task.add_argument("--json", action="store_true", help="Emit pure JSON output on stdout.")

    run_gate = run_subparsers.add_parser(
        "gate",
        help="Append a new state revision acknowledging or waiving a gate (writes state).",
        description="Append a new RunState snapshot acknowledging or waiving a required gate (writes state).",
    )
    run_gate.add_argument("run_id", help="Run identifier.")
    run_gate.add_argument("gate_id", help="Gate identifier (e.g. gate.baseline, gate.tests).")
    run_gate.add_argument("disposition", help="Target gate disposition: acknowledged or waived.")
    run_gate.add_argument("--reason", help="Reason (required when waiving a gate).")
    run_gate.add_argument("--json", action="store_true", help="Emit pure JSON output on stdout.")

    harness = subparsers.add_parser(
        "harness",
        help="Manage Harness Capability Registry & Lock (list/show/resolve read-only; init/lock write).",
        description=(
            "Inspect harness capability profiles, initialize project profile overrides in .rapid-os/harnesses/, "
            "write .rapid-os/capabilities.lock, and resolve contract compatibility. "
            "Read-only actions: list, show, resolve. State-writing actions: init, lock."
        ),
    )
    harness_subparsers = harness.add_subparsers(dest="harness_action")

    harness_list = harness_subparsers.add_parser(
        "list",
        help="List active harness profiles in deterministic ID order (read-only).",
        description="List built-in and project-overridden harness capability profiles (read-only).",
    )
    harness_list.add_argument("--json", action="store_true", help="Emit pure JSON output on stdout.")

    harness_show = harness_subparsers.add_parser(
        "show",
        help="Show an active harness profile and capability declarations (read-only).",
        description="Display a resolved HarnessProfile, its source provenance, and capability statuses (read-only).",
    )
    harness_show.add_argument("harness_id", help="Harness identifier (e.g. codex, claude, cursor).")
    harness_show.add_argument("--json", action="store_true", help="Emit pure JSON output on stdout.")

    harness_init = harness_subparsers.add_parser(
        "init",
        help="Materialize a built-in harness profile to .rapid-os/harnesses/<id>.json (writes state).",
        description="Write a customizable project harness profile to .rapid-os/harnesses/<id>.json without overwriting existing files (writes state).",
    )
    harness_init.add_argument("harness_id", help="Built-in harness identifier to copy.")
    harness_init.add_argument("--json", action="store_true", help="Emit pure JSON output on stdout.")

    harness_lock = harness_subparsers.add_parser(
        "lock",
        help="Write deterministic .rapid-os/capabilities.lock snapshot (writes state).",
        description="Persist a deterministic .rapid-os/capabilities.lock snapshot of all active harness profiles (writes state).",
    )
    harness_lock.add_argument("--json", action="store_true", help="Emit pure JSON output on stdout.")

    harness_resolve = harness_subparsers.add_parser(
        "resolve",
        help="Resolve an ExecutionContract's required capabilities against its harness profile (read-only).",
        description="Evaluate a run's ExecutionContract against the active or locked HarnessProfile without mutating the run (read-only).",
    )
    harness_resolve.add_argument("--run", dest="run", help="Run identifier whose ExecutionContract is evaluated.")
    harness_resolve.add_argument("--locked", action="store_true", help="Resolve against .rapid-os/capabilities.lock.")
    harness_resolve.add_argument("--require", action="append", help="Extra additive canonical capability ID (repeatable).")
    harness_resolve.add_argument(
        "--require-compatible",
        dest="require_compatible",
        action="store_true",
        help="Exit non-zero (RAPID1110) unless compatibility status is 'compatible'.",
    )
    harness_resolve.add_argument("--json", action="store_true", help="Emit pure CapabilityResolution JSON on stdout.")

    evidence = subparsers.add_parser(
        "evidence",
        help="Manage immutable RunEvidence & SHA-256 artifacts (list/show/verify read-only; add writes).",
        description=(
            "Ingest, inspect, and verify append-only RunEvidence records and copied artifacts under .rapid-os/evidence/<run-id>/. "
            "Read-only actions: list, show, verify. State-writing actions: add."
        ),
    )
    evidence_subparsers = evidence.add_subparsers(dest="evidence_action")

    evidence_list = evidence_subparsers.add_parser(
        "list",
        help="List verified evidence records for a run (read-only).",
        description="List recorded RunEvidence items (E001..E00N) and evidence_set_digest for a run (read-only).",
    )
    evidence_list.add_argument("--run", dest="run", help=DEFAULT_RUN_HELP)
    evidence_list.add_argument("--json", action="store_true", help="Emit pure JSON output on stdout.")

    evidence_show = evidence_subparsers.add_parser(
        "show",
        help="Show a single verified evidence record and its artifacts (read-only).",
        description="Display a RunEvidence record, bindings, payload, and copied artifacts (read-only).",
    )
    evidence_show.add_argument("--run", dest="run", required=True, help="Target run identifier.")
    evidence_show.add_argument("evidence_id", help="Evidence identifier (e.g. E001).")
    evidence_show.add_argument("--json", action="store_true", help="Emit pure JSON output on stdout.")

    evidence_add = evidence_subparsers.add_parser(
        "add",
        help="Ingest a new append-only RunEvidence record and copy artifacts (writes state).",
        description="Validate and append a new RunEvidence record and SHA-256 verified artifacts under .rapid-os/evidence/<run-id>/ (writes state).",
    )
    evidence_add.add_argument("--run", dest="run", required=True, help="Target run identifier.")
    evidence_add.add_argument("--input", dest="input", required=True, help="Path to authoring evidence JSON file.")
    evidence_add.add_argument("--json", action="store_true", help="Emit pure RunEvidence JSON on stdout.")

    evidence_verify = evidence_subparsers.add_parser(
        "verify",
        help="Verify all evidence records, bindings, sequence continuity, and artifact digests (read-only).",
        description="Verify integrity of all RunEvidence records and copied artifacts for a run (read-only).",
    )
    evidence_verify.add_argument("--run", dest="run", help=DEFAULT_RUN_HELP)
    evidence_verify.add_argument("--json", action="store_true", help="Emit pure JSON output on stdout.")

    eval_parser = subparsers.add_parser(
        "eval",
        help="Run deterministic Behavioral Evals (list/show and default run are read-only; run --write persists).",
        description=(
            "Evaluate a run's ExecutionContract, RunState, and verified RunEvidence set against the BehavioralRuleset. "
            "Read-only actions: list, show, and 'run' without --write. State-writing action: 'run --write'."
        ),
    )
    eval_subparsers = eval_parser.add_subparsers(dest="eval_action")

    eval_run = eval_subparsers.add_parser(
        "run",
        help="Evaluate a run deterministically (read-only unless --write is passed).",
        description="Evaluate a run's lifecycle, tasks, gates, and observable capabilities. Read-only unless --write is passed.",
    )
    eval_run.add_argument("--run", dest="run", required=True, help="Target run identifier.")
    eval_run.add_argument("--ruleset", type=int, choices=[1, 2, 3, 4, 5, 6], default=None, help="Behavioral ruleset version to evaluate (1 to 6; defaults to the one the run was created with).")
    eval_run.add_argument("--require", action="append", help="Extra additive canonical capability ID to evaluate (repeatable).")
    eval_run.add_argument("--write", action="store_true", help="Persist append-only EvaluationReport under .rapid-os/evals/<run-id>/reports/.")
    eval_run.add_argument(
        "--require-pass",
        dest="require_pass",
        action="store_true",
        help="Exit non-zero (RAPID1225 on unverified, RAPID1226 on fail) unless verdict is pass or pass_with_waivers.",
    )
    eval_run.add_argument("--json", action="store_true", help="Emit pure EvaluationReport JSON on stdout.")

    eval_list = eval_subparsers.add_parser(
        "list",
        help="List persisted EvaluationReport snapshots for a run (read-only).",
        description="List persisted EvaluationReport files (0001.json, ...) for a run with staleness status (read-only).",
    )
    eval_list.add_argument("--run", dest="run", required=True, help="Target run identifier.")
    eval_list.add_argument("--json", action="store_true", help="Emit pure JSON output on stdout.")

    eval_show = eval_subparsers.add_parser(
        "show",
        help="Show the latest or pinned persisted EvaluationReport (read-only).",
        description="Load, replay-verify, and display a persisted EvaluationReport for a run (read-only).",
    )
    eval_show.add_argument("--run", dest="run", help=DEFAULT_RUN_HELP)
    eval_show.add_argument("--revision", type=int, help="Specific report revision number (defaults to latest).")
    eval_show.add_argument("--json", action="store_true", help="Emit pure EvaluationReport JSON on stdout.")

    skill = subparsers.add_parser(
        "skill",
        help="List or install local/remote agent skills (list read-only; install/add write).",
        description="Manage local skill templates or remote community skills via npx.",
    )
    skill.add_argument("action", choices=["list", "install", "add"], nargs="?", help="Action: list, install, or add.")
    skill.add_argument("name", nargs="?", help="Template name or remote package reference.")

    scope = subparsers.add_parser(
        "scope",
        help="Legacy singleton SPECS.md/TASKS.md/ACCEPTANCE.md wizard (--register adds to v3 Spec Registry).",
        description="Interactive legacy scope wizard that writes SPECS.md, TASKS.md, and ACCEPTANCE.md (and optionally registers in .rapid-os/specs/).",
    )
    scope.add_argument("--register", action="store_true", help="Also register the authored spec in .rapid-os/specs/.")
    scope.add_argument("--spec-id", dest="spec_id", help="Explicit spec ID when --register is used.")
    scope.add_argument("--status", choices=["draft", "ready"], help="Initial status when --register is used.")

    deploy = subparsers.add_parser(
        "deploy",
        help="Deployment: platform templates, and recommend/scaffold/verify for a deploy run. Never deploys.",
        description=(
            "rapid deploy <target> prints the platform guide in the language in effect (read-only). "
            "rapid deploy recommend ranks deployment options for this repository (read-only). "
            "rapid deploy scaffold writes the deploy run's files into its workspace, never overwriting one. "
            "rapid deploy verify checks them (exit 1 when a check fails). Rapid OS never deploys."
        ),
    )
    deploy.add_argument(
        "target", nargs="?",
        help="Platform (same as --target), or one of: recommend, scaffold, verify.",
    )
    deploy.add_argument(
        "--target",
        dest="target_option",
        help="Platform: aws, azure, gcp, vercel, netlify, cloudflare, firebase-hosting, render, railway, dokploy, desktop, or the stores with eas or fastlane.",
    )
    deploy.add_argument(
        "--profile", choices=["prototype", "mvp", "corporate"],
        help="recommend: deploy profile (default: from the setup archetype).",
    )
    deploy.add_argument(
        "--needs",
        help="recommend: comma-separated needs the code has (long-running, websockets, local-files, native-modules).",
    )
    deploy.add_argument("--json", action="store_true", help="recommend/scaffold/verify: print JSON.")

    vision = subparsers.add_parser(
        "vision",
        help="Copy a visual reference image to references/ and update VISION_CONTEXT.md (writes state).",
        description="Copy an image into references/, append its description to references/VISION_CONTEXT.md, and regenerate agent contexts.",
    )
    vision.add_argument("path", nargs="?", help="Path to reference image file.")

    mcp = subparsers.add_parser(
        "mcp",
        help="Generate editor-specific MCP configuration file (writes state).",
        description="Render and write editor-specific MCP server configuration with backup protection.",
    )
    mcp.add_argument(
        "--ide",
        help=f"Target editor ({', '.join(SUPPORTED_MCP_IDES)}), a comma-separated list of them, or 'all' "
        "(the project's agents in .rapid-os/config.json).",
    )
    mcp.add_argument(
        "--scope",
        choices=["project", "global"],
        help="Target configuration scope. With several editors and no --scope, each takes its project file "
        "(Antigravity, its global one).",
    )

    refine = subparsers.add_parser(
        "refine",
        help="Print an AI refinement prompt for a standards file (read-only).",
        description="Read a markdown/text file and print a structured refinement prompt to stdout (read-only).",
    )
    refine.add_argument("file", help="Path to the file to refine.")

    subparsers.add_parser(
        "prompt",
        help="Generate a starter/refactor prompt from project standards (legacy read-only workflow).",
        description="Generate a copyable starter or refactor system prompt from .rapid-os/standards/ (read-only).",
    )

    validate = subparsers.add_parser(
        "validate",
        help="Validate project standards, config, and all v3 registries (read-only).",
        description="Validate templates, standards, config.json, and all Rapid OS v3 registries without modifying files (read-only).",
    )
    validate.add_argument("--json", action="store_true", help="Emit pure ValidationReport JSON on stdout.")
    validate.add_argument("--strict", action="store_true", help="Treat warnings as non-zero exit errors.")

    doctor = subparsers.add_parser(
        "doctor",
        help="Diagnose local Rapid OS installation, paths, and current project health (read-only).",
        description="Inspect resolved paths, template availability, optional Node/npx, and current project state (read-only).",
    )
    doctor.add_argument("--json", action="store_true", help="Emit pure ValidationReport JSON on stdout.")
    doctor.add_argument("--strict", action="store_true", help="Treat warnings as non-zero exit errors.")

    config_parser = subparsers.add_parser(
        "config",
        help="Show or set Rapid OS settings: the language of the output (English by default).",
        description=(
            "Show or set the language Rapid OS prints in. Resolution order: the RAPID_LANG environment variable, "
            "'language' in the project's .rapid-os/config.json, 'language' in your user configuration, English."
        ),
    )
    config_subparsers = config_parser.add_subparsers(dest="config_action")
    config_language = config_subparsers.add_parser(
        "language",
        help="Show the language in effect, or set it (en, es).",
        description="Without a value, show the language in effect and where it comes from. With one, store it.",
    )
    config_language.add_argument("value", nargs="?", help="en or es. Omit it to show the language in effect.")
    config_language.add_argument(
        "--project",
        action="store_true",
        help="Store the language in the project's .rapid-os/config.json (for everyone in the project).",
    )
    config_language.add_argument("--json", action="store_true", help="Print the result as JSON.")

    inspect_context = subparsers.add_parser(
        "inspect-context",
        help="Preview assembled v2 project context and included sections (read-only).",
        description="Assemble and preview v2 project standards context without writing agent files (read-only).",
    )
    inspect_context.add_argument("--json", action="store_true", help="Emit pure ContextInspection JSON on stdout.")
    inspect_context.add_argument("--summary", action="store_true", help="Omit full context preview text.")

    subparsers.add_parser(
        "guide",
        help="Show Rapid OS v3 governance workflow and command overview (read-only).",
        description="Print the recommended Rapid OS v3 governance loop and command reference (read-only).",
    )

    # rapid check
    check_p = subparsers.add_parser(
        "check",
        help="Execute verification check and record append-only RunEvidence on success.",
        description="Run test or command argv, save log in scratch/checks/<run-id>/, and record evidence.",
    )
    check_p.add_argument("--task", dest="task", help="Target task identifier (e.g. T001).")
    check_p.add_argument("--gate", dest="gate", help="Target gate identifier (e.g. gate.baseline).")
    check_p.add_argument("--kind", dest="kind", choices=["test", "command", "test_result", "command_result"], help="Evidence kind to produce.")
    check_p.add_argument("--expect", dest="expect", choices=["pass", "fail"], default="pass", help="Expected outcome of check ('pass' or 'fail').")
    check_p.add_argument("--json", action="store_true", help="Emit JSON result on stdout.")
    check_p.add_argument(
        "--accept-test-command",
        metavar="REASON",
        help="Accept, answering y in your own terminal, that this check of gate.tests or gate.baseline runs another command than test_command (RAPID1440); the reason, the argv and the digest of each file argument are recorded. An agent cannot do it.",
    )
    check_p.add_argument(
        "--accept-weak-tests",
        metavar="REASON",
        help="Accept, answering y in your own terminal, the run's tests as they are when the test strength check of gate.tests says they do not prove the change or could not tell (RAPID1467); the run ends at best PASS_WITH_WAIVERS. An agent cannot do it.",
    )
    check_p.add_argument("--reviewer", help="Name recorded with --accept-test-command or --accept-weak-tests (default: git config user.name).")
    check_p.add_argument("argv", nargs=argparse.REMAINDER, help="Command to execute after --. Without it, the project's test_command runs.")

    # rapid task
    task_p = subparsers.add_parser(
        "task",
        help="Manage active run tasks (start, done, skip).",
        description="Transition task status in the active run session.",
    )
    task_sub = task_p.add_subparsers(dest="task_action")

    task_start = task_sub.add_parser("start", help="Mark task as in_progress.")
    task_start.add_argument("task_id", nargs="?", help="Task identifier (defaults to first pending task).")
    task_start.add_argument("--reason", help="Optional transition reason.")
    task_start.add_argument("--json", action="store_true", help="Emit JSON output.")

    task_done = task_sub.add_parser("done", help="Verify with test_command and mark task done.")
    task_done.add_argument("task_id", nargs="?", help="Task identifier (defaults to current in_progress task).")
    task_done.add_argument("--reason", help="Optional transition reason.")
    task_done.add_argument("--no-check", action="store_true",
                           help="Skip optional tests. Mandatory design checks and bugfix reproduction still apply.")
    task_done.add_argument(
        "--accept-reproduction", dest="accept_reproduction", action="store_true",
        help="Bugfix fix task: a person accepts an inconclusive reproduction check (needs --reason, a TTY, and [s/N]).",
    )
    task_done.add_argument("--json", action="store_true", help="Emit JSON output.")

    task_skip = task_sub.add_parser("skip", help="Skip task with mandatory reason.")
    task_skip.add_argument("task_id", help="Task identifier to skip.")
    task_skip.add_argument("--reason", required=True, help="Mandatory reason for skipping the task.")
    task_skip.add_argument("--json", action="store_true", help="Emit JSON output.")

    # rapid start
    start_p = subparsers.add_parser(
        "start",
        help="Start or resume a governed intent workflow session.",
        description="Initialize session, compile or bind spec, evaluate contract, and execute initial baseline check.",
    )
    start_p.add_argument("mode", nargs="?", choices=["feature", "bugfix", "refactor", "hardening", "research", "deploy"], help="Engineering workflow mode (required unless --resume).")
    start_p.add_argument("objective", nargs="?", help="Optional business objective or feature goal.")
    start_p.add_argument("--spec-file", dest="spec_file", help="Path to JSON spec authoring file (or '-' for stdin).")
    start_p.add_argument("--spec", dest="spec", help="Existing ready spec identifier.")
    start_p.add_argument("--from-exploration", dest="from_exploration",
                         help="A closed exploration session (E001): author_spec brings what it learned, and the run is "
                              "linked to it in the journal.")
    start_p.add_argument("--harness", dest="harness", help="Explicit harness override.")
    start_p.add_argument("--resume", action="store_true", help="Resume baseline check and activation on active run.")
    start_p.add_argument(
        "--worktree",
        action="store_true",
        help="When the contract requires an isolated workspace, create a git worktree at ../<repo>-<run-id> on branch rapid/<run-id> (writes state).",
    )
    start_p.add_argument("--json", action="store_true", help="Emit NextAction JSON output.")

    # rapid next
    next_p = subparsers.add_parser(
        "next",
        help="Determine the next deterministic workflow action.",
        description="Compute and print the next action according to active run state, evidence, and playbook rules.",
    )
    next_p.add_argument("--json", action="store_true", help="Emit NextAction JSON output.")

    # rapid finish
    finish_p = subparsers.add_parser(
        "finish",
        help="Complete run, record file changes, acknowledge machine gates, and evaluate.",
        description="Collect git diff file changes, acknowledge satisfied machine gates, evaluate ruleset, and finish run.",
    )
    finish_p.add_argument("--json", action="store_true", help="Emit EvaluationReport or NextAction JSON output.")
    finish_p.add_argument("--merge", action="store_true", help="After a passing verdict, confirm, commit the run worktree, and merge its branch into the current checkout; the worktree remains for you to remove.")
    finish_p.add_argument(
        "--accept-test-command",
        metavar="REASON",
        help="Accept, answering y in your own terminal, that the last test check used another command than the baseline (RAPID1435); the reason is recorded as evidence. An agent cannot do it.",
    )
    finish_p.add_argument("--reviewer", help="Name recorded with --accept-test-command (default: git config user.name).")
    finish_p.add_argument(
        "--no-tick",
        action="store_true",
        help="Do not tick the brief's story (tag story:<ID>) when the run passes; only suggest it.",
    )

    # rapid approve
    approve_p = subparsers.add_parser(
        "approve",
        help="Interactively review and approve or reject a human gate.",
        description="Require interactive TTY confirmation to record user review evidence and acknowledge or reject a gate.",
    )
    approve_p.add_argument("gate_id", nargs="?", help="Target human review gate identifier (e.g. gate.peer-review, gate.final-verification). Omit to list pending human gates.")
    approve_p.add_argument("--reviewer", dest="reviewer", help="Human reviewer name or handle (default: git config user.name, else asked on the terminal).")
    approve_p.add_argument("--reject", action="store_true", help="Reject the gate (review outcome changes_requested); the gate stays FAIL for the rest of the run.")
    approve_p.add_argument("--waive", action="store_true", help="Waive a waivable gate instead of approving it (requires --reason).")
    approve_p.add_argument("--reason", dest="reason", help="Review transition reason (required with --reject or --waive).")

    pi_parser = subparsers.add_parser("pi", help="Manage the optional Pi terminal interface.")
    pi_ui = pi_parser.add_subparsers(required=True).add_parser("ui", help="Manage the project dashboard.")
    ui_commands = pi_ui.add_subparsers(dest="ui_action", required=True)
    for operation in ("install", "status", "remove"):
        ui_cmd = ui_commands.add_parser(operation)
        ui_cmd.add_argument("--json", action="store_true", help="Emit the file plan as JSON.")
        ui_cmd.add_argument("--dry-run", action="store_true", help="Preview without changing the project.")

    # rapid status
    status_p = subparsers.add_parser(
        "status",
        help="Display active session, run state, tasks, gates, and last evaluation verdict.",
        description="Print a summary of the active run session and lifecycle state.",
    )
    status_p.add_argument("--json", action="store_true", help="Emit status summary JSON output.")
    status_p.add_argument("--full", action="store_true", help="With --json, include spec, evidence and next action.")

    # rapid attach
    attach_p = subparsers.add_parser(
        "attach",
        help="Attach a file to the active run as artifact evidence (writes state).",
        description="Copy a file into the run evidence as an artifact (producer rapid:attach) with a human-readable label.",
    )
    attach_p.add_argument("path", help="File to attach (inside the project or the run workspace).")
    attach_p.add_argument("--label", required=True, help="Short description of what the artifact shows.")
    attach_p.add_argument("--task", dest="task", help="Task identifier the artifact backs (default: the only in_progress task).")

    # rapid note
    note_p = subparsers.add_parser(
        "note",
        help="Add a note to the project journal (decision, learning, dead-end, debt, question) or list them (writes state).",
        description=(
            "Append a note to .rapid-os/journal/entries.jsonl (chained, RAPID1459) and rewrite JOURNAL.md, or list "
            "the notes with `rapid note list`. Each note records the time, the HEAD commit, the files changed since "
            "the previous note and who wrote it (the agent's harness or `person`)."
        ),
    )
    note_p.add_argument(
        "kind", choices=["decision", "learning", "dead-end", "debt", "question", "list", "seal"],
        help="The kind of note, `list`, or `seal` (the person signs the journal up to its last note with their SSH "
        "key, in their own terminal; RAPID1310 elsewhere).",
    )
    note_p.add_argument("text", nargs="?", help="The note: one or two sentences.")
    note_p.add_argument("--file", action="append", help="A file the note is about (repeatable); the changed files are added on their own.")
    note_p.add_argument("--kind", dest="filter_kind", choices=["decision", "learning", "dead-end", "debt", "question"],
                        help="With list: only this kind.")
    note_p.add_argument("--session", help="With list: only the notes of this exploration session or run.")
    note_p.add_argument("--json", action="store_true", help="Emit JSON output.")

    # rapid prototype
    prototype_p = subparsers.add_parser(
        "prototype",
        help="summary writes DEMO.md from the exploration and the journal; graduate moves a prototype to mvp (a person, in their terminal).",
        description=(
            "summary [--out DEMO.md] [--session E001] [--json]: a deterministic DEMO.md (hypotheses and outcomes, "
            "commits, decisions, learnings, dead ends, debt, questions, next steps). graduate: the person moves the "
            "prototype to mvp in their own terminal (RAPID1310 otherwise): the layers stay, the standards are "
            "regenerated with backups, the skipped documents are asked for again and GRADUATION.md is written."
        ),
    )
    prototype_p.add_argument("prototype_action", choices=["summary", "graduate"], help="What to do.")
    prototype_p.add_argument("--out", help="summary: the file to write (default DEMO.md, inside the project).")
    prototype_p.add_argument("--session", help="summary: only this exploration session.")
    prototype_p.add_argument("--json", action="store_true", help="summary: emit JSON output.")

    # rapid explore
    explore_p = subparsers.add_parser(
        "explore",
        help="A free exploration session: a hypothesis, a timebox and notes (writes state).",
        description=(
            "start \"<hypothesis>\" [--timebox 48h|<ISO>] opens a session (one at a time, RAPID1460; never with an "
            "active run). In mvp and corporate its code goes to a worktree of its own, ../<repo>-explore-<id> on "
            "branch rapid/explore-<id>. status shows it with the changes without a note and the layer warnings; "
            "extend <duration> moves the timebox; end --outcome validated|refuted|open [--conclusion] closes it and "
            "records the conclusion in the journal; clean <id> [--force] [--delete-branch] removes the worktree of a "
            "closed session and keeps its branch."
        ),
    )
    explore_p.add_argument("explore_action", choices=["start", "status", "extend", "end", "clean"], help="What to do.")
    explore_p.add_argument("text", nargs="?", help="start: the hypothesis. extend: a duration (90m, 48h, 2d) or an ISO time. "
                           "clean: the session id (E001).")
    explore_p.add_argument("--force", action="store_true", help="clean: remove the worktree even with uncommitted changes.")
    explore_p.add_argument("--delete-branch", action="store_true", help="clean: also delete the branch rapid/explore-<id>.")
    explore_p.add_argument("--testing", choices=["off", "adaptive", "tdd"],
                           help=tr("start: optional tests (off), interactive choice (adaptive), or advisory TDD."))
    explore_p.add_argument("--timebox", help="start: a duration (90m, 48h, 2d) or an ISO time; it warns, never stops.")
    explore_p.add_argument("--outcome", choices=["validated", "refuted", "open"], help="end: the answer to the hypothesis.")
    explore_p.add_argument("--conclusion", help="end: what was learned, in one or two sentences.")
    explore_p.add_argument("--json", action="store_true", help="Emit JSON output.")

    # rapid abort
    abort_p = subparsers.add_parser(
        "abort",
        help="Cancel the active run and clear the porcelain session.",
        description="Transition active run to cancelled and remove .rapid-os/session.json.",
    )
    abort_p.add_argument("--reason", dest="reason", help="Cancellation reason.")

    # rapid setup
    setup_p = subparsers.add_parser(
        "setup",
        help="Drive the onboarding: next/show read it, set/stack/doc/finish write it.",
        description=(
            "Complete the onboarding with commands only. next and show never write, not even "
            ".rapid-os/setup.json; set, stack, doc and finish write it atomically and return the next decision."
        ),
    )
    setup_sub = setup_p.add_subparsers(dest="setup_action")
    for _name, _help in (
        ("next", "Print the next onboarding decision (read-only)."),
        ("show", "Print the onboarding state, persisted or derived from disk (read-only)."),
    ):
        _sp = setup_sub.add_parser(_name, help=_help, description=_help)
        _sp.add_argument("--json", action="store_true", help="Emit JSON output.")

    _sp = setup_sub.add_parser(
        "set",
        help="Record a decision: stack, topology, archetype, ai, services, data-access, agents or test-command (writes state).",
        description=(
            "Record one onboarding decision in .rapid-os/setup.json. Standards are written by 'rapid setup finish'. "
            "Keys: stack <id> [--component frontend|backend|mobile|desktop|baas] [--decided-by person|agent], topology <id>, archetype <prototype|mvp|corporate>, ai <yes|no>, services <role>:<engine>[@now|@later],..., "
            "data-access <id> [--component backend] [--recommended] [--decided-by person|agent], agents <id,id>, "
            "test-command '<cmd>' ('none' for no command)."
        ),
    )
    _sp.add_argument("key", nargs="?", help="stack, topology, archetype, ai, services, data-access, agents, test-command, desktop-targets, desktop-storage, architecture-style or design-rules <file.json>.")
    _sp.add_argument("value", nargs="?", help="Value of the decision.")
    _sp.add_argument(
        "--recommended",
        action="store_true",
        help="With 'test-command': apply the command the stack catalog proposes. With 'data-access': apply the recommended option.",
    )
    _sp.add_argument(
        "--component",
        choices=["frontend", "backend", "mobile", "desktop", "baas", "docs"],
        help="With 'stack <id>': fill only this component of the topology (a stack that covers several fills them all). With 'data-access': the component (default backend).",
    )
    _sp.add_argument(
        "--decided-by",
        dest="decided_by",
        choices=["person", "agent"],
        help="With 'stack <id>' or 'data-access': who took the decision. 'agent' when the person delegated it ('you decide'); default person.",
    )
    _sp.add_argument(
        "--refresh",
        action="store_true",
        help="With 'archetype <id>': regenerate standards/security.md and coding-rules.md from the current templates (backups kept).",
    )
    _sp.add_argument("--json", action="store_true", help="Emit JSON output.")

    _sp = setup_sub.add_parser(
        "stack",
        help="Store a tech-stack.md written by your agent (writes state).",
        description=(
            "Read a tech-stack.md from --file (use - for stdin) with the sections Runtime, Framework and Testing, "
            "write it to .rapid-os/standards/tech-stack.md and record stack.source = custom."
        ),
    )
    _sp.add_argument("--custom", action="store_true", help="Use a stack written by the agent instead of a catalog stack.")
    _sp.add_argument("--file", dest="file", metavar="PATH", help="File with the tech-stack.md, or - for stdin.")
    _sp.add_argument("--json", action="store_true", help="Emit JSON output.")

    _sp = setup_sub.add_parser(
        "doc",
        help="Write, skip, confirm or reopen a project document (writes state).",
        description=(
            "Write docs/<FILE>.md for brief, business, data-model or architecture. The agent sends only the body; "
            "Rapid OS adds the frontmatter (rapid-doc, source, status, sha256) and keeps a .bak of the previous file. "
            "provided => confirmed; drafted => draft until --confirm."
        ),
    )
    _sp.add_argument("doc_id", help="brief, business, data-model or architecture.")
    _sp.add_argument("--source", choices=("provided", "drafted"), help="Who wrote the body: the person (provided) or the agent (drafted).")
    _sp.add_argument("--file", dest="file", metavar="PATH", help="File with the body, or - for stdin.")
    _sp.add_argument("--replace", action="store_true", help="Let a draft replace content a person provided, or import over an existing file.")
    _sp.add_argument("--skip", action="store_true", help="Record that the document is not needed.")
    _sp.add_argument("--confirm", action="store_true", help="A person confirms a draft; only the status changes.")
    _sp.add_argument("--reopen", action="store_true", help="Return a skipped document to pending, or a confirmed draft to draft.")
    _sp.add_argument("--from-legacy", dest="from_legacy", action="store_true", help="Import .rapid-os/standards/business.md as docs/BUSINESS_RULES.md (business only).")
    _sp.add_argument("--json", action="store_true", help="Emit JSON output.")

    _sp = setup_sub.add_parser(
        "review",
        help="Close the review of the unconfirmed drafts (writes state).",
        description=(
            "Record that the person went through the unconfirmed drafts. Nothing is confirmed here: confirm "
            "each document with 'rapid setup doc <id> --confirm' first; what stays unconfirmed remains a draft "
            "and reaches the agent as an assumption. With nothing left to review it succeeds and changes nothing. "
            "RAPID1413 without --done."
        ),
    )
    _sp.add_argument("--done", action="store_true", help="The drafts were reviewed.")
    _sp.add_argument("--json", action="store_true", help="Emit JSON output.")

    _sp = setup_sub.add_parser(
        "research",
        help="Record what the agent checked online about a catalog option (writes state).",
        description=(
            "Record that the agent checked a stack, a service engine or a data access option of the catalog in its "
            "official source: the https URL, the date (YYYY-MM-DD, not in the future) and whether the catalog "
            "matches it. A difference needs --note and is shown to the person; nothing is decided or reopened. "
            "A second record of the same option replaces the first. Once the onboarding is finished, the "
            "'## Verification' section of .rapid-os/standards/tech-stack.md is rewritten (the rest of the file is kept)."
        ),
    )
    _sp.add_argument("option_id", help="Catalog id of the option, e.g. python-fastapi, postgres or sqlalchemy.")
    _sp.add_argument(
        "--subject",
        choices=["stack", "service", "data_access"],
        default="stack",
        help="What the id names: a stack (default), a service engine or a data access option.",
    )
    _sp.add_argument("--source", metavar="URL", help="The official source that was checked (https).")
    _sp.add_argument("--date", metavar="YYYY-MM-DD", help="When it was checked.")
    _sp.add_argument("--result", choices=["matches", "differs"], help="Whether the catalog matches the source.")
    _sp.add_argument("--note", help="What differs (required with --result differs).")
    _sp.add_argument(
        "--component",
        choices=["frontend", "backend", "mobile", "desktop", "baas", "docs"],
        help="The component the option was checked for, when it matters.",
    )
    _sp.add_argument("--json", action="store_true", help="Emit JSON output.")

    _sp = setup_sub.add_parser(
        "story",
        help="Reopen a story of the product brief (writes one line of the brief).",
        description=(
            "Untick one story of the brief (`- [x] H002:` becomes `- [ ] H002:`), the inverse of the tick "
            "'rapid finish' does. Only that line changes; the previous file goes to .rapid-os/backups. Use it "
            "after a 'git revert' of the story's code. RAPID1413 without --reopen or for an unknown story."
        ),
    )
    _sp.add_argument("story_id", help="Story id as the brief writes it, e.g. H002.")
    _sp.add_argument("--reopen", action="store_true", help="Untick the story.")
    _sp.add_argument("--json", action="store_true", help="Emit JSON output.")

    _sp = setup_sub.add_parser(
        "finish",
        help="Apply the decisions to the project and close the onboarding (writes state).",
        description=(
            "When no decision is left (RAPID1407 otherwise), copy stack, topology, archetype and security to "
            ".rapid-os/standards, save the config, rebuild the agent files and mark the setup finished. Idempotent."
        ),
    )
    _sp.add_argument("--json", action="store_true", help="Emit JSON output.")

    _sp = setup_sub.add_parser(
        "ci",
        help="Show the state of the security workflows; --regenerate writes what this version generates.",
        description=(
            "List .github/workflows/rapid-security-<language>.yml with their state: current, outdated (written by "
            "an earlier version and not edited), edited or missing. With --regenerate, an outdated workflow is "
            "replaced (copy in .rapid-os/backups/), a missing one is written, and an edited one is not touched: "
            "the new one goes beside it as <file>.new."
        ),
    )
    _sp.add_argument("--regenerate", action="store_true", help="Write the workflows of this version (never over an edited one).")
    _sp.add_argument("--design", action="store_true", help="Install the GitHub design workflow. Preserve existing edits.")
    _sp.add_argument("--json", action="store_true", help="Emit JSON output.")

    _sp = setup_sub.add_parser(
        "standards",
        help="Show the state of .rapid-os/standards/security.md and coding-rules.md; --regenerate writes this version's.",
        description=(
            "List the standards Rapid OS writes from templates with their state: current, outdated (written by an "
            "earlier version and not edited), edited, unmarked (no Rapid OS stamp: before 3.2.0rc5, or written by "
            "the person) or missing. With --regenerate, an outdated standard is replaced (copy in "
            ".rapid-os/backups/), a missing one is written, an edited or unmarked one is not touched (the new one "
            "goes beside it as <file>.new), and AGENTS.md/CLAUDE.md are regenerated."
        ),
    )
    _sp.add_argument("--regenerate", action="store_true", help="Write the standards of this version (never over an edited or unmarked one).")
    _sp.add_argument("--json", action="store_true", help="Emit JSON output.")

    # rapid signing
    signing_p = subparsers.add_parser(
        "signing",
        help="Set up the SSH key that signs your approvals (rapid approve).",
        description=(
            "Approvals signed with your SSH key (ssh-keygen -Y sign, namespace rapid-os-approval). 'setup' adds your "
            "public key to .rapid-os/allowed_signers (commit it) and keeps the path of your key in "
            "~/.rapid-os/signing.json; 'status' says whether this machine can sign; 'remove' stops signing here. "
            "Corporate projects require it (RAPID1453); in mvp projects it is optional."
        ),
    )
    signing_sub = signing_p.add_subparsers(dest="signing_action")
    _sp = signing_sub.add_parser("setup", help="Use your SSH key to sign approvals in this project.")
    _sp.add_argument("--key", default=None, help="Your public key (.pub); default ~/.ssh/id_ed25519.pub, then "
                     "id_ecdsa, id_ed25519_sk, id_ecdsa_sk.")
    _sp.add_argument("--principal", default=None, help="Who signs, in allowed_signers (default: git config user.email).")
    _sp = signing_sub.add_parser("status", help="Say whether this machine can sign approvals here.")
    _sp.add_argument("--json", action="store_true", help="Emit JSON output.")
    signing_sub.add_parser("remove", help="Stop signing approvals on this machine (allowed_signers is kept).")

    # rapid arch
    arch_p = subparsers.add_parser(
        "arch",
        help="Check the project's imports against the modular-monolith architecture rule.",
        description="Verify the architecture rule in .rapid-os/standards/architecture.json (read-only).",
    )
    arch_sub = arch_p.add_subparsers(dest="arch_action")
    ci_parser = arch_sub.add_parser("ci", help="Verify project design rules against a trusted, separate checkout.")
    ci_parser.add_argument("--base-dir", type=Path, required=True, help="Root of the trusted base checkout.")
    ci_parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    from rapid_os.domain.design_rules import VERIFIERS

    from rapid_os.domain.design_scope import EXTENSIONS

    suggest = arch_sub.add_parser("suggest", help="Preview project rules without activating them.")
    suggest.add_argument("--json", action="store_true", help="Include coverage and findings as JSON.")
    suggest.add_argument("--out", help="Write just the rules to a new project-relative JSON file.")
    from rapid_os.domain.design_rules import DESIGN_LEVELS

    suggest.add_argument("--level", choices=list(DESIGN_LEVELS), default="standard",
                         help="basic: domain purity. standard: application code also avoids infrastructure and "
                              "storage imports. strict: application classes other than ports also have at most one "
                              "public method.")
    design_parser = arch_sub.add_parser("rules", help="Print JSON examples for design rules.")
    design_parser.add_argument("--language", choices=sorted(EXTENSIONS), default="python",
                               help="Select the language for layer and custom rules.")
    design_parser.add_argument("rule", nargs="?", choices=sorted(VERIFIERS),
                               help="Print just this rule. Omit it for the complete catalog.")
    _sp = arch_sub.add_parser(
        "check",
        help="Report import or design rule violations (RAPID1420).",
        description=(
            "Read the imports of the files under modules_root and shared_root (Python with ast, "
            "TypeScript/JavaScript with regular expressions; nothing is executed) and report a violation "
            "(RAPID1420) for a layer importing a layer it may not, a module importing anything but another "
            "module's public entry, shared importing a module, or the domain importing a forbidden library. "
            "Exit 1 with violations; 0 without them, without modules yet, or without architecture.json (warning). "
            "With --new-only the violations the project already had when the active run started are reported "
            "as debt and do not fail the check (gate.architecture uses it). Explicit design_rules always apply."
        ),
    )
    _sp.add_argument("--json", action="store_true", help="Emit JSON output.")
    _sp.add_argument(
        "--new-only",
        dest="new_only",
        action="store_true",
        help="Allow existing import violations as debt. Mandatory design rules always apply.",
    )

    # rapid shortcuts
    shortcuts_p = subparsers.add_parser(
        "shortcuts",
        help="Install, list or remove generated /rapid-<mode> harness shortcuts (install/remove write state).",
        description="Generate /rapid-<mode> shortcuts for each harness from templates/shortcuts (writes with .bak backups).",
    )
    shortcuts_sub = shortcuts_p.add_subparsers(dest="shortcuts_action")
    for _name, _help in (
        ("install", "Write the shortcut files for the selected harnesses (idempotent)."),
        ("list", "Show installed state per harness and modes skipped for lack of a playbook (read-only)."),
        ("remove", "Delete shortcut files that carry the generated marker."),
    ):
        _sp = shortcuts_sub.add_parser(_name, help=_help, description=_help)
        _sp.add_argument(
            "--harness",
            action="append",
            dest="harness",
            help="Harness id (repeatable). Defaults to the tools in .rapid-os/config.json.",
        )
        _sp.add_argument("--dry-run", dest="dry_run", action="store_true", help="Show what would change without writing or deleting.")
        _sp.add_argument("--json", action="store_true", help="Emit JSON output.")
        _sp.add_argument(
            "--global",
            dest="global_scope",
            action="store_true",
            help="Use the user-level skills folder of each harness (in your home directory) instead of the project; needs --harness.",
        )
        _sp.add_argument(
            "--only",
            action="append",
            dest="only",
            metavar="SHORTCUT",
            help="Only this shortcut (repeatable), e.g. --only rapid-init.",
        )
        if _name != "list":
            _sp.add_argument(
                "--hooks",
                action="store_true",
                help="Also install (or remove) the Rapid OS hooks of the selected harnesses in the project (.claude/settings.json, .cursor/hooks.json, .codex/hooks.json, .github/hooks/rapid-os.json, .agents/hooks.json, .opencode/plugins/rapid-os.js, .pi/extensions/rapid-os.ts).",
            )

    # rapid extras
    extras_p = subparsers.add_parser(
        "extras",
        help="Third-party tools for your agents, only when you ask: the ponytail skill and the CodeGraph MCP.",
        description=(
            "Install, list or remove the ponytail skill (a copy bundled with Rapid OS) and the CodeGraph MCP "
            "(npm package at a pinned version) for your user, and choose which ones a project's agent files mention."
        ),
    )
    extras_sub = extras_p.add_subparsers(dest="extras_action")
    _ep = extras_sub.add_parser("list", help="Show the state of each extra per harness (read-only).")
    _ep.add_argument("--harness", action="append", dest="harness", help="Harness id (repeatable). Defaults to all.")
    _ep.add_argument("--json", action="store_true", help="Emit JSON output.")
    for _name, _help in (
        ("install", "Install the named extras for your user in the selected harnesses."),
        ("remove", "Remove the ponytail files with the marker and the CodeGraph registration (not its npm package)."),
    ):
        _ep = extras_sub.add_parser(_name, help=_help, description=_help)
        _ep.add_argument("names", nargs="+", metavar="EXTRA", help="ponytail, codegraph.")
        _ep.add_argument("--harness", action="append", dest="harness", help="Harness id (repeatable); required.")
        _ep.add_argument("--dry-run", dest="dry_run", action="store_true", help="Show what would change without writing or running anything.")
        _ep.add_argument("--json", action="store_true", help="Emit JSON output.")
    _ep = extras_sub.add_parser(
        "use",
        help="List the named extras in this project's config and regenerate its agent files with their rules.",
        description="Add the named extras to 'extras' in .rapid-os/config.json (or remove them with --off) and regenerate AGENTS.md, CLAUDE.md...",
    )
    _ep.add_argument("names", nargs="+", metavar="EXTRA", help="ponytail, codegraph.")
    _ep.add_argument("--off", action="store_true", help="Remove them from the project instead.")
    _ep.add_argument("--json", action="store_true", help="Emit JSON output.")

    # rapid hook
    hook_p = subparsers.add_parser(
        "hook",
        help="Agent hook entry points (read the hook JSON from stdin; never fail the agent).",
        description="Run as an agent hook (Claude Code, Cursor, Codex, VS Code, Antigravity; the OpenCode plugin and the Pi extension call it too): 'stop' keeps the agent working until the run needs a person; 'pre-tool' denies reserved commands and edits inside .rapid-os/.",
    )
    hook_sub = hook_p.add_subparsers(dest="hook_event")
    from rapid_os.orchestration.hooks import HARNESS_DIALECTS

    for _name, _help in (
        ("stop", "Stop hook: block the stop while the run still has agent work."),
        ("pre-tool", "Pre-tool hook: deny reserved rapid commands and writes to .rapid-os/."),
    ):
        _hp = hook_sub.add_parser(_name, help=_help)
        _hp.add_argument(
            "--harness",
            dest="hook_harness",
            choices=HARNESS_DIALECTS,
            default="claude",
            help="Dialect of the hook JSON and of the answer (default: claude).",
        )

    return parser


# Commands that write under `.rapid-os/`. From the home folder that directory is the Rapid OS
# installation (RAPID_HOME), not a project, and they would write state into the installed checkout.
STATE_WRITING_COMMANDS = frozenset({
    "init", "start", "finish", "approve", "abort", "attach", "check", "task", "evidence", "spec", "run",
    "eval", "scope", "refine", "vision", "skill", "setup", "note", "explore", "prototype",
})
SETUP_READ_ONLY = frozenset({"next", "show"})
NOT_A_PROJECT_MESSAGE = (
    N_((
        "RAPID1417 You are not in a project: the .rapid-os of this directory ({rapid_dir}) is the Rapid OS "
        "installation, not a project. Go to your project's folder and run the command again; nothing was written."
    ))
)


def in_rapid_home() -> bool:
    """True when this directory's `.rapid-os` is the installation (running from the home folder)."""
    try:
        return PROJECT_RAPID_DIR.resolve() == Path(RAPID_HOME).resolve()
    except OSError:
        return False


def main(argv=None):
    ensure_utf8_stdio()
    parser = create_parser()
    args = parser.parse_args(argv)

    if (
        args.command in STATE_WRITING_COMMANDS
        and not (args.command == "setup" and getattr(args, "setup_action", None) in SETUP_READ_ONLY)
        and in_rapid_home()
    ):
        print(tr(NOT_A_PROJECT_MESSAGE).format(rapid_dir=PROJECT_RAPID_DIR), file=sys.stderr)
        sys.exit(1)

    try:
        return _dispatch(parser, args)
    except EvidenceError as exc:
        # A record that fails its integrity checks (its digest, the chain of a ruleset 4 run, a gap): the commands
        # that read the run's evidence stop here, with the code, instead of a traceback.
        where = f" ({exc.path})" if exc.path else ""
        print(f"{exc.code} {exc}{where}", file=sys.stderr)
        sys.exit(1)


def _dispatch(parser, args):
    if args.command == "init":
        init_project(args)
    elif args.command == "scan":
        scan_command(args)
    elif args.command == "context":
        context_command(args)
    elif args.command == "spec":
        spec_command(args)
    elif args.command == "policy":
        policy_command(args)
    elif args.command == "run":
        run_command(args)
    elif args.command == "start":
        start_command(args)
    elif args.command == "next":
        next_command(args)
    elif args.command == "finish":
        finish_command(args)
    elif args.command == "approve":
        approve_command(args)
    elif args.command == "status":
        status_command(args)
    elif args.command == "pi":
        sys.exit(pi_ui_command(args))
    elif args.command == "abort":
        abort_command(args)
    elif args.command == "attach":
        attach_command(args)
    elif args.command == "note":
        note_command(args)
    elif args.command == "prototype":
        prototype_command(args)
    elif args.command == "explore":
        if args.explore_action == "end" and not args.outcome:
            print("RAPID1413 rapid explore end needs --outcome validated|refuted|open.", file=sys.stderr)
            sys.exit(1)
        explore_command(args)
    elif args.command == "hook":
        hook_command(args)
    elif args.command == "shortcuts":
        shortcuts_command(args)
    elif args.command == "extras":
        extras_command(args)
    elif args.command == "setup":
        setup_command(args)
    elif args.command == "check":
        check_command(args)
    elif args.command == "task":
        task_command(args)
    elif args.command == "harness":
        harness_command(args)
    elif args.command == "evidence":
        evidence_command(args)
    elif args.command == "eval":
        eval_command(args)
    elif args.command == "skill":
        manage_skills(args)
    elif args.command == "mcp":
        if generate_mcp_config(args) == 1:
            sys.exit(1)
    elif args.command == "scope":
        scope_feature(args)
    elif args.command == "deploy":
        deploy_assistant(args)
    elif args.command == "vision":
        add_visual_reference(args)
    elif args.command == "refine":
        refine_standard(args)
    elif args.command == "prompt":
        generate_prompt(args)
    elif args.command == "validate":
        validate_command(args)
    elif args.command == "doctor":
        doctor_command(args)
    elif args.command == "config":
        sys.exit(config_command(args))
    elif args.command == "signing":
        if getattr(args, "signing_action", None) not in ("setup", "status", "remove"):
            print(tr("RAPID1453 A signing subcommand is required (setup, status, remove)."), file=sys.stderr)
            sys.exit(1)
        sys.exit(signing_command(args))
    elif args.command == "arch":
        if getattr(args, "arch_action", None) == "ci":
            from rapid_os.orchestration.design_ci import verify_design_ci

            result = verify_design_ci(CURRENT_DIR, args.base_dir)
            if args.json:
                print(json.dumps(result, indent=2, ensure_ascii=False))
            elif result["ok"]:
                print(tr("Design checks passed against the trusted base."))
            else:
                if "error" in result:
                    print(result["error"], file=sys.stderr)
                for v in result["violations"]:
                    print(f"{v['code']} {v['file']}:{v['line']} [{v['rule']}] {v['message']}", file=sys.stderr)
            return 0 if result["ok"] else 1
        if getattr(args, "arch_action", None) == "suggest":
            from rapid_os.orchestration.design_suggest import suggest_design

            try:
                result = suggest_design(CURRENT_DIR, PROJECT_RAPID_DIR, args.out, args.level)
            except (OSError, ValueError, RuntimeError) as exc:
                message = f"RAPID1420 {exc}"
                if args.json:
                    print(json.dumps({"error": message}))
                else:
                    print(message, file=sys.stderr)
                return 1
            if args.json:
                print(json.dumps(result, indent=2, ensure_ascii=False))
            else:
                print(json.dumps({"design_rules": result["design_rules"]}, indent=2))
                for entry in result["coverage"]:
                    print(f"{entry['scope']}  {entry['files']} files")
                for finding in result["violations"]:
                    print(f"{finding['file']}:{finding['line']} [{finding['rule']}] {finding['message']}")
                print(tr("Preview only. Review before activation."))
                level = [] if args.level == "standard" else ["--level", args.level]
                print(" ".join(result["person_command"] if args.out
                               else ["rapid", "arch", "suggest", *level, "--out", "rules.json"]))
            return 1 if result["violations"] else 0
        if getattr(args, "arch_action", None) == "rules":
            from rapid_os.domain.design_rules import examples_for

            examples = examples_for(args.language, args.rule)
            if not examples:
                print(f"RAPID1420 {args.language} supports layer and custom rules.", file=sys.stderr)
                return 1
            print(json.dumps({"design_rules": examples}, indent=2))
            return 0
        if getattr(args, "arch_action", None) != "check":
            print(tr("RAPID1420 Choose rapid arch check, rapid arch rules, rapid arch suggest or rapid arch ci."), file=sys.stderr)
            sys.exit(1)
        sys.exit(arch_command(args))
    elif args.command == "inspect-context":
        inspect_context_command(args)
    elif args.command == "guide":
        show_guide()
    else:
        parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())



