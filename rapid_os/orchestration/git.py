"""The one door to git.

Every git command Rapid OS runs goes through `run_git`, so the two settings that make that safe
are never forgotten:

- `safe.directory=<root>`: inside the Codex sandbox on Windows the commands run as another
  Windows user, and git refuses a folder whose owner is not the one asking ("dubious
  ownership"). Rapid OS trusts only the project root, never `*`.
- `core.fsmonitor=false`: the fsmonitor is what lets a repository that is not ours run a program
  when it is read.
- `diff --no-ext-diff`: disables global external diff drivers (`sem setup`, `difftastic`, `delta`, etc.)
  on `git diff` calls so unified hunks and `--name-only` stay machine-readable.

`person_git_trust` is the exception on purpose: it asks git the way the *person's own terminal*
would (without those settings) to learn whether they need the exception for themselves.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path
from rapid_os.core.i18n import N_, tr

PERSON_ACTION_ID = "git-safe-directory"
PERSON_ACTION_WHY = (
    N_("The harness runs the commands as another Windows user and git requires the owner of the folder to be the same user that uses it.")
)
# Evidence is verified byte by byte: git must store and check out `.rapid-os/` exactly as Rapid OS wrote it.
LINE_ENDINGS_RULE = ".rapid-os/** -text"
LINE_ENDINGS_CAUSE_CODE = "RAPID1437"


def line_endings_repair() -> str:
    return tr("If .rapid-os/ is already in commits: in the copy where 'rapid evidence verify' passes (the bytes Rapid OS wrote), add the rule '{LINE_ENDINGS_RULE}', run 'git add --renormalize .rapid-os/' and commit. In a clone that already fails do not renormalize (it would store the converted bytes): bring .rapid-os/ from the good copy.").format(LINE_ENDINGS_RULE=LINE_ENDINGS_RULE)


def line_endings_cause() -> str:
    return tr("{LINE_ENDINGS_CAUSE_CODE} Likely cause: git may have changed the line endings (core.autocrlf); add .gitattributes with '{LINE_ENDINGS_RULE}'. {LINE_ENDINGS_REPAIR}").format(LINE_ENDINGS_CAUSE_CODE=LINE_ENDINGS_CAUSE_CODE, LINE_ENDINGS_RULE=LINE_ENDINGS_RULE, LINE_ENDINGS_REPAIR=line_endings_repair())


LOCAL_SERVICES_TEXT = N_("To start the local services (database, etc.), run in your terminal: {command}")
PERSON_ACTION_TEXT = N_("To use git yourself in this folder, run in your terminal: {command}")


def git_root(root: Path | str | None) -> Path:
    """The absolute project root git runs in."""
    return Path(root if root is not None else ".").absolute()


def is_untrusted_message(stderr: str | None) -> bool:
    """git's refusal to read a folder somebody else owns."""
    text = stderr or ""
    return "dubious ownership" in text or "safe.directory" in text


def run_git(root: Path | str | None, *args: str) -> subprocess.CompletedProcess:
    """Run `git <args>` in `root`, trusting `root` (and only `root`), without fsmonitor or external diff drivers.

    Raises OSError when git cannot be executed (not installed, or `root` is not a directory).
    """
    base = git_root(root)
    git_args = list(args)
    if git_args and git_args[0] == "diff" and "--no-ext-diff" not in git_args:
        git_args.insert(1, "--no-ext-diff")
    return subprocess.run(
        [
            "git",
            "-c",
            f"safe.directory={base.as_posix()}",
            "-c",
            "core.fsmonitor=false",
            *git_args,
        ],
        cwd=str(base),
        capture_output=True,
        # git writes paths, messages and diffs in UTF-8, not in the Windows code page (H-57).
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        shell=False,
    )


def in_work_tree(root: Path | str | None) -> bool:
    """Whether `root` is inside a git work tree (False without git)."""
    try:
        result = run_git(root, "rev-parse", "--is-inside-work-tree")
    except OSError:
        return False
    return result.returncode == 0 and result.stdout.strip() == "true"


def line_endings_rule_missing(root: Path | str | None) -> bool:
    """True when `root` is in git and git may still convert the line endings of `.rapid-os/`.

    It asks git instead of reading `.gitattributes`: a broader rule of the person (`* -text`) also counts, and a
    later line that turns conversion back on counts against it."""
    if not in_work_tree(root):
        return False
    try:
        result = run_git(root, "check-attr", "text", "--", ".rapid-os/evidence/probe")
    except OSError:
        return False
    return result.returncode == 0 and not result.stdout.rstrip().endswith(": text: unset")


def autocrlf_active(root: Path | str | None) -> bool:
    """`core.autocrlf` is `true` or `input` for this repository: git rewrites line endings when it can."""
    try:
        result = run_git(root, "config", "--get", "core.autocrlf")
    except OSError:
        return False
    return result.returncode == 0 and result.stdout.strip().lower() in ("true", "input", "yes", "on", "1")


def line_endings_at_risk(root: Path | str | None) -> bool:
    """A failed byte comparison here may be git's doing: in git, without the rule or with `core.autocrlf` on."""
    return in_work_tree(root) and (line_endings_rule_missing(root) or autocrlf_active(root))


@dataclass(frozen=True)
class PersonGitTrust:
    """Whether the person needs `safe.directory` to use git by hand in this folder."""

    needs_exception: bool = False
    command: str | None = None


def person_git_trust(root: Path | str | None) -> PersonGitTrust:
    """Ask git as the person's terminal would (no `-c`). If git refuses with "dubious ownership"
    but `run_git` works, the folder needs the exception for whoever uses git by hand.

    The command is per user (`--global` is read only by them, no administrator rights). Never
    `--system` and never `*`.
    """
    base = git_root(root)
    try:
        person = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            cwd=str(base),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            shell=False,
        )
        if person.returncode == 0 or not is_untrusted_message(person.stderr):
            return PersonGitTrust()
        ours = run_git(base, "rev-parse", "--is-inside-work-tree")
    except OSError:
        return PersonGitTrust()
    if ours.returncode == 0 and ours.stdout.strip() == "true":
        return PersonGitTrust(True, f"git config --global --add safe.directory {base.as_posix()}")
    return PersonGitTrust()


def person_actions(root: Path | str | None) -> list[dict[str, str]]:
    """What only the person can do, each with its exact command. Empty when nothing applies."""
    actions: list[dict[str, str]] = []
    trust = person_git_trust(root)
    if trust.needs_exception:
        actions.append({"id": PERSON_ACTION_ID, "why": tr(PERSON_ACTION_WHY), "command": trust.command or ""})
    actions.extend(local_services_actions(root))
    actions.extend(baas_actions(root))
    return actions


def baas_actions(root: Path | str | None) -> list[dict[str, str]]:
    """`supabase init` / `supabase start` or `firebase init` / `firebase emulators:start` for a BaaS project."""
    from rapid_os.adapters.setup_store import read_setup_file
    from rapid_os.domain.baas import local_actions

    base = git_root(root)
    state, _ = read_setup_file(base / ".rapid-os")
    provider = state.stacks.get("baas") if state is not None else None
    if provider is None:
        return []
    initialized = (base / "supabase" / "config.toml").is_file() if provider.id == "supabase" else (base / "firebase.json").is_file()
    return local_actions(provider.id, initialized=initialized, frontend_test=state.test_command)


def local_services_actions(root: Path | str | None) -> list[dict[str, str]]:
    """`docker compose up -d` while the project has a compose file and a service decided for now."""
    from rapid_os.adapters.setup_store import read_setup_file
    from rapid_os.domain.services import COMPOSE_FILE_NAMES, LOCAL_SERVICES_ACTION, services_now

    base = git_root(root)
    if not any((base / name).is_file() for name in COMPOSE_FILE_NAMES):
        return []
    state, _ = read_setup_file(base / ".rapid-os")
    if state is None or not services_now(state.services):
        return []
    return [{**LOCAL_SERVICES_ACTION, "why": tr(LOCAL_SERVICES_ACTION["why"])}]


def person_action_lines(actions: list[dict[str, str]]) -> list[str]:
    """The text form of `person_actions`."""
    lines: list[str] = []
    for action in actions:
        text = action.get("text") or (tr(LOCAL_SERVICES_TEXT) if action.get("id") == "local-services" else tr(PERSON_ACTION_TEXT))
        lines.append(text.format(command=action["command"]))
        lines.append(tr("  Why: {why}").format(why=action['why']))
    return lines
