"""`rapid prototype summary|graduate`: the files, git and the setup state around `rapid_os.domain.prototype`."""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path
from typing import Callable, Mapping

from rapid_os.core.ancestry import AncestryResult
from rapid_os.core.filesystem import safe_write_text
from rapid_os.domain.explore import EXPLORE_SESSION_CODE, ExploreError
from rapid_os.domain.prototype import (
    DEMO_FILE,
    GRADUATE_CODE,
    GRADUATION_FILE,
    PrototypeFacts,
    render_demo,
    render_graduation,
)
from rapid_os.domain.setup import DocState, SetupState
from rapid_os.domain.file_changes import is_tool_artifact
from rapid_os.domain.test_strength import is_test_module
from rapid_os.orchestration.git import run_git
from rapid_os.orchestration.explore import architecture_findings, list_sessions, observe_testing
from rapid_os.orchestration.journal import _git_lines, add_note, verified_entries

# The documents a prototype skipped that an mvp asks for again (the brief, the hypothesis, is kept).
GRADUATION_DOCS = ("business", "data-model", "architecture", "deployment")


class PrototypeError(ValueError):
    def __init__(self, message: str, code: str = GRADUATE_CODE):
        super().__init__(message)
        self.code = code


def _commits(project_root: Path, since: str, ref: str = "HEAD") -> tuple[str, ...]:
    if not since:
        return ()
    return tuple(_git_lines(Path(project_root), "log", "--oneline", "--no-decorate", f"{since}..{ref}"))


def gather_facts(project_root: Path, rapid_dir: Path, *, session_id: str = "", reopened: tuple[str, ...] = (),
                 missing: tuple[str, ...] = ()) -> PrototypeFacts:
    """The sessions (one, with `session_id`), their notes and commits, and the open layer violations."""
    sessions = list_sessions(rapid_dir)
    entries = verified_entries(rapid_dir)
    if session_id:
        sessions = [s for s in sessions if s.id == session_id]
        if not sessions:
            raise ExploreError(f"there is no exploration session '{session_id}'", EXPLORE_SESSION_CODE)
        entries = [e for e in entries if e.session_id == session_id]
    first = next((s.start_head for s in sessions if s.start_head), "")
    # mvp and corporate (3.7): the code of an exploration is on its branch, and its worktree may be gone.
    isolated = next((s for s in reversed(sessions) if s.workspace_path), None)
    ref = isolated.branch if isolated is not None else "HEAD"
    code = Path(isolated.workspace_path) if isolated is not None and Path(isolated.workspace_path).is_dir() \
        else Path(project_root)
    return PrototypeFacts(
        project=Path(project_root).resolve().name,
        sessions=tuple(observe_testing(project_root, rapid_dir, s) if s.active else s for s in sessions),
        entries=tuple(entries),
        commits=_commits(project_root, first, ref),
        violations=tuple(line for _key, line in architecture_findings(code, rapid_dir)),
        reopened_docs=reopened,
        missing=missing,
    )


def write_summary(project_root: Path, rapid_dir: Path, *, out: str = DEMO_FILE,
                  session_id: str = "") -> tuple[Path, PrototypeFacts]:
    facts = gather_facts(project_root, rapid_dir, session_id=session_id)
    path = Path(project_root) / out
    safe_write_text(path, render_demo(facts), encoding="utf-8", backup=path.exists(), create_parents=True)
    return path, facts


@dataclass(frozen=True)
class Graduation:
    state: SetupState
    reopened: tuple[str, ...]
    written: tuple[str, ...]
    warnings: tuple[str, ...]
    note_id: str


def _project_tests(root: Path) -> list[str] | None:
    """Current inventory, independent of what the journal or past sessions recorded."""
    try:
        files = run_git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
        if files.returncode:
            return None
        return sorted({p for p in files.stdout.split("\0") if is_test_module(p)
                       and not p.startswith(".rapid-os/") and not is_tool_artifact(p)
                       and not (root / p).is_symlink() and (root / p).is_file()})
    except OSError:
        return None


def _missing_for_mvp(state: SetupState, tests: list[str] | None = None) -> tuple[str, ...]:
    missing = []
    if not state.test_command:
        missing.append("A test command: `rapid setup set test-command --recommended` (mvp runs require it).")
    missing += [
        "The OWASP ASVS 5.0.0 L1 security baseline: `security.md` was already regenerated for mvp; review the "
        "security debt the prototype left.",
        "The full security CI: `rapid setup ci --regenerate` rewrites the workflows of the prototype (their "
        "dependency findings now block).",
    ]
    if tests is None:
        missing.append("Test inventory unavailable. Check the Git checkout and review existing tests manually.")
    elif tests:
        missing.append("Inherited test files (review drafts, fill gaps and commit the tests to keep before "
                       "the first `/rapid-feature`). With test strength enabled, ruleset 6+ compares changes "
                       "against the starting commit of feature, bugfix and hardening runs with a required test gate.")
        missing.extend(f"`{p}`" for p in tests)
    else:
        missing.append("Tests for what the prototype validated: the first run (`/rapid-feature`) writes them.")
    return tuple(missing)


def graduate(
    project_root: Path,
    rapid_dir: Path,
    config_file: Path,
    templates_dir: Path,
    *,
    env: Mapping[str, str] | None = None,
    ancestry: Callable[[], AncestryResult] | None = None,
) -> Graduation:
    """Move a prototype to `mvp`: the layered architecture stays (now a gate), the standards are regenerated
    (previous copies in `.rapid-os/backups/`), the skipped documents are asked for again and `GRADUATION.md`
    lists what the prototype leaves behind. The journal is kept, with a `decision` note of the graduation."""
    from rapid_os.adapters.setup_store import read_setup_file, write_setup
    from rapid_os.orchestration.setup_apply import architecture_style, refresh_archetype_files

    project_root, rapid_dir = Path(project_root), Path(rapid_dir)
    state, error = read_setup_file(rapid_dir)
    if error:
        raise PrototypeError(error, "RAPID1406")
    if state is None or state.archetype != "prototype":
        raise PrototypeError("this project is not a prototype: only a prototype graduates to mvp")
    active = [s for s in list_sessions(rapid_dir) if s.active]
    if active:
        raise PrototypeError(
            f"exploration session {active[0].id} is still active: end it first with "
            "`rapid explore end --outcome validated|refuted|open`", EXPLORE_SESSION_CODE,
        )
    verified_entries(rapid_dir)  # a broken journal (RAPID1459) stops the graduation before anything changes

    reopened = tuple(d for d in GRADUATION_DOCS if state.doc(d).status == "skipped")
    docs = {**state.docs, **{d: DocState() for d in reopened}}
    graduated = replace(
        state,
        archetype="mvp",
        architecture_style=architecture_style(state),
        docs=docs,
        finished=False,
        drafts_reviewed=False,
    )
    write_setup(rapid_dir, graduated)
    warnings: tuple[str, ...] = ()
    written = [".rapid-os/setup.json"]
    if graduated.stack is not None:
        warnings = refresh_archetype_files(project_root, rapid_dir, config_file, templates_dir, graduated)
        written += [".rapid-os/standards/coding-rules.md", ".rapid-os/standards/security.md"]

    facts = gather_facts(project_root, rapid_dir, reopened=reopened, missing=_missing_for_mvp(graduated, _project_tests(project_root)))
    path = project_root / GRADUATION_FILE
    safe_write_text(path, render_graduation(facts), encoding="utf-8", backup=path.exists())
    written.append(GRADUATION_FILE)

    outcomes = ", ".join(f"{s.id} {s.outcome or 'not closed'}" for s in facts.sessions) or "no sessions"
    note = add_note(project_root, rapid_dir, kind="decision",
                    text=f"The prototype moves to mvp ({outcomes}); it stays a layered monolith. See GRADUATION.md.",
                    env=env, ancestry=ancestry)
    return Graduation(graduated, reopened, tuple(written), tuple(warnings), note.id)
