"""`rapid explore`: the sessions in `.rapid-os/explore/<id>.json`, and what a prototype shows the agent.

The judgement is in `rapid_os.domain.explore`; here are the files, git, the clock and the read-only
checks (`rapid arch check`, the client keys) that only warn.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Mapping

from rapid_os.core.ancestry import AncestryResult
from rapid_os.core.filesystem import safe_write_text
from rapid_os.domain.explore import (
    ExploreError,
    ExploreSession,
    ExploreView,
    conclusion_note,
    end_session,
    extend_session,
    format_time,
    new_session,
    new_violations,
    parse_time,
    violation_key,
)
from rapid_os.domain.journal import JournalEntry, JournalError
from rapid_os.orchestration.journal import add_note, changed_files, current_head, read_entries

EXPLORE_DIR = "explore"


def _utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def sessions_dir(rapid_dir: Path) -> Path:
    return Path(rapid_dir) / EXPLORE_DIR


def list_sessions(rapid_dir: Path) -> list[ExploreSession]:
    """Every session, oldest first. ExploreError (RAPID1460) for a file that cannot be read."""
    folder = sessions_dir(rapid_dir)
    if not folder.is_dir():
        return []
    sessions = []
    for path in sorted(folder.glob("E*.json")):
        if path.is_symlink():
            raise ExploreError(f"{path} is a symlink")
        try:
            sessions.append(ExploreSession.from_dict(json.loads(path.read_text(encoding="utf-8"))))
        except (OSError, UnicodeDecodeError, ValueError) as exc:
            raise ExploreError(f"{path} cannot be read: {exc}") from exc
    return sessions


def active_session(rapid_dir: Path) -> ExploreSession | None:
    return next((s for s in list_sessions(rapid_dir) if s.active), None)


def save_session(rapid_dir: Path, session: ExploreSession) -> Path:
    path = sessions_dir(rapid_dir) / f"{session.id}.json"
    body = json.dumps(session.to_dict(), ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    safe_write_text(path, body, encoding="utf-8", create_parents=True)
    return path


def _require_active(rapid_dir: Path) -> ExploreSession:
    session = active_session(rapid_dir)
    if session is None:
        raise ExploreError('there is no active exploration session: start one with rapid explore start "<hypothesis>"')
    return session


def start_exploration(project_root: Path, rapid_dir: Path, *, hypothesis: str, timebox: str = "",
                      clock: Callable[[], datetime] = _utc_now) -> ExploreSession:
    head = current_head(Path(project_root))
    session = new_session(list_sessions(rapid_dir), hypothesis=hypothesis, now=clock(),
                          start_head=head, timebox=timebox)
    # What was already changed when the session started is not one of its changes.
    session = replace(session, noted=content_snapshot(Path(project_root), head))
    save_session(rapid_dir, session)
    return session


def extend_exploration(rapid_dir: Path, value: str, *, clock: Callable[[], datetime] = _utc_now) -> ExploreSession:
    session = extend_session(_require_active(rapid_dir), value, clock())
    save_session(rapid_dir, session)
    return session


def end_exploration(
    project_root: Path,
    rapid_dir: Path,
    *,
    outcome: str,
    conclusion: str = "",
    env: Mapping[str, str] | None = None,
    ancestry: Callable[[], AncestryResult] | None = None,
    clock: Callable[[], datetime] = _utc_now,
) -> tuple[ExploreSession, JournalEntry]:
    """Close the active session and record its conclusion as a `learning` note of that session.
    The journal is written first: a broken journal (RAPID1459) leaves the session open."""
    session = end_session(_require_active(rapid_dir), outcome=outcome, conclusion=conclusion, now=clock())
    note = add_note(project_root, rapid_dir, kind="learning", text=conclusion_note(session), session_id=session.id,
                    env=env, ancestry=ancestry, clock=lambda: format_time(session_time(session)))
    save_session(rapid_dir, session)
    return session, note


def session_time(session: ExploreSession) -> datetime:
    return parse_time(session.ended_at or session.started_at)


# ------------------------------------------------------------------------------ warnings


def _content_digest(path: Path) -> str:
    """sha256 of the file's bytes; "" when it does not exist (deleted) or cannot be read."""
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else ""
    except OSError:
        return ""


def content_snapshot(project_root: Path, since: str) -> tuple[tuple[str, str], ...]:
    """(path, digest) of each file changed since the commit `since` (the working tree's changes without one)."""
    root = Path(project_root)
    return tuple((name, _content_digest(root / name)) for name in changed_files(root, since))


def after_note(project_root: Path, rapid_dir: Path, session: ExploreSession) -> ExploreSession:
    """After a note of the session: the violations present now are answered and the current contents are
    accounted for (a later change is a new one)."""
    session = acknowledge_violations(project_root, rapid_dir, session)
    snapshot = content_snapshot(Path(project_root), session.start_head)
    if snapshot == session.noted:
        return session
    updated = replace(session, noted=snapshot)
    save_session(rapid_dir, updated)
    return updated


def unnoted_files(project_root: Path, rapid_dir: Path, session: ExploreSession) -> list[str]:
    """Files whose content changed since the session last accounted for it (its start or its last note).
    A session from before 3.6.1 (no `noted`) keeps the old check: changed by git and modified after the
    last note."""
    root = Path(project_root)
    if session.noted is not None:
        noted = dict(session.noted)
        return [name for name in changed_files(root, session.start_head)
                if noted.get(name) != _content_digest(root / name)]
    try:
        notes = [e for e in read_entries(rapid_dir) if e.session_id == session.id]
    except JournalError:
        notes = []
    last = notes[-1] if notes else None
    since = last.head if last else session.start_head
    threshold = parse_time(last.created_at if last else session.started_at).timestamp()
    seen = set(last.files) if last else set()
    root = Path(project_root)
    found = []
    for name in changed_files(root, since):
        try:
            modified = os.stat(root / name).st_mtime
        except OSError:
            if name not in seen:
                found.append(name)
            continue
        if modified > threshold:
            found.append(name)
    return found


def architecture_findings(project_root: Path, rapid_dir: Path) -> list[tuple[str, str]]:
    """(key, line) of each violation of the project's own rule, read-only; [] when there is no rule or it
    cannot be read. Delegated checks are not run: they are slow and need the stack's tools."""
    try:
        from rapid_os.adapters.architecture_files import collect_sources
        from rapid_os.domain.architecture import check_architecture
        from rapid_os.orchestration.architecture_rule import resolve_architecture_rule

        rule = resolve_architecture_rule(Path(project_root), Path(rapid_dir))
        found = []
        for config in rule.configs:
            if config.delegate:
                continue
            report = check_architecture(config, collect_sources(Path(project_root), config))
            found += [(violation_key(v.rule, v.file, v.imported), v.to_line()) for v in report.violations]
        return sorted(set(found))
    except Exception:  # a warning never breaks `rapid next`, `rapid note` or the stop hook
        return []


def client_secret_lines(project_root: Path, rapid_dir: Path) -> list[str]:
    try:
        from rapid_os.adapters.setup_store import read_setup_file
        from rapid_os.orchestration.client_secrets import scan_project

        state, _error = read_setup_file(Path(rapid_dir))
        stacks = {c: choice.id for c, choice in state.stacks.items()} if state is not None else {}
        return [item.message() for item in scan_project(Path(project_root), stacks)]
    except Exception:
        return []


def acknowledge_violations(project_root: Path, rapid_dir: Path, session: ExploreSession) -> ExploreSession:
    """After a note: the violations present now are answered (a later one is new)."""
    keys = tuple(sorted({key for key, _line in architecture_findings(project_root, rapid_dir)}))
    if keys == session.acknowledged:
        return session
    updated = replace(session, acknowledged=keys)
    save_session(rapid_dir, updated)
    return updated


def explore_view(project_root: Path, rapid_dir: Path, *, clock: Callable[[], datetime] = _utc_now,
                 with_secrets: bool = True) -> ExploreView:
    session = active_session(rapid_dir)
    now = clock()
    if session is None:
        return ExploreView(None, now)
    return ExploreView(
        session,
        now,
        unnoted_files=tuple(unnoted_files(project_root, rapid_dir, session)),
        new_violations=tuple(new_violations(architecture_findings(project_root, rapid_dir), session.acknowledged)),
        client_secrets=tuple(client_secret_lines(project_root, rapid_dir)) if with_secrets else (),
    )
