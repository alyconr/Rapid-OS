"""Runtime for `rapid hook stop|pre-tool [--harness <id>]`: project resolution, loop-guard state and log.

The decisions themselves are pure (`rapid_os.orchestration.hooks`). Everything that can go wrong
here is swallowed: a hook must never break the agent, so internal errors become "exit 0, no
output" plus a line in `.rapid-os/scratch/hooks.log`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import time
from typing import Mapping

from rapid_os.core.config import load_project_config
from rapid_os.core.filesystem import safe_write_text
from rapid_os.core.paths import RAPID_HOME
from rapid_os.orchestration.hooks import (
    DEFAULT_MAX_STOP_BLOCKS,
    StopGuard,
    decide_explore_stop,
    decide_pre_tool,
    decide_stop,
    no_decision_output,
    parse_payload,
    pre_tool_output,
    stop_output,
)
from rapid_os.orchestration.lifecycle import execute_next
from rapid_os.orchestration.session import load_session

RAPID_DIR_NAME = ".rapid-os"
GUARD_FILE = "hooks.json"
LOG_FILE = "hooks.log"
LOG_MAX_BYTES = 256_000
GUARD_MAX_SESSIONS = 20
# The variable each harness sets to the project directory, for when the payload has no `cwd`.
PROJECT_DIR_ENV = {"claude": "CLAUDE_PROJECT_DIR", "cursor": "CURSOR_PROJECT_DIR"}


@dataclass(frozen=True)
class HookProject:
    root: Path  # repository that owns the ledger (.rapid-os/)
    workspace: Path | None = None  # the run's isolated worktree, when the hook runs inside it

    @property
    def rapid_dir(self) -> Path:
        return self.root / RAPID_DIR_NAME

    @property
    def protected_dirs(self) -> tuple[str, ...]:
        dirs = [self.rapid_dir.resolve().as_posix()]
        if self.workspace is not None:
            dirs.append((self.workspace / RAPID_DIR_NAME).resolve().as_posix())
        return tuple(dirs)


def _same_path(a: Path, b: Path) -> bool:
    try:
        return os.path.normcase(str(a.resolve())) == os.path.normcase(str(b.resolve()))
    except OSError:
        return False


def _main_repo_of_worktree(directory: Path) -> Path | None:
    """If `directory` is a git linked worktree (its `.git` is a file), return the main repo root."""
    git_entry = directory / ".git"
    if not git_entry.is_file():
        return None
    try:
        text = git_entry.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    if not text.startswith("gitdir:"):
        return None
    gitdir = Path(text[len("gitdir:"):].strip())
    if not gitdir.is_absolute():
        gitdir = (directory / gitdir).resolve()
    # <main>/.git/worktrees/<name>
    if gitdir.parent.name != "worktrees" or gitdir.parent.parent.name != ".git":
        return None
    return gitdir.parent.parent.parent


def find_project(cwd: str | os.PathLike | None) -> HookProject | None:
    """Walk up from `cwd` to the directory owning `.rapid-os/`.

    Inside a worktree created by `rapid start --worktree` (recorded as `workspace_path` in the
    main repository's session.json) the ledger of the main repository is used.
    """
    if not cwd:
        return None
    start = Path(cwd)
    try:
        start = start.resolve()
    except OSError:
        return None
    for directory in (start, *start.parents):
        main = _main_repo_of_worktree(directory)
        if main is not None and (main / RAPID_DIR_NAME / "session.json").is_file():
            session = load_session(main / RAPID_DIR_NAME)
            if session and session.workspace_path and _same_path(Path(session.workspace_path), directory):
                return HookProject(root=main, workspace=directory)
        candidate = directory / RAPID_DIR_NAME
        # ~/.rapid-os is the Rapid OS installation (RAPID_HOME), not a project ledger.
        if candidate.is_dir() and not _same_path(candidate, Path(RAPID_HOME)):
            return HookProject(root=directory)
    return None


# ------------------------------------------------------------------------------ files


def _scratch(project: HookProject) -> Path:
    return project.rapid_dir / "scratch"


def log_event(project: HookProject | None, event: str, message: str) -> None:
    if project is None:
        return
    try:
        scratch = _scratch(project)
        scratch.mkdir(parents=True, exist_ok=True)
        log = scratch / LOG_FILE
        if log.exists() and log.stat().st_size > LOG_MAX_BYTES:
            os.replace(log, scratch / (LOG_FILE + ".1"))
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with open(log, "a", encoding="utf-8") as handle:
            handle.write(f"{stamp} [{event}] {message}\n")
    except OSError:
        pass


def _read_guards(project: HookProject) -> dict:
    path = _scratch(project) / GUARD_FILE
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    sessions = data.get("sessions") if isinstance(data, dict) else None
    return sessions if isinstance(sessions, dict) else {}


def _write_guards(project: HookProject, sessions: dict) -> None:
    newest = sorted(sessions.items(), key=lambda kv: kv[1].get("t", 0), reverse=True)[:GUARD_MAX_SESSIONS]
    payload = json.dumps({"sessions": dict(newest)}, indent=2, sort_keys=True) + "\n"
    safe_write_text(_scratch(project) / GUARD_FILE, payload, encoding="utf-8", create_parents=True)


def max_stop_blocks(project: HookProject) -> int:
    """`hooks.max_stop_blocks` in .rapid-os/config.json (default 3; 0 disables blocking)."""
    config = load_project_config(project.rapid_dir / "config.json")
    hooks = config.get("hooks") if isinstance(config, dict) else None
    value = hooks.get("max_stop_blocks") if isinstance(hooks, dict) else None
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return value
    if value is not None:
        log_event(project, "config", f"ignoring invalid hooks.max_stop_blocks={value!r}")
    return DEFAULT_MAX_STOP_BLOCKS


# ------------------------------------------------------------------------------ hooks


def _handle_stop(payload, project: HookProject, templates_dir, harness: str = "claude") -> str:
    session = load_session(project.rapid_dir)
    key = payload.session_id or "default"
    if harness != "claude":
        key = f"{harness}:{key}"
    sessions = _read_guards(project)
    entry = sessions.get(key)
    guard = StopGuard(str(entry["key"]), int(entry["count"])) if isinstance(entry, dict) and "key" in entry else None
    if session is None:
        # No run: in a prototype, the exploration session may remind the agent to write its notes.
        output, new_guard = decide_explore_stop(payload, _explore_reminder(project), guard, max_stop_blocks(project))
    else:
        code, action = execute_next(
            project.root,
            project.rapid_dir,
            config_file=project.rapid_dir / "config.json",
            templates_dir=templates_dir,
        )
        if code != 0:
            return ""
        output, new_guard = decide_stop(payload, action, guard, max_stop_blocks(project))

    changed = False
    if new_guard is None:
        changed = sessions.pop(key, None) is not None
    elif guard != new_guard:
        sessions[key] = {"key": new_guard.key, "count": new_guard.count, "t": int(time.time())}
        changed = True
    if changed:
        _write_guards(project, sessions)
    return json.dumps(stop_output(output, harness)) if output else ""


def _explore_reminder(project: HookProject) -> str | None:
    """The reminder of the active exploration session, if it has one; never an error."""
    try:
        from rapid_os.domain.explore import stop_reminder
        from rapid_os.orchestration.explore import explore_view, sessions_dir

        if not sessions_dir(project.rapid_dir).is_dir():
            return None
        return stop_reminder(explore_view(project.root, project.rapid_dir, with_secrets=False))
    except Exception as exc:  # noqa: BLE001 - a hook never breaks the agent
        log_event(project, "stop", f"explore reminder skipped: {exc}")
        return None


def _handle_pre_tool(payload, project: HookProject, harness: str = "claude") -> str:
    signing_key = None
    try:  # best effort: a hook never fails because the signing config cannot be read
        from rapid_os.adapters.ssh_signing import load_signing_config

        config = load_signing_config()
        signing_key = str(config.key) if config else None
    except Exception:
        signing_key = None
    decision = decide_pre_tool(payload, project.protected_dirs, signing_key, _fresh_session(payload, project, harness))
    return json.dumps(pre_tool_output(decision, harness)) if decision else ""


def _fresh_session(payload, project: HookProject, harness: str) -> str | None:
    """Record which run this agent session works on; after `rapid finish`, the denial of `rapid start` for the
    session that worked on the finished run (RAPID1468). None when it does not apply or anything fails."""
    from rapid_os.orchestration import fresh_session as fresh

    try:
        key = fresh.session_key(harness, payload.session_id)
        if key is None or not fresh.fresh_session_enabled(project.rapid_dir):
            return None
        session = load_session(project.rapid_dir)
        if session is not None and session.active_run_id:
            fresh.record_session_run(project.rapid_dir, key, session.active_run_id)
            return None
        finished = fresh.finished_run(project.rapid_dir)
        if finished and fresh.session_run(project.rapid_dir, key) == finished:
            return fresh.fresh_session_denial(finished, harness)
    except Exception as exc:  # a hook never fails because of this bookkeeping
        log_event(project, "pre-tool", f"fresh-session check skipped: {exc}")
    return None


def describe_stdin(raw_bytes: bytes) -> str:
    """How many bytes arrived and how they start, for the log when the JSON is not valid.

    Windows PowerShell 5.1 pipes text to a native program re-encoded (UTF-16 or with a BOM), so what
    `rapid hook` receives is not the file that was piped: the start of the bytes shows it."""
    head = raw_bytes[:24]
    return f"{len(raw_bytes)} bytes, starting with {head!r} (hex {head.hex(' ')})"


def run_hook(
    event: str,
    raw_stdin: str,
    env: Mapping[str, str],
    templates_dir=None,
    raw_bytes: bytes | None = None,
    harness: str = "claude",
) -> tuple[int, str]:
    """Run one hook invocation. Always exits 0; returns (exit_code, stdout_text).

    `harness` is the dialect of the payload and of the answer (see hooks.HARNESS_DIALECTS). When
    there is nothing to decide (no project, invalid stdin, an internal error) the answer is the
    harness's "no decision", which for Cursor's permission hooks is an explicit allow."""
    output = _run(event, raw_stdin, env, templates_dir, raw_bytes, harness)
    return 0, output or no_decision_output(event, harness)


def _run(event, raw_stdin, env, templates_dir, raw_bytes, harness) -> str:
    project: HookProject | None = None
    fallback_dir = env.get(PROJECT_DIR_ENV.get(harness, "")) or None
    try:
        try:
            data = json.loads(raw_stdin)
        except ValueError:
            project = find_project(fallback_dir or os.getcwd())
            received = raw_bytes if raw_bytes is not None else raw_stdin.encode("utf-8", errors="replace")
            log_event(project, event, f"stdin is not valid JSON ({describe_stdin(received)}); ignored")
            return ""
        payload = parse_payload(data, harness)
        project = find_project(payload.cwd or fallback_dir or (None if harness == "claude" else os.getcwd()))
        if project is None:
            return ""
        if event == "stop":
            return _handle_stop(payload, project, templates_dir, harness)
        if event == "pre-tool":
            return _handle_pre_tool(payload, project, harness)
        return ""
    except Exception as exc:  # noqa: BLE001 - a hook must never break the agent
        log_event(project, event, f"internal error: {type(exc).__name__}: {exc}")
        return ""
