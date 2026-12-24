# Rapid OS CLI Reference

Rapid OS provides a deterministic, standard-library-only command-line interface (`rapid` or `python rapid.py`) for project intelligence, task-aware context compilation, spec authoring, execution policy & runs, harness capability resolution, immutable run evidence ingestion, and deterministic behavioral evaluations.

All commands operate on the **current working directory** as the target project root.

## Global Options

- `--version`: Print `Rapid OS 3.18.0` and exit (`0`).
- `-h`, `--help`: Show command help and exit (`0`).

```bash
rapid --version
rapid --help
```

### Language

Rapid OS prints its messages in English by default. To get them in Spanish, store the language once with `rapid config language es` (see [`rapid config`](#rapid-config)). The language in effect comes from, first match wins:

1. the `RAPID_LANG` environment variable (`en` or `es`; `es_ES.UTF-8` and the like count as `es`);
2. `"language"` in the project's `.rapid-os/config.json` (`rapid config language es --project`, for everyone in the project);
3. `"language"` in your user configuration (`rapid config language es`: `~/.config/rapid-os/config.json`, or `%APPDATA%\rapid-os\config.json` on Windows; `RAPID_CONFIG_HOME` changes the folder);
4. English.

An unknown value is ignored. The language changes the messages, the errors, the interactive questions and the notes of the `--json` output meant for a person or an agent; it does not change JSON keys, error codes, commands or file names, nor the `--help` text, which is in English. What Rapid OS writes under `.rapid-os/` does not depend on the language.

The questions of the commands a person answers in their terminal (`rapid approve`, `rapid finish --merge`, `--accept-test-command`, `--accept-weak-tests`, `--accept-reproduction`) ask `[y/N]` in English and `[s/N]` in Spanish, and accept `y`, `yes`, `s`, `si` or `sí` in either. The instructions and the spec template that `rapid next --json` gives the agent for each mode (`templates/modes/`) also follow the language, and so do the deployment recommendation (the profiles and the free tiers of `templates/deploy/`), the guides printed by `rapid deploy --target`, and the checks of `rapid deploy verify`; in its `--json` output each check keeps its English name (`no <<…>> placeholders`, `actions pinned by SHA`...). The `/rapid-*` shortcuts are installed in the language in effect and keep it until you install them again (`rapid doctor` warns with `RAPID1344`; see [the shortcuts guide](guides/shortcuts.md#language)). The files Rapid OS renders for people from the journal and the explorations (`JOURNAL.md`, `DEMO.md`, `GRADUATION.md`) are in English whatever the language.

So are the files Rapid OS writes into the project: the standards (`security.md`, `architecture.md`, `tech-stack.md` and its `## Verification` section), the comments of `compose.yaml` and `.env.example`, the security workflows `rapid-security-<language>.yml` and the deployment artifacts of `rapid deploy scaffold`. The questions of the onboarding documents follow the language; the section titles they propose are in English, and the Spanish ones are still accepted. A project initialized with an earlier version keeps its Spanish files and Rapid OS still reads them as its own; `rapid doctor` reports them as written by an earlier version, and `rapid setup set archetype <id> --refresh` and `rapid setup ci --regenerate` write the English ones (with a backup).

---

## Global Contracts

### JSON Output Contract (`--json`)
For every command supporting `--json`:
- `stdout` emits **exactly one** valid UTF-8 JSON document (no banners, emojis, or decorative text).
- `stderr` receives any human-readable error or diagnostic messages when a command fails.
- Process exit code reflects the command outcome (`0` on success, non-zero on error or gate failure).

### Exit Code Matrix

| Scenario | Exit Code |
| :--- | :--- |
| Successful informational or state-writing command | `0` |
| `rapid validate` / `rapid doctor` with warnings only (without `--strict`) | `0` |
| `rapid validate --strict` when any warning or error is present | `1` |
| `rapid harness resolve` without `--require-compatible` (`compatible`, `incompatible`, or `unresolved`) | `0` |
| `rapid harness resolve --require-compatible` when status is `incompatible` or `unresolved` (`RAPID1110`) | `1` |
| `rapid eval run` without `--require-pass` (`pass`, `pass_with_waivers`, `unverified`, or `fail`) | `0` |
| `rapid eval run --require-pass` when verdict is `unverified` (`RAPID1225`) or `fail` (`RAPID1226`) | `1` |
| Domain validation error (`RAPIDxxx`) or missing required resource | `1` |
| Invalid CLI flag / argument (`argparse` usage error) | `2` |

---

## Core Project & Legacy Workflow Commands

### `rapid init`
Initialize `.rapid-os/` standards, `.rapid-os/config.json`, and AI harness rule files (`.cursorrules`, `CLAUDE.md`, `.agent/rules/constitution.md`, `INSTRUCTIONS.md`, `AGENTS.md`). Writes project configuration and context files with `.bak` backup protection.

```bash
rapid init
rapid init --stack nextjs
rapid init --archetype corporate
rapid init --archetype mvp
rapid init --no-scan
```

Options:
- `--stack <name>`: Select the stack directly (`templates/stacks/<component>/<name>.md`; `generic` and `docs-modern` live in `templates/stacks/`). A stack that covers several components fills all of them; a stack id of before the component catalog (`python-api`, `python-ai`, `nodejs-ai`, `web-modern`, `frontend-creative`) is accepted and maps to the stack that replaced it. `init` takes one stack: a component of the topology that it does not cover is chosen afterwards with `rapid setup next`.
- `--archetype {prototype,mvp,corporate}`: Select archetype directly without interactive prompt. The interactive prompt offers `prototype` as option 3.
- `--topology <id>`: Select topology template directly (`templates/topologies/<id>.md`). With `--yes` and no `--topology`, the topology is chosen to match the stack (`doc-site` only with `docs-modern`; `fullstack-separated` for the backend stacks and the frameworks that cover both components; `front-end-only` for the frontend stacks).
- `rapid init` also creates `.rapid-os/standards/security.md` (from the `corporate` archetype or, if there is none, a minimal template) when it does not exist; `rapid start hardening` requires it.
- `--agents <lista>`: Comma-separated list of agent IDs or numbers (e.g. `cursor,claude`).
- `-y`, `--yes`: Non-interactive mode accepting defaults. It asks nothing about the project documents: they stay `pending` (not skipped), and `init` ends with `Complete the documentation with /rapid-init or rapid setup next`. With `--yes --no-scan`, no `test_command` is suggested, so pass `--test-command`.
- `--business-file <ruta>`: Import that file as `docs/BUSINESS_RULES.md`, provided by a person (`source: provided`, `status: confirmed`) and stored as is, without checking sections or size. A path that is empty, a directory or unreadable is `RAPID1413` (exit 1, nothing written). The other documents follow the usual rules (asked, or `pending` with `--yes`).
- `--skip-docs`: Mark the four project documents (`brief`, `business`, `data-model`, `architecture`) as `skipped` without asking. Combined with `--business-file`, the business document is still imported.
- `--test-command <cmd>`: Explicit test command string to store in `.rapid-os/config.json`.
- `--no-scan`: Skip automatic project intelligence scan suggestions during initialization.
- `--shortcuts`: Install the `/rapid-<mode>` shortcuts for the selected agents at the end of `init` without asking (see `rapid shortcuts`). Without it, `init` only offers them on an interactive terminal. It does not install hooks.
- `--hooks`: Also install the Rapid OS hooks (see `rapid hook` and `rapid shortcuts install --hooks`) of the selected agents. Independent of `--shortcuts`.

`init` shares the state and the writes of `rapid setup`: it builds the same `.rapid-os/setup.json`, copies the same standards and saves the same config. The interactive terminal offers, for each of the four documents (`docs/PRODUCT_BRIEF.md`, `docs/BUSINESS_RULES.md`, `docs/DATA_MODEL.md`, `docs/ARCHITECTURE.md`): 1) import a file (`.md`, `.txt`; an empty path or a directory asks again, `0` goes back), 2) write it there (it ends with two empty lines or EOF), 3) leave it for your agent (`/rapid-init`, the default) or 4) skip it. A document that is already resolved (`provided`, `drafted` or `skipped`) is kept when `init` runs again. `init` no longer offers the `TODO` scaffold of `docs/` (`SPECS.md` and the other templates) nor saves business templates; it does not write `.rapid-os/standards/business.md` any more (an existing one keeps working, see `rapid setup doc business --from-legacy`).
- When documents are left `pending`, `init` ends suggesting `/rapid-init` (`$rapid-init` in Codex) or `rapid setup next`; `rapid shortcuts install --only rapid-init` creates the shortcut.
- When `init` installs shortcuts or hooks and `rapid` is not on the `PATH`, it prints the warning `RAPID1414` and still exits 0: the shortcuts and the hooks run `rapid` from the agent's shell. `rapid doctor` reports the same.

### `rapid guide`
Display the Rapid OS v3 8-step governance workflow and command reference (`Read-only` vs `Writes`). Read-only.

```bash
rapid guide
```

### `rapid scan`
Scan the repository and emit normalized `ProjectFact` records (`ProjectModel`, `schema_version = 1`). Read-only unless `--write` is passed.

```bash
rapid scan
rapid scan --verbose
rapid scan --json
rapid scan --write
rapid scan --json --write
```

Options:
- `--verbose`: Show per-fact `Evidence` provenance (`path`, `reason`, `source_type`).
- `--json`: Emit pure `ProjectModel` JSON to `stdout`.
- `--write`: Persist `.rapid-os/project.json` snapshot (`schema_version = 1`) with backup protection.

### `rapid validate`
Validate templates, `.rapid-os/` configuration, standards, project intelligence snapshot (`RAPID600–RAPID604`), context compilation (`RAPID700–RAPID705`), spec registry (`RAPID800–RAPID809`), execution policy & run registry (`RAPID1000–RAPID1014`), harness capability registry & lock (`RAPID1100–RAPID1112`), evidence registry (`RAPID1200–RAPID1211`, and `RAPID1452` for a broken chain), and behavioral evaluation registry (`RAPID1220–RAPID1229`). Read-only.

```bash
rapid validate
rapid validate --strict
rapid validate --json
rapid validate --strict --json
```

### `rapid doctor`
Inspect local Rapid OS installation paths, bundled/repo template availability, optional `node`/`npx` availability, and current project health. Read-only.

```bash
rapid doctor
rapid doctor --json
```

`validate` reports a missing section of a document confirmed with an earlier set of required sections as `RAPID1403` at INFO level, with the hint `rapid setup doc <id> --reopen`, so `--strict` does not fail after an update. `setup.json` stores that set as `confirmed_bank` at each confirmation; a document without it counts as earlier.

`doctor` warns with `RAPID1321` only about the agents chosen in the project (`tools` in `.rapid-os/config.json`, the ones setup generates shortcuts for): a project with only `codex` gets no warning, one with `cursor` and `codex` does (Cursor reads both folders), and without a configured project there is nothing to warn about.

`doctor` also warns with `RAPID1421` when `standards/security.md` exists and does not mention OWASP ASVS (the project was initialized before the security baseline), with the hint `rapid setup set archetype <current> --refresh`.

`doctor` also reports `RAPID1443` for each `.github/workflows/rapid-security-<language>.yml` that differs from what the current version writes for the project's stacks and topology: a warning when an earlier version wrote it and nobody edited it, info when the person edited it. The hint is `rapid setup ci --regenerate`; see [the security baseline](concepts/security-baseline.md#bringing-the-workflows-of-an-existing-project-up-to-date).

`doctor` also reports `RAPID1444` for `.rapid-os/standards/security.md` and `coding-rules.md` when they differ from what the current version writes for the project's archetype and stacks (H-79): a warning when an earlier version wrote them and nobody edited them, or when they carry no Rapid OS stamp (projects onboarded before 3.2.0rc5); info when the person edited a stamped one. The hint is `rapid setup standards --regenerate`; see [the security baseline](concepts/security-baseline.md#bringing-the-standards-of-an-existing-project-up-to-date).

`rapid setup finish` and `rapid init` write `.rapid-os/** -text` to `.gitattributes`, in a managed block between `RAPID-OS:BEGIN` and `RAPID-OS:END`, so that git does not change the bytes of the evidence. `doctor` warns with `RAPID1436` when the project is in git without that rule; see [Windows: line endings](installation/windows.md#line-endings-in-git).

When the folder is a git repository that Git refuses for the person's own terminal ("dubious ownership") but accepts for Rapid OS, `doctor` adds the optional `person_actions` list (see `rapid setup`): `[{"id": "git-safe-directory", "why": ..., "command": ...}]` in `--json`; otherwise, it prints `To use Git yourself in this folder, run this in your terminal: <command>` plus the reason. Nothing is added for a repository the person owns.

### `rapid config`
Show or store the language of the output (see [Language](#language)).

```bash
rapid config language              # the language in effect and where it comes from
rapid config language es           # store it in your user configuration
rapid config language en --project # store it in .rapid-os/config.json, for everyone in the project
rapid config language --json
```

- `rapid config language [en|es]`: without a value, prints the language in effect and its source (`env`, `project`, `user` or `default`). With one, stores it; it says so when `RAPID_LANG` or the project's setting still takes precedence. An unsupported value fails with `RAPID1413` and writes nothing.
- `--project`: stores the language in the project's `.rapid-os/config.json` and keeps the rest of the file. It needs a value and a Rapid OS project (`RAPID1413` otherwise).
- `--json`: `{"schema_version": 1, "language", "source", "user_config", "project_config"}`.

`rapid doctor` shows the language in effect (`RAPID910`).

### `rapid inspect-context`
Assemble and preview the legacy v2 composed project context without writing agent files. Read-only.

```bash
rapid inspect-context
rapid inspect-context --summary
rapid inspect-context --json
```

### `rapid scope`
Interactive Spec-Driven Development wizard that generates root `SPECS.md`, `TASKS.md`, and `ACCEPTANCE.md` (with optional registration in `.rapid-os/specs/`). Writes files.

```bash
rapid scope
rapid scope --register
rapid scope --register --spec-id checkout-flow --status ready
```

### `rapid skill`
Manage agent skills from local templates or remote packages (`npx skills add`).

```bash
rapid skill
rapid skill list
rapid skill install <template-name>
rapid skill add <package-ref>
```

### `rapid mcp`
Generate Model Context Protocol (MCP) server configuration for supported editors (`cursor`, `claude`, `vscode`, `antigravity`, `codex`, `opencode`, `pi`) at `project` or `global` scope. Writes files. An existing JSON file is merged server by server: the servers Rapid OS generates replace the ones with the same id, and the rest of the file stays (a `codegraph` entry, your own servers, other keys). A server Rapid OS generated before and no longer generates is not removed. A file that is not a JSON object, or whose server list is not an object, is not touched: the command reports it. The previous file is kept as `.bak`. For `codex`, Rapid OS writes only its managed block in `config.toml`. For `opencode` it writes `opencode.json` (or `~/.config/opencode/opencode.json`) with the servers under `mcp.servers`; when only an `opencode.jsonc` exists it does not rewrite it (its comments would be lost): it reports it with `RAPID1413`, prints the block to paste and writes nothing. For `pi` it writes `.pi/mcp.json` (or `~/.pi/agent/mcp.json`) under `mcpServers`; Pi reads the project file once you trust the project.

`--ide` takes one editor, a comma-separated list (`--ide claude,cursor`) or `all`: the project's agents in `tools` of `.rapid-os/config.json` that take MCP servers. With several editors nothing is asked: each one takes `--scope`, or without it its project file (Antigravity, its global one). An editor that cannot be written (a scope it does not have, a file it cannot merge) is reported with its name and the others are written all the same; the command then exits 1. An unknown editor, or `all` in a project without agents that take MCP servers, is `RAPID1413` and writes nothing.

The file each editor gets:

| `--ide` | `--scope project` | `--scope global` | Key |
| :-- | :-- | :-- | :-- |
| `codex` | `.codex/config.toml` | `~/.codex/config.toml` | `mcp_servers` blocks |
| `claude` | `.mcp.json` | `~/.claude.json` | `mcpServers` |
| `cursor` | `.cursor/mcp.json` | `~/.cursor/mcp.json` | `mcpServers` |
| `vscode` | `.vscode/mcp.json` | — | `servers` |
| `antigravity` | — | `~/.gemini/config/mcp_config.json` | `mcpServers` |
| `opencode` | `opencode.json` | `~/.config/opencode/opencode.json` | `mcp.servers` |
| `pi` | `.pi/mcp.json` | `~/.pi/agent/mcp.json` | `mcpServers` |

The servers: `filesystem` always; `postgres`, `supabase` or `firebase` when `.rapid-os/standards/topology.md` names them; `context7` and `firecrawl` when they are in `tools`, chosen with `rapid setup set research-tools`. Credentials stay as placeholders (`YOUR_API_KEY_HERE`, `[PASSWORD]`) that you fill in by hand: each one is reported (`MCP009`, `MCP010`, `MCP011`).

```bash
rapid mcp
rapid mcp --ide all
rapid mcp --ide claude,cursor,codex
rapid mcp --ide claude --scope project
rapid mcp --ide codex --scope project
rapid mcp --ide cursor --scope project
rapid mcp --ide vscode --scope project
rapid mcp --ide antigravity --scope global
rapid mcp --ide opencode --scope project
rapid mcp --ide pi --scope project
```

### `rapid vision`
Copy a UI reference image into `references/`, record its description in `references/VISION_CONTEXT.md`, and regenerate active agent context files. Writes files.

```bash
rapid vision
rapid vision path/to/mockup.png
```

### `rapid deploy`
Rapid OS generates and verifies deployment artifacts; it never deploys.

`rapid deploy <target>` (or `--target <target>`) prints the deployment template of a platform (`aws`, `azure`, `gcp`, `vercel`, `cloudflare`, `netlify`, `firebase-hosting`, `render`, `railway` or `dokploy`, from `templates/deploy/<target>.md`) and the command that reopens the project document, `rapid setup doc deployment --reopen`. Read-only: the project document is `docs/DEPLOYMENT.md`, the optional last document of the onboarding. An unknown platform is `RAPID1413`. See the [deployment guide](guides/deployment.md).

The words `recommend`, `scaffold` and `verify` are subcommands of the [deploy mode](guides/modes/deploy.md):

- `rapid deploy recommend [--profile prototype|mvp|corporate] [--needs <list>] [--json]`: read-only. Ranks 2-3 deployment options for the repository from the profile (default: from the setup archetype), the setup stacks and services, the scanner facts (existing `vercel.json`, `wrangler.toml`, `Jenkinsfile`, `.gitlab-ci.yml`, `*.tf`…) and `templates/deploy/profiles.json`. `--needs` takes the code's needs, comma-separated (`long-running`, `websockets`, `local-files`, `native-modules`), and excludes the platforms that cannot meet them. With `prototype`, each option says whether it fits entirely on free tiers (`free_tier`, from `templates/deploy/free-tiers.json`, with each entry's source and the date it was checked). The JSON also carries `codegraph` (`cli`, `indexed`, `in_project_rules`). An unknown profile or need is `RAPID1449`.
- `rapid deploy scaffold [--json]`: writes the files of the active deploy run's `deploy_plan` into its workspace (the worktree, or the project): `infra/terraform/*.tf` and one `<environment>.tfvars` per environment, the pipeline (`.github/workflows/rapid-deploy.yml`, `.gitlab-ci.yml` or `Jenkinsfile`, for `aws`, `azure`, `gcp` and `cloudflare`), the `Dockerfile` and `wrangler.toml`. It never overwrites: an existing file gets `<file>.new` beside it, and a `Dockerfile` or `wrangler.*` the project has is reused. Without an active run with a `deploy_plan` it is `RAPID1447`.
- `rapid deploy verify [--json]`: checks those files (all present, no `.new` pending, no `<<PLACEHOLDER>>` outside comments, no secret literal, Dockerfile with a non-root `USER` and a `HEALTHCHECK`, workflow actions pinned by SHA, manual approval before `production`, valid TOML) and, when they are on `PATH`, runs `terraform fmt -check`, `terraform init -backend=false`, `terraform validate`, `docker build`, `actionlint` and `npx wrangler deploy --dry-run`. A missing tool is `SKIPPED` with a `RAPID1448` warning, and so is `docker build` when the daemon does not answer or runs Windows containers; any `FAIL` exits 1 with `RAPID1446`. It never runs `terraform plan` or `apply`: it prints the plan command for the person. `gate.deploy-verification` counts only `rapid check --gate gate.deploy-verification -- rapid deploy verify`.

```bash
rapid deploy --target railway
rapid deploy recommend --profile prototype --json
rapid deploy scaffold
rapid check --gate gate.deploy-verification -- rapid deploy verify
```

### `rapid refine` & `rapid prompt`
Generate structured prompts for refining rule files (`rapid refine <file>`) or assembling a quick context prompt (`rapid prompt`, legacy alias). Read-only output to terminal.

```bash
rapid refine .rapid-os/standards/business.md
rapid prompt
```

---

## Context Compiler (`rapid context`)

Compile task-relevant, budgeted context (`CompiledContext`, `schema_version = 1`) in read-only mode. Both `rapid context` and `rapid context compile` are supported.

```bash
rapid context
rapid context compile --mode feature --harness codex --objective "Implement billing webhook"
rapid context --spec billing-webhook --harness my-company-agent
rapid context --mode hardening --manifest
rapid context --mode general --json
```

Options:
- `[compile]`: Optional positional action alias.
- `--mode {feature,bugfix,refactor,hardening,research,general}`
- `--harness <harness-id>`: Any valid harness ID (`^[a-z0-9][a-z0-9-]{0,62}$`, e.g. `codex`, `claude`, `cursor`, `vscode`, `antigravity`, `opencode`, `pi`, or custom IDs).
- `--objective <text>`
- `--spec <spec-id>` / `--spec-revision <n>`: Load a `ready` spec from `.rapid-os/specs/<spec-id>/` (suppresses root `SPECS.md`/`TASKS.md`/`ACCEPTANCE.md`).
- `--path <relative-path>` (repeatable)
- `--tag <tag>` (repeatable)
- `--constraint <constraint>` (repeatable)
- `--max-chars <n>`: a fixed budget. Without it, `--spec` gets the budget of a run: what the essential sources take (constraints, spec, acceptance criteria, tasks, tech stack, security rules) times 1.2, between 2,000 and 400,000 characters; the manifest records `essential_chars` and `budget_margin`. Otherwise, 24,000.
- `--manifest`: Render human-readable selection/skip/conflict manifest.
- `--json`: Emit pure `CompiledContext` JSON (`schema_version = 1`) on `stdout`.

---

## Spec Registry (`rapid spec`)

Manage immutable, multi-spec revisions in `.rapid-os/specs/<spec-id>/`.

- **Read-only subcommands**: `list`, `show`
- **State-writing subcommands**: `create`, `revise`, `status`, `export-legacy`

```bash
rapid spec create --title "Checkout Flow" --mode feature --objective "Enable Stripe checkout" --scope "API" --acceptance "Webhook verified" --task "Add endpoint" --status ready [--json]
rapid spec list [--status {draft,ready,archived}] [--json]
rapid spec show <spec-id> [--revision <n>] [--json]
rapid spec revise <spec-id> --task "Add idempotency key" [--json]
rapid spec status <spec-id> {draft,ready,archived} [--json]
rapid spec export-legacy <spec-id> [--revision <n>]
```

Authoring flags of `create` and `revise` (list fields can be repeated): `--title`, `--mode`, `--objective` (`--business-objective`), `--problem` (`--problem-statement`), `--scope`, `--out-of-scope`, `--actor` (`--actors-users`), `--main-flow` (`--flow`), `--edge-case`, `--business-rule` (`--rule`), `--technical-constraint` (`--constraint`), `--affected-path`, `--data-impact`, `--acceptance` (`--acceptance-criteria`), `--testing` (`--testing-strategy`), `--task` (`--implementation-task`) and `--tag` and `--finding-json '<JSON object>'` (repeat for hardening findings) and `--root-cause-json '<JSON object>'` (the `root_cause` of a bugfix spec) and `--deploy-plan-json '<JSON object>'` (the `deploy_plan` of a deploy spec). `create` also takes `--id`, `--status` and `--export-legacy`.

For a feature, pass `--design-rule-json` once per JSON rule to `rapid spec create` or `rapid spec revise`. Use `rapid arch rules` to see examples.

---

## Execution Policy & Run Registry (`rapid policy` & `rapid run`)

Evaluate execution contracts (`ExecutionContract`, `schema_version = 1`) and track append-only run states in `.rapid-os/runs/<run-id>/`.

### `rapid policy`
- `rapid policy show [--json]`: Display active execution policy (`default` or `.rapid-os/policy.json`). Read-only.
- `rapid policy init [--json]`: Write default `.rapid-os/policy.json` (fails with `RAPID1005` if it already exists). Writes files.

### `rapid run`
- **Read-only subcommands**: `list`, `show`
- **State-writing subcommands**: `create`, `status`, `task`, `gate`

```bash
rapid run create --spec <spec-id> [--spec-revision <n>] [--id <run-id>] [--harness <harness-id>] [--classification {spike,bounded,architectural}] [--risk {low,medium,high,critical}] [--json]
rapid run list [--status {prepared,active,blocked,finished,failed,cancelled}] [--json]
rapid run show <run-id> [--state-revision <n>] [--json]
rapid run status <run-id> {active,blocked,finished,failed,cancelled} [--reason "..."] [--json]
rapid run task <run-id> <task-id> {in_progress,done,blocked,skipped} [--reason "..."] [--json]
rapid run gate <run-id> <gate-id> {acknowledged,waived,acknowledge,waive} [--reason "..."] [--json]
```

`rapid run gate` only moves machine gates. A human gate (`peer_review`, `security_review`, `migration_review`, `manual_approval`, `final_verification`) is refused with `RAPID1431`: a person approves it with `rapid approve <gate>` in their own terminal. Acknowledging a test gate here without a check from `rapid check` leaves its assertion `unverified` (ruleset 3).

> **CLI Flag Conventions (`run_id` vs `--run`)**: Within `rapid run`, `<run-id>` is a positional argument (`rapid run show <run-id>`) because `Run` is the primary resource of that command group. In cross-domain commands that evaluate or attach records to a run (`rapid harness resolve --run <run-id>`, `rapid evidence ... --run <run-id>`, `rapid eval ... --run <run-id>`), `--run <run-id>` is passed as a named flag.

---

## Harness Capability Registry (`rapid harness`)

Inspect declarative harness capability profiles (`HarnessProfile`, `schema_version = 1`), initialize project profile overrides in `.rapid-os/harnesses/<id>.json`, lock active profiles in `.rapid-os/capabilities.lock`, and resolve run contracts against harness capabilities (`CapabilityResolution`, `schema_version = 1`).

- **Read-only subcommands**: `list`, `show`, `resolve`
- **State-writing subcommands**: `init`, `lock`

> **Product Truth**: A capability declaration states what a harness is expected to support; it does not execute the harness or prove that the capability was exercised at runtime.

```bash
rapid harness list [--json]
rapid harness show <harness-id> [--json]
rapid harness init <harness-id> [--json]
rapid harness lock [--json]
rapid harness resolve --run <run-id> [--locked] [--require <capability-id>] [--require-compatible] [--json]
```

Options for `rapid harness resolve`:
- `--run <run-id>`: Required run identifier whose `ExecutionContract` is evaluated (`profile.id == contract.harness`).
- `--locked`: Resolve against `.rapid-os/capabilities.lock` instead of live profiles (`RAPID1111` if missing or invalid).
- `--require <capability-id>`: Repeatable extra canonical capability requirement (`source="cli.require"`, additive only).
- `--require-compatible`: Gate mode — exits `0` only when `status == "compatible"`, and exits `1` with `RAPID1110` when `status` is `incompatible` or `unresolved`.
- `--json`: Emit pure `CapabilityResolution` JSON (`schema_version = 1`) on `stdout`.

---

## Evidence Engine (`rapid evidence`)

Ingest, inspect, and verify append-only, immutable execution evidence (`RunEvidence`, `schema_version = 1`: `id`, `run_id`, `contract_digest`, `state_revision`, `state_digest`, `kind`, `producer`, `summary`, `task_ids`, `gate_ids`, `capability_ids`, `payload`, `artifacts`, `content_digest` — contains no wall-clock timestamps) and copied SHA-256-verified artifacts (`EvidenceArtifact`: `path`, `sha256`, `size_bytes`) under `.rapid-os/evidence/<run-id>/`.

Without `--run`, `eval show`, `evidence list`, and `evidence verify` use the active run or, if there is none, the last one closed, and the text output starts with `Run: <id>` (the JSON output already carries `run_id`). Without runs they fail with `RAPID1221` (`eval show`) or `RAPID1202` (`evidence`). In the other subcommands `--run` stays required.

- **Read-only subcommands**: `list`, `show`, `verify`
- **State-writing subcommand**: `add`

> **Product Truth**: Evidence authenticity is local integrity verification (`content_digest`, artifact `sha256` and `size_bytes`, sequence continuity `E001..E00N`, and Run/Contract/`RunState` binding), not cryptographic external attestation. Adding evidence never mutates `.rapid-os/runs/<run-id>/`.

```bash
rapid evidence list [--run <run-id>] [--json]
rapid evidence show --run <run-id> <evidence-id> [--json]
rapid evidence add --run <run-id> --input <file> [--json]
rapid evidence verify [--run <run-id>] [--json]
```

`rapid evidence add` records evidence produced outside Rapid OS (`harness:<id>`, `ci:<name>`, `external:<name>`). It refuses with `RAPID1430` the producers reserved to Rapid OS (`rapid:check`, `rapid:start`, `rapid:finish`, `rapid:attach`, any `rapid:*`), a `review` with producer `user` (only `rapid approve` writes it), and the review fields `via`, `tree` and `accepts`. Reading the ledger still accepts all of them. In ruleset 3, evidence added this way never satisfies a test gate (`gate.tests`, `gate.baseline`) or a human gate.

---

## Behavioral Evals (`rapid eval`)

Run deterministic, offline behavioral evaluations (`BehavioralEvaluator` → `EvaluationReport`, `schema_version = 1`, `EvaluationVerdict`: `pass`, `pass_with_waivers`, `fail`, `unverified`) over an `ExecutionContract`, `RunState`, `RunEvidence[]`, `BehavioralRuleset` (versions 1 to 7), and `extra_capability_ids`, and inspect append-only evaluation reports under `.rapid-os/evals/<run-id>/reports/`. A run is evaluated with the ruleset its contract records (`ruleset_version: 7` for every new run, with hardened test-strength checks including tautology and assertionless-load blocks and per-case AC attribution; `6` for runs of 3.9 to 3.12, where weakened existing tests block; `5` for runs of 3.8, where weakened tests are only warnings; `4` for runs of 3.5 to 3.7; `3` for runs of 3.2 to 3.4; a contract without it is from an earlier release and keeps ruleset 2), and a stored report is always replayed with the ruleset it declares.

- **Read-only by default**: `list`, `show`, and `run` (unless `--write` is passed)
- **State-writing**: `run --write`

> **Product Truth**: `GateDisposition.ACKNOWLEDGED` is a declaration, not proof (`UNVERIFIED` without qualifying evidence). `EvaluationVerdict.PASS` means the configured Phase 6 evidence rules are satisfied by the exact recorded evidence set; it does not mathematically prove the software has zero bugs or that requirements are complete. Every persisted `EvaluationReport` undergoes mandatory semantic replay via `BehavioralEvaluator` when loaded or validated (`RAPID1223` on any discrepancy).

```bash
rapid eval run --run <run-id> [--ruleset {1,2,3,4,5,6,7}] [--require <capability-id>] [--write] [--require-pass] [--json]
rapid eval list --run <run-id> [--json]
rapid eval show [--run <run-id>] [--revision <n>] [--json]
```

Options for `run`:
- `--ruleset {1,2,3,4,5,6,7}`: Behavioral ruleset version to evaluate against (defaults to the run's: `7` for runs created by this release, `6` for runs of 3.9 to 3.12, `5` for runs of 3.8, `4` for runs of 3.5 to 3.7, `3` for runs of 3.2 to 3.4, `2` for earlier ones).
- `--require <capability-id>`: Extra additive canonical capability ID to evaluate (repeatable).
- `--write`: Persist append-only EvaluationReport snapshot.
- `--require-pass`: Exit non-zero unless verdict is `pass` or `pass_with_waivers`.
- `--json`: Emit pure EvaluationReport JSON.

---

## Check & Verification (`rapid check`)

Execute direct argv commands without shell, capture combined output into `.rapid-os/scratch/checks/<run-id>/<n>.log`, parse test outcomes (unittest/pytest), and register append-only `RunEvidence` on success (`exit_code == 0` for `expect=pass`, or failing exit/counts for `expect=fail`).

```bash
rapid check [--task <task-id>] [--gate <gate-id>] [--kind {test,command}] [--expect {pass,fail}] [--json] [-- <argv...>]
rapid check --gate {gate.tests,gate.baseline} --accept-test-command <reason> [--reviewer <name>] -- <argv...>
rapid check --gate gate.tests --accept-weak-tests <reason> [--reviewer <name>]
```

**How a test gate is verified.** Rapid OS runs the test command itself. Without `-- <argv...>`, `rapid check` runs the `test_command` of `.rapid-os/config.json` (the argv saved by `rapid setup set test-command`, without a shell), so `rapid check --gate gate.tests` needs nothing quoted in the agent's shell, PowerShell included. `rapid next` proposes exactly that in `verify` and `run_baseline` (`rapid check --gate gate.tests`, `rapid check --gate gate.baseline`, `rapid check --task T00N`, `rapid check --expect fail --task T001`), and the shortcuts tell the agent to run the tests with `rapid check` without a command. Without a `test_command`, `rapid check` without argv fails with `RAPID1301`.

Only the configured command satisfies `gate.tests` or `gate.baseline`. A check bound to one of them (with `--gate`, or by the default binding once every task is done) whose argv is not exactly `test_command` is recorded as a normal check, without that gate, and `rapid check` says so with `RAPID1440` and the command to run (`rapid check --gate gate.tests`). It exits 1 when the gate was asked for with `--gate` and 0 with the default binding. A printed summary (`python -c "print('31 passed')"`) or a script outside the project no longer satisfies the gate. Checks bound only to a task may still use another command (a focused run); they never satisfy a test gate.

Accepting another command is the person's decision. `--accept-test-command <reason>` works like `rapid finish --accept-test-command`: it needs an interactive terminal outside any agent (`RAPID1310`), shows the configured command, the command that would run and the files it receives as arguments, and asks `Do you accept the test command? [y/N]` before running anything. With `y`, the evidence is bound to the gate and keeps `accepted` (`reviewer`, from `--reviewer` or `git config user.name`, the reason, and `via: rapid:check`), `argv` (each argument that is a file is written as a path relative to the project, or `<external>/<name>` outside it) and `argv_files` (the SHA-256 of each of those files when the check started). The output still has to carry a test summary Rapid OS can count (`RAPID1432` otherwise). In a refactor, a test check with another command than the baseline still needs `rapid finish --accept-test-command` (`RAPID1435`).

**Test strength (ruleset 5; weakened tests block from ruleset 6; static bypasses, tautologies, assertionless load failures, per-case AC attribution and selective per-file revert warnings from ruleset 7).** In a `feature`, `bugfix` or `hardening` run, when the check of the test gate passes, Rapid OS also runs the run's new or changed test files on the commit the run started from (a temporary git worktree, always removed) and records a `tests_strength` evidence (`command_result`, the log as artifact): each test file fails there or is hollow, the tests that already existed are compared test by test with the start (lost assertions, commented-out assertions, early returns, tautologies, removed tests, new skips, deleted files), each acceptance criterion (`AC1`, `AC2`... by position) is checked per failing test case when the runner names cases, and for runs touching 2 to 8 production code files a selective per-file revert flags uncovered production files as a non-blocking `[!]` warning. `rapid check` prints the result and still exits 0; when the tests do not prove the change, it prints `RAPID1467` as a warning and `rapid next` is blocked until they do. `--accept-weak-tests <reason>` lets the person accept them as they are: an interactive terminal outside any agent (`RAPID1310`), a reason of at least 10 characters, the block shown and `Do you accept the tests as they are? [y/N]`; with `y`, a `review` evidence (`via: rapid:check`, `accepts: test_strength`). `rapid status` shows the latest result (`run.test_strength` with `--json`). See [Test strength](guides/test-strength.md).

Options:
- `--task <task-id>`: Bind recorded evidence to a task (e.g. `T001`).
- `--gate <gate-id>`: Bind recorded evidence to a gate (e.g. `gate.baseline`, `gate.tests`).
- `--kind {test,command}`: Explicitly choose `test_result` or `command_result` evidence kind (inferred from argv if omitted). `--kind test` is not enough to make a command a test run: when the output has no test summary and the argv is not exactly `test_command`, the check is recorded as `command_result` and `rapid check` says so (`RAPID1432`).
- `--expect {pass,fail}`: Expected outcome of the check (defaults to `pass`). If `fail`, evidence with `expectation="fail"` is registered only when the check fails (e.g. reproducing a defect before a fix).
- A check bound to a task of a mode that needs tests (every mode but `research`), or to a test gate with the configured or an accepted command, is recorded as `test_result` with its count when the output has a summary of pytest, unittest, vitest, jest, `cargo test` or `go test -v`, even if its argv is not exactly `test_command` (`pytest -q` run through `uv run` is still `pytest`). `--kind command` keeps it a plain `command_result`. `rapid check` always prints `Tests: N passed, M failed, K skipped` for a test run, and when a check that should be a test run has no readable summary it says so (`No se pudo leer un conteo de tests...`): its evidence has no count. `go test` without `-v` prints no per-test counts.
- Test commands with several runners (H-66). When `test_command` is the combined command Rapid OS builds for a backend and a frontend (`rapid setup set test-command --recommended` with two components), `rapid check` runs each component by itself, in order and all of them (exit 1 if any fails), adds their counts and keeps the breakdown in the evidence as `components` (`command`, `exit_code`, `passed`, `failed`, `skipped`, `counted` for each one); the log has one section per component and the output prints one line per component under `Tests:`. With any other command the parser adds one summary per runner it recognizes (pytest, unittest, vitest, jest, karma/jasmine, `go test -v`, `cargo test`) and keeps them in `components` (`runner`, `passed`, `failed`, `skipped`) when there is more than one. A single runner counts as before. So a refactor compares the whole suite with its baseline, not only the last summary of the output.
- Each test run records `counted` (its output had a test summary that was counted), `test_command` (its argv was exactly `test_command`) and `argv_digest` (the SHA-256 of its exact argv, which `rapid finish` compares between the baseline and the latest test check for `RAPID1435`, also when the command is too long to keep as `command`). In ruleset 3 a test gate (`gate.tests`, `gate.baseline`) is satisfied only by evidence produced by `rapid:check` with `counted` or `test_command` true, at least one test run (`passed + failed > 0` when counted), and a `tree`; otherwise its assertion is `unverified`, and `rapid next` returns `verify` with the reason (`RAPID1432`) and the right command instead of asking for approval.
- Each test run keeps its `command` in the evidence payload (optional), and every check keeps `tree`: the digest of the working tree when it ended (the files that differ from `HEAD`, tracked or not, with their hashes; `.rapid-os/` and tool artifacts left out; the map is in `.rapid-os/scratch/trees/`). `rapid next` before asking for approval, `rapid approve` and `rapid finish` compare the tree with the one the last `gate.tests` check saw: if it changed (a test deleted, a file edited), `rapid next` returns `verify` with the new check, `approve` and `finish` refuse with `RAPID1423`, and all of them name the changed files. Rejecting a gate does not need a new check. In a run of ruleset 3 the last test evidence must carry a tree that can be read: without one (evidence written by hand, a lost snapshot) the code counts as unverified and they ask for a new check (`RAPID1434`). In runs created before ruleset 3, a check that predates the fingerprint, no `gate.tests` check, or a folder git cannot read are not judged.
- `--json`: Output execution and recorded evidence details as JSON.
- The executable of the argv is resolved with the `PATH` and `PATHEXT` before it runs (`pnpm`, `npm`, `yarn` are `.cmd` shims on Windows and `subprocess` does not find them without a shell); the argv compared with `test_command` and recorded in the evidence is the one that was typed.
- `-- <argv...>`: Vector of command arguments to run directly without shell.
- The output of the command is read as UTF-8 whatever the console code page is (a byte that is not UTF-8 becomes `�`), so the `✓`, `⎯` and `❯` of Vitest reach the log and the test summary is counted on Windows without `PYTHONUTF8=1`. The same goes for the output of git and of `packwerk check` that Rapid OS reads.

---

## Task Lifecycle Management (`rapid task`)

Manage and transition tasks for the active run session (`.rapid-os/session.json`).

```bash
rapid task start [<task-id>] [--reason <text>] [--json]
rapid task done [<task-id>] [--reason <text>] [--no-check] [--accept-reproduction] [--json]
rapid task skip <task-id> --reason <text> [--json]
```

Subcommands:
- `start`: Mark a task as `in_progress`. If `<task-id>` is omitted, transitions the first `pending` task.
- `done`: Mark a task as `done`. Runs verification tests (`test_command`) and records evidence unless `--no-check` is provided. In a `research` run it never runs them: without the flag it behaves as with `--no-check` and says so in one line, and any `rapid check` evidence of the task counts as usual. If `<task-id>` is omitted, resolves the current `in_progress` task (`RAPID1306` if none or ambiguous). In a `bugfix` run, closing the fix task (the one right after the reproduction task) always runs the tests (`--no-check` does not skip them) and then runs `test_command` (as `rapid check --gate gate.tests` does: same argv, no shell, a combined command one component at a time) in a temporary git worktree with the tree of the run's baseline plus the test files the run added or changed (dependency folders `node_modules`, `.venv`, `venv` linked, `.env` copied; the worktree is always removed). It holds only when the run's tests make more tests fail there than the run's own baseline evidence counted (or, without a count, a run of that tree without them), adding one summary per runner, and, when the runner names the failed tests, one of them is in the run's test files; the exit code alone never proves it. Then `reproduction_holds` evidence (`command_result`) is linked to the task. Otherwise the task stays open with `RAPID1439` and the log. When the output has no test summary to count, or one component of a combined command gave none (inconclusive), only the person can close it: `--accept-reproduction` with `--reason`, in their own terminal (TTY, `[y/N]`, refused from an agent session or ancestor with `RAPID1310`), recorded as `review` evidence (`accepts: reproduction_inconclusive`) shown by the hand-over and `rapid eval show`. A run started without a commit has no baseline tree: a warning, and the task closes.
- `skip`: Skip a task with a mandatory `--reason` (`RAPID1306` if reason omitted).

**Mandatory design checks.** When the run has `design_rules`, every `rapid task done` checks the
frozen rules against the run's working tree. A violation leaves the task open. Use
`rapid task done T001 --json` for structured findings. The lower-level `rapid run task … done`
cannot complete a protected task. `--no-check` still enforces the structural rules and any required
pytest cases. The bugfix fix task still runs the full suite.
See [design checks at task completion](./concepts/architecture.md#design-checks-at-task-completion).

---

## Intent & Workflow Layer (`rapid start`, `rapid next`, `rapid finish`, `rapid approve`, `rapid attach`, `rapid hook`, `rapid status`, `rapid abort`)

Manage end-to-end intent porcelain sessions (`.rapid-os/session.json`).

### `rapid start`
Initialize or resume a governed intent workflow session. Mode is mandatory when creating a new run, and optional when `--resume` is passed (loaded from `.rapid-os/session.json`).

```bash
rapid start [{feature,bugfix,refactor,hardening,research,deploy}] [<objective>] [--spec-file <path>|-] [--spec <id>] [--harness <harness-id>] [--resume] [--worktree] [--from-exploration <id>] [--json]
```

A new run needs a git repository, because Rapid OS observes the run's changes with git: in a folder that is not a work tree (or without git installed) `rapid start` fails first with `RAPID1416` (before the empty-repository refusal) and writes nothing to `.rapid-os/runs` or `session.json`. `rapid setup finish` and `rapid init` create the repository, so this only happens in a folder where it was removed.

`rapid start hardening` requires at least one structured finding in `findings[]` (`id`, `title`, `cwe`, `cvss_v4_vector`, `severity`, `standard_ref`). It validates the CWE and CVSS v4.0 base vector, computes the CVSS v4.0 base score and requires `severity` to be the rating of that score (none 0.0, low 0.1-3.9, medium 4.0-6.9, high 7.0-8.9, critical 9.0-10.0), and requires `standard_ref` to equal, ignoring case, one full citation of `.rapid-os/standards/security.md` (one comma-separated item inside its square brackets, such as `OWASP A05:2025` or `CWE-79`; a substring is rejected, and so are two citations joined by a comma such as `OWASP A03:2025, CWE-1104`: `standard_ref` is a single citation, written as it appears in `security.md`; the error says so and lists up to five similar citations, one per line and quoted (H-80)); invalid entries fail with `RAPID1343` naming the finding. `rapid spec show` displays the persisted list. In `await_human_approval`, `rapid next` includes the findings table; evaluation adds `hardening.findings`, requiring an acceptance criterion naming each finding and task evidence.

Each mode has its own playbook in `templates/modes/` (`spec_template` and per-action instructions):

| Mode | Behavior |
| :--- | :--- |
| `feature` | Default loop: baseline, tasks, verification, human gate. |
| `bugfix` | The spec requires `root_cause` (`file` that exists in the repository, `symbol` or `line`, `how_found`, `explanation`); without it, or with a missing file, `rapid start bugfix` fails with `RAPID1438` naming what is missing. The baseline is taken at `start`, before the reproduction test exists. The template's tasks: locate the cause, reproduce it with a red test that runs that code, fix it, verify. While the reproduction task (the one whose description says it reproduces; `T001` in older specs) is `in_progress` without a passing `reproduction.<task>` assertion, `rapid next` proposes `rapid check --expect fail --task <task>` (it runs `test_command`); once the failure is recorded it proposes `rapid task done <task> --no-check` (the suite is red by design). Closing the next task (the fix) also checks the reproduction on the baseline tree (see `rapid task done`). In `await_human_approval`, `rapid next` shows the cause, the diff lines at its file and, apart, the additional defenses (`action.bugfix` in JSON), and warns `el arreglo no toca la causa declarada` when the diff does not touch the `root_cause` file. |
| `refactor` | The baseline is mandatory. Once all tasks are terminal, if the latest `test_result` has fewer passed tests than the baseline, `rapid next` returns `blocked` with the difference (a Conductor rule, not an evaluator rule). |
| `hardening` | Risk is `high`, so the contract requires an isolated workspace (see `--worktree`) and a `gate.review`. |
| `research` | Spike: low risk, no baseline and no mandatory tests. Findings are recorded with `rapid attach`. |
| `deploy` | The spec requires `deploy_plan` (profile, platform, IaC, CI, environments, secrets, rollback, smoke check); an invalid plan is `RAPID1445`. `mvp` and `corporate` are risk `high` with an isolated workspace, `prototype` is `medium`; `corporate` adds `gate.security-review`. Every deploy run has `gate.deploy-verification` (not waivable), satisfied only by `rapid deploy verify`. In `await_human_approval`, `rapid next` shows the plan, the commands the person runs (`terraform plan`) and who deploys after the merge (`action.deploy` in JSON). See the [deploy mode](guides/modes/deploy.md). |

A **brand-new repository** (no source code outside `docs/` and hidden folders, and no tests: `pyproject.toml` or `package.json` alone are configuration, not code) changes `rapid start`:

- With no commit in the repository (so no worktree can be created), a run that the policy would isolate (`RAPID1334`) goes in the current workspace instead: the contract records `isolation_waived: "no_commits"` (omitted from every other contract), the human gates (`gate.migration-review`, `gate.security-review`...) stay, `rapid start` notes it and `rapid status --json` shows it. A repository with commits is never waived.
- `feature` adds the scaffold as the first task, `T001: Minimal scaffold with a passing test` (your tasks move down one number so the text matches the contract IDs). If the project has no `test_command`, the task ends with `Configure the command with rapid setup set test-command <cmd> before closing it`, and the contract has **no `gate.baseline`** because there is no baseline to capture. The run starts `active`; `rapid start` reports changes in the optional top-level `notes[]` output (`Note: ...` in text mode), including renumbering (`T001→T002, T002→T003`). `rapid next` always provides the run's IDs. Close the scaffold task with a passing `rapid check`; the contract records the reason in the optional `baseline_waived: "empty_repository"` field (also in `rapid status --json` under `run`). This field is omitted from other contracts, so projects with code or tests are unchanged. `rapid status` and `rapid finish` print `No baseline: new project` (to stderr with `finish --json`). With `--spec <id>`, the waiver applies only if that spec already begins with the scaffold task.
- `bugfix`, `refactor`, and `hardening` fail with `RAPID1413` without writing anything: `There is no code to <fix|refactor|harden>; use /rapid-feature`. `research` is unaffected.
- A repository with code but no tests keeps `gate.baseline`; the `run_baseline` instruction suggests creating a passing test in a task, or using the `research` mode.

Options:
- `--worktree`: When the contract requires `isolated_required`, create a git worktree at `../<repo>-<run-id>` on branch `rapid/<run-id>` from `HEAD`. The ledger (`.rapid-os/`, `session.json`) stays in the main repository; `session.json` stores `workspace_path`, `rapid check`/`rapid task done` run the commands in that directory, `rapid finish` collects the changes from it, and the run records `workspace` evidence with `mode: isolated` (which acknowledges `gate.workspace-isolation`). Without the flag the run stops at `blocked` and `rapid next` proposes `rapid start --resume --worktree`. The flag has no effect when the contract does not require isolation. Uncommitted changes of the main checkout are not part of the worktree (it starts from `HEAD`). `rapid abort` keeps the worktree on disk.
- `--spec-file`: if a spec with the same identity (`id` or title) and the same content already exists (a previous `rapid start` created it and then failed, e.g. `RAPID1004`), it is reused; if the content differs, `rapid start` exits with `RAPID1322` and suggests `rapid start <mode> --spec <id>`.
  - **Input encoding.** Text handed over as data is read as bytes and decoded as UTF-8 (a BOM is accepted), whatever the console code page is: `rapid start <mode> --spec-file -`, `--spec-file <path>`, and `--file -` / `--file <path>` of `rapid setup doc` and `rapid setup stack --custom`. On Windows `sys.stdin` would otherwise read with cp1252 and store `Ã³` for `ó`. Text that is not valid UTF-8 is refused with `RAPID1424` and nothing is stored. A spec whose text already lost characters before Rapid OS read it (a `?` between two letters or opening a word, `creaci?n`, `?xito`: what the Windows PowerShell 5.1 pipe to a native program leaves of accents and `ñ`) is refused with `RAPID1415` by `rapid start <mode> --spec-file`, `rapid spec create` and `rapid spec revise`, whatever field it is in (title, objective, problem, scope, criteria, tasks, findings...); no spec, revision or run is written. In Windows PowerShell write the spec to a temporary UTF-8 file outside `.rapid-os` (`Set-Content -Encoding utf8 $env:TEMP\rapid-spec.json`; the BOM it writes is accepted) and pass `--spec-file <path>`. See [Windows: sending specs and documents](installation/windows.md#text-from-powershell). `rapid doctor` warns with `RAPID1425` when a saved spec or onboarding document already holds UTF-8 read as cp1252 (`Ã¡`, `Ã©`, `Ã³`, `Ã±`...); saved specs are never rewritten (the registry has digests): create a new revision with `rapid spec revise`. `rapid start` (and `rapid doctor`) warn with `RAPID1426` when `test_command` cannot be run — its first element is not on the `PATH` (Windows tries `.cmd` and `.exe` too) nor a file of the project — and propose the stack catalog's command, listing the command of each component and offering `rapid setup set test-command --recommended` (with the onboarding finished it already writes `config.json`).
- `--from-exploration <id>`: start the run from a closed exploration session (`E001`) of an `mvp` or `corporate` project. Without a spec, the `author_spec` action carries `exploration`: the hypothesis, the outcome and the conclusion, the commits of the session's branch, its notes grouped as `decisions`, `learnings`, `dead_ends`, `debt` and `questions`, and a `guidance` for the agent (the branch is a reference, the spec is written from the notes, the dead ends are not repeated). With a spec, the run is created as usual, from `HEAD` of the checkout, and the journal gets a `decision` note that links the run to the exploration. An unknown session, or one still active, is `RAPID1460`; with `--resume` it is `RAPID1413`. In a `corporate` project the person must have sealed the session's notes first (`rapid note seal`): otherwise it is `RAPID1466` and nothing is created.
- **Where to run it.** `rapid start` runs from the person's checkout (the main checkout of the repository) or from the run's own worktree. In any other linked git worktree (one whose git directory is not the repository's common one), such as one a harness creates to isolate its task, it exits 1 with `RAPID1450`, writes nothing, and names the main checkout (first line of `git worktree list`) to run from. The run's worktree is recognized as the `workspace_path` of the active run, or as `../<repo>-<run-id>` on branch `rapid/<run-id>` (for instance after `rapid abort`). The check is skipped outside git, in the worktrees of a bare repository, and when git cannot answer.
- `session.json` also records `start_untracked`: the untracked files that existed before `rapid start`, which `rapid finish` does not attribute to the run. And `start_modified`: the tracked files that were already modified before `rapid start`, with the digest of their content; one of them is the run's change only if its content changed since.

### `rapid next`
Query the deterministic next workflow action without mutating state. When a human review was rejected (`rapid approve --reject`) it returns `blocked` with the command `rapid abort`: the gate stays `FAIL` for that run and a new run is needed. Agents must not run `rapid abort` on their own in that case. That action carries `rejection`: `{gate_ids[], reviewer, reason}`, the text the person wrote with `--reason` (`reviewer` and `reason` are `null` for a review recorded before the reason was kept), and the same text is in `instructions`. `/rapid-next` and the mode shortcuts tell the agent to use it when it opens the new run.

Like `rapid start`, `rapid next` refuses with `RAPID1450` in a linked git worktree that is not the run's own worktree, naming the main checkout to run from.

`rapid finish` ends the session: once the run has its verdict it deletes `.rapid-os/session.json` and the run's tree snapshots (`.rapid-os/scratch/trees/<run-id>/`), as `rapid abort` does. The run, its evidence and its verdict stay in the ledger, and `rapid status` shows it as the last run. With no session, `rapid finish` and `rapid next` answer about the last run when `rapid finish` ended it: a second `rapid finish` returns the stored verdict, and `rapid check` says the run already ended (`RAPID1342`). An aborted run is not taken for it. After `rapid finish`, `rapid next` does not stop at `done` while the brief has open stories: it returns `author_spec` with the `seed` of the next unchecked story (and a `notes[]` line saying the previous run ended). It returns `done` when there is no brief or no open story.

```bash
rapid next [--json]
```

In `await_human_approval` (the story is ready to be handed over), `rapid next` also brings what the person needs to decide:

- `action.acceptance`: the acceptance criteria of the run's spec revision (what its `acceptance.md` lists), `[]` when the spec has none.
- `action.business_rules` (optional): when the run's spec revision defines `business_rules`, they are included here and printed right after the acceptance criteria in both `rapid next` and `rapid approve`.
- `notes[]` (`Nota: ...` in text mode): warnings for the person before approving, such as `RAPID1441` (the run changed nothing, so `rapid finish` will not give `PASS`) and `RAPID1442` (the change touches no `affected_path` of the spec).
- `action.commands[]`: for each pending human gate, `{id, gate_id, command, display, consequence}` with `id` `approve` (`rapid approve <gate>`: approving allows `rapid finish`, once every pending human gate is approved) and `reject` (`rapid approve <gate> --reject --reason "<reason>"`: the gate stays `FAIL` for this run, and then `rapid abort` and a new run that addresses the reason).

The text output keeps the line `Next: await_human_approval -> rapid approve <gate>` and adds the criteria and both commands with their consequence:

```text
Next: await_human_approval -> rapid approve gate.final-verification
Acceptance criteria (acceptance.md of the run's revision):
  - La reserva queda guardada
  - Una fecha pasada se rechaza con un error claro
Approve: rapid approve gate.final-verification
  -> Run `rapid approve gate.final-verification` in your terminal and answer y: approving gate.final-verification allows `rapid finish`.
Reject: rapid approve gate.final-verification --reject --reason "<reason>"
  -> Rejecting leaves gate.final-verification in FAIL for this run; then comes `rapid abort` and a new run that addresses the reason.
```

The work shortcuts review each criterion with its evidence before handing the story over; see [how a story is handed over](./guides/modes/index.md#handing-over-for-approval).

With no active run, `rapid next` (and `rapid start feature` without a spec) returns `author_spec`. When the project has a product brief written by `rapid setup doc brief` (`docs/PRODUCT_BRIEF.md`, with `rapid-doc` frontmatter) that still has open stories, the `feature` action carries an optional `seed` object, omitted otherwise, so the output without a brief is exactly the same as before:

- `seed.source`: the brief (`docs/PRODUCT_BRIEF.md`).
- `seed.confirmed`: `false` while the brief is an unconfirmed draft (an assumption), `true` when a person provided or confirmed it.
- `action.unconfirmed_docs[]` (`rapid next` and `rapid start`, in any action): `{id, file}` of each onboarding document drafted by the agent that no person has confirmed; absent when there are none. The text output says it in one line with `rapid setup doc <id> --confirm`. The work shortcuts mention it once at the start of the run and ask before implementing anything that depends on those assumptions.
- `seed.stories[]`: `{id, text}` for every unchecked story (`- [ ] H001: ...`) of the stories section, in order. They are all listed, not only the first, so the agent can pick the one that makes sense to start with (for dependencies).
- `seed.business_doc`, `seed.data_model_doc`: `docs/BUSINESS_RULES.md` and `docs/DATA_MODEL.md` when those documents exist, otherwise `null`.

### `rapid finish`
Collect repository changes, evaluate machine gates, and close the run.

```bash
rapid finish [--json] [--no-tick] [--merge] [--accept-test-command <reason>] [--reviewer <name>]
```

By default `rapid finish` does not commit. It prints the exact `add`, `commit`, `merge rapid/<run-id>`, and `worktree remove` commands for a dirty run worktree only after a `PASS` verdict. While a human gate, task, or verification is pending, it prints at most the worktree path and run branch; it never suggests merging unfinished work, and it warns that `--force` on the worktree deletes the work that is not integrated. Never use the **--force** option before the merge; it deletes the run's work. Every `Cannot finish yet` response exits nonzero.

`--merge` is offered only after a `PASS` verdict, and only in the person's own terminal: without a TTY it is `RAPID1341`, and from an agent session or under an agent ancestor it is `RAPID1310`, before anything is evaluated. Before asking `Integrate the run <run-id>? [y/N]`, it prints the run with its verdict, the spec title and its acceptance criteria, and the worktree's short-format `git status` list. If that list includes likely generated artifacts (`__pycache__/`, `*.pyc`, `node_modules/`, `.venv/`, `dist/`, `build/`), it warns the person to add them to `.gitignore` before confirming. After `y`, Rapid OS commits on `rapid/<run-id>` with a message derived from the spec and merges that branch into the current source branch, which must be clean. It reports the commit hash and message, the target branch, and, since everything is integrated, the commands that remove the worktree and its branch: `git -c core.longpaths=true worktree remove --force "<worktree>"` and `git branch -d rapid/<run-id>`; removal remains the person's step (H-83: on Windows a plain `git worktree remove` refuses a worktree with untracked files, and `--force` without `core.longpaths` failed with `Filename too long`, leaving the worktree unregistered and the folder half deleted; `git branch -d` deletes only a fully merged branch). Any answer other than `s`, `si`, `sí`, `y` or `yes` (Enter included) cancels the merge: the run stays finished with its verdict, the manual closure commands are printed and the exit code is 1.



If the person answers `N` (or just Enter), or the commit or merge fails after `PASS`, `rapid finish` still prints the evaluation report and `Not integrated:` with the reason, then gives manual worktree closure commands and story suggestions. Declining alone exits 0 because the run is already finished; a commit or merge failure exits 1 and says the run finished. Resolve the reported cause, then follow the printed `add`, `commit`, `merge` and removal steps in that order: the removal (`git -c core.longpaths=true worktree remove --force`, `git branch -d`) goes only after the merge, because before it `--force` deletes the run's work.

In a run of ruleset 3, `rapid finish` also refuses (and leaves the run open with no verdict) when:

- the code changed after a person approved it with `rapid approve` (`RAPID1433`, naming the files): run the test check again and approve again;
- the latest test check used another command than the baseline (`RAPID1435`): repeat it with the baseline's command, or let the person accept it with `--accept-test-command <reason>`. That option asks, like `rapid approve`, for an interactive terminal outside any agent (`RAPID1310`) and a `[y/N]` answer after saying which command is accepted and with what reason, and records a `review` evidence (`via: rapid:finish`, `accepts: test_command_mismatch`) with the reason and `--reviewer` (default `git config user.name`). In runs before ruleset 3 the different command is only a warning.

In a `feature`, `bugfix`, `refactor` or `hardening` run (any ruleset), `rapid finish` gives no `PASS` when the tree outside `.rapid-os/` does not differ from where the run started (`start_head` plus `start_untracked`, and the tracked files that were already modified then, `start_modified`, if their content did not change since). A run that never changed anything records no `file_change` and ends `UNVERIFIED`, as before. A change that was undone after an earlier `rapid finish` had recorded `file_change` (a refactored file returned to its previous version) no longer passes on that evidence: `rapid finish` prints `RAPID1441`, exits 1 and leaves the run open with no verdict, so the change can be made again (or `rapid abort` run). `rapid next` adds the same text as a note in `await_human_approval`, before the person is asked to approve. When the run did change files but none is under an `affected_path` of its spec (a path, a directory or a glob), `rapid next` (note) and `rapid finish` (`WARNING RAPID1442` on stderr) warn; it does not block. `research` runs are not judged, and neither is a run without a git starting point.

The `file_change` evidence it records (capability `repository.write`) lists the files the run changed in the project: tracked changes since the run started plus new untracked files, without `.rapid-os/` and without tool artifacts (`__pycache__`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `.tox`, `.nox`, `node_modules`, `.venv`, `venv`, `*.pyc`, `*.pyo`, `.coverage*`), even in a project with no `.gitignore`; with no real change no `file_change` is recorded and the verdict is not `pass`.

In text mode it prints the report revision and verdict (`Evaluation report 0001 for run '<run-id>': verdict PASS`). When the verdict is `unverified` and `capability.repository.write.observed` did not pass, it adds one line explaining why: `No file changes were observed: the folder is not a Git repository` or `... Git works but the run did not change project files (outside .rapid-os/ and tool artifacts)`. With `--json`, the same text is the optional report field `unverified_reason` (also sent to stderr). When the run spec cites a story with the tag `story:<ID>` (for example, `story:H002`; the `/rapid-feature` shortcut asks the agent to add it), `finish` also updates the story in `docs/PRODUCT_BRIEF.md`:

- Verdict `pass`: it ticks the story. Inside the `## Historias` section (or its alias) only the line `- [ ] H002:` becomes `- [x] H002:`; the previous file is copied to `.rapid-os/backups/`, the frontmatter `sha256` follows the new body, `source` and `status` stay (a draft stays a draft) and the agent files are regenerated. It prints `H002 marcada como hecha en docs/PRODUCT_BRIEF.md`. A story that is already ticked or does not exist changes nothing and says so; a brief without `rapid-doc` frontmatter is not touched (`Marca H002 ...` is suggested instead).
- Any other verdict: the brief is not changed and `finish` prints `H002 will be marked when the run passes`. `pass_with_waivers` only suggests `Mark H002 complete in docs/PRODUCT_BRIEF.md`.
- `--no-tick`: the previous behavior, it only suggests `Marca H002 como hecha en docs/PRODUCT_BRIEF.md` on a passing verdict.

These lines go to stderr with `--json`, so stdout stays the report. Finishing a run that already ended is idempotent and records no new evidence or report: it prints the stored verdict (the latest report) and exits 0 only if that verdict is `pass` or `pass_with_waivers`, otherwise 1; a run that ended without a report (for example `cancelled` or `failed`) prints `already ended (<outcome>)` on stderr and exits 1.

### `rapid approve`
Review a human gate. Without arguments it lists the pending human gates of the active run (read-only; no TTY needed). With a gate id it approves it, or with `--waive` / `--reject` waives or rejects it. Changing a gate requires an interactive terminal (TTY) and cannot be executed inside agent child sessions (`CLAUDE_CODE_CHILD_SESSION == 1`) nor under an agent harness: if any ancestor process is Claude Code (`claude`/`claude.exe`) or Codex (`codex`/`codex.exe`, H-82), it fails with `RAPID1310` even with a TTY and without the session variables (unreadable ancestry never rejects; `rapid doctor` reports it with `RAPID1319`). Without a TTY every case fails with `RAPID1310` (a stdin closed during the confirmation, EOF, is reported the same way).

```bash
rapid approve [--reviewer <name>]
rapid approve <gate-id> [--reviewer <name>]
rapid approve <gate-id> --waive --reason <text> [--reviewer <name>]
rapid approve <gate-id> --reject --reason <text> [--reviewer <name>]
```

Deciding (H-59): before asking, `rapid approve` prints what is being approved: the run, the gate, the acceptance criteria (and any `business_rules`) of the run's spec revision, the tasks with their state and evidence, the test-strength block (including any `[!]` uncovered production files), and the result of `gate.tests` and `gate.architecture` with their evidence ids. These machine gates are acknowledged by `rapid finish`, so before it a passing one reads `gate.tests PASS (E013), recorded at finish` (approving already requires that check to be on the current code). Then it asks `Do you approve <gate-id>? [y/N]`:

- `s`, `si`, `sí`, `y` or `yes` approves.
- Any other answer (`n`, an empty Enter, anything else) changes nothing and exits 1 with `No change: <gate-id> is still pending (only «y» approves). If you meant to reject it: rapid approve <gate-id> --reject --reason "<reason>"`. `rapid approve` without `--reject` only approves or does nothing: it no longer asks for a reason (H-81: an empty answer followed by a stray `S` once became a rejection with the reason `S`).
- Without a gate id and with exactly one pending human gate (one that was not rejected), that gate is the one decided. With several, or when the caller is not a person at a terminal (an agent, no TTY), it lists them, read-only, as before.

No phrase is typed any more: it did not stop an agent with a pty. The barriers stay: the TTY (`RAPID1310`), the agent ancestry check, the Claude Code hooks, and the reviewer recorded in the review evidence. `rapid finish --merge` and `rapid finish --accept-test-command` ask `[y/N]` in the same way, after saying what will be done, with the same refusals (`RAPID1310` from an agent session or under an agent ancestor; `--merge` without a TTY is `RAPID1341`); Enter or any other answer cancels with exit 1.

Options:
- `--reviewer <name>`: Reviewer recorded in the evidence. Defaults to `git config user.name`; if it is not set, the name is asked on the terminal (`RAPID1331` if left empty).
- `--waive`: Waive a gate instead of approving it. Only gates that the contract marks as waivable (for example `gate.review`) can be waived, and `--reason` is mandatory. It shows the gate, the reason and the consequence (the run's verdict is at best `pass_with_waivers`) and asks `Do you waive <gate-id> with the reason «…»? [y/N]`.
- `--reject`: Record a `review` evidence with outcome `changes_requested`. This leaves the gate in `FAIL` for the rest of that run: `rapid next` returns `blocked` with the command `rapid abort`, and a new run is needed. `--reason` is mandatory. It shows the gate, the reason and the consequence (`FAIL`, `rapid abort` and a new run) and asks `Do you reject <gate-id> with the reason «…»? [y/N]`; any answer but yes changes nothing.
- `--reason <text>`: Reason for `--waive` or `--reject`. `RAPID1333` if it is missing or explains nothing: it needs at least 10 characters that are not only yes/no answers (`S`, `si si si si si`), and nothing changes. Both checks come after the TTY and agent barriers, so an agent always gets `RAPID1310`, with or without a reason. A rejection keeps it in the evidence (`payload.reason`) and `rapid next` hands it to the agent (see `action.rejection`).

The approval is recorded as `review` evidence with producer `user`, `via: rapid:approve` (a field `rapid evidence add` cannot set) and `tree`, the fingerprint of the working tree that was approved. In ruleset 3 only such a review satisfies a human gate, and `rapid finish` refuses to end a run whose code changed after it (`RAPID1433`); `rapid approve <gate>` then approves the acknowledged gate again on the current code.

Signed approvals: in a `corporate` project, and in any project where the person ran `rapid signing setup`, the review also carries `signature` and `signer`. The signature covers the run, the contract, the gate, the decision, the reviewer, the reason, the approved tree, and the `evidence_set_digest` of the evidence before it. `rapid approve` in a `corporate` project without signing set up fails with `RAPID1453` before asking anything. `rapid finish` verifies each signature against `.rapid-os/allowed_signers` and refuses with `RAPID1454` one that does not verify (in `corporate`, also an approval without a signature). `--waive` is not signed. See [Signed approvals](./guides/signed-approvals.md).

After the last pending human gate is approved, `rapid approve` prints ``Next: `rapid finish` (or /rapid-next in your agent). After finish the run can no longer be canceled.`` When the run has a worktree it prints ``Next: `rapid finish --merge` (it commits on rapid/<run-id> and merges after your [y/N])`` instead, because a plain `rapid finish` leaves the change uncommitted in the worktree (H-88); `/rapid-next` and `/rapid-approve` give the person the same step. Approving, waiving or rejecting a gate that is already decided is `RAPID1332`, and the message says how to take it back: `rapid abort` before `rapid finish`; after `rapid finish`, `git revert` and a new run. The full procedure is in [Undo an approval](./guides/undo-approval.md).

### `rapid attach`
Record a file of the project (or of the run workspace) as `artifact` evidence with producer `rapid:attach`. The evidence is linked to `--task` or, if omitted, to the only `in_progress` task, so it backs the task assertion; research spikes use it instead of tests. Files under `.rapid-os/` cannot be attached.

```bash
rapid attach <path> --label <text> [--task <task-id>]
```

### `rapid hook`
Entry points for the agent hooks. They read the hook JSON that the harness writes on stdin and answer in its format. They are meant to be wired by `rapid shortcuts install --hooks` (or `rapid setup finish`), not typed by hand. They never fail the agent: invalid stdin, a missing project or a corrupt `.rapid-os/` exit 0 with no decision, and the cause is appended to `.rapid-os/scratch/hooks.log`.

```bash
rapid hook stop [--harness <id>]
rapid hook pre-tool [--harness <id>]
```

- `--harness` (default `claude`): the dialect of the input and of the answer.
  - `claude`: `session_id`, `cwd`, `tool_name`, `tool_input` and `stop_hook_active` from `.claude/settings.json`.
  - `cursor`: `beforeShellExecution` (`command`, `cwd`), `preToolUse` (`Shell`, `Write`, `Edit`, `Delete`) and `stop` (`status`, `loop_count`, `conversation_id`, `workspace_roots`) from `.cursor/hooks.json`. A denial is `{"permission": "deny", "agent_message": ...}`; when there is nothing to deny it prints `{"permission": "allow"}`, because Cursor blocks a permission hook whose output is not valid JSON. A stop block is `{"followup_message": ...}`, and only a `completed` turn is continued.
  - `vscode`: the Copilot hooks of `.github/hooks/rapid-os.json`: `preToolUse` (`toolName`, `toolArgs`) denies with a top-level `permissionDecision: "deny"`, and `agentStop` (`stop_hook_active`) blocks with `{"decision": "block", "reason": ...}`. With nothing to decide it prints `{}`.
  - `antigravity`: the `rapid-os` hook of `.agents/hooks.json`: `PreToolUse` (`toolCall.name`, `toolCall.args`: `CommandLine`, `Path`) answers `{"decision": "deny"|"allow", ...}`, and `Stop` (`terminationReason`, `continuationActive`) answers `{"decision": "continue", "reason": ...}` only for a turn that ended with `NO_TOOL_CALL`.
  - `opencode`, `pi`: the payload of the Rapid OS OpenCode plugin and Pi extension, `{"session_id", "cwd", "tool", "args"}` (`stop_hook_active` for `stop`); the answer is `{"deny": true, "reason": ...}`, `{"continue": true, "reason": ...}` or `{}`.
  - `codex`: the Claude Code format, from `.codex/hooks.json`. `apply_patch` is checked through the paths of its `*** Add File:`, `*** Update File:`, `*** Delete File:` and `*** Move to:` lines. When the agent may stop, `stop` prints `{}`, because Codex expects JSON from `Stop`.

- `stop`: blocks the stop (`{"decision": "block", "reason": ...}`) only while `rapid next` proposes `run_baseline`, `activate`, `implement_task`, `verify` or `finish`; the reason is the instructions plus the exact command. It never blocks on `author_spec`, `await_human_approval`, `blocked` (including the `rapid abort` proposed after a rejected review), `done` or when there is no session. After `hooks.max_stop_blocks` consecutive blocks for the same action (default `3`, set in `.rapid-os/config.json` as `{"hooks": {"max_stop_blocks": 3}}`; `0` disables blocking) the agent is allowed to stop; the count lives per session (`session_id`, or Cursor's `conversation_id`) in `.rapid-os/scratch/hooks.json` and restarts when the action (`kind` + `task_id` + `gate_ids`) changes.
- `pre-tool`: denies (`permissionDecision: "deny"`) shell commands (`Bash`, `PowerShell`) that run `rapid approve`, `rapid run gate`, `rapid run status`, `rapid evidence add`, `rapid spec status` or `rapid abort` (also through `python -m rapid_os`, `python rapid.py`, absolute paths, environment prefixes, `;`, `&&`, `||`, `|`, `$(...)`, backticks, shells with `-c`, `script -c`/`su -c` and `find -exec`; `rapid approve --help` is allowed), any command that removes or redefines `CLAUDE_CODE_CHILD_SESSION` or `CLAUDECODE` (`env -u`, `env -i`, `unset`, `VAR=`/`VAR=0` prefixes or `export`, `Remove-Item Env:`), which would lift the guard that makes `rapid approve` refuse to run inside an agent session, and any write inside `.rapid-os/` (`Write`, `Edit`, `MultiEdit`, `NotebookEdit`, or a shell command using `>`, `>>`, `tee`, `cp`, `mv`, `rm`, `sed -i`, ...). `rapid status`, `next`, `check`, `task`, `attach`, `finish` and `start` stay allowed. The detection of shell commands is best-effort: it cannot stop an agent determined to hide a command.
- After `rapid finish`, `pre-tool` also denies `rapid start` in the agent session that worked on the finished run (`RAPID1468`), until a new session (`/clear`, `/new`, a new chat) starts the next run. The session of each run is recorded in `.rapid-os/scratch/session-runs.json`, the mark in `.rapid-os/scratch/fresh-session.json`; `"hooks": {"fresh_session": false}` turns it off.
- Project resolution: from `cwd` upward to the first `.rapid-os/`; inside a worktree created by `rapid start --worktree` the ledger of the main repository is used.
- Input: the payload is decoded as UTF-8 (a BOM is accepted). When it is not valid JSON the hook ignores it, exits `0` and writes to `.rapid-os/scratch/hooks.log` how many bytes arrived and how they start (`stdin is not valid JSON (57 bytes, starting with b'\xff\xfe{\x00...' (hex ff fe 7b 00 ...)); ignored`).
- Manual test: do not pipe the payload from Windows PowerShell 5.1: its pipeline re-encodes the text (UTF-16 or with a BOM) before `rapid` reads it, so it arrives invalid. Redirect a file instead, from `cmd`: `cmd /c "rapid hook pre-tool < payload.json"` (PowerShell 7 and POSIX shells can pipe: `cat payload.json | rapid hook pre-tool`).

### `rapid pi ui`

Manage the optional [Pi dashboard](integrations/pi.md) for the current project with `rapid pi ui install`, `rapid pi ui status` and `rapid pi ui remove`. All accept `--json` and `--dry-run`. Install also updates managed files. A conflict prevents installation (exit 1). Removal keeps edited files. These commands leave hooks and prompts alone.

### `rapid status`

`rapid status --json --full` returns one read-only snapshot for a dashboard. Schema version 1 includes the Rapid OS version, resolved language, project, session, run or last run, pinned spec metadata, evidence summaries, next action, human actions and diagnostics. `project.branch` is the current Git branch. `run` and `last_run` carry the mode, harness, risk and test strength, and test results their `passed`, `failed` and `skipped` counts. A finished run keeps its verdict and spec, and a cancelled or failed run keeps them without a verdict. Check `next_action.kind` (including `explore`) before interpreting mode-specific fields. An uninitialized directory has `project.initialized=false`. A failed read or foreign worktree (`RAPID1450`) returns diagnostics and no suggested action. Existing output stays the same without `--full`.

Read `last_run.last_verdict` for the last closed run. The next action may already be `author_spec` for a new story. A `finished` status alone does not establish a passing verdict. See the [Pi lab](tutorials/pi-lab.md).

Use `last_activity` (`run`, `exploration` or null) to choose the dashboard view. `exploration` identifies the active session and `last_exploration` the last closed one. For the displayed exploration, `exploration_workspace` reports branch and availability. `exploration_journal` contains `session_id`, `total`, `counts`, `conclusion_id` and the latest 50 verified entries. Totals include the conclusion once. A previous engineering run can remain in `last_run`. The workflow command `rapid next` keeps its own semantics.

Display active session, run state, tasks, gates, and last evaluation verdict.

```bash
rapid status [--json]
```

The task list is the progress of the story: one line per task with its state and the evidence ids that back it, then the gates with theirs. The checkboxes of the spec's `tasks.md` are the plan, not the progress (a revision is immutable), so they stay `[ ]`; new revisions say so under the title (`El estado de cada tarea vive en el run: rapid status`), and revisions stored before keep their `tasks.md` and digests.

```text
Session Run:   reservas-r1-run-001 (active, s7)
Mode/Harness:  feature / codex
Tasks:         2/4 terminal
  T001 [done] Crear el modelo de reserva  (evidence: E003)
  T002 [skipped] Documentar la API
  T003 [in_progress] Validar que la fecha de la reserva no esté en el pasado y que el taller…
  T004 [pending · last evidence: FAIL (expected)] Publicar el endpoint  (evidence: E005)
Gates:
  gate.baseline [pass]  (evidence: E002)
  gate.tests [pending · last evidence: PASS]  (evidence: E004)
  gate.final-verification [pending]
```

- A title longer than 72 characters is cut with `…`; the `T002:` prefix is not repeated.
- A gate's state is `pending` until it is acknowledged, then what the evaluator says (`pass`, `fail`, `unverified`, `waived`); a human gate rejected with `rapid approve <gate> --reject` is `fail`. A pending task or gate that already has evidence also shows the result of its last one (`pending · last evidence: PASS`, `FAIL` or `FAIL (expected)`), so `pending` is not read as "not done"; in `--json`, `last_evidence_result` (`PASS`, `FAIL`, `FAIL (expected)` or `null`) and `last_evidence_id` on each pending task and gate.
- `--json`: each entry of `run.tasks` keeps `id`, `description`, `status` and `reason`, and adds `title` and `evidence_ids`; each entry of `run.gates` adds `status` and `evidence_ids` to its `disposition`.
- With no active run, the last run (the one whose state was written last) is listed under `Last Run:`; in `--json`, `run` stays `null` and the same list goes in `last_run` (`run_id`, `status`, `tasks`, `gates`).
- Evidence that cannot be read does not stop the list: the tasks and gates are shown and a `WARNING` (`evidence_error` in JSON) says why.

### `rapid abort`
Cancel the active run and remove the session file.

A run worktree stays on disk: the message gives `git worktree remove "<worktree>"` and warns that `--force` deletes the run's work that is not integrated (H-83).

On a run that already ended (`rapid finish` gave it a verdict) there is no session left to abort since 3.3.2, and `rapid abort` answers `RAPID1307`. With a session an older version left behind, `rapid abort` cancels nothing: it only clears the session and says `The run '<run-id>' already finished with <verdict>; only the session was cleaned (nothing was canceled)`, with the way to undo it: `git revert` of its commits and a new run, see [Undo an approval](./guides/undo-approval.md) (H-85).

```bash
rapid abort [--reason <text>]
```

---

## Journal (`rapid note`)

Record what you decide and learn while you build, in any archetype. The agent runs it (the hooks do not deny it); nobody writes the journal by hand. See [Prototypes and hackathons](./guides/prototype.md).

```bash
rapid note <decision|learning|dead-end|debt|question> "<text>" [--file <path>]... [--json]
rapid note list [--kind <kind>] [--session <id>] [--json]
rapid note seal [--json]
```

- A note records one line of up to 2000 characters, UTC time, `HEAD`, author (`RAPID_HARNESS`, detected agent or `person`) and changed files since the previous note. This includes untracked files and excludes Rapid records. Use `--file` to add a path.
- `.rapid-os/journal/entries.jsonl` stores numbered entries (`N001`, `N002`…) with `content_digest` and `previous_digest`. Rapid renders them by session and kind in `JOURNAL.md`. Commit the entries and generated file together.
- During a run, `session_id` identifies the run. The commit and files come from its worktree when present. Use `rapid note list --session <run-id>`. Adding a note alone requires no new check or approval and allows `rapid finish --merge`.
- If your project owns `JOURNAL.md` or you edited the generated contents, Rapid preserves the file and warns you. The note remains in the entry log. Changing a project journal after approval blocks `rapid finish` until the changes are verified again.
- `RAPID1413` for an unknown kind or an empty text. `RAPID1459` when an entry was changed, removed or inserted: `rapid note` refuses to extend a broken journal, and `rapid validate` and `rapid doctor` report it as an error. `RAPID907` outside a Rapid OS project.
- `list` prints the notes, filtered by kind or session; `--json` gives `{"schema_version": 1, "entries": [...]}`.
- `seal` is for the person, in their own terminal (`RAPID1310` from an agent or without a TTY; the hooks deny it). It signs the `content_digest` of the last note with the SSH key of `rapid signing setup` (`ssh-keygen -Y sign`, namespace `rapid-os-journal`), so it vouches for every note up to it, and appends the seal to `.rapid-os/journal/seals.jsonl`; the notes do not change. Commit it with the journal. Without signing set up, or without ssh-keygen, it is `RAPID1453`; a journal without notes, or already sealed up to its last note, `RAPID1413`. `rapid prototype graduate` seals the journal on its own when signing is set up.
- `rapid validate` and `rapid doctor` check every seal against the journal and the keys of `.rapid-os/allowed_signers`: a seal whose note was changed or removed, or whose signature does not verify, is `RAPID1465` (ERROR). In a `corporate` project, a closed exploration whose notes no seal covers is `RAPID1466` (WARNING).

## Prototype (`rapid prototype`)

What a prototype leaves behind. See [Prototypes and hackathons](./guides/prototype.md).

```bash
rapid prototype summary [--out DEMO.md] [--session E001] [--json]
rapid prototype graduate
```

- `summary` writes `DEMO.md` (or `--out`, a path inside the project; a previous copy is kept as `.bak`). The file is deterministic, built from the exploration sessions, the journal and `git log` since the first session:
  - hypotheses and outcomes;
  - what was built (commits and files);
  - decisions, learnings, dead ends, debt and open questions;
  - next steps.

  The agent may polish its wording for a demo, never its facts. `--session` limits it to one session (`RAPID1460` for an unknown one). The agent may run it.
- `graduate` moves a prototype to `mvp`. Only the person runs it, in their own terminal: from an agent session or without a TTY it fails with `RAPID1310`, and the hooks deny it to the agent. It asks `[y/N]`, and with no exploration session active (`RAPID1460`) and a sound journal (`RAPID1459`) it:
  - keeps the layered architecture (`architecture_style: layered` in `setup.json`), now checked by `gate.architecture` in every run;
  - regenerates `coding-rules.md` and `security.md` (OWASP ASVS 5.0.0 L1), with copies in `.rapid-os/backups/`;
  - asks again for the documents the prototype skipped: `/rapid-init` drafts them from `JOURNAL.md` and `GRADUATION.md`, and they stay drafts until the person confirms them;
  - writes `GRADUATION.md`: open layer violations, debt, questions, what an mvp still needs, the decisions and the recommended migration to a modular monolith;
  - records the graduation as a `decision` note.

  Outside a prototype it fails with `RAPID1461`.

---

## Exploration (`rapid explore`)

A free session: one hypothesis, an optional timebox and the journal, without spec, tasks, gates or approvals. The agent runs it from `/rapid-explore`. In a prototype it is the way to work; in an `mvp` or `corporate` project it is a proof of concept whose code lives in a worktree of its own. See [Prototypes and hackathons](./guides/prototype.md).

```bash
rapid explore start "<hypothesis>" [--timebox 90m|48h|2d|<ISO time>] [--testing off|adaptive|tdd] [--json]
rapid explore status [--json]
rapid explore extend <duration|ISO time> [--json]
rapid explore end --outcome validated|refuted|open [--conclusion "<text>"] [--json]
rapid explore clean <id> [--force] [--delete-branch] [--json]
```

The direct CLI defaults to `off`. `adaptive` asks for `tdd` or `off` in an interactive terminal. Scripts and `--json` require a final choice when using the option. `/rapid-explore` proposes a strategy and waits for confirmation unless given a final choice. `action.observed_test_files` lists observed files and `action.testing_warnings` carries advisory warnings.

- `start` saves `.rapid-os/explore/E001.json` (then `E002`…) with the hypothesis, the time, the commit and the deadline. There is one active session at a time (`RAPID1460`, also while a run is active). A timebox is at most 30 days ahead.
- In an `mvp` or `corporate` project the exploration's code is not governed, so it never goes in the person's checkout. `start` creates the worktree `../<repo>-explore-<id>` on branch `rapid/explore-<id>` (`workspace_path` in the session and in `rapid next --json`), as a run's worktree, and copies the ignored `.env` files. The agent writes and commits there and keeps running `rapid` from the checkout; `rapid note` takes the commit and the files from the worktree. A repository without commits cannot create it (`RAPID1334`, nothing is written). `rapid prototype summary` lists the commits of the session's branch. In a prototype nothing changes: it explores in the checkout.
- While a session is active, `rapid note` records the notes in it (`session_id`).
- `status`, and `rapid next` in a prototype without a run, show:
  - the hypothesis and the time left;
  - the files whose content changed since the session last accounted for it: its start or its last note. The session keeps a sha256 of each changed file (`noted` in `.rapid-os/explore/<id>.json`), so a change in the same second as a note is seen and a file touched without a content change is not. What was already changed when the session started is not one of its changes. A session started before 3.6.1 keeps the modification-time check;
  - the new violations of the layered rule, which a later note answers;
  - the API keys a client can read (`RAPID1463`).
  They only warn. Once the timebox has passed, they propose to `end` or `extend`, and `rapid doctor` mentions it with `RAPID1464` (INFO).
- `extend` adds a duration to the deadline (or to now, once it passed), or sets a new time.
- `end` closes the session and records the outcome and the conclusion as a `learning` note. The worktree and its branch stay as a reference: the code enters the product through a normal run, which goes through the gates. `rapid start <mode> --from-exploration <id>` hands the session's notes to the spec and links the run in the journal. `rapid start <mode> --from-exploration <id>` hands the session's notes to the spec and links the run in the journal.
- `clean <id>` removes the worktree of a closed session (`RAPID1460` while it is active, or for a session without a worktree). With uncommitted changes it refuses unless `--force`. The branch stays unless `--delete-branch`. It is for the person: the hooks deny it to the agent.
- While a session is active, `rapid start <mode>` fails with `RAPID1460`, and `rapid next` proposes to explore. In a prototype `rapid start` always fails with `RAPID1461`. With hooks installed, the stop hook reminds the agent, once per turn, to note the changes of an active session. `hooks.max_stop_blocks: 0` turns it off.

---

## Approval signing (`rapid signing`)

Sign your approvals with your SSH key (`ssh-keygen -Y sign`, namespace `rapid-os-approval`). `setup` and `remove` are for the person who approves, in their own terminal: from an agent session or without a TTY they fail with `RAPID1310`. See [Signed approvals](./guides/signed-approvals.md).

```bash
rapid signing setup [--key <path.pub>] [--principal <email>]
rapid signing status [--json]
rapid signing remove
```

- `setup` adds the line `<principal> namespaces="rapid-os-approval" <type> <key>` to `.rapid-os/allowed_signers` (commit it), and keeps the path of the private key in your own `~/.rapid-os/signing.json`, never in the project. `RAPID1453` without `ssh-keygen`, without a key, or without a principal.
- `--key <path.pub>`: the public key to use. By default the first of `~/.ssh/id_ed25519`, `id_ecdsa`, `id_ed25519_sk`, `id_ecdsa_sk` with both halves.
- `--principal <email>`: who signs, as written in `allowed_signers`. Defaults to `git config user.email`.
- `status` says whether `ssh-keygen` is there, which key and principal this machine uses, who is in `allowed_signers`, and whether this machine can sign. `--json` gives the same as an object.
- `remove` deletes `~/.rapid-os/signing.json`: this machine stops signing. Your line stays in `allowed_signers`, so the approvals you signed still verify; remove it there (and commit) to stop trusting the key.

---

## Architecture (`rapid arch`)

Check the project's modular-monolith architecture and executable design rules.

```bash
rapid arch check [--json] [--new-only]
rapid arch rules [<kind>] [--language python|typescript|javascript|java]
rapid arch suggest [--level basic|standard|strict] [--json] [--out rules.json]
rapid arch ci --base-dir <trusted-checkout> [--json]
```

`rapid arch ci` checks project rules against a [separate trusted base](./concepts/architecture.md#protecting-design-rules-in-ci).
It runs declared pytest cases without a local session. Use `rapid setup ci --design` to install the GitHub Actions workflow.

`rapid arch suggest --json` previews coverage and findings. `--level` selects [how much to enforce](./concepts/architecture.md#assisted-setup-and-native-analyzers); the default is `standard`. Use `--out rules.json` to save the rules without activating them. Choose a new file. Findings produce exit code 1.
Run `rapid arch rules custom --language java` for a Spring Boot example.

`rapid arch rules` prints the [design rule catalog](./concepts/architecture.md#executable-design-rules-for-python-and-fastapi).
Use `rapid arch rules layer` to cover new files by folder or `rapid arch rules strategy` for a class example.
Use `rapid arch rules custom` to combine [custom constraints](./concepts/architecture.md#custom-design-rules) on imports, calls and methods.
Inspect `design_coverage` with `rapid arch check --json`. Only entries with a `test` field require pytest.
Configure a project with `rapid setup set design-rules rules.json` or add `design_rules` to a feature spec.
Explicit design obligations always block on failure, including under `--new-only`.

- `check`: reads `.rapid-os/standards/architecture.json` and the imports of the files under its `modules_root` and `shared_root` (Python with `ast`; TypeScript/JavaScript, including the script of `.vue`, `.svelte` and `.astro` files, Go, Java, Kotlin, C#, Rust, PHP, Dart and Swift with regular expressions; no code is executed; Ruby on Rails delegates to `bin/packwerk check`) and reports one `RAPID1420` per violation, with file, line, import and rule: a layer importing a layer it may not (`layer`), a module importing anything but another module's public entry (`cross_module`), `shared` importing a module (`shared`), the `__init__.py` at the root of a Python module importing anything but the module's own `public.py` (`init_reexport`, which closes the back door of `from app.modules.pagos import Repo` reaching an inner layer through the package), or `domain` importing a forbidden library (`domain_forbidden_import`). Relative imports are resolved, and imports written from the component's root (`app.modules...`, `@/...`, `src/...`) are resolved inside its `root` when the component lives in a subfolder (`backend/`, `frontend/`). A Python file that does not parse (syntax newer than the Python running Rapid OS, for example `except A, B:` on 3.14) is read line by line, with a `WARNING <file>: read without AST: syntax newer than the Python of Rapid OS (3.x)`, and is never skipped as invalid. Only directories under `modules_root` count as modules: a file directly in it (its `__init__.py`) is not one. Exit `1` with violations (also an unreadable `architecture.json`, reported as `RAPID1420`); exit `0` without violations, without modules yet, or, with a warning, when there is no `architecture.json`.
- `--new-only`: fail only for the violations the active run added. `rapid start` photographs the violations the project already has (file, rule and import; stored as `start_architecture` in `session.json`), and with `--new-only` those are listed as `(previa)` debt, counted in `N violaciones previas; no bloquean este run` and left out of the exit code, so a run does not fail for code it did not write. `rapid next` proposes the gate with this flag and `rapid finish` re-checks the same way. In a `refactor` run a previous violation in a file the run touched counts as new. The photo counts occurrences (a second identical import in a file that had one is new), and outside refactor a violation whose file was moved stays previous (matched by rule and import). With no active run, a closed run or a run without a photo every violation is previous. Without the flag, `check` lists and fails on all of them.
- When the entry layer (`api/`, `web/`, `Http/`, `ui/`...) imports `infrastructure/` (or `data-access/`), the `layer` message ends with where the stack puts the composition (`composition` in `architecture.json`; for `python-fastapi`: `app/main.py` or the module's `public.py`). A rule written before the field still loads.
- `--json`: `{schema_version, ok, language, modules[], checked_files, violations[{code, rule, file, line, import, message, status}], new_only, counts{new, previous}, baseline, skipped[], warnings[]}` (`status` is `new` or `previous`, see `--new-only`; `baseline` is the active run's id or `null`); without `architecture.json` it carries a `warning` instead.
- In a run's worktree (which has no `.rapid-os/`), when the current directory has no `architecture.json` and there is an active session whose contract includes `gate.architecture`, the rule is read from the session's main project and the code judged is the current directory's. If the run demands the gate and no rule is found, it exits `1` with `RAPID1420 el run exige gate.architecture y no hay architecture.json` (`error` in `--json`); outside a run a missing rule stays a warning with exit `0`.
- An existing project with global layers is only judged inside `modules_root`: the rule applies to new code, and the migration is done with `/rapid-refactor`.
- `rapid setup finish` (and `rapid init`) write `architecture.md` (the rule, for the agent, with the names of each stack's language and a table that maps them to the canonical responsibilities) and `architecture.json` (the rule, for Rapid OS) to `.rapid-os/standards/` for every backend and frontend stack of the catalog; `generic`, `custom` and `docs-modern` get neither. A project with a separate frontend and backend gets two rules (`backend/` and `frontend/`, key `rules`). An existing file is not overwritten. See `docs/concepts/architecture.md`.
- **Gate:** when `architecture.json` exists, the contract of a `feature`, `bugfix` or `refactor` run includes the machine gate `gate.architecture` (kind `architecture_check`, post-execution, required, not waivable). `rapid next` proposes it like `gate.tests`: `rapid check --gate gate.architecture -- rapid arch check --new-only`, and `rapid finish` is not `PASS` until it is satisfied by a passing `command_result`. `rapid finish` also runs the check again on the final state of the code before the verdict: if it fails (a violation added after the gate passed), it prints `RAPID1422` with every violation, exits `1` and leaves the run open with no verdict, so the code can be fixed and `rapid finish` run again. (`rapid check` runs a leading `rapid` as the Rapid OS that is running, not as whichever is on `PATH`.)

---

## Harness Shortcuts (`rapid shortcuts`)

Generate the `/rapid-<mode>` commands of each coding harness from a single source (`templates/shortcuts/`). The shortcuts teach the agent only the loop (`rapid next --json` → `rapid start <mode> --spec-file -` → `rapid check -- <cmd>` → `rapid approve` by a person); they do not list plumbing commands, and they never run `rapid approve`, `rapid run gate` or `rapid evidence add`.

```bash
rapid shortcuts install [--harness <id> ...] [--only <shortcut> ...] [--global] [--dry-run] [--json]
rapid shortcuts list    [--harness <id> ...] [--only <shortcut> ...] [--global] [--json]
rapid shortcuts remove  [--harness <id> ...] [--only <shortcut> ...] [--global] [--dry-run] [--json]
```

Options:
- `--harness <id>`: Harness to target (`claude`, `codex`, `antigravity`, `cursor`, `vscode`, `opencode`, `pi`). Repeatable. Without it, the supported entries of `tools` in `.rapid-os/config.json` are used; a project without that file must pass `--harness` (`RAPID1312`).
- `--only <shortcut>`: Restrict the command to this shortcut (repeatable), e.g. `--only rapid-init`. An unknown name is `RAPID1413`.
- `--global`: Use the user-level skills folder of each harness, under your home directory, instead of the project. It needs `--harness` (no project config is read). With `--hooks` (Claude Code) inside a project it installs the skills for the user and the hooks in the project's `.claude/settings.json` without copying the skills there; outside a project (no `.rapid-os/`) it is `RAPID1413` with that indication. Only harnesses whose official documentation names a user-level folder support it: `claude` (`~/.claude/skills`), `codex` (`~/.agents/skills`), `cursor` (`~/.cursor/skills`), `antigravity` (`~/.gemini/config/skills`, the App and IDE folder) `opencode` (`~/.config/opencode/commands`) and `pi` (`~/.pi/agent/prompts`). `vscode` has no documented folder: `--global` for it is `RAPID1413` and nothing is written. With `--json`, `install` adds `"scope": "global"`.
- `--dry-run`: Show what would be written or deleted without touching the filesystem (`install`, `remove`).
- `--hooks`: With `install`, also write the Rapid OS hooks of each selected harness to the project: `claude` into `.claude/settings.json` (`Stop` and `PreToolUse`, command `rapid` with arguments `hook stop` / `hook pre-tool`), `cursor` into `.cursor/hooks.json`, `codex` into `.codex/hooks.json`, `vscode` into `.github/hooks/rapid-os.json`, `antigravity` as the `rapid-os` hook of `.agents/hooks.json`, `opencode` as the plugin `.opencode/plugins/rapid-os.js` and `pi` as the extension `.pi/extensions/rapid-os.ts` (all of them run `rapid hook <event> --harness <id>`). With `remove`, also remove them. Other keys and hooks of each file are left untouched, an existing file is backed up as `.bak`, installing twice writes nothing, and `remove` only deletes the handlers it owns (and the file itself when nothing else is left in it); the plugin and the extension are only replaced or removed when they carry the `generated by rapid hooks` marker. An unreadable file, or a plugin of the same name without the marker, is reported with `RAPID1338` and never overwritten. `rapid` must be on the `PATH` of the machine running the agent; `rapid doctor` warns (`RAPID1339`) when hooks are installed and `rapid` is not found. Codex runs new or changed hooks only once you trust them in `/hooks` (`RAPID1457`, a note on stderr). With `--json`, `hooks` is a list of `{harness, path, action, events}`, one per file.
- `--json`: Emit `schema_version`, `command`, `harnesses`, `files[]` (`path`, `shortcut`, `harnesses`, `action`) and, for `install` and `list`, `skipped[]`.
- `warnings` (`install` and `list`): always a list of objects `{code, message, ...}` (`RAPID1315` and `RAPID1316` carry `shortcut`/`mode` or `path`; `RAPID1321` is described below). In `install` it is always present (empty when there is nothing to warn about); in `list` it is optional and omitted when empty. `RAPID1321` warns both when the selection leaves the same `/rapid-*` in two folders that one tool reads and when a matching shortcut already exists in a project compatibility folder read by `cursor` or `vscode`. User-level folders are excluded. Warnings print on stderr and, with `--json`, add `{code, message, reader, harnesses, folders}` to `warnings`; they do not change the exit code or writes. See [Si combinas harnesses](guides/shortcuts.md#if-you-combine-harnesses).

Generated files:

| Harness | Path | Invocation | Official documentation |
| :--- | :--- | :--- | :--- |
| Claude Code | `.claude/skills/<name>/SKILL.md` | `/<name>` | https://code.claude.com/docs/en/skills |
| Codex | `.agents/skills/<name>/SKILL.md` | `$<name>` or `/skills` | https://developers.openai.com/codex/skills |
| Antigravity | `.agents/skills/<name>/SKILL.md` | `/<name>` | https://antigravity.google/docs/skills |
| Cursor | `.cursor/skills/<name>/SKILL.md` | `/<name>` | https://cursor.com/docs/context/skills |
| VS Code / Copilot | `.github/prompts/<name>.prompt.md` | `/<name>` | https://code.visualstudio.com/docs/copilot/customization/prompt-files |
| OpenCode | `.opencode/commands/<name>.md` | `/<name>` | https://opencode.ai/docs/commands |
| Pi | `.pi/prompts/<name>.md` | `/<name>` | https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/prompt-templates.md |

Behavior:
- Shortcuts: `rapid-init`, `rapid-feature`, `rapid-bugfix`, `rapid-refactor`, `rapid-hardening`, `rapid-research`, `rapid-explore`, `rapid-deploy`, `rapid-next`, `rapid-status`, `rapid-comprehend`, `rapid-approve`. `rapid-approve` sets `disable-model-invocation` where the harness supports it (Claude Code, Cursor); it shows pending human gates and the exact `rapid approve <gate>` command for the person's own terminal.
- Only Claude Code and OpenCode run the `` !`rapid next --json` `` line before the prompt is sent (in Claude Code, a failing command aborts the skill); the other harnesses get the instruction "run `rapid next --json`" as plain text.
- Mode shortcuts are generated only for modes with a playbook in `templates/modes/`. `list` and `install` report the omitted ones with `RAPID1315`; running `rapid shortcuts install` again after a playbook is added creates the missing ones.
- Codex and Antigravity share `.agents/skills`; when both are selected each file is written once.
- Every file carries the marker `<!-- generated by rapid shortcuts -->` right after the frontmatter. `install` is idempotent: identical content is not rewritten; different content is first backed up as `.bak`. `remove` deletes only files that carry the marker (`RAPID1317` for those left untouched) and the then-empty `<name>/` folder. Because `.agents/skills` is shared, removing for one of Codex/Antigravity removes the files for both.
- `rapid init` offers to install the shortcuts at the end (interactive terminals only, default no). `rapid init --shortcuts` installs them for the selected agents without asking.

## Third-party extras (`rapid extras`)

Install, for your user and only when you ask, two third-party tools for your agents, and choose which ones a project's agent files mention. See the [extras guide](guides/extras.md).

```bash
rapid extras list    [--harness <id> ...] [--json]
rapid extras install <extra>... --harness <id> [--harness <id> ...] [--dry-run] [--json]
rapid extras remove  <extra>... --harness <id> [--harness <id> ...] [--dry-run] [--json]
rapid extras use     <extra>... [--off] [--json]
```

`<extra>` is `ponytail`, `codegraph` or both (`RAPID1325` for any other name).

- **ponytail** (MIT, [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail)): six skills (`ponytail`, `ponytail-audit`, `ponytail-debt`, `ponytail-gain`, `ponytail-help`, `ponytail-review`) copied from an upstream commit into `templates/extras/ponytail/` (`UPSTREAM.json` holds the commit and the SHA-256 of each file; a copy that does not match is `RAPID1325`). `install` writes them to the user-level skills folder of each harness, the same folders as `rapid shortcuts install --global`: `~/.claude/skills`, `~/.agents/skills` (Codex), `~/.cursor/skills` and `~/.gemini/config/skills` (Antigravity). `vscode` has no user-level folder: it is skipped with a `RAPID1325` warning. Each file ends with the marker `<!-- installed by rapid extras: ponytail <commit> -->`; identical content is not rewritten, different content is backed up as `.bak` first (`RAPID1316` when it had no marker), and `remove` deletes only marked files (`RAPID1317` for the others).
- **codegraph** (MIT, [colbymchenry/codegraph](https://github.com/colbymchenry/codegraph)): `install` installs the npm package `@colbymchenry/codegraph` globally at the pinned version, without install scripts, and then runs CodeGraph's own `codegraph install` for your user and the chosen targets (the exact commands are in the [extras guide](guides/extras.md)). That merges the `codegraph` MCP server, Claude Code's auto-allow permission, a short instructions block and, for Claude Code and Codex, a prompt hook into each harness's user configuration (CodeGraph also sends anonymous telemetry by default: see the guide to turn it off). Targets: `claude`, `codex`, `cursor`, `antigravity`, `opencode`, `pi`, and `copilot-vscode` for `vscode`. When the pinned version is already installed, npm is skipped. Without npm (and without that version) it is `RAPID906` and nothing runs; a step that fails is `RAPID1326`. `remove` runs `codegraph uninstall` for those targets and keeps the CLI (the npm package stays: `npm uninstall -g @colbymchenry/codegraph`). In a configured project, installation also synchronizes the agent rules and can initialize the local index.

Options:
- `--harness <id>`: Harness to install for (repeatable). Required for `install` and `remove` (`RAPID1312`): extras are for your user, not read from a project. In `list` it filters; the default is every harness.
- `--dry-run`: Show the files and the commands without writing or running anything.
- `--off` (`use`): Remove the named extras from the project instead of adding them.
- `--json`: `list` emits `ponytail.commit`, `codegraph` (`version`, `installed_version`, `cli`) and `entries[]` (`extra`, `harness`, `state`); `install` and `remove` emit `files[]`, `commands[]` and `warnings[]`; `use` emits `extras`, `changed` and `notes`.

`list` states: ponytail is `installed`, `outdated`, `missing`, `unmanaged` (a file without the marker, for example from ponytail's own plugin) or `unsupported`; codegraph is `registered` or `missing` from the user configuration of Claude Code, Codex, Cursor and Antigravity (`~/.gemini/config/mcp_config.json` or the old `~/.gemini/antigravity/mcp_config.json`), and `unchecked` for VS Code. The CodeGraph CLI is `installed`, `outdated` or `missing` against the pinned version.

`use` writes `"extras": [...]` in `.rapid-os/config.json` and regenerates the agent files (`CLAUDE.md`, `AGENTS.md`, `.cursorrules`, and those of Antigravity and VS Code) with a section `### 🧰 AGENT TOOLS` that tells the agent when to use each one (`templates/extras/<extra>/rules.md`). Without `extras`, the agent files do not change. It needs a project (`RAPID1325`). With `codegraph` it adds `.codegraph/` to the project's `.gitignore` when that file exists, and it prepares a missing local index with `codegraph init`. `rapid setup finish` detects installed tools for the selected agents. `--off` persists across setup. `rapid doctor` reports `RAPID1323` (an extra the project uses that is missing for your user, or CodeGraph without an index) and `RAPID1324` (a ponytail copy that an earlier Rapid OS installed).

## Onboarding (`rapid setup`)

Completes the onboarding with commands only, the way `rapid start`/`rapid next` drive a run: every command returns the next decision, so a harness can loop on `rapid setup next --json` until it gets `done`. `next` and `show` are **read-only**: they never write, not even `.rapid-os/setup.json`. `set`, `stack`, `doc`, `review`, `research` and `finish` write.

```bash
rapid setup next [--json]
rapid setup show [--json]
rapid setup set stack|topology|archetype|ai|services|data-access|agents|test-command <value> [--refresh] [--json]
rapid setup set architecture-style layered|modular [--json]
rapid setup set data-access <id>|--recommended [--component backend] [--decided-by person|agent] [--json]
rapid setup set test-command --recommended [--json]
rapid setup set research-tools context7,firecrawl|none [--json]
rapid setup set design-rules <file.json> [--json]
rapid setup stack --custom --file <path|-> [--json]
rapid setup doc <id> --source provided|drafted --file <path|-> [--replace] [--json]
rapid setup doc <id> --skip | --confirm | --reopen | --from-legacy [--replace] [--json]
rapid setup review --done [--json]
rapid setup research <id> --source <https-url> --date YYYY-MM-DD --result matches|differs [--note <text>] [--subject stack|service|data_access] [--component <c>] [--json]
rapid setup story <ID> --reopen [--json]
rapid setup finish [--json]
rapid setup ci [--regenerate] [--json]
rapid setup ci --design [--regenerate] [--json]
rapid setup standards [--regenerate] [--json]
```

- `story <ID> --reopen`: untick one story of the product brief (`- [x] H002: ...` becomes `- [ ] H002: ...`), the inverse of the tick `rapid finish` does. Only that line changes (the id is matched without regard to case, the frontmatter `sha256` follows the body, `source` and `status` stay, the previous file goes to `.rapid-os/backups/`). Use it after a `git revert` of the story's code so `rapid next` offers it again. Already open: success, nothing changes. Unknown story, a brief without `rapid-doc` frontmatter or no `--reopen`: `RAPID1413`. See [Undo an approval](./guides/undo-approval.md).
- `set research-tools context7,firecrawl|none`: the research MCP servers (Context7, up-to-date library docs; Firecrawl, web crawling). Optional: it never blocks `finish`. While unanswered, `choose_agents` and `finish` carry `research_tools` (`options`, `command`, `note`) so the agent asks it with the agents. The answer replaces the research tools in `tools` of `.rapid-os/config.json` (after the onboarding, at once); `rapid mcp` then writes those servers. `RAPID1413` for another value.
- `set design-rules <file.json>`: replaces the project's `design_rules` in `.rapid-os/config.json` with the rules in a UTF-8 JSON file, either `{"design_rules": [...]}` or a bare list; an empty list removes them. They apply to runs started afterwards. Only the person runs it, in their own terminal (`RAPID1310` otherwise; the hooks deny it to the agent). An invalid rule, or one the backend does not support (named patterns require `python-fastapi`), is `RAPID1413` and nothing is written. `rapid arch suggest --out rules.json` proposes a file; see [Assisted setup and native analyzers](./concepts/architecture.md#assisted-setup-and-native-analyzers).
- `set test-command --recommended`: apply the command the stack catalog proposes for the decided stacks (the one `set_test_command` shows as `recommended`), without typing it; with two components it is the combined command. `RAPID1413` if the catalog has none, or if a value or another key is given.
- `next`: the next decision, in this order: `choose_stack` (once per component of the topology, in the topology's order; with no topology yet the first one can be of any component), `choose_topology`, `choose_archetype`, `choose_ai`, `choose_agents`, `set_test_command`, `resolve_doc` (`brief`, `business`), `choose_services`, `choose_data_access`, `resolve_doc` (`data-model`, `architecture`, `deployment`), `review_drafts`, `finish`, `done`. `--json` emits one object with `schema_version`, `kind` and the fields of that decision:
  - `choose_stack`: `facts[]` from the scanner, `component` (`frontend`, `backend`, `docs`...; absent while the topology is undecided), `components[]` and `decided` (the stacks already chosen), `options[]` (`id`, `source`, `summary`, `language`, `score`, `fits[]`, `avoid_if[]`, `compatible_topologies[]` and, for a stack of the catalog, `component`, `covers[]`, `monolith`, `factors`, `factor_sources`, `package_manager`, `default_test_command[]` and `supported_services[]`) sorted by a deterministic score (language and framework match), `recommended` (what the scanner detected for that component, or `null`), `questions[]` from `templates/setup/stack-questions.json` (always: the brief may not answer them), `instruction` (how the agent recommends: ask what the brief does not answer, recommend one option and an alternative with the `factors`, check the versions and claims of the recommended option and the alternative online in their official sources before the person decides, cite URL and date, record it with `rapid setup research`, tell the person about any difference without changing the recommendation, and let the person decide), `verify` (H-37: `instruction` and `command`, the `rapid setup research` invocation with `--component`; each catalog option also carries `checked`, when the catalog was checked, and `claims[]`, the Runtime, Language, Framework and Testing lines of its Markdown) and `command` (`rapid setup set stack <id> --component <component>`). `alt_command` is the invocation for a stack outside the catalog (`rapid setup stack --custom --file -`). The `baas` component of `fullstack-baas` asks for a provider (`supabase` or `firebase`, with the BaaS `factors` `data_model`, `auth`, `realtime`, `server_functions`, `local_development` and `exit_strategy`) and adds `delegation` (`instruction` and `command`, the same command with `--decided-by agent`) for when the person delegates the choice. A finished onboarding is not reopened because its topology asks for a component it never had to decide.
  - `choose_desktop` requests `rapid setup set desktop-targets windows,macos,linux` (choose one or more) and `rapid setup set desktop-storage none|files|sqlite`. See [desktop setup and distribution](guides/desktop.md).
  - `choose_topology`: only the topologies compatible with every stack already chosen, plus `recommended`.
  - `set_test_command`: `recommended` is what the repository already has (a `package.json` with a test script, pytest) or, in an empty repository, the command of the decided stacks from the catalog (`test_commands` in each stack sidecar: `root` and `subdir`, with `{root}` for the component's folder, or only `cwd: "{root}"` for a command that must run inside its folder, such as `flutter test`), run from the project root and pointed at the component's folder (`uv run` for a Python backend in `backend/`, `pnpm` for a frontend in `frontend/`). With two components in their own folders `recommended` is one argv (`python -c ...`) that runs both and fails if either fails, and `components[]` (`component`, `stack`, `root`, `command`) lists each command, with `dir` when it runs inside its folder. A command that runs inside its folder is wrapped in the combined argv even when it is the only one, because an argv carries no working directory; `rapid check` runs each command in its folder and counts its summary.
  - `resolve_doc` for `architecture` carries `standard[]` and `standard_instruction`: per component, the structure `standards/architecture.md` will state when the onboarding ends (`modules_root`, `shared_root`, `module_pattern`, `public_entry`, `public_contract`, `layers[]` with `dirs` and `may_import`, and `dependency_rules[]`), taken from the same catalog. The draft cites it instead of inventing a public entry point that the standard then contradicts.
  - `choose_agents`: `recommended` is the harness detected from `RAPID_HARNESS`, the Claude Code marker, `default_harness` or a single supported harness in `tools` of the config, or `null` (the `cursor` fallback is not a detection). `set_test_command`: `recommended` is `["npm", "test"]` when `package.json` has `scripts.test`, pytest when detected, or the unittest discovery command for a Python project with a tests directory; otherwise `null`.
  - `choose_services`: `roles[]`, `catalog[]` (`id`, `role`, `image`, `ports[]`, `connection_env`, `sources[]`), `suggested_services[]` (the stack's minimum, not a decision), `when_values` (`now`, `later`), `instruction`, `verify` (with `--subject service`) and `command` (`rapid setup set services <role>:<engine>[@now|@later],...`; `none` is valid). `rapid setup set services` rejects an unknown role or engine, or a pair that does not fit, with `RAPID1413`, and an engine the stack does not support with `RAPID1402`. For `data-model`, `architecture` and `deployment`, `resolve_doc` also carries `services[]` (only the decided ones) and, when the document has them, `conditional_sections[]` (required while their condition holds: `Base de datos local` in `data-model` with a database service). `setup finish` writes `compose.yaml`, `.env.example` and `.env` in `.gitignore` for the `@now` services of an empty repository (or adds the missing ones to an existing compose file, never modifying what is there; an unreadable YAML is left untouched with a warning) and announces them in `added_files`/`planned_files`. While `compose.yaml` exists with a `@now` service, `rapid setup finish`, `rapid status` and `rapid validate` list the person action `local-services` (`docker compose up -d`). See [Infrastructure services](concepts/infrastructure-services.md).
  - `choose_data_access`: after the services, when the backend's stack offers more than one option for the database engine: `component`, `stack`, `engine`, `model`, `options[]` (only the compatible ones: `id`, `name`, `kind`, `models[]`, `engines[]`, `runtimes[]`, `migrations`, `schema_validation`, `notes`, `sources[]`), `recommended`, `instruction`, `delegation`, `verify` (with `--subject data_access`), `command` and `alt_command`. `set data-access` rejects an unknown id with `RAPID1413` and one that does not fit the engine with `RAPID1402`. For `data-model`, `resolve_doc` carries `data_access` (`migrations` or `schema_validation` of the choice); for `deployment`, `platform_notes` (for now `cloudflare`: `note`, `lines[]` and `sources[]`, one line when the backend's data access option does not fit Workers (without a choice, the one recommended for the engine) and one per decided service, `@now` or `@later`, without an equivalent in Workers, with the platform's alternative; it informs and blocks nothing).
  - `review_drafts`: only when some document is an unconfirmed draft and the review is not closed (it is skipped when every document is `provided`, confirmed or skipped, and it never reopens a finished setup). `drafts[]` (`doc`, `file`, `title`), `consequences` (`confirm` and `keep_draft`: what each decision means, the texts the shortcut reads to the person), `commands` (`confirm`: `rapid setup doc <id> --confirm`, `done`: `rapid setup review --done`) and `command` (the `done` one).
  - `resolve_doc`: `doc`, `target` (`docs/<FILE>.md`), `choices` (`provided`, `drafted`, `skip`), `questions[]`, `required_sections[]` (`id`, `titles[]`), `max_chars` and `command` (the invocation that writes the document), all read from `templates/setup/docs/<id>.json`. For `business` it also carries `legacy_source` (`.rapid-os/standards/business.md`) when that file has content and `docs/BUSINESS_RULES.md` does not exist.
  - `finish` also carries `design_catalog` while the onboarding is open, when the backend supports design rules and the archetype is not `prototype`: `options[]` (the rule kinds the backend supports), `runner` (`pytest` when some kind needs a pytest case, `static` otherwise), `requires_pytest[]`, `levels[]` (`id` and `summary` of `basic`, `standard` and `strict`), `suggest` (`rapid arch suggest --level <level> --out rules.json`), `examples` and `layer_example` (the `rapid arch rules` commands for the backend's language), `layer_checks[]` and `person_command` (`rapid setup set design-rules <file.json>`). `/rapid-init` offers the levels with it; the rules are optional and never block `finish`.
  - Every action except `done` carries `command`, the argv that resolves it; `finish` and `done` list `unconfirmed_docs[]`: drafted documents nobody has confirmed.
- `set` after `finish`: when the onboarding is already finished and no decision is left open, `rapid setup set <key> <value>` applies the change right away (`config.json` or the standards, like `finish` would) and leaves `finished: true`; it does not reopen the onboarding. `rapid setup set test-command <cmd>` is how a project that accepted `none` gets its test command: `rapid task done` needs it (`RAPID1301` suggests this command), and the scaffold task of an empty repository says so when there is none.
- `doc <id> --source drafted` rejects a body where a `?` sits between two letters or opens a word (`vac?os`, `Decisi?n`, `?xito`), which is what a pipe that is not UTF-8 leaves of the accents (`RAPID1415`; code blocks, inline code and URLs are ignored). Send the text with `--file <path>` from a UTF-8 file; in Windows PowerShell 5.1 do not pipe the text, write it with `Set-Content -Encoding utf8 $env:TEMP\rapid-<id>.md` first. With `--source provided` the same pattern is only a `WARNING RAPID1415`: what a person pastes is stored as is.
- `person_actions`: when the next action is `done` (so after `finish`, and in `next --json`), the payload carries `person_actions[]` (`id`, `why`, `command`) only if the person needs something that Rapid OS cannot do for them: today `git-safe-directory`, the per-user command that lets their own git read this folder (the harness runs commands as another Windows user and git requires the same owner). It is omitted otherwise. The shortcuts show it as is and ask the person to run it in their own terminal. Rapid OS runs every git command with `safe.directory` set to the project root only, and with the fsmonitor off.
- `show`: the state and its `origin`: `setup.json`, `derived` or `empty`. `--json` emits `{origin, state}`.

State resolution: `.rapid-os/setup.json` when it exists (invalid: `RAPID1406`, exit 1); otherwise, if `.rapid-os/` exists (a project initialized before the setup flow), the state is derived from disk (`tech-stack.md`, `topology.md`, `coding-rules.md`, `config.json`, and the documents that carry `rapid-doc` frontmatter), without writing anything; without `.rapid-os/` the state is empty and `next` returns `choose_stack`. A broken catalog sidecar or question bank is `RAPID1401`; an invalid `rapid setup` subcommand, key or value (including a missing subcommand) is `RAPID1413`.

### Commands that write

They create `.rapid-os/` and `setup.json` when they do not exist, write atomically, and print the next action: with `--json` stdout carries the action object alone (progress goes to stderr); without it, a summary line and the same lines as `next`. An expected failure prints a `RAPIDxxxx` code on stderr and exits 1 without a traceback and without writing.

- `set <key> <value>`: records one decision in `setup.json`; the standards are written by `finish`.
  - `stack <id> [--component frontend|backend|mobile|baas|docs] [--decided-by person|agent]`: `--decided-by agent` records that the person delegated the decision (default `person`; other keys refuse the flag with `RAPID1413`); each stack of `setup.json` carries `decided_by`, `rapid setup show` marks the agent's with `(agente)` and `tech-stack.md` says it is not a confirmed decision. A stack of the catalog or a template without sidecar. A stack that covers several components (`nextjs`, `nuxt`, `sveltekit`, `ruby-rails`, `python-django`, `php-laravel`) fills all the ones the topology asks for; `--component` limits it to one (`RAPID1413` when the stack cannot fill it). The ids of before the component catalog are accepted (`python-api` fills `backend` with `python-fastapi`; `python-ai` and `nodejs-ai` also set `ai` to `yes`; `web-modern` fills `frontend` and `backend` with `nextjs`; `frontend-creative` fills `frontend` with `react-vite` and its creative profile) and the output says so in `notes[]`. Unknown or `custom` is `RAPID1413`. If the topology already chosen does not fit the new stack, it is left undecided again and `next` asks for it; the note `Topology '<id>' does not fit stack '<id>'; it is undecided again.` goes to stderr and, with `--json`, to an optional `notes[]` field of the output (omitted when there are no notes).
  - `topology <id>`: `RAPID1413` when unknown; `RAPID1402` when it is incompatible with the stack already chosen.
  - `ai <yes|no>`: Does the product use models or agents? The `choose_ai` action (after archetype selection) includes a question such as *Will the product use AI models or agents (for example, an assistant that replies over WhatsApp)?*, `options`, and `command`. With `yes`, `standards/security.md` includes the AI section. Legacy IDs `python-ai` and `nodejs-ai` set this to `yes` automatically (a later `no` only prints a note). A `setup.json` without this field is undecided until setup finishes, then treated as `no`. After setup is complete, `set ai` applies immediately and keeps a `.bak` of `security.md`. Anything other than yes or no returns `RAPID1413`.
  - `archetype <prototype|mvp|corporate>` (`prototype` marks every pending document except the brief as skipped, and the brief becomes the hypothesis; see [Prototypes and hackathons](guides/prototype.md)), `agents <id,id>` (ids of `rapid shortcuts`: `cursor`, `claude`, `antigravity`, `vscode`, `codex`) and `test-command '<cmd>'` (`none` records that the project has no test command). Any other key or value is `RAPID1413`.
- `stack --custom --file <path|->`: for a stack outside the catalog, the agent writes the `tech-stack.md` and sends it here. It must have a `Runtime`, a `Framework` and a `Testing` section (a `## ` heading or a `- **Name:**` line; `RAPID1409` otherwise). It is written to `.rapid-os/standards/tech-stack.md` (previous file kept as `.bak`) and records `custom` for every component under `stacks`; `finish` does not overwrite it.
- `doc <id> --source provided|drafted --file <path|->`: the harness sends only the **body** (read as UTF-8, `RAPID1424` if it is not); Rapid OS writes `docs/<FILE>.md` with the frontmatter (`rapid-doc`, `source`, `status`, `sha256` of the body) and keeps a `.bak` of the previous file. `provided` (the person wrote or pasted it) is stored as is, with `status: confirmed`, without checking sections or size. `drafted` (the agent wrote it) must carry every required section and fit `max_chars` (`RAPID1403`/`RAPID1404` are a rejection here: exit 1, nothing written) and is saved with `status: draft` until a person confirms it. A draft over a document a person provided, or over a file written by hand, needs `--replace` (`RAPID1405`). The body is stored with `\n` newlines and a final newline; nothing else changes.
- `review --done`: records `drafts_reviewed` in `.rapid-os/setup.json` (an optional field, omitted while false; older files without it read as false) and returns `finish` as the next action. It confirms nothing: any document not explicitly confirmed with `doc <id> --confirm` remains a draft and reaches the agent as an assumption. Confirming a document does not close the review, so several may be confirmed first. If no unconfirmed drafts remain, the command succeeds, changes nothing, and prints `All drafts are confirmed; nothing remains to review` followed by the next action. `review` without `--done` returns `RAPID1413`. A new draft (`doc --source drafted`) or `--reopen` makes review pending again. `rapid setup finish` with pending review returns `RAPID1407`, like any unresolved decision.
- `research <id> --source <url> --date YYYY-MM-DD --result matches|differs` (H-37): records what the agent checked online about an option of the catalog before the person decided: a stack (`--subject stack`, the default), a service engine (`--subject service`, e.g. `postgresql`) or a data access option (`--subject data_access`, e.g. `sqlalchemy-async`). `--source` is the official source (https only), `--date` the day it was checked (a real date, not in the future) and `--result` whether the catalog matches it; `differs` needs `--note` with what the source says. `--component` says which component it was checked for; a record without it covers the option wherever it was decided. Anything else (an id the catalog does not have, an `http` URL...) is `RAPID1413`. It only records: no decision changes or reopens, and with `differs` the note goes to `notes[]` so the agent tells the person. A second record of the same option (subject, id and component) replaces the first. The records are kept in the optional `research[]` of `setup.json` (`subject`, `id`, `component`, `source`, `checked`, `result`, `note`), omitted while empty, so a `setup.json` of an earlier version loads as before. `tech-stack.md` ends with a `## Verification` section: one line per decided stack, service and data access option, with its source and date, or `not verified` and the date the catalog was checked. Once the onboarding is finished, `research` rewrites only that section (the rest of the file is kept, with a copy in `.rapid-os/backups/`); a file the person wrote is not touched while nothing was checked. A `tech-stack.md` written before the files were in English has the section as `## Verificación`: `research` replaces it with the English one.
- `doc <id> --skip | --confirm | --reopen`: `--skip` records that the document is not needed (`RAPID1413` if the file is already written: Rapid OS never deletes it). `--confirm` is the person's confirmation of a draft: it changes only `status` in the frontmatter, never the body. `--reopen` returns a skipped document to `pending`, or a confirmed draft to `draft`.
- `doc business --from-legacy`: imports `.rapid-os/standards/business.md` as `docs/BUSINESS_RULES.md` with `source: provided` (backup of any existing file; the original is not deleted). `--replace` allows importing over an existing file.
- The frontmatter of the document is the source of truth for `status`/`confirmed`; `setup.json` is updated in the same operation and never contradicts it. Every `doc` write (`provided`, `drafted`, `--confirm`, `--skip`, `--reopen`, `--from-legacy`) regenerates the agent files (`CLAUDE.md`, `.cursorrules`, ...) when the project already has standards and agents in its config; otherwise `finish` does it.
- `finish` also gives the project a git repository when it is not inside one (a parent repository counts: it never nests): `git init` plus `git symbolic-ref HEAD refs/heads/<branch>` before the first commit, where `<branch>` is always `main` (any `init.defaultBranch` of the machine, such as Git for Windows' `master`, is ignored). It makes no commit and prints `Git repository created on the branch main (Rapid OS observes the changes with git)`. Without git installed it only warns (`Install git: ...`) and the onboarding finishes. When git refuses the folder (`detected dubious ownership`) it does not run `git init`: it warns with the `git config` command that adds the folder to git's `safe.directory` list (the exact command is in `docs/troubleshooting/diagnostics.md`), using the path git prints; `rapid start` fails with `RAPID1416` and the same command, and `rapid finish` names the cause in `unverified_reason`. `rapid init` does the same, before updating `.gitignore`. The check runs on every `rapid setup finish`, not only the first one, so it is also the repair for a project whose `.git` was removed afterwards (`RAPID1416` suggests it). Decisions worth knowing: a `init.defaultBranch` that is not a valid branch name falls back to `main`; the creation note goes to stdout (stderr with `--json`) and is printed once, because later runs find the repository already there; and `rapid start --resume` does not repeat the git check, since the run already exists and `rapid finish` explains an UNVERIFIED caused by missing git.
- `set architecture-style layered|modular`: how the code is organized. Only the person changes it, in their own terminal (`RAPID1310` otherwise; the hooks deny it to the agent). It rewrites `architecture.json` and `architecture.md` in that style (previous copies as `.bak`), records a `decision` note and does not reopen the onboarding. A prototype stays `layered` (`RAPID1461`). After `modular`, a `refactor` run moves the code; its `gate.architecture` checks the new rule. Leaving `prototype` (with `rapid prototype graduate` or `set archetype`) keeps `layered`; `rapid doctor` notes it with `RAPID1462` (INFO).
- `set archetype <id>` and the governance: once a prototype had an exploration session (open or closed), it leaves `prototype` only with `rapid prototype graduate` (`RAPID1461` for `set archetype mvp|corporate`), so `GRADUATION.md` is written and the skipped documents are asked for again; before any session the archetype can still be corrected. Turning an `mvp` or `corporate` project whose onboarding already finished into a `prototype` drops the human approvals, so only the person does it, in their own terminal (`RAPID1310` otherwise). The first onboarding may choose `prototype` freely, and moving between `mvp` and `corporate` is unchanged. `rapid init` over an existing project follows the same rules.
- `set archetype <id> --refresh`: regenerates `standards/security.md` (the security baseline at the archetype's level: MVP is OWASP ASVS 5.0.0 L1, Corporate is L2 plus SLSA Build L2, Prototype is the baseline as practice plus a floor with no ASVS level, and `RAPID1421` does not apply to it) and `standards/coding-rules.md` from the current templates, keeps the previous copies as `.bak` in `.rapid-os/backups/` (the 5 most recent per file) and rebuilds the agent files. It is how a project initialized before the baseline gets it (`rapid doctor` suggests it with `RAPID1421`). `--refresh` goes only with `archetype` (`RAPID1413` otherwise). Without `--refresh`, a `security.md` that Rapid OS did not write is never rewritten.
- `ci [--regenerate]`: lists the security workflows of the project (`.github/workflows/rapid-security-<language>.yml`, one per language of its stacks) with their state: `current`, `outdated` (written by an earlier version and not edited since: its `# rapid-os-ci:` stamp matches, or it is one of the workflows 3.2.0rc1 to rc3 wrote), `edited` or `missing`. Read-only. `--regenerate` writes what this version generates: an outdated workflow is replaced (the previous copy goes to `.rapid-os/backups/`), a missing one is written, and an edited one is never overwritten: the new one goes beside it as `<file>.new`. `--json` gives `workflows[]` (`file`, `language`, `status`, and with `--regenerate` `action`: `unchanged`, `replaced`, `written` or `new`, and `written`). The jobs that read a manifest or a lockfile run in the folder of each component (`backend/`, `frontend/` with `fullstack-separated`; the root otherwise). See [the security baseline](concepts/security-baseline.md#what-the-dependencies-job-audits-per-component).
- `standards [--regenerate]` (H-79): lists the standards Rapid OS writes from templates (`.rapid-os/standards/security.md` and `coding-rules.md`) with their state: `current`, `outdated` (written by an earlier version and not edited since: its last line, `<!-- rapid-os-standard: <name> sha256=<digest> -->`, still matches the body), `edited` (stamped, changed by the person), `unstamped` (no stamp, but already the body this version writes: `--regenerate` only adds the stamp, action `stamped`), `unmarked` (no stamp and another body: written before 3.2.0rc5, or by the person) or `missing`. Read-only. `--regenerate` writes what this version generates: an outdated standard is replaced (the previous copy goes to `.rapid-os/backups/`), a missing one is written, and an edited or unmarked one is never overwritten: the new one goes beside it as `<file>.new`; after renaming it, run the command again so the agent files take it (`rapid doctor` reports a `.new` left beside a standard, info `RAPID1444`). Then it regenerates the agent files (`AGENTS.md`, `CLAUDE.md`...) like `setup finish`. `--json` gives `standards[]` (`file`, `status`, and with `--regenerate` `action`: `unchanged`, `replaced`, `written`, `stamped` or `new`, and `written`). The stamp is an HTML comment that the agent files leave out. See [the security baseline](concepts/security-baseline.md#bringing-the-standards-of-an-existing-project-up-to-date).
- `finish` also writes one workflow per language, `.github/workflows/rapid-security-<language>.yml` named `rapid-security-<language>` (its jobs that read a manifest or a lockfile run in the folder of each component) (from `templates/ci/<python|typescript>-security.yml`: gitleaks, semgrep with OWASP Top 10 rules, bandit or `pip-audit`/`npm audit`, and Corporate SBOM and signed provenance; all actions pinned by full SHA) when the repository is empty and has no such workflow. It never overwrites an existing one. It prints `Rapid OS added this workflow; review it before the first commit: <path>`; with `--json`, the payload includes `added_files[]` (`file`, `note`), and `review_drafts` reports `planned_files[]` beforehand. See `docs/concepts/security-baseline.md`.
- `finish` writes a `.gitignore` entry for what each decided stack generates or installs (`stacks[].gitignore` in the sidecar: `node_modules/`, `.next/`, `.venv/`...) on top of the session and scratch entries; it only appends what is missing to an existing `.gitignore` and never creates one (the services of an empty repository do write one for `.env`, and the stack entries are added to it). A Python stack's `tech-stack.md` states the Python version (`.python-version`, `requires-python` or, failing both, the interpreter that runs Rapid OS) and where it came from. A frontend next to a separate backend declares no database, and with `ai` on the orchestration library is left as a decision. When `claude` is among the agents it also installs the Claude Code hooks in the project's `.claude/settings.json` (and says so) without copying the `/rapid-*` skills, which are installed once for the user with `rapid shortcuts install --global --harness claude`.
- `show` prints each drafted document as `drafted (draft)` or `drafted (confirmed)`. `rapid setup doc <id> --confirm` and `--reopen` change only the status: the previous file goes to `.rapid-os/backups/`, never to `docs/<name>.md.<n>.bak` (writing new content with `--replace` still keeps its copy beside the document, since it can be what a person wrote).
- `finish`: `RAPID1407` while a decision is still open. Otherwise it copies the stack, topology, archetype and security standards to `.rapid-os/standards/` (a standard that already expresses the decision on disk is left untouched), saves `.rapid-os/config.json` (`tools` and `test_command`, other keys kept), rebuilds the agent files, adds the missing lines (`.rapid-os/session.json`, `.rapid-os/scratch/`, `.rapid-os/backups/`, `__pycache__/`, `*.pyc`, `.pytest_cache/`) to an existing `.gitignore` (it never creates one), marks `finished` and returns `done`. Unconfirmed drafts do not block it; they are listed in `unconfirmed_docs[]`. The decisions nobody checked online with `rapid setup research` do not block it either: `--json` lists them in the optional `unverified[]` (`subject`, `id`, `component`), omitted when there are none, and the text output says so in a `NOTE`. Running it again changes nothing. A later `set` reopens it.

`rapid validate` keeps reporting the documents: `RAPID1403`/`RAPID1404` stay warnings there (a document edited by hand) and each unconfirmed draft gives one `RAPID1408`.

---

## Complete Diagnostic Code Reference (`RAPIDxxx`)

| Code Range | Domain | Summary |
| :--- | :--- | :--- |
| `TEMPLATE001–003`, `CONFIG001–004`, `STD001–004`, `TOOL001–002`, `ARCH001`, `CTX001–002`, `ENV001`, `MCP001–013` | Legacy / Core Project & MCP | Templates, `.rapid-os/config.json`, `.rapid-os/standards/`, stack/topology consistency, optional `npx` check, and MCP server configuration warnings/errors. |
| `RAPID600–RAPID604` | Phase 1 — Project Intelligence | `.rapid-os/project.json` snapshot validity (`RAPID600` INFO, `RAPID601` invalid JSON, `RAPID602` unreadable, `RAPID603` schema version, `RAPID604` corrupt fact/evidence). |
| `RAPID700–RAPID705` | Phase 2 — Context Compiler | Context compilation (`RAPID700` INFO, `RAPID701` missing required source, `RAPID702` budget exceeded by required sources, `RAPID703` conflict warning, `RAPID704` invalid source/snapshot, `RAPID705` invalid request). |
| `RAPID800–RAPID809` | Phase 3 — Spec Registry | `.rapid-os/specs/` integrity (`RAPID800` INFO, `RAPID801` invalid `spec.json`, `RAPID802` missing revision history, `RAPID803` invalid `revision.json`, `RAPID804` markdown artifact drift, `RAPID805` lifecycle error, `RAPID806` identity error, `RAPID807` not found, `RAPID808` unsafe path, `RAPID809` unreferenced revision warning). |
| `RAPID1000–RAPID1014` | Phase 4 — Execution Policy & Runs | `.rapid-os/policy.json` and `.rapid-os/runs/` (`RAPID1000` INFO, `RAPID1001` invalid `run.json`, `RAPID1002` invalid `contract.json`, `RAPID1003` spec binding mismatch, `RAPID1004` context snapshot mismatch, `RAPID1005` invalid policy, `RAPID1006` policy violation/downgrade, `RAPID1007` run identity/not found, `RAPID1008` unsafe path, `RAPID1009` invalid run transition, `RAPID1010` invalid task transition, `RAPID1011` state history gap/warning, `RAPID1012` invalid `RunState` or transition history, `RAPID1013` invalid gate transition/waiver, `RAPID1014` phase boundary precondition failure). |
| `RAPID1100–RAPID1112` | Phase 5 — Harness Capability Registry | `.rapid-os/harnesses/` and `.rapid-os/capabilities.lock` (`RAPID1100` INFO, `RAPID1101` invalid capability ID, `RAPID1102` invalid `HarnessProfile`, `RAPID1103` profile not found, `RAPID1104` invalid harness ID, `RAPID1105` unsafe path, `RAPID1106` invalid capability support, `RAPID1107` invalid requirement, `RAPID1108` invalid resolution, `RAPID1109` resolution digest mismatch, `RAPID1110` incompatible/unresolved harness under `--require-compatible`, `RAPID1111` invalid/missing lock, `RAPID1112` stale lock warning). |
| `RAPID1200–RAPID1211` | Phase 6 — Evidence Engine | `.rapid-os/evidence/` (`RAPID1200` INFO, `RAPID1201` invalid evidence ID, `RAPID1202` invalid `RunEvidence` schema/digest, `RAPID1203` Run/Contract/State/producer binding mismatch, `RAPID1204` unsafe path, `RAPID1205` copied artifact missing/SHA-256/size mismatch, `RAPID1206` invalid payload, `RAPID1207` invalid task/gate/capability reference, `RAPID1208` sequence gap/duplicate, `RAPID1209` trailing crash-orphan artifact directory warning, `RAPID1210` evidence not found, `RAPID1211` append-only overwrite or unresolved crash-orphan block; in runs of ruleset 4, `RAPID1452` when a record does not chain to the one before it). |
| `RAPID1220–RAPID1229` | Phase 6 — Behavioral Evals | `.rapid-os/evals/` (`RAPID1220` INFO, `RAPID1221` invalid `EvaluationReport` schema, `RAPID1222` report digest mismatch, `RAPID1223` binding or semantic replay mismatch, `RAPID1224` unsafe path, `RAPID1225` `UNVERIFIED` under `--require-pass`, `RAPID1226` `FAIL` under `--require-pass`, `RAPID1227` stale report warning, `RAPID1228` report not found, `RAPID1229` append-only overwrite violation). |
| `RAPID1300–RAPID1349` | Intent layer (porcelain), shortcuts and hooks | Session and run (`RAPID1300` harness fallback, `RAPID1301` missing `test_command`, `RAPID1302` interactive input required, `RAPID1303` playbook, `RAPID1304`–`RAPID1309` session, tasks and project state), approval guard (`RAPID1310`, `RAPID1330`–`RAPID1336`), shortcuts (`RAPID1311`–`RAPID1319`, `RAPID1321`), `rapid check --expect fail` (`RAPID1320`) and Claude Code hooks (`RAPID1337`–`RAPID1339`). Hardening findings use `RAPID1343`, and shortcuts installed in another language `RAPID1344`. See the [diagnostics catalog](troubleshooting/diagnostics.md) for every code. |
| `RAPID1400–RAPID1429` | Catalog, onboarding and architecture | Stack/topology sidecars and setup state (`RAPID1400` informational "valid setup" of `rapid validate`, `RAPID1401` invalid catalog sidecar or question bank, `RAPID1402` stack and topology incompatible, `RAPID1403`/`RAPID1404` drafted document missing a section or over its size (a warning in `validate`, a rejection in `rapid setup doc`), `RAPID1405` a draft over a document a person provided, `RAPID1406` invalid `.rapid-os/setup.json`, `RAPID1407` `rapid setup finish` with decisions left, `RAPID1408` unconfirmed draft, `RAPID1409` custom stack without Runtime/Framework/Testing, `RAPID1410` `standards/business.md` differs from `docs/BUSINESS_RULES.md`, `RAPID1412` template without a sidecar, `RAPID1413` invalid `rapid setup` subcommand, key or value (also `rapid shortcuts` with an unsupported `--global` or an unknown `--only`), `RAPID1414` `rapid` not on the `PATH` while shortcuts or hooks are installed, `RAPID1415` text that lost its accents or `ñ` (`?` between letters) in `rapid setup doc`, `rapid start <mode> --spec-file`, `rapid spec create` or `rapid spec revise`, `RAPID1416` `rapid start` in a folder that is not a git repository). See `docs/troubleshooting/diagnostics.md`., `RAPID1420` a violation of the architecture rule found by `rapid arch check` (or an unreadable `architecture.json`)), `RAPID1421` `security.md` without OWASP ASVS (warning of `rapid doctor`), `RAPID1417` a command that writes state run from the home folder, where `.rapid-os` is the Rapid OS installation and not a project (nothing is written; `rapid doctor` says "You are not in a project" instead), `RAPID1424` text from `--file`/`--spec-file`/stdin that is not valid UTF-8 (nothing is stored), `RAPID1425` a saved spec or onboarding document with UTF-8 read as cp1252 (warning of `rapid doctor`), `RAPID1426` `test_command` that cannot be run (warning of `rapid doctor` and `rapid start`), `RAPID1427` an agent file edited by hand that `rapid setup` regenerates (warning; the copy goes to `.rapid-os/backups/`), `RAPID1423` the code changed after the last `gate.tests` check (`rapid approve` / `rapid finish` refuse, `rapid next` asks for a new check), `RAPID1422` `rapid finish` found, on the final state of the code, a violation of the architecture rule that `gate.architecture` had not seen (no `PASS`, exit 1, the run stays open)) |
