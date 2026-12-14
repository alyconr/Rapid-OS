"""The project side of RAPID1463 (API keys a client can read) and RAPID1458 (`.env` files git would keep).

Reads the files and asks git; the judgement is in `rapid_os.domain.client_secrets`.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Mapping

from rapid_os.domain.client_secrets import (
    SKIPPED_DIRS,
    ClientSecret,
    dedupe,
    is_client_source,
    is_env_file,
    scan_client_code,
    scan_env,
)
from rapid_os.domain.layout import component_roots
from rapid_os.orchestration.git import run_git

ENV_FILES_CODE = "RAPID1458"
CLIENT_COMPONENTS = ("frontend", "mobile", "desktop")
# Files committed on purpose: they document the variables, without values.
ENV_TEMPLATES = (".env.example", ".env.sample", ".env.template", ".env.dist", ".env.defaults")
MAX_FILES = 5000
MAX_BYTES = 512 * 1024


def _read(path: Path) -> str | None:
    try:
        if path.stat().st_size > MAX_BYTES:
            return None
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def _env_files(folder: Path) -> list[Path]:
    try:
        return sorted(p for p in folder.iterdir() if p.is_file() and is_env_file(p.name))
    except OSError:
        return []


def client_roots(stacks: Mapping[str, str | None]) -> list[str]:
    """The folders of all distributed clients (`""` is the project root)."""
    roots = component_roots(stacks)
    return sorted({roots[c] for c in CLIENT_COMPONENTS if c in roots})


def scan_project(project_root: Path, stacks: Mapping[str, str | None]) -> list[ClientSecret]:
    """RAPID1463: what `scan_env` and `scan_client_code` find in the project's `.env*` files and in the
    code of its clients."""
    project_root = Path(project_root)
    found: list[ClientSecret] = []
    roots = client_roots(stacks)
    env_folders = {project_root, *(project_root / r for r in roots if r)}
    for folder in sorted(env_folders):
        for path in _env_files(folder):
            text = _read(path)
            if text is not None:
                found.extend(scan_env(path.relative_to(project_root).as_posix(), text))
    seen = 0
    for root in roots:
        base = project_root / root if root else project_root
        desktop = component_roots(stacks).get("desktop") == root
        for current, dirs, files in os.walk(base):
            dirs[:] = sorted(d for d in dirs if d not in SKIPPED_DIRS and d not in ("target", "out", "venv") and not d.startswith("."))
            for name in sorted(files):
                rel = (Path(current) / name).relative_to(project_root).as_posix()
                if desktop and rel.startswith(("functions/", "supabase/")):
                    continue
                if not is_client_source(rel) and not (desktop and rel.endswith((".py", ".rs"))):
                    continue
                seen += 1
                if seen > MAX_FILES:
                    return dedupe(found)
                text = _read(Path(current) / name)
                if text is not None:
                    found.extend(scan_client_code(rel, text))
    return dedupe(found)


def env_file_problems(project_root: Path) -> tuple[list[str], list[str]]:
    """RAPID1458: (`.env*` files git tracks, `.env*` files on disk git would not ignore). Templates
    (`.env.example`...) are left out; outside a git repository both lists are empty."""
    project_root = Path(project_root)
    try:
        listed = run_git(project_root, "ls-files", "-z", "--", ".env", ".env.*", "**/.env", "**/.env.*")
    except OSError:
        return [], []
    if listed.returncode != 0:
        return [], []
    tracked = sorted(
        name for name in str(listed.stdout).split("\0")
        if name and Path(name).name not in ENV_TEMPLATES and is_env_file(Path(name).name)
    )
    unignored = []
    for path in _env_files(project_root):
        if path.name in ENV_TEMPLATES or path.name in tracked:
            continue
        try:
            ignored = run_git(project_root, "check-ignore", "-q", "--", path.name)
        except OSError:
            continue
        if ignored.returncode == 1:
            unignored.append(path.name)
    return tracked, unignored
