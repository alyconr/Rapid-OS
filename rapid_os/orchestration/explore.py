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

from rapid_os.adapters.extras import action_extras
from rapid_os.core.config import load_project_config
from rapid_os.domain.file_changes import is_tool_artifact
from rapid_os.domain.test_strength import is_test_module, is_code_file
from rapid_os.orchestration.git import run_git
from rapid_os.orchestration.journal import is_project_record
from rapid_os.orchestration.reproduction import is_test_path
from rapid_os.core.ancestry import AncestryResult
from rapid_os.core.filesystem import safe_write_text
from rapid_os.core.i18n import tr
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


def work_root(project_root: Path, session: ExploreSession | None) -> Path:
    """Where the session's code lives: its worktree (mvp, corporate) or the person's checkout (prototype)."""
    return Path(session.workspace_path) if session is not None and session.workspace_path else Path(project_root)


def start_exploration(project_root: Path, rapid_dir: Path, *, hypothesis: str, timebox: str = "",
                      testing: str = "off", isolated: bool = False, clock: Callable[[], datetime] = _utc_now) -> ExploreSession:
    """Open a session. `isolated` (mvp, corporate): its code goes to a worktree of its own, created before the
    session is saved, so a failure (RAPID1334) leaves nothing behind."""
    head = current_head(Path(project_root))
    session = new_session(list_sessions(rapid_dir), hypothesis=hypothesis, now=clock(),
                          start_head=head, timebox=timebox, testing=testing)
    if isolated:
        from rapid_os.orchestration.workspace import create_run_worktree

        workspace = create_run_worktree(Path(project_root), f"explore-{session.id}")
        session = replace(session, workspace_path=str(workspace))
    # What was already changed when the session started is not one of its changes.
    session = replace(session, noted=content_snapshot(work_root(project_root, session), head))
    save_session(rapid_dir, session)
    return session


_KIND_KEYS = {"decision": "decisions", "learning": "learnings", "dead-end": "dead_ends", "debt": "debt",
              "question": "questions"}


def exploration_context(project_root: Path, rapid_dir: Path, session_id: str) -> dict:
    """What a closed exploration hands to the run that starts from it (`--from-exploration`). ExploreError
    RAPID1460 for an unknown or still active session."""
    from rapid_os.orchestration.git import run_git
    from rapid_os.orchestration.journal import verified_entries

    session = next((s for s in list_sessions(rapid_dir) if s.id == session_id), None)
    if session is None:
        raise ExploreError(f"there is no exploration session {session_id!r}")
    if session.active:
        raise ExploreError(f"exploration session {session.id} is still active: end it first with "
                           "`rapid explore end --outcome validated|refuted|open`")
    grouped: dict[str, list[str]] = {key: [] for key in _KIND_KEYS.values()}
    for entry in verified_entries(rapid_dir):
        if entry.session_id == session.id and entry.kind in _KIND_KEYS:
            grouped[_KIND_KEYS[entry.kind]].append(f"{entry.id}: {entry.text}")
    commits: list[str] = []
    if session.start_head:
        ref = session.branch or "HEAD"
        proc = run_git(Path(project_root), "log", "--oneline", "--no-decorate", f"{session.start_head}..{ref}")
        if proc.returncode == 0:
            commits = [line for line in proc.stdout.splitlines() if line.strip()]
    where = tr("The branch {branch} is only a reference: the run starts from main and its code goes through the "
               "gates; you can read it (git show / git diff) and rewrite what is useful, with its tests.").format(
        branch=session.branch) if session.branch \
        else tr("The code of the exploration is in the checkout: the run reviews it and completes it under its "
                "gates.")
    return {
        "id": session.id,
        "hypothesis": session.hypothesis,
        "outcome": session.outcome,
        "conclusion": session.conclusion,
        "branch": session.branch,
        "commits": commits,
        **grouped,
        "guidance": where + " " + tr(
            "Write the spec from this exploration: the problem comes from the hypothesis, the acceptance criteria "
            "from the conclusion and the decisions, and the debt and the open questions are tasks or risks the "
            "spec must cover or rule out with the person. Do not repeat the dead ends."
        ),
    }


def clean_exploration(project_root: Path, rapid_dir: Path, session_id: str, *, force: bool = False,
                      delete_branch: bool = False) -> list[str]:
    """Remove the worktree of a closed session; its branch stays as a reference unless `delete_branch`."""
    from rapid_os.orchestration.workspace import _git

    session = next((s for s in list_sessions(rapid_dir) if s.id == session_id), None)
    if session is None:
        raise ExploreError(f"there is no exploration session {session_id!r}")
    if session.active:
        raise ExploreError(f"exploration session {session.id} is still active: end it first with "
                           "`rapid explore end --outcome validated|refuted|open`")
    if not session.workspace_path:
        raise ExploreError(f"exploration session {session.id} has no worktree: it explored in the checkout")
    root = Path(project_root)
    done = []
    workspace = Path(session.workspace_path)
    if workspace.exists():
        status = _git(workspace, "status", "--porcelain")
        if status.returncode == 0 and status.stdout.strip() and not force:
            raise ExploreError(
                f"the worktree {workspace} has changes that are not committed; they would be lost. Commit them in "
                f"{session.branch} or use `rapid explore clean {session.id} --force`"
            )
        removed = _git(root, "worktree", "remove", *(["--force"] if force else []), str(workspace))
        if removed.returncode != 0:
            raise ExploreError(f"git worktree remove failed: {(removed.stderr or removed.stdout).strip()}")
        done.append(tr("Worktree {path} removed.").format(path=workspace))
    _git(root, "worktree", "prune")
    if delete_branch:
        deleted = _git(root, "branch", "-D", session.branch)
        if deleted.returncode == 0:
            done.append(tr("Branch {branch} deleted.").format(branch=session.branch))
    else:
        done.append(tr("The branch {branch} is kept as a reference (delete it with --delete-branch).").format(
            branch=session.branch))
    return done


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
    session = observe_testing(project_root, rapid_dir, session)
    note = add_note(project_root, rapid_dir, kind="learning", text=conclusion_note(session), session_id=session.id,
                    env=env, ancestry=ancestry, clock=lambda: format_time(session_time(session)),
                    work_root=work_root(project_root, session))
    save_session(rapid_dir, session)
    return session, note


def session_time(session: ExploreSession) -> datetime:
    return parse_time(session.ended_at or session.started_at)


# ------------------------------------------------------------------------------ warnings


def _content_digest(path: Path) -> str:
    """sha256 of the file's bytes; "" when it does not exist (deleted) or cannot be read."""
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() and not path.is_symlink() else ""
    except OSError:
        return ""


def content_snapshot(project_root: Path, since: str) -> tuple[tuple[str, str], ...]:
    """(path, digest) of each file changed since the commit `since` (the working tree's changes without one)."""
    root = Path(project_root)
    names = None
    # A session can start before the first commit. Include newly committed files
    # even after git status becomes clean, using the initial snapshot as the baseline.
    if not since:
        try:
            inventory = run_git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
            if not inventory.returncode:
                names = sorted({p for p in inventory.stdout.split("\0")
                                if p and not is_project_record(root, p)})
        except OSError:
            pass
    if names is None:
        names = changed_files(root, since)
    return tuple((name, _content_digest(root / name)) for name in names)


def observe_testing(project_root: Path, rapid_dir: Path, session: ExploreSession,
                    snapshot: tuple[tuple[str, str], ...] | None = None) -> ExploreSession:
    """A read-only view between checkpoints. Only note and end persist observations."""
    if not session.testing:
        return session
    root = work_root(project_root, session)
    warnings = []
    if session.testing == "tdd" and not load_project_config(rapid_dir / "config.json").get("test_command"):
        warnings.append("test_command_missing")
    try:
        if run_git(root, "rev-parse", "--is-inside-work-tree").returncode:
            raise OSError
    except OSError:
        return replace(session, testing_warnings=tuple(warnings + ["observation_unavailable"]))
    if snapshot is None:
        snapshot = content_snapshot(root, session.start_head)
    previous = dict(session.noted or ())
    tests = set(session.observed_test_files)
    code = session.code_changed
    for path, digest in snapshot:
        if previous.get(path) == digest or is_tool_artifact(path) or (root / path).is_symlink():
            continue
        if is_test_module(path) and digest:
            tests.add(path)
        elif is_code_file(path) and not is_test_path(path):
            code = True
    if session.testing == "tdd" and code and not any(
        not Path(p).is_absolute() and ".." not in Path(p).parts and (root / p).is_file() and not (root / p).is_symlink() for p in tests
    ):
        warnings.insert(0, "code_without_tests")
    return replace(session, code_changed=code, observed_test_files=tuple(sorted(tests)),
                   testing_warnings=tuple(warnings))


def after_note(project_root: Path, rapid_dir: Path, session: ExploreSession) -> ExploreSession:
    """After a note of the session: the violations present now are answered and the current contents are
    accounted for (a later change is a new one)."""
    session = acknowledge_violations(project_root, rapid_dir, session)
    snapshot = content_snapshot(work_root(project_root, session), session.start_head)
    updated = replace(observe_testing(project_root, rapid_dir, session, snapshot), noted=snapshot)
    if updated == session:
        return session
    save_session(rapid_dir, updated)
    return updated


def unnoted_files(project_root: Path, rapid_dir: Path, session: ExploreSession,
                  snapshot: tuple[tuple[str, str], ...] | None = None) -> list[str]:
    """Files whose content changed since the session last accounted for it (its start or its last note).
    A session from before 3.6.1 (no `noted`) keeps the old check: changed by git and modified after the
    last note."""
    root = work_root(project_root, session)
    if session.noted is not None:
        noted = dict(session.noted)
        if snapshot is None:
            snapshot = content_snapshot(root, session.start_head)
        return [name for name, digest in snapshot if noted.get(name) != digest]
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
    keys = tuple(sorted({key for key, _line in architecture_findings(work_root(project_root, session), rapid_dir)}))
    if keys == session.acknowledged:
        return session
    updated = replace(session, acknowledged=keys)
    save_session(rapid_dir, updated)
    return updated


def explore_view(project_root: Path, rapid_dir: Path, *, clock: Callable[[], datetime] = _utc_now,
                 with_secrets: bool = True) -> ExploreView:
    session = active_session(rapid_dir)
    now = clock()
    extras = action_extras(load_project_config(rapid_dir / "config.json"), project_root)
    if session is None:
        return ExploreView(None, now, extras=extras)
    code = work_root(project_root, session)
    snapshot = content_snapshot(code, session.start_head) if session.noted is not None else None
    return ExploreView(
        observe_testing(project_root, rapid_dir, session, snapshot),
        now,
        unnoted_files=tuple(unnoted_files(project_root, rapid_dir, session, snapshot)),
        new_violations=tuple(new_violations(architecture_findings(code, rapid_dir), session.acknowledged)),
        client_secrets=tuple(client_secret_lines(code, rapid_dir)) if with_secrets else (),
        extras=extras,
    )
