import json
from dataclasses import dataclass
from pathlib import Path

from rapid_os.adapters.mcp.claude_desktop import render_claude_desktop_config
from rapid_os.core.filesystem import create_backup, safe_write_text
from rapid_os.core.paths import RAPID_HOME


MANAGED_TOML_BEGIN = "# BEGIN RAPID OS MCP"
MANAGED_TOML_END = "# END RAPID OS MCP"

SUPPORTED_MCP_IDES = ("codex", "claude", "cursor", "vscode", "antigravity", "opencode", "pi")

SUPPORTED_MCP_SCOPES = {
    "codex": ("project", "global"),
    "claude": ("project", "global"),
    "cursor": ("project", "global"),
    "vscode": ("project",),
    "antigravity": ("global",),
    "opencode": ("project", "global"),
    "pi": ("project", "global"),
}

OPENCODE_SCHEMA_URL = "https://opencode.ai/config.json"


@dataclass(frozen=True)
class McpInstallTarget:
    ide: str
    scope: str
    path: Path
    format: str
    # The object holding the servers; dotted for a nested one (OpenCode's `mcp.servers`).
    json_key: str | None = None
    # A file the editor used to read, which Rapid OS no longer writes (Antigravity before ~/.gemini/config).
    legacy_path: Path | None = None
    # A JSONC file the editor reads instead of `path` (OpenCode's opencode.jsonc): Rapid OS does not rewrite it,
    # because the comments would be lost.
    jsonc_path: Path | None = None


def resolve_supported_mcp_scopes(ide: str):
    if ide not in SUPPORTED_MCP_SCOPES:
        raise ValueError(f"Unsupported MCP IDE: {ide}")
    return SUPPORTED_MCP_SCOPES[ide]


def resolve_mcp_install_target(ide: str, scope: str, current_dir: Path, home_dir=None):
    if ide not in SUPPORTED_MCP_IDES:
        raise ValueError(f"Unsupported MCP IDE: {ide}")

    supported_scopes = resolve_supported_mcp_scopes(ide)
    if scope not in supported_scopes:
        supported = ", ".join(supported_scopes)
        raise ValueError(f"Unsupported scope '{scope}' for {ide}. Supported: {supported}")

    home_dir = Path(home_dir) if home_dir else RAPID_HOME.parent
    current_dir = Path(current_dir)

    if ide == "codex":
        path = (
            current_dir / ".codex" / "config.toml"
            if scope == "project"
            else home_dir / ".codex" / "config.toml"
        )
        return McpInstallTarget(ide=ide, scope=scope, path=path, format="toml")

    if ide == "claude":
        path = (
            current_dir / ".mcp.json"
            if scope == "project"
            else home_dir / ".claude.json"
        )
        return McpInstallTarget(
            ide=ide,
            scope=scope,
            path=path,
            format="json",
            json_key="mcpServers",
        )

    if ide == "cursor":
        path = (
            current_dir / ".cursor" / "mcp.json"
            if scope == "project"
            else home_dir / ".cursor" / "mcp.json"
        )
        return McpInstallTarget(
            ide=ide,
            scope=scope,
            path=path,
            format="json",
            json_key="mcpServers",
        )

    if ide == "vscode":
        return McpInstallTarget(
            ide=ide,
            scope=scope,
            path=current_dir / ".vscode" / "mcp.json",
            format="json",
            json_key="servers",
        )

    if ide == "opencode":
        # https://opencode.ai/docs/config: the project's opencode.json(c), or ~/.config/opencode/opencode.json(c).
        folder = current_dir if scope == "project" else home_dir / ".config" / "opencode"
        return McpInstallTarget(
            ide=ide,
            scope=scope,
            path=folder / "opencode.json",
            format="json",
            json_key="mcp.servers",
            jsonc_path=folder / "opencode.jsonc",
        )

    if ide == "pi":
        # https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/mcp.md: `mcpServers` in .pi/mcp.json
        # (read once the person trusts the project) or ~/.pi/agent/mcp.json.
        path = current_dir / ".pi" / "mcp.json" if scope == "project" else home_dir / ".pi" / "agent" / "mcp.json"
        return McpInstallTarget(ide=ide, scope=scope, path=path, format="json", json_key="mcpServers")

    # Antigravity 2.0, its IDE and its CLI share ~/.gemini/config/mcp_config.json (Google's Developer Knowledge
    # MCP codelab); ~/.gemini/antigravity/mcp_config.json is the old IDE file.
    return McpInstallTarget(
        ide=ide,
        scope=scope,
        path=home_dir / ".gemini" / "config" / "mcp_config.json",
        format="json",
        json_key="mcpServers",
        legacy_path=home_dir / ".gemini" / "antigravity" / "mcp_config.json",
    )


def leftover_legacy_file(target: McpInstallTarget) -> Path | None:
    """The old file of the editor when it still exists and is not the new one (a link to it), else None."""
    legacy = target.legacy_path
    if legacy is None or not legacy.is_file():
        return None
    try:
        if target.path.exists() and legacy.samefile(target.path):
            return None
    except OSError:
        return None
    return legacy


def _render_server_definition(server):
    definition = dict(server.extra or {})
    definition.update(
        {
            "command": server.command,
            "args": list(server.args),
        }
    )
    if server.env:
        definition["env"] = dict(server.env)
    return definition


def render_claude_mcp_json(mcp_config):
    return render_claude_desktop_config(mcp_config)


def render_cursor_mcp_json(mcp_config):
    return render_claude_desktop_config(mcp_config)


def render_vscode_mcp_json(mcp_config):
    servers = {}
    for server in mcp_config.servers:
        servers[server.id] = _render_server_definition(server)
    return {"servers": servers}


def render_antigravity_mcp_json(mcp_config):
    # Antigravity MCP docs are not modeled in this repository yet.
    # Use the current JSON-compatible `mcpServers` structure conservatively.
    return render_claude_desktop_config(mcp_config)


def _escape_toml_string(value: str):
    return value.replace("\\", "\\\\").replace('"', '\\"')


def _to_toml_value(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, str):
        return f'"{_escape_toml_string(value)}"'
    if isinstance(value, list):
        return "[" + ", ".join(_to_toml_value(item) for item in value) + "]"
    if isinstance(value, tuple):
        return "[" + ", ".join(_to_toml_value(item) for item in value) + "]"
    if isinstance(value, dict):
        items = ", ".join(
            f"{key} = {_to_toml_value(item)}" for key, item in value.items()
        )
        return "{ " + items + " }"
    raise TypeError(f"Unsupported TOML value: {value!r}")


def render_opencode_json(mcp_config):
    """OpenCode V2: each server under `mcp.servers`, `type: local` with the command and its arguments in one list.
    https://opencode.ai/docs/mcp-servers"""
    servers = {}
    for server in mcp_config.servers:
        definition = {"type": "local", "command": [server.command, *server.args]}
        if server.env:
            definition["environment"] = dict(server.env)
        servers[server.id] = definition
    return {"$schema": OPENCODE_SCHEMA_URL, "mcp": {"servers": servers}}


def render_codex_config_toml(mcp_config):
    lines = []
    for server in mcp_config.servers:
        lines.append(f"[mcp_servers.{server.id}]")
        definition = _render_server_definition(server)
        for key, value in definition.items():
            lines.append(f"{key} = {_to_toml_value(value)}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_mcp_install_content(target: McpInstallTarget, mcp_config):
    if target.ide == "codex":
        return render_codex_config_toml(mcp_config)
    if target.ide == "claude":
        return render_claude_mcp_json(mcp_config)
    if target.ide == "cursor":
        return render_cursor_mcp_json(mcp_config)
    if target.ide == "vscode":
        return render_vscode_mcp_json(mcp_config)
    if target.ide == "antigravity":
        return render_antigravity_mcp_json(mcp_config)
    if target.ide == "opencode":
        return render_opencode_json(mcp_config)
    if target.ide == "pi":
        # stdio servers: `command`, `args`, `env` (Pi's MCP documentation), the shape of Claude's file.
        return render_claude_desktop_config(mcp_config)
    raise ValueError(f"Unsupported MCP IDE: {target.ide}")


def _replace_managed_toml_block(existing_text: str, rendered_block: str):
    managed_block = (
        MANAGED_TOML_BEGIN + "\n" + rendered_block.rstrip() + "\n" + MANAGED_TOML_END
    )
    if MANAGED_TOML_BEGIN in existing_text and MANAGED_TOML_END in existing_text:
        start = existing_text.index(MANAGED_TOML_BEGIN)
        end = existing_text.index(MANAGED_TOML_END, start) + len(MANAGED_TOML_END)
        prefix = existing_text[:start].rstrip()
        suffix = existing_text[end:].lstrip("\n")
        parts = [part for part in (prefix, managed_block, suffix) if part]
        return "\n\n".join(parts).rstrip() + "\n"

    existing_text = existing_text.rstrip()
    if not existing_text:
        return managed_block + "\n"
    return existing_text + "\n\n" + managed_block + "\n"


def _merge_json_servers(target: McpInstallTarget, rendered_content):
    """The existing file with Rapid OS's servers written into it, one by one.

    The other keys of the file and the servers Rapid OS does not generate (`codegraph`, the person's own) stay:
    only a server with the same id is replaced. A server Rapid OS generated before and no longer generates stays
    too, because nothing marks it as Rapid OS's; remove it by hand."""
    if not target.path.exists():
        return rendered_content
    try:
        existing_payload = json.loads(target.path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Cannot safely merge existing JSON at {target.path}: {exc.msg}") from exc
    if not isinstance(existing_payload, dict):
        raise ValueError(f"Cannot safely merge existing JSON at {target.path}: root must be an object")
    keys = target.json_key.split(".")
    container, rendered = existing_payload, rendered_content
    for depth, key in enumerate(keys):
        rendered = rendered[key]
        current = container.get(key)
        if current is None:
            current = {}
        if not isinstance(current, dict):
            raise ValueError(
                f"Cannot safely merge existing JSON at {target.path}: '{'.'.join(keys[: depth + 1])}' must be an object"
            )
        if depth == len(keys) - 1:
            container[key] = {**current, **rendered}
        else:
            container[key] = current
            container = current
    return existing_payload


def _jsonc_refusal(target: McpInstallTarget, rendered_content) -> str | None:
    """Why Rapid OS does not write the config, when the editor reads a JSONC file and there is no JSON one."""
    jsonc = target.jsonc_path
    if jsonc is None or target.path.exists() or not jsonc.exists():
        return None
    block = json.dumps(rendered_content, indent=2)
    return (
        f"RAPID1413 {jsonc} is JSONC and Rapid OS does not rewrite it (its comments would be lost). "
        f"Add these servers to it by hand, under {target.json_key}:\n{block}"
    )


def write_mcp_install_target(target: McpInstallTarget, rendered_content):
    target.path.parent.mkdir(parents=True, exist_ok=True)

    if target.format == "toml":
        existing_text = ""
        if target.path.exists():
            existing_text = target.path.read_text(encoding="utf-8")
        updated_text = _replace_managed_toml_block(existing_text, rendered_content)
        safe_write_text(
            target.path,
            updated_text,
            encoding="utf-8",
            backup=True,
            create_parents=True,
        )
        return target.path

    if target.format != "json":
        raise ValueError(f"Unsupported MCP target format: {target.format}")

    refusal = _jsonc_refusal(target, rendered_content)
    if refusal:
        raise ValueError(refusal)
    payload = _merge_json_servers(target, rendered_content)

    safe_write_text(
        target.path,
        json.dumps(payload, indent=2) + "\n",
        encoding="utf-8",
        backup=True,
        create_parents=True,
    )
    return target.path
