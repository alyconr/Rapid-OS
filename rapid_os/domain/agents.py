from rapid_os.adapters.agents import DEFAULT_AGENT_REGISTRY
from rapid_os.core.paths import CURRENT_DIR


def generate_cursor_rules(context, current_dir=CURRENT_DIR):
    DEFAULT_AGENT_REGISTRY.get("cursor").activate(context, current_dir)


def generate_claude_config(context, current_dir=CURRENT_DIR):
    DEFAULT_AGENT_REGISTRY.get("claude").activate(context, current_dir)


def generate_antigravity_config(context, current_dir=CURRENT_DIR):
    DEFAULT_AGENT_REGISTRY.get("antigravity").activate(context, current_dir)


def generate_vscode_instructions(context, current_dir=CURRENT_DIR):
    DEFAULT_AGENT_REGISTRY.get("vscode").activate(context, current_dir)


def generate_agent_contexts(context, tools, current_dir=CURRENT_DIR):
    for adapter in DEFAULT_AGENT_REGISTRY.enabled(tools):
        adapter.activate(context, current_dir)


def generate_project_contexts(project_root, rapid_dir, config, *, preserve_edits=False):
    """Pi, Codex and OpenCode share one AGENTS.md. Render each output once with its agents' rules."""
    from rapid_os.core.context import compose_project_context

    groups = {}
    for adapter in DEFAULT_AGENT_REGISTRY.enabled(config.get("tools", [])):
        groups.setdefault(adapter.output_files, []).append(adapter.id)
    shared = None
    for harnesses in groups.values():
        if not config.get("extras_auto"):
            if shared is None:
                shared = compose_project_context(rapid_dir, project_root)
            context = shared
        else:
            context = compose_project_context(rapid_dir, project_root, harnesses=harnesses)
        DEFAULT_AGENT_REGISTRY.get(harnesses[0]).activate(context, project_root, preserve_edits=preserve_edits)

