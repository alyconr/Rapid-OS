<a name="readme-top"></a>

<div align="center">

# ⚡ Rapid OS

### Your agent says "done". Rapid OS checks it.

Evidence it runs itself and your approval, before any work counts as finished.

Works with Claude Code, Codex, Cursor, VS Code, Antigravity, OpenCode and Pi ([what each one guarantees](#harness-guarantees)).

**[Documentation](https://alyconr.github.io/Rapid-OS/)** · **[Why Rapid OS](https://alyconr.github.io/Rapid-OS/concepts/why-rapid-os)** · **[How it works](https://alyconr.github.io/Rapid-OS/concepts/how-it-works)** · **[Hands-on labs](https://alyconr.github.io/Rapid-OS/tutorials)** · **[Documentación en español](https://alyconr.github.io/Rapid-OS/es/)**

</div>

<details>
  <summary>Table of Contents</summary>
  <ol>
    <li><a href="#quick-start-shortcuts">Quick start with shortcuts</a></li>
    <li><a href="#harness-guarantees">What each harness guarantees</a></li>
    <li><a href="#about-the-project">The problems it solves</a></li>
    <li><a href="#how-it-works">How it works</a></li>
    <li><a href="#whats-in-3-18">What's in 3.18</a></li>
    <li><a href="#install">Install</a> · <a href="#update">Update</a></li>
    <li><a href="#learn">Learn: adoption path and labs</a></li>
    <li><a href="#documentation-map">Documentation map</a></li>
    <li><a href="#limits">What Rapid OS does not do</a></li>
    <li><a href="#start-contributing">Start Contributing</a> · <a href="#faq">FAQ</a> · <a href="#license">License</a></li>
  </ol>
</details>

---

## ⚡ Quick start with shortcuts <a name="quick-start-shortcuts"></a>

[Install Rapid OS](#install) and accept the shortcuts when the installer offers them (or run `rapid init --shortcuts` in your project). Then work from your agent:

```text
/rapid-init invoicing API for small businesses          # onboarding: stack, documents, test command
/rapid-feature add CSV export to the monthly report     # one governed run: spec, tasks, tests, evidence
/rapid-status                                           # tasks, gates and the last verdict
/rapid-next                                             # carry on, for example after your approval
/rapid-comprehend                                       # understand the code until you can explain it
```

In Codex the prefix is `$`: `$rapid-feature add CSV export to the monthly report`.

There is one shortcut per mode (`/rapid-feature`, `/rapid-bugfix`, `/rapid-refactor`, `/rapid-hardening`, `/rapid-research`, `/rapid-deploy`, and `/rapid-explore` for prototypes). When the agent says it is done, Rapid OS checks its evidence: the tests it ran itself with `rapid check`, against the spec. When a person is needed, the agent stops and gives you one command to run in **your terminal**:

```bash
rapid approve gate.final-verification
```

Then type `/rapid-next` to close the run. Rapid OS does not commit: you review the changes and commit them.

Per-harness details: [Shortcuts per harness](https://alyconr.github.io/Rapid-OS/guides/shortcuts). The v3 commands (`rapid spec`, `rapid run`, `rapid evidence`, `rapid eval`…) remain available as **Advanced mode** for CI, debugging and auditing: see the [CLI reference](https://alyconr.github.io/Rapid-OS/cli).

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 🛡️ What each harness guarantees <a name="harness-guarantees"></a>

Rapid OS runs on the same machine and with the same permissions as your agent, so what it can prevent depends on the harness. In every harness the shortcuts tell the agent not to do these things; the table covers what is **enforced** when the agent ignores that.

| Harness | Approving a human gate from the agent | Passing the test gate with plumbing | Writing to `.rapid-os/` directly |
| :-- | :-- | :-- | :-- |
| **Claude Code** (with hooks) | **Refused**: `rapid approve` detects `CLAUDE_CODE_CHILD_SESSION=1`, a Claude Code ancestor process and the lack of a TTY (`RAPID1310`), and the `PreToolUse` hook denies the command. Best-effort, not attestation. | **Refused** (see below). | **Denied by the `PreToolUse` hook** in file tools and in shell commands. Shell analysis is best-effort: a command built at runtime can get past it. |
| **Codex** (with hooks) | **Refused by the `PreToolUse` hook**, once you trust it in `/hooks`. Without hooks, only the TTY check: Rapid OS does not recognize this harness's processes, so an agent with a real terminal or a pty wrapper can get past it. | **Refused** (see below). | **Denied by the `PreToolUse` hook** in `apply_patch` and in shell commands. Shell analysis is best-effort. Without hooks, not prevented. |
| **Cursor** (with hooks) | **Refused by the `beforeShellExecution` hook.** Without hooks, only the TTY check, with the same limit as Codex. | **Refused** (see below). | **Denied by the hooks** in `Write`, `Edit` and `Delete` and in shell commands. Shell analysis is best-effort. Without hooks, not prevented. |
| **VS Code** (with hooks, Copilot sessions) | **Refused by the `preToolUse` hook.** Without hooks, only the TTY check, with the same limit as Codex. | **Refused** (see below). | **Denied by the `preToolUse` hook** in the edit tools and in shell commands. Shell analysis is best-effort. Without hooks, not prevented. |
| **Antigravity** (with hooks) | **Refused by the `PreToolUse` hook.** Without hooks, only the TTY check, with the same limit as Codex. | **Refused** (see below). | **Denied by the `PreToolUse` hook** in `write_file`, `edit_file` and `run_command`. Shell analysis is best-effort. Without hooks, not prevented. |
| **OpenCode** | **Refused** when launched from OpenCode: `rapid approve` recognizes an `opencode` ancestor process and requires a TTY (`RAPID1310`). | **Refused** (see below). | **Denied by the Rapid OS plugin** (`.opencode/plugins/rapid-os.js`) in the edit tools and in shell commands. There is no stop hook. Without the plugin, not prevented. |
| **Pi** | **Refused** when launched from Pi: `rapid approve` recognizes a `pi` ancestor process (or Node running `pi-coding-agent`) and requires a TTY (`RAPID1310`). | **Refused** (see below). | **Denied by the Rapid OS extension** (`.pi/extensions/rapid-os.ts`), once you trust the project. Without it, not prevented. |

- **Plumbing, the same in all seven.** Test gates count only evidence produced by `rapid check` from a counted test summary or the exact `test_command`. `rapid evidence add` refuses the producers and review fields only Rapid OS writes (`RAPID1430`), and `rapid run gate` refuses human gates (`RAPID1431`).
- **Hooks.** `rapid setup finish` installs them for each chosen agent (or `rapid shortcuts install --hooks`). Codex runs them once you trust them in `/hooks`, and Pi once you trust the project. Without them, `.rapid-os/` is not protected, and `rapid doctor` warns when `rapid` is not on the `PATH` (`RAPID1339`).
- **What this does not cover.** Evidence is chained (`RAPID1452`) and approvals can be signed with the person's SSH key, required in `corporate` projects ([Signed approvals](https://alyconr.github.io/Rapid-OS/guides/signed-approvals)). A key without a passphrase can be used by an agent that runs as you, and test strength judges each test file, not each test ([Test strength](https://alyconr.github.io/Rapid-OS/guides/test-strength)). Your review is still what catches a looser assertion. The three layers of protection, and what each one does not cover: [The trust model](https://alyconr.github.io/Rapid-OS/concepts/trust-model) and [SECURITY.md](SECURITY.md).

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 📖 The problems it solves <a name="about-the-project"></a>

AI coding agents write code fast. In a real team, speed without proof turns into risk: the agent says "done", and nobody knows what was actually checked. Rapid OS is a local CLI that sits next to your agent. The agent still writes the code; Rapid OS gives it the project's decisions as context, sets the rules of each piece of work, runs the tests itself, records what happened, and asks a person before anything counts as finished.

| The problem | What Rapid OS does | What you see |
| :-- | :-- | :-- |
| **"Done" without proof** | Runs the `test_command` itself; each new test file must fail without the change and name an acceptance criterion; weakened existing tests block the run. | `RAPID1467`, `RAPID1441` |
| **The agent approves itself** | Human gates only from a person's terminal; hooks in seven harnesses; approvals signed with an SSH key. | `RAPID1310`, `RAPID1454` |
| **Records that can be rewritten** | Each evidence record is chained to the one before it; the verdict comes from deterministic rules, never an LLM. | `RAPID1452` |
| **Context amnesia** | Onboarding records the stack, test command and documents with their provenance; each run gets a budgeted context; each story starts in a clean session. | `RAPID1468` |
| **Scope and architecture drift** | One mode per kind of work, each with its gates; a bugfix reproduces the bug first; `gate.architecture` checks the imports. | `RAPID1438`, `RAPID1442` |
| **Prototypes and deploys** | Exploration sessions with a journal and a graduation step; deployment artifacts generated and verified, never deployed. | `RAPID1461`, `RAPID1447` |

Each problem in detail: [Why Rapid OS](https://alyconr.github.io/Rapid-OS/concepts/why-rapid-os).

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 🧩 How it works <a name="how-it-works"></a>

```mermaid
flowchart LR
    P([👤 You]) -->|"/rapid-feature add CSV export"| A[🤖 Your agent]
    A -->|"rapid start · check · finish"| R[⚡ Rapid OS CLI]
    R -->|"next action, context, rules"| A
    A -->|edits code| W[(📦 Working tree)]
    R -->|runs the test command| W
    R -->|spec, run, chained evidence, verdict| L[(🗂️ .rapid-os/ + Git)]
    A -. "stops: a person is needed" .-> P
    P -->|"rapid approve (your terminal, signed)"| R
    P -->|reviews and commits| W
```

1. **You ask** in your agent with a shortcut (`/rapid-feature`, `/rapid-bugfix`…).
2. **The agent drafts the spec** and starts a run: Rapid OS records the baseline, the contract (mode, tasks, gates) and the context for that spec.
3. **The agent implements**, and Rapid OS runs the tests itself with `rapid check`, records the evidence and checks that the tests prove the change.
4. **The agent stops when a person is needed.** You approve (or reject) in your own terminal.
5. **`/rapid-next` closes the run** with a verdict. You review the diff and commit. The next story starts in a clean session.

The state of every run lives in `.rapid-os/` and Git, not in the chat. More in [How Rapid OS works](https://alyconr.github.io/Rapid-OS/concepts/how-it-works), [Getting Started](https://alyconr.github.io/Rapid-OS/getting-started) and the [orchestration architecture](https://alyconr.github.io/Rapid-OS/architecture/orchestration).

<p align="right">(<a href="#readme-top">back to top</a>)</p>

### Review a change in Pi

Follow the [Pi lab](docs/tutorials/pi-lab.md) to reproduce a bug and inspect the evidence. Use [Comprehend](docs/guides/comprehend.md) to explain a commit, practice an interview or request a sequence diagram. The [upgrade guide](docs/installation/upgrade.md) covers existing installations.

## ✨ What's in 3.18 <a name="whats-in-3-18"></a> <a name="whats-in-3-17"></a> <a name="whats-in-3-16"></a> <a name="whats-in-3-15"></a> <a name="whats-in-3-14"></a> <a name="whats-in-3-13"></a> <a name="whats-in-3-12"></a> <a name="key-features"></a> <a name="rapid-os-v3-status"></a>

- **Design rules by level.** `rapid arch suggest --level basic|standard|strict` proposes rules that you activate in your terminal. They check imports, calls and methods in Python, TypeScript, JavaScript and Java. FastAPI projects can also verify Adapter, Decorator, Unit of Work, CQRS and Value Object.
- **[Executable design rules](docs/concepts/architecture.md)** for Python/FastAPI. Check layers, injected dependencies and named pytest cases before closing tasks. Verify changes independently against a trusted base with `rapid arch ci`.
- **[Pi dashboard](docs/integrations/pi.md)** with eight views, live status, usage by model, alerts and exploration history.
- **[Comprehend](docs/guides/comprehend.md)** for guided code reviews, mock interviews, diagrams and offline study materials across all seven agents.
- **Proof that the work is done:** a test gate only Rapid OS can satisfy, hardened test strength (Ruleset 7: per-case AC attribution, comment/early-return/tautology/assertionless-load checks, weakened tests blocked, selective per-file revert `[!]` warnings for uncovered production files, and `business_rules` in approval handover), a bugfix that reproduces the bug, no PASS without a change.
- **Human decisions stay human:** `rapid approve` only in your terminal, hooks in all seven harnesses, SSH-signed approvals, chained evidence and sealed journals.
- **Context that holds:** conversational onboarding (`/rapid-init`) with one stack per component, documents you confirm or leave as assumptions, options checked online before you decide, a context budget per run and a clean session per story.
- **Engineering modes:** `feature`, `bugfix`, `refactor`, `hardening` (in an isolated worktree), `research` and `deploy`, plus `explore` sessions for prototypes.
- **Architecture and security:** a modular-monolith rule per stack checked on every run, a security baseline based on OWASP ASVS 5.0.0 (MASVS 2.1.0 for mobile apps) and security workflows per language.
- **Desktop applications** with [Tauri, Electron or PySide6](docs/guides/desktop.md), [runnable examples](examples/desktop/README.md) and native packaging in CI.
- **Exploration testing** with [selective TDD](docs/tutorials/adaptive-tdd-lab.md) and a review of inherited tests at graduation.
- **Prototypes:** the `prototype` archetype, `rapid explore`, the `rapid note` journal, `DEMO.md` and `rapid prototype graduate` to `mvp`.
- **Shipping:** `/rapid-deploy` plans AWS, Azure, GCP, Cloudflare and PaaS targets, writes Terraform and CI/CD (GitHub Actions, GitLab, Jenkins, keyless), and verifies them. Mobile apps (Expo, Flutter, Android, iOS) get store releases behind approvals.
- **Any agent, two languages:** seven harnesses, `rapid mcp --ide all` and optional extras (ponytail, CodeGraph). English by default, Spanish with `rapid config language es`.

Every capability, with the release it arrived in and its diagnostic code: [What Rapid OS 3.18 does](https://alyconr.github.io/Rapid-OS/concepts/capabilities). The history is in the [CHANGELOG](CHANGELOG.md).

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 💻 Install <a name="install"></a> <a name="getting-started"></a> <a name="setup"></a> <a name="prerequisites"></a>

You need **Git**, **Python 3.10+** (3.10 to 3.13 are verified in CI; the governance core uses only the standard library) and a coding agent. **Node.js** is optional: only the remote skills (`rapid skill add`) and the CodeGraph extra use `npx`.

#### Stable Release (`v3.18.0`)

Use the installers pinned to that reproducible release:

- **Option A: Standard Python package installation (`pip` / `venv`) at tag `v3.18.0`**:
  ```bash
  git clone --branch v3.18.0 https://github.com/alyconr/Rapid-OS.git
  cd Rapid-OS
  python -m pip install .
  rapid --version
  ```
- **Option B: Linux, macOS or WSL (Stable `v3.18.0`)**:
  ```bash
  curl -sL https://raw.githubusercontent.com/alyconr/Rapid-OS/v3.18.0/install.sh | bash
  ```
- **Option C: Windows PowerShell (Stable `v3.18.0`)**:
  ```powershell
  irm https://raw.githubusercontent.com/alyconr/Rapid-OS/v3.18.0/install.ps1 | iex
  ```

Restart your terminal after installation to load the `rapid` command and verify with `rapid --version` (`Rapid OS 3.18.0`).

Rapid OS prints its messages in English. To get them in Spanish, run `rapid config language es` once (or set `RAPID_LANG=es`); see [Language](https://alyconr.github.io/Rapid-OS/cli#language).

If you choose agents for the shortcuts, the installers then offer, each with `[s/N]` and never by default, two third-party extras: the **ponytail** skill and the **CodeGraph** MCP (`rapid extras install`). See [Third-party extras](https://alyconr.github.io/Rapid-OS/guides/extras).

Per-platform guides and checks: [Installation](https://alyconr.github.io/Rapid-OS/installation).

#### Development (`latest development version` on `main`)

If you want to try in-development changes from the `main` branch (not pinned to a stable release):

```bash
git clone https://github.com/alyconr/Rapid-OS.git
cd Rapid-OS
git checkout main
python -m pip install -e .
```

### Update <a name="update"></a>

- **Windows PowerShell (Stable `v3.18.0`)**:
  ```powershell
  git -C "$HOME\.rapid-os" fetch --tags --force origin
  git -C "$HOME\.rapid-os" checkout --detach v3.18.0
  ```
  Or run the stable installer again:
  ```powershell
  irm https://raw.githubusercontent.com/alyconr/Rapid-OS/v3.18.0/install.ps1 | iex
  ```
- **Linux, macOS or WSL (Stable `v3.18.0`)**:
  ```bash
  git -C "$HOME/.rapid-os" fetch --tags --force origin
  git -C "$HOME/.rapid-os" checkout --detach v3.18.0
  ```
  Or run the stable installer again:
  ```bash
  curl -sL https://raw.githubusercontent.com/alyconr/Rapid-OS/v3.18.0/install.sh | bash
  ```
- **A development checkout of `main`:** `git checkout main`, `git pull --ff-only origin main`, then `rapid doctor`.

What to run in your projects after each upgrade: [Upgrade](https://alyconr.github.io/Rapid-OS/installation/upgrade).

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 🎓 Learn: adoption path and labs <a name="learn"></a> <a name="usage"></a>

| Step | Where | What you get |
| :-- | :-- | :-- |
| **Day 1** | [Getting Started](https://alyconr.github.io/Rapid-OS/getting-started), the [Feature lab](https://alyconr.github.io/Rapid-OS/tutorials/feature-lab) and the [Catch the Agent lab](https://alyconr.github.io/Rapid-OS/tutorials/catch-the-agent-lab) | Your first governed run, from `/rapid-init` to a `pass` verdict. Then you play a lazy agent and watch Rapid OS refuse hollow tests, weakened tests and self-approval. |
| **Your repository** | The [Existing Project lab](https://alyconr.github.io/Rapid-OS/tutorials/existing-project-lab), then [An existing project](https://alyconr.github.io/Rapid-OS/getting-started/existing-project) | Rapid OS set up without touching your business code, and a reported bug fixed with a test that reproduces it. |
| **Each mode** | [Hands-on labs](https://alyconr.github.io/Rapid-OS/tutorials) | Feature, bugfix, refactor, hardening and research, each on a dependency-free Python example with a reference solution. |
| **Your team** | [Adoption path](https://alyconr.github.io/Rapid-OS/getting-started/next-steps), [Signed approvals](https://alyconr.github.io/Rapid-OS/guides/signed-approvals), [CI/CD integration](https://alyconr.github.io/Rapid-OS/guides/ci-cd-integration) | Hooks for every agent, signed approvals, CI and the `corporate` archetype. |
| **Special tracks** | The [From Prototype to MVP lab](https://alyconr.github.io/Rapid-OS/tutorials/prototype-lab), the [Prepare a Deployment lab](https://alyconr.github.io/Rapid-OS/tutorials/deploy-lab), [Mobile apps](https://alyconr.github.io/Rapid-OS/guides/mobile) | Explore and graduate; prepare deployments and store releases without Rapid OS deploying anything. |

The example projects are in [`examples/`](examples/README.md).

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## ⌨️ Commands <a name="cli-reference"></a>

### Main flow: porcelain verbs

These are the commands the shortcuts run. You only need `rapid approve`, in your own terminal.

| Command | What it does |
| :-- | :-- |
| `rapid start <mode>` | Starts or resumes a governed run (`feature`, `bugfix`, `refactor`, `hardening`, `research`, `deploy`) and records the baseline. |
| `rapid next` | The next deterministic action of the active run, with the exact command to run. Read-only. |
| `rapid check -- <command>` | Runs a command and records the evidence; `rapid check --gate gate.tests` runs the project's `test_command`. |
| `rapid task start\|done\|skip` | Moves the tasks of the run. |
| `rapid attach <path> --label <label>` | Attaches a file as evidence (research mode). |
| `rapid finish` | Closes the run and prints the verdict. |
| `rapid approve [gate]` | Human approval (`--reject`, `--waive`). Only a person in their terminal (`RAPID1310`). |
| `rapid status` | Tasks, gates and the last verdict. Read-only. |
| `rapid abort` | Cancels the active run. |
| `rapid shortcuts install\|list\|remove` | Generates the `/rapid-<mode>` shortcuts of each harness (`--global`, `--hooks`). |
| `rapid hook stop\|pre-tool` | The entry points of the hooks; installed for you, not typed by hand. |

### v3 commands and utilities (Advanced mode)

For CI, debugging and auditing: `rapid scan`, `rapid spec`, `rapid context`, `rapid policy`, `rapid run`, `rapid harness`, `rapid evidence`, `rapid eval`, `rapid validate` and `rapid doctor`. Onboarding and project setup: `rapid init`, `rapid setup`, `rapid arch`, `rapid signing`, `rapid mcp`, `rapid extras`, `rapid config`. Prototypes: `rapid explore`, `rapid note`, `rapid prototype`. Deployment: `rapid deploy`. Every command, flag and exit code is in the [CLI reference](https://alyconr.github.io/Rapid-OS/cli).

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 📚 Documentation map <a name="documentation-map"></a>

The documentation portal is **[alyconr.github.io/Rapid-OS](https://alyconr.github.io/Rapid-OS/)**, in English and [Spanish](https://alyconr.github.io/Rapid-OS/es/).

- **Start here:** [Why Rapid OS](https://alyconr.github.io/Rapid-OS/concepts/why-rapid-os) · [What 3.18 does](https://alyconr.github.io/Rapid-OS/concepts/capabilities) · [How it works](https://alyconr.github.io/Rapid-OS/concepts/how-it-works) · [The trust model](https://alyconr.github.io/Rapid-OS/concepts/trust-model) · [Use cases](https://alyconr.github.io/Rapid-OS/guides/use-cases)
- **Install and get started:** [Installation](https://alyconr.github.io/Rapid-OS/installation) · [Getting Started](https://alyconr.github.io/Rapid-OS/getting-started) · [When the agent stops](https://alyconr.github.io/Rapid-OS/getting-started/when-the-agent-stops)
- **Work with your agent:** [Shortcuts](https://alyconr.github.io/Rapid-OS/guides/shortcuts) · [Engineering modes](https://alyconr.github.io/Rapid-OS/guides/modes) · [Integrations](https://alyconr.github.io/Rapid-OS/integrations) · [Extras](https://alyconr.github.io/Rapid-OS/guides/extras)
- **Concepts:** [What is Rapid OS](https://alyconr.github.io/Rapid-OS/concepts/what-is-rapid-os) · [Project documents](https://alyconr.github.io/Rapid-OS/concepts/project-docs) · [Stacks](https://alyconr.github.io/Rapid-OS/concepts/stacks) · [Reference architecture](https://alyconr.github.io/Rapid-OS/concepts/architecture) · [Security baseline](https://alyconr.github.io/Rapid-OS/concepts/security-baseline) · [Product boundaries](https://alyconr.github.io/Rapid-OS/concepts/product-boundaries)
- **Reference:** [CLI](https://alyconr.github.io/Rapid-OS/cli) · [RAPIDxxx diagnostics](https://alyconr.github.io/Rapid-OS/troubleshooting/diagnostics) · [v3 governance loop](https://alyconr.github.io/Rapid-OS/governance-loop) · [Cookbooks](https://alyconr.github.io/Rapid-OS/cookbooks/policies-and-contracts) · [Orchestration architecture](https://alyconr.github.io/Rapid-OS/architecture/orchestration) · [v3 architecture](https://alyconr.github.io/Rapid-OS/architecture/rapid-os-v3)
- **Releases:** [Release v3.18.0](https://alyconr.github.io/Rapid-OS/release-v3.18.0) · [CHANGELOG](CHANGELOG.md)

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 🚧 What Rapid OS does not do <a name="limits"></a> <a name="deployment"></a>

**Rapid OS DOES NOT:**

- launch coding agents or call LLM APIs, or use an LLM as a judge;
- approve human gates: Rapid OS never approves human gates, a person runs `rapid approve` in their own terminal;
- create git worktrees except with `rapid start --worktree`;
- make commits on its own: you review and commit (only `rapid finish --merge`, after your yes, commits a worktree run on its `rapid/<run>` branch and merges it);
- deploy: `/rapid-deploy` generates and verifies artifacts, and you or your pipeline deploy.

**Rapid OS RUNS, only through the porcelain:** the `test_command` from `.rapid-os/config.json`, or the argv you give to `rapid check`, the git commands that record a run's changes, and `git worktree add` for `rapid start --worktree`. The plumbing commands (`rapid spec`, `rapid run`, `rapid evidence`, `rapid eval`…) run nothing.

A `pass` verdict means the contract and the recorded evidence were satisfied, not that the software has no defects.

The full list: [Product Limits and Boundaries](https://alyconr.github.io/Rapid-OS/concepts/product-boundaries).

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 🤝 Start Contributing <a name="start-contributing"></a> <a name="contributing"></a> <a name="run-tests"></a>

You can help by describing where you got stuck, contributing an example or reviewing a proposal.

| I want to… | Start here |
| --- | --- |
| Try Rapid OS | Follow the [Feature lab](docs/tutorials/feature-lab.md) in a disposable repository. |
| Report my first blocker | Try the [booking pilot](benchmarks/booking-idempotency/README.md). Share the first difficult step in [Discussions](https://github.com/alyconr/Rapid-OS/discussions) or [report a reproducible bug](https://github.com/alyconr/Rapid-OS/issues/new?template=bug_report.yml). Remove private details. |
| Pick a first issue | Browse [good first issues](https://github.com/alyconr/Rapid-OS/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22good%20first%20issue%22) or [help wanted](https://github.com/alyconr/Rapid-OS/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22help%20wanted%22). Comment with your plan before starting. |
| Help validate a proposal | Read the [roadmap](ROADMAP.md) and [drafts](.github/distribution/README.md). If a task has no open issue yet, share an example in Discussions. |
| Become a maintainer | See the [maintenance areas and nomination process](MAINTAINERS.md) and [how decisions are made](GOVERNANCE.md). |

Follow [CONTRIBUTING.md](CONTRIBUTING.md) for setup and checks. Use `python scripts/test.py` for quick feedback and `python scripts/test.py --all` or `python -m unittest discover` for the full suite before a PR.

Read the [Code of Conduct](CODE_OF_CONDUCT.md) and the [RFC process](rfcs/README.md). Report vulnerabilities privately through [SECURITY.md](SECURITY.md).

If Rapid OS has saved you time or headaches with AI, give the repository a star ⭐️. <a name="show-your-support"></a>

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 👥 Authors <a name="authors"></a>

- **Alyconr** - [GitHub](https://github.com/alyconr)
- **Aly Contreras** - [LinkedIn](https://www.linkedin.com/in/jeysson-aly-contreras/)

Inspired by the need for Spec-Driven Development (SDD). <a name="acknowledgements"></a>

## ❓ FAQ <a name="faq"></a>

**Does Rapid OS upload my code to the cloud?**
No. Rapid OS is a local CLI. What it records stays in your repository under `.rapid-os/`. Some optional features use the network: the remote skills, the extras and the online checks your agent makes during onboarding.

**Does it work with existing projects?**
Yes. `rapid scan` reads the repository without changing it, and `/rapid-init` proposes the stack and test command from what it finds. See [An existing project](https://alyconr.github.io/Rapid-OS/getting-started/existing-project).

**Do I have to learn all the commands?**
No. You type the shortcuts in your agent and run `rapid approve` in your terminal when the agent asks. The rest of the CLI is there for CI, debugging and auditing.

**What happens if I run `rapid init` again?**
Rapid OS keeps backups (`.bak`, `.rapid-os/backups/`) before it overwrites a file it generated.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 📃 License <a name="license"></a>

Distributed under the MIT license. See `LICENSE` for more information.

Third-party code bundled with Rapid OS: the ponytail skills in `templates/extras/ponytail/` (MIT, Copyright (c) 2026 DietrichGebert; license in `templates/extras/ponytail/LICENSE.md`, upstream commit in `UPSTREAM.json`). CodeGraph is not bundled: `rapid extras install codegraph` installs it from npm (MIT, [colbymchenry/codegraph](https://github.com/colbymchenry/codegraph)).

<p align="right">(<a href="#readme-top">back to top</a>)</p>
