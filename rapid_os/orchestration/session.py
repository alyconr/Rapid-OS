"""Session management for Rapid OS porcelain layer.

Manages `.rapid-os/session.json` which tracks the currently active run,
execution mode, harness identifier, and starting git HEAD commit.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable

from rapid_os.adapters.run_registry import RunRegistry
from rapid_os.core.filesystem import safe_write_text
from rapid_os.domain.execution import RunStatus
from rapid_os.domain.file_changes import (
    content_digest as digest_bytes,
    is_tool_artifact,
    normalize_path,
)
from rapid_os.orchestration.git import is_untrusted_message, run_git
from rapid_os.orchestration.journal import is_project_record
from rapid_os.domain.validation import ERROR, WARNING, Diagnostic, ValidationReport


SESSION_FILE_NAME = "session.json"
SESSION_SCHEMA_VERSION = 1


@dataclass(frozen=True)
class Session:
    active_run_id: str
    mode: str
    harness: str
    start_head: str | None = None
    schema_version: int = SESSION_SCHEMA_VERSION
    # Untracked files that already existed when the run started (None = not recorded).
    start_untracked: tuple[str, ...] | None = None
    # Isolated git worktree of the run (absolute path); the ledger stays in the main repo.
    workspace_path: str | None = None
    # The architecture violations the project had when the run started, as (file, rule, import); None = no photo
    # (no architecture rule, or a run that started before the photo existed).
    start_architecture: tuple[tuple[str, str, str], ...] | None = None
    # Tracked files already modified when the run started, as (path, sha256 of their content; "" if deleted):
    # they are the run's change only if their content changed since (H-89). None = not recorded.
    start_modified: tuple[tuple[str, str], ...] | None = None

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "schema_version": self.schema_version,
            "active_run_id": self.active_run_id,
            "mode": self.mode,
            "harness": self.harness,
            "start_head": self.start_head,
        }
        if self.start_untracked is not None:
            payload["start_untracked"] = list(self.start_untracked)
        if self.workspace_path is not None:
            payload["workspace_path"] = self.workspace_path
        if self.start_architecture is not None:
            payload["start_architecture"] = [
                {"file": file, "rule": rule, "import": imported} for file, rule, imported in self.start_architecture
            ]
        if self.start_modified is not None:
            payload["start_modified"] = [{"path": path, "sha256": digest} for path, digest in self.start_modified]
        return payload

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Session:
        if not isinstance(data, dict):
            raise ValueError(f"Session data must be a dictionary, got {type(data).__name__}.")
        schema_version = data.get("schema_version", SESSION_SCHEMA_VERSION)
        active_run_id = data.get("active_run_id")
        if not active_run_id or not isinstance(active_run_id, str):
            raise ValueError("Session data missing or invalid 'active_run_id'.")
        mode = data.get("mode")
        if not mode or not isinstance(mode, str):
            raise ValueError("Session data missing or invalid 'mode'.")
        harness = data.get("harness")
        if not harness or not isinstance(harness, str):
            raise ValueError("Session data missing or invalid 'harness'.")
        start_head = data.get("start_head")
        if start_head is not None and not isinstance(start_head, str):
            raise ValueError("Session 'start_head' must be a string or None.")
        raw_untracked = data.get("start_untracked")
        start_untracked: tuple[str, ...] | None = None
        if raw_untracked is not None:
            if not isinstance(raw_untracked, list) or not all(
                isinstance(item, str) for item in raw_untracked
            ):
                raise ValueError("Session 'start_untracked' must be a list of strings or None.")
            start_untracked = tuple(raw_untracked)
        workspace_path = data.get("workspace_path")
        if workspace_path is not None and not isinstance(workspace_path, str):
            raise ValueError("Session 'workspace_path' must be a string or None.")
        raw_architecture = data.get("start_architecture")
        start_architecture: tuple[tuple[str, str, str], ...] | None = None
        if raw_architecture is not None:
            if not isinstance(raw_architecture, list) or not all(
                isinstance(item, dict)
                and all(isinstance(item.get(key), str) for key in ("file", "rule", "import"))
                for item in raw_architecture
            ):
                raise ValueError("Session 'start_architecture' must be a list of {file, rule, import} or None.")
            start_architecture = tuple((item["file"], item["rule"], item["import"]) for item in raw_architecture)
        raw_modified = data.get("start_modified")
        start_modified: tuple[tuple[str, str], ...] | None = None
        if raw_modified is not None:
            if not isinstance(raw_modified, list) or not all(
                isinstance(item, dict) and all(isinstance(item.get(key), str) for key in ("path", "sha256"))
                for item in raw_modified
            ):
                raise ValueError("Session 'start_modified' must be a list of {path, sha256} or None.")
            start_modified = tuple((item["path"], item["sha256"]) for item in raw_modified)
        return cls(
            schema_version=schema_version,
            active_run_id=active_run_id,
            mode=mode,
            harness=harness,
            start_head=start_head,
            start_untracked=start_untracked,
            workspace_path=workspace_path,
            start_architecture=start_architecture,
            start_modified=start_modified,
        )


def content_digest(path: Path | str) -> str:
    """Digest of a file's content (line endings as LF, see `file_changes.content_digest`), or "" when it does not
    exist (deleted)."""
    try:
        return digest_bytes(Path(path).read_bytes())
    except FileNotFoundError:
        return ""
    except OSError:
        return "?"  # unreadable: never equal to a recorded digest, so the file counts as changed


def resolve_git_modified(cwd: Path | str, start_head: str | None) -> tuple[tuple[str, str], ...] | None:
    """The tracked files that differ from `start_head` now (staged or not), with the digest of their content.

    Recorded by `rapid start` so that a file the person had already modified is not taken for the run's change
    (H-89). None when there is no `start_head` or git cannot answer."""
    if not start_head:
        return None
    try:
        proc = run_git(cwd, "diff", "--name-only", start_head)
    except Exception:
        return None
    if proc.returncode != 0:
        return None
    paths = sorted({normalize_path(line) for line in proc.stdout.splitlines()} - {""})
    return tuple(
        (path, content_digest(os.path.join(str(cwd), path)))
        for path in paths
        if not is_project_record(cwd, path) and not is_tool_artifact(path)
    )


def resolve_git_untracked(cwd: Path | str | None = None) -> tuple[str, ...] | None:
    """List untracked, non-ignored files (`git ls-files --others --exclude-standard`).

    Artifacts that tools create (`__pycache__`, `*.pyc`, `.pytest_cache`...) are left out even
    when the project has no `.gitignore` for them (see `rapid_os.domain.file_changes`).

    Returns None when git is unavailable or `cwd` is not a repository, so callers can tell
    "nothing untracked" (empty tuple) from "unknown".
    """
    try:
        proc = run_git(cwd, "ls-files", "--others", "--exclude-standard")
    except Exception:
        return None
    if proc.returncode != 0:
        return None
    return tuple(
        sorted(
            path
            for path in (normalize_path(line) for line in proc.stdout.splitlines())
            if path and not is_tool_artifact(path)
        )
    )


def observed_changes(
    cwd: Path | str,
    start_head: str | None,
    pre_existing_untracked: Iterable[str] = (),
    pre_existing_modified: Iterable[tuple[str, str]] = (),
) -> list[str]:
    """Files the run changed in the project: `git diff` since `start_head` plus the files that
    are untracked now and were not before, excluding Rapid records and tool artifacts. A tracked file that was
    already modified at the start (`pre_existing_modified`) counts only if its content changed since (H-89).

    In a repository without commits `start_head` is None: there is no diff to take, so the
    files in the index plus the untracked ones (minus the ones already untracked at start)
    are the run's changes.

    The one place that decides this, so `rapid start` (which records what was already untracked)
    and `rapid finish` (which subtracts it) agree. Returns [] when git cannot answer.
    """
    return run_changes(cwd, start_head, pre_existing_untracked, pre_existing_modified) or []


def run_changes(
    cwd: Path | str,
    start_head: str | None,
    pre_existing_untracked: Iterable[str] = (),
    pre_existing_modified: Iterable[tuple[str, str]] = (),
) -> list[str] | None:
    """`observed_changes`, but None when git cannot answer: an empty list then means the tree is the one the
    run started from (H-70), not that nothing could be read."""
    already = set(pre_existing_untracked)
    modified_at_start = dict(pre_existing_modified)
    git_args = ("diff", "--name-only", start_head) if start_head else ("ls-files",)
    try:
        proc = run_git(cwd, *git_args)
        untracked = resolve_git_untracked(cwd)
    except Exception:
        return None
    if proc.returncode != 0 or untracked is None:
        return None
    changed: list[str] = []
    listed = [normalize_path(line) for line in proc.stdout.splitlines()]
    if not start_head:
        listed = [path for path in listed if path not in already]
    elif modified_at_start:
        listed = [
            path for path in listed
            if path not in modified_at_start
            or content_digest(os.path.join(str(cwd), path)) != modified_at_start[path]
        ]
    for path in listed + [u for u in untracked if u not in already]:
        if (
            path
            and not is_project_record(cwd, path)
            and not is_tool_artifact(path)
            and path not in changed
        ):
            changed.append(path)
    return changed


def _probe_git_work_tree(cwd: Path | str | None) -> tuple[str, str]:
    """`(state, stderr)` of `git rev-parse --is-inside-work-tree` in `cwd`."""
    try:
        proc = run_git(cwd, "rev-parse", "--is-inside-work-tree")
    except OSError:
        return "missing", ""
    if proc.returncode == 0 and proc.stdout.strip() == "true":
        return "inside", ""
    stderr = proc.stderr or ""
    if is_untrusted_message(stderr):
        return "untrusted", stderr
    return "outside", stderr


def git_work_tree_state(cwd: Path | str | None = None) -> str:
    """Whether `cwd` is inside a git work tree: `inside`, `outside`, `untrusted` or `missing`.

    `untrusted` is a repository that git refuses to read ("detected dubious ownership", common on
    another drive or in a folder another user created): there is nothing to create, the person has
    to trust the folder. `missing` is git not installed. A folder inside a parent repository is
    `inside`: Rapid OS never nests repositories.
    """
    return _probe_git_work_tree(cwd)[0]


_DUBIOUS_PATH_RES = (
    re.compile(r"repository at '([^']+)'"),
    re.compile(r"safe\.directory[ \t]+(\S[^\r\n]*?)[ \t]*$", re.MULTILINE),
)


def git_trust_command(cwd: Path | str | None = None) -> str:
    """The command that makes git trust `cwd`, with the path as git prints it in its own message
    (forward slashes); the project's path with `/` when the message has none."""
    _state, stderr = _probe_git_work_tree(cwd)
    for pattern in _DUBIOUS_PATH_RES:
        match = pattern.search(stderr)
        if match:
            return f"git config --global --add safe.directory {match.group(1)}"
    return f"git config --global --add safe.directory {Path(cwd or '.').absolute().as_posix()}"


def resolve_git_head(cwd: Path | str | None = None) -> str | None:
    """Safely resolve current git HEAD commit hash, returning None if not in git or on error."""
    try:
        proc = run_git(cwd, "rev-parse", "HEAD")
        if proc.returncode == 0:
            commit = proc.stdout.strip()
            if commit:
                return commit
    except Exception:
        pass
    return None


def get_session_file_path(project_rapid_dir: Path | str) -> Path:
    return Path(project_rapid_dir) / SESSION_FILE_NAME


def load_session(project_rapid_dir: Path | str) -> Session | None:
    session_path = get_session_file_path(project_rapid_dir)
    if not session_path.exists() or not session_path.is_file():
        return None
    try:
        content = session_path.read_text(encoding="utf-8")
        data = json.loads(content)
        return Session.from_dict(data)
    except Exception:
        return None


def save_session(project_rapid_dir: Path | str, session: Session) -> Path:
    session_path = get_session_file_path(project_rapid_dir)
    payload = json.dumps(session.to_dict(), indent=2, sort_keys=True) + "\n"
    safe_write_text(
        session_path,
        payload,
        encoding="utf-8",
        allow_overwrite=True,
        create_parents=True,
    )
    return session_path


def clear_session(project_rapid_dir: Path | str) -> bool:
    session_path = get_session_file_path(project_rapid_dir)
    if session_path.exists():
        try:
            session_path.unlink()
            return True
        except OSError:
            return False
    return False


def validate_session(
    project_rapid_dir: Path,
    current_dir: Path | None = None,
) -> ValidationReport:
    """Validate `.rapid-os/session.json` against the project RunRegistry."""
    session_path = get_session_file_path(project_rapid_dir)
    if not session_path.exists():
        return ValidationReport()

    diagnostics: list[Diagnostic] = []
    session = load_session(project_rapid_dir)
    if session is None:
        # Invalid format or unreadable
        diagnostics.append(
            Diagnostic(
                ERROR,
                "RAPID1304",
                f"Session file '{session_path.name}' is invalid or cannot be parsed.",
                path=session_path,
                hint="Delete or recreate .rapid-os/session.json with a valid active run session.",
            )
        )
        return ValidationReport(tuple(diagnostics))

    root = current_dir if current_dir is not None else project_rapid_dir.parent
    run_registry = RunRegistry(root, project_rapid_dir)

    try:
        run_record = run_registry.get(session.active_run_id)
    except Exception:
        diagnostics.append(
            Diagnostic(
                ERROR,
                "RAPID1304",
                f"Active run '{session.active_run_id}' referenced in session.json does not exist in RunRegistry.",
                path=session_path,
                hint="Ensure active_run_id exists in .rapid-os/runs or clear session.json.",
            )
        )
        return ValidationReport(tuple(diagnostics))

    # Check terminal status
    try:
        run_state = run_registry.get_state(session.active_run_id)
        terminal_statuses = {
            RunStatus.FINISHED,
            RunStatus.FAILED,
            RunStatus.CANCELLED,
        }
        if run_state.status in terminal_statuses:
            from rapid_os.adapters.eval_registry import EvalRegistry
            has_verdict = bool(EvalRegistry(root, project_rapid_dir).list_reports(session.active_run_id))
            if run_state.status == RunStatus.FINISHED and has_verdict:
                return ValidationReport(())
            diagnostics.append(
                Diagnostic(
                    WARNING,
                    "RAPID1305",
                    f"Active run '{session.active_run_id}' referenced in session.json has reached terminal status '{run_state.status.value}'.",
                    path=session_path,
                    hint="A new run should be started or session.json cleared.",
                )
            )
    except Exception:
        pass

    return ValidationReport(tuple(diagnostics))
