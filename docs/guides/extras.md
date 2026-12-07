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
| Claude Code (`claude`) | `~/.claude/skills/ponytail*/SKILL.md` | `claude`: MCP in `~/.claude.json`, auto-allow of `mcp__codegraph__*` and a prompt hook in `~/.claude/settings.json`, and a CodeGraph block in `~/.claude/CLAUDE.md` |
| Codex (`codex`) | `~/.agents/skills/ponytail*/SKILL.md` | `codex`: `[mcp_servers.codegraph]` in `~/.codex/config.toml`, a prompt hook in `~/.codex/hooks.json`, and a block in `~/.codex/AGENTS.md` |
| Cursor (`cursor`) | `~/.cursor/skills/ponytail*/SKILL.md` | `cursor`: MCP in `~/.cursor/mcp.json` |
| Antigravity (`antigravity`) | `~/.gemini/config/skills/ponytail*/SKILL.md` | `antigravity`: MCP in `~/.gemini/config/mcp_config.json` (it removes the old `~/.gemini/antigravity/mcp_config.json`) |
| VS Code / Copilot (`vscode`) | Not supported: VS Code has no user-level skills folder, so it is skipped with `RAPID1325` | `copilot-vscode` |
| OpenCode (`opencode`) | `~/.config/opencode/skills/ponytail*/SKILL.md` | `opencode`: MCP in `~/.config/opencode/opencode.jsonc` under `mcp.servers` |
| Pi (`pi`) | `~/.pi/agent/skills/ponytail*/SKILL.md` | `pi`: MCP in `~/.pi/agent/mcp.json` under `mcpServers` |

CodeGraph writes its own configuration and is the one that knows the exact files, so Rapid OS does not touch them. `codegraph install --print-config <target>` shows what it writes for one target, and `codegraph uninstall` removes it.

### Safety

- **ponytail**: Rapid OS checks the bundled copy against the SHA-256 in `UPSTREAM.json` before writing it (`RAPID1325` if it does not match). Each file ends with the marker `<!-- installed by rapid extras: ponytail <commit> -->`. If a file is already there, Rapid OS keeps a `.bak` before replacing it (`RAPID1316` when it lacked the marker, for example one from ponytail's own plugin). `rapid extras remove ponytail` deletes only files with the marker.
- **CodeGraph**: the version is pinned in `templates/extras/codegraph/codegraph.json`, and npm runs with `--ignore-scripts` (the package has no install scripts, so this changes nothing for it and keeps a compromised dependency from running code). Rapid OS runs `npm` and `codegraph` without a shell. When `codegraph --version` already reports the pinned version, npm is skipped and only `codegraph install` runs (that also works without npm). A step that fails is `RAPID1326`; without npm it is `RAPID906`. On Windows npm cannot replace CodeGraph's files while an open agent runs its MCP server (exit `-4082` or `-4048`): close Claude Code, Codex, Cursor, Antigravity, OpenCode and Pi and run the command again. These are the exact commands (`rapid extras install codegraph --dry-run` prints them for your selection):

  ```bash
  npm install -g --ignore-scripts @colbymchenry/codegraph@1.6.7
  codegraph install --target=claude,codex --location=global --yes
  ```

### What else CodeGraph sets up

`codegraph install` does more than register the MCP. Know this before you accept it:

- **Prompt hooks.** For Claude Code and Codex it adds a hook that runs `codegraph` on each prompt you send. Codex does not run a new hook until you trust it: open Codex, run `/hooks` and approve the CodeGraph hook.
- **Telemetry.** CodeGraph sends anonymous usage data by default and says so when it installs. To turn it off, run `codegraph telemetry off`, or set `CODEGRAPH_TELEMETRY=0` in your environment.
- **Updating with agents open.** A running agent keeps the CodeGraph MCP server open. On Windows, npm cannot replace its files then and leaves `EPERM` warnings and leftover folders under the global `node_modules`. Close Claude Code, Codex, Cursor, Antigravity, OpenCode and Pi before you run `rapid extras install codegraph` again, and run it once more if you see `EPERM`.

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

`codegraph init` builds the project's index in `.codegraph/`. Rapid OS never runs it: indexing your code is your decision. The index is local and is rebuilt by `codegraph init`, so `rapid extras use codegraph` adds `.codegraph/` to the project's `.gitignore`. If the project has no `.gitignore`, Rapid OS does not create one; add the line yourself.

### In the engineering modes

The section above applies to everything the agent does. Each governed mode also adds, in the instructions of `rapid next`, what to use each extra for in that mode. It only does that when the project lists the extra in `extras`:

| Mode | CodeGraph (`codegraph_explore`) | ponytail |
| :--- | :--- | :--- |
| `/rapid-feature` | Where the feature fits (modules, symbols, callers) for `affected_paths`; the code and callers of a symbol before editing it. | Review the run's diff with `ponytail-review` before verifying. |
| `/rapid-bugfix` | The call path from the symptom to the cause, cited in `root_cause`; the other callers the fix must not break. | Same review with `ponytail-review`. |
| `/rapid-refactor` | Who calls what you refactor and whether tests cover it; a task to cover it first if they do not. | `ponytail-audit` to find what is left over, then the `ponytail-review` review. |
| `/rapid-hardening` | The trust boundaries: inputs, where they are validated, and who calls the sensitive functions (auth, database queries, commands, deserialization, crypto, secrets); the control must reach every caller. | The minimal change is the one that closes the whole finding, with its test. It never removes or simplifies a validation, an access control or error handling to make the diff smaller. Then the `ponytail-review` review. |
| `/rapid-research` | Answers about the code, each cited with its `file:line`. | — |
| `/rapid-deploy` | The code facts of the plan (it already used CodeGraph without `extras`). | Only the artifacts and resources the plan asks for. |

Runs with an isolated workspace work in a worktree beside the project (`<project>-<run-id>`). `.codegraph/` is not versioned, so the worktree has no index, and that is expected. The agent queries the main checkout's index (`projectPath`) to understand the starting code and reads the files it changes in the worktree, because the index does not see those changes.

## Updating and removing

- A new version of Rapid OS can bring a newer copy of ponytail or a newer CodeGraph version. `rapid doctor` reports an outdated ponytail with `RAPID1324`, and `rapid extras list` shows the CodeGraph CLI as `outdated`. Run `rapid extras install <extra> --harness <id>` again.
- `rapid extras remove ponytail --harness <id>` deletes the files with the marker. `rapid extras remove codegraph --harness <id>` runs `codegraph uninstall ... --keep-cli`. The npm package stays: `npm uninstall -g @colbymchenry/codegraph`.
- `rapid doctor` reports `RAPID1323` when the project uses an extra that is missing for your user, or uses CodeGraph without `.codegraph/`.

## Limits

- Only ponytail's skills are bundled, not its hooks (they need Node). If you want them, install ponytail's own plugin instead, following [its instructions](https://github.com/DietrichGebert/ponytail/blob/main/INSTALL.md), and do not install it with `rapid extras` as well, or the agent sees each skill twice.
- If you choose both `cursor` and `codex`, Cursor can show the ponytail skills twice, because at user level it reads `~/.agents/skills` (Codex's folder) as well as `~/.cursor/skills`. For Cursor alongside Codex, installing for `codex` is enough.
- On Antigravity, if `~/.gemini/antigravity/mcp_config.json` is a link to `~/.gemini/config/mcp_config.json`, CodeGraph 1.6.7 writes its entry and then deletes the old path, and the entry can be lost with it. `rapid extras list` checks both files and shows `missing` for `antigravity` when that happens. Run `codegraph install --print-config antigravity` and add the `codegraph` entry it prints to `mcpServers` in `~/.gemini/config/mcp_config.json` by hand.

See the [`rapid extras` reference](../cli.md) and the [product boundaries](../concepts/product-boundaries.md).
