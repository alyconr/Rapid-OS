"""A clean context window for each story: after `rapid finish`, the next run starts in a new agent session.

The state of a run lives in `.rapid-os/` and in Git, not in the chat. When a run finishes, `rapid finish` leaves a
mark (`.rapid-os/scratch/fresh-session.json`). While it is there, the pre-tool hook refuses `rapid start` in an agent
session that worked on the finished run (RAPID1468): the person commits and clears the window (`/clear`, `/new` or a
new chat), and the new session goes on with `rapid next`. The mark goes when the next run starts.

Which session worked on a run is recorded by the pre-tool hook in `.rapid-os/scratch/session-runs.json`, keyed like
the stop guard (`<harness>:<session id>`; the bare id for Claude Code). Everything here is best effort: a hook never
fails because these files cannot be read or written.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import time

from rapid_os.core.config import load_project_config
from rapid_os.core.filesystem import safe_write_text
from rapid_os.domain.shortcuts import CLEAR_COMMANDS
from rapid_os.core.i18n import tr

FRESH_FILE = "fresh-session.json"
SESSION_RUNS_FILE = "session-runs.json"
SESSION_RUNS_MAX = 20
FRESH_SESSION_CODE = "RAPID1468"


def clear_command(harness: str | None) -> str:
    """How to clear the window in `harness`; a generic phrase for an unknown one."""
    return tr(CLEAR_COMMANDS[harness]) if harness in CLEAR_COMMANDS else tr("a new conversation (`/clear` or `/new`)")


def _scratch(rapid_dir: Path) -> Path:
    return Path(rapid_dir) / "scratch"


def fresh_session_enabled(rapid_dir: Path) -> bool:
    """`hooks.fresh_session` in .rapid-os/config.json (default true)."""
    config = load_project_config(Path(rapid_dir) / "config.json")
    hooks = config.get("hooks") if isinstance(config, dict) else None
    value = hooks.get("fresh_session") if isinstance(hooks, dict) else None
    return value is not False


def mark_finished(rapid_dir: Path, run_id: str) -> None:
    """`rapid finish` ended `run_id`: the next run starts in a new agent session."""
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    payload = json.dumps({"run_id": run_id, "finished_at": stamp}, indent=2) + "\n"
    try:
        safe_write_text(_scratch(rapid_dir) / FRESH_FILE, payload, encoding="utf-8", create_parents=True)
    except OSError:
        pass


def finished_run(rapid_dir: Path) -> str | None:
    """The run whose end asks for a new session, or None."""
    try:
        data = json.loads((_scratch(rapid_dir) / FRESH_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    run_id = data.get("run_id") if isinstance(data, dict) else None
    return run_id if isinstance(run_id, str) and run_id else None


def clear_mark(rapid_dir: Path) -> None:
    """A new run started: the mark goes."""
    try:
        (_scratch(rapid_dir) / FRESH_FILE).unlink()
    except OSError:
        pass


def session_key(harness: str, session_id: str | None) -> str | None:
    """The key of an agent session, as the stop guard keys it; None without a session id."""
    if not session_id:
        return None
    return session_id if harness == "claude" else f"{harness}:{session_id}"


def _read_runs(rapid_dir: Path) -> dict:
    try:
        data = json.loads((_scratch(rapid_dir) / SESSION_RUNS_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    sessions = data.get("sessions") if isinstance(data, dict) else None
    return sessions if isinstance(sessions, dict) else {}


def session_run(rapid_dir: Path, key: str) -> str | None:
    """The run the session `key` last worked on, or None."""
    entry = _read_runs(rapid_dir).get(key)
    run_id = entry.get("run") if isinstance(entry, dict) else None
    return run_id if isinstance(run_id, str) else None


def record_session_run(rapid_dir: Path, key: str, run_id: str) -> None:
    """The session `key` works on `run_id`; written only when it changes."""
    sessions = _read_runs(rapid_dir)
    entry = sessions.get(key)
    if isinstance(entry, dict) and entry.get("run") == run_id:
        return
    sessions[key] = {"run": run_id, "t": int(time.time())}
    newest = sorted(sessions.items(), key=lambda kv: kv[1].get("t", 0) if isinstance(kv[1], dict) else 0,
                    reverse=True)[:SESSION_RUNS_MAX]
    payload = json.dumps({"sessions": dict(newest)}, indent=2, sort_keys=True) + "\n"
    try:
        safe_write_text(_scratch(rapid_dir) / SESSION_RUNS_FILE, payload, encoding="utf-8", create_parents=True)
    except OSError:
        pass


def fresh_session_denial(run_id: str, harness: str) -> str:
    """What the agent reads when it tries to start the next run in the session of the finished one."""
    return (
        f"{FRESH_SESSION_CODE} The run {run_id} finished in this session. Do not start the next story here: the "
        "state lives in .rapid-os/ and in Git, not in this conversation. Ask the person to commit the changes "
        f"(Rapid OS does not) and to clear the context window with {clear_command(harness)}; in the new session, "
        "`/rapid-next` (or `rapid next --json`) goes on from the disk. Stop here."
    )


def finish_note(harness: str | None) -> str:
    """The note `rapid next` adds after `rapid finish`, before the next story."""
    return (
        tr("Before the next story: commit the changes (Rapid OS does not) and clear the context window with {value}. The state lives in .rapid-os/ and in Git; in the new session, `/rapid-next` continues from there.").format(value=clear_command(harness))
    )
