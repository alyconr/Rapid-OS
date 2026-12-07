# Pi Integration

How to work with **Rapid OS** from [Pi](https://github.com/earendil-works/pi) (the `pi` coding agent, npm package `@earendil-works/pi-coding-agent`): the `/rapid-*` prompt templates, the project context, MCP and project trust.

---

## What Rapid OS generates

| What | Where | Pi documentation |
| :--- | :--- | :--- |
| Project context | `AGENTS.md` (the same file as Codex and OpenCode, with the same header: selecting several writes it once) | [README](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/README.md) |
| The 10 shortcuts | `.pi/prompts/rapid-*.md`, or `~/.pi/agent/prompts/` with `--global` | [Prompt templates](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/prompt-templates.md) |
| MCP servers | `.pi/mcp.json` (project) or `~/.pi/agent/mcp.json` (global), under `mcpServers` | [MCP](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/mcp.md) |

Select Pi during onboarding (`rapid setup set agents pi`, or option 7 in `rapid init`), or install the shortcuts in an existing project:

```bash
rapid shortcuts install --harness pi            # in the project
rapid shortcuts install --global --harness pi   # for your user, in every project
```

## Main workflow: shortcuts

The shortcuts are Pi *prompt templates*: type `/rapid-init` to drive the onboarding and `/rapid-feature <goal>` (or another mode) to work inside a governed run. The loop they follow, human approval and common errors are in the [shortcuts guide](../guides/shortcuts.md).

Pi does not run commands inside a template, so the text asks the agent to run `rapid next --json` first, as in Codex. What you type after the command reaches the agent through `$ARGUMENTS`, at the end of the template. `rapid` must be on the `PATH` of the terminal where you open Pi (`rapid --version`).

### Trust the project

Pi loads the project's `.pi/prompts`, `.pi/mcp.json` and `.pi/extensions` only once you trust the project ([security](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/security.md)). Until then the `/rapid-*` templates of the project do not show up. Open Pi in the project and run `/trust`; the decision is saved in `~/.pi/agent/trust.json`. `rapid doctor` reminds you (`RAPID1456`, INFO). `AGENTS.md` loads without trust. Templates installed with `--global` do not need it.

Pi also lists the skills of `.agents/skills` (Codex and Antigravity) to the model. If the project has those `/rapid-*` skills too, `rapid shortcuts install` warns with `RAPID1321`: nothing breaks, invoke the template.

### Human approval

`/rapid-approve` **does not approve**: it shows the pending gates and their evidence and gives you the command for your terminal. `rapid approve` requires an interactive terminal of your own and fails with `RAPID1310` when it runs under Pi: Rapid OS recognizes the `pi` process, or Node running the `pi-coding-agent` package, among the parent processes, and also uses that to record `pi` as the harness of a run.

## MCP

```bash
rapid mcp --ide pi --scope project   # .pi/mcp.json
rapid mcp --ide pi --scope global    # ~/.pi/agent/mcp.json
```

Each server is written as `{"command": ..., "args": [...], "env": {...}}` under `mcpServers`, merged server by server: the other keys of the file and your own servers stay. Pi reads the project file once you trust the project.

## Limits

- **No Rapid OS hooks yet.** Nothing stops the agent from writing to `.rapid-os/` or from stopping in the middle of a run; see [what each harness guarantees](https://github.com/alyconr/Rapid-OS#harness-guarantees).
- **Extras.** `rapid extras install ponytail --harness pi` writes the skills to `~/.pi/agent/skills/`, and `rapid extras install codegraph --harness pi` runs `codegraph install --target=pi`, which registers the MCP server in `~/.pi/agent/mcp.json` ([extras guide](../guides/extras.md)).
- The built-in `pi` capability profile is conservative, like the others: `rapid harness show pi`.

## Advanced mode (v3 commands)

The v3 commands (`rapid spec`, `rapid run`, `rapid evidence`, `rapid eval run`…) remain available for CI, debugging and auditing; you do not need them day to day. The manual flow is the same for every harness: see the [OpenAI Codex guide](codex.md#advanced-mode-v3-commands) and the [CLI reference](../cli.md).
