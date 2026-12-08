"""Install and remove the Rapid OS hooks of each harness that has them: Claude Code, Cursor, Codex.

Every handler runs `rapid hook <event> [--harness <id>]`, which reads the harness's hook JSON on
stdin and answers in its dialect (`rapid_os.orchestration.hooks`). Ownership is the same everywhere:
a handler is ours when it runs exactly our command; merging replaces only those and removing deletes
only those, leaving every other key and hook of the file untouched.

Formats, verified on 2026-12-07:
- Claude Code: `.claude/settings.json` (`rapid_os.adapters.claude_hooks`).
- Cursor: `.cursor/hooks.json`, `{"version": 1, "hooks": {"<event>": [{"command": ..., "matcher",
  "timeout", "loop_limit", "failClosed"}]}}` (https://cursor.com/docs/hooks). Project hooks run from
  the project root in a trusted workspace; on Windows the command runs through PowerShell. A crash or
  a missing `rapid` lets the action through (no `failClosed`): a Cursor launched without `rapid` on
  its PATH would otherwise refuse every command and edit. `rapid doctor` warns about it (RAPID1339).
- Codex: `.codex/hooks.json`, `{"hooks": {"<Event>": [{"matcher": ..., "hooks": [{"type":
  "command", "command": ..., "timeout", "statusMessage"}]}]}}`
  (https://developers.openai.com/codex/hooks). Project hooks load only in a trusted project and
  each new or changed hook runs only after the person trusts it in `/hooks`.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from rapid_os.adapters import claude_hooks
from rapid_os.adapters.claude_hooks import (
    HOOK_TIMEOUT_S,
    HooksPlan,
    _settings_error,
    apply_plan,
    grouped_has_ours,
    merge_grouped,
    read_json_file,
    strip_grouped,
)
from rapid_os.adapters.shortcut_installer import ShortcutError

__all__ = ["HOOK_HARNESSES", "HookTarget", "TARGETS", "apply_plan", "hooks_installed", "installed_targets",
           "plan_install", "plan_remove"]

# Cursor's own cap on stop follow-ups per conversation (its default is 5). The Rapid OS guard
# (`hooks.max_stop_blocks`) stops blocking earlier for one same action; this only bounds the total.
CURSOR_LOOP_LIMIT = 10


def hook_command(event: str, harness: str) -> str:
    return f"rapid hook {event} --harness {harness}"


# ----------------------------------------------------------------------------- Cursor

CURSOR_PATH = Path(".cursor") / "hooks.json"
CURSOR_HOOKS = {
    "beforeShellExecution": {"command": hook_command("pre-tool", "cursor"), "timeout": HOOK_TIMEOUT_S},
    "preToolUse": {
        "command": hook_command("pre-tool", "cursor"),
        "matcher": "Write|Edit|Delete",
        "timeout": HOOK_TIMEOUT_S,
    },
    "stop": {"command": hook_command("stop", "cursor"), "timeout": HOOK_TIMEOUT_S, "loop_limit": CURSOR_LOOP_LIMIT},
}


def _cursor_owns(handler: object, event: str) -> bool:
    return isinstance(handler, dict) and handler.get("command") == CURSOR_HOOKS[event]["command"]


def merge_cursor(settings: dict) -> dict:
    merged = deepcopy(settings)
    merged.setdefault("version", 1)
    hooks = merged.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        raise _settings_error(CURSOR_PATH, "'hooks' must be an object", "Cursor")
    for event, handler in CURSOR_HOOKS.items():
        handlers = hooks.setdefault(event, [])
        if not isinstance(handlers, list):
            raise _settings_error(CURSOR_PATH, f"'hooks.{event}' must be a list", "Cursor")
        for idx, existing in enumerate(handlers):
            if _cursor_owns(existing, event):
                handlers[idx] = dict(handler)
                break
        else:
            handlers.append(dict(handler))
    return merged


def strip_cursor(settings: dict) -> dict:
    stripped = deepcopy(settings)
    hooks = stripped.get("hooks")
    if not isinstance(hooks, dict):
        return stripped
    for event in CURSOR_HOOKS:
        handlers = hooks.get(event)
        if not isinstance(handlers, list):
            continue
        remaining = [h for h in handlers if not _cursor_owns(h, event)]
        if remaining:
            hooks[event] = remaining
        else:
            hooks.pop(event)
    if not hooks:
        stripped.pop("hooks")
    if set(stripped) <= {"version"}:
        return {}  # nothing of the person's left: the file is removed
    return stripped


def cursor_has_ours(settings: dict | None) -> bool:
    hooks = settings.get("hooks") if isinstance(settings, dict) else None
    if not isinstance(hooks, dict):
        return False
    return any(
        isinstance(hooks.get(event), list) and any(_cursor_owns(h, event) for h in hooks[event])
        for event in CURSOR_HOOKS
    )


# ------------------------------------------------------------------------------ Codex

CODEX_PATH = Path(".codex") / "hooks.json"
CODEX_HOOKS = {
    "PreToolUse": (
        "^(Bash|apply_patch)$",
        {
            "type": "command",
            "command": hook_command("pre-tool", "codex"),
            "timeout": HOOK_TIMEOUT_S,
            "statusMessage": "Rapid OS: checking the command",
        },
    ),
    "Stop": (
        None,
        {
            "type": "command",
            "command": hook_command("stop", "codex"),
            "timeout": HOOK_TIMEOUT_S,
            "statusMessage": "Rapid OS: checking the run state",
        },
    ),
}


def _codex_owns(handler: object, event: str) -> bool:
    return isinstance(handler, dict) and handler.get("command") == CODEX_HOOKS[event][1]["command"]


def merge_codex(settings: dict) -> dict:
    wanted = {event: (matcher, dict(handler)) for event, (matcher, handler) in CODEX_HOOKS.items()}
    return merge_grouped(settings, wanted, _codex_owns, CODEX_PATH, "Codex")


def strip_codex(settings: dict) -> dict:
    return strip_grouped(settings, CODEX_HOOKS, _codex_owns)


def codex_has_ours(settings: dict | None) -> bool:
    return grouped_has_ours(settings, CODEX_HOOKS, _codex_owns)


# --------------------------------------------------------------------------- registry


@dataclass(frozen=True)
class HookTarget:
    harness: str
    label: str
    path: Path  # relative to the project
    events: tuple[str, ...]
    merge: Callable[[dict], dict]
    strip: Callable[[dict], dict]
    has_ours: Callable[[dict | None], bool]


TARGETS = {
    "claude": HookTarget(
        "claude",
        "Claude Code",
        claude_hooks.SETTINGS_PATH,
        tuple(claude_hooks.OWN_HOOKS),
        claude_hooks.merge_hooks,
        claude_hooks.strip_hooks,
        lambda settings: grouped_has_ours(settings, claude_hooks.OWN_HOOKS, claude_hooks.is_ours),
    ),
    "cursor": HookTarget("cursor", "Cursor", CURSOR_PATH, tuple(CURSOR_HOOKS), merge_cursor, strip_cursor, cursor_has_ours),
    "codex": HookTarget("codex", "Codex", CODEX_PATH, tuple(CODEX_HOOKS), merge_codex, strip_codex, codex_has_ours),
}
HOOK_HARNESSES = tuple(TARGETS)


def _plan(target: HookTarget, action: str, settings: dict | None) -> HooksPlan:
    return HooksPlan(target.path, action, settings, target.events, target.harness)


def plan_install(project_root: Path, harness: str) -> HooksPlan:
    target = TARGETS[harness]
    _, current = read_json_file(project_root, target.path, target.label)
    merged = target.merge(current or {})
    if current is None:
        return _plan(target, "create", merged)
    return _plan(target, "unchanged" if merged == current else "update", merged)


def plan_remove(project_root: Path, harness: str) -> HooksPlan:
    target = TARGETS[harness]
    _, current = read_json_file(project_root, target.path, target.label)
    if current is None or not target.has_ours(current):
        return _plan(target, "absent", current)
    return _plan(target, "remove", target.strip(current))


def hooks_installed(project_root: Path, harness: str) -> bool:
    target = TARGETS[harness]
    try:
        _, current = read_json_file(project_root, target.path, target.label)
    except ShortcutError:
        return False
    return target.has_ours(current)


def installed_targets(project_root: Path) -> list[HookTarget]:
    """The harnesses whose hook file in the project carries the Rapid OS hooks."""
    return [target for harness, target in TARGETS.items() if hooks_installed(project_root, harness)]
