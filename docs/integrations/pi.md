# Pi Integration

How to work with **Rapid OS** from [Pi](https://github.com/earendil-works/pi) (the `pi` coding agent, npm package `@earendil-works/pi-coding-agent`): installation, a first run, the `/rapid-*` prompt templates, the optional terminal dashboard, MCP and project trust.

Start with [Requirements](#requirements), [Install Pi](#install-pi) and the [Quick start](#quick-start). Every command is in the [command reference](#command-reference). For a complete guided run, follow the [Pi lab](../tutorials/pi-lab.md).

---

## Requirements

| What | Version | Who installs it |
| :--- | :--- | :--- |
| Rapid OS | 3.15.0 or later for the dashboard and `/rapid-comprehend`. Check with `rapid --version`. | You: see [Installation](../installation/index.md). |
| Pi | 1.10.0 is the reference. The dashboard is also tested with 1.4.0. | You, once for your user. **Rapid OS does not install Pi.** |
| Node.js and npm | Node 22.19 or later for Pi 1.10.0. | You. Pi runs on Node, and the dashboard uses Pi's runtime, so it needs no npm install of its own. |
| Git | A recent version. On Windows, Pi runs commands with Git Bash. | You. |
| A model provider | An account or API key for the provider you choose. | You, inside Pi with `/login`. |

## Install Pi

Choose your shell. Install Rapid OS first using the [Linux](../installation/linux.md), [macOS](../installation/macos.md) or [Windows](../installation/windows.md) instructions. If you already have Pi, check its version before deciding whether to install the reference version.

### Linux (Bash) and macOS (Zsh)

Run these commands in Bash or Zsh. If Rapid uses a virtual environment, activate it in each terminal before starting Pi.

```bash
npm install -g @earendil-works/pi-coding-agent@1.10.0
command -v pi
pi --version
type -a rapid
rapid --version
rapid status --help | grep -F -- '--full'
```

If npm installed Pi successfully but your shell cannot find it, run `export PATH="$(npm prefix -g)/bin:$PATH"` in that terminal. If that works, persist the setting in `~/.bashrc` for Bash or `~/.zshrc` for Zsh. If npm reports a permissions error, use a Node environment owned by your user.

### Windows (PowerShell)

Use the `.cmd` launchers if PowerShell blocks npm's `.ps1` scripts.

```powershell
npm.cmd install -g @earendil-works/pi-coding-agent@1.10.0
pi.cmd --version
Get-Command rapid -All
rapid --version
rapid status --help | Select-String -SimpleMatch '--full'
```

If `pi.cmd` is missing, check that the directory printed by `npm.cmd prefix -g` is on your `Path`. See the [Windows notes](https://docs.pi.dev/latest/windows).

### Connect a model on any platform

The first time, connect a model: open `pi` (`pi.cmd` in PowerShell), type `/login` and follow your provider's steps, then choose a model with `/model`. Keep credentials where your provider says, outside your projects.

## Quick start

Run these steps from the root of a Git repository, in a terminal where `rapid --version` and `pi --version` both work.

1. **Set up Rapid OS for Pi.** This writes `AGENTS.md`, the 12 prompt templates in `.pi/prompts/` and the enforcement extension `.pi/extensions/rapid-os.ts`.

   ```bash
   rapid init --agents pi --shortcuts --hooks
   ```

   `rapid init` asks the remaining onboarding questions. In a project that already uses Rapid OS, run `rapid shortcuts install --harness pi --hooks` instead.

2. **Add the dashboard (optional).**

   ```bash
   rapid pi ui install
   ```

3. **Open Pi in the project root**, the folder that contains `.rapid-os/`: run `pi`.
4. **Trust the project.** Review `.pi/extensions/` first. Accept when Pi asks, or run `/trust`, then `/reload`. Until you trust it, Pi does not load the project's templates, hooks or dashboard.
5. **Check the dashboard.** `/rapid` shows **No active run** and suggests choosing a mode.
6. **Ask for work.** Type `/rapid-feature <goal>`, or another mode such as `/rapid-bugfix <bug>`. The agent runs `rapid next --json` and follows the run.
7. **Decide in your own terminal.** When the run waits for you, `/rapid-approve` lists the pending gates and the command to run. Run `rapid approve` in a separate terminal: it refuses to run under Pi (`RAPID1310`).
8. **Start the next story clean.** After `rapid finish`, commit and type `/new` before the next story.

To explain the result before you approve, type `/rapid-comprehend`. See [Comprehend](../guides/comprehend.md).

## Command reference

### In your terminal

| Command | What it does |
| :--- | :--- |
| `rapid init --agents pi --shortcuts --hooks` | Onboarding with Pi selected: `AGENTS.md`, prompt templates and hooks. |
| `rapid shortcuts install --harness pi` | Installs or refreshes the 12 templates in `.pi/prompts/`. Add `--hooks` for `.pi/extensions/rapid-os.ts`, or `--only rapid-comprehend` for one template. |
| `rapid shortcuts install --global --harness pi` | Installs the templates for your user, in `~/.pi/agent/prompts/`, for every project. |
| `rapid shortcuts remove --harness pi` | Removes the project templates. Add `--global` for your user's. |
| `rapid pi ui install` | Installs or updates the dashboard in `.pi/extensions/rapid-os-ui/`. Accepts `--dry-run` and `--json`. |
| `rapid pi ui status` | Shows each dashboard file as installed, outdated, missing or unmanaged. Accepts `--json`. |
| `rapid pi ui remove` | Removes the dashboard. Files you edited are kept. |
| `rapid status --json --full` | Prints the read-only snapshot the dashboard shows. |
| `rapid mcp --ide pi --scope project` | Writes MCP servers to `.pi/mcp.json`. Use `--scope global` for `~/.pi/agent/mcp.json`. |
| `rapid extras install ponytail --harness pi` | Optional extra: the Ponytail skills in `~/.pi/agent/skills/`. |
| `rapid extras install codegraph --harness pi` | Optional extra: registers the CodeGraph MCP server in `~/.pi/agent/mcp.json`. |
| `rapid extras list --harness pi` | Shows which extras are installed and registered. |
| `rapid extras remove codegraph --harness pi` | Removes the local registration. Add `--dry-run` to preview. |
| `rapid extras use codegraph --off` | Turns an extra off for the whole project. |
| `rapid approve` | Approves a gate. Only in a terminal of your own, never inside Pi. |
| `rapid config language es` | Spanish for the dashboard and for shortcuts installed afterwards. Add `--project` for this project only. |
| `rapid doctor` | Diagnoses trust (`RAPID1456`), duplicated shortcuts (`RAPID1321`) and hooks that cannot start (`RAPID1339`). |
| `rapid harness show pi` | Shows Pi's capability profile. |

For plain text symbols, launch `RAPID_PI_ASCII=1 pi` in Bash or Zsh. In PowerShell, set `$env:RAPID_PI_ASCII = '1'` before starting `pi.cmd`.

### Inside Pi

| Command | What it does |
| :--- | :--- |
| `/trust` | Pi command: trusts the project so Pi loads `.pi/prompts`, `.pi/mcp.json` and `.pi/extensions`. |
| `/reload` | Pi command: reloads templates and extensions after you install or update them. |
| `/login`, `/model` | Pi commands: connect a provider and choose the model. |
| `/new` | Pi command: opens a clean context window. Use it after `rapid finish`. |
| `/rapid-init`, `/rapid-feature <goal>`, `/rapid-bugfix <bug>`, `/rapid-refactor <scope>`, `/rapid-hardening <area>`, `/rapid-research <question>`, `/rapid-deploy`, `/rapid-explore <hypothesis>` | Start onboarding or a governed run. See [the 12 shortcuts](../guides/shortcuts.md#3-the-12-shortcuts). |
| `/rapid-next`, `/rapid-status` | Continue the active run, or summarize it. |
| `/rapid-approve` | Shows the pending gates and the command for your terminal. It does not approve. |
| `/rapid-comprehend` | Review and explain the code, or practice an interview with `/rapid-comprehend interview`. |
| `/rapid` | Opens the dashboard overview. |
| `/rapid tasks`, `/rapid gates`, `/rapid usage`, `/rapid quality`, `/rapid evidence`, `/rapid actions`, `/rapid settings` | Opens that view. |
| `/rapid ui compact`, `/rapid ui full`, `/rapid ui off` | Changes the interface mode. `full` asks for confirmation. |
| `/rapid context <1-100>`, `/rapid context off` | Sets the context window warning threshold (default 50%). |
| `/rapid budget <tokens>`, `/rapid budget off` | Turns optional token budget warnings on or off. |
| `/rapid refresh` | Reads the project state again. |

In the dashboard, keys **1** to **8**, Tab and the left and right arrows change the view. Up and down scroll, Enter expands or selects, **R** refreshes and Escape returns to the chat.

## What Rapid OS generates

| What | Where | Pi documentation |
| :--- | :--- | :--- |
| Project context | `AGENTS.md` (the same file as Codex and OpenCode, with the same header: selecting several writes it once) | [README](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/README.md) |
| The 12 shortcuts | `.pi/prompts/rapid-*.md`, or `~/.pi/agent/prompts/` with `--global` | [Prompt templates](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/prompt-templates.md) |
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

## Optional terminal dashboard

Follow the [Pi lab](../tutorials/pi-lab.md) for a complete run. To explain the result or prepare for an interview, use the [Comprehend guide](../guides/comprehend.md).

Open a terminal at the root of the project. Use a Rapid OS build whose `rapid status --help` lists `--full`. The extension targets Pi 1.10.0 and is also tested with Pi 1.4.0. Pi supplies the runtime, so installing the dashboard needs no separate npm installation.

```sh
rapid pi ui install --dry-run
rapid pi ui install
rapid pi ui status --json
```

Review the project code before allowing it with `/trust`. Run `/reload` inside Pi, then `/rapid`. The installer manages only `.pi/extensions/rapid-os-ui/`. It does not install prompts or enable governance. Install the [hooks and prompts](#hooks-run-enforcement) separately if needed. The panel lists Rapid prompt templates that Pi has loaded, including global ones. Selecting a shortcut places it in the editor. Review it and press Enter to send it.

### Working in Pi

Compact mode starts by default: a progress line above the editor and Pi's own footer. `/rapid` opens the panel. It uses two columns from 110 terminal columns and one below that.

| View | Command | What it answers |
| :--- | :--- | :--- |
| Overview | `/rapid` | Where the run is, what it used and the next action. After `rapid finish`, the verdict, the results and the next steps. |
| Tasks | `/rapid tasks` | Progress, the active task, full descriptions and their evidence. |
| Gates | `/rapid gates` | State, last evidence and which decisions are yours. |
| Usage | `/rapid usage` | Tokens and cost of the session and of the run, by model, plus the context window. |
| Quality | `/rapid quality` | Acceptance criteria proved by tests, business rules and the verdict. It stays after the run ends. |
| Evidence | `/rapid evidence` | Records grouped by kind, with their ids. |
| Actions | `/rapid actions` | What you can do in the current state. |
| Settings | `/rapid settings` | Interface, alerts, language and integration checks. |

Keys **1** to **8**, Tab and the left and right arrows change the view. Up and down scroll, Enter expands or selects, **R** refreshes and Escape returns to the chat.

| State | Symbol | Plain text |
| :--- | :--- | :--- |
| Passed | ✓ green | `[ok]` |
| Running | ● violet | `[*]` |
| Pending | ○ yellow | `[ ]` |
| Needs your approval | ◈ amber | `[!]` |
| Blocked or failed | ✗ red | `[x]` |
| Updating | ↻ blue | `[~]` |

A word always accompanies the colour. Set `RAPID_PI_ASCII=1` before opening Pi for the plain text version.

- **A check that passed is not a closed gate.** The gate stays pending until Rapid OS evaluates the run, and the panel says so next to its last evidence.
- **The panel never approves.** Actions places a shortcut in the editor for you to send. Approve or reject in a terminal of your own.
- **Each mode shows its own data**: criteria and rules in feature, root cause and reproduction in bugfix, passing tests before and after in refactor, findings with CWE and CVSS in hardening, the question in research, the plan in deploy, and the hypothesis, time left and testing strategy in explore.
- `/rapid ui full` replaces the header and footer after you confirm. `/rapid ui compact` or `/rapid ui off` restores Pi's own. Use compact mode alongside another footer extension.
- The panel follows the Rapid OS language. English is the default. Run `rapid config language es` for Spanish, or add `--project` for this project only. It does not translate your own texts, Pi or the prompts already installed.

### Reviewing with Comprehend

In a trusted project, refresh the shortcuts and hooks with `rapid shortcuts install --harness pi --hooks` and the dashboard with `rapid pi ui install`. Run `/reload` in Pi. Check Settings for duplicates if Pi loads a different shortcut copy.

Actions prepares `/rapid-comprehend` or `/rapid-comprehend interview` when Pi has loaded the shortcut and a review is possible, for example before approval or after closing an exploration. Check the draft before sending. In Overview and Actions, `Comprehend · 2/4` means the assistant reported two completed blocks. Export paths depend on successful writes reported by Pi. The dashboard creates no study runs, notes or evidence.

If the provider fails, switch models on the same Pi branch and type `continue`. The updated hook recovers the request if the invocation is still available. After `/new` or if that context is missing, specify the mode and target again. Pi controls how model thinking appears.

### Explore in Pi

During an exploration, Tasks shows progress and Gates explains the three possible outcomes. Quality distinguishes observed test files from verified test execution. Evidence shows the journal for this exploration, including counts across all entries and the latest 50 notes. Press **Enter** for text, author, date and related files. Actions can prepare a note. Choose the outcome yourself with `rapid explore end` in your own terminal.

After closing, the panel keeps the outcome, conclusion and workspace details until a newer activity takes precedence. The closing note counts once. Usage measures the exploration separately from engineering runs, using the same session and partial-measurement rules. Cleaning a worktree is a separate decision.

### Automatic refresh

The panel watches the project's `.rapid-os/` folder. An approval, a check or an exploration from another terminal appears without pressing anything. Changes that arrive together cause one read. If a read fails, the last valid state stays on screen marked **Outdated** with the reason, and Actions is empty until the data is current. Press **R** or run `/rapid refresh` to read again at any time.

### Usage and alerts

**Session** counts the entire Pi session tree, including previous branches, like `/session`. It groups responses by the model that answered and shows tools and summaries separately. Input includes cache reads and writes. The USD estimate sums reported prices, which can be missing and may differ from subscription charges.

**Current run** counts only what the panel saw between the start and the end of the run in this session. To do that it stores marks in the Pi session with the session id, the run id, whether the run was starting or ending and whether the measurement is partial. They never contain conversations, code, tool arguments or credentials. The measurement is **partial** if the panel was opened late, paused or reloaded during the run. It is **unavailable** for runs from another session.

- `/rapid context 50` sets the warning threshold for the active model's context window (default 50%). Use a whole number from 1 to 100 or `off`. The warning gets stronger at 75% and 90%, once your threshold is reached. Consider `/compact` yourself. After compaction Pi may report unknown usage until the next response. This alert is independent of Rapid OS's character budget for compiled context.
- `/rapid budget 100000` enables optional cumulative token warnings at 80% and 100%, with the excess. Use `/rapid budget off` to disable them.
- Each crossing reminds you once. Alerts never interrupt the agent, compact the chat or change gates. Limits and the interface mode last until reload or session replacement.

**Tools** distinguishes the project's local CodeGraph index from the MCP server detected by Pi. Check the MCP and CLI call results separately. For Ponytail, the panel distinguishes installed skills, skills Pi detected and skills the agent read. A read alone cannot confirm that the agent followed the skill.

No dashboard is rendered in RPC, JSON or print modes.

### Diagnosis and removal

| What you see | What to do |
| :--- | :--- |
| `rapid was not found` | Open Pi from a terminal where `rapid --version` works. |
| `This Rapid OS version lacks status --full` | Check **Settings → Runtime paths** and run `type -a rapid` in Bash or Zsh, or `Get-Command rapid -All` in PowerShell. Put the compatible CLI first on PATH and restart Pi. Check `rapid status --help` for `--full`. |
| `No project` in a folder inside your project | Open Pi in the project root. The panel shows its path. |
| `RAPID1450` | You are in another run's worktree. Go back to the project root. |
| `Duplicated between folders` in Settings | The same shortcut or skill is installed for your user and for the project. Keep the copy you want. Nothing is removed for you. |

Usage still works when the CLI is missing or outdated. Re-run `rapid pi ui install` to update the panel and then `/reload`. Review and move aside edited files before retrying a conflict. To uninstall, run `rapid pi ui remove` and then `/reload`. Edited files are preserved.

## Extras in all seven modes

Select Pi with `rapid init --agents pi` or during setup. Once the extras are installed, `rapid setup finish` and `rapid pi ui install` sync `AGENTS.md` and initialize the local CodeGraph index. Check installations with `rapid extras list --harness pi`. All seven shortcuts follow the mode instructions and skip unavailable tools. Disable either tool for the project with `rapid extras use ponytail --off` or `rapid extras use codegraph --off`.

## MCP

```bash
rapid mcp --ide pi --scope project   # .pi/mcp.json
rapid mcp --ide pi --scope global    # ~/.pi/agent/mcp.json
```

Each server is written as `{"command": ..., "args": [...], "env": {...}}` under `mcpServers`, merged server by server: the other keys of the file and your own servers stay. Pi reads the project file once you trust the project.

## Hooks (run enforcement)

Pi does not run commands as hooks: it loads extensions. `rapid setup finish` (with `pi` among the agents) or `rapid shortcuts install --harness pi --hooks` writes the extension `.pi/extensions/rapid-os.ts`. Pi loads it once you trust the project (`/trust`).

- `tool_call` runs `rapid hook pre-tool --harness pi` and blocks what Rapid OS denies: `rapid approve`, `rapid abort`, `rapid run gate`, `rapid evidence add`, `rapid spec status`, and any write inside `.rapid-os/`.
- `agent_settled` runs `rapid hook stop --harness pi`. While the run still has work for the agent, the extension sends it the next step as a message. It never does so after you stop the agent. Rapid OS stops after `hooks.max_stop_blocks` blocks for the same action (default 3).
- If `rapid` does not start, the extension lets the tool through and `rapid doctor` warns (`RAPID1339`). The file carries the `generated by rapid hooks` marker: Rapid OS never overwrites or removes an extension with that name that you wrote.
- **A clean window for each story.** After `rapid finish`, commit and clear the context window with `/new` before the next story: the state is in `.rapid-os/` and in Git. The pre-tool hook refuses `rapid start` in the session that finished the run (`RAPID1468`); in the new session, `/rapid-next` goes on. See [shortcuts, section 4](../guides/shortcuts.md#a-clean-context-window-for-each-story).

## Limits

- **The hooks need trust.** Until you trust the project, Pi does not load `.pi/extensions/rapid-os.ts`, and nothing stops the agent from writing to `.rapid-os/`; see [what each harness guarantees](https://github.com/alyconr/Rapid-OS#harness-guarantees).
- **Extras.** `rapid extras install ponytail --harness pi` writes the skills to `~/.pi/agent/skills/`, and `rapid extras install codegraph --harness pi` runs `codegraph install --target=pi`, which registers the MCP server in `~/.pi/agent/mcp.json` ([extras guide](../guides/extras.md)).
- The built-in `pi` capability profile is conservative, like the others: `rapid harness show pi`.

## Advanced mode (v3 commands)

The v3 commands (`rapid spec`, `rapid run`, `rapid evidence`, `rapid eval run`…) remain available for CI, debugging and auditing; you do not need them day to day. The manual flow is the same for every harness: see the [OpenAI Codex guide](codex.md#advanced-mode-v3-commands) and the [CLI reference](../cli.md).
