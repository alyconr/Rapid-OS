"""`rapid note`: reads and extends `.rapid-os/journal/entries.jsonl` and writes `JOURNAL.md`.

The judgement (the chain, the render) is in `rapid_os.domain.journal`; here are the files, git and
the clock.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterable, Mapping

from rapid_os.core.ancestry import AncestryResult, find_agent_ancestor, read_ancestry
from rapid_os.core.filesystem import safe_write_text
from rapid_os.core.harness_detect import ANCESTRY_DETECTION_ENV
from rapid_os.domain.journal import (
    JournalEntry,
    JournalError,
    chain_break,
    next_entry,
    render_journal,
)
from rapid_os.orchestration.git import run_git

JOURNAL_DIR = "journal"
ENTRIES_FILE = "entries.jsonl"
JOURNAL_MD = "JOURNAL.md"
# What a note never lists as a changed file: Rapid OS's own state and the journal itself.
_NOT_A_CHANGE = (".rapid-os/", JOURNAL_MD)


def entries_path(rapid_dir: Path) -> Path:
    return Path(rapid_dir) / JOURNAL_DIR / ENTRIES_FILE


def read_entries(rapid_dir: Path) -> list[JournalEntry]:
    """Every entry, in order; JournalError (RAPID1459) when a line cannot be read."""
    path = entries_path(rapid_dir)
    if path.is_symlink():
        raise JournalError(f"{path} is a symlink")
    if not path.exists():
        return []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise JournalError(f"{path} cannot be read: {exc}") from exc
    entries = []
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            entries.append(JournalEntry.from_dict(json.loads(line)))
        except (ValueError, JournalError) as exc:
            raise JournalError(f"{path}:{number}: {exc}") from exc
    return entries


def verified_entries(rapid_dir: Path) -> list[JournalEntry]:
    """`read_entries`, and JournalError (RAPID1459) naming the first entry that breaks the chain."""
    entries = read_entries(rapid_dir)
    broken = chain_break(entries)
    if broken is not None:
        entry, reason = broken
        raise JournalError(f"{entries_path(rapid_dir)}: entry {entry.id}: {reason}")
    return entries


def _git_lines(root: Path, *args: str) -> list[str]:
    try:
        result = run_git(root, *args)
    except OSError:
        return []
    if result.returncode != 0:
        return []
    return [line for line in str(result.stdout).splitlines() if line.strip()]


def current_head(root: Path) -> str:
    lines = _git_lines(root, "rev-parse", "--verify", "-q", "HEAD")
    return lines[0].strip() if lines else ""


def changed_files(root: Path, since: str) -> list[str]:
    """The files changed since the commit `since` (or, without one, the working tree's changes), the
    untracked ones included; never `.rapid-os/` nor `JOURNAL.md`."""
    if since:
        names = _git_lines(root, "diff", "--name-only", since)
    else:
        names = [line[3:].strip().strip('"') for line in _git_lines(root, "status", "--porcelain")]
        names = [name.split(" -> ")[-1] for name in names]
    names += _git_lines(root, "ls-files", "--others", "--exclude-standard")
    return sorted({n for n in names if n and not n.startswith(_NOT_A_CHANGE[0]) and n != JOURNAL_MD})


def note_author(env: Mapping[str, str], ancestry: Callable[[], AncestryResult] | None = None) -> str:
    """The harness that runs `rapid note` (`RAPID_HARNESS`, else the process tree), or `person`."""
    named = (env.get("RAPID_HARNESS") or "").strip()
    if named:
        return named
    if env.get(ANCESTRY_DETECTION_ENV) == "0" and ancestry is None:
        return "person"
    try:
        agent = find_agent_ancestor((ancestry or read_ancestry)())
    except (OSError, ValueError):
        return "person"
    return agent.harness if agent else "person"


def now_utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def write_journal_md(project_root: Path, entries: list[JournalEntry]) -> Path:
    path = Path(project_root) / JOURNAL_MD
    safe_write_text(path, render_journal(entries, Path(project_root).resolve().name) + "\n", encoding="utf-8")
    return path


def add_note(
    project_root: Path,
    rapid_dir: Path,
    *,
    kind: str,
    text: str,
    files: Iterable[str] = (),
    session_id: str = "",
    env: Mapping[str, str] | None = None,
    ancestry: Callable[[], AncestryResult] | None = None,
    clock: Callable[[], str] = now_utc,
    work_root: Path | None = None,
) -> JournalEntry:
    """Append a note to the journal and rewrite `JOURNAL.md`. A broken journal is never extended.

    `work_root`: where the code changes (the worktree of an exploration); the commit and the files come from it,
    and the journal stays in `project_root`."""
    project_root = Path(project_root)
    code_root = Path(work_root) if work_root is not None else project_root
    entries = verified_entries(rapid_dir)
    since = entries[-1].head if entries else ""
    detected = changed_files(code_root, since)
    # `--file` paths are repository paths: written with `/` whatever the system (a Windows agent sends `\`).
    explicit = [str(f).replace("\\", "/") for f in files]
    entry = next_entry(
        entries,
        kind=kind,
        text=text,
        created_at=clock(),
        author=note_author(os.environ if env is None else env, ancestry),
        head=current_head(code_root),
        files=[*explicit, *detected],
        session_id=session_id,
    )
    entries.append(entry)
    body = "".join(json.dumps(e.to_dict(), ensure_ascii=False, sort_keys=True) + "\n" for e in entries)
    safe_write_text(entries_path(rapid_dir), body, encoding="utf-8", create_parents=True)
    write_journal_md(project_root, entries)
    return entry
