"""Install and remove the Rapid OS hooks in the project's `.claude/settings.json`.

Settings schema (verified): https://code.claude.com/docs/en/hooks
  {"hooks": {"<Event>": [{"matcher": "...", "hooks": [{"type": "command", "command": "rapid",
                                                       "args": ["hook", "stop"], "timeout": 15}]}]}}

The handlers use the *exec form* (`command` + `args`): Claude Code resolves `rapid` on PATH and
spawns it without a shell, so the same entry works on Linux, macOS and Windows (pip installs a
real `rapid.exe` launcher there). If `rapid` is not on PATH the hook cannot start, which Claude
Code treats as a non-blocking error; `rapid doctor` warns about that (RAPID1339).

Ownership: a handler is ours when it is `rapid` with exactly the `hook stop` / `hook pre-tool`
arguments. Merging replaces only those handlers and `remove` deletes only those, leaving every
other key and hook of the file untouched.

Codex's `.codex/hooks.json` uses the same event -> matcher groups layout, so the group merge here
(`merge_grouped`, `strip_grouped`, `grouped_has_ours`) also serves `rapid_os.adapters.agent_hooks`.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Callable, Mapping

from rapid_os.adapters.shortcut_installer import ShortcutError
from rapid_os.core.filesystem import create_backup, resolve_child_path, safe_write_text

SETTINGS_PATH = Path(".claude") / "settings.json"
HOOK_COMMAND = "rapid"
HOOK_TIMEOUT_S = 15
PRE_TOOL_MATCHER = "Bash|PowerShell|Write|Edit|MultiEdit|NotebookEdit"

# event -> (args, matcher, spinner message)
OWN_HOOKS = {
    "Stop": (("hook", "stop"), None, "Rapid OS: checking the run state"),
    "PreToolUse": (("hook", "pre-tool"), PRE_TOOL_MATCHER, "Rapid OS: checking the command"),
}


def desired_handler(event: str) -> dict:
    args, _, message = OWN_HOOKS[event]
    return {
        "type": "command",
        "command": HOOK_COMMAND,
        "args": list(args),
        "timeout": HOOK_TIMEOUT_S,
        "statusMessage": message,
    }


def is_ours(handler: object, event: str) -> bool:
    return (
        isinstance(handler, dict)
        and handler.get("command") == HOOK_COMMAND
        and handler.get("args") == list(OWN_HOOKS[event][0])
    )


def _settings_error(path: Path, detail: str, label: str = "Claude Code") -> ShortcutError:
    return ShortcutError("RAPID1338", f"Cannot merge {label} hooks into {path.as_posix()}: {detail}")


def read_json_file(project_root: Path, relative: Path, label: str) -> tuple[Path, dict | None]:
    """Return (target path, parsed JSON object or None when the file does not exist)."""
    try:
        target = resolve_child_path(project_root, relative)
    except ValueError as exc:
        raise _settings_error(relative, str(exc), label) from exc
    if not target.exists():
        return target, None
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise _settings_error(relative, f"the file is not valid JSON ({exc})", label) from exc
    if not isinstance(data, dict):
        raise _settings_error(relative, "the root must be a JSON object", label)
    return target, data


def read_settings(project_root: Path) -> tuple[Path, dict | None]:
    """Return (target path, parsed settings or None when the file does not exist)."""
    return read_json_file(project_root, SETTINGS_PATH, "Claude Code")


# Ownership test of a handler for an event.
Owns = Callable[[object, str], bool]


def merge_grouped(
    settings: dict,
    wanted: Mapping[str, tuple[str | None, dict]],
    owns: Owns,
    path: Path = SETTINGS_PATH,
    label: str = "Claude Code",
) -> dict:
    """Return a copy of `settings` with each `wanted` handler (event -> (matcher, handler)) in place.

    The layout is `{"hooks": {"<Event>": [{"matcher": ..., "hooks": [handler, ...]}]}}`: an existing
    handler of ours is replaced where it is, otherwise a new group is appended."""
    merged = deepcopy(settings)
    hooks = merged.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        raise _settings_error(path, "'hooks' must be an object", label)
    for event, (matcher, handler) in wanted.items():
        groups = hooks.setdefault(event, [])
        if not isinstance(groups, list):
            raise _settings_error(path, f"'hooks.{event}' must be a list", label)
        placed = False
        for group in groups:
            inner = group.get("hooks") if isinstance(group, dict) else None
            if not isinstance(inner, list):
                continue
            for idx, existing in enumerate(inner):
                if owns(existing, event):
                    inner[idx] = handler
                    if len(inner) == 1 and matcher is not None:
                        group["matcher"] = matcher
                    placed = True
                    break
            if placed:
                break
        if not placed:
            new_group: dict = {"hooks": [handler]}
            if matcher is not None:
                new_group = {"matcher": matcher, "hooks": [handler]}
            groups.append(new_group)
    return merged


def strip_grouped(settings: dict, events, owns: Owns) -> dict:
    """Return a copy of `settings` without our handlers of `events` (and any group left empty)."""
    stripped = deepcopy(settings)
    hooks = stripped.get("hooks")
    if not isinstance(hooks, dict):
        return stripped
    for event in events:
        groups = hooks.get(event)
        if not isinstance(groups, list):
            continue
        kept = []
        for group in groups:
            inner = group.get("hooks") if isinstance(group, dict) else None
            if isinstance(inner, list):
                remaining = [h for h in inner if not owns(h, event)]
                if len(remaining) != len(inner):
                    if not remaining:
                        continue
                    group = {**group, "hooks": remaining}
            kept.append(group)
        if kept:
            hooks[event] = kept
        else:
            hooks.pop(event)
    if not hooks:
        stripped.pop("hooks")
    return stripped


def grouped_has_ours(settings: dict | None, events, owns: Owns) -> bool:
    hooks = settings.get("hooks") if isinstance(settings, dict) else None
    if not isinstance(hooks, dict):
        return False
    for event in events:
        for group in hooks.get(event, []) if isinstance(hooks.get(event), list) else []:
            inner = group.get("hooks") if isinstance(group, dict) else None
            if isinstance(inner, list) and any(owns(h, event) for h in inner):
                return True
    return False


def merge_hooks(settings: dict) -> dict:
    """Return a copy of `settings` with the Rapid OS hooks present and up to date."""
    wanted = {event: (matcher, desired_handler(event)) for event, (_, matcher, _) in OWN_HOOKS.items()}
    return merge_grouped(settings, wanted, is_ours)


def strip_hooks(settings: dict) -> dict:
    """Return a copy of `settings` without the Rapid OS handlers (and any group left empty)."""
    return strip_grouped(settings, OWN_HOOKS, is_ours)


def hooks_installed(project_root: Path) -> bool:
    try:
        _, settings = read_settings(project_root)
    except ShortcutError:
        return False
    return grouped_has_ours(settings, OWN_HOOKS, is_ours)


@dataclass(frozen=True)
class HooksPlan:
    path: Path  # relative
    action: str  # create | update | unchanged | remove | absent
    settings: dict | None  # content to write (None = delete the file / nothing to write)
    events: tuple[str, ...] = tuple(OWN_HOOKS)
    harness: str = "claude"

    def to_dict(self) -> dict:
        return {
            "harness": self.harness,
            "path": self.path.as_posix(),
            "action": self.action,
            "events": list(self.events),
        }


def plan_install(project_root: Path) -> HooksPlan:
    _, current = read_settings(project_root)
    merged = merge_hooks(current or {})
    if current is None:
        return HooksPlan(SETTINGS_PATH, "create", merged)
    if merged == current:
        return HooksPlan(SETTINGS_PATH, "unchanged", merged)
    return HooksPlan(SETTINGS_PATH, "update", merged)


def plan_remove(project_root: Path) -> HooksPlan:
    _, current = read_settings(project_root)
    if current is None or not hooks_installed(project_root):
        return HooksPlan(SETTINGS_PATH, "absent", current)
    return HooksPlan(SETTINGS_PATH, "remove", strip_hooks(current))


def apply_plan(project_root: Path, plan: HooksPlan) -> bool:
    """Write the plan; returns True when the filesystem changed."""
    if plan.action in ("unchanged", "absent"):
        return False
    target = resolve_child_path(project_root, plan.path)
    try:
        if plan.action == "remove" and not plan.settings:
            create_backup(target)
            target.unlink()
            return True
        text = json.dumps(plan.settings, indent=2, ensure_ascii=False) + "\n"
        safe_write_text(target, text, encoding="utf-8", backup=True, create_parents=True)
    except OSError as exc:
        raise ShortcutError("RAPID1338", f"Cannot write {plan.path.as_posix()}: {exc}") from exc
    return True
