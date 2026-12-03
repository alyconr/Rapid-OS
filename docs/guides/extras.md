---
title: Third-party extras (ponytail and CodeGraph)
description: Install the ponytail skill and the CodeGraph MCP for your agents with Rapid OS, per harness, and add the rules that tell the agent when to use them.
---

# Third-party extras: ponytail and CodeGraph

Rapid OS can install two third-party tools for your agents. It does so **only when you accept them**, never by default:

| Extra | What it is | How Rapid OS installs it | License |
| :--- | :--- | :--- | :--- |
| **ponytail** | Six skills that make the agent write the smallest change that solves the whole task (`/ponytail`, `/ponytail-review`, `/ponytail-audit`, `/ponytail-debt`, `/ponytail-gain`, `/ponytail-help`). Validation, error handling, security and accessibility are never cut. | A copy bundled with Rapid OS, pinned to an upstream commit. It needs no network and no Node. | MIT, [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) |
| **CodeGraph** | A local graph of your code (SQLite in `.codegraph/`) that the agent queries through the MCP tool `codegraph_explore` instead of searching file by file. | `npm install -g @colbymchenry/codegraph` at a pinned version, then CodeGraph's own `codegraph install`, which registers the MCP server in each harness. It needs Node.js. | MIT, [colbymchenry/codegraph](https://github.com/colbymchenry/codegraph) |

There are two steps, because each one happens in a different place:

1. **Install them for your user** (once per machine): `rapid extras install`. The Rapid OS installer offers it at the end.
2. **Use them in a project** (once per project): `rapid extras use`. This adds the rules that tell the agent when to use them to `CLAUDE.md`, `AGENTS.md`, `.cursorrules` and the other agent files.

## 1. Install them for your user

The installer (`install.ps1` or `install.sh`) first asks which agents get the `/rapid-*` shortcuts. If you name any, it then asks about each extra:

```text
¿Instalar la skill ponytail para claude? [s/N]
¿Instalar CodeGraph (MCP; npm @colbymchenry/codegraph en versión fijada, necesita Node.js) para claude? [s/N]
```

Only `s` installs. Without a terminal, the installer installs nothing and prints the commands. You can run them yourself at any time:

```bash
rapid extras install ponytail --harness claude
rapid extras install codegraph --harness claude
rapid extras list
```

Repeat `--harness` for several agents (`--harness claude --harness codex`), and add `--dry-run` to see what would be written and run without doing it.

### What ends up where, per harness

| Harness (`--harness`) | ponytail (user skills folder) | CodeGraph (`codegraph install` target) |
| :--- | :--- | :--- |
| Claude Code (`claude`) | `~/.claude/skills/ponytail*/SKILL.md` | `claude`: MCP in `~/.claude.json`, auto-allow of `mcp__codegraph__*` in `~/.claude/settings.json`, and a CodeGraph block in `~/.claude/CLAUDE.md` |
| Codex (`codex`) | `~/.agents/skills/ponytail*/SKILL.md` | `codex`: `[mcp_servers.codegraph]` in `~/.codex/config.toml` and a block in `~/.codex/AGENTS.md` |
| Cursor (`cursor`) | `~/.cursor/skills/ponytail*/SKILL.md` | `cursor`: MCP in `~/.cursor/mcp.json` |
| Antigravity (`antigravity`) | `~/.gemini/config/skills/ponytail*/SKILL.md` | `antigravity` |
| VS Code / Copilot (`vscode`) | Not supported: VS Code has no user-level skills folder, so it is skipped with `RAPID1325` | `copilot-vscode` |

CodeGraph writes its own configuration and is the one that knows the exact files, so Rapid OS does not touch them. `codegraph install --print-config <target>` shows what it writes for one target, and `codegraph uninstall` removes it.

### Safety

- **ponytail**: Rapid OS checks the bundled copy against the SHA-256 in `UPSTREAM.json` before writing it (`RAPID1325` if it does not match). Each file ends with the marker `<!-- installed by rapid extras: ponytail <commit> -->`. If a file is already there, Rapid OS keeps a `.bak` before replacing it (`RAPID1316` when it lacked the marker, for example one from ponytail's own plugin). `rapid extras remove ponytail` deletes only files with the marker.
- **CodeGraph**: the version is pinned in `templates/extras/codegraph/codegraph.json`, and npm runs with `--ignore-scripts` (the package has no install scripts, so this changes nothing for it and keeps a compromised dependency from running code). Rapid OS runs `npm` and `codegraph` without a shell. A step that fails is `RAPID1326`; without npm it is `RAPID906`. These are the exact commands (`rapid extras install codegraph --dry-run` prints them for your selection):

  ```bash
  npm install -g --ignore-scripts @colbymchenry/codegraph@1.6.7
  codegraph install --target=claude,codex --location=global --yes
  ```

## 2. Use them in a project

Installing them for your user makes the skill and the MCP available, but nothing tells the agent **when** to use them in this project. That is what `rapid extras use` does:

```bash
rapid extras use ponytail codegraph
codegraph init
```

`rapid extras use` writes `"extras": ["ponytail", "codegraph"]` in `.rapid-os/config.json` and regenerates the agent files (`CLAUDE.md` for Claude Code, `AGENTS.md` for Codex, `.cursorrules` for Cursor, and those of Antigravity and VS Code). They get this section:

```markdown
### 🧰 HERRAMIENTAS DEL AGENTE
- **ponytail** (skill `ponytail`): en cada tarea de código aplica la skill `ponytail`: el cambio más pequeño que resuelva la tarea completa. Nunca recortes validación ..., ni las specs, gates, tests y evidencia que exige Rapid OS: si chocan, mandan las reglas de Rapid OS.
- **CodeGraph** (MCP `codegraph`): ... usa primero la herramienta MCP `codegraph_explore` ...
```

The rules state that Rapid OS's specs, gates, tests and evidence win over ponytail when they clash. The section is generated from the project config, like the standards, so the whole team gets the same rules. Without `extras` the agent files stay as they were. To stop using one: `rapid extras use codegraph --off`.

`codegraph init` builds the project's index in `.codegraph/`. Rapid OS never runs it: indexing your code is your decision. Add `.codegraph/` to `.gitignore` if you do not want it in the repository.

## Updating and removing

- A new version of Rapid OS can bring a newer copy of ponytail or a newer CodeGraph version. `rapid doctor` reports an outdated ponytail with `RAPID1324`, and `rapid extras list` shows the CodeGraph CLI as `outdated`. Run `rapid extras install <extra> --harness <id>` again.
- `rapid extras remove ponytail --harness <id>` deletes the files with the marker. `rapid extras remove codegraph --harness <id>` runs `codegraph uninstall ... --keep-cli`. The npm package stays: `npm uninstall -g @colbymchenry/codegraph`.
- `rapid doctor` reports `RAPID1323` when the project uses an extra that is missing for your user, or uses CodeGraph without `.codegraph/`.

## Limits

- Only ponytail's skills are bundled, not its hooks (they need Node). If you want them, install ponytail's own plugin instead, following [its instructions](https://github.com/DietrichGebert/ponytail/blob/main/INSTALL.md), and do not install it with `rapid extras` as well, or the agent sees each skill twice.
- If you choose both `cursor` and `codex`, Cursor can show the ponytail skills twice, because at user level it reads `~/.agents/skills` (Codex's folder) as well as `~/.cursor/skills`. For Cursor alongside Codex, installing for `codex` is enough.
- `rapid mcp --ide <id> --scope global` replaces the whole `mcp.json` of Cursor and Antigravity. Run it **before** `rapid extras install codegraph`, or run `codegraph install` again afterwards (the previous file is kept as `.bak`).

See the [`rapid extras` reference](../cli.md) and the [product boundaries](../concepts/product-boundaries.md).
