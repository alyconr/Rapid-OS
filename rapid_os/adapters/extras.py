"""Third-party tools Rapid OS installs for the user only when asked: the ponytail skill and the CodeGraph MCP.

ponytail is a copy bundled in templates/extras/ponytail/ (pinned to an upstream commit, see UPSTREAM.json),
written to the user-level skills folder of each harness with the same rules as the shortcuts: identical content
is not rewritten, different content is backed up first, and `remove` only deletes files with the marker.

CodeGraph needs its own binary: `npm install -g @colbymchenry/codegraph@<pinned>` and then its own
`codegraph install`, which merges the MCP server (and a short instructions block) into each harness's config.

Project setup detects installed tools for selected agents. The rules in CLAUDE.md, AGENTS.md and other
agent files use the resulting project config. Explicit `rapid extras use` choices take precedence.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Mapping, Sequence

from rapid_os.adapters.agents import DEFAULT_AGENT_REGISTRY, AgentRegistry
from rapid_os.adapters.shortcut_installer import (
    PlannedFile,
    RemovalEntry,
    ShortcutError,
    _read_existing,
    _target,
)
from rapid_os.core.filesystem import safe_write_text
from rapid_os.core.i18n import tr
from rapid_os.core.process import run_command

EXTRAS = ("ponytail", "codegraph")
PONYTAIL_SKILLS = ("ponytail", "ponytail-audit", "ponytail-debt", "ponytail-gain", "ponytail-help", "ponytail-review")
PONYTAIL_MARKER = "<!-- installed by rapid extras: ponytail"
EXTRA_REQUEST_CODE = "RAPID1325"
CODEGRAPH_FAILED_CODE = "RAPID1326"
_VERSION_RE = re.compile(r"\d+\.\d+\.\d+")


class ExtrasError(ShortcutError):
    """Expected failure of `rapid extras`, reported as `RAPIDxxxx message` with exit 1."""


@dataclass(frozen=True)
class PonytailBundle:
    commit: str
    skills: Mapping[str, str]  # skill name -> SKILL.md as bundled (LF), without the marker

    def content(self, skill: str) -> str:
        return self.skills[skill].rstrip("\n") + f"\n\n{PONYTAIL_MARKER} {self.commit[:12]} -->\n"


@dataclass(frozen=True)
class CodegraphPin:
    package: str
    version: str
    targets: Mapping[str, str]  # Rapid OS harness id -> `codegraph install --target` id

    @property
    def spec(self) -> str:
        return f"{self.package}@{self.version}"


def validate_extra_names(names: Iterable[str] | None) -> tuple[str, ...]:
    wanted = list(dict.fromkeys(names or ()))
    if not wanted:
        raise ExtrasError(EXTRA_REQUEST_CODE, f"Name at least one extra: {', '.join(EXTRAS)}.")
    unknown = [n for n in wanted if n not in EXTRAS]
    if unknown:
        raise ExtrasError(EXTRA_REQUEST_CODE, f"Unknown extra: {', '.join(unknown)}. Known: {', '.join(EXTRAS)}.")
    return tuple(n for n in EXTRAS if n in wanted)


def rules_text(templates_dir: Path, name: str) -> str:
    return (Path(templates_dir) / "extras" / name / "rules.md").read_text(encoding="utf-8").strip()


# --------------------------------------------------------------------------- ponytail


def load_ponytail(templates_dir: Path) -> PonytailBundle:
    folder = Path(templates_dir) / "extras" / "ponytail"
    try:
        upstream = json.loads((folder / "UPSTREAM.json").read_text(encoding="utf-8"))
        skills = {}
        for name in PONYTAIL_SKILLS:
            text = (folder / f"{name}.md").read_bytes().decode("utf-8").replace("\r\n", "\n")
            if hashlib.sha256(text.encode("utf-8")).hexdigest() != upstream["files"][f"{name}.md"]:
                raise ValueError(f"{name}.md does not match UPSTREAM.json")
            skills[name] = text
        commit = str(upstream["commit"])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise ExtrasError(EXTRA_REQUEST_CODE, f"The bundled copy of ponytail in {folder} is not usable: {exc}") from exc
    return PonytailBundle(commit, skills)


def ponytail_harnesses(
    harness_ids: Sequence[str], registry: AgentRegistry = DEFAULT_AGENT_REGISTRY
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """(harnesses with a user-level skills folder, harnesses without one)."""
    supported = tuple(h for h in harness_ids if registry.get(h).global_skill_folder is not None)
    return supported, tuple(h for h in harness_ids if h not in supported)


def unsupported_ponytail_warning(harness_id: str, registry: AgentRegistry = DEFAULT_AGENT_REGISTRY) -> str:
    return (
        f"{EXTRA_REQUEST_CODE} ponytail: {harness_id} has no user-level skills folder "
        f"({registry.get(harness_id).global_docs_url or 'not documented'}); skipped."
    )


def _ponytail_outputs(
    bundle: PonytailBundle, harness_ids: Sequence[str], registry: AgentRegistry
) -> dict[Path, tuple[str, list[str], str]]:
    merged: dict[Path, tuple[str, list[str], str]] = {}
    for harness_id in harness_ids:
        root = registry.get(harness_id).global_skill_folder
        if root is None:
            continue
        for skill in PONYTAIL_SKILLS:
            relative = Path(*root, skill, "SKILL.md")
            if relative in merged:
                merged[relative][1].append(harness_id)
            else:
                merged[relative] = (bundle.content(skill), [harness_id], skill)
    return merged


def plan_ponytail(
    home: Path, harness_ids: Sequence[str], bundle: PonytailBundle, registry: AgentRegistry = DEFAULT_AGENT_REGISTRY
) -> tuple[tuple[PlannedFile, ...], tuple[str, ...]]:
    """Files to write under `home` and warnings (RAPID1316 for a file without the marker)."""
    files, warnings = [], []
    merged = _ponytail_outputs(bundle, harness_ids, registry)
    for relative in sorted(merged, key=lambda p: p.as_posix()):
        content, owners, skill = merged[relative]
        existing = _read_existing(_target(home, relative))
        if existing is None:
            action = "create"
        elif existing == content:
            action = "unchanged"
        else:
            action = "update"
            if PONYTAIL_MARKER not in existing:
                warnings.append(
                    f"RAPID1316 ~/{relative.as_posix()} exists without the rapid extras marker; it will be "
                    "replaced and the previous content kept as .bak."
                )
        files.append(PlannedFile(relative, content, tuple(owners), skill, action))
    return tuple(files), tuple(warnings)


def apply_ponytail(home: Path, files: Iterable[PlannedFile]) -> tuple[Path, ...]:
    written = []
    for planned in files:
        if planned.action == "unchanged":
            continue
        try:
            safe_write_text(_target(home, planned.path), planned.content, backup=True, create_parents=True)
        except OSError as exc:
            raise ExtrasError("RAPID1314", f"Cannot write ~/{planned.path.as_posix()}: {exc}") from exc
        written.append(planned.path)
    return tuple(written)


def plan_ponytail_removal(
    home: Path, harness_ids: Sequence[str], bundle: PonytailBundle, registry: AgentRegistry = DEFAULT_AGENT_REGISTRY
) -> tuple[RemovalEntry, ...]:
    entries = []
    merged = _ponytail_outputs(bundle, harness_ids, registry)
    for relative in sorted(merged, key=lambda p: p.as_posix()):
        _content, owners, skill = merged[relative]
        existing = _read_existing(_target(home, relative))
        if existing is None:
            action = "absent"
        elif PONYTAIL_MARKER in existing:
            action = "remove"
        else:
            action = "skip_unmarked"
        entries.append(RemovalEntry(relative, tuple(owners), skill, action))
    return tuple(entries)


def ponytail_state(home: Path, harness_id: str, bundle: PonytailBundle, registry: AgentRegistry = DEFAULT_AGENT_REGISTRY) -> str:
    """installed | outdated | missing | unmanaged | unsupported, over the six skills of one harness."""
    root = registry.get(harness_id).global_skill_folder
    if root is None:
        return "unsupported"
    states = set()
    for skill in PONYTAIL_SKILLS:
        path = Path(home, *root, skill, "SKILL.md")
        try:
            existing = path.read_bytes().decode("utf-8") if path.is_file() else None
        except (OSError, UnicodeDecodeError):
            existing = ""
        if existing is None:
            states.add("missing")
        elif existing.replace("\r\n", "\n") == bundle.content(skill):
            states.add("installed")
        elif PONYTAIL_MARKER in existing:
            states.add("outdated")
        else:
            states.add("unmanaged")
    if states == {"missing"}:
        return "missing"
    if "unmanaged" in states:
        return "unmanaged"
    return "installed" if states == {"installed"} else "outdated"  # some skills old or missing


# --------------------------------------------------------------------------- codegraph


def load_codegraph_pin(templates_dir: Path) -> CodegraphPin:
    path = Path(templates_dir) / "extras" / "codegraph" / "codegraph.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        pin = CodegraphPin(str(data["package"]), str(data["version"]), dict(data["targets"]))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise ExtrasError(EXTRA_REQUEST_CODE, f"{path} is not usable: {exc}") from exc
    if not _VERSION_RE.fullmatch(pin.version):
        raise ExtrasError(EXTRA_REQUEST_CODE, f"{path}: version must be pinned (x.y.z), got '{pin.version}'.")
    return pin


def _which(names: Sequence[str], which_fn: Callable) -> str | None:
    for name in names:
        found = which_fn(name)
        if found:
            return found
    return None


def resolve_npm(which_fn: Callable = shutil.which, os_name: str | None = None) -> str | None:
    names = ("npm.cmd", "npm.exe", "npm") if (os_name or os.name) == "nt" else ("npm",)
    return _which(names, which_fn)


def resolve_codegraph(
    which_fn: Callable = shutil.which, os_name: str | None = None, npm_prefix: str | None = None
) -> str | None:
    """`codegraph` on PATH, or in npm's global folder when that folder is not on PATH yet."""
    windows = (os_name or os.name) == "nt"
    found = _which(("codegraph.cmd", "codegraph.exe", "codegraph") if windows else ("codegraph",), which_fn)
    if found or not npm_prefix:
        return found
    candidate = Path(npm_prefix) / "codegraph.cmd" if windows else Path(npm_prefix) / "bin" / "codegraph"
    return str(candidate) if candidate.is_file() else None


def codegraph_targets(pin: CodegraphPin, harness_ids: Sequence[str]) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """(codegraph target ids, Rapid OS harnesses codegraph has no target for)."""
    targets = tuple(pin.targets[h] for h in harness_ids if h in pin.targets)
    return targets, tuple(h for h in harness_ids if h not in pin.targets)


def npm_install_argv(npm: str, pin: CodegraphPin) -> list[str]:
    # The package and its platform packages have no install scripts: --ignore-scripts changes nothing for them
    # and keeps a compromised dependency from running code at install time.
    return [npm, "install", "-g", "--ignore-scripts", pin.spec]


def codegraph_install_argv(codegraph: str, targets: Sequence[str]) -> list[str]:
    return [codegraph, "install", f"--target={','.join(targets)}", "--location=global", "--yes"]


def codegraph_uninstall_argv(codegraph: str, targets: Sequence[str]) -> list[str]:
    return [codegraph, "uninstall", f"--target={','.join(targets)}", "--location=global", "--yes", "--keep-cli"]


def codegraph_version(codegraph: str | None, runner=subprocess.run) -> str | None:
    if not codegraph:
        return None
    try:
        completed = run_command([codegraph, "--version"], check=False, capture_output=True, runner=runner)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    output = completed.stdout if isinstance(completed.stdout, str) else (completed.stdout or b"").decode("utf-8", "replace")
    match = _VERSION_RE.search(output or "")
    return match.group(0) if match else None


def npm_global_prefix(npm: str, runner=subprocess.run) -> str | None:
    try:
        completed = run_command([npm, "prefix", "-g"], check=False, capture_output=True, runner=runner)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    output = completed.stdout if isinstance(completed.stdout, str) else (completed.stdout or b"").decode("utf-8", "replace")
    return output.strip() or None


def codegraph_registered(home: Path, harness_id: str) -> bool | None:
    """Whether the harness's user-level config names the codegraph MCP server; None when Rapid OS does not check it."""
    home = Path(home)
    if harness_id == "antigravity":
        # codegraph writes ~/.gemini/config/mcp_config.json and deletes the legacy file, which some setups keep as
        # a link to the new one (so the entry can vanish with it): either file naming codegraph counts.
        candidates = (home / ".gemini" / "config" / "mcp_config.json", home / ".gemini" / "antigravity" / "mcp_config.json")
        return any(codegraph_registered_in(path, json_file=True) for path in candidates)
    if harness_id == "opencode":
        # `codegraph install --target opencode` writes ~/.config/opencode/opencode.jsonc under mcp.servers (OpenCode
        # reads opencode.json too): either file naming codegraph counts.
        folder = home / ".config" / "opencode"
        return any(
            codegraph_registered_in(folder / name, json_file=True, servers_key=("mcp", "servers"))
            for name in ("opencode.json", "opencode.jsonc")
        )
    files = {
        "claude": home / ".claude.json",
        "codex": home / ".codex" / "config.toml",
        "cursor": home / ".cursor" / "mcp.json",
        "pi": home / ".pi" / "agent" / "mcp.json",  # `codegraph install --print-config pi`
    }
    path = files.get(harness_id)
    if path is None:
        return None
    return codegraph_registered_in(path, json_file=harness_id != "codex")


def codegraph_registered_in(path: Path, *, json_file: bool, servers_key: Sequence[str] = ("mcpServers",)) -> bool:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    if not json_file:
        return re.search(r"^\[mcp_servers\.[\"']?codegraph[\"']?\]", text, re.MULTILINE) is not None
    try:
        servers = json.loads(strip_jsonc(text))
        for key in servers_key:
            servers = servers.get(key, {})
    except (ValueError, AttributeError):
        return False
    return isinstance(servers, dict) and "codegraph" in servers


def strip_jsonc(text: str) -> str:
    """JSON from JSONC: without `//` and `/* */` comments outside strings, and without trailing commas. Only to
    read a file; Rapid OS never writes a JSONC one (its comments would be lost)."""
    out: list[str] = []
    i, n = 0, len(text)
    while i < n:
        char = text[i]
        if char == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            out.append(text[i : j + 1])
            i = j + 1
        elif text.startswith("//", i):
            end = text.find("\n", i)
            i = n if end == -1 else end
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            i = n if end == -1 else end + 2
        else:
            out.append(char)
            i += 1
    return re.sub(r",(\s*[}\]])", r"\1", "".join(out))


# libuv's EBUSY and EPERM: on Windows npm cannot replace files that a running process holds open.
_WINDOWS_LOCKED_CODES = (-4082, -4048)
LOCKED_FILES_HINT = (
    "An open agent (Claude Code, Codex, Cursor, Antigravity, OpenCode, Pi) runs the CodeGraph MCP server and locks its files: "
    "close them and run the command again."
)


def run_codegraph_step(argv: Sequence[str], what: str, runner=subprocess.run, os_name: str | None = None) -> None:
    try:
        completed = run_command(list(argv), check=False, runner=runner)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise ExtrasError(CODEGRAPH_FAILED_CODE, f"{what} could not run: {exc}") from exc
    code = getattr(completed, "returncode", 0)
    windows = (os_name or os.name) == "nt"
    if windows and isinstance(code, int) and code > 0x7FFFFFFF:
        code -= 1 << 32  # Windows exit codes are unsigned 32-bit: show npm's -4082, not 4294963214
    if code != 0:
        message = f"{what} failed (exit {code}): {' '.join(argv)}"
        if windows and code in _WINDOWS_LOCKED_CODES:
            message += f". {LOCKED_FILES_HINT}"
        raise ExtrasError(CODEGRAPH_FAILED_CODE, message)


# --------------------------------------------------------------------------- project rules


def _automatic(config: Mapping) -> dict[str, list[str]]:
    scopes = config.get("extras_auto")
    if not isinstance(scopes, dict):
        return {}
    return {name: ids for name, ids in scopes.items()
            if name in EXTRAS and isinstance(ids, list) and all(isinstance(h, str) for h in ids)}


def project_extras(config: Mapping, harnesses: Sequence[str] | None = None) -> tuple[str, ...]:
    """Manual choices apply project-wide. Automatic rules follow the agents that have the extra."""
    listed = config.get("extras") if isinstance(config, Mapping) else None
    if not isinstance(listed, list):
        return ()
    scopes = _automatic(config)
    return tuple(name for name in EXTRAS if name in listed and (
        harnesses is None or name not in scopes or any(h in scopes[name] for h in harnesses)
    ))


def _has_ponytail(home: Path, harness: str) -> bool:
    if harness not in DEFAULT_AGENT_REGISTRY.ids():
        return False
    folder = DEFAULT_AGENT_REGISTRY.get(harness).global_skill_folder
    if not folder:
        return False
    # A partial installation must not offer a review/audit skill that is absent.
    try:
        return all(home.joinpath(*folder, skill, "SKILL.md").is_file() for skill in PONYTAIL_SKILLS)
    except OSError:
        return False


def action_extras(config: Mapping, root: Path, harness: str | None = None) -> tuple[str, ...]:
    """A read-only check. Never spawn the CLI or build an index from next/status or hooks."""
    scopes = _automatic(config)
    if not scopes:
        return project_extras(config)
    if not harness:
        from rapid_os.core.harness_detect import detect_harness

        harness = detect_harness(None, os.environ, config).harness_id
    names = list(project_extras(config, (harness,)))
    if "ponytail" in names and "ponytail" in scopes and not _has_ponytail(Path.home(), harness):
        names.remove("ponytail")
    if "codegraph" in names and "codegraph" in scopes:
        if not codegraph_registered(Path.home(), harness) or not has_codegraph_index(root):
            names.remove("codegraph")
    return tuple(names)


def _index_root(root: Path) -> Path | None:
    """Read Git's linked checkout pointers locally. Never index if they are unreadable."""
    gitfile = root / ".git"
    try:
        if gitfile.is_file():
            pointer = gitfile.read_text(encoding="utf-8").strip()
            if not pointer.startswith("gitdir:"):
                return None
            gitdir = root / pointer[7:].strip()
            common = gitdir / "commondir"
            if common.is_file():
                relative = common.read_text(encoding="utf-8").strip()
                return (gitdir / relative).resolve().parent if relative else None
    except (OSError, UnicodeError, ValueError):
        return None
    return root


def has_codegraph_index(root: Path) -> bool:
    checkout = _index_root(root)
    return checkout is not None and (checkout / ".codegraph" / "codegraph.db").is_file()


def _index(root: Path, cli: str | None, templates: Path) -> str | None:
    """Return a diagnostic instead of making an optional tool a prerequisite for setup."""
    checkout = _index_root(root)
    if checkout is not None and (checkout / ".codegraph" / "codegraph.db").is_file():
        return None
    if checkout != root:
        return tr("Use the CodeGraph index in the main checkout. No worktree index was created.")
    directory = root / ".codegraph"
    if not cli:
        return tr("CodeGraph is unavailable. Run codegraph init at the project root when installed.")
    if directory.exists() or directory.is_symlink() or directory.resolve() != root.resolve() / ".codegraph":
        return tr("Existing .codegraph path without a database. Check it before running codegraph init.")
    try:
        # Do not execute a project-local binary discovered through the current directory on Windows.
        if (not Path(cli).is_absolute() or Path(cli).resolve().is_relative_to(root.resolve())
                or codegraph_version(cli) != load_codegraph_pin(templates).version):
            return tr("Automatic indexing needs the pinned global CodeGraph CLI. Check rapid extras list.")
        result = run_command([cli, "init", "--yes", "--local-only"], cwd=root, capture_output=True,
                             check=False, env={**os.environ, "CODEGRAPH_TELEMETRY": "0"})
        if result.returncode == 0 and (directory / "codegraph.db").is_file():
            return None
    except (OSError, ValueError, ExtrasError, subprocess.SubprocessError):
        pass
    return tr("CodeGraph initialization failed. Check codegraph init at the project root.")


def sync_project(config: dict, root: Path, home: Path, templates: Path, *,
                 enable: Sequence[str] = (), disable: Sequence[str] = (),
                 discover: bool = True, manage_gitignore: bool = True) -> tuple[dict, list[str]]:
    """Reconcile detected installations without forgetting explicit use/--off or changing user installs."""
    from rapid_os.orchestration.setup_apply import update_gitignore

    ids = [agent.id for agent in DEFAULT_AGENT_REGISTRY.enabled(config.get("tools", []))]
    scopes = _automatic(config)
    manual = (set(project_extras(config)) - scopes.keys() - set(disable)) | set(enable)
    disabled = config.get("extras_disabled", [])
    off = {name for name in EXTRAS if isinstance(disabled, list) and name in disabled}
    off = (off | set(disable)) - set(enable)
    notes = []
    # Shared rules survive a missing local installation or a failed index. Only
    # project choices (including removing an agent) can narrow their scope.
    for name in manual | off:
        scopes.pop(name, None)
    if discover:
        scopes = {name: [h for h in agents if h in ids] for name, agents in scopes.items()}
        scopes = {name: agents for name, agents in scopes.items() if agents}

    def include(name: str, agents: list[str]) -> None:
        if agents:
            scopes[name] = list(dict.fromkeys([*scopes.get(name, []), *agents]))

    if discover and "ponytail" not in manual | off:
        include("ponytail", [h for h in ids if _has_ponytail(home, h)])
    # Uninstall keeps the CLI. Its presence says nothing about an agent's MCP registration.
    available = []
    if discover and "codegraph" not in manual | off:
        available = [h for h in ids if codegraph_registered(home, h)]
    if "codegraph" in enable or (discover and ("codegraph" in manual or available)):
        if manage_gitignore and ".codegraph/" in update_gitignore(root, [".codegraph/"]):
            notes.append(tr("Added .codegraph/ to .gitignore."))
        error = _index(root, resolve_codegraph(), templates)
        if error:
            notes.append(f"{CODEGRAPH_FAILED_CODE} {error}")
        else:
            include("codegraph", available)
    result = dict(config)
    for key, value in (("extras", [n for n in EXTRAS if n in manual or n in scopes]),
                       ("extras_auto", scopes), ("extras_disabled", [n for n in EXTRAS if n in off])):
        if value:
            result[key] = value
        else:
            result.pop(key, None)
    return result, notes


def extras_context(project_rapid_dir: Path, templates_dir: Path, harnesses: Sequence[str] | None = None) -> str:
    """The agent-files section for the extras the project uses; empty when it uses none."""
    try:
        config = json.loads((Path(project_rapid_dir) / "config.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    names = project_extras(config, harnesses) if isinstance(config, dict) else ()
    rules = []
    for name in names:
        try:
            rule = rules_text(templates_dir, name)
            scope = _automatic(config).get(name)
            if scope and harnesses and not set(harnesses).issubset(scope):
                agents = ", ".join(h for h in harnesses if h in scope)
                rule = f"- [{agents}] " + rule.removeprefix("- ")
            rules.append(rule)
        except OSError:
            continue
    if not rules:
        return ""
    return "\n### 🧰 AGENT TOOLS\n" + "\n".join(rules) + "\n"
