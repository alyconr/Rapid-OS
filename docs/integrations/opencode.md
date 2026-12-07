# OpenCode Integration

How to work with **Rapid OS** from [OpenCode](https://opencode.ai/docs): the `/rapid-*` commands, the project context and MCP.

---

## What Rapid OS generates

| What | Where | OpenCode documentation |
| :--- | :--- | :--- |
| Project context | `AGENTS.md` (the same file as Codex, with the same header: selecting both writes it once) | [Rules](https://opencode.ai/docs/rules) |
| The 10 shortcuts | `.opencode/commands/rapid-*.md`, or `~/.config/opencode/commands/` with `--global` | [Commands](https://opencode.ai/docs/commands) |
| MCP servers | `opencode.json` (project) or `~/.config/opencode/opencode.json` (global), under `mcp.servers` | [MCP servers](https://opencode.ai/docs/mcp-servers) |

Select OpenCode during onboarding (`rapid setup set agents opencode`, or option 6 in `rapid init`), or install the shortcuts in an existing project:

```bash
rapid shortcuts install --harness opencode            # in the project
rapid shortcuts install --global --harness opencode   # for your user, in every project
```

## Main workflow: shortcuts

The shortcuts are OpenCode *commands*: type `/rapid-init` to drive the onboarding and `/rapid-feature <goal>` (or another mode) to work inside a governed run. The loop they follow, human approval and common errors are in the [shortcuts guide](../guides/shortcuts.md).

OpenCode runs the `` !`rapid next --json` `` line of the command before sending the prompt, like Claude Code, so the agent starts with the state of the run. `rapid` must be on the `PATH` of the terminal where you open OpenCode (`rapid --version`).

OpenCode also lists to the model the skills of `.claude/skills` and `.agents/skills`. If the project has the `/rapid-*` skills of Claude Code or Codex too, `rapid shortcuts install` warns with `RAPID1321`: nothing breaks, invoke the command.

### Human approval

`/rapid-approve` **does not approve**: it shows the pending gates and their evidence and gives you the command for your terminal. `rapid approve` requires an interactive terminal of your own and fails with `RAPID1310` when it runs under OpenCode: Rapid OS recognizes the `opencode` process among the parent processes (also installed with `npm install -g @opencode/cli` or in `~/.opencode/bin`), and also uses that to record `opencode` as the harness of a run.

## MCP

```bash
rapid mcp --ide opencode --scope project   # opencode.json
rapid mcp --ide opencode --scope global    # ~/.config/opencode/opencode.json
```

Each server is written as `{"type": "local", "command": [...], "environment": {...}}` under `mcp.servers`, merged server by server: the other keys of the file and your own servers stay. OpenCode also reads `opencode.jsonc`; Rapid OS does not rewrite a JSONC file, because its comments would be lost: if only `opencode.jsonc` exists, `rapid mcp` reports it with `RAPID1413`, prints the block to paste and writes nothing.

## Limits

- **No Rapid OS hooks yet.** Nothing stops the agent from writing to `.rapid-os/` or from stopping in the middle of a run; see [what each harness guarantees](https://github.com/alyconr/Rapid-OS#harness-guarantees).
- **Extras.** `rapid extras install ponytail --harness opencode` writes the skills to `~/.config/opencode/skills/`, and `rapid extras install codegraph --harness opencode` runs `codegraph install --target=opencode`, which registers the MCP server in `~/.config/opencode/opencode.jsonc` under `mcp.servers` ([extras guide](../guides/extras.md)). If you later run `rapid mcp --ide opencode --scope global` and there is no `opencode.json`, Rapid OS leaves that `opencode.jsonc` as it is and prints the block to paste.
- The built-in `opencode` capability profile is conservative, like the others: `rapid harness show opencode`.

## Advanced mode (v3 commands)

The v3 commands (`rapid spec`, `rapid run`, `rapid evidence`, `rapid eval run`…) remain available for CI, debugging and auditing; you do not need them day to day. The manual flow is the same for every harness: see the [OpenAI Codex guide](codex.md#advanced-mode-v3-commands) and the [CLI reference](../cli.md).
