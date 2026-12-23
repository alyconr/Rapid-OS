"""Pure decision logic for the agent hooks (`rapid hook stop|pre-tool [--harness <id>]`).

No I/O here: a parsed payload (plus the NextAction and guard state, resolved by the caller)
goes in, an optional decision comes out. Project resolution, the loop-guard file and the log
live in `rapid_os.orchestration.hook_runtime`.

Claude Code hook contract, verified against the official documentation:
- Hooks reference (stdin schema, Stop and PreToolUse output, exit codes, environment):
  https://code.claude.com/docs/en/hooks
  * Every hook receives JSON on stdin with `session_id`, `transcript_path`, `cwd`,
    `permission_mode` and `hook_event_name`.
  * Stop adds `stop_hook_active`, true "when Claude Code is already continuing as a result of
    a stop hook"; Stop blocks with `{"decision": "block", "reason": "..."}` (or exit code 2 with
    the reason on stderr). Claude Code itself caps consecutive stop-hook continuations at 8.
  * PreToolUse adds `tool_name`, `tool_input` and `tool_use_id`; it denies with
    `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
    "permissionDecisionReason": "..."}}` (or exit code 2). Exit 0 without output means "no
    decision".
  * Command hooks receive `CLAUDE_PROJECT_DIR` (the directory where the session started; it does
    not change when Claude enters a worktree).
- Tool names and input fields: https://code.claude.com/docs/en/tools-reference
  * Built-in file tools: `Write` and `Edit` (`file_path`), `NotebookEdit`; shell tools: `Bash`
    and, on Windows, `PowerShell` (`command`). The docs do not list `MultiEdit` and do not
    document NotebookEdit's input fields, so any of `file_path`, `notebook_path` and `path` is
    inspected.

Other harnesses (dialects), verified against their official documentation on 2026-12-07:
- Cursor (`.cursor/hooks.json`, https://cursor.com/docs/hooks, now served by the Grok Build docs):
  * `beforeShellExecution` sends `command` and `cwd`; `preToolUse` sends `tool_name` (`Shell`,
    `Write`, `Delete`, ...), `tool_input` and `cwd`; both answer `{"permission": "allow"|"deny",
    "user_message", "agent_message"}`. For these permission hooks invalid JSON *blocks* the action,
    so the Cursor dialect always answers, with `allow` when there is nothing to deny.
  * `stop` sends `status` (`completed`, `aborted`, `error`) and `loop_count` (follow-ups already
    sent); it keeps the agent going with `{"followup_message": "..."}`. The common fields carry
    `conversation_id` and `workspace_roots`, not `cwd`.
  * The docs do not list the input fields of `Write` and `Delete`, so every path-like key is read.
- Codex (`.codex/hooks.json`, https://developers.openai.com/codex/hooks):
  * The Claude Code format: `session_id`, `cwd`, `tool_name`, `tool_input`, `stop_hook_active`;
    `PreToolUse` denies with `hookSpecificOutput.permissionDecision: "deny"` and `Stop` continues
    with `{"decision": "block", "reason": ...}`.
  * The shell tool is `Bash`; file edits are `apply_patch`, whose patch text comes in
    `tool_input.command` (`*** Add File: <path>`, `*** Update File:`, `*** Delete File:`,
    `*** Move to:`).
  * `Stop` expects JSON on stdout when it exits 0, so the Codex dialect answers `{}` when the agent
    may stop.
- VS Code, Copilot harness (`.github/hooks/*.json`, https://docs.github.com/en/copilot/reference/hooks-reference,
  verified on 2026-12-08): `preToolUse` sends `sessionId`, `cwd`, `toolName` (`bash`, `powershell`,
  `create`, `edit`, `str_replace_editor`, `apply_patch`, ...) and `toolArgs` (of unspecified type: an
  object or a JSON string); it denies with top-level `{"permissionDecision": "deny",
  "permissionDecisionReason": ...}`. `agentStop` sends `stop_hook_active` and continues with
  `{"decision": "block", "reason": ...}`. The argument names are not documented, so the command is
  read from `command` and the paths from every path-like key.
- Antigravity (`.agents/hooks.json`, https://antigravity.google/docs/hooks, verified on
  2026-12-08): `PreToolUse` sends `toolCall {name, args}` (`run_command` with `CommandLine`,
  `write_file` and `edit_file` with `Path`) plus `conversationId`, `workspacePaths` and `cwd`, and
  needs a `decision` (`allow`, `deny`, ...) with an optional `reason`. `Stop` sends
  `terminationReason` and `continuationActive`, and continues with `{"decision": "continue",
  "reason": ...}`.
- OpenCode and Pi run their hooks inside a plugin or an extension that Rapid OS writes
  (`rapid_os.adapters.hook_plugins`). That code sends `rapid hook` its own small payload,
  `{"session_id", "cwd", "tool", "args"}` (plus `stop_hook_active` for stop), and reads back
  `{"deny": true, "reason"}` or `{"continue": true, "reason"}`.

The shell analysis is best-effort: it recognises the common ways of invoking a reserved command
(chains, subshells, wrappers, `python -m rapid_os`) but cannot stop an agent determined to hide
a command (for example by building the string at runtime).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import json
import posixpath
import re
import shlex
from typing import Mapping, Sequence

from rapid_os.orchestration.actions import ActionKind, NextAction

DEFAULT_MAX_STOP_BLOCKS = 3

HARNESS_DIALECTS = ("claude", "cursor", "codex", "vscode", "antigravity", "opencode", "pi")
PLUGIN_DIALECTS = frozenset({"opencode", "pi"})

STOP_BLOCKING_KINDS = frozenset(
    {
        ActionKind.RUN_BASELINE,
        ActionKind.ACTIVATE,
        ActionKind.IMPLEMENT_TASK,
        ActionKind.VERIFY,
        ActionKind.FINISH,
    }
)

SHELL_TOOLS = frozenset({"Bash", "PowerShell"})
FILE_TOOLS = frozenset({"Write", "Edit", "MultiEdit", "NotebookEdit"})
PATH_KEYS = ("file_path", "notebook_path", "path")
# Cursor, VS Code, OpenCode and Pi do not document the input of every file tool: any of these keys is
# read (Antigravity's write_file and edit_file use `Path`).
CURSOR_PATH_KEYS = (*PATH_KEYS, "target_file", "filePath", "target_path", "old_path", "new_path", "Path")
_PATCH_PATH = re.compile(r"^\*\*\* (?:Add File|Update File|Delete File|Move to):\s*(.+?)\s*$", re.M)


class HookPayloadError(ValueError):
    """The hook stdin is not the JSON object the harness documents."""


@dataclass(frozen=True)
class HookPayload:
    event: str
    session_id: str
    cwd: str
    tool_name: str = ""
    tool_input: Mapping[str, object] | None = None
    stop_hook_active: bool = False
    # Paths the tool is about to write, when the harness does not use the Claude Code file tools
    # (Codex apply_patch, Cursor Write/Delete): checked against .rapid-os/ like a Write.
    write_paths: tuple[str, ...] = ()
    # Cursor's stop `status`: only a completed turn is continued (never an aborted or failed one).
    stop_status: str = ""


def patch_paths(patch: str) -> tuple[str, ...]:
    """Paths an apply_patch text adds, updates, deletes or moves to."""
    return tuple(match.group(1) for match in _PATCH_PATH.finditer(patch))


def _tool_input(raw: Mapping[str, object]) -> dict:
    value = raw.get("tool_input")
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return {}
    return value if isinstance(value, dict) else {}


def _parse_claude(raw: dict) -> HookPayload:
    return HookPayload(
        event=str(raw.get("hook_event_name") or ""),
        session_id=str(raw.get("session_id") or ""),
        cwd=str(raw.get("cwd") or ""),
        tool_name=str(raw.get("tool_name") or ""),
        tool_input=_tool_input(raw),
        stop_hook_active=raw.get("stop_hook_active") is True,
    )


def _parse_codex(raw: dict) -> HookPayload:
    payload = _parse_claude(raw)
    if payload.tool_name == "apply_patch":
        command = (payload.tool_input or {}).get("command")
        paths = patch_paths(command) if isinstance(command, str) else ()
        return replace(payload, write_paths=paths)
    return payload


def _parse_cursor(raw: dict) -> HookPayload:
    event = str(raw.get("hook_event_name") or "")
    roots = raw.get("workspace_roots")
    root = str(roots[0]) if isinstance(roots, list) and roots and isinstance(roots[0], str) else ""
    session = str(raw.get("conversation_id") or raw.get("session_id") or "")
    cwd = str(raw.get("cwd") or "") or root
    if event == "stop" or "loop_count" in raw:
        loops = raw.get("loop_count")
        return HookPayload(
            event=event,
            session_id=session,
            cwd=cwd,
            stop_hook_active=isinstance(loops, int) and not isinstance(loops, bool) and loops > 0,
            stop_status=str(raw.get("status") or ""),
        )
    if event == "beforeShellExecution" or ("command" in raw and "tool_name" not in raw):
        command = raw.get("command")
        return HookPayload(
            event=event,
            session_id=session,
            cwd=cwd,
            tool_name="Bash",
            tool_input={"command": command} if isinstance(command, str) else {},
        )
    tool_input = _tool_input(raw)
    tool_name = str(raw.get("tool_name") or "")
    if tool_name == "Shell":
        workdir = tool_input.get("working_directory")
        return HookPayload(
            event=event,
            session_id=session,
            cwd=workdir if isinstance(workdir, str) and workdir else cwd,
            tool_name="Bash",
            tool_input=tool_input,
        )
    paths = tuple(
        value for key in CURSOR_PATH_KEYS if isinstance(value := tool_input.get(key), str) and value
    )
    return HookPayload(
        event=event, session_id=session, cwd=cwd, tool_name=tool_name, tool_input=tool_input, write_paths=paths
    )


_SHELL_NAMES = frozenset({"bash", "powershell", "shell", "run_command", "run_in_terminal"})


def _generic_tool(event: str, session: str, cwd: str, tool: str, args: dict, command_keys=("command",)) -> HookPayload:
    """A tool call of a harness with its own tool names: shell tools become Bash, the rest are
    checked through the paths they name (and the paths of a patch text among their arguments)."""
    if tool.lower() in _SHELL_NAMES:
        command = next((args[k] for k in command_keys if isinstance(args.get(k), str)), None)
        return HookPayload(
            event=event, session_id=session, cwd=cwd, tool_name="Bash",
            tool_input={"command": command} if command is not None else {},
        )
    paths = [value for key in CURSOR_PATH_KEYS if isinstance(value := args.get(key), str) and value]
    for value in args.values():
        if isinstance(value, str) and "*** Begin Patch" in value:
            paths.extend(patch_paths(value))
    return HookPayload(
        event=event, session_id=session, cwd=cwd, tool_name=tool, tool_input=args, write_paths=tuple(paths)
    )


def _args(value: object) -> dict:
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return {"input": value}  # a raw patch text, for instance
    return value if isinstance(value, dict) else {}


def _parse_vscode(raw: dict) -> HookPayload:
    event = str(raw.get("hook_event_name") or raw.get("hookEventName") or "")
    session = str(raw.get("sessionId") or raw.get("session_id") or "")
    cwd = str(raw.get("cwd") or "")
    if "toolName" in raw or "tool_name" in raw:
        tool = str(raw.get("toolName") or raw.get("tool_name") or "")
        args = _args(raw.get("toolArgs") if "toolArgs" in raw else raw.get("tool_input"))
        return _generic_tool(event, session, cwd, tool, args)
    return HookPayload(
        event=event, session_id=session, cwd=cwd, stop_hook_active=raw.get("stop_hook_active") is True
    )


def _parse_antigravity(raw: dict) -> HookPayload:
    event = str(raw.get("hookEventName") or "")
    roots = raw.get("workspacePaths")
    root = str(roots[0]) if isinstance(roots, list) and roots and isinstance(roots[0], str) else ""
    session = str(raw.get("conversationId") or "")
    cwd = str(raw.get("cwd") or "") or root
    call = raw.get("toolCall")
    if isinstance(call, dict):
        return _generic_tool(
            event, session, cwd, str(call.get("name") or ""), _args(call.get("args")), ("CommandLine", "command")
        )
    reason = str(raw.get("terminationReason") or "")
    return HookPayload(
        event=event,
        session_id=session,
        cwd=cwd,
        stop_hook_active=raw.get("continuationActive") is True,
        # Only a turn that ended because the model had nothing left to call is continued.
        stop_status="completed" if reason in ("", "NO_TOOL_CALL") else reason,
    )


def _parse_plugin(raw: dict) -> HookPayload:
    """The payload the Rapid OS OpenCode plugin and Pi extension send (see the module docstring)."""
    session = str(raw.get("session_id") or "")
    cwd = str(raw.get("cwd") or "")
    if "tool" in raw:
        return _generic_tool("pre-tool", session, cwd, str(raw.get("tool") or ""), _args(raw.get("args")))
    return HookPayload(event="stop", session_id=session, cwd=cwd, stop_hook_active=raw.get("stop_hook_active") is True)


def parse_payload(raw: object, harness: str = "claude") -> HookPayload:
    """Normalise the hook stdin of `harness` (see HARNESS_DIALECTS) to a HookPayload."""
    if not isinstance(raw, dict):
        raise HookPayloadError("hook payload must be a JSON object")
    if harness == "cursor":
        return _parse_cursor(raw)
    if harness == "codex":
        return _parse_codex(raw)
    if harness == "vscode":
        return _parse_vscode(raw)
    if harness == "antigravity":
        return _parse_antigravity(raw)
    if harness in PLUGIN_DIALECTS:
        args = raw.get("args")
        if (harness == "pi" and raw.get("tool") == "read" and isinstance(args, dict)
                and isinstance(args.get("path"), str) and set(args) <= {"path", "offset", "limit"}
                and "*** Begin Patch" not in args["path"]):
            return HookPayload(event="pre-tool", session_id=str(raw.get("session_id") or ""),
                               cwd=str(raw.get("cwd") or ""), tool_name="read", tool_input=args)
        return _parse_plugin(raw)
    return _parse_claude(raw)


# ----------------------------------------------------------------------------- Stop


@dataclass(frozen=True)
class StopGuard:
    """Consecutive blocks issued for the same action within one session."""

    key: str
    count: int


def action_key(action: NextAction) -> str:
    return f"{action.kind.value}|{action.task_id or ''}|{','.join(action.gate_ids)}"


def _format_command(argv: Sequence[str]) -> str:
    return shlex.join(list(argv))


def stop_reason(action: NextAction) -> str:
    parts = []
    instructions = action.instructions.strip()
    if instructions:
        parts.append(instructions if instructions.endswith((".", "!", "?")) else instructions + ".")
    if action.command:
        parts.append(f"Run: `{_format_command(action.command)}`.")
        if action.after:
            parts.append(f"Then, once the work is done: `{_format_command(action.after)}`.")
    elif action.after:
        parts.append(
            f"Do the work for {action.task_id or 'the task'}, then run: `{_format_command(action.after)}`."
        )
    parts.append("Run `rapid next --json` for the full state; do not stop until the run reaches await_human_approval.")
    return " ".join(parts)


def decide_stop(
    payload: HookPayload,
    action: NextAction | None,
    guard: StopGuard | None,
    max_blocks: int = DEFAULT_MAX_STOP_BLOCKS,
) -> tuple[dict | None, StopGuard | None]:
    """Return (output, new_guard). `output` is None when the agent may stop.

    Blocks only while the run still has work the agent can do (baseline, activation, task,
    verification, finish). It never blocks on author_spec, await_human_approval, blocked (which
    includes the `rapid abort` proposed after a rejected review) or done.
    """
    if action is None or action.kind not in STOP_BLOCKING_KINDS:
        return None, None
    if payload.stop_status and payload.stop_status != "completed":
        return None, None  # Cursor: the person aborted the turn, or it failed

    key = action_key(action)
    # A stop that does not come from a previous block is a fresh attempt: the count restarts.
    previous = guard.count if (guard and guard.key == key and payload.stop_hook_active) else 0
    if previous >= max_blocks:
        return None, StopGuard(key, previous)

    output = {"decision": "block", "reason": stop_reason(action)}
    return output, StopGuard(key, previous + 1)


EXPLORE_GUARD_KEY = "explore"


def decide_explore_stop(
    payload: HookPayload, reminder: str | None, guard: StopGuard | None, max_blocks: int = DEFAULT_MAX_STOP_BLOCKS
) -> tuple[dict | None, StopGuard | None]:
    """The reminder of an exploration session (`rapid explore`): changes without a note. It blocks at most
    once per turn: the stop that follows the reminder always passes, and `max_blocks` 0 turns it off."""
    if not reminder or max_blocks <= 0:
        return None, None
    if payload.stop_status and payload.stop_status != "completed":
        return None, None
    if payload.stop_hook_active and guard is not None and guard.key == EXPLORE_GUARD_KEY:
        return None, guard
    return {"decision": "block", "reason": reminder}, StopGuard(EXPLORE_GUARD_KEY, 1)


# ------------------------------------------------------------------------- PreToolUse

_ENV_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_PYTHON = re.compile(r"^(python|python\d+(\.\d+)*|py|pypy\d*)$")
_RAPID_PROGRAMS = frozenset({"rapid", "rapid.py"})
_SHELLS = frozenset({"bash", "sh", "zsh", "dash", "ksh", "fish", "powershell", "pwsh", "cmd"})
_SHELL_COMMAND_FLAGS = frozenset({"-c", "-command", "-commandwithargs", "/c", "-lc", "-ic"})
_KEYWORDS = frozenset({"if", "then", "else", "elif", "fi", "do", "done", "while", "until", "for", "!", "{", "}", "time"})
_WRAPPERS = {
    # wrapper -> options that consume the following token
    "env": {"-u", "-C", "-S", "--unset", "--chdir"},
    "command": set(),
    "builtin": set(),
    "exec": {"-a"},
    "nohup": set(),
    "nice": {"-n"},
    "ionice": {"-c", "-n"},
    "stdbuf": {"-i", "-o", "-e"},
    "setsid": set(),
    "sudo": {"-u", "-g", "-h", "-p", "-C", "-D", "-R", "-T", "-U"},
    "doas": {"-u", "-C"},
    "timeout": {"-s", "-k"},
    "xargs": {"-I", "-n", "-P", "-d", "-L", "-s", "-E", "-a"},
    "watch": {"-n", "-d"},
}
_RUNNERS = frozenset({"uv", "poetry", "pipenv", "pipx"})
_WRITERS_ANY = frozenset(
    {
        "tee", "mv", "rm", "rmdir", "touch", "truncate", "ln", "unlink", "shred", "install",
        # PowerShell cmdlets and aliases
        "set-content", "add-content", "out-file", "remove-item", "new-item", "copy-item",
        "move-item", "clear-content", "rename-item", "ri", "rni", "mi", "ni", "sc", "ac", "del", "erase",
    }
)
_WRITERS_LAST = frozenset({"cp", "copy"})

# Programs that run a command string like `bash -c`: `script -qec CMD /dev/null` (a pty wrapper
# that also defeats the TTY check of `rapid approve`), `su -c CMD`, `runuser -c CMD`.
_COMMAND_STRING_PROGRAMS = frozenset({"script", "su", "runuser"})
_NO_CLUSTER_SHELLS = frozenset({"powershell", "pwsh", "cmd"})
_SHORT_C_CLUSTER = re.compile(r"^-[a-z]*c$")  # -c, -lc, -qc, -qec ...
_FIND_EXEC_FLAGS = frozenset({"-exec", "-execdir", "-ok", "-okdir"})
_FIND_EXEC_END = frozenset({";", "+", "\\;"})

# Variables that tell `rapid approve` it is running inside an agent session.
_AGENT_ENV_NAMES = frozenset({"claude_code_child_session", "claudecode"})
_ENV_BUILTINS = frozenset({"export", "declare", "typeset", "readonly", "local", "setenv"})
_ENV_UNSETTERS = frozenset({"unset", "unsetenv"})
_PS_ENV_TAMPER = (
    # The lookahead sits right after "=" so backtracking over the spaces cannot sneak past it.
    re.compile(r"\$env:\s*(CLAUDE_CODE_CHILD_SESSION|CLAUDECODE)\b\s*=(?!\s*['\"]?1['\"]?\s*(?:$|[;|&)]))", re.I),
    re.compile(
        r"\b(remove-item|ri|del|erase|rm|rd|clear-item|cli|set-item|si|clear-content)\b[^;|&\n]*\benv:[\\/]?\s*"
        r"(CLAUDE_CODE_CHILD_SESSION|CLAUDECODE)\b",
        re.I,
    ),
    re.compile(r"SetEnvironmentVariable\(\s*['\"](CLAUDE_CODE_CHILD_SESSION|CLAUDECODE)['\"]", re.I),
    re.compile(r"\bset\s+(CLAUDE_CODE_CHILD_SESSION|CLAUDECODE)\s*=", re.I),  # cmd.exe
)

_RESERVED = {
    ("approve",): "approve",
    ("abort",): "abort",
    ("run", "gate"): "run gate",
    ("run", "status"): "run status",
    ("evidence", "add"): "evidence add",
    ("spec", "status"): "spec status",
    ("prototype", "graduate"): "prototype graduate",
    ("setup", "set", "architecture-style"): "setup set architecture-style",
    ("setup", "set", "design-rules"): "setup set design-rules",
    ("explore", "clean"): "explore clean",
    ("note", "seal"): "note seal",
}

# `rapid start`: refused in the agent session of a run that finished (RAPID1468, see fresh_session.py).
_START = {("start",): "start"}

_PYTHON_CODE_HINT = re.compile(
    r"\b(approve|abort)\b|run['\", ]+(gate|status)|evidence['\", ]+add|spec['\", ]+status"
    r"|prototype['\", ]+graduate|architecture-style|design-rules|explore['\", ]+clean|note['\", ]+seal"
)


def _base(token: str) -> str:
    name = token.replace("\\", "/").rsplit("/", 1)[-1].lower()
    for ext in (".exe", ".cmd", ".bat", ".ps1"):
        if name.endswith(ext):
            return name[: -len(ext)]
    return name


def _strip_heredocs(command: str) -> str:
    lines = command.split("\n")
    out: list[str] = []
    delimiter: str | None = None
    for line in lines:
        if delimiter is not None:
            if line.strip() == delimiter:
                delimiter = None
            continue
        out.append(line)
        match = re.search(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1", line)
        if match:
            delimiter = match.group(2)
    return "\n".join(out)


def _extract_substitutions(command: str) -> tuple[str, list[str]]:
    """Pull out $(...), <(...), >(...) and `...` bodies; return the outer text and the bodies."""
    inner: list[str] = []
    out: list[str] = []
    i = 0
    n = len(command)
    while i < n:
        ch = command[i]
        if ch in "$<>" and i + 1 < n and command[i + 1] == "(":
            depth = 1
            j = i + 2
            while j < n and depth:
                if command[j] == "(":
                    depth += 1
                elif command[j] == ")":
                    depth -= 1
                j += 1
            inner.append(command[i + 2 : j - 1 if depth == 0 else j])
            out.append(" SUBST ")
            i = j
            continue
        if ch == "`":
            j = command.find("`", i + 1)
            if j == -1:
                j = n
            inner.append(command[i + 1 : j])
            out.append(" SUBST ")
            i = j + 1
            continue
        out.append(ch)
        i += 1
    return "".join(out), inner


def _tokenize(text: str) -> list[list[str]]:
    """Split into simple commands; each is a token list with redirections as separate tokens."""
    commands: list[list[str]] = []
    tokens: list[str] = []
    buf: list[str] = []
    in_token = False
    quote: str | None = None
    i = 0
    n = len(text)

    def flush_token() -> None:
        nonlocal in_token
        if in_token:
            tokens.append("".join(buf))
            buf.clear()
            in_token = False

    def flush_command() -> None:
        flush_token()
        if tokens:
            commands.append(list(tokens))
            tokens.clear()

    while i < n:
        ch = text[i]
        if quote:
            if ch == quote:
                quote = None
            elif ch == "\\" and quote == '"' and i + 1 < n and text[i + 1] in '"\\$`':
                buf.append(text[i + 1])
                i += 1
            else:
                buf.append(ch)
            i += 1
            continue
        if ch in "'\"":
            quote = ch
            in_token = True
            i += 1
            continue
        if ch == "\\" and i + 1 < n and text[i + 1] in " \t\"'\\$`;&|<>()":
            buf.append(text[i + 1])
            in_token = True
            i += 2
            continue
        if ch in " \t\r":
            flush_token()
            i += 1
            continue
        if ch in "\n;()":
            flush_command()
            i += 1
            continue
        if ch == "|":
            flush_command()
            i += 2 if text[i : i + 2] == "||" else 1
            continue
        if ch == "&":
            if text[i : i + 2] == "&>":
                flush_token()
                op = "&>>" if text[i : i + 3] == "&>>" else "&>"
                tokens.append(op)
                i += len(op)
                continue
            flush_command()
            i += 2 if text[i : i + 2] == "&&" else 1
            continue
        if ch in "<>":
            fd_only = in_token and "".join(buf).isdigit()
            if fd_only:
                buf.clear()
                in_token = False
            else:
                flush_token()
            j = i
            while j < n and text[j] in "<>|&" and j - i < 3:
                j += 1
            tokens.append(text[i:j])
            i = j
            continue
        buf.append(ch)
        in_token = True
        i += 1
    flush_command()
    return commands


def _split_redirections(tokens: list[str]) -> tuple[list[str], list[str]]:
    words: list[str] = []
    targets: list[str] = []
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t and t[0] in "<>&" and set(t) <= set("<>|&"):
            if ">" in t and i + 1 < len(tokens):
                targets.append(tokens[i + 1])
            i += 2
            continue
        words.append(t)
        i += 1
    return words, targets


def _skip_wrappers(words: list[str]) -> list[str]:
    i = 0
    while i < len(words):
        word = words[i]
        base = _base(word)
        if _ENV_ASSIGN.match(word) or base in _KEYWORDS:
            i += 1
            continue
        if base in _WRAPPERS:
            valued = _WRAPPERS[base]
            i += 1
            while i < len(words):
                tok = words[i]
                if tok in valued:
                    i += 2
                elif tok.startswith("-") or _ENV_ASSIGN.match(tok):
                    i += 1
                elif base == "timeout" and re.match(r"^[0-9.]+[smhd]?$", tok):
                    i += 1
                else:
                    break
            continue
        if base in _RUNNERS and i + 1 < len(words) and words[i + 1] in ("run", "tool"):
            i += 2
            if i < len(words) and words[i - 1] == "tool" and words[i] == "run":
                i += 1
            continue
        break
    return words[i:]


def _positionals(args: Sequence[str]) -> list[str]:
    return [a for a in args if not a.startswith("-")]


@dataclass(frozen=True)
class ReservedUse:
    command: str  # approve | abort | run gate | ...
    gate: str | None = None


def _reserved_in_rapid_args(args: Sequence[str], table=None) -> ReservedUse | None:
    if any(a in ("--help", "-h") for a in args):
        return None  # argparse prints the help and exits: nothing is approved or changed
    positional = _positionals(args)
    for pattern, name in (table or _RESERVED).items():
        if tuple(p.lower() for p in positional[: len(pattern)]) == pattern:
            gate = None
            if name == "approve":
                gate = next((p for p in positional[1:] if p.startswith("gate.")), None)
            return ReservedUse(name, gate)
    return None


def _python_rapid_args(args: Sequence[str]) -> list[str] | None:
    """Arguments passed to rapid when python is running rapid_os or rapid.py, else None."""
    i = 0
    while i < len(args):
        a = args[i]
        if a == "-m" and i + 1 < len(args):
            module = args[i + 1]
            if module == "rapid_os" or module.startswith("rapid_os."):
                return list(args[i + 2 :])
            return None
        if a in ("-W", "-X", "-c"):
            if a == "-c" and i + 1 < len(args):
                return None
            i += 2
            continue
        if a.startswith("-"):
            i += 1
            continue
        return list(args[i + 1 :]) if _base(a) in _RAPID_PROGRAMS else None
    return None


def _shell_payload(program: str, args: Sequence[str]) -> str | None:
    """The command string a shell-like program runs (`bash -c`, `script -qec`, `su -c`, eval)."""
    base = _base(program)
    if base == "eval":
        return " ".join(args)
    if base in _SHELLS or base in _COMMAND_STRING_PROGRAMS:
        clusters = base not in _NO_CLUSTER_SHELLS
        for idx, a in enumerate(args):
            if a.startswith("--command="):
                return a[len("--command="):]
            if idx + 1 >= len(args):
                continue
            if a.lower() in _SHELL_COMMAND_FLAGS or a == "--command":
                return " ".join(args[idx + 1 :])
            if clusters and _SHORT_C_CLUSTER.match(a):
                return " ".join(args[idx + 1 :])
    return None


def _exec_subcommands(args: Sequence[str]) -> list[list[str]]:
    """Commands run by `find ... -exec CMD ... ;|+` (also -execdir, -ok, -okdir)."""
    subs: list[list[str]] = []
    i = 0
    while i < len(args):
        if args[i] in _FIND_EXEC_FLAGS:
            j = i + 1
            sub: list[str] = []
            while j < len(args) and args[j] not in _FIND_EXEC_END:
                sub.append(args[j])
                j += 1
            subs.append(sub)
            i = j
        i += 1
    return subs


def _reserved_in_words(words: list[str], depth: int, table=None) -> ReservedUse | None:
    if depth > 4:
        return None
    words = _skip_wrappers(words)
    if not words:
        return None
    program, args = words[0], words[1:]
    nested = _shell_payload(program, args)
    if nested is not None:
        return find_reserved_use(nested, depth + 1, table)
    base = _base(program)
    if base in _RAPID_PROGRAMS:
        return _reserved_in_rapid_args(args, table)
    if _PYTHON.match(base):
        rapid_args = _python_rapid_args(args)
        if rapid_args is not None:
            return _reserved_in_rapid_args(rapid_args, table)
        if "-c" in args and table is None:
            at = args.index("-c") + 1
            code = args[at] if at < len(args) else ""
            if "rapid_os" in code and _PYTHON_CODE_HINT.search(code):
                if "graduate" in code:
                    return ReservedUse("prototype graduate")
                if "architecture-style" in code:
                    return ReservedUse("setup set architecture-style")
                if "design-rules" in code:
                    return ReservedUse("setup set design-rules")
                if "seal" in code:
                    return ReservedUse("note seal")
                return ReservedUse("approve" if "approve" in code else "abort")
        return None
    if base == "find":
        for sub in _exec_subcommands(args):
            found = _reserved_in_words(sub, depth + 1, table)
            if found:
                return found
    return None


def find_reserved_use(command: str, depth: int = 0, table=None) -> ReservedUse | None:
    """First reserved rapid invocation found anywhere in a shell command line (`table`: other commands to find, in
    the shape of _RESERVED)."""
    if depth > 4 or not command.strip():
        return None
    outer, inner = _extract_substitutions(_strip_heredocs(command))
    for body in inner:
        found = find_reserved_use(body, depth + 1, table)
        if found:
            return found
    for tokens in _tokenize(outer):
        words, _ = _split_redirections(tokens)
        found = _reserved_in_words(words, depth, table)
        if found:
            return found
    return None


def find_rapid_start(command: str) -> bool:
    """Whether a shell command line runs `rapid start` anywhere."""
    return find_reserved_use(command, table=_START) is not None


def _assignment_tamper(token: str) -> str | None:
    if not _ENV_ASSIGN.match(token):
        return None
    name, _, value = token.partition("=")
    if name.lower() in _AGENT_ENV_NAMES and value.strip() != "1":
        return name
    return None


def _env_tamper_in_words(words: list[str]) -> str | None:
    """Prefixes, `env -u`, `unset`, `export` that drop or redefine the agent-session variables."""
    i, n = 0, len(words)
    while i < n:
        word = words[i]
        hit = _assignment_tamper(word)
        if hit:
            return hit
        if _ENV_ASSIGN.match(word):
            i += 1
            continue
        base = _base(word)
        if base in _KEYWORDS:
            i += 1
            continue
        if base in _WRAPPERS:
            valued = _WRAPPERS[base]
            i += 1
            while i < n:
                tok = words[i]
                if base == "env":
                    if tok in ("-u", "--unset") and i + 1 < n:
                        if words[i + 1].lower() in _AGENT_ENV_NAMES:
                            return words[i + 1]
                        i += 2
                        continue
                    if tok.startswith("--unset=") and tok[len("--unset="):].lower() in _AGENT_ENV_NAMES:
                        return tok[len("--unset="):]
                    if tok.startswith("-u") and not tok.startswith("--") and tok[2:].lower() in _AGENT_ENV_NAMES:
                        return tok[2:]
                    if tok in ("-i", "--ignore-environment", "-"):
                        return "CLAUDE_CODE_CHILD_SESSION"  # env -i wipes the whole environment
                hit = _assignment_tamper(tok)
                if hit:
                    return hit
                if tok in valued:
                    i += 2
                elif tok.startswith("-") or _ENV_ASSIGN.match(tok):
                    i += 1
                elif base == "timeout" and re.match(r"^[0-9.]+[smhd]?$", tok):
                    i += 1
                else:
                    break
            continue
        rest = words[i + 1 :]
        if base in _ENV_UNSETTERS:
            return next((tok for tok in rest if tok.lower() in _AGENT_ENV_NAMES), None)
        if base in _ENV_BUILTINS:
            for tok in rest:
                hit = _assignment_tamper(tok)
                if hit:
                    return hit
            if "-n" in rest:  # export -n NAME removes the export attribute
                return next((tok for tok in rest if tok.lower() in _AGENT_ENV_NAMES), None)
        return None
    return None


def _env_tamper_in_command(words: list[str], depth: int) -> str | None:
    if depth > 4:
        return None
    hit = _env_tamper_in_words(words)
    if hit:
        return hit
    words = _skip_wrappers(words)
    if not words:
        return None
    program, args = words[0], words[1:]
    nested = _shell_payload(program, args)
    if nested is not None:
        return find_env_tamper(nested, depth + 1)
    if _base(program) == "find":
        for sub in _exec_subcommands(args):
            hit = _env_tamper_in_command(sub, depth + 1)
            if hit:
                return hit
    return None


def find_env_tamper(command: str, depth: int = 0) -> str | None:
    """Name of the agent-session variable that the command removes or redefines, if any.

    CLAUDE_CODE_CHILD_SESSION (and CLAUDECODE) are what make `rapid approve` refuse to run inside
    an agent session; clearing them would lift that guard.
    """
    if depth > 4 or not command.strip():
        return None
    for pattern in _PS_ENV_TAMPER:
        match = pattern.search(command)
        if match:
            return match.group(1)
    outer, inner = _extract_substitutions(_strip_heredocs(command))
    for body in inner:
        hit = find_env_tamper(body, depth + 1)
        if hit:
            return hit
    for tokens in _tokenize(outer):
        words, _ = _split_redirections(tokens)
        hit = _env_tamper_in_command(words, depth)
        if hit:
            return hit
    return None


def _norm_path(path: str, cwd: str) -> str:
    text = path.replace("\\", "/")
    is_abs = text.startswith("/") or re.match(r"^[A-Za-z]:/", text) is not None
    if not is_abs and cwd:
        text = posixpath.join(cwd.replace("\\", "/"), text)
    return posixpath.normpath(text).lower()


def is_protected_path(path: str, cwd: str, protected_dirs: Sequence[str]) -> bool:
    """True if `path` is inside one of the `.rapid-os` directories (compared case-insensitively)."""
    if not path:
        return False
    if path.startswith(("$", "~")):
        # Cannot be resolved without a shell: a literal .rapid-os segment is enough to refuse it.
        return ".rapid-os" in path.replace("\\", "/").split("/")
    resolved = _norm_path(path, cwd)
    for directory in protected_dirs:
        d = directory.replace("\\", "/").rstrip("/").lower()
        if resolved == d or resolved.startswith(d + "/"):
            return True
    return False


def _protected_write_in_words(words: list[str], cwd: str, protected_dirs: Sequence[str], depth: int) -> str | None:
    if depth > 4:
        return None
    words = _skip_wrappers(words)
    if not words:
        return None
    program, args = words[0], words[1:]
    nested = _shell_payload(program, args)
    if nested is not None:
        return find_protected_write(nested, cwd, protected_dirs, depth + 1)
    base = _base(program)
    positional = _positionals(args)
    candidates: list[str] = []
    if base in _WRITERS_ANY:
        candidates = positional
    elif base in _WRITERS_LAST:
        candidates = positional[-1:]
        for idx, a in enumerate(args):
            if a in ("-t", "--target-directory") and idx + 1 < len(args):
                candidates.append(args[idx + 1])
    elif base in ("sed", "perl", "gsed") and any(
        a == "--in-place" or (a.startswith("-") and not a.startswith("--") and "i" in a[1:])
        for a in args
    ):
        candidates = positional
    elif base == "dd":
        candidates = [a[3:] for a in args if a.startswith("of=")]
    elif base == "find":
        if "-delete" in args:
            start_paths: list[str] = []
            for a in args:
                if a.startswith(("-", "(", "!")):
                    break
                start_paths.append(a)
            candidates = start_paths
        for sub in _exec_subcommands(args):
            found = _protected_write_in_words(sub, cwd, protected_dirs, depth + 1)
            if found:
                return found
    for candidate in candidates:
        if is_protected_path(candidate, cwd, protected_dirs):
            return candidate
    return None


def find_protected_write(command: str, cwd: str, protected_dirs: Sequence[str], depth: int = 0) -> str | None:
    """Return the offending path when the shell command writes inside `.rapid-os/` (best-effort)."""
    if depth > 4 or not command.strip():
        return None
    outer, inner = _extract_substitutions(_strip_heredocs(command))
    for body in inner:
        found = find_protected_write(body, cwd, protected_dirs, depth + 1)
        if found:
            return found
    for tokens in _tokenize(outer):
        words, redirect_targets = _split_redirections(tokens)
        for target in redirect_targets:
            if is_protected_path(target, cwd, protected_dirs):
                return target
        found = _protected_write_in_words(words, cwd, protected_dirs, depth)
        if found:
            return found
    return None


@dataclass(frozen=True)
class PreToolDecision:
    reason: str


def _approve_reason(use: ReservedUse) -> str:
    if use.command == "approve":
        typed = f"rapid approve {use.gate}" if use.gate else "rapid approve <gate-id>"
        return (
            "Human gates are approved by a person, never by the agent. Ask the person to run "
            f"`{typed}` in their own terminal, summarise the evidence for them, and meanwhile follow "
            "`rapid next --json`."
        )
    if use.command == "abort":
        return (
            "Aborting a run is the person's decision. Explain why the run cannot continue and ask "
            "them to run `rapid abort` in their own terminal; meanwhile follow `rapid next --json`."
        )
    if use.command == "setup set design-rules":
        return "Only a person may change project design rules. Use rapid arch rules to see supported rules."
    if use.command in ("prototype graduate", "setup set architecture-style"):
        return (
            f"`rapid {use.command}` is the person's decision: how the project goes on is not the agent's to choose. "
            "Explain what it changes (see GRADUATION.md or `rapid prototype summary`) and ask them to run it in "
            "their own terminal."
        )
    return (
        f"`rapid {use.command}` is reserved for the person and changes the ledger outside the porcelain "
        "flow. Run `rapid next --json` and follow action.command instead."
    )


_SSH_SIGN_RE = re.compile(r"ssh-keygen(\.exe)?\b.*\s-Y\s*sign\b", re.IGNORECASE | re.DOTALL)
SIGNING_DENIAL = (
    "The SSH key that signs approvals belongs to the person: an agent does not sign, read or change it "
    "(`{what}`). Approvals are the person's, in their own terminal (`rapid approve`). Run `rapid next --json` "
    "and follow action.command instead."
)


def find_signing_use(command: str, signing_key: str | None = None) -> str | None:
    """`ssh-keygen -Y sign`, or a mention of the person's signing key (best effort, like the rest of the hook)."""
    if _SSH_SIGN_RE.search(command):
        return "ssh-keygen -Y sign"
    if signing_key:
        normalized = command.replace("\\", "/")
        key = signing_key.replace("\\", "/")
        for needle in (key, key.rsplit("/", 1)[-1]):
            if needle and needle in normalized:
                return needle
    return None


def decide_pre_tool(
    payload: HookPayload,
    protected_dirs: Sequence[str],
    signing_key: str | None = None,
    fresh_session: str | None = None,
) -> PreToolDecision | None:
    """Return a denial for reserved rapid commands, for edits inside `.rapid-os/` and for the use of the person's
    signing key (`signing_key`, from ~/.rapid-os/signing.json), else None. `fresh_session` is the denial for
    `rapid start` when this agent session worked on a run that finished (RAPID1468), or None."""
    tool_input = payload.tool_input or {}
    cwd = payload.cwd

    if payload.tool_name in SHELL_TOOLS:
        command = tool_input.get("command")
        if not isinstance(command, str):
            return None
        use = find_reserved_use(command)
        if use:
            return PreToolDecision(_approve_reason(use))
        if fresh_session and find_rapid_start(command):
            return PreToolDecision(fresh_session)
        signing = find_signing_use(command, signing_key)
        if signing:
            return PreToolDecision(SIGNING_DENIAL.format(what=signing))
        tampered = find_env_tamper(command)
        if tampered:
            return PreToolDecision(
                f"Removing or redefining {tampered} would lift the guard that keeps human gates for the "
                "person. Do not change the agent-session environment: run `rapid next --json` and follow "
                "action.command instead."
            )
        offending = find_protected_write(command, cwd, protected_dirs)
        if offending:
            return PreToolDecision(
                f"`{offending}` is inside .rapid-os/, which only the rapid commands may change (the ledger "
                "is append-only). Run `rapid next --json` and use its commands instead of writing there."
            )
        return None

    candidates = list(payload.write_paths)
    if payload.tool_name in FILE_TOOLS:
        candidates.extend(value for key in PATH_KEYS if isinstance(value := tool_input.get(key), str))
    for value in candidates:
        if signing_key and find_signing_use(value, signing_key):
            return PreToolDecision(SIGNING_DENIAL.format(what=value))
        if is_protected_path(value, cwd, protected_dirs):
            return PreToolDecision(
                f"`{value}` is inside .rapid-os/, which only the rapid commands may change (the ledger "
                "is append-only). Run `rapid next --json` and use its commands instead of editing there."
            )
    return None


def pre_tool_output(decision: PreToolDecision, harness: str = "claude") -> dict:
    if harness == "cursor":
        return {
            "permission": "deny",
            "user_message": f"Rapid OS: {decision.reason}",
            "agent_message": decision.reason,
        }
    if harness == "vscode":
        return {"permissionDecision": "deny", "permissionDecisionReason": decision.reason}
    if harness == "antigravity":
        return {"decision": "deny", "reason": decision.reason}
    if harness in PLUGIN_DIALECTS:
        return {"deny": True, "reason": decision.reason}
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": decision.reason,
        }
    }


def stop_output(output: dict, harness: str = "claude") -> dict:
    """The Claude Code stop block (`decide_stop`) in the harness's own words."""
    reason = str(output.get("reason") or "")
    if harness == "cursor":
        return {"followup_message": reason}
    if harness == "antigravity":
        return {"decision": "continue", "reason": reason}
    if harness in PLUGIN_DIALECTS:
        return {"continue": True, "reason": reason}
    return output  # Claude Code, Codex and VS Code: {"decision": "block", "reason": ...}


def no_decision_output(event: str, harness: str) -> str:
    """What the hook prints when it has nothing to deny or block.

    Cursor blocks a permission hook whose output is not valid JSON, so it gets an explicit allow;
    Codex expects JSON from Stop and Antigravity requires a `decision`. VS Code and the Rapid OS
    plugins get `{}`. Claude Code takes an empty stdout as "no decision"."""
    if harness == "cursor" and event == "pre-tool":
        return json.dumps({"permission": "allow"})
    if harness == "codex" and event == "stop":
        return "{}"
    if harness == "antigravity":
        return json.dumps({"decision": "allow"})
    if harness == "vscode" or harness in PLUGIN_DIALECTS:
        return "{}"
    return ""
