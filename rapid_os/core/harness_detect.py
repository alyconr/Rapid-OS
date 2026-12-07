from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Mapping

from rapid_os.core.ancestry import AncestryResult, find_agent_ancestor, read_ancestry
from rapid_os.domain.harnesses import validate_harness_id

FALLBACK_HARNESS_ID = "cursor"
# `RAPID_HARNESS_FROM_ANCESTRY=0` turns off step 3b only (the harness of a run read from the process tree). It is
# for the test suite, whose CLI subprocesses would otherwise take the harness of whoever runs it (Claude Code,
# Codex). It never touches the RAPID1310 barrier of approve and the other person-only decisions: that one reads
# the process tree always (orchestration/lifecycle.human_terminal_refusal).
ANCESTRY_DETECTION_ENV = "RAPID_HARNESS_FROM_ANCESTRY"
WARNING_RAPID1300 = (
    "WARNING [RAPID1300]: No harness explicitly provided or detected from environment/config. "
    "Falling back to 'cursor'. Set RAPID_HARNESS=<id>, use --harness <id>, or configure "
    "'default_harness' in .rapid-os/config.json."
)


@dataclass(frozen=True)
class HarnessDetection:
    """Result of harness resolution with provenance and diagnostic warning if fallback."""

    harness_id: str
    source: str
    warning: str | None = None


def detect_harness(
    explicit: str | None,
    env: Mapping[str, str],
    config: Mapping,
    ancestry: AncestryResult | Callable[[], AncestryResult] | None = None,
) -> HarnessDetection:
    """Detect the target coding harness using strict precedence:

    1. Explicit CLI argument (--harness <id>)
    2. Environment variable RAPID_HARNESS
    3. Official harness environment markers:
       - CLAUDE_CODE_CHILD_SESSION == "1" -> 'claude' (Claude Code official documentation:
         exported to Bash tool commands and hooks; see https://code.claude.com/docs/en/env-vars)
    3b. The process tree (source 'ancestry', H-82): the nearest ancestor that is a recognised agent
       harness (core/ancestry.py: Claude Code, Codex, OpenCode, Pi). A run Codex started once ended up as 'cursor'.
       `ancestry` is the tree to look at (a result or a function returning it); None reads this process's.
    4. Project config 'default_harness' from .rapid-os/config.json
    4b. Project config 'tools' naming exactly one supported harness (source 'config_tools')
    5. Fallback with WARNING RAPID1300: the first supported harness of 'tools' when it lists several
       (source 'fallback'; the warning says which one was taken and how to choose); 'cursor' only when
       'tools' names none. A harness the project did not choose is never picked.

    Codex has no marker here: its documentation (https://developers.openai.com/codex/environment-variables)
    lists only variables for Codex itself (CODEX_HOME, CODEX_API_KEY); CODEX_THREAD_ID, which it adds
    to the commands it runs, appears only in a GitHub discussion
    (https://github.com/openai/codex/discussions/26901), so it is not relied on.
    """
    # 1. Explicit flag
    if explicit is not None and str(explicit).strip():
        resolved_id = validate_harness_id(str(explicit).strip())
        return HarnessDetection(harness_id=resolved_id, source="flag")

    # 2. RAPID_HARNESS env var
    env_harness = env.get("RAPID_HARNESS")
    if env_harness is not None and str(env_harness).strip():
        resolved_id = validate_harness_id(str(env_harness).strip())
        return HarnessDetection(harness_id=resolved_id, source="env")

    # 3. Environment markers
    # Marker: Claude Code (CLAUDE_CODE_CHILD_SESSION == "1")
    # Reference: https://code.claude.com/docs/en/env-vars
    # Claude Code exports CLAUDE_CODE_CHILD_SESSION="1" to Bash tool commands and hooks.
    if env.get("CLAUDE_CODE_CHILD_SESSION") == "1":
        return HarnessDetection(
            harness_id=validate_harness_id("claude"),
            source="marker",
        )

    # 3b. Process tree: the first recognised agent harness among the ancestors. Unreadable ancestry decides nothing.
    # An injected tree is always looked at; the real one, unless RAPID_HARNESS_FROM_ANCESTRY=0.
    if ancestry is not None or str(env.get(ANCESTRY_DETECTION_ENV, "")).strip() != "0":
        tree = ancestry() if callable(ancestry) else ancestry
        if tree is None:
            tree = read_ancestry()
        agent = find_agent_ancestor(tree)
        if agent is not None:
            return HarnessDetection(harness_id=validate_harness_id(agent.harness), source="ancestry")

    # 4. Config default_harness
    default_harness = config.get("default_harness")
    if default_harness is not None and str(default_harness).strip():
        resolved_id = validate_harness_id(str(default_harness).strip())
        return HarnessDetection(harness_id=resolved_id, source="config")

    # 4b. A project that lists one supported harness in 'tools' works with that one.
    listed = _supported_tools(config.get("tools"))
    if len(listed) == 1:
        return HarnessDetection(harness_id=listed[0], source="config_tools")

    # 5. Fallback with warning: never a harness the project did not choose (H-82).
    if listed:
        warning = (
            f"WARNING [RAPID1300]: No harness explicitly provided or detected from environment, process tree "
            f"or config. The project's 'tools' lists {', '.join(listed)}: using '{listed[0]}', the first one. "
            "If you work in another, set RAPID_HARNESS=<id>, use --harness <id>, or configure 'default_harness' "
            "in .rapid-os/config.json."
        )
        return HarnessDetection(harness_id=listed[0], source="fallback", warning=warning)
    return HarnessDetection(
        harness_id=FALLBACK_HARNESS_ID,
        source="fallback",
        warning=WARNING_RAPID1300,
    )


def _supported_tools(tools: object) -> list[str]:
    """The supported harness ids named by config 'tools', in order and without repeats."""
    if not isinstance(tools, (list, tuple)):
        return []
    from rapid_os.adapters.agents import DEFAULT_AGENT_REGISTRY

    supported = DEFAULT_AGENT_REGISTRY.ids()
    listed: list[str] = []
    for tool in tools:
        if isinstance(tool, str) and tool in supported and tool not in listed:
            listed.append(tool)
    return listed
