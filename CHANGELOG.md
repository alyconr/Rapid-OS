# Changelog

All notable changes to **Rapid OS** are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Documentation

- Added a [contributor guide](CONTRIBUTING.md#your-first-contribution), review ownership, [four community proposals and eight draft tasks](.github/distribution/README.md), and a [booking benchmark](benchmarks/booking-idempotency/README.md) with reproducible controls. Comparative results are pending.
- Updated the lab catalog and the English and Spanish documentation workflow. Added the Spanish translation of the historical 3.2.0.dev0 audit.

---

## [3.18.0] - 2026-12-23

### Added

- `rapid arch suggest --level basic|standard|strict` proposes design rules by enforcement level. `basic` keeps the domain free of framework and persistence libraries, `standard` (the default and the previous behavior) also checks application imports, and `strict` also limits application classes other than ports to one public method. Changing the level replaces only generated rules. The onboarding offers the levels before `rapid setup finish`, and the person still activates the rules in their terminal.
- FastAPI design rules for three more patterns. `unit-of-work` requires commit and rollback through the injected unit of work, rejects persistence imports and needs a pytest case that commits through a substitute. `cqrs` checks the query side: a read port without write operations, no write calls and a returned result, exercised through a substitute. `value-object` requires a frozen dataclass or frozen pydantic model with immutable field types, validation that raises and no methods that modify the instance. With `scope`, one rule covers a whole value object folder. See the [release notes](docs/release-v3.18.0.md).

### Fixed

- The `single-responsibility` layer check no longer flags ports, so a port with several operations can live in an application layer under the `strict` level. Ports are Python classes that inherit directly from `Protocol`, Python ABCs whose public methods are all abstract, Java interfaces, and Java or TypeScript abstract classes whose public methods are all abstract.

### Documentation

- The design CI guide covers every backend that supports design rules and the analyzers it needs. `RAPID1420` in the diagnostics catalog explains design rule findings, the capabilities table lists the design features of 3.16 and 3.17, and the CLI reference documents `rapid setup set design-rules` and the onboarding's `design_catalog`.

---

## [3.17.0] - 2026-12-23

### Added

- Named custom design constraints on imports, calls and methods.
- Compiler-based layer and custom checks for TypeScript, JavaScript and Java, plus Django support for these rules in Python.
- FastAPI Adapter and Decorator verification with observed pytest interactions.
- `rapid arch suggest` previews a policy with coverage and findings before activation. See the [release notes](docs/release-v3.17.0.md).

---

## [3.16.0] - 2026-12-22

### Added

- Python/FastAPI projects can require design rules for layers, dependency injection and patterns at task completion and final verification. See the [release notes](docs/release-v3.16.0.md).
- Named pytest cases record the interactions they exercise. Run contracts protect existing selectors, scoped symbols and test statements.
- `rapid arch ci --base-dir` verifies changes against a separate trusted base. Install the optional GitHub Actions workflow with `rapid setup ci --design`.

### Fixed

- The Pi lab prints a shell-quoted `cd` command on Linux and macOS and keeps `Set-Location` for Windows PowerShell.

### Documentation

- The Pi guide and lab now cover Bash on Linux, Zsh on macOS and PowerShell on Windows in both languages. The dashboard CI matrix includes macOS for Pi 1.10.0 and 1.4.0.

- The Pi page starts with the requirements, how to install Pi, a quick start from an empty project to the first approval and a reference of every command, in the terminal and inside Pi.
- The Comprehend guide says what `/rapid-comprehend` is, how to install and invoke it in each of the seven agents, what a request accepts and how to fix common problems. Its sidebar entry reads `Comprehend (/rapid-comprehend)`.

---

## [3.15.0] - 2026-12-21

Follow a run in Pi, review the evidence and learn to explain a change with Comprehend. See the [release notes](docs/release-v3.15.0.md).

### Added

- Pi can prepare guided and interview reviews from Actions, recover interrupted Comprehend requests on the same branch and show reported progress and exports. Reviews can target a commit or exploration and produce offline HTML or a Markdown study guide on request.
- New shortcut `/rapid-comprehend`, for every harness (12 shortcuts). It asks how you would build each part, compares your design with the real code, tells recorded reasons from inferred ones and draws diagrams, in the chat or in a page for the browser. It has an interview mode and also works in legacy and open source repositories that do not use Rapid OS. Read-only: it never approves or counts as evidence. `/rapid-approve` suggests it.
- The `feature`, `bugfix`, `refactor` and `hardening` runs ask the agent to record design decisions and the discarded alternative with `rapid note decision`. A note written during a run carries its id and the files of its worktree.
- `rapid note` during a run no longer asks for a new `rapid check` or approval, and no longer makes `rapid finish --merge` refuse the merge. A `JOURNAL.md` that Rapid OS did not write is no longer overwritten.
- Pi 1.10.0 is the dashboard reference, with Pi 1.4.0 compatibility checks on Windows and Linux. Explore retains its journal, outcome and observed usage after closure. Settings shows CLI paths for diagnosing an incompatible installation. New Bugfix closures retain the result of checking the declared file.
- Project setup discovers installed Ponytail skills and CodeGraph, prepares a local index and scopes agent rules for all seven engineering modes. `rapid extras use <extra> --off` stays in effect across setup.
- Optional, project-local Pi dashboard (`rapid pi ui install`, then `/rapid`) in English and Spanish, for the seven modes. Eight views show progress, gates, quality, evidence, the actions of the current state and a closing summary after `rapid finish`. It refreshes by itself when another terminal changes the run, and never approves a gate. The existing hooks remain independent.
- The dashboard measures the Pi session and the current run separately, says when a run was only partly observed, and warns progressively about the context window and an optional token budget.
- `rapid status --json --full` returns one read-only snapshot with spec details, test strength, test counts, the Git branch and the next action. Finished, cancelled and failed runs keep their data.

### Fixed

- Removing a CodeGraph registration keeps the CLI without reactivating automatic rules. Setup preserves shared rules when local tools are missing or indexing fails. Linked worktrees reuse the main checkout's index.
- `rapid init` respects the answer to the `.gitignore` prompt when syncing extras.
- Pi keeps the previous verdict when another story is available. A finished run without a verdict no longer appears as a success.
- Changes to a project-owned `JOURNAL.md` after approval block closure. Rapid preserves manual edits to a generated journal.

---

## [3.14.0] - 2026-12-13

Rapid OS adds desktop applications and selective test-driven development for exploration. See the [release notes](docs/release-v3.14.0.md).

### Added

- Explore sessions record the selected testing strategy and test files observed. Advisory TDD warnings, demo reports and graduation inventories distinguish edits from execution.
- Desktop setup and architecture for Tauri, Electron and PySide6 across five topologies. Three runnable examples exercise the native packaging recipes for Windows, macOS and Linux. People retain control of signing and distribution.

### Upgrading from 3.13.x

- Install `v3.14.0` and run `rapid shortcuts install` in existing projects to refresh the agent instructions. Use `--global` for global shortcuts.
- Existing projects and exploration sessions need no migration. Direct `rapid explore start` calls default to `off`. Use `--testing tdd` to opt into advisory checks in automation.

---

## [3.13.0] - 2026-12-12

Minor release (git tag `v3.13.0`, version `3.13.0`). Hardens test strength before human approval natively with Ruleset 7 (`rule.gate.test_strength.v3`) using only the Python standard library and Git, adds the revamped documentation portal with four new pain-driven adoption labs, and introduces open community governance, roadmap, RFC process, and GitHub Discussions.

### Upgrading from 3.12.x
- Reinstall with the official installer from tag `v3.13.0` (or `pip install --upgrade git+https://github.com/alyconr/Rapid-OS.git@v3.13.0`) and verify `rapid --version` prints `Rapid OS 3.13.0`.
- Existing runs created under 3.9–3.12 keep `ruleset_version: 6` and replay identically; no `.rapid-os/` migration is required.
- New `feature`, `bugfix`, and `hardening` runs record `ruleset_version: 7` (`rule.gate.test_strength.v3`): tautological assertions, commented-out assertions, dead assertions after an unconditional top-level `return`, assertionless `fails_to_load` files, and hollow per-case acceptance criteria block with `RAPID1467`; uncovered changed production files surface as `[!]` warnings in `rapid check`, `rapid next`, and `rapid approve`.

### Added
- **Hardened test strength before human approval (`ruleset_version: 7`, `rule.gate.test_strength.v3`).** Closes concrete static and dynamic loopholes in `rapid check --gate gate.tests` using only the Python standard library and Git, with zero external binary dependencies:
  - **Comment-safe static analysis & early-return truncation:** Strips `#`, `//`, and `/* ... */` comments (preserving string literals, Rust `#[test]`/`#[ignore]`, and Swift `#expect`/`#require`) before scanning assertions, skips, and test definitions, so commenting out an assertion counts as removing it. Truncates dead assertions after an unconditional top-level `return` inside a test body while preserving guarded `if ...: return` blocks.
  - **Tautology and assertionless-load blocks (`RAPID1467`):** Tautological assertions (`assert True`, `assert 1 == 1`, `assertEqual(1, 1)`, `expect(true).toBe(true)`, `assert_eq!(1, 1)`, `XCTAssertTrue(true)`…) are excluded from real assertions and block as `tautology_assertions` (full file for new test files, added lines only for modified existing files). Test files that only fail to load on the baseline (`fails_to_load`) now require at least one real assertion overall and per AC-naming test case, or block as `no_assertions_on_load`. Rulesets 5 and 6 ignore these new kinds so historical semantic replay remains immutable.
  - **Per-case AC attribution:** `parse_failed_tests()` extracts failing test case names from `pytest`, `unittest`, `vitest`, `jest`, `go test -v`, and `cargo test`. Inside a failing test file, an acceptance criterion named only by baseline-passing cases becomes `hollow` (`hollow_cases`, `RAPID1467` block) if none of those cases has a real comparing assertion, or stays `proved` with a transparent `baseline_passed` notice when a real comparing guard assertion exists.
  - **Selective per-file production revert (`uncovered_files`, non-blocking `[!]` warning):** When a run modifies 2 to 8 non-comment production code files and the baseline run takes ≤ 15 seconds (60-second total budget), Rapid OS reverts each changed production file one by one in the temporary worktree and flags any file whose changes can be reverted without failing tests in `rapid check`, `rapid next`, and `rapid approve`.
  - **`business_rules` in approval handover:** When a spec revision defines `business_rules`, both `rapid next` (text and `action.business_rules` in `--json`) and `rapid approve` display them alongside the acceptance criteria before confirmation.
  - **External git diff isolation:** `run_git()` injects `--no-ext-diff` on `git diff` commands so user-configured external diff drivers cannot break unified-diff parsing.

### Documentation
- **Community governance, roadmap, RFC process, and Discussions readiness.**
  - Added [GOVERNANCE.md](GOVERNANCE.md), [MAINTAINERS.md](MAINTAINERS.md) (open path for new triagers and maintainers), [ROADMAP.md](ROADMAP.md) (highlighting additional harnesses, CI/monorepo improvements, new behavioral evaluation rules, and explicit non-goals), and the lightweight [RFC process](rfcs/README.md) (`rfcs/0000-template.md`, `.github/ISSUE_TEMPLATE/rfc.yml`).
  - Enabled GitHub Discussions on `alyconr/Rapid-OS` and linked it alongside the governance docs from [README.md](README.md), [CONTRIBUTING.md](CONTRIBUTING.md), and `.github/ISSUE_TEMPLATE/config.yml`.
  - Updated `.github/ISSUE_TEMPLATE/bug_report.yml` (all 7 harnesses including `OpenCode` and `Pi`) and `.github/ISSUE_TEMPLATE/feature_request.yml` (added `deploy` and `prototype / explore`), and refreshed [SECURITY.md](SECURITY.md) Layer 3 for Ruleset 7 test-strength controls.
  - Extended `tests/test_release_hygiene.py::CommunityFilesTests` to enforce the new community files and templates.
- Updated [Test strength](docs/guides/test-strength.md), [Behavioral Evaluations](docs/cookbooks/behavioral-evaluations.md), [Orchestration Architecture](docs/architecture/orchestration.md), [CLI Reference](docs/cli.md), [What Rapid OS 3.12 does](docs/concepts/capabilities.md), [The trust model](docs/concepts/trust-model.md), and [Product Limits and Boundaries](docs/concepts/product-boundaries.md) (EN and ES) to document Ruleset 7 (`rule.gate.test_strength.v3`), per-case AC attribution, selective per-file revert `[!]` warnings, `business_rules` in approval handover, and `--no-ext-diff`.
- **Sweep for stale pre-3.12 content, expanded use cases, and 7-harness comparison (EN and ES).**
  - [Use Cases](docs/guides/use-cases.md) now covers the 3.3–3.12 workflows (mixed-agent teams across all 7 harnesses, prototypes that graduate to MVP, preparing deployments without deploying, and mobile apps), each linked to its lab or guide.
  - [Coding Harness Integrations](docs/integrations/index.md) opens with a 7-harness comparison table (shortcut folder, prefix, hooks, stop hook, trust step) linking to [The trust model](docs/concepts/trust-model.md).
  - Updated stale 5-agent lists, shortcut counts (11 including `rapid-explore`), inline context-command and `--hooks` notes, `RAPID1310`/`RAPID1311`/`RAPID1321` diagnostics, dynamic `--spec` context budget notes, and "Rapid OS v3" current-product intros across `docs/` and its Spanish mirror, leaving historical release notes and audits untouched.
- **Four labs that show the pains Rapid OS solves.** Each one has the pain it shows, the shortcut route, and checkpoints with the output and the `RAPID` codes the person should see. Each was reproduced through the CLI before it was written:
  - [Catch the Agent](docs/tutorials/catch-the-agent-lab.md): the person plays a lazy agent. A hollow test and a weakened test block the run (`RAPID1467`), the agent's own approval is refused (`RAPID1310`), and an edited evidence record is caught (`RAPID1202`).
  - [Adopt Rapid OS in an Existing Project](docs/tutorials/existing-project-lab.md): `rapid scan` reads without writing, onboarding leaves the business code untouched, and a reported bug is fixed with a test that reproduces it.
  - [From Prototype to MVP](docs/tutorials/prototype-lab.md): explore a hypothesis, keep the journal, write `DEMO.md`, and graduate the project in your own terminal.
  - [Prepare a Deployment](docs/tutorials/deploy-lab.md): `rapid deploy recommend`, then a verified `Dockerfile` and a keyless pipeline with an approval before production. Nothing is deployed.
- The examples are in `examples/{catch-the-agent,existing-project,prototype,deploy}-lab`, Python standard library only. Installations of 3.12.0 do not have them yet; each lab says how to get them from the repository.
- `tests/test_catch_the_agent_lab.py` drives the Catch the Agent starter through the CLI and checks every checkpoint of the lab.
- **Adoption path.** [Next steps](docs/getting-started/next-steps.md) becomes the adoption path. It has a first day alone, a first week on your own repository, a team rollout and special tracks, and each step says what you should see.
- The labs index groups the labs in two tracks: the five mode labs, and the four labs that show a pain. The README "Learn" table and the portal home link the new labs.
- **The conceptual architecture in one page.** New [How Rapid OS works](docs/concepts/how-it-works.md):
  - who does what (you, your agent, Rapid OS);
  - the three layers: shortcuts and hooks, porcelain, plumbing;
  - a run step by step;
  - the chain of checks behind a verdict;
  - where the state lives;
  - what runs where.

  The diagrams are text, like the rest of the portal.
- **The trust model in one page.** New [The trust model](docs/concepts/trust-model.md):
  - what each of the seven harnesses enforces (the table of the README);
  - the three layers of `SECURITY.md`, each with what it does not protect;
  - what a team should set up.

  The README and "What Rapid OS 3.12 does" link to it.
- **A sidebar organized by what a reader needs next.** "Start Here", "Installation", "Getting Started" and "Hands-on Labs" stay open. "Work With Your Agent", "Concepts in Depth", "Guides for Teams" and "Reference and Advanced Mode" are collapsed, and the release notes, audits and documentation runbooks moved to "Project History". No page changed its URL.
- "What is Rapid OS", "Core concepts" and "Getting Started" name the seven harnesses and point to the new pages.
- **The README and the portal say what Rapid OS 3.12 solves.** The README led with a v3.1.0 status table, the v2 diagram, the legacy commands (`rapid scope`, `rapid refine`, `rapid vision`) and a copy of the CLI reference. It is now about a quarter of the length:
  - the problems Rapid OS solves, each with what you see when it acts;
  - a diagram of who does what (you, the agent, Rapid OS, `.rapid-os/` and Git);
  - what 3.12 brings, and an adoption path through the labs.

  The per-harness guarantees, the stable `v3.12.0` installation and the porcelain verbs stay. The rest lives in the portal: the per-editor files of `rapid mcp` moved to the [CLI reference](docs/cli.md#rapid-mcp). The old README anchors still resolve.
- New page [What Rapid OS 3.12 does](docs/concepts/capabilities.md): every capability, grouped by the problem it solves, with its command, the release it arrived in and its `RAPIDxxxx` code.
- [Why Rapid OS](docs/concepts/why-rapid-os.md) and the portal home are rewritten:
  - six problems (unproven "done", self-approval, context loss, volatile prompts, scope creep, no record), each with what Rapid OS does and what you see;
  - "Choose your path" cards;
  - a navbar and footer that lead to the labs.

## [3.12.0] - 2026-12-10

Minor release (git tag v3.12.0, version 3.12.0). CLI messages default to English; Spanish can be selected for CLI output, shortcuts, and deployment guides. Newly generated project files use English, and onboarding prompts follow the selected language.

### Upgrading from 3.11.x
- To keep the previous Spanish CLI output, run rapid config language es. RAPID_LANG and the project-level setting still take precedence.
- After changing languages, run rapid shortcuts install again so the installed shortcuts use that language.
- Existing project files are not rewritten automatically. Use rapid setup set archetype <id> --refresh and rapid setup ci --regenerate to refresh the applicable generated files; Rapid OS keeps backups.

### Changed
- **Rapid OS prints in English by default, and in Spanish on request.** The messages of the CLI were in Spanish, which kept international teams out. They now go through a catalog: English by default, Spanish with `rapid config language es` (your user configuration), `rapid config language es --project` (`.rapid-os/config.json`, for the whole project) or `RAPID_LANG=es`, in that order of precedence from the variable down. `rapid doctor` shows the language in effect (`RAPID910`). Error codes, JSON keys and what Rapid OS writes under `.rapid-os/` do not change with the language. This release converts the messages of `rapid_os/cli/main.py`, of the onboarding (`rapid setup`: its actions, notes and errors, `rapid arch check`, the stack questions and the descriptions of the stack catalog, which are now written in English in `templates/` with their Spanish in the catalog) and of the run lifecycle (`rapid start`, `next`, `check`, `task`, `status`, `approve`, `finish`, `abort`: their messages, the `[y/N]` questions, the test strength block, the reproduction check of a bugfix, and the instructions and spec templates of each mode in `templates/modes/`, now in English with their Spanish in the catalog), and also of `rapid deploy` (`recommend`, `scaffold`, `verify` and the deployment plan at the approval, with the profiles and free tiers of `templates/deploy/` now in English), `rapid explore`, `rapid prototype`, `rapid note`, the agent adapters and the architecture rule. The questions ask `[y/N]` and still accept `s`. The `/rapid-*` shortcuts are installed in the language in effect (`templates/shortcuts/en/` and `templates/shortcuts/es/`) and keep it until you install them again; `rapid doctor` warns with `RAPID1344` when the installed ones are those of the other language. After `rapid config language es`, run `rapid shortcuts install` again (with `--global --harness <id>` for the ones in your user folder) to get them in Spanish. The guides printed by rapid deploy --target follow the language in effect. `rapid deploy verify --json` names its checks in English (`no <<…>> placeholders`, `actions pinned by SHA`...); the text output translates them. To keep the Spanish output, run `rapid config language es`. See [Language](docs/cli.md#language).
- **What a run writes under `.rapid-os/` is in English.** The reasons of the eval reports, the test strength and reproduction payloads of the evidence, the scaffold task of a spec and the `<external>/` prefix of the arguments of an accepted test command are now in English whatever the language. Runs, evals and specs written before keep their Spanish texts and are still read: the scaffold task and the recheck of the test strength are recognized in both languages. `rapid status --json` gives an expected failure as `FAIL (expected)` (it was `FAIL (esperado)`). The same goes for the journal: the notes Rapid OS adds itself (`rapid explore end`, `rapid prototype graduate`, a change of architecture style) and the `JOURNAL.md`, `DEMO.md` and `GRADUATION.md` it renders are in English; `JOURNAL.md` is rewritten in English with the next note, and the notes already written keep their text.
- **The files Rapid OS writes into a project are in English.** The standards (`security.md`, `architecture.md`, the `## Verification` section of `tech-stack.md`, the stack descriptions it copies, the BaaS rules), the comments of `compose.yaml` and `.env.example`, the security workflows (`rapid-security-<language>.yml`: job and step names, warnings and summaries), the deployment artifacts of `rapid deploy scaffold` (Terraform, pipelines, Dockerfiles, `wrangler.toml`, `Fastfile`), the agent tools section of the agent files and the notice of an unconfirmed draft no longer depend on the language, and are written in English. The questions of the onboarding documents (brief, business rules, data model, architecture, deployment) are shown in the language in effect, and their section titles are proposed in English first; the Spanish titles are still accepted. A project initialized before keeps its files and is still read as Rapid OS's: the Spanish security baseline (`# SEGURIDAD: BASE OBLIGATORIA`), its `## Seguridad de IA` section, the `## Verificación` section of `tech-stack.md` (rewritten in English the next time `rapid setup research` records something) and the mvp coding rules. `rapid doctor` reports its standards and workflows as written by an earlier version: `rapid setup set archetype <id> --refresh` and `rapid setup ci --regenerate` write the English ones, with a backup.

---

## [3.11.0] - 2026-12-09

Minor release (git tag `v3.11.0`, version `3.11.0`). The installers, the README and the installation docs now point to `v3.11.0`. This is what 3.11 brings:

- **The onboarding asks for the research MCP servers.** `rapid setup` and `/rapid-init` now ask whether the project uses Context7 or Firecrawl, so `rapid mcp` can write them for a project that was not created with `rapid init`.
- **`rapid mcp` writes several editors in one command.** `rapid mcp --ide all` configures every agent of the project that takes MCP servers; `--ide claude,cursor,codex` takes a list.
- **A security policy for what Rapid OS protects today.** `SECURITY.md` supports 3.11.x and describes a threat model in three layers.

### Upgrading from 3.10.x
- Reinstall with `install.ps1` or `install.sh` from the tag `v3.11.0`.
- Run `rapid shortcuts install` again (with `--global` if you installed them that way) to get the new `/rapid-init`.
- Nothing else is required: a `setup.json` written by 3.10 loads as it is, and a project that never answered keeps the tools in its `config.json`.
- See [Upgrade](docs/installation/upgrade.md), section 15.

### Known issues
- The known issues of 3.10.0 still apply.
- `rapid mcp` writes the API keys of Context7, Firecrawl and the databases as placeholders: you fill them in by hand, and it warns about each one.
- `rapid mcp --ide all` with Antigravity writes its global file (`~/.gemini/config/mcp_config.json`), which every project on the machine shares.

### Added
- **The onboarding asks for the research MCP servers.** Only `rapid init` asked for Context7 and Firecrawl, so a project onboarded with `rapid setup` could not get them in `rapid mcp`. `rapid setup set research-tools context7,firecrawl|none` records the answer and writes it into `tools` of `.rapid-os/config.json`. It is optional and never blocks `rapid setup finish`: while unanswered, `choose_agents` and `finish` carry a `research_tools` offer, and `/rapid-init` asks it with the agents.
- **`rapid mcp` writes several editors in one command.** `--ide` takes a comma-separated list (`--ide claude,cursor,codex`) or `all`, the project's agents that take MCP servers. Several editors ask nothing: each takes `--scope`, or its project file (Antigravity, its global one). An editor that fails is reported by name, the others are written, and the command exits 1.

### Changed
- **The security policy describes what Rapid OS has protected since 3.5.** `SECURITY.md` supported 3.2.x and said that the records were not signed and that only Claude Code had hooks. It now supports 3.11.x and has a threat model in three layers, each with what it does not protect: the integrity of the evidence (the chain, `RAPID1452`), the signatures of the approvals (`RAPID1454`), and the execution controls (`RAPID1310`, the hooks of the seven harnesses, the plumbing rules, test strength). A test keeps its supported line on the current minor.

---

## [3.10.0] - 2026-12-09

Minor release (git tag `v3.10.0`, version `3.10.0`). The installers, the README and the installation docs now point to `v3.10.0`. This is what 3.10 brings:

- **A clean context window for each story.** The state of a run lives in `.rapid-os/` and in Git, not in the chat. After `rapid finish`, Rapid OS asks you to commit and to clear the window with your harness's command, and with the hooks installed the session that finished the run cannot start the next one (`RAPID1468`).
- **A context budget that fits the run.** A new run's compiled context is what its essential sources take plus 20%, never more than half of a 200,000-token window, instead of a fixed 24,000 characters.

### Upgrading from 3.9.x
- Reinstall with `install.ps1` or `install.sh` from the tag `v3.10.0`.
- Run `rapid shortcuts install` again (with `--global` if you installed them that way). The hooks need no reinstall.
- Runs created before keep their context. To keep using the session that finished a run, set `"hooks": {"fresh_session": false}` in `.rapid-os/config.json`.
- See [Upgrade](docs/installation/upgrade.md), section 14.

### Known issues
- The known issues of 3.9.0 still apply.
- Rapid OS cannot see how full the agent's window is: it bounds what it injects and makes each story start in a clean session, but what the agent reads on its own during a long run is not bounded.
- Clearing the window is always the person's: no harness lets a hook do it. Without hooks, only `rapid next` and the shortcuts ask for it.
- A tighter budget leaves more optional documents out of a run's context (architecture, business, design); the manifest lists them.

### Added
- **A clean context window for each story.** The state of a run lives in `.rapid-os/` and in Git, not in the chat. After `rapid finish`, `rapid next` says to commit and to clear the window with the command of the harness (`/clear` in Claude Code, `/new` in Codex, OpenCode and Pi, a new chat in Cursor, VS Code and Antigravity). With the hooks installed, the pre-tool hook refuses `rapid start` in the agent session that worked on the finished run (`RAPID1468`); a new session goes on with `/rapid-next`. `"hooks": {"fresh_session": false}` in `.rapid-os/config.json` turns it off. See [Shortcuts](docs/guides/shortcuts.md#a-clean-context-window-for-each-story).

### Changed
- **The context of a run is budgeted from its essential sources.** Instead of a fixed 24,000 characters, a new run's context gets what its essential sources take (constraints, spec, acceptance criteria, tasks, tech stack, security rules) plus 20% for later revisions of the spec, between 2,000 and 400,000 characters (half of a 200,000-token window). The essential sources are never left out; the others enter while they fit. The manifest records `essential_chars` and `budget_margin`, and `rapid context --spec <id>` uses the same budget unless `--max-chars` is given. Runs created before keep their context.
- The shortcuts `/rapid-feature`, `/rapid-bugfix`, `/rapid-hardening`, `/rapid-refactor`, `/rapid-research`, `/rapid-deploy` and `/rapid-next` tell the agent not to start the next story in the conversation of the finished one.

---

## [3.9.0] - 2026-12-09

Minor release (git tag `v3.9.0`, version `3.9.0`). The installers, the README and the installation docs now point to `v3.9.0`. This is what 3.9 brings:

- **Weakened tests block the run.** In a `feature`, `bugfix` or `hardening` run, the tests that already existed are compared test by test with the commit the run started from. An existing test that lost assertions, had an assertion that compared a value turned into one that only checks truth, is gone or got skipped, or a deleted test file, blocks the run with `RAPID1467` until the tests get back what was removed or the person accepts them in their terminal.
- **Moving a test is not weakening it.** A test renamed or moved to another test file with its assertions, also reformatted, does not count.
- **Ruleset 6.** New runs record it; runs of 3.8.0 keep ruleset 5, where weakened tests are warnings.

### Upgrading from 3.8.x
- Reinstall with `install.ps1` or `install.sh` from the tag `v3.9.0`.
- Run `rapid shortcuts install` again (with `--global` if you installed them that way).
- Runs started with 3.8.0 keep ruleset 5 and are judged as before. New `feature`, `bugfix` and `hardening` runs record ruleset 6, unless `.rapid-os/config.json` has `"test_strength": false`.
- See [Upgrade](docs/installation/upgrade.md), section 13.

### Known issues
- The known issues of 3.8.0 still apply.
- A comparison made looser (`== 3` by `> 0`) is not seen as weaker.
- An assertion reworded (not only reformatted) while moving a test counts as lost: the person accepts the tests if the change is right.
- Tests are found by name (`def test_x`, `it("...")`, `func TestX`). A file with tests the rules cannot name (`@Test` in Java, `#[test]` in Rust) is compared by its total of assertions.

### Changed
- **Weakened tests block the run.** Test strength now compares the tests that already existed with the commit the run started from, test by test: an existing test that lost assertions or is gone, new skips, or a deleted test file block the run with `RAPID1467` instead of being a warning. New tests in the same file no longer hide an assertion removed from an old one, and a test renamed or moved with all its assertions is not counted as removed. The person can still accept the tests as they are (`rapid check --accept-weak-tests`). New test cases without assertions stay a warning. See [Test strength](docs/guides/test-strength.md#tests-that-already-existed).
- **An assertion made weaker counts.** An existing test whose assertion compared a value (`assertEqual`, `==`, `toBe(`, `assert_eq!`...) and now only checks that something is true or exists (`assertTrue`, `toBeTruthy()`, `assert x`) is weakened too (`assertions_weakened`).
- **Moving a test is not losing it.** Assertion lines are compared without spaces and with any quotes taken as the same, so a test moved and reformatted keeps its assertions. One reworded while moving still counts as lost; the person can accept it.
- **Ruleset 6.** New runs record `ruleset_version: 6` (`rule.gate.test_strength.v2`). Runs created by 3.8.0 keep ruleset 5: there weakened tests are only warnings, as before. `rapid eval run --ruleset` accepts `6`.

---

## [3.8.0] - 2026-12-09

Minor release (git tag `v3.8.0`, version `3.8.0`). The installers, the README and the installation docs now point to `v3.8.0`. This is what 3.8 brings:

- **Test strength.** In a `feature`, `bugfix` or `hardening` run, Rapid OS checks that the agent's tests prove the change: each new or changed test file must fail on the commit the run started from, and each acceptance criterion (`AC1`, `AC2`...) must be named by such a file. Until they do, the run is blocked with `RAPID1467`, and the approval summary shows the result criterion by criterion, so you read the diff only where it is marked.
- **The person decides on weak tests.** `rapid check --gate gate.tests --accept-weak-tests "<reason>"` accepts them as they are, in your own terminal; an agent cannot.

### Upgrading from 3.7.x
- Reinstall with `install.ps1` or `install.sh` from the tag `v3.8.0`.
- Run `rapid shortcuts install` again (with `--global` if you installed them that way) to get the updated `/rapid-feature`, `/rapid-bugfix`, `/rapid-hardening` and `/rapid-next`.
- Runs started before keep their ruleset and are not judged. New `feature`, `bugfix` and `hardening` runs are, unless `.rapid-os/config.json` has `"test_strength": false`.
- See [Upgrade](docs/installation/upgrade.md), section 12.

### Known issues
- The known issues of 3.7.0 still apply.
- Test strength is judged per test file, not per test function: a file with one test that proves the change and one hollow test counts as proving it.
- Naming `AC1` in a test is a declaration: the check proves that the file fails without the implementation, not that the named test is the one that fails.
- A project whose tests need a build step or a service that is missing on the starting commit gets an inconclusive check (`RAPID1467`, unverified): fix what stops them there, or accept the tests in your terminal.

### Added
- **Test strength (ruleset 5).** In a `feature`, `bugfix` or `hardening` run, once the test gate passes, `rapid check` runs the run's new or changed test files on the commit the run started from and records a `tests_strength` evidence. Each test file must fail there (a file that passes too is hollow), and each acceptance criterion (`AC1`, `AC2`... by position) must be named by such a file. Until they do, `rapid next` is blocked with `RAPID1467` and names the files and criteria. The approval summary shows the result criterion by criterion, so the person reads the diff only of what is marked.
- `rapid check --gate gate.tests --accept-weak-tests "<reason>"` lets the person accept the tests as they are, in their own terminal (`review` evidence, `accepts: test_strength`).
- Warnings (they never block): removed assertions, new skips and new tests without any assertion in the run's test files.
- `.rapid-os/config.json` accepts `"test_strength": false` to turn the check off for new runs.
- See [Test strength](docs/guides/test-strength.md).

### Changed
- New runs record `ruleset_version: 5`. Runs created before keep their ruleset and are evaluated as before. `rapid eval run --ruleset` accepts `5`.
- The shortcuts `/rapid-feature`, `/rapid-bugfix`, `/rapid-hardening` and `/rapid-next` ask the agent to name the criterion each test covers and to write tests that fail without the implementation.

---

## [3.7.0] - 2026-12-09

Minor release (git tag `v3.7.0`, version `3.7.0`). The installers, the README and the installation docs now point to `v3.7.0`. This is what 3.7 brings:

- **Exploring in `mvp` and `corporate` projects.** `rapid explore` no longer needs a separate prototype: in a governed project the session's code lives in a worktree of its own (`../<repo>-explore-<id>`, branch `rapid/explore-<id>`), never in the person's checkout.
- **From an exploration to a governed run.** `rapid start <mode> --from-exploration <id>` hands the agent the hypothesis, the conclusion, the commits and the notes of a closed session to write the spec, and links the run to the exploration in the journal.
- **Journal seals.** The person signs the journal with their SSH key (`rapid note seal`), `rapid validate` and `rapid doctor` verify every seal (`RAPID1465`), and a `corporate` run starts only from a sealed exploration (`RAPID1466`).

### Upgrading from 3.6.x
- Reinstall with `install.ps1` or `install.sh` from the tag `v3.7.0`.
- Run `rapid shortcuts install` again (with `--global` if you installed them that way) to get the updated `/rapid-explore` and `/rapid-feature`.
- Nothing else is required. The journal format does not change, and prototypes keep exploring in their checkout.
- In a `corporate` project with closed explorations, `rapid doctor` may now warn with `RAPID1466`: read `JOURNAL.md` and seal it with `rapid note seal` in your terminal.
- See [Upgrade](docs/installation/upgrade.md), section 11.

### Known issues
- The known issues of 3.6.1 still apply, except that the journal can now be signed: a seal makes a rewritten journal show up as `RAPID1465`.
- A seal vouches for the notes up to the one it signed. Notes written after it are covered only by the next seal.
- Whoever can commit to the repository can add a key to `.rapid-os/allowed_signers`, for seals as for approvals. Review changes to it.
- Without ssh-keygen the seals cannot be verified: `rapid doctor` warns (`RAPID1453`), and a `corporate` run does not start from an exploration.
- `rapid explore end` keeps the worktree and its branch; the person removes them with `rapid explore clean <id> [--delete-branch]`.
- `--from-exploration` does not move the exploration's code: the run starts from the checkout, and the agent rewrites what it needs from the branch, with its tests.

### Added

- **`rapid explore` in `mvp` and `corporate` projects.** A proof of concept no longer needs a separate prototype project. Because the exploration's code is not governed, it never goes in the person's checkout: `rapid explore start` creates the worktree `../<repo>-explore-<id>` on branch `rapid/explore-<id>`, where the agent writes and commits, and `rapid` keeps running from the checkout. The notes take the commit and the files from the worktree, and `rapid prototype summary` lists the commits of the session's branch. While a session is active, `rapid start <mode>` is refused (`RAPID1460`) and `rapid next` proposes to explore. When it ends, the worktree and its branch stay as a reference, and the code enters the product through a normal run. `rapid explore clean <id> [--force] [--delete-branch]` removes the worktree; the hooks deny it to the agent. A prototype keeps exploring in the checkout, as before.
- **`rapid start <mode> --from-exploration <id>`.** A run can start from a closed exploration session. Without a spec, the `author_spec` action carries the session's hypothesis, outcome, conclusion, the commits of its branch and its notes grouped by kind, with a guidance for the agent: the branch is a reference, the spec comes from the notes, and the dead ends are not repeated. With a spec, the run starts from the checkout as usual and the journal gets a `decision` note that links it to the exploration. An unknown or still active session is `RAPID1460`. `/rapid-feature` and `/rapid-explore` teach the agent to use it.
- **Journal seals (`rapid note seal`).** The person vouches for the journal in their own terminal: the command signs the digest of the last note with the SSH key of `rapid signing setup` (namespace `rapid-os-journal`), so the chain makes it cover every note before it, and appends the seal to `.rapid-os/journal/seals.jsonl`. The journal format does not change. It is human-only (`RAPID1310`) and the hooks deny it to the agent. `rapid prototype graduate` seals the journal on its own when signing is set up. `rapid validate` and `rapid doctor` verify every seal against `.rapid-os/allowed_signers`: a broken seal is `RAPID1465` (ERROR). In a `corporate` project a closed exploration without a seal is `RAPID1466` (WARNING), and `rapid start <mode> --from-exploration` refuses it.

---

## [3.6.1] - 2026-12-09

Patch release of 3.6 (git tag `v3.6.1`, version `3.6.1`): three fixes for known issues of 3.6.0, one of them a governance gap around the `prototype` archetype. The installers, the README and the installation docs now point to `v3.6.1`. Publishing this release on GitHub also deploys the documentation portal.

### Upgrading from 3.6.0
- Reinstall with `install.ps1` or `install.sh` from the tag `v3.6.1`. Nothing changes in existing projects, and no command needs to be run again.
- An exploration session started with 3.6.0 has no `noted` record, so it keeps the modification-time check for changes without a note until it ends. Start a new session to get the content check.
- `rapid setup set archetype` now refuses to take an explored prototype out of `prototype` (`RAPID1461`: use `rapid prototype graduate`), and refuses, outside the person's terminal, to turn a governed project into a prototype (`RAPID1310`).
- See [Upgrade](docs/installation/upgrade.md), section 10.

### Known issues
- The known issues of 3.6.0 still apply, except these, which this release fixes:
  - an agent could move a prototype to `mvp` with `rapid setup set archetype mvp`;
  - `rapid doctor` did not mention an expired timebox;
  - "changes without a note" compared modification times, so a change in the same second as the note could go unnoticed.

### Fixed

- **Changes without a note are found by content, not by time.** The check compared each file's modification time with the time of the last note, so a change in the same second as the note went unnoticed and a touched file was reported. Each session now keeps a sha256 of the files changed since its start (`noted` in `.rapid-os/explore/<id>.json`), taken when it starts and after each `rapid note`; a file is unnoted when its content differs. What was already changed when the session started is not one of its changes. A session started before 3.6.1 keeps the modification-time check. The journal format does not change.
- **`rapid doctor` tells an expired timebox.** `rapid next`, `rapid status` and `rapid explore status` showed it, `rapid doctor` did not. It now reports `RAPID1464` (INFO) with the session, its hypothesis and when the timebox ended, and proposes `rapid prototype summary`, `rapid explore extend` or `rapid explore end`. It never stops anything nor changes the exit code.
- **Leaving and entering `prototype` keep the governance.** An agent could move a prototype to `mvp` with `rapid setup set archetype mvp`, skipping `GRADUATION.md`, the reopened documents and the person. Now, once a prototype had an exploration session, it leaves `prototype` only with `rapid prototype graduate` (`RAPID1461`); before any session the archetype can still be corrected. The other way, turning an `mvp` or `corporate` project whose onboarding finished into a `prototype` dropped the human approvals; now only the person does it, in their own terminal (`RAPID1310`). `rapid init` over an existing project follows the same rules.

### Changed

- **The documentation portal deploys when a release is published.** `docs-deploy.yml` now also listens to `release: published` (prereleases excluded). Because the `github-pages` environment only accepts `main`, the release run dispatches the same workflow on `main`, which builds, deploys and runs the smoke tests. Running it by hand with `workflow_dispatch` still works.

---

## [3.6.0] - 2026-12-08

Minor release (git tag `v3.6.0`, version `3.6.0`). The installers, the README and the installation docs now point to `v3.6.0`. This is what 3.6 brings:

- **A third archetype, `prototype`, for proofs of concept, weekend prototypes and hackathons.** It has a short onboarding, a layered monolith and a security floor that is never relaxed, and its CI blocks only on secrets.
- **A free exploration session instead of governed runs.** `rapid explore` works around one hypothesis and an optional timebox, and it warns without blocking.
- **A journal of decisions and learnings.** `rapid note` works in every archetype, with notes chained by digest (`RAPID1459`).
- **What a prototype leaves behind.** `rapid prototype summary` writes `DEMO.md`. `rapid prototype graduate`, run by the person, moves the prototype to `mvp` with its layers, the documents asked for again and a `GRADUATION.md`.
- **Two warnings about leaked keys in every archetype:** an `.env` file in git (`RAPID1458`) and an API key a client can read (`RAPID1463`).

### Upgrading from 3.5.x
- Reinstall with `install.ps1` or `install.sh` from the tag `v3.6.0`.
- Run `rapid shortcuts install` again (with `--global` if you installed them that way) to get `/rapid-explore` and the updated `/rapid-next` and `/rapid-init`.
- Nothing else is required. `mvp` and `corporate` projects do not change: their `architecture.json`, CI workflows and `security.md` are the same, and a `setup.json` from 3.5 loads as it is.
- `rapid doctor` may now warn with `RAPID1458` or `RAPID1463` in an existing project. Follow its hint, and rotate a key that was committed or deployed.
- See [Upgrade](docs/installation/upgrade.md), section 10.

### Known issues
- The known issues of 3.5.0 still apply.
- OpenCode has no stop hook, so it shows no reminder to write notes during an exploration session.
- The journal is not signed. Its chain shows a note changed, removed or inserted by hand, but someone who can write `.rapid-os/` can rewrite the whole journal.
- "Changes without a note" is a heuristic: a file changed in git and modified after the last note of the session. A file changed in the same second as the note can go unnoticed.
- During exploration, the layer check does not run the delegated checks (Rails packwerk, .NET projects); `gate.architecture` runs them after graduation.
- An agent can still move a prototype to `mvp` with `rapid setup set archetype mvp`. That path keeps the layers but writes no `GRADUATION.md`; the recommended path is `rapid prototype graduate`, which only the person can run.
- `rapid doctor` does not mention an expired timebox; `rapid next`, `rapid status` and `rapid explore status` do.

### Added

- **New archetype: `prototype`, for proofs of concept, weekend prototypes and hackathons.** Choose it with `rapid setup set archetype prototype` (option 3 of `rapid init`). See the guide "Prototypes and hackathons".
  - **A short onboarding.** Every pending document except the brief is skipped, and the brief becomes the hypothesis. The test command is optional.
  - **A layered monolith.** The layers of the stack sit once at the root of the code, without modules (`architecture.json` carries `"layout": "layered"`).
    - `rapid arch check` checks the direction between layers and the pure layer.
    - Django, Rails, .NET, the Swift app and the BaaS functions keep their modular rule.
    - A modular `architecture.json` does not change, nor does its digest.
  - **A security floor that is never relaxed.** `security.md` keeps the baseline as practice, with no ASVS level, and starts with the floor: no secrets in the repository, no API keys in the client, fake data only, no production, pinned dependencies. `RAPID1421` does not apply to it.
  - **A lighter CI.** Every security workflow, in a prototype, keeps the gitleaks job (it blocks) and the dependency audit with `continue-on-error: true` (it warns); the other scanners are left out. Workflows of `mvp` and `corporate` do not change.
  - The deploy profile `rapid deploy recommend` proposes for it is `prototype`.
  - The conditional regions of the templates accept `if not <region>`.
- **`rapid doctor` warns about two ways of leaking a key, in every archetype.**
  - `RAPID1458`: git tracks an `.env` file, or would not ignore one at the project root.
  - `RAPID1463`: an API key a client can read. This is a public variable whose name says it is a secret (`NEXT_PUBLIC_OPENAI_API_KEY`), in an `.env*` file or in the frontend or mobile code, or a value shaped like an OpenAI, Anthropic, Stripe, AWS, GitHub or Slack key in that code. The message names the file, the line and the variable or the provider, never the value.
- **New command: `rapid note`, a journal of what you decide and learn.** It works in every archetype, and the agent may run it.
  - `rapid note <decision|learning|dead-end|debt|question> "<text>" [--file <path>]` appends a note to `.rapid-os/journal/entries.jsonl`. It records the time, the commit, the author (the harness or `person`) and the files changed since the previous note.
  - `JOURNAL.md`, at the project root, is rewritten after every note, by session and by kind.
  - `rapid note list [--kind] [--session] [--json]` shows the notes.
  - The notes are chained by digest. `RAPID1459` (ERROR, in `rapid validate`, `rapid doctor` and `rapid note`) reports an entry changed, removed or inserted by hand, and `rapid note` does not extend a broken journal.
- **New command: `rapid explore`, the free session of a prototype.**
  - `start "<hypothesis>" [--timebox 48h]` opens it, with one active at a time (`RAPID1460`); `status`, `extend <duration>` and `end --outcome validated|refuted|open [--conclusion]` follow, and `end` records the outcome in the journal. While it is active, `rapid note` records into it.
  - In a prototype without a run, `rapid next` shows the session, the time left, the files changed without a note, the new layer violations and the API keys a client can read. It only warns, also once the timebox has passed.
  - With hooks installed, the stop hook reminds the agent once per turn to note its changes.
  - In a prototype `rapid start` is refused with `RAPID1461`, and so is `rapid explore start` outside one.
  - New shortcut `/rapid-explore`, for every harness (11 shortcuts).
- **New command: `rapid prototype`.**
  - `summary [--out DEMO.md] [--session] [--json]` writes a deterministic `DEMO.md` from the exploration sessions, the journal and `git log`.
  - `graduate` moves a prototype to `mvp`. Only the person runs it, in their own terminal; it is denied to the agent and needs a TTY (`RAPID1310`).
    - The layered architecture stays, now as a gate.
    - The standards are regenerated with backups.
    - The documents the prototype skipped are asked for again, and `/rapid-init` drafts them from the journal.
    - `GRADUATION.md` lists the open layer violations, the debt, the questions, what an mvp still needs and the migration to a modular monolith.
- **`rapid setup set architecture-style layered|modular`.** Only the person runs it, in their own terminal. It rewrites `architecture.json` and `architecture.md` with `.bak` copies and records a `decision` note; a prototype stays layered (`RAPID1461`). `setup.json` keeps the choice (`architecture_style`).
  - Leaving `prototype` keeps the layers.
  - `rapid doctor` notes an `mvp` or `corporate` project that is still layered (`RAPID1462`, INFO).
- In a prototype, `RAPID1461` and the expired timebox now point to `rapid prototype summary` and `rapid prototype graduate`. `/rapid-explore` closes with the demo, and `/rapid-init` drafts the documents of a graduated project from `JOURNAL.md` and `GRADUATION.md`.

---

## [3.5.0] - 2026-12-07

Minor release (git tag `v3.5.0`, version `3.5.0`). The installers, the README and the installation docs now point to `v3.5.0`. This is what 3.5 brings:

- **Two new harnesses: OpenCode (`opencode`) and Pi (`pi`).** Both share `AGENTS.md` with Codex, get the 10 shortcuts, `rapid mcp --ide` and the extras, and `rapid approve` refuses under their sessions.
- **Rapid OS hooks in every harness.** Until now only Claude Code had them. Cursor, Codex, VS Code, Antigravity, OpenCode and Pi now deny the agent the reserved commands and the writes to `.rapid-os/`, and all of them except OpenCode keep the agent working until the run needs a person. `rapid setup finish` installs them for each chosen agent.
- **Chained evidence (ruleset 4).** Each evidence record carries the digest of the one before it, so a record rewritten by hand no longer passes as valid (`RAPID1452`).
- **Approvals signed with the person's SSH key.** `rapid signing setup` once per person; `rapid approve` signs and `rapid finish` verifies (`RAPID1453`-`RAPID1455`). Required in `corporate` projects, optional in `mvp`.

### Upgrading from 3.4.x
- Reinstall with `install.ps1` or `install.sh` from the tag `v3.5.0`.
- In each project, run `rapid shortcuts install --hooks` (with `--harness <id>` for each agent you use) to install the hooks of Cursor, Codex, VS Code, Antigravity, OpenCode or Pi. Run `rapid shortcuts install --global` again if you installed the shortcuts that way.
- Codex: trust the new hooks in `/hooks`; it runs them only after that. VS Code: the workspace must be trusted. Pi: trust the project (`/trust`) so it loads the extension.
- A Codex project's `AGENTS.md` changes only in its two header lines the next time it is generated.
- A `corporate` project: each person who approves runs `rapid signing setup` once, in their own terminal, and commits `.rapid-os/allowed_signers`. Until then `rapid approve` fails with `RAPID1453`. Use a key with a passphrase or a FIDO key; see [Signed approvals](docs/guides/signed-approvals.md).
- With `--hooks`, `rapid shortcuts install|remove --json` gives `hooks` as a list, one entry per file, instead of a single object.
- Runs started before keep their ruleset (3 or earlier) and are read as before, with no chain and no signature check. Only new runs use ruleset 4.
- See [Upgrade](docs/installation/upgrade.md), section 9.

### Known issues
- The known issues of 3.4.0 still apply, except these two, which this release closes:
  - outside Claude Code there are no hooks;
  - the evidence is not signed.
- The hooks are best effort. They catch the reserved commands and the writes to `.rapid-os/` that the harness shows them; an agent can still reach them some other way (a script that it writes and then runs, for example).
- OpenCode documents no event that keeps a turn going, so it has no stop hook.
- The signature does not protect against an agent with access to an unprotected key: a key without a passphrase, or unlocked in an ssh-agent, can be used by an agent that runs as the same user.
- The verdict of `rapid finish` is not signed by the person; it is bound to the signed approval through the evidence chain.
- The chain shows a change to one record; someone who can write `.rapid-os/` can still rewrite every record after it, unless an approval signed after them stops matching.

### Added

- **OpenCode is a supported harness (`opencode`).** Select it in the onboarding (`rapid setup set agents opencode`, or option 6 of `rapid init`) or with `--harness opencode`.
  - Its context is `AGENTS.md`, the file Codex uses. Both now render it with the same neutral header (`# RAPID OS - PROJECT INSTRUCTIONS`), so selecting both writes it once. A Codex project's `AGENTS.md` changes only in those two header lines the next time it is generated.
  - The 10 shortcuts are OpenCode commands in `.opencode/commands/rapid-*.md` (`~/.config/opencode/commands/` with `--global`). Like Claude Code, OpenCode runs their `` !`rapid next --json` `` line before sending the prompt.
  - OpenCode also lists the skills of `.claude/skills` and `.agents/skills` to the model, so with `claude`, `codex` or `antigravity` it warns with `RAPID1321`.
  - `rapid mcp --ide opencode` writes `opencode.json` (or `~/.config/opencode/opencode.json`) under `mcp.servers`, merged server by server. It does not rewrite an `opencode.jsonc`: it prints the block to paste.
  - `rapid approve` refuses under an OpenCode session (`RAPID1310`), and a run started from OpenCode records `opencode` as its harness.
  - `rapid extras install ponytail --harness opencode` writes to `~/.config/opencode/skills/`, and `rapid extras install codegraph --harness opencode` uses CodeGraph's `opencode` target (`~/.config/opencode/opencode.jsonc`); `rapid extras list` checks that file, comments included, for the `codegraph` server.
  - Rapid OS hooks: a plugin, see below.
- **Pi is a supported harness (`pi`).** Select it in the onboarding (`rapid setup set agents pi`, or option 7 of `rapid init`) or with `--harness pi`.
  - Its context is the shared `AGENTS.md` (the same header as Codex and OpenCode).
  - The 10 shortcuts are prompt templates in `.pi/prompts/rapid-*.md` (`~/.pi/agent/prompts/` with `--global`). Pi does not run commands in a template, so, as in Codex, the text asks the agent to run `rapid next --json`; the body ends with `$ARGUMENTS`.
  - Pi loads the project's `.pi/prompts` and `.pi/mcp.json` only once the person trusts the project (`/trust`); `rapid doctor` says so (`RAPID1456`, INFO).
  - Pi also lists the skills of `.agents/skills`, so with `codex` or `antigravity` it warns with `RAPID1321`.
  - `rapid mcp --ide pi` writes `.pi/mcp.json` (or `~/.pi/agent/mcp.json`) under `mcpServers`.
  - `rapid approve` refuses under a Pi session (`pi`, or Node running `pi-coding-agent`), and a run started from Pi records `pi` as its harness.
  - `rapid extras install ponytail --harness pi` writes to `~/.pi/agent/skills/`, and `rapid extras install codegraph --harness pi` uses CodeGraph's `pi` target (`~/.pi/agent/mcp.json`).
  - Rapid OS hooks: an extension, see below.
- **Hooks in Cursor and Codex.** Until now only Claude Code had Rapid OS hooks. Now Cursor and Codex also deny the agent the reserved commands (`rapid approve`, `rapid abort`, `rapid run gate`, `rapid evidence add`, `rapid spec status`) and any write inside `.rapid-os/`, and keep it working until the run needs a person.
  - `rapid setup finish` installs them for each chosen agent that has them. `rapid shortcuts install --hooks` and `rapid init --hooks` accept `cursor` and `codex` as well as `claude`; `RAPID1337` now means "no harness with hooks selected".
  - Cursor: `.cursor/hooks.json`, with `beforeShellExecution`, `preToolUse` (`Write`, `Edit`, `Delete`) and `stop`. A stop block is a `followup_message`, and a turn you aborted is never continued. The hooks are not `failClosed`: if `rapid` does not start, Cursor lets the action through and `rapid doctor` warns (`RAPID1339`).
  - Codex: `.codex/hooks.json`, with `PreToolUse` (`Bash` and `apply_patch`, whose patch paths are checked) and `Stop`. Codex runs them only once you trust them in `/hooks`; `rapid doctor` and `rapid shortcuts install --hooks` say so (`RAPID1457`, INFO).
  - `rapid hook stop|pre-tool` takes `--harness claude|cursor|codex` (default `claude`, so existing `.claude/settings.json` files keep working).
  - Your own hooks in those files are kept, as in `.claude/settings.json`.
  - **JSON contract:** with `--hooks`, `rapid shortcuts install|remove --json` now gives `hooks` as a list of `{harness, path, action, events}`, one per file, instead of a single object.
- **Hooks in VS Code, Antigravity, OpenCode and Pi.** Every harness now has Rapid OS hooks, and `rapid hook --harness` accepts `vscode`, `antigravity`, `opencode` and `pi`.
  - VS Code: `.github/hooks/rapid-os.json`, with `preToolUse` and `agentStop`, for Copilot sessions in a trusted folder. Copilot denies a tool when its hook fails, so without `rapid` on the `PATH` it refuses the shell and the edits; `rapid doctor` warns (`RAPID1339`).
  - Antigravity: the `rapid-os` hook in `.agents/hooks.json` (`PreToolUse` for `run_command`, `write_file` and `edit_file`; `Stop`, which continues only a turn that ended with no tool call). Your other named hooks are kept.
  - OpenCode: the plugin `.opencode/plugins/rapid-os.js`, for both plugin APIs (OpenCode 1.18.29 or later). It blocks the reserved commands and the writes to `.rapid-os/`. OpenCode documents no event that keeps a turn going, so there is no stop hook.
  - Pi: the extension `.pi/extensions/rapid-os.ts`, loaded once you trust the project. `tool_call` blocks; `agent_settled` sends the next step while the run has work for the agent.
  - The plugin and the extension carry the `generated by rapid hooks` marker. A file with that name without it is never overwritten (`RAPID1338`).
  - Every harness now has hooks, so `RAPID1337` only means "no harness selected".
- **Chained evidence (ruleset 4).** New runs record `ruleset_version: 4`: the behavioral rules of ruleset 3, plus a chain of evidence.
  - Each evidence record carries `previous_digest`, the `content_digest` of the record before it (`E001` carries none). Before, a record rewritten with a correct digest of its own passed as valid; now the record after it no longer chains.
  - A record that does not chain is `RAPID1452`, with the first record that breaks. `rapid evidence verify`, `rapid validate` and `rapid doctor` report it; `rapid next`, `rapid approve` and `rapid finish` stop and record nothing, so the run gets no verdict.
  - Runs created before keep their ruleset and are read as before: their records carry no `previous_digest`, and their record and set digests do not change.
  - `rapid eval run --ruleset` accepts `4`.
  - The commands that read a run's evidence (`rapid next`, `approve`, `finish`, `status`...) now print the code of any evidence integrity error (`RAPID1202`, `RAPID1208`, `RAPID1452`...) and exit 1, instead of a Python traceback.
  - The chain shows a change to one record; it does not stop someone who can write `.rapid-os/` from rewriting every record after it. Signed approvals (below) bind the chain to what the person approved.
- **Approvals signed with the person's SSH key.** New command `rapid signing setup|status|remove`.
  - `setup`, in the person's own terminal, adds `<principal> namespaces="rapid-os-approval" <key>` to `.rapid-os/allowed_signers` (commit it) and keeps the path of the private key in `~/.rapid-os/signing.json`, never in the project.
  - `rapid approve` and `--reject` sign a statement with `ssh-keygen -Y sign`: the run, the contract, the gate, the decision, the reviewer, the reason, the approved tree, and the `evidence_set_digest` of the evidence before it. The review record keeps `signature` and `signer`; `rapid evidence add` cannot set them (`RAPID1430`). `--waive` is not signed.
  - `rapid finish` verifies every signed approval against `allowed_signers`. One that does not verify is `RAPID1454`, and the run stays open with no verdict.
  - **`corporate` projects require it:** `rapid approve` without `rapid signing setup` fails with `RAPID1453` before asking anything, and `rapid finish` refuses an approval without a signature. In `mvp` projects it is optional.
  - `rapid doctor` warns when `allowed_signers` has changes that are not committed (`RAPID1455`) and when a project that signs cannot sign on this machine (`RAPID1453`).
  - The hooks of every harness deny `ssh-keygen -Y sign` and any command or edit that names the signing key (best effort).
  - What it does not protect against: a key without a passphrase, or unlocked in an ssh-agent, can be used by an agent that runs as the same user. Use a passphrase or a FIDO key. See the guide "Signed approvals".

---

## [3.4.0] - 2026-12-07

Minor release (git tag `v3.4.0`, version `3.4.0`). The installers, the README and the installation docs now point to `v3.4.0`. This is what 3.4 brings:

- **The onboarding checks before the person decides (H-37).** For each stack, service and data access option, the agent checks the recommended option and the alternative in their official sources before the person chooses. It records each check with `rapid setup research`, and `tech-stack.md` says what was checked, where and when. The catalog says when it was last checked.
- **Keyless CI for GitLab and Jenkins.** GitLab pipelines deploy to AWS, Azure and GCP with OIDC tokens, and Jenkins can do the same (`ci_auth: oidc`) or keep its credential store.
- **Swift dependencies are audited.** OSV-Scanner reads `Package.resolved`.
- **`rapid mcp --ide antigravity`** writes the file Antigravity reads today.

### Upgrading from 3.3.x
- Reinstall with `install.ps1` or `install.sh` from the tag `v3.4.0`.
- Run `rapid shortcuts install` again (with `--global` if you installed them that way): `/rapid-init` now checks the options online before you decide.
- A `setup.json` written by 3.3 loads as it is. The `## Verificación` section appears in `tech-stack.md` when it is next written; `rapid setup research` adds it to a finished project.
- A project with a Swift app: run `rapid setup ci --regenerate` to get the dependency audit.
- A project that deploys with GitLab CI/CD to AWS, Azure or GCP: `rapid deploy scaffold` now writes a different pipeline (an existing file is left as it is, with the new one beside it as `.new`). Fill `gitlab_project_path` in the tfvars, run `terraform apply` to create the OIDC trust, set the CI/CD variables the pipeline header lists, and then delete the long-lived cloud keys from GitLab.
- A Jenkins plan keeps using the credential store until you set `ci_auth: oidc`; a `corporate` plan with Jenkins on a cloud now needs `ci_auth` (`RAPID1445`).
- If you used `rapid mcp --ide antigravity`, run it again: it now writes `~/.gemini/config/mcp_config.json`. The old file is left untouched.
- See [Upgrade](docs/installation/upgrade.md), section 8.

### Known issues
- The known issues of 3.3.2 still apply, except these, which this release closes:
  - research during onboarding (H-37);
  - keyless CI (OIDC/WIF) wired for GitHub Actions only;
  - nothing audits the Swift dependencies.
- OSV has no CocoaPods ecosystem: the pods of `Podfile.lock` are still reviewed by hand.
- The online checks are only as good as the agent's web access: without it, the agent says so and the decision rests on the catalog, marked `sin verificar`.
- Jenkins OIDC needs the OpenID Connect Provider plugin, and the cloud must reach the Jenkins issuer (or the keys it publishes).
- Cloudflare deployments still use an API token.

### Added

- **Jenkins can deploy to AWS, Azure and GCP without keys.** A deploy plan with `ci: jenkins` on `aws`, `azure` or `gcp` takes `ci_auth`: `oidc` binds a short-lived token per build from the Jenkins OpenID Connect Provider plugin, and `store` (the default, as before) reads long-lived keys from the Jenkins credential store. The Terraform modules take `jenkins_issuer_url` and `jenkins_subject` and trust that job: an IAM OIDC provider and a statement on the deployer role, a federated credential on Azure, and a `jenkins` Workload Identity provider on GCP. A `corporate` plan with Jenkins needs `ci_auth: oidc`, or `store` with a `ci_auth_reason` (`RAPID1445`). `rapid deploy verify` checks a Jenkins `oidc` pipeline for long-lived keys too, and `rapid deploy scaffold` notes what each choice leaves to the person. A plan without `ci_auth` renders and digests as before.

- **The onboarding records what the agent checked online (H-37).** `rapid setup research <id> --source <https-url> --date YYYY-MM-DD --result matches|differs [--note ...]` records that a stack, a service engine (`--subject service`) or a data access option (`--subject data_access`) of the catalog was checked in its official source. It only records: a difference goes to `notes[]` for the person, and no decision changes or reopens. The records are kept in an optional `research[]` of `setup.json`, so a `setup.json` of 3.3 loads as before. `tech-stack.md` ends with a `## Verificación` section that gives each decided option its source and date, or says `sin verificar`, and `rapid setup finish --json` lists the unchecked decisions in `unverified[]` without blocking. Each stack profile now says when its version claims were last checked (`checked`, required for component stacks).

- **The agent checks the options online before the person decides (H-37).** `rapid setup next` no longer tells the agent to claim nothing the catalog does not say. `choose_stack` now asks it to check the versions and claims of the recommended option and the alternative in their official sources (its harness's web tools or Context7), cite URL and date, record them with `rapid setup research`, and tell the person about any difference without changing the recommendation on its own; without web access it says so and goes on. The action carries `verify` (the research command for the component), and each catalog option carries `claims[]` (the Runtime, Language, Framework and Testing lines of its Markdown) and `checked`. `choose_services` (whose engines now list their `sources`) and `choose_data_access` carry the same `verify`. `/rapid-init` follows it; reinstall the shortcuts with `rapid shortcuts install` to get the new text. The order of the onboarding does not change.

### Changed

- **GitLab CI/CD deploys to AWS, Azure and GCP without keys.** The GitLab pipelines that `rapid deploy scaffold` writes for `aws`, `azure` and `gcp` used long-lived keys: an AWS access key, an Azure client secret, a GCP service account key file. Each job now asks GitLab for an OIDC token (`id_tokens`) and exchanges it for short-lived credentials. The Terraform modules take `gitlab_project_path`, `gitlab_url` and `gitlab_ref` and create the trust: an IAM OIDC provider and the deployer role on AWS, a federated credential on Azure, and a `gitlab` Workload Identity provider on GCP that also checks the environment. Each `<environment>.tfvars` now asks only for the identity of the plan's CI, so a GitLab or Jenkins plan no longer has to fill `<<GITHUB_REPOSITORY>>`. `rapid deploy verify` fails when a GitHub Actions or GitLab pipeline for these clouds names a long-lived cloud key. Jenkins chooses between OIDC and its credential store (`ci_auth`, above). On `aws` and `azure`, GitLab's default `sub` has no environment, so staging and production are kept apart by environment-scoped variables and the protected `production` environment.

- **The stack catalog was checked against its sources on 2026-12-07.** Node.js 26 is the Active LTS line since 2026-10-28 and Node.js 24 is in maintenance, so the TypeScript stacks (`node-fastify`, `node-nestjs`, `angular`, `astro`, `nextjs`, `nuxt`, `react-vite`, `svelte-vite`, `sveltekit`, `vue-vite`) say Node.js 26 and the TypeScript Dockerfile of `rapid deploy scaffold` uses `node:26-slim`. `java-spring-boot` and `kotlin-spring-boot` say Spring Boot 4.2 and JUnit 6 (the version Boot 4.2 manages). The other version claims matched their sources.

- **The Swift security workflow audits `Package.resolved`.** In 3.3 it only checked that `Package.resolved` and `Podfile.lock` were committed. Its `dependencies` job now also runs OSV-Scanner 2.7.1 (the same binary and checksum as the Dart workflow) over every `Package.resolved` of the app's folder, so a dependency with a known advisory (`SwiftURL` ecosystem) fails the job. OSV has no CocoaPods ecosystem: the pods of `Podfile.lock` are still reviewed by hand, and the job summary says so. Run `rapid setup ci --regenerate` to get the new workflow.

### Fixed

- **`rapid mcp --ide antigravity` wrote a file Antigravity no longer uses.** It wrote `~/.gemini/antigravity/mcp_config.json`; Antigravity 2.0, its IDE and its CLI share `~/.gemini/config/mcp_config.json`, which is also where CodeGraph registers itself. `rapid mcp` now writes there, merged server by server. If the old file is still there, it says so and leaves it untouched: copy any server you want to keep.

---

## [3.3.2] - 2026-12-06

Patch release of 3.3 (git tag `v3.3.2`, version `3.3.2`): five fixes for known issues of 3.2 and 3.3. Two of them could give a false PASS (H-87, H-89). The installers, the README and the installation docs now point to `v3.3.2`.

### Upgrading from 3.3.1
- Reinstall with `install.ps1` or `install.sh` from the tag `v3.3.2`. Nothing changes in existing projects, and no command needs to be run again.
- A run started with an earlier version keeps working. It has no `start_modified` record, so files that were already modified when it started still count as its change (H-89). Start a new run to get the fix.
- After a run started with an earlier version ends, `rapid finish` deletes its `session.json` too.
- A tree snapshot saved before this version may report a file with CRLF line endings once more: run the test check again (H-76).

### Known issues
- The known issues of 3.3.1 still apply, except these, which this release fixes:
  - `rapid finish` does not clean up the session (H-35, H-75);
  - the tree fingerprint counts git's LF to CRLF conversion (H-76);
  - `gate.tests` passes in a worktree with the integration tests skipped (H-87);
  - a run's change includes files already modified when it started (H-89);
  - `rapid mcp --scope global` drops the `codegraph` entry.

### Fixed

- **`rapid finish` did not clean up the session (H-35, H-75).** After the verdict, `.rapid-os/session.json` kept pointing at the ended run and its tree snapshots stayed in `.rapid-os/scratch/trees/<run-id>/`. `rapid finish` now deletes both once the run has its verdict, and `rapid abort` deletes the snapshots too. The run, its evidence and its verdict stay in the ledger. Nothing else changes for the person: with no session, a second `rapid finish` returns the stored verdict, `rapid next` says `done` or offers the next story of the brief, `rapid check` answers `RAPID1342`, and `rapid status` shows the run as the last one. On a run that already ended, `rapid abort` now answers `RAPID1307`: there is no session to clear.
- **`rapid mcp` dropped the MCP servers it does not generate.** `--scope global` replaced the whole `mcp.json` of Cursor and Antigravity, and the `mcpServers` of `~/.claude.json`, so the `codegraph` entry written by `codegraph install` was lost; the project files (`.mcp.json`, `.cursor/mcp.json`, `.vscode/mcp.json`) were replaced too. An existing JSON file is now merged server by server: only the servers with the ids Rapid OS generates are replaced, and the other servers and keys stay. A file that is not a JSON object is no longer overwritten: the command reports it and writes nothing. A server Rapid OS generated before and no longer generates is not removed; delete it by hand.
- **git's LF to CRLF conversion counted as a code change (H-76).** With `core.autocrlf=true` (the default of Git for Windows) `git stash pop`, `git checkout` or `git restore` write text files with CRLF. The tree fingerprint hashed the raw bytes, so a file whose content had not changed made `rapid approve` and `rapid finish` ask for a new test check (`RAPID1423`) or refuse an approval (`RAPID1433`), and the work in progress recorded at `rapid start` (H-89) counted as the run's change. A text file is now hashed with its line endings as LF; a binary file (one with a NUL byte) keeps its bytes. A snapshot saved before this version may report a file once more; run the check again.
- **Tracked files already modified when a run started counted as the run's change (H-89).** A run that changed nothing on top of the person's work in progress did not get `RAPID1441`, and those files counted for `RAPID1442` and for the bugfix reproduction. `rapid start` now records them with the digest of their content (`start_modified` in `session.json`): one is the run's change only if its content changed since. A run started before this version has no record and counts them as before.
- **`gate.tests` passed in the run's worktree with the integration tests skipped (H-87).** `git worktree add` checks out only tracked files, so a test that reads `.env` (a database URL) skipped there. `rapid start --worktree` now copies the `.env` and `.env.local` files of the main checkout (its root and the first level of folders) into the worktree it creates, only when git ignores them there, and never over a file the worktree already has. A `.env` that git does not ignore is not copied, because `rapid finish --merge` commits the worktree. If you change `.env` after the worktree exists, copy it again yourself.

---

## [3.3.1] - 2026-12-06

Patch release of 3.3 (git tag `v3.3.1`, version `3.3.1`): the `web-mobile-baas` topology, the last of the mobile topologies planned for 3.3. The installers, the README and the installation docs now point to `v3.3.1`.

### Upgrading from 3.3.0
- Reinstall with `install.ps1` or `install.sh` from the tag `v3.3.1`. Nothing changes in existing projects.
- Run `rapid shortcuts install` again (with `--global` if you installed them that way) to get the new `/rapid-init` text.
- A project with a web app and a mobile app on Supabase or Firebase can move to `web-mobile-baas` with `/rapid-init`, or with `rapid setup set topology web-mobile-baas` and the stack of each component up to `rapid setup finish`. The web app then lives in `frontend/` and the app in `mobile/`.

### Known issues
- The known issues of 3.3.0 still apply, except the one about `web-mobile-baas`.

### Added

- **The `web-mobile-baas` topology: a web app and a mobile app on Supabase or Firebase,** with no server of your own (`frontend`, `mobile` and `baas`). Its `topology.md` follows the provider and the web framework: the access rules are the only barrier for both clients, and with Next.js, Nuxt or SvelteKit the web app's writes run on its server. The web app lives in `frontend/` and the app in `mobile/`, and each keeps the provider SDK in its data-access layer. The scanner suggests it for a web app and a mobile app with one provider and no backend of their own.

### Changed

- `/rapid-init` says that every topology with a BaaS (`fullstack-baas`, `mobile-baas`, `web-mobile-baas`) asks for the provider like any other stack.

---

## [3.3.0] - 2026-12-06

Minor release (git tag `v3.3.0`, version `3.3.0`): mobile apps. The installers, the README and the installation docs now point to `v3.3.0`. This is what 3.3 brings:

- **Mobile apps as a component.** The `mobile` component, four topologies (`mobile-only`, `mobile-backend`, `mobile-baas`, `web-mobile-backend`) and four stacks: `expo`, `flutter`, `android-kotlin` and `ios-swift`, each with its architecture rule, its test command and its security workflow. With an app and other code, each component gets its own folder.
- **The scanner recognizes Expo, Flutter, Android and iOS apps** and suggests the mobile topology from what sits beside the app.
- **`security.md` follows OWASP MASVS 2.1.0** in a project with an app.
- **`/rapid-deploy` prepares store releases, and never publishes.** It plans the App Store and Google Play tracks with EAS or fastlane, `rapid deploy scaffold` writes `eas.json` or the Fastfile and a release pipeline where every upload waits for an approval, and `rapid deploy verify` checks them. You or the pipeline build, sign and upload.

### Upgrading from 3.2.1
- Reinstall with `install.ps1` or `install.sh` from the tag `v3.3.0`.
- Run `rapid shortcuts install` again (with `--global` if you installed them that way) to get the new `/rapid-deploy` text.
- Projects without a mobile app need nothing else.
- A mobile project that used the `generic` stack can choose its mobile topology and stack with `/rapid-init`, or with `rapid setup set topology <id>` and `rapid setup set stack <id> --component mobile` up to `rapid setup finish`, and then `rapid setup ci --regenerate`. See [Upgrade](docs/installation/upgrade.md), section 7.

### Known issues
- An iOS app is tested and built only on macOS with Xcode (`RAPID1451`); on Windows or Linux, run its tests on a Mac or on a macOS CI runner.
- Swift imports name whole modules, so `rapid arch check` does not see layers inside one Swift target.
- Nothing audits the Swift dependencies in `Package.resolved` and `Podfile.lock`: the security workflow only checks that they are committed.
- A web app and a mobile app on Supabase or Firebase (`web-mobile-baas`) arrive in a later 3.3 release.
- The store checks of `rapid deploy verify` read the shape of the generated pipelines: a pipeline written another way can pass or fail them wrongly.
- `rapid deploy scaffold` writes no Fastfile for an Expo app: use EAS, or run `npx expo prebuild` first.
- The GitLab CI and Jenkins release pipelines leave the runners as placeholders (`<<MACOS_RUNNER_TAG>>`, `<<MACOS_AGENT_LABEL>>`, `<<ANDROID_AGENT_LABEL>>`) that you replace with your own.
- Research during onboarding (H-37), announced for 3.3 in the 3.2.0 entry, did not ship in 3.3; it is planned for a later release.
- The known issues of 3.2.0 still apply.

### Added

- **Mobile apps: the `mobile` component and four topologies.** `mobile-only`, `mobile-backend`, `mobile-baas` and `web-mobile-backend`, with a page each that names itself (`<!-- rapid-topology: <id> -->`). With an app and other code, each component gets its own folder: `mobile/`, `backend/`, `frontend/`, or `web/` for a framework that is both the web app and the API. Old setups with a single stack keep their components (`LEGACY_COMPONENTS`).
- **The `expo` stack** (React Native with Expo SDK 58 and Expo Router, tested with Jest and `jest-expo`). A mobile stack describes `platforms`, `native_access`, `build_requirements`, `ota_updates`, `app_size` and `ui_fidelity`, and its `hosting_fit` names the stores. Its architecture rule is the feature rule, and `model/` imports neither React Native nor the modules of Expo (a forbidden import can end in `*`: `expo-*`).
- **The `flutter` stack** (Flutter 3.50 with Dart 3, tested with `flutter test` run inside the app's folder). Its architecture rule puts each feature in `lib/features/<f>/` with `<f>.dart` as its only public file and `ui/`, `state/`, `data/` and `model/`; `model/` is plain Dart. `rapid arch check` reads Dart `import` and `export` directives (relative and `package:`; `namespace_root` is the package name), and on Supabase or Firebase it keeps the Dart SDK in `data/` and the shared client. `rapid check` reads the `flutter test` summary.
- **The `android-kotlin` stack** (Kotlin with Jetpack Compose, distributed on Google Play, tested with `./gradlew testDebugUnitTest` run inside the app's folder). Its architecture rule follows the Android architecture guide: each feature is a package under `feature/<f>/` with `ui/`, an optional `domain/` and `data/`, its public types in the feature's root package, and a `domain/` that imports neither Android, Compose, ViewModel, Room, Retrofit nor OkHttp. On Supabase (supabase-kt) or Firebase the SDK stays in `data/` and the client in `core/`. `rapid check` reads Gradle's `N tests completed, M failed, K skipped` line. The app gets the Kotlin security workflow.
- **The `ios-swift` stack** (Swift 6 with SwiftUI, distributed on the App Store, tested with `swift test --package-path Modules` on macOS). Each feature is a target of a local Swift package (`Modules/Sources/<F>/`); `rapid arch check` reads Swift imports, which name whole modules, so a feature imports no other feature (`public_policy: none`), `Shared` imports none, and `Model/` imports neither SwiftUI, UIKit nor AppKit. On Supabase or Firebase the Swift SDK stays in `Data/` and the client in `Shared/` (a restricted library can end in `*`: `Firebase*`). `rapid check` reads the XCTest and Swift Testing summaries.
- **`RAPID1451`: an iOS stack off macOS.** `rapid setup set stack ios-swift` and `rapid doctor` warn that its tests and builds need macOS with Xcode.
- **A security workflow for Swift** (`rapid-security-swift.yml`): gitleaks, semgrep and a check that `Package.resolved` and `Podfile.lock` are committed. Neither GitHub's dependency graph nor OSV-Scanner read them, so the dependencies are reviewed by hand.
- **The scanner detects iOS apps** (an Xcode project with `SDKROOT = iphoneos`, or a Podfile with `platform :ios`); a `Package.swift` alone only says Swift.
- **The scanner detects Android apps** (a Gradle build file with the `com.android.application` plugin, also through its version-catalog alias). The `android/` and `ios/` folders of an Expo or React Native app, like those of a Flutter app, are no app of their own.
- **A security workflow for Dart** (`rapid-security-dart.yml`): gitleaks, semgrep, and OSV-Scanner 2.7.1 over `pubspec.lock` in each app folder, with the binary's checksum pinned.
- **The scanner detects Flutter apps** (`pubspec.yaml` with the Flutter SDK) and ignores the `android/` and `ios/` folders that host them.
- **The scanner detects Expo apps** and suggests the mobile topology from what sits beside the app; an `expo` or `react-native` dependency is no longer read as a React web frontend.
- **`security.md` of a project with an app has an OWASP MASVS 2.1.0 section,** with resilience (Play Integrity, App Attest) for corporate.
- **The onboarding questions** include `mobile-app` and `web-and-mobile` products, and Dart and Swift.
- **Store releases in `/rapid-deploy`: the plan and the recommendation.** A deploy plan can target the App Store and Google Play with `eas` (Expo) or `fastlane` (every mobile stack): `stores` names the stores, the environments are the tracks `internal`, `beta` and `production`, and `RAPID1445` enforces a test track before production and no production for a prototype. `rapid deploy recommend` lists the store options apart (`mobile_options`), with the free EAS plan and the store account fees. The store pipeline gets its own file (`.github/workflows/rapid-release-mobile.yml`, `.gitlab/ci/rapid-mobile.yml`, `Jenkinsfile.mobile`), the scanner reads `eas.json` and `fastlane/Fastfile`, and the guides `eas` and `fastlane` cite their official sources. Rapid OS never builds, signs or publishes the app.
- **`rapid deploy scaffold` and `verify` for EAS.** `scaffold` writes `eas.json` in the app's folder (internal `preview` and `production` builds, a submit profile per track and store) and the release pipeline for GitHub Actions, GitLab CI or Jenkins, where every `eas submit` waits for an approval. `verify` checks `eas.json`, that no store upload runs without an approval, that git tracks no signing material and that `.gitignore` lists it, and runs `npx expo config --json` when Expo is installed. Region markers in Jenkinsfiles are `// if <region>`.
- **`rapid deploy scaffold` and `verify` for fastlane** (Flutter, Android, iOS). `scaffold` writes `fastlane/Fastfile`, `fastlane/Appfile` and `Gemfile` in the app's folder, with `beta` and `release` lanes per platform (the stack's own build, `match` for iOS, keys from environment variables), and a release pipeline with one job per platform and track, iOS on macOS, each behind an approval. `verify` checks the Fastfile, that every iOS job runs on macOS and that no Gradle build file writes a signing password, and lists the lanes with `bundle exec fastlane lanes`. An Expo app gets a note: EAS, or `npx expo prebuild` first.
- New guide: [Mobile apps](docs/guides/mobile.md).

### Changed

- **One rule for where each component lives.** The architecture rules, the test command of each component and the folders of the security workflow now share `layout.component_roots`. Nothing changes for existing projects. This prepares the mobile component of 3.3.
- **A stack's test command can run inside its folder.** A stack sidecar can declare `test_commands: {"cwd": "{root}"}` for tools that only run from their own folder (`flutter test`, `./gradlew`). The combined test command and `rapid check` run each command in its folder.
- **A topology page can name itself.** A `<!-- rapid-topology: <id> -->` comment in `topology.md` decides the topology before any phrase in the page.

### Fixed

- **A Java Spring backend next to a Kotlin app was suggested as `kotlin-spring-boot`.** The scanner now takes the language of Spring Boot from its own build file, not from the whole repository.
- **Seven security workflow templates closed a region they never opened** (a second `# endif` after the secrets job in the Go, Rust, Ruby, .NET, Java, Kotlin and PHP templates). The rendered workflows do not change.
- **The scanner skips mobile build folders** (`Pods`, `.gradle`, `.dart_tool`, `.expo`, `DerivedData`, `.build`, `.swiftpm`).

---

## [3.2.1] - 2026-12-05

Patch release of 3.2 (git tag `v3.2.1`, version `3.2.1`): fixes for the installers and for `rapid extras install codegraph` on Windows. The installers, the README and the installation docs now point to `v3.2.1`.

### Upgrading from 3.2.0
- Reinstall with `install.ps1` or `install.sh` from the tag `v3.2.1`. Nothing changes in projects.
- If CodeGraph 1.6.7 is already installed, `rapid extras install codegraph` no longer runs npm, so you do not need to close your agents first.

### Fixed

- **`rapid extras install codegraph` failed on Windows when CodeGraph was already installed.** npm reinstalled the same version and could not replace files that the CodeGraph MCP server of an open agent holds (`EBUSY`). Rapid OS now skips npm when `codegraph --version` reports the pinned version, and only registers the targets.
- **A failed npm step showed `exit 4294963214`.** Windows exit codes are shown signed (`-4082`), and an `EBUSY`/`EPERM` exit says to close the agents that run the CodeGraph MCP server.
- **The installers' retry hints said `--harness <id>`.** They repeat the harnesses you chose.
- **The installers listed every tag of the repository.** They fetch only the pinned tag, quietly, and the checkout no longer prints Git's detached-HEAD advice.
- **The extras questions of the installers accepted only `s`.** They accept `s`, `si`, `y` and `yes`, in any case.
- **`install.ps1` said to open a new terminal even when `rapid` already worked in that window.** It now says that terminals and agents opened before the install do not see the new `PATH`.

---

## [3.2.0] - 2026-12-05

Stable release of 3.2 (git tag `v3.2.0`, version `3.2.0`). It is 3.2.0rc7 plus the changes listed under "Changes since 3.2.0rc7" below. The installers, the README and the installation docs now point to `v3.2.0`. If you come from 3.1.x, this is what the 3.2 line brings (the detail is in the 3.2.0rc1 to rc7 entries below):

- **Engineering modes from shortcuts in Claude Code and Codex.** `/rapid-init` and `/rapid-<mode>` (`$rapid-<mode>` in the Codex CLI), installed once for all your projects with `rapid shortcuts install --global`. `rapid next` guides each step: the agent runs `rapid start`, `rapid check` and `rapid finish`, and you run `rapid approve`.
- **Human gates in your terminal.** `rapid approve`, rejecting, waiving and `rapid finish --merge` show what is decided and ask `[s/N]`. From an agent they are refused with `RAPID1310`, by the missing TTY and by the process tree, which recognizes Claude Code and Codex.
- **`gate.tests` proves what ran.** Only the `test_command` that Rapid OS runs itself satisfies it (`rapid check --gate gate.tests`, without a command); a combined backend and frontend command is counted per component.
- **No PASS without the change.** A run whose tree does not differ from where it started does not get PASS (`RAPID1441`).
- **Bugfix fixes the cause.** A bugfix spec requires `root_cause`, and closing the fix task checks that the run's tests reproduce the bug on the baseline (`RAPID1438`, `RAPID1439`).
- **Worktrees.** Rapid OS creates the run's worktree and refuses one it did not create (`RAPID1450`); `rapid finish --merge` commits on `rapid/<run>` and merges after your `[s/N]`.
- **Conversational onboarding.** `rapid setup` and `/rapid-init`: one stack per component, data access, infrastructure services, per-stack architecture with `gate.architecture`, and documents you confirm or leave as assumptions.
- **Security standards.** `security.md` follows OWASP ASVS 5.0.0, the OWASP Top 10, NIST SSDF and SLSA, with supply-chain settings for pnpm, npm, Yarn and uv; it carries a stamp, `rapid doctor` reports an outdated one (`RAPID1444`) and `rapid setup standards --regenerate` updates it.
- **`/rapid-deploy`: a deploy mode that generates and verifies, and never deploys.** The agent analyzes the repository, asks your profile (prototype, MVP or corporate), and agrees with you on the platform (AWS, Azure, GCP, Cloudflare and PaaS), the IaC (Terraform) and the CI/CD (GitHub Actions, GitLab CI or Jenkins). `rapid deploy scaffold` writes the artifacts in the run's workspace and `rapid deploy verify` checks them; the pipeline or you deploy after the merge.
- **Third-party extras, only if you accept them.** The ponytail skill and the CodeGraph MCP (`rapid extras`). With `rapid extras use`, the agent files and the instructions of each engineering mode say what to use them for.
- **Security workflows per component.** One `rapid-security-<language>.yml` per language, which audits the dependencies in the folder of each component, with each scanner in a job of its own; `rapid setup ci --regenerate` updates them (`RAPID1443`).

### Upgrading from 3.1.x
- Reinstall with `install.ps1` or `install.sh` from the tag `v3.2.0` (see the README). At the end the installer offers to install the shortcuts for your user; if you accept, do not install them in the project as well (`RAPID1321` reports the duplicates).
- In each project, run `rapid doctor` and follow what it reports, then `rapid setup standards --regenerate`, `rapid setup ci --regenerate` and `rapid shortcuts install`.
- A project initialized with 3.1.x has no archetype recorded, so `rapid setup standards --regenerate` has nothing to regenerate, and `rapid doctor` reports `security.md` without ASVS (`RAPID1421`): run `rapid setup set archetype <mvp|corporate> --refresh` first (the previous copies go to `.rapid-os/backups/`).
- `rapid setup ci --regenerate` writes the workflow of the stacks the project declares: check `.rapid-os/standards/tech-stack.md` first (`rapid init --yes` in 3.1 chose `web-modern` when the scanner suggested nothing).
- Add `.rapid-os/** -text` to `.gitattributes` (`rapid doctor` warns with `RAPID1436`; `rapid setup finish` adds it once the onboarding has no open decisions). If `.rapid-os/` is already in commits, run `git add --renormalize .rapid-os/` and commit in the copy where `rapid evidence verify` passes.
- Approving: `rapid approve <gate>` in your own terminal shows what you approve and asks `¿Apruebas <gate>? [s/N]`; only `s` approves, any other answer changes nothing. Rejecting is `rapid approve <gate> --reject --reason "<motivo>"` and waiving `--waive --reason "<motivo>"`, each with its own `[s/N]`; there are no phrases to type.
- A run still open from 3.1.x keeps its rules. If its `gate.tests` was recorded with a command other than `test_command`, run `rapid check --gate gate.tests` again before `rapid approve`.
- Existing bugfix specs without `root_cause` stay valid for their run; new ones need it.
- A project whose `tools` lists several agents and has no `default_harness` no longer falls back to `cursor`: it takes the first one of `tools`, with `RAPID1300`. Set `default_harness` in `.rapid-os/config.json` if you want another one.
- A project that uses pnpm, npm, Yarn, uv or Bundler adds the settings the stack templates ask for (see 3.2.0rc4, Upgrading from rc3), or semgrep `p/owasp-top-ten` fails the security workflow.

- To get `/rapid-deploy`, run `rapid shortcuts install` again (with `--global` if you installed them that way): there are now 10 shortcuts.

### Upgrading from 3.2.0rc7
- Reinstall with `install.ps1` or `install.sh` from the tag `v3.2.0`.
- Projects that use extras need nothing else: `rapid next` adds the mode's instructions from their `.rapid-os/config.json`. To get the new CodeGraph rule in the agent files (the worktree has no index, and that is expected), run `rapid extras use codegraph` again.

### Known issues
- Outside Claude Code there are no hooks, so nothing stops an agent with a shell from writing to `.rapid-os/` directly. In Claude Code the hooks block it on a best-effort basis.
- Evidence is not signed: records written directly under `.rapid-os/` can look valid.
- Research during onboarding arrives in 3.3 (H-37).
- `rapid finish` does not clean up the session (H-35, H-75).
- The tree fingerprint counts git's LF to CRLF conversion as a code change (H-76).
- `gate.tests` passes with the integration tests skipped, because `rapid check` does not load `.env` (H-87).
- The change of a run includes the tracked files that were already modified when it started: they count for `RAPID1441` and `RAPID1442` (H-89). Commit or stash them before `rapid start`.
- `rapid deploy verify` never runs `terraform plan`: you run it with your credentials. A check whose tool is not on `PATH` is `SKIPPED` and the gate can still pass; the agent lists each one at the hand-over.
- Keyless CI (OIDC/WIF) in the Terraform templates is wired for GitHub Actions only.
- `rapid mcp --ide <cursor|antigravity> --scope global` replaces the whole `mcp.json` and drops the `codegraph` entry (the previous file is kept as `.bak`): run `codegraph install` again afterwards.
- There are no mobile stacks or topologies yet (React Native/Expo, Flutter, native iOS and Android): a mobile project can use the governed modes with the `generic` stack, and `backend-only` for its API.

### Changes since 3.2.0rc7

#### Added

- **The engineering modes use the extras the project has turned on.** With `rapid extras use`, the instructions of `rapid next` in `/rapid-feature`, `/rapid-bugfix`, `/rapid-refactor`, `/rapid-hardening`, `/rapid-research` and `/rapid-deploy` say what to use CodeGraph and ponytail for in that mode. Examples: the call path to the root cause in a bugfix, the trust boundaries and the callers of sensitive functions in hardening, and a `ponytail-review` of the diff before verifying. In hardening, ponytail never removes a validation or an access control to make the diff smaller. Without `extras` the instructions do not change. Playbooks carry these texts in an optional `extras` block.
- **CodeGraph in a run's worktree.** The worktree has no index (`.codegraph/` is not versioned). The agent now uses the main checkout's index for the starting code instead of asking you to index the worktree.

#### Documentation

- The deploy mode guide, the CLI reference and `RAPID1448` say that `rapid deploy verify` skips `docker build` when the Docker daemon runs Windows containers. The Spanish CLI reference translates the `rapid setup standards` entry.

---

## [3.2.0rc7] - 2026-12-04 (pre-release)

Seventh release candidate for 3.2.0 (git tag `v3.2.0-rc.7`, PEP 440 version `3.2.0rc7`). It is rc6 plus one feature, a deploy mode, and the fixes found in the rc6 extras. The latest stable release is still `v3.1.1`: the README and the installation docs keep documenting it until the final 3.2.0 release, while the installers pin this tag. If you tried rc6, this is what changes:

- **`/rapid-deploy` prepares a clean deployment, and never deploys.** The agent analyzes the repository (with CodeGraph when the project is indexed), asks your profile (prototype, MVP or corporate) and then the platform, the CI/CD and the environments. `rapid deploy scaffold` writes the Terraform, the pipeline (GitHub Actions, GitLab CI or Jenkins), the Dockerfile or `wrangler.toml` into the run's workspace, and `rapid deploy verify` checks them. The deployment itself is done by the pipeline after the merge, or by you.
- **GCP (Cloud Run) joins AWS and Azure**, and a prototype gets platforms that fit on free tiers.
- **The rc6 extras work as documented:** the PowerShell installer names the agents in its prompts, `rapid extras use codegraph` adds `.codegraph/` to `.gitignore`, and `rapid extras list` checks CodeGraph on Antigravity.

### Upgrading from rc6
- Reinstall with `install.ps1` or `install.sh` from the tag `v3.2.0-rc.7`.
- Run `rapid shortcuts install` again (with `--global` if you installed them that way) to get `/rapid-deploy`: there are now 10 shortcuts.
- Existing projects and runs do not change. Specs without `deploy_plan` keep their digest.
- With CodeGraph in a project, run `rapid extras use codegraph` again if you want `.codegraph/` added to `.gitignore`.

### Known issues
- `rapid deploy verify` never runs `terraform plan`: you run it with your credentials (the hand-over gives you the command), and the generated pipeline runs it before deploying.
- A check whose tool is not on `PATH` (`terraform`, `docker`, `actionlint`, `wrangler`) is `SKIPPED` and the gate can still pass; the agent lists each skipped check at the hand-over for you to review. `docker build` is also skipped when the Docker daemon runs Windows containers.
- Keyless CI (OIDC/WIF) in the Terraform templates is wired for GitHub Actions only; GitLab CI and Jenkins read their credentials from the CI credential store.
- The free tiers in `templates/deploy/free-tiers.json` change without notice: each entry carries its source and the date it was checked, and the agent asks you to confirm them. Railway, Firebase, Neon and the Google Cloud free tier are not listed yet.
- Generated CD covers AWS, Azure, GCP and Cloudflare; the other PaaS platforms deploy through their own git integration.
- Outside Claude Code there are no hooks, so nothing stops an agent with a shell from writing to `.rapid-os/` directly. In Claude Code the hooks block it on a best-effort basis.
- Evidence is not signed: records written directly under `.rapid-os/` can look valid.
- Research during onboarding arrives in 3.3 (H-37).
- `rapid finish` does not clean up the session (H-35, H-75).
- The tree fingerprint counts git's LF to CRLF conversion as a code change (H-76).
- `gate.tests` passes with the integration tests skipped, because `rapid check` does not load `.env` (H-87).
- The change of a run includes the tracked files that were already modified when it started: they count for `RAPID1441` and `RAPID1442` (H-89). Commit or stash them before `rapid start`.
- `rapid mcp --ide <cursor|antigravity> --scope global` replaces the whole `mcp.json` and drops the `codegraph` entry (the previous file is kept as `.bak`): run it before `rapid extras install codegraph`, or run `codegraph install` again afterwards.
- Only ponytail's skills are bundled, not its hooks; VS Code gets CodeGraph but not ponytail (it has no user-level skills folder).

### Detailed changes

### Added

- **`/rapid-deploy`: a governed deploy mode that generates and verifies, and never deploys.** The new `deploy` mode (`rapid start deploy`) and its shortcut prepare a clean deployment of the project:
  - The agent analyzes the repository with `rapid deploy recommend --json` and `rapid scan --json`. It reads the code for the facts that decide a deployment (port, environment variables, health route, workers, local disk, websockets), with CodeGraph's `codegraph_explore` when the project is indexed. Each fact goes into the plan with its `file:line`.
  - It asks your profile first. A **prototype** gets a platform that builds from git (Vercel, Netlify, Cloudflare, Render, Railway, Firebase Hosting, Cloud Run from source) and never Terraform, and `recommend` says whether each option fits entirely on free tiers (`templates/deploy/free-tiers.json`, each entry with its official source and the date it was checked). An **MVP** gets staging and production with a simple pipeline. A **corporate** project gets AWS, Azure or GCP with Terraform, keyless CI (OIDC/WIF), manual approval for production and a security review.
  - The spec carries a `deploy_plan` (profile, platform, IaC, CI, environments, secrets, rollback, smoke check, `code_facts`). `rapid start deploy` refuses an invalid plan with `RAPID1445`.
  - `rapid deploy scaffold` writes the files into the run's workspace and never overwrites one (`<file>.new` beside it): Terraform for AWS (ECS Fargate), Azure (Container Apps) and **GCP (Cloud Run)**; pipelines for **GitHub Actions, GitLab CI and Jenkins**; non-root Dockerfiles with a healthcheck for Python, TypeScript, Go and Java; and `wrangler.toml` for Cloudflare.
  - `rapid deploy verify` checks them and runs `terraform fmt/init -backend=false/validate`, `docker build`, `actionlint` and `wrangler deploy --dry-run` when they are on `PATH` (`SKIPPED` with `RAPID1448` otherwise). It never runs `terraform plan` or `apply`: the hand-over gives you the plan command and says who deploys after the merge.
  - `gate.deploy-verification` counts only `rapid deploy verify`.
- **GCP as a deployment platform:** `rapid deploy gcp`, the `deployment` document question, and `recommend`.
- **The scanner reports more deployment configuration:** `*.tf`, `Jenkinsfile`, `.gitlab-ci.yml`, `app.yaml`, `cloudbuild.yaml`, `azure.yaml`, `render.yaml`, `serverless.yml` and `cdk.json`. `recommend` reuses what the repository already has instead of duplicating it.

### Fixed

- **`install.ps1` named no harness in the extras prompts.** PowerShell read `$Chosen?` as a variable called `Chosen?`, so both questions said "para  [s/N]". They now name the agents chosen, for example "para claude,codex? [s/N]".
- **`rapid extras use codegraph` adds `.codegraph/` to `.gitignore`.** The index is local and rebuilt by `codegraph init`, so it no longer shows up as untracked. A project without `.gitignore` still gets none.
- **`rapid extras list` checks CodeGraph on Antigravity.** It reads `~/.gemini/config/mcp_config.json`, where CodeGraph 1.6.7 writes, and the old `~/.gemini/antigravity/mcp_config.json`, instead of showing `unchecked`.

### Documentation

- The extras guide says what else `codegraph install` sets up: prompt hooks for Claude Code and Codex (Codex asks you to trust them with `/hooks`), anonymous telemetry and how to turn it off, and closing your agents before updating to avoid npm `EPERM` leftovers on Windows. It also covers the Antigravity case where a linked `mcp_config.json` loses the CodeGraph entry, and how to add it by hand.

---

## [3.2.0rc6] - 2026-12-03 (pre-release)

Sixth release candidate for 3.2.0 (git tag `v3.2.0-rc.6`, PEP 440 version `3.2.0rc6`). It is rc5 plus one opt-in feature: third-party extras for your agents. The latest stable release is still `v3.1.1`: the README and the installation docs keep documenting it until the final 3.2.0 release, while the installers pin this tag. If you tried rc5, this is what changes:

- **The ponytail skill and the CodeGraph MCP, only when you accept them.** `rapid extras install <ponytail|codegraph> --harness <id>` installs them for your user: ponytail as a copy bundled with Rapid OS (six skills, pinned to an upstream commit), CodeGraph from npm at a pinned version (`1.6.7`), registered in each harness by its own `codegraph install`.
- **The rules reach the agent.** `rapid extras use ponytail codegraph` adds to `CLAUDE.md`, `AGENTS.md`, `.cursorrules` and the other agent files of the project when to use each one. Without it, the agent files do not change.
- **The installers ask.** After the shortcuts prompt, `install.ps1` and `install.sh` ask `[s/N]` for each extra, for the agents you chose. Nothing is installed without a terminal.

### Upgrading from rc5
- Reinstall with `install.ps1` or `install.sh` from the tag `v3.2.0-rc.6`. If you name agents for the shortcuts, the installer then asks about ponytail and about CodeGraph; answering `N` (or Enter) leaves everything as in rc5.
- Existing projects do not change: their agent files only get the extras section after `rapid extras use <extra>`. With CodeGraph, run `codegraph init` in the project (Rapid OS never does) and add `.codegraph/` to `.gitignore` if you do not want it in the repository.
- If you already use ponytail through its own plugin, keep one: `rapid extras list` shows that copy as `unmanaged`, and installing over it keeps a `.bak` (`RAPID1316`).
- If you already have CodeGraph from npm, `rapid extras list` shows its CLI as `outdated` when it is not `1.6.7`; `rapid extras install codegraph --harness <id>` updates it.

### Known issues
- Outside Claude Code there are no hooks, so nothing stops an agent with a shell from writing to `.rapid-os/` directly. In Claude Code the hooks block it on a best-effort basis.
- Evidence is not signed: records written directly under `.rapid-os/` can look valid.
- Research during onboarding arrives in 3.3 (H-37).
- `rapid finish` does not clean up the session (H-35, H-75).
- The tree fingerprint counts git's LF to CRLF conversion as a code change (H-76).
- `gate.tests` passes with the integration tests skipped, because `rapid check` does not load `.env` (H-87).
- The change of a run includes the tracked files that were already modified when it started: they count for `RAPID1441` and `RAPID1442` (H-89). Commit or stash them before `rapid start`.
- `rapid mcp --ide <cursor|antigravity> --scope global` replaces the whole `mcp.json` and drops the `codegraph` entry (the previous file is kept as `.bak`): run it before `rapid extras install codegraph`, or run `codegraph install` again afterwards.
- Only ponytail's skills are bundled, not its hooks; VS Code gets CodeGraph but not ponytail (it has no user-level skills folder).

### Detailed changes

### Added
- **Third-party extras: the ponytail skill and the CodeGraph MCP, only when you accept them.** `rapid extras install <ponytail|codegraph> --harness <id>` installs them for your user. ponytail is a copy of its six skills bundled with Rapid OS (MIT, pinned to an upstream commit and checked against the SHA-256 in `UPSTREAM.json`), written to the same user-level skills folders as `rapid shortcuts install --global`, with a marker and `.bak` backups (VS Code has no such folder and is skipped). CodeGraph is installed from npm at a pinned version (`@colbymchenry/codegraph@1.6.7`, without install scripts), and its own `codegraph install` registers the MCP server for `claude`, `codex`, `cursor`, `antigravity` and `copilot-vscode`. `rapid extras list` shows their state and `rapid extras remove` takes them away.
- **Their rules in each project's agent files.** `rapid extras use ponytail codegraph` writes `extras` in `.rapid-os/config.json` and regenerates `CLAUDE.md`, `AGENTS.md`, `.cursorrules` and the others with a section `### 🧰 HERRAMIENTAS DEL AGENTE`: use `codegraph_explore` before grep, and apply ponytail without cutting validation, security or what Rapid OS requires. Without `extras`, the agent files do not change. Rapid OS never runs `codegraph init`.
- **The installers ask about each extra.** After the shortcuts prompt, `install.ps1` and `install.sh` ask `[s/N]` for ponytail and for CodeGraph, for the agents you chose. Only `s` installs; without a terminal nothing is installed.
- `rapid doctor`: `RAPID1323` (an extra the project uses is missing for your user, or CodeGraph has no `.codegraph/` index) and `RAPID1324` (a ponytail copy that an earlier Rapid OS installed). `rapid extras` reports `RAPID1325` (unknown extra, `use` outside a project, an altered bundled copy, an unsupported harness) and `RAPID1326` (an npm or `codegraph` step that failed).

---

## [3.2.0rc5] - 2026-11-24 (pre-release)

Fifth and last release candidate for 3.2.0 (git tag `v3.2.0-rc.5`, PEP 440 version `3.2.0rc5`). It brings no new features: only fixes from the end-to-end run of rc4. The latest stable release is still `v3.1.1`: the README and the installation docs keep documenting it until the final 3.2.0 release, while the installers pin this tag. If you tried rc4, this is what changes:

- **`rapid approve` only approves.** Any answer that is not `s` changes nothing. Rejecting or waiving is `--reject`/`--waive` with a real reason (`--reason`) and their own confirmation.
- **Codex is recognized in the process tree.** Its runs are recorded as `codex`, and `rapid approve`, `rapid finish --merge` and the `--accept-*` options refuse it with `RAPID1310`. The default harness is no longer one the project did not choose.
- **Standards follow the version.** `security.md` and `coding-rules.md` carry a stamp; `rapid doctor` reports the outdated ones (`RAPID1444`) and `rapid setup standards --regenerate` brings them up to date.
- **Integrating is `rapid finish --merge`.** After the last approval of a run with a worktree, that is the next step, and the shortcuts no longer ask for a manual commit first.
- **Clearer messages.** `RAPID1343` (`standard_ref` is a single citation), `rapid abort` on a run that already ended, and removing the worktree on Windows (`core.longpaths`).
- **Python dependencies job.** It no longer dumps the requirements file to the log and summarizes each pip-audit advisory once.

### Upgrading from rc4
- After reinstalling, run `rapid doctor` and `rapid setup standards --regenerate` in each project. A project onboarded before rc.5 has standards without the stamp: the ones equal to this version only get the stamp; the ones that differ get `<file>.new` beside them. Compare it with yours, keep your changes in the new one, rename it and run `--regenerate` again so `AGENTS.md`/`CLAUDE.md` take it (until then `rapid doctor` reports the `.new` left beside the standard). The ones nobody edited and that carry an older stamp are replaced, with a copy in `.rapid-os/backups/`.
- Run `rapid setup ci --regenerate` for the change of the pip-audit job: `rapid doctor` reports the security workflows with `RAPID1443`, as in rc4.
- The global shortcuts are updated when you reinstall with `install.ps1` or `install.sh` from the tag, and each project's with `rapid shortcuts install`.
- A project whose `tools` lists several agents and has no `default_harness` no longer falls back to `cursor`: it takes the first one of `tools`, with `RAPID1300` (or the one the process tree detects). Set `default_harness` in `.rapid-os/config.json` if you want another one.
- If you rejected by answering `N` and typing the reason, use `rapid approve <gate> --reject --reason "<motivo>"` now.

### Known issues
- Outside Claude Code there are no hooks, so nothing stops an agent with a shell from writing to `.rapid-os/` directly. In Claude Code the hooks block it on a best-effort basis.
- Evidence is not signed: records written directly under `.rapid-os/` can look valid.
- Research during onboarding arrives in 3.3 (H-37).
- `rapid finish` does not clean up the session (H-35, H-75).
- The tree fingerprint counts git's LF to CRLF conversion as a code change (H-76).
- `gate.tests` passes with the integration tests skipped, because `rapid check` does not load `.env` (H-87).

### Detailed changes

### Fixed
- A "yes" ended in a rejection (H-81). In `rapid approve gate.review` the answer to `¿Apruebas gate.review? [s/N]` arrived empty, approve asked for a rejection reason and took a stray `S` as that reason: the gate stayed `changes_requested` and the run could only be aborted. `rapid approve` without `--reject` now only approves or does nothing: any answer that is not yes (Enter, `N`, anything else) changes nothing, exits 1 and names `rapid approve <gate> --reject --reason "<motivo>"`. `--reject` and `--waive` refuse with `RAPID1333` a missing reason, one under 10 characters or one made only of yes/no answers, always after the TTY and agent barriers (an agent gets `RAPID1310`, with or without a reason), and their own `[s/N]` shows the gate, the reason and the consequence (`FAIL`, `rapid abort` and a new run for a rejection). The shortcuts no longer say that a reason can be typed after `N`.
- Rapid OS did not recognize Codex (H-82). On Windows the commands Codex runs hang from `~/.codex/packages/app-server-daemon/.../codex.exe app-server` (observed in talleres-rc2), and the Codex README installs the CLI as the npm package `@openai/codex`. The process ancestry now recognizes `codex`/`codex.exe` and those two markers, so `rapid approve`, `--reject`/`--waive`, `rapid finish --merge`, `--accept-test-command` and `--accept-reproduction` refuse Codex with `RAPID1310` by its process tree, not only by the missing TTY. The harness of a run is resolved from the process tree after the Claude Code marker and before `default_harness`, and the fallback never picks a harness the project did not choose: with several in `tools` it takes the first one with a `RAPID1300` warning that says so (a Codex run with `tools = codex,claude` was recorded as `cursor`); `cursor` only when `tools` is empty.
- The standards of an existing project did not follow the version (H-79). After installing rc4 the agent did not find in talleres-rc2 the pnpm and uv supply-chain rules rc4 added, because `.rapid-os/standards/*.md` came from the rc2 onboarding. `security.md` and `coding-rules.md` now end with a stamp (`<!-- rapid-os-standard: <name> sha256=<digest> -->`, left out of the agent files); `rapid doctor` reports `RAPID1444` and `rapid setup standards [--regenerate]` shows and regenerates them (see Upgrading from rc4). A standard without stamp but with this version's content is `unstamped`: doctor reports it as info and `--regenerate` only adds the stamp. After renaming a `.new`, the message says to run the command again, and `rapid doctor` reports a `.new` still beside a standard.
- `RAPID1343` was confusing (H-80). It rejected `standard_ref: 'OWASP A03:2025, CWE-1104'` (two citations) and listed the suggestions separated by commas, so they seemed to contain what was rejected. The message now says that `standard_ref` is a single citation, written as it appears in `security.md`, points out several comma-separated citations, and lists the suggestions one per line in quotes.
- Removing a run's worktree on Windows (H-83). `git worktree remove` refused it (untracked files) and with `--force` it failed with `Filename too long`, leaving the worktree unregistered and the folder half deleted. After `rapid finish --merge` the message gives `git -c core.longpaths=true worktree remove --force "<path>"` and `git branch -d rapid/<run>`; the manual closure lists them after the merge; `rapid abort` and a finish without merge warn that `--force` deletes the work that is not integrated.
- The shortcuts told the agent that integrating needs a commit in the worktree first (H-84), and the agent repeated it to the person. Integrating is `rapid finish --merge`, which commits on `rapid/<run>` and merges after the `[s/N]`; the manual commit is only the path of a finish without `--merge`.
- After the last approval, Rapid OS said `Siguiente: rapid finish` even when the run had a worktree (H-88). In talleres-rc2 the person followed it, `finish` gave PASS and the change stayed uncommitted in the worktree. With a worktree the message is now `Siguiente: rapid finish --merge (hace el commit en rapid/<run> y el merge tras tu [s/N])`; without one, as before. `/rapid-next` and `/rapid-approve` say the same. The approve summary shows a passing `gate.tests` as `PASS (E013), se registra en finish` instead of `pending · última evidencia: PASS` (machine gates are acknowledged by `rapid finish`).
- `rapid abort` on a run that had already ended said "cancelado y sesión limpiada" without cancelling anything (H-85). It now says that the run already ended with its verdict and only the session was cleared, and how to undo it (`git revert` and a new run, guide [Undo an approval](docs/guides/undo-approval.md)).
- The Python dependencies job flooded its log and counted each advisory twice (H-86). `uv export -o` also writes the whole requirements file (hundreds of hash lines) to stdout; that output now goes to `/dev/null`. pip-audit said `Found 10 known vulnerabilities` for 5 distinct ones (starlette 0.50.0): with its default service (PyPI), pip-audit 2.10.1 returns the same advisory twice (`PYSEC-2026-161` twice in its JSON, with the same aliases); the lock has no repeated entries. pip-audit now writes JSON, with the same exit code, and a new step prints each advisory once in the log and in the job summary, with how many pip-audit counted.

---

## [3.2.0rc4] - 2026-11-13 (pre-release)

Fourth release candidate for 3.2.0 (git tag `v3.2.0-rc.4`, PEP 440 version `3.2.0rc4`). The latest stable release is still `v3.1.1`: the README and the installation docs keep documenting it until the final 3.2.0 release, while the installers pin this tag. If you tried rc3, this is what changes:

- **Specs from PowerShell.** A spec whose accents became `?` in the PowerShell 5.1 pipe is refused with `RAPID1415`, and the shortcuts send the spec through a UTF-8 file.
- **Progress and decisions.** `rapid status` lists the run's tasks and gates. `rapid approve`, rejecting, `rapid finish --merge` and accepting another test command are decided with `[s/N]` instead of typing a phrase.
- **`gate.tests` proves what ran.** Only the `test_command` that Rapid OS runs itself satisfies it (`rapid check --gate gate.tests`, without a command), and a combined backend and frontend command adds the count of each component.
- **No PASS without the change.** A run whose tree does not differ from where it started no longer gets PASS (`RAPID1441`).
- **Bugfix fixes the cause.** A bugfix spec requires `root_cause`, and closing the fix task checks that the run's tests reproduce the bug on the baseline (`RAPID1438`, `RAPID1439`).
- **Foreign worktrees.** `rapid start` and `rapid next` refuse a worktree that Rapid OS did not create, such as a harness's own isolation (`RAPID1450`).
- **Security workflows.** They audit the dependencies in the folder of each component and fail when a folder has code without a manifest or lockfile; the stack templates ask for the minimum release age and trust settings of pnpm, npm, Yarn, uv and Bundler; each scanner runs in a job of its own.

### Upgrading from rc3
- A spec or a run already created with `?` instead of accents is not repaired by itself: use it as it is, or create a new revision with `rapid spec revise` from a UTF-8 file.
- A bugfix spec without `root_cause` that already exists stays valid for its run; new bugfix specs need it.
- The global shortcuts are updated when you reinstall with `install.ps1` or `install.sh` from the tag, and each project's with `rapid shortcuts install`, so the agent runs the tests with `rapid check` without a command.
- A run opened with rc.3 that recorded `gate.tests` with another command has to run `rapid check --gate gate.tests` again before `rapid approve`.
- The security workflows of an existing project are not updated by themselves: `rapid doctor` reports them (`RAPID1443`) and `rapid setup ci --regenerate` regenerates them. If you edited one, the new one is written beside it as `.new` and yours is not touched.
- A project that uses pnpm, npm, Yarn, uv or Bundler adds the settings the stack templates ask for (`minimumReleaseAge`, `trustPolicy` and `blockExoticSubdeps` in `pnpm-workspace.yaml`; `min-release-age` in `.npmrc`; `npmMinimalAgeGate` in `.yarnrc.yml`; `exclude-newer` in `[tool.uv]`; `cooldown` on the `Gemfile` sources), or semgrep `p/owasp-top-ten` fails the security workflow.

### Known issues
- Outside Claude Code there are no hooks, so nothing stops an agent with a shell from writing to `.rapid-os/` directly. In Claude Code the hooks block it on a best-effort basis.
- Evidence is not signed: records written directly under `.rapid-os/` can look valid.
- Research during onboarding arrives in 3.3 (H-37).
- `rapid finish` does not clean up the session (H-35, H-75).
- The tree fingerprint counts git's LF to CRLF conversion as a code change (H-76).

### Detailed changes

### Changed
- A bugfix fixes the cause, not the symptom (H-67). A bugfix spec requires `root_cause` (`file`, `symbol` or `line`, `how_found`, `explanation`); without it, or with a file that does not exist, `rapid start bugfix` refuses it (`RAPID1438`; `rapid spec create --root-cause-json`). The template locates the cause first, then reproduces it with a red test that runs that code, then fixes it. Closing the fix task runs `test_command` in a temporary worktree with the run's baseline tree plus the new or changed tests: it must fail there (`reproduction_holds` evidence), otherwise the task stays open (`RAPID1439`). In the hand-over `rapid next` shows the cause, the diff lines at it and, apart, the additional defenses (`action.bugfix`), and warns when the fix does not touch the declared cause; the bugfix shortcut names the cause when handing over.
- Approving without typing phrases (H-59). `rapid approve` no longer asks to type `aprobar <gate>` (`rechazar`, `dispensar`): it shows what is approved (run, gate, acceptance criteria, tasks, and `gate.tests` / `gate.architecture` with their evidence ids) and asks `¿Apruebas <gate>? [s/N]`. `s`, `si`, `sí`, `y`, `yes` approve; `N` or Enter offers to type a reason to reject, and an empty reason leaves everything unchanged (exit 1). Without a gate id it decides the only pending human gate; with several, or from an agent or without a TTY, it lists them as before. `--reject --reason` and `--waive --reason` ask `[s/N]` to confirm. `rapid finish --merge` (`integrar <run-id>`) and `--accept-test-command` (`aceptar comando de tests`) also ask `[s/N]` after saying what will be done (`--merge` shows the run, its verdict, the spec title and its acceptance criteria); Enter cancels with exit 1 (a declined merge used to exit 0). `--merge` now also refuses an agent session or an agent ancestor (`RAPID1310`), like `approve`. The phrase did not stop an agent with a pty; the TTY (`RAPID1310`), the ancestry check, the Claude Code hooks and the recorded reviewer stay.

### Fixed
- The security workflow failed on the first push of a project Rapid OS guided (H-77). semgrep with `p/owasp-top-ten` blocked `frontend/pnpm-workspace.yaml` (rules `pnpm-block-exotic-sub-dependencies`, `pnpm-missing-minimum-release-age` and `pnpm-trust-policy`), and bandit never ran because it came after semgrep in the same job. The pnpm stack templates and `security.md` now ask for `minimumReleaseAge: 10080`, `trustPolicy: no-downgrade` and `blockExoticSubdeps: true` in `pnpm-workspace.yaml` (pnpm 10.26 or later; create the file with them when scaffolding), and for the equivalents the same ruleset checks: `min-release-age=7` in `.npmrc` (npm 11.10), `npmMinimalAgeGate: "7d"` in `.yarnrc.yml` (Yarn 4.10), `exclude-newer = "7 days"` in `[tool.uv]` (uv 0.9.17) and `cooldown: 7` on the `Gemfile` sources (Bundler 4.0.13). Every scanner runs in a job of its own: semgrep, bandit, `go vet`, clippy and brakeman (the last three once per component folder), so a finding of one never hides the others.
- The security workflow audited nothing and went green (H-78). In a `fullstack-separated` project (python-fastapi in `backend/`, angular with pnpm in `frontend/`) the dependencies jobs looked for the manifest and the lockfile in the root and said "nada que auditar". The workflows Rapid OS writes now run the jobs that read a manifest once per folder of each component of the topology (`setup.json`), with that folder as the working directory: a `uv.lock` is exported with `uv export --frozen` and audited with `pip-audit --disable-pip`; `requirements.txt` and `pyproject.toml` as before; pnpm, npm or yarn by the lockfile of the folder, and the pnpm version from its `package.json`. A folder with code and no manifest or lockfile fails and says what is missing and where; only a folder that does not exist or has no code yet passes, with a `::warning::` that also goes to the job summary. One-folder topologies run in the root, as before. Each workflow is named like its file (`rapid-security-python`, `rapid-security-typescript`) and starts with a `# rapid-os-ci:` stamp (the SHA-256 of its content). `rapid doctor` reports `RAPID1443` for a workflow an earlier version wrote (by its stamp, or by the digests of the workflows of 3.2.0rc1 to rc3) and `rapid setup ci --regenerate` brings it up to date: it replaces an unedited one (copy in `.rapid-os/backups/`) and writes the new one beside an edited one as `.new`.
- The bugfix reproduction check gave `holds` with 0 failed tests (H-67). It took any output with a summary and a non-zero exit as a reproduction, so with a combined test command a failure of another part of the suite on the baseline (a frontend without dependencies, a flaky or already red test) counted while the new test passed. `holds` now requires the run's tests to make more tests fail on the baseline tree than fail without them (the run's own `gate.baseline` count, or a run of that tree without them), counting one summary per runner (the H-66 parser in `check.py`), and, when the runner names the failed tests, one of them in the run's test files. The check runs `test_command` as `rapid check --gate gate.tests` does (same argv, no shell, a combined command one component at a time); a component that gives no summary while another does makes it inconclusive, not "0 fallidos"; otherwise `RAPID1439` ("fallan otros tests en el baseline, no el de reproducción" when only others fail). An inconclusive check (no summary to count) can be accepted only by the person: `rapid task done <task> --accept-reproduction --reason "..."` (TTY, `[s/N]`, `RAPID1310` from an agent), recorded as `review` evidence that the hand-over and `rapid eval show` list. The bugfix guide states what the check proves (the test fails without the fix and passes with it) and what the person still reviews (that the test runs the code of `root_cause`).
- Nested worktree in hardening (H-71). In the rc.3 end-to-end run on Windows, Codex created its own worktree before `rapid start`; Rapid OS ran inside it and created the run's worktree as its sibling, so the run state stayed in Codex's worktree, `rapid approve` in the person's checkout did not see the run and `rapid finish --merge` integrated there instead of in `main`. `rapid start` and `rapid next` now refuse with `RAPID1450`, writing nothing, when they run in a linked git worktree that is not the worktree of a Rapid OS run, and name the main checkout (first line of `git worktree list`) to run from. The run's own worktree (the `workspace_path` of the active run, or `../<repo>-<run-id>` on branch `rapid/<run-id>`) works as before. The mode shortcuts and `/rapid-next` tell the agent to run Rapid OS from the person's checkout and to let `rapid start --resume --worktree` create the worktree, never the harness's own isolation.
- Specs with lost accents on Windows PowerShell (H-55): `rapid start <mode> --spec-file`, `rapid spec create` and `rapid spec revise` refuse with `RAPID1415`, and write nothing, a spec where any text field has a `?` between two letters or opening a word (`creaci?n`, `A?adir`), which is what the PowerShell 5.1 pipe leaves of accents and `ñ`. The message says how to send it from PowerShell (`Set-Content -Encoding utf8` to a temporary file and `--spec-file <path>`; the BOM is accepted). The `/rapid-feature`, `/rapid-bugfix`, `/rapid-refactor`, `/rapid-hardening` and `/rapid-research` shortcuts tell the agent to use a file on Windows PowerShell and to rewrite the spec to a file when it gets `RAPID1415`.
- Task progress was invisible (H-54): `rapid status` showed only `Tasks: 0/4 terminal` and the spec's `tasks.md` stays `[ ]`. It now lists each task of the active run, or of the last run, with its state and the evidence ids that back it (`T002 [done] <title>  (evidencia: E003)`), and the gates with their state; `--json` adds `title` and `evidence_ids` to each task, `status` and `evidence_ids` to each gate, and `last_run` with no active run. A pending task or gate that already has evidence shows the result of its last one (`gate.tests [pending · última evidencia: PASS]`, `T004 [pending · última evidencia: FAIL (esperado)] <title>`; `last_evidence_result` in JSON). `tasks.md` of new spec revisions says under the title that task state lives in the run (`rapid status`); revisions already stored keep their `tasks.md` and digests.
- A story was handed over for approval while the agent advised against approving it (H-56). In `await_human_approval`, `rapid next` (text and `--json`) brings `acceptance` (the criteria of the run's spec revision) and `commands` with approve (`rapid approve <gate>`, which allows `rapid finish`) and reject (`rapid approve <gate> --reject --reason "<motivo>"`: the gate stays `FAIL` for the run, then `rapid abort` and a new run). The work shortcuts review each criterion with its evidence before handing over; if a criterion is not met, a test fails (integration tests too, with the services the person started) or the agent would advise against approving, they fix it and run what `rapid next` asks for again, and they only stop earlier for something that depends on the person.
- `rapid check` read the command's output with the Windows code page (H-57): the UTF-8 of Vitest (`✓`, `⎯`, `❯`) broke the reader with `UnicodeDecodeError`, the log lost the output and the test summary was not counted (`rapid task done` too). The output is now decoded as UTF-8 with replacement, and so is the output of git and `packwerk check`; `PYTHONUTF8=1` is no longer needed.
- The evidence of `gate.tests` did not prove what ran (H-68, H-61). `rapid check --gate gate.tests -- python -c "print('==== 31 passed, 7 skipped in 1.00s ====')"` passed and satisfied the gate, `rapid finish` gave PASS with it, and a script in `%TEMP%` (written because the agent could not quote the `python -c` of the test command in PowerShell) was accepted too. Now `rapid check` without a command runs the configured `test_command` itself (its argv, without a shell), `rapid next` proposes `rapid check --gate gate.tests` (and `--gate gate.baseline`, `--task T00N`, `--expect fail --task T001`) without argv, and the shortcuts tell the agent to run the tests that way. A check of `gate.tests` or `gate.baseline` with another command is recorded as a normal check, without the gate, with `RAPID1440` and the command to run. Only the person can accept another command, in their terminal: `rapid check --gate gate.tests --accept-test-command "REASON" -- <command>` asks `[s/N]` and records the reason, the argv and the SHA-256 of each file argument. `RAPID1435` did not fire in that refactor because the baseline kept no `command` (the combined test command is longer than 200 characters, and a Windows path has backslashes): every test check now records `argv_digest`, and `rapid finish` compares the digests, or, for older evidence, whether each check ran `test_command`.
- A combined test command was counted by its last summary only (H-66): with a backend and a frontend, `gate.tests` recorded `2 passed` (Angular) and not the 31 backend tests, so a refactor compared only the frontend with its baseline. When `test_command` is the combined command Rapid OS builds, `rapid check` runs each component by itself, adds the counts and keeps the breakdown per component in the evidence (`components`). With any other command the parser adds one summary per runner it recognizes (pytest, unittest, vitest, jest, karma/jasmine, `go test -v`, `cargo test`); a single runner counts as before.
- A run could end in PASS without the change it declares (H-70): with the refactored file returned to its previous version, `rapid finish` gave PASS and `git diff <baseline> -- backend` was empty. `rapid finish` records `file_change` before its refusals, so an earlier attempt with the change left that evidence behind. In `feature`, `bugfix`, `refactor` and `hardening` runs, when the tree outside `.rapid-os/` does not differ from where the run started (`start_head` plus `start_untracked`), that evidence no longer gives PASS: `RAPID1441`, and the run stays open. A run that never changed anything is `UNVERIFIED`, as before. `rapid next` says it in `await_human_approval`, before the approval. A change that touches no `affected_path` of the spec is a warning in `rapid next` and `rapid finish` (`RAPID1442`). `research` does not change. `rapid next` in text mode now prints its notes (`Nota: ...`).

---

## [3.2.0rc3] - 2026-11-09 (pre-release)

Third release candidate for 3.2.0 (git tag `v3.2.0-rc.3`, PEP 440 version `3.2.0rc3`). The latest stable release is still `v3.1.1`: the README and the installation docs keep documenting it until the final 3.2.0 release, while the installers pin this tag. If you tried rc2, this is what changes:

- **Data access per stack.** Onboarding has a new step, `choose_data_access`: each backend stack names one ORM, query builder, driver or ODM, and `tech-stack.md` and the `data-model` action carry it.
- **Hono and Cloudflare.** New stack `hono` (Cloudflare Workers) and deployment template `cloudflare`, with compatibility notes when a data access option or a service has no equivalent in Workers.
- **Line endings on Windows.** `rapid setup finish` and `rapid init` write `.rapid-os/** -text` to `.gitattributes`, so `core.autocrlf` no longer breaks the evidence when you clone on Windows. `rapid doctor` warns with `RAPID1436` when the rule is missing.
- **Unconfirmed drafts.** `rapid start` and `rapid next` remind you of onboarding documents that are still drafts, with the command that confirms them.
- **Research runs.** `rapid task done` in a `research` run no longer runs the test command; the task closes as `UNVERIFIED`.

### Upgrading from rc2
- In a project that already has `.rapid-os/` in commits, run `rapid setup finish` to add the rule to `.gitattributes`. A `.rapid-os/** -text` line you added by hand also counts.
- Then, in the copy where `rapid evidence verify` passes, run `git add --renormalize .rapid-os/` and commit. Do not renormalize in a clone that already fails: bring `.rapid-os/` from the good copy. `rapid doctor` warns with `RAPID1436` until the rule is there.

### Known issues
- Outside Claude Code there are no hooks, so nothing stops an agent with a shell from writing to `.rapid-os/` directly. In Claude Code the hooks block it on a best-effort basis.
- Evidence is not signed: records written directly under `.rapid-os/` can look valid.
- Research during onboarding arrives in 3.3 (H-37).

### Detailed changes

### Added

- Data access per stack: every backend stack declares `data_access` (ORM, query builder, driver or ODM, with engines, runtimes, migration commands or schema validation, notes and official sources). New onboarding step `choose_data_access`, `rapid setup set data-access <id> [--component backend]` and `--recommended`; a single compatible option is fixed and reported. It is stored in `setup.json` as an optional field. `tech-stack.md` names the option chosen and the `data-model` action carries its commands.
- Stack `hono`: Hono on Cloudflare Workers, with PostgreSQL and MySQL through Hyperdrive. `rapid setup set services` rejects RabbitMQ, Kafka and other engines it cannot use, naming the platform's alternative. The scanner suggests it from the `hono` dependency.
- Deployment template `cloudflare` (`rapid deploy --target cloudflare`). The scanner detects `wrangler.json` and `wrangler.jsonc` as well as `wrangler.toml`. The `deployment` action carries `platform_notes.cloudflare` when the backend's data access option (the recommended one if none was chosen) or a decided service (`@now` or `@later`) has no equivalent in Workers, with the platform's alternative and without blocking. One map in `rapid_os/domain/data_access.py` gives those alternatives, and a test checks that `hono.json` and the Cloudflare template say the same.

### Changed

- The stack templates name one data access option instead of several (`Prisma / Drizzle`, `TypeORM / Prisma / Drizzle`, `Spring Data JPA / JDBC`). `hosting_fit` accepts `edge`. `gate.architecture` also forbids `drizzle-orm` and `kysely` in the domain layer of `node-fastify` and `node-nestjs`.

### Fixed

- The live smoke test of `docs-deploy.yml` looked for the Spanish heading at the English route `/tutorials`, so every deployment ended in failure after publishing the site. It now checks each language at its own route, and a test without network access compares those headings with their source pages.
- The README no longer says that `main` is at `3.2.0.dev0`.
- With `core.autocrlf=true` (the default of Git for Windows) git changed the line endings of evidence artifacts when adding and when checking out, and `rapid evidence verify`, `rapid eval show` and `rapid validate` failed in a clone with `RAPID1205` and `RAPID1223`. `rapid setup finish` and `rapid init` now write `.rapid-os/** -text` to `.gitattributes` (a managed block between `RAPID-OS:BEGIN` and `RAPID-OS:END`; the rest of the file is not touched), `rapid doctor` warns when the rule is missing (`RAPID1436`), and a failed comparison of a text artifact names the probable cause and the repair (`RAPID1437`). Verification stays strict: a converted file is still rejected. A `.rapid-os/** -text` line the person added by hand outside the managed block counts as the rule, and the block is not added again.
- `rapid doctor` gave `RAPID1321` in every project because it compared all the harnesses Rapid OS knows. It now compares the agents chosen in the project; without a configured project it does not warn.
- Updating Rapid OS made `rapid validate --strict` fail with `RAPID1403` on documents confirmed before a section was required. For a document confirmed with an earlier set of required sections the diagnostic is now informational and points to `rapid setup doc <id> --reopen`. `setup.json` records that set (`confirmed_bank`) at each confirmation, and a document without it counts as earlier; one confirmed with the current sections keeps the warning.
- `rapid task done T00N` without `--no-check` ran the test command in a `research` run and exited 2 when there was no code yet. In that mode it now behaves as with `--no-check` (same record, `UNVERIFIED`) and says so in one line; `rapid check` evidence of the task counts as usual. Other modes do not change.
- `/rapid-init` let an agent take the agents, the archetype and the topology from its memory of other projects without asking. The shortcut now says that agents, archetype, topology, AI and test command are the person's decisions in each project: a remembered preference can only be offered as a recommendation that names its origin, a choice different from the catalog's is said and asked, and `rapid setup set test-command --recommended` comes first for the test command.
- The review of the drafts promised that each run would remind the person of an unconfirmed document, but `RAPID1408` only appeared in `validate` and `doctor`. The action of `rapid start` and `rapid next` now carries `unconfirmed_docs` (id and file) while there are drafts, the text output says so in one line with `rapid setup doc <id> --confirm`, and the work shortcuts tell the agent to mention it once and ask before implementing anything that depends on those assumptions, without treating them as rules or confirming them. The text of the review describes exactly this.
- `rapid eval show`, `rapid evidence list` and `rapid evidence verify` without `--run` failed with an argparse error. They now use the active run or, if there is none, the last one closed, and the text output starts with `Run: <id>`; without runs they fail with a clear error (`RAPID1221` or `RAPID1202`).
- Rewriting a draft with `rapid setup doc <id> --source drafted --replace` left `docs/<file>.<ts>.bak` beside the document, and it reached the first commit. When the previous file is an agent's draft, its copy now goes to `.rapid-os/backups/` (the last 5); only content from a person keeps its copy beside the document.
- `rapid check -- <experiment> --task T00N` in a `research` run warned that it could not read a test count, which does not apply to a spike: the exception for research read a mode the execution contract does not have. The mode now comes from the run's spec revision.

---

## [3.2.0rc2] - 2026-11-04 (pre-release)

Second release candidate for 3.2.0 (git tag `v3.2.0-rc.2`, PEP 440 version `3.2.0rc2`). The latest stable release is still `v3.1.1`: the README and the installation docs keep documenting it until the final 3.2.0 release, while the installers pin this tag. If you tried rc1, this is what changes:

- **Evidence integrity (ruleset 3).** In new runs, `PASS` needs real tests run by `rapid check` and a human approval made with `rapid approve`; plumbing no longer satisfies those gates.
- **Windows.** Text sent through stdin is read as UTF-8 whatever the console code page, `rapid check` finds `.cmd` executables, Git calls in worktrees handle long paths, and a smoke job checks a real wheel on Windows in CI.
- **Runs with a worktree.** `rapid finish` reports the real paths and safe commands when the worktree is dirty, and `rapid finish --merge` commits and merges after the person's written confirmation.
- **Hardening findings.** Rapid OS calculates the score from the CVSS v4.0 vector, and the declared severity must match it.
- **BaaS providers.** `fullstack-baas` decides Supabase or Firebase like any other stack.
- **`/rapid-research`.** It says how to research and where to save the findings with their sources, and `rapid attach` is pre-approved in that mode.
- **Specs from rc1.** Specs written with rc1 or 3.1 still read and validate; you do not need to rewrite them.

### Known issues
- Outside Claude Code there are no hooks, so nothing stops an agent with a shell from writing to `.rapid-os/` directly. In Claude Code the hooks block it on a best-effort basis.
- Evidence is not signed: records written directly under `.rapid-os/` can look valid.
- Research during onboarding arrives in 3.3 (H-37).

### Detailed changes

### Changed
- README: the hero states what Rapid OS does (the agent says it is done, and Rapid OS checks that with evidence it runs itself and with your approval), the shortcuts come first, and a new table says what each harness guarantees and what it does not.
- Packaging: the license uses the SPDX form (`license = "MIT"`, `license-files = ["LICENSE"]`, PEP 639), which needs `setuptools>=77.0.3` to build; the license classifier is gone because PEP 639 does not allow both.

### Added
- Community files: `SECURITY.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md` (Contributor Covenant 2.1), issue forms and a pull request template.
- CI: a Windows smoke job (`windows-smoke.yml`, `scripts/windows_smoke.py`) builds the wheel, installs it in a clean venv and checks `rapid --version`, a minimal onboarding, a spec with accents through a pipe (H-29), `rapid check` with a `.cmd` executable (H-32) and the regression tests of those fixes.

### Security
- Every `uses:` in the workflows and in the CI example of the docs is pinned to the full commit SHA of a published tag, with a `# vX.Y.Z` comment (the same commit the moving tag pointed to), and `.github/dependabot.yml` keeps the pins current. A test refuses a `uses:` without a 40-character SHA.
- Evidence integrity, ruleset 3 (external 3.2 audit, R1–R5 and P1-3). Before, a run could reach `PASS` without real tests and without a real human approval. New runs record `ruleset_version: 3` in their contract and are evaluated with it; reports saved with ruleset 1 or 2 still replay with their own rules, and runs created before keep ruleset 2.
  - Test gates (`gate.tests`, `gate.baseline`) only count evidence produced by `rapid:check` whose output had a counted test summary (`counted`, now in the payload) or whose argv is exactly `test_command` (`test_command`), with at least one test executed and a recorded `tree`; anything else leaves the gate `unverified`. `rapid check --kind test` on a command without a summary records a `command_result` and says so (`RAPID1432`), and `rapid next` returns `verify` with the reason instead of asking for approval.
  - `rapid evidence add` refuses the producers reserved to Rapid OS (`rapid:*`), a `review` from `user`, and the review fields `via`, `tree` and `accepts` (`RAPID1430`); the ledger still reads them.
  - `rapid run gate` refuses human gates (`RAPID1431`): only `rapid approve <gate>`, in the person's terminal, moves them; in ruleset 3 a human gate only counts with a review written by `rapid approve` (`via: rapid:approve`).
  - `rapid approve` records the approved working tree; `rapid finish` refuses code that changed after the approval and names the files (`RAPID1433`), and `rapid approve` can approve the gate again on the new code.
  - Fail closed: in a run of ruleset 3, test evidence without a readable tree counts as unverified code for `rapid next`, `rapid approve` and `rapid finish` (`RAPID1434`).
  - A test command other than the baseline's blocks `rapid finish` (`RAPID1435`) unless the person accepts it in their terminal with `rapid finish --accept-test-command "REASON"` (the same agent and TTY checks as `rapid approve`); the acceptance is recorded as evidence with the reason.
  - The manual walkthrough (`docs/tutorials/first-governed-project.md`, also in Spanish) now reaches `PASS` with the daily commands only (`start`, `next`, `check`, `task`, `approve`, `finish`); the plumbing (`evidence add`, `run gate`) moved to a reference section that says it does not satisfy test or human gates.
  - Out of scope: an agent with a shell can still write files under `.rapid-os/` directly (in Claude Code the hooks block it); closing that fully needs a channel outside the agent's reach.

### Fixed
- Mode templates: the `feature` spec template no longer suggests Rapid OS's own paths (`rapid_os/orchestration/`, `Pruebas unitarias en tests/`) to the user's project. `/rapid-research` asks for `rapid check -- <comando>` only when the experiment runs code.
- `/rapid-research` shortcut. Its loop and the Conductor ask for `rapid attach`, but the template did not list it in `allowed-commands`, so Claude Code asked for permission at the mode's central step; `attach` is now pre-approved for research only. The shortcut now says how to research: the harness's own web search and MCP servers (Rapid OS does not search), an experiment in the repo over an article's opinion, findings saved with their sources in `experiments/<id-de-la-spec>/T00N.md` before `rapid attach --task T00N`, the task closed with the `action.after` that already carries `--no-check`, and no invented sources. The five mode spec templates (`templates/modes/*.json`) no longer carry Rapid OS's own repo constraints ("Sin nuevas dependencias", "Python stdlib 3.10-3.13") into the user's project: one neutral constraint points to the project's tech stack instead. In research, `affected_paths` is `experiments/<id-de-la-spec>/` and T002/T003 name the findings file.
- Specs written before hardening findings (3.1, 3.2.0rc1; H-38). `revision.json` without `findings` has a content digest computed without that key: `SpecRevision.from_dict` accepted it, but the spec registry and the run/spec binding compared the new digest, so `rapid validate` reported `RAPID804` (and `RAPID1003`) for every such spec, and a hardening run with a report ended `rapid validate` with a traceback. One rule (`SpecRevision.matches_content_digest`) now serves all three: the current digest, or the legacy one for a revision stored without `findings`. The evaluation reads the spec revision the run is pinned to, and a spec that cannot be read is a diagnostic with its code in `rapid validate` and `rapid eval`, never a traceback.
- Windows (3.2.0rc1 e2e, H-29): specs and documents sent through stdin were read with the console code page (cp1252) and stored as `vÃ¡lidas`, `MÃ³dulo`, `dueÃ±o`, and a spec id came out `...notificacia3n-de`. Text handed over as data (`rapid start --spec-file -` and `<path>`, `rapid setup doc --file`, `rapid setup stack --custom --file`) is now read as bytes and decoded as UTF-8 (a BOM is accepted), `sys.stdin` is reconfigured to UTF-8 when it is not a terminal, and text that is not UTF-8 is refused with `RAPID1424` instead of being stored altered. `rapid doctor` warns with `RAPID1425` about a saved spec or onboarding document that already holds UTF-8 read as cp1252 (saved specs are not rewritten: create a revision with `rapid spec revise`). `read_text_best_effort` no longer falls back to the platform encoding.
- Windows (H-32): `rapid check` resolves the executable with the `PATH` and `PATHEXT` before running it (`pnpm`, `npm`, `yarn` are `.cmd` shims that `subprocess` does not find without a shell); the argv compared with `test_command` and recorded stays as typed. The combined test command for two components resolves each executable the same way, runs them all and exits 1 if any exit code is not 0 (`max()` hid a process killed by a signal), uses a `python`/`python3` that exists or this interpreter, and `rapid setup next` prints it quoted.
- `rapid doctor` and `rapid start` warn with `RAPID1426` when `test_command` cannot be run, proposing the stack catalog's command with the new `rapid setup set test-command --recommended` (it lists each component's command and applies the combined one without typing it); `rapid setup` records the SHA-256 of the agent files it generates in `.rapid-os/generated.json` and warns with `RAPID1427` before overwriting one that was edited by hand (the previous copy goes to `.rapid-os/backups/`; a change of line endings alone is not an edit, and `generated.json` is versioned with the project).

- Worktree closure: `rapid finish` reports the real paths and safe commit/merge/remove commands when a run worktree is dirty; `--merge` requires the person's written confirmation, commits on `rapid/<run-id>`, and merges into the source checkout. Windows worktree Git calls enable `core.longpaths` per command, and `rapid doctor` warns about long evidence paths.
- Run guidance and validation: pending approvals make `rapid finish` exit nonzero and `rapid next` lists each exact approval command; `rapid check` refuses terminal runs; invalid approval IDs list pending gates; approval accepts quoted confirmation text. Finished runs with reports do not make strict validation fail, shipped placeholders no longer trigger RAPID110, stale eval reports explain the evidence change and refresh command, and home-folder `rapid setup next` reports RAPID1417.
- Verification integrity (3.2.0rc1 e2e, H-28 and H-27). A `rapid check` bound to `gate.baseline`, `gate.tests` or a task of a mode that needs tests is recorded as `test_result` with its count whenever its output has a summary of pytest, unittest, vitest, jest, `cargo test` or `go test -v`, even if its argv is not exactly `test_command` (before, `uv run --directory backend pytest -q` against `pytest` became a `command_result` without a count and the refactor protection switched itself off). `rapid check` always prints the count, and says so when a test run has none. In a refactor, a baseline without a count makes `rapid next` return `blocked` with the instruction to repeat it, and the lost-coverage comparison also applies mid-run; a different command for the baseline and the latest test run is warned in `rapid next` and `rapid finish`.
- Every `rapid check` records a digest of the working tree (`tree`) and each test run its `command` (both optional in the evidence). `rapid next` before asking for approval, `rapid approve` and `rapid finish` compare the tree with the one the last `gate.tests` check saw: if it changed they ask for a new check and name the files (`RAPID1423`; `approve` and `finish` refuse). Evidence from before still reads and is not judged.

### Added
- BaaS providers (3.2.0rc1 e2e, H-25): in `fullstack-baas` the `baas` component is decided like any other stack. The catalog has `supabase` and `firebase` (`templates/stacks/baas/`) with the usual factors plus `data_model`, `auth`, `realtime`, `server_functions`, `local_development` and `exit_strategy`, each with official sources; `rapid setup next` offers `choose_stack` for `baas` and `rapid setup set stack <id> --component baas` works. Every stack decision in `setup.json` records `decided_by` (`person` or `agent`; `--decided-by agent` when the person delegates, which `tech-stack.md` and `rapid setup show` report). `standards/topology.md` of `fullstack-baas` is written for the frontend (server-rendered or SPA) and the provider instead of assuming Next.js. `architecture.json` limits the provider SDK to the `data-access` layer and one client in `shared` (`restricted_import`, also outside the modules) and applies the module rule to `supabase/functions/<m>` or `functions/src/<m>`; the Deno `npm:` and `jsr:` specifiers are read without the scheme. `security.md` and the CI workflow add the provider's rules (RLS, deny-by-default rules, App Check, key and credential handling) and their tests. `rapid setup finish` writes `.env.example` with the provider's local variables and lists `supabase init`/`supabase start` or `firebase init`/`firebase emulators:start` as actions of the person; the recommended test command combines `supabase test db` with the frontend's, or wraps the frontend's in `firebase emulators:exec`. `data-model`, `architecture` and `deployment` require the provider's sections, the scanner detects Firebase (`firebase.json`, `.firebaserc`, the `firebase` dependency) and suggests a provider with any frontend, `templates/mcp/firebase.json` offers the Firebase MCP server, and `rapid deploy` gains `netlify` and `firebase-hosting` (and a Supabase section in `vercel`).
- Data model and document stores (H-25): `docs/DATA_MODEL.md` follows the data model decided, from the `database` service or the BaaS provider: relational (`postgresql`, `mysql`, `mariadb`, `supabase`) asks for tables and migrations; documents (`mongodb`, `firebase`) asks for collections, document shape, indexes and schema validation instead of migrations (conditions `model:relational` and `model:documents`; a question of a document bank can carry `when`). The scaffold hint follows it. `security.md` adds NoSQL injection for document stores (CWE-943, OWASP A05:2025) and, with `database:mongodb`, authentication always on and the port on `127.0.0.1`; a change of provider or database engine rewrites a `security.md` Rapid OS wrote.
- Architecture baseline per run (H-26): `rapid start` stores a photo of the violations the project already has (file, rule and import, without the line) in `session.json` (`start_architecture`). `rapid arch check --new-only` — what `rapid next` now proposes for `gate.architecture` — and the final check of `rapid finish` fail only for violations that are not in the photo; the previous ones are reported as debt ("N violaciones previas; no bloquean este run", with `/rapid-refactor` as the way to pay it). `rapid arch check` with no flag still lists and fails on all of them; `--json` marks each violation `new` or `previous` and adds `counts`, `new_only` and `baseline`. In a `refactor` run, touching a file that has a previous violation makes it count. The photo counts occurrences (a repeated import in a file that had one is new) and, outside refactor, a previous violation whose file was moved stays previous. With no active run, a closed run or a run without a photo (started before this) every violation is previous and nothing blocks.
- The `layer` violation message says where the stack assembles a module's dependencies when the entry layer imports `infrastructure/` (or `data-access/`): `composition` in `architecture.json`, per stack (for `python-fastapi`, `app/main.py` or the module's `public.py`). A rule written before the field still loads.
- Topology `backend-only` (one backend component, no frontend and no `backend/` folder), with its template, catalog entry, architecture (the rule lives at the project root) and tests. `/rapid-init` offers it when the brief describes an API or a service without an interface.
- `rapid setup next` for the `architecture` document carries `standard[]` (and `standard_instruction`): per component, the folders, public entry point, layers and dependency rules `standards/architecture.md` will state, from the same catalog, so the draft cites them instead of inventing others.
- `set_test_command` recommends the command of the decided stacks from the catalog when the repository is empty (`test_commands.root` / `subdir` in each stack sidecar), run from the project root: `uv run --directory backend pytest`, `pnpm --dir frontend exec vitest run`; with two components it is one argv that runs both, and `components[]` lists each.
- Stack sidecars list what the stack generates (`gitignore`), and `rapid setup finish` appends it to the project's `.gitignore` (an existing file only; Rapid OS still never creates one on its own).

### Fixed
- Onboarding (3.2.0rc1 e2e): `rapid setup finish` installs the Claude Code hooks in the project when `claude` is among the agents, without copying the skills; `rapid shortcuts install --global --harness claude --hooks` inside a project installs user skills and project hooks (outside a project it is `RAPID1413` with the way out); `RAPID1321` also reports a `/rapid-*` installed both for the user and in the project (`install`, and `doctor`).
- Stack templates: a frontend next to a separate backend no longer declares `Database: PostgreSQL + pg`; with `ai` on the orchestration library (`LangChain / CrewAI / LangGraph`) is a decision to make, not an imposition; the Python version in `tech-stack.md` comes from `.python-version`, `requires-python` or the environment and says where from.
- `rapid setup doc <id> --confirm` and `--reopen` (a status change) keep the previous copy in `.rapid-os/backups/` instead of leaving `docs/<name>.md.<n>.bak` in the repository.
- `rapid setup show` says whether a drafted document is a draft or confirmed; `rapid doctor`/`validate` no longer warn `RAPID203` for `standards/business.md` when `docs/BUSINESS_RULES.md` exists, and `RAPID908` explains how the harness is resolved instead of saying "fallback: cursor" when agents were chosen.
- The local services notice no longer says the harness sandbox cannot run Docker: the person starts the services, and with them up the agent uses them (`DATABASE_URL`) for migrations and integration tests.
- `rapid hook` decodes stdin as UTF-8 with an optional BOM and, when the JSON is not valid, logs how many bytes arrived and how they start in `hooks.log`; the manual test with a file (`cmd /c "rapid hook pre-tool < payload.json"`) is documented.
- Run closure and gates (3.2.0rc1 e2e): `rapid approve --reject` asks for `rechazar <gate>` (and only accepts that); `RAPID1332` on a decided or rejected gate explains the way out (`rapid abort` before `rapid finish`; after it, `git revert` and a new run) and links the new guide "Undo an approval"; the last approval prints `Siguiente: rapid finish ...`.
- A rejection keeps its `--reason` in the evidence (`review.payload.reason`, optional) and `rapid next` hands it to the agent: the `blocked` action has a new `rejection` field (`gate_ids`, `reviewer`, `reason`) and the text in `instructions`; `/rapid-next` and the mode shortcuts use it when they open the new run.
- After `rapid finish`, `rapid next` offers the next open story of the brief (`author_spec` with `seed`) instead of `done`; `rapid finish` ends with "Rapid OS no hace commit: revisa los cambios y haz commit tú" and the shortcuts no longer suggest otherwise.
- New `rapid setup story <ID> --reopen` unticks one story of the brief (only that line), the inverse of the tick `rapid finish` does.
- Evidence artifacts are stored with a short name (`artifacts/E002/1.log`) and keep their origin in the record (`artifacts[].source`, optional): the old layout copied `.rapid-os/scratch/checks/<run>/1.log` inside, ~190 extra characters that pushed a clone past the 260 of a Windows path. Records written before still read.
- From the home folder `.rapid-os` is the Rapid OS installation: `rapid doctor` says "No estás en un proyecto" instead of false errors, and every command that writes state refuses with the new `RAPID1417` instead of writing `setup.json` into the installed checkout.
- Spec ids transliterate accents and `ñ` (`teléfono` is `telefono`, not `tel-fono`); ids created before stay valid.
- `rapid arch check` now reports `cross_module`, `layer`, `shared` and `init_reexport` violations when a component lives in a subfolder (`root` is `backend/` or `frontend/` in a separated fullstack): absolute Python imports (`app.modules...`), the `@/` alias and bare `src/...` paths are resolved inside the component's root. Before, they never matched `modules_root` and the check reported `Arquitectura OK` over violating code.
- `rapid finish` runs `gate.architecture` again on the final state of the code before the verdict. A violation added after the gate passed ends with `RAPID1422` (exit 1, the violations listed, the run left open with no verdict) instead of `PASS`.
- A Python file that does not parse with the Python running Rapid OS (newer syntax, such as `except A, B:` from PEP 758 on 3.14) is no longer skipped: its imports are read line by line (including parenthesized, multi-line lists), `rapid arch check` warns `leído sin AST: sintaxis más nueva que el Python de Rapid OS (3.x)` (`warnings[]` in `--json`) and the file is judged like any other.

---

## [3.2.0rc1] - 2026-10-28 (pre-release)

Release candidate for 3.2.0 (git tag `v3.2.0-rc.1`, PEP 440 version `3.2.0rc1`). The latest stable release is still `v3.1.1`: the README and the installation docs keep documenting it until the final 3.2.0 release, while the installers pin the release candidate tag. The installer start message says "release candidate" when the tag contains `-rc`.

### What enters 3.2
- Setup and onboarding: `rapid setup` conductor and user-level `/rapid-init`.
- Per-component stack catalog and topologies.
- Infrastructure services with `compose.yaml`.
- Security baseline and security CI.
- Modular monolith with `rapid arch check`.
- `review_drafts` and `rapid setup doc <id> --confirm`.
- Seed stories.
- T001 scaffold task in an empty repository.
- `rapid deploy`.
- `rapid shortcuts install --global`.

### Known issues
- H-04: `--confirm` leaves a `.bak` copy.
- H-07: there is no API-only topology.
- H-09: `--global` does not install the hooks.
- H-10: messages mix Spanish and English.

The detail of each change is listed below, under the former `[Unreleased]` heading.

### Detailed changes

### Added
- Per-component stack catalog: `templates/stacks/<component>/<id>.json` and `.md`. Backend: `python-fastapi`, `python-django`, `node-nestjs`, `node-fastify`, `go`, `rust-axum`, `ruby-rails`, `dotnet-aspnetcore`, `java-spring-boot`, `kotlin-spring-boot` and `php-laravel`. Frontend: `react-vite`, `nextjs`, `angular`, `vue-vite`, `nuxt`, `svelte-vite`, `sveltekit` and `astro`. Each entry carries the eleven qualitative `factors` (performance, memory, cold start, concurrency, typing, productivity, learning curve, maintainability, ecosystem maturity, job market and hosting), each with its official `sources`, plus `fits`, `avoid_if`, `default_test_command`, `package_manager` and `supported_services` (service engines with their driver). An incomplete entry is `RAPID1401`. Page `docs/concepts/stacks.md`.
- Topologies declare their `components` (`front-end-only`: `frontend`; `fullstack-separated`: `frontend` and `backend`; `fullstack-baas`: `frontend` and `baas`; `doc-site`: `docs`) and `SetupState.stacks` stores one stack per component. `choose_stack` is emitted per component (with `factors`, `factor_sources`, `questions` and the `instruction` on how to recommend) and `rapid setup set stack <id> [--component frontend|backend]` fills one or, if the framework covers several (`nextjs`, `nuxt`, `sveltekit`, `ruby-rails`, `python-django`, `php-laravel`), all of them. The questions in `stack-questions.json` are now: team languages, load and latency, infrastructure budget, real time, compute-intensive or AI/ML, maintenance horizon and organizational constraints.
- Compatibility: a `setup.json` with `stack` is read as `stacks` without losing anything (`python-api` → backend `python-fastapi`; `python-ai` → `python-fastapi` and `ai: yes`; `nodejs-ai` → `node-fastify` and `ai: yes`; `web-modern` → `nextjs`; `frontend-creative` → `react-vite` with the creative profile; `docs-modern` and `generic` are kept) and the previous ids are still accepted in `rapid setup set stack` and `rapid init --stack`. A finished onboarding is not reopened because of a component that never had to decide. Guide `docs/guides/setup-json-migration.md`.
- Idiomatic architecture per language (extends the modular monolith): `architecture.json` gains `roles`, `module_pattern`, `public_contract`, `public_policy`, `public_dirs`, `namespace_root`, `aliases`, `pure_layer`, `delegate`, `complementary` and `rules` (one per component; `backend/` and `frontend/` when they are different stacks). `architecture.md` is generated with the names of the chosen language (`internal/<m>/` and `http/`, `app/`, `domain/`, `store/` in Go; packages in Spring; `<M>.Api`/`<M>.Contracts` projects in .NET; `features/<f>/` with `ui/`, `state/`, `data-access/` and `model/` in the frontends) and a final table mapping each name to its canonical responsibility. Page `docs/concepts/architecture.md`.
- Multi-language `rapid arch check`, without executing code or adding dependencies: Python, TypeScript and JavaScript (including the script of `.vue`, `.svelte` and `.astro`), Go, Java, Kotlin, C# (`using` and `.csproj` references), Rust and PHP. Ruby on Rails delegates to `bin/packwerk check` and, without packwerk, it warns and does not give the gate a PASS. The scaffold names the ecosystem's complementary test (Spring Modulith, Deptrac, NetArchTest, packwerk).
- Per-language security CI: `templates/ci/{go,rust,ruby,dotnet,java,kotlin,php}-security.yml` (govulncheck, cargo audit, bundler-audit and brakeman, `dotnet package list --vulnerable`, GitHub dependency graph review, composer audit), with gitleaks and semgrep, all actions pinned by SHA. A project with two languages writes a second workflow (`rapid-security-<language>.yml`) without repeating the secret scan. `set services` is validated against the backend stack (`RAPID1402` with the engines it does support) and the driver in `.env.example` and `tech-stack.md` comes from its `supported_services`.
- The scanner detects the new frameworks from their manifests (`go.mod`, `Cargo.toml` with `axum`, `Gemfile` with `rails`, web `*.csproj`, `pom.xml` or `build.gradle(.kts)` with Spring Boot, `composer.json` with Laravel, `angular.json`, and `vue`, `nuxt`, `svelte`, `@sveltejs/kit`, `astro`, `@nestjs/core` and `fastify` in `package.json`) and proposes the stack of each component.
- Infrastructure services as a recorded decision, not part of the stack: `templates/services/<engine>.json` catalog (postgresql, mysql, mariadb, mongodb, redis, valkey, rabbitmq and kafka in KRaft; official image with pinned major version, ports, variables, healthcheck, volume, connection variable, per-language drivers and sources, validated with `RAPID1401`), the `choose_services` onboarding decision (after `brief` and `business`) and `rapid setup set services <role>:<engine>[@now|@later],...` (`none` is valid; `RAPID1413` for an unknown or incompatible role or engine, `RAPID1402` if the stack does not support the engine). `SetupState.services` is stored in `setup.json` (optional). Changing it after `finish` applies immediately. Stacks only suggest a minimum (`suggested_services`). Page `docs/concepts/infrastructure-services.md`.
- `setup finish` writes `compose.yaml` (one service per `@now`, pinned image, healthcheck, named volume, ports on `127.0.0.1`), `.env.example` and `.env` in `.gitignore` in an empty repository; when moving from `@later` to `@now` it only adds what is missing without modifying what exists, and an unreadable YAML is left untouched with a warning. `tech-stack.md` takes the database and driver from the decision. The person action `local-services` (`docker compose up -d`) appears in `setup finish`, `rapid status` and `rapid validate` while the `compose.yaml` exists. The scaffold task asks for configuration from `.env.example`, migrations, unit tests without external services, a marker for integration tests (`gate.tests` passes without Docker) and a non-root multi-stage Dockerfile with a healthcheck.
- `ARCHITECTURE.md` requires the `Servicios de infraestructura` section and `DATA_MODEL.md` the conditional `Base de datos local` section when there is a `database` service (`RAPID1403`); the question banks support conditional sections.
- Optional document `docs/DEPLOYMENT.md` (the last one in onboarding, with the sections `Destino`, `Configuración y secretos`, `Servicios gestionados` and `Verificación y reversión`; first question: platform) and templates `templates/deploy/{aws,azure,vercel,render,railway,dokploy}.md` with official sources (they replace the AWS one; Vercel is for frontend and functions, not for an API with persistent connections). Guide `docs/guides/deployment.md`.
- A repository without commits no longer blocks a run that the policy requires to be isolated: the contract records `isolation_waived: "no_commits"` (optional, omitted from all other contracts), keeps the human gates and `rapid start` warns about it. A repository with commits does not change.

- Security baseline in every project: `templates/security/baseline.md` generates `.rapid-os/standards/security.md` with imperative rules, each with its standard in brackets: OWASP ASVS 5.0.0 (L1 in MVP, L2 in Corporate), OWASP Top 10:2025 (A01-A10), OWASP API Security Top 10:2023 (API1-API10, API stacks only), NIST SSDF SP 800-218 (PO, PS, PW, RV), SLSA 1.2 (pinning of dependencies and actions; Corporate adds Build L2 and Source L2) and CWE/CVSS v4.0. The names come from the official sources and their URLs are kept in a comment. It replaces `corporate/security.md`; `default-security.md` still serves `rapid start hardening` without an archetype. `mvp/coding-rules.md` no longer allows `any` and states that speed never lowers the baseline. Page `docs/concepts/security-baseline.md`.
- `ai` onboarding decision (`choose_ai`, after the archetype; `rapid setup set ai yes|no`): with `yes`, `security.md` includes the AI section (OWASP Top 10 for LLM Applications 2025 and Top 10 for Agentic Applications 2026). `python-ai` and `nodejs-ai` do not ask. A `setup.json` without the field is read as undecided while it is not finished, and as `no` if it is.
- Security CI written by Rapid OS: when closing the onboarding of an empty repository, `setup finish` writes `.github/workflows/rapid-security.yml` from `templates/ci/<python|typescript>-security.yml` (gitleaks, semgrep with the OWASP Top 10 rules, bandit or `pip-audit`/`npm audit`; Corporate adds SBOM and provenance), with all actions pinned by full SHA. It does not overwrite an existing one. It appears in the output of `finish` (`added_files` in `--json`) and is announced in `review_drafts` (`planned_files`).
- `rapid setup set archetype <id> --refresh` regenerates `security.md` and `coding-rules.md` with a `.bak` copy; `rapid doctor` warns with `RAPID1421` (WARNING) if `security.md` does not mention ASVS. `rapid init` no longer rewrites a hand-made `security.md`.
- Hardening mode: the spec template includes `findings` (`cwe`, `cvss_v4_vector`, `severity`, `standard_ref`) and the instruction to classify each finding with CWE and CVSS v4.0 and to cite the rule from `security.md`. The spec only keeps the fields of its schema, so the agent repeats each finding in `acceptance_criteria`.
- Modular monolith as the reference architecture: every project with a backend (`python-api`, `python-ai`, `nodejs-ai`, `web-modern`) starts with modules per business capability, layers inside each module (`api`, `application`, `domain`, `infrastructure`), a single public entry point per module and hexagonal only where justified. `rapid setup finish` and `rapid init` write `.rapid-os/standards/architecture.md` (the rule for the agent, with the stack tree, without an assumption banner) and `architecture.json` (the rule for Rapid OS); `docs-modern`, `frontend-creative` and `generic` do not receive it. Template in `templates/architecture/modular-monolith.md`. Page `docs/concepts/architecture.md`.
- `rapid arch check [--json]`: own verifier of the rule, with no new dependencies (Python with `ast`, TypeScript/JavaScript with regular expressions). It reports a `RAPID1420` violation for each layer that imports a layer it should not, module that imports anything other than another module's public entry point, `shared` that imports a module or `domain` that imports a forbidden library; exit 1 with violations, 0 without them, without modules or (with a warning) without `architecture.json`. In an existing project it only judges inside `modules_root`. The `__init__.py` of a Python module can only be empty or re-export its own `public.py` (`init_reexport`): otherwise, `from app.modules.pagos import Repo` reached an internal layer through the package. Only directories in `modules_root` count as modules. In a run's worktree (without `.rapid-os/`), with an active session whose contract includes `gate.architecture`, it reads the rule from the main project and analyzes the code of the current directory; if the run requires the gate and there is no rule, it ends with `RAPID1420` and exit 1.
- Machine gate `gate.architecture` (type `architecture_check`, post-execution, non-waivable) in the `feature`, `bugfix` and `refactor` contracts when `architecture.json` exists; `rapid next` proposes `rapid check --gate gate.architecture -- rapid arch check` and `rapid finish` does not give `PASS` without it. `rapid check` runs a leading `rapid` as the Rapid OS currently running. The evaluator's ruleset does not change, so existing reports keep their digest.
- The onboarding's `docs/ARCHITECTURE.md` requires the `Módulos` and `Reglas de dependencia` sections (`RAPID1403` if missing), with three new questions (business capabilities, hexagonal modules and dependency rules) and `max_chars` of 6000; `/rapid-init` starts from the modular monolith. The scaffold task of an empty repository asks for the structure of `architecture.md` (an example module with its four layers and its public entry point).
- `review_drafts`: before closing the onboarding, the person decides, document by document, whether a draft becomes a rule (`rapid setup doc <id> --confirm`) or stays as an assumption, with both consequences in the action payload (`drafts`, `consequences`, `commands`). New subcommand `rapid setup review --done` (with no unconfirmed drafts, because the person confirmed them all, it ends successfully without changing anything; `RAPID1413` only without `--done`); `rapid setup finish` with the review pending is `RAPID1407`; `drafts_reviewed` in `setup.json` is optional (an earlier file is read as `false`). A new draft or a `--reopen` reopens the review. `/rapid-init` summarizes each draft, runs `--confirm` only with explicit confirmation and lists at the end what was confirmed and what stayed as an assumption. Documented in `project-docs.md` ("Confirm or leave as an assumption"), `cli.md` and `first-project.md`.
- JSON sidecar per stack and topology (`templates/stacks/<id>.json`, `templates/topologies/<id>.json`) and the `rapid_os.domain.catalog` module that loads and validates them (`RAPID1401`). `default_topology_for_stack` and the compatibility of `validate_stack_topology` now read `compatible_topologies` and `default_topology`; the behavior of the 5 existing stacks does not change. A template without a sidecar is `RAPID1412` (warning) and is treated as compatible with all topologies except `doc-site`.
- `generic` stack: `rapid init` generates `tech-stack.md` with the language, package manager, framework and testing detected by the scanner and the rule of following the repository's conventions. `infer_stack` recognizes it by its exact header line (`# TECH STACK: GENERIC`).
- Question banks as data in `templates/setup/` (`docs/{brief,business,data-model,architecture}.json` and `stack-questions.json`), included in the sdist and wheel.

- `rapid setup next|show [--json]`: pure, read-only onboarding conductor (`rapid_os/domain/setup.py`, `rapid_os/orchestration/setup_conductor.py`, `rapid_os/adapters/setup_store.py`). It indicates the next decision (stack, topology, archetype, agents, test command, documents, finish) and derives the state from disk in projects initialized earlier; it never writes, not even `.rapid-os/setup.json`. Codes `RAPID1406` (invalid state), `RAPID1413` (invalid subcommand, key or value) and, reserved, `RAPID1400` (INFO "Valid setup").

- Onboarding documents in the context with their provenance: sources `doc.brief`, `doc.business`, `doc.data-model` and `doc.architecture` (they only count with `rapid-doc: <id>` frontmatter), assumptions banner for unconfirmed drafts, "ask, don't invent" line for skipped docs, and `doc.business` above `standards/business.md` (`standard.business` becomes skipped with the reason `superseded by doc.business`). Additive source types `product` and `data_model`. `rapid validate` emits `RAPID1400`, `RAPID1403`, `RAPID1404`, `RAPID1406`, `RAPID1408` and `RAPID1410`. Page `docs/concepts/project-docs.md`.

- `rapid setup set|stack|doc|finish`: the harness completes the onboarding with commands alone, and each one returns the next `SetupAction` in `--json`. `set stack|topology|archetype|agents|test-command` records the decision (`RAPID1413` invalid value, `RAPID1402` incompatible stack and topology); `stack --custom --file -` stores the harness's `tech-stack.md` with `Runtime`, `Framework` and `Testing` (`RAPID1409`); `doc <id> --source provided|drafted --file -` writes `docs/<FILE>.md` with frontmatter (`rapid-doc`, `source`, `status`, `sha256`) and a backup, validates sections and size only for `drafted` (`RAPID1403`/`RAPID1404` are a rejection, `RAPID1405` a draft over what a person provided without `--replace`); `doc <id> --skip|--confirm|--reopen|--from-legacy`; `finish` (`RAPID1407` if decisions remain) applies the standards and configuration, regenerates the agent files and is idempotent. The `business` `resolve_doc` includes `legacy_source` when there is a `standards/business.md` with content and `docs/BUSINESS_RULES.md` does not exist. The writes live in `rapid_os/orchestration/setup_apply.py`, without `sys.exit`.
- `rapid init --business-file <path>` (imports the business rules as `provided`) and `rapid init --skip-docs`. With `--yes` and without them, the documents stay `pending` and `init` ends with `Completa la documentación con /rapid-init o rapid setup next` ("Complete the documentation with /rapid-init or rapid setup next").
- `RAPID1414` (WARNING): `rapid init` warns, and `rapid doctor` reports, that `rapid` is not on the `PATH` when shortcuts or hooks are installed. It does not change the exit code.

- `/rapid-init [description]` (`templates/shortcuts/rapid-init.md`): the agent drives the whole onboarding with `rapid setup next --json` in a loop until `done`, proposes with reasons, writes drafts that it shows in full, and only runs `--confirm` if the person explicitly says so. It is a helper shortcut (not a mode one); `rapid-init` heads `SHORTCUT_NAMES`.
- `rapid shortcuts install|list|remove --global --harness <id> [--only <shortcut>]`: installs into the user's skills folder (`~/.claude/skills`, `~/.agents/skills`, `~/.cursor/skills`, `~/.gemini/config/skills`), with the official documentation cited in the code of each adapter. `vscode` has no documented path: `--global` gives `RAPID1413` and writes nothing. `--only` limits the command to one shortcut. `install.sh` and `install.ps1` offer to install the global `/rapid-init` when they finish (only with an interactive terminal, never by default).
- `rapid init` suggests `/rapid-init` (`$rapid-init` in Codex) when documents remain pending.
- `rapid approve` with a task in progress prints, after `RAPID1014`, ``<T> sigue en curso; espera a que el agente ejecute `rapid task done <T>`.`` (Spanish product output: "<T> is still in progress; wait for the agent to run `rapid task done <T>`") (same code and exit).
- Brief seed: the `author_spec` action of `rapid next` / `rapid start feature` (without a run or spec) gains the optional `seed` field (`source`, `confirmed`, `stories[]` with all the unchecked `- [ ] H001: ...` stories in order, `business_doc`, `data_model_doc`), omitted if there is no managed brief or no stories remain. `/rapid-feature` proposes the story that is best to start with and waits for confirmation, copies the relevant rules from `docs/BUSINESS_RULES.md` into `business_rules` and tags the spec with `story:<id>`; with an id (`H002`) it uses that story.
- `rapid finish` (verdict `pass` or `pass_with_waivers`) suggests `Marca H002 como hecha en docs/PRODUCT_BRIEF.md` ("Mark H002 as done in docs/PRODUCT_BRIEF.md") when the spec carries the tag `story:H002`; it never edits the brief (in `--json` the suggestion goes to stderr).
- `python-api` stack (FastAPI, Pydantic v2, SQLAlchemy 2 async, Alembic, PostgreSQL, pytest + httpx; no LangChain or CrewAI), compatible with `fullstack-separated` (default) and `fullstack-baas`. `infer_stack` recognizes it by `TECH STACK: PYTHON API`. `python-ai` remains only for "AI agents and data pipelines".
- New project (no source code outside `docs/` and hidden folders, and no tests): `rapid start feature` adds as the first task `T001: Scaffold mínimo con un test que pase` ("Minimal scaffold with a passing test"; the written tasks are renumbered to match the contract ids) and creates the contract without `gate.baseline`, with the optional field `baseline_waived: "empty_repository"` (omitted from the canonical content and from the digest of all other contracts). `rapid start` warns about the renumbering in the optional `notes` field of its output (`T001→T002`; `Nota: ...` in text mode) and `/rapid-feature` explains it to the person. `rapid status` and `rapid finish` show `Sin baseline: proyecto nuevo` ("No baseline: new project"). `bugfix`, `refactor` and `hardening` fail in a new repository with `RAPID1413` (`No hay código que arreglar|refactorizar|endurecer; usa /rapid-feature` — "There is no code to fix|refactor|harden; use /rapid-feature"). A repo with code and no tests keeps the baseline, and `run_baseline` suggests creating a passing test or using `research`.

### Changed
- Entry documentation with light commands: the home page, Getting Started, Your first project, Existing project and the five per-mode labs teach only installing, `/rapid-init`, `/rapid-<mode>`, `rapid approve` and `/rapid-next`. The v3 commands are folded into "Advanced mode" (nothing is deleted). The "First Governed Project" lab moves to the end as "Under the hood" (Advanced level) and the first one is Feature. New contract `test_beginner_routes_only_show_light_commands`: on those routes no command carries more than two flags.
- "Getting Started" section as a learning path in six pages, in reading order: Your first project, A project that already exists, When the agent stops (new: approve, reject, waive, view the status, cancel and read the verdict), How the spec is written, What the agent knows about your project and Next steps. The last four first explain in plain language and fold away the v3 commands; "Next steps" no longer ends in the 8-phase cycle, but in labs, which mode to use, teamwork and diagnostics.
- No heavy commands in the learning pages (home page, Getting Started, Labs, Installation and the shortcuts guide), not even folded: the per-mode labs keep only the shortcuts route, the initial state and the requirements; the walkthrough with v3 commands lives in a single place, the manual "Under the hood" walkthrough (How it works section), whose commands were rewritten with at most two flags (`rapid init --stack python-ai --yes` + `rapid setup set test-command`, `rapid spec create --title … --task …` + `rapid spec status <id> ready`) and remain executable (`test_tutorial_executable`). New contract `test_learning_pages_never_show_heavy_commands`.
- `install.sh` and `install.ps1`: the final question installs all shortcuts at user level (`rapid shortcuts install --global --harness <id>`), not only `/rapid-init`, so that `/rapid-feature` and the others exist when the onboarding closes without another command.
- The stack ids `python-api`, `python-ai`, `nodejs-ai`, `web-modern` and `frontend-creative` are no longer templates: they are aliases of the per-component stacks. With the `fullstack-separated` topology, `rapid setup set stack python-api` fills only the backend and the frontend is chosen separately. `fullstack-baas` no longer accepts a backend stack (its components are `frontend` and `baas`). `choose_stack` always brings `questions` and `instruction`.
- `rapid deploy --target <platform>` (or the positional argument) no longer writes `DEPLOY.md`: it prints the template and `rapid setup doc deployment --reopen`; an unknown platform is `RAPID1413`.
- The agent files that Rapid OS regenerates (`CLAUDE.md`, `AGENTS.md`, `.cursorrules`, `INSTRUCTIONS.md`, `.agent/rules/constitution.md`) no longer leave `<file>.<timestamp>.bak` in the root: the previous copy goes to `.rapid-os/backups/`, only if the content changed, keeping the 5 most recent per file. `rapid init` and `rapid setup finish` add `.rapid-os/backups/` to `.gitignore`.
- The mode shortcuts and `rapid-approve` ask for approval only when `action.kind` is `await_human_approval` (`awaiting_human` lists the human gates from the start of the run), give the exact command with the gate id to run in another terminal and no longer suggest the `!` prefix.
- `rapid init` uses the same state and the same write logic as `rapid setup` (it writes `.rapid-os/setup.json`). The business section becomes one per document (brief, business, data model, architecture) with four options: import a file, write it in the terminal, leave it for the agent or skip it; without further input the document stays pending. The `TODO` scaffolding of `docs/` is removed (`create_optional_docs_scaffold`, `SPECS.md`) and `rapid init` no longer writes `standards/business.md` or stores business templates. Fixes that, after answering yes to "Import file?", an empty path or a directory gave `Is a directory`: it now asks again.
- `main` moves to the development version `3.2.0.dev0`. The stable release is still `v3.1.0` (branch `release/3.1`); the installers and the installation docs still point to that tag.

### Fixed
- Documentation synchronized with `3.2.0.dev0`: the `feature`, `bugfix` and `refactor` guides (and `governance-loop`, `architecture/orchestration` and `feature-lab`) explain `gate.architecture`; `hardening` explains findings with CWE and CVSS v4.0; the Claude Code, Cursor, VS Code and Antigravity integrations, `index`, `getting-started` and `existing-project` start from `rapid init` → `/rapid-init` → `/rapid-feature` with the draft review; the README uses the `rapid setup` flow (docs-modern + doc-site) and no longer says that `rapid deploy` writes `DEPLOY.md`.
- `diagnostics.md` documents every code that `rapid_os/` emits (`RAPID105–110`, `1105`, `200–208`, `300–311`, `400–405`, `500–502`, `900–909`) and removes `RAPID120` and `RAPID121`, which no code emits; a test fails if a `RAPIDxxx` in the code has no row or a row is not used.
- The installers only offer user-level `/rapid-init` if the installed `rapid` has `shortcuts install --global` (the stable version `v3.1.1` does not); the installation documentation explains it and `verification.md` includes `RAPID1414`.
- A finished onboarding does not reopen documents that did not exist when it was closed (e.g. `deployment`): `rapid setup next` returns `done` and the document is created whenever wanted with `rapid setup doc deployment --source ...` or `rapid deploy`; the same applies to any new decision in a finished project.
- Security workflows are named `rapid-security (<language>)` and are always written as `.github/workflows/rapid-security-<language>.yml`; a project with `rapid-security.yml` is left as is.
- In Go (and in root stacks with a public policy) the `architecture.md` table includes the public contract row; the `RAPID1420` message no longer repeats the parentheses.
- `rapid setup set archetype <id> --refresh` leaves its `.bak` copies in `.rapid-os/backups/` (same limit of 5 per file) and not next to `standards/`, which is what the agent reads.
- MySQL is pinned to `mysql:9.7` (LTS) and `tech-stack.md` says "MySQL 9.7 LTS" (source: https://docs.oracle.com/en-us/iaas/mysql-database/doc/mysql-server-versions.html); Kafka adds `start_period` (30s) to its healthcheck; the Azure template states that Azure Database for MariaDB was retired on September 19, 2025.
- The five `RAPID1301` warnings of run conduction suggest `rapid setup set test-command <cmd>` from a single constant (`TEST_COMMAND_FIX`).
- A folder without git reached PASS without the person knowing that `git init` was needed: `rapid setup finish` and `rapid init` create the repository (`ensure_git_repository`: `git init` and `symbolic-ref HEAD` to `main`, no commits; it never nests a repository inside another; without git installed it only warns). `/rapid-init` tells the person.
- Rapid OS works end to end inside the Codex sandbox on Windows without asking anything of the person: all its git commands go through a single gate (`rapid_os/orchestration/git.py`, `run_git`) with `-c safe.directory=<project root>` (only the root, never `*`) and `-c core.fsmonitor=false`. A test fails if a `["git", ...]` remains outside that module. What the person needs for their own git arrives as an action: `person_actions` (`git-safe-directory`, with the command `git config --global --add safe.directory <path>`) in `rapid setup finish`, `rapid setup next --json` (`done`) and `rapid doctor`, and the `rapid-init` and `rapid-status` shortcuts show it without running it. Documented in `docs/integrations/codex.md` (including the `sandbox = "unelevated"` alternative and its isolation cost). `RAPID1416` due to `untrusted` now only occurs with git older than 2.38 or with the repository above the project root.
- `ensure_git_repository` distinguishes "could not be created" from "was created with `git init` but setting the branch failed".
- `rapid finish --json` keeps stdout as the report only when it ticks the brief's story (the agent files it regenerates no longer write to stdout).
- A folder with a repository that git does not trust (`detected dubious ownership`) has its own state, `untrusted`, in `git_work_tree_state`: `setup finish` does not run `git init` and warns with `git config --global --add safe.directory <path>`, `rapid start` fails with `RAPID1416` and that same command, and `rapid finish` names it in `unverified_reason`.
- `rapid start` fails early with `RAPID1416` if the folder is not a git repository (before creating the run and before `RAPID1413`), instead of creating a run that cannot observe changes.
- `rapid finish` explains an `UNVERIFIED` caused by a lack of writes (`No se observaron cambios de archivos: <cause>` — "No file changes were observed: <cause>"; optional `unverified_reason` field in `--json`).
- `/rapid-feature` asks not to write a scaffold task in a new project: Rapid OS adds `T001`.
- `rapid approve` on Windows with stdin redirected to `NUL` (which reports `isatty() == True`) now fails with `RAPID1310` before touching the ledger, instead of reaching `RAPID1014`: `stdin_is_windows_nul()` tells `NUL` apart from a console using `GetConsoleMode`. The approval was already rejected; only the diagnostic changed.
- `rapid finish` sees changes in a repository without commits: with a null `start_head`, `file_change` records the files in the index and the untracked ones minus `start_untracked`, with the same artifact filter (`observed_changes(cwd, start_head | None, start_untracked)`). Before, there was no evidence and the verdict was `UNVERIFIED` on the empty folder → feature path.
- A run's harness no longer comes out as `cursor` in a project with `"tools": ["codex"]`: `detect_harness` uses the single supported harness in `tools` (source `config_tools`); with several it keeps the `RAPID1300` fallback and the warning lists them. No Codex marker is added: its official documentation only describes its own variables (`CODEX_HOME`, `CODEX_API_KEY`) and `CODEX_THREAD_ID` appears only in a GitHub discussion.
- Accents lost on Windows PowerShell: `/rapid-init` says to write the document to a temporary UTF-8 file and use `--file`; `rapid setup doc --source drafted` rejects a body with a `?` between two letters or at the start of a word (`vac?os`, `?xito`; `RAPID1415`) and with `provided` only warns.
- `rapid setup set` after `finish` applies the change immediately and leaves `finished=true`, without reopening the onboarding. The scaffold task of an empty repository without `test_command` says `rapid setup set test-command <cmd>`, and `RAPID1301` from `rapid task done` suggests that command.
- `rapid finish` with a PASS verdict ticks in `docs/PRODUCT_BRIEF.md` the story that the spec cites with the tag `story:<ID>` (only that line; backup in `.rapid-os/backups/`; `source`, `status` and draft untouched). `rapid finish --no-tick` keeps the suggestion. `/rapid-feature` asks for the `story:<ID>` tag.
- Codex CLI: the documentation explains that in the CLI `/` does not list the skills and that shortcuts are invoked with `$rapid-<mode>` (or from `/skills`); `/rapid-init` and `/rapid-status` indicate the `$` form for Codex.
- The `pipx install rapid-os` suggestions (a package that does not exist on PyPI) become `pipx install git+https://github.com/alyconr/Rapid-OS.git`.
- The `file_change` evidence (capability `repository.write`) no longer counts tool artifacts: `rapid finish` ignores paths with a segment `__pycache__`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `.tox`, `.nox`, `node_modules`, `.venv` or `venv`, and files `*.pyc`, `*.pyo`, `.coverage` and `.coverage.*`, even if the project has no `.gitignore`. Before, running the tests left `__pycache__` and a task with no real changes came out `pass`; now, without changes, no `file_change` is recorded and the verdict is not `pass`. `rapid init` and `rapid setup finish` add `__pycache__/`, `*.pyc` and `.pytest_cache/` to an existing `.gitignore` (they never create it). The diff + untracked + filters logic lives in a single function (`observed_changes`), shared with the list of untracked files at the start of the run.
- `rapid init` suggested `python -m unittest discover` as the test command in JavaScript repositories with a `tests/` folder. Now a single function (`propose_test_command`) is used by `init` and `setup`: `npm test` if `package.json` has `scripts.test`, pytest if detected, and `unittest discover` only in Python projects with a tests folder; otherwise, no suggestion.
- Behavior fix: `rapid init --yes` without a scanner suggestion no longer chooses `web-modern` (Next.js) but `generic`.

---

## [3.1.1] - 2026-10-19

### Fixed
- Stable installers now put a real `rapid` executable on `PATH` instead of a shell alias (`install.sh`) or a PowerShell profile function (`install.ps1`). Shortcuts and Claude Code hooks run `rapid` from the agent's non-interactive shell (Git Bash on Windows), which sees neither, and failed with `rapid: command not found`. `install.sh` installs into `~/.rapid-os/.venv` and links `~/.local/bin/rapid`; `install.ps1` installs into `$HOME\.rapid-os\.venv` and puts `rapid.exe` in `$HOME\.rapid-os\bin` on the user `PATH`. Both remove the alias or function left by earlier installers (with a `.rapid-os.bak` backup).
- Installation docs and troubleshooting explain that shortcuts and hooks need `rapid` on `PATH`.

---

## [3.1.0] - 2026-10-18

### Added
- **Porcelain layer**: `rapid start`, `rapid next`, `rapid check`, `rapid task`, `rapid attach`, `rapid finish`, `rapid approve`, `rapid status` and `rapid abort` drive a governed run on top of the v3 plumbing. A pure Conductor (`next_action`) asks the `BehavioralEvaluator` what is missing and returns a `NextAction`; the active run lives in `.rapid-os/session.json`. Evidence producers: `rapid:check`, `rapid:start`, `rapid:finish`, `rapid:attach`.
- **Behavioral ruleset v2**: `rapid check --expect fail --task <id>` records an expected failure (`expectation: "fail"`) that produces a `reproduction.<task>` assertion and does not count as a failing task or gate evidence (`RAPID1320`); review evidence produced by a `harness:*` producer cannot close a human gate.
- **Five engineering modes** with playbooks in `templates/modes/`: `feature`, `bugfix` (baseline before the red test, `check --expect fail` on `T001`), `refactor` (blocked when passing tests drop below the baseline), `hardening` (isolated git worktree with `rapid start --worktree`) and `research` (`rapid attach`, no mandatory tests).
- **Shortcuts**: `rapid shortcuts install|list|remove` and `rapid init --shortcuts` generate eight `/rapid-<mode>` shortcuts (`rapid-feature`, `-bugfix`, `-refactor`, `-hardening`, `-research`, `-next`, `-status`, `-approve`) for Claude Code, Codex, Antigravity, Cursor and VS Code from `templates/shortcuts/`, idempotent and with `.bak` backups (`RAPID1311`–`RAPID1318`). A `RAPID1321` warning flags harness selections that leave the same shortcut in two folders one tool reads.
- **Claude Code hooks**: `rapid hook stop|pre-tool` keep the agent working until a person is needed and deny reserved commands (`rapid approve`, `rapid abort`, `rapid run gate`, `rapid evidence add`) and edits inside `.rapid-os/`; installed with `rapid shortcuts install --hooks` or `rapid init --hooks` (`RAPID1337`–`RAPID1339`).
- `rapid approve` without arguments lists pending human gates; `--waive` (waivable gates only) and `--reject` (review outcome `changes_requested`) with `--reason`; `--reviewer` defaults to `git config user.name` (`RAPID1330`–`RAPID1336`).
- `docs/architecture/orchestration.md` and `docs/guides/shortcuts.md`.

### Changed
- **`rapid approve` hardened**: it requires a TTY, refuses `CLAUDE_CODE_CHILD_SESSION=1` and, new, refuses when any ancestor process is Claude Code (`RAPID1310`; `RAPID1319` in `rapid doctor` when the ancestry cannot be read). The ancestry check is best-effort: a process that detaches from its parent (double fork, `setsid`, `nohup … &`), a renamed `claude.exe` or a reused pid escape it. The rule is unchanged: a person approves in their own terminal.
- **Shortcuts JSON contract**: in `rapid shortcuts install --json` and `list --json`, `warnings` is a list of homogeneous objects `{code, message, ...}` (`RAPID1315`, `RAPID1316`, `RAPID1321`); the loose text warnings of `install --json` became objects with the same text in `message`.
- Package version is `3.1.0`; the installers and the installation docs resolve the `v3.1.0` tag.
- `rapid finish` on a run that already ended exits `0` only when the stored verdict is `pass` or `pass_with_waivers` and records no new evidence; a run without a report exits `1` with `already ended (<outcome>)`.
- Product boundaries now state what is executed: the plumbing runs nothing; the porcelain runs only the `test_command` of `.rapid-os/config.json` or the argv given to `rapid check`, creates a worktree only with `rapid start --worktree`, and never invokes agents or approves human gates.
- Documentation presents the shortcuts as the main flow and the v3 commands as advanced mode; new "Shortcuts and Orchestration" sidebar category and navbar entry; the unused `site/` Docusaurus template was removed.

### Fixed
- `rapid finish` text mode no longer fails with `AttributeError` and prints the report revision and verdict.
- Runs without a baseline gate (low-risk spikes) and isolated runs could never leave `prepared`.
- `rapid finish` no longer attributes to the run the untracked files that existed before `rapid start`.
- `rapid init --yes` without a scanner suggestion no longer picks the alphabetically first topology (`doc-site`) for every stack: the default topology is coherent with the stack (`doc-site` only with `docs-modern`, and `docs-modern` always with `doc-site`), so `rapid validate` no longer fails with `RAPID402`/`RAPID403`.
- `rapid init` (also with `--yes`) creates `.rapid-os/standards/security.md` from a minimal template when it does not exist, so `rapid start hardening` can create the run; the `RAPID1004` message now names the missing file and how to create it.
- `rapid start --spec-file` reuses a spec with the same identity and content when a previous start failed after creating it; with different content it exits with `RAPID1322` and suggests `rapid start <mode> --spec <id>` instead of an error without guidance.
- The `feature` playbook's `author_spec` instruction now says `rapid start <mode> --spec-file -` instead of `rapid spec create`.
- `rapid next` returns `blocked` with `rapid start --resume --worktree` when the contract requires an isolated workspace and the session has no worktree yet, like `rapid start`.
- `rapid start` and `rapid approve` report expected failures (a missing context source, a closed stdin) with a RAPID code instead of a traceback.

### Security & Hardening
- Defense in depth around human approval: TTY, session marker, process ancestry, typed confirmation, optional Claude Code hooks (including a guard against clearing the session variables) and `user`-only review evidence. These are best-effort controls, not cryptographic attestation.

---

## [3.0.0] - 2026-10-08

### Added
- **Phase 1 — Project Intelligence (`rapid scan`)**:
  - Canonical `ProjectModel`, `ProjectFact`, `Evidence`, `Confidence`, and `SourceType` domain entities (`rapid_os.domain.project`).
  - Deterministic local repository detectors (`rapid_os.domain.scanner`) for languages, frameworks, package managers, databases, testing frameworks, Docker, monorepos, and deployment targets.
  - Optional `.rapid-os/project.json` snapshot persistence (`rapid scan --write`) and `RAPID600–RAPID604` validation diagnostics.
- **Phase 2 — Context Compiler (`rapid context`)**:
  - Task-aware `ContextCompiler`, `ContextResolver`, `ContextSourceLoader`, `ContextManifest`, and `CompiledContext` (`rapid_os.domain.context`, `rapid_os.adapters.context_sources`).
  - 14-level source precedence hierarchy, character budget enforcement (`--max-chars`) with non-truncation guarantee for required sources, conflict detection across selected sources, and `RAPID700–RAPID705` diagnostics.
- **Phase 3 — Spec Registry (`rapid spec`)**:
  - Multi-spec registry in `.rapid-os/specs/<spec-id>/` with `SpecRecord` (`spec.json`), authoring lifecycle (`draft`, `ready`, `archived`), and immutable `SpecRevision` snapshots (`revisions/0001/`, ...) with SHA-256 artifact digests (`requirements.md`, `tasks.md`, `acceptance.md`).
  - CLI commands `rapid spec create|list|show|revise|status|export-legacy`, `rapid scope --register`, and `RAPID800–RAPID809` validation diagnostics.
- **Phase 4 — Execution Policy Engine & Run Contract (`rapid policy` & `rapid run`)**:
  - Deterministic `ExecutionPolicy` (`.rapid-os/policy.json`) and `ExecutionPolicyEvaluator` producing `PolicyDecision` (`ExecutionClass`, `RiskLevel`, `WorkspaceRequirement`, `GateRequirement`).
  - Immutable `ExecutionContract` (`contract.json`), compiled context snapshots, and append-only `RunState` ledger (`states/0001.json` .. `000N.json`) under `.rapid-os/runs/<run-id>/`.
  - CLI commands `rapid policy show|init` and `rapid run create|list|show|status|task|gate`, plus `RAPID1000–RAPID1014` validation diagnostics.
- **Phase 5 — Harness Capability Registry (`rapid harness`)**:
  - Canonical 11-capability catalog (`CANONICAL_CAPABILITY_DEFINITIONS`) across 8 categories, conservative built-in `HarnessProfile` definitions, and full-replacement project overrides in `.rapid-os/harnesses/<id>.json`.
  - `CapabilityRequirementResolver`, `CapabilityResolver` (`compatible`, `incompatible`, `unresolved`), `.rapid-os/capabilities.lock`, CLI commands `rapid harness list|show|init|lock|resolve`, and `RAPID1100–RAPID1112` diagnostics.
- **Phase 6 — Evidence Engine & Behavioral Evals (`rapid evidence` & `rapid eval`)**:
  - Append-only `EvidenceRegistry` under `.rapid-os/evidence/<run-id>/` storing immutable `RunEvidence` records (`records/E001.json`, ...) and SHA-256/size-verified copied artifacts (`artifacts/E001/`, ...).
  - Deterministic offline `BehavioralEvaluator` (`BehavioralRuleset` v1) and append-only `EvalRegistry` under `.rapid-os/evals/<run-id>/reports/` with mandatory semantic replay verification (`RAPID1223`).
  - CLI commands `rapid evidence list|show|add|verify` and `rapid eval run|list|show`, plus `RAPID1200–RAPID1229` diagnostics.
- **Packaging, Versioning & Release Readiness**:
  - PEP 517/518 `pyproject.toml` and `MANIFEST.in` providing the `rapid` console script entrypoint (`rapid_os.cli.main:main`) and bundled templates for wheel installations.
  - Global `rapid --version` flag outputting `Rapid OS 3.0.0`.
  - End-to-end governance loop, negative `UNVERIFIED` gate enforcement, cross-layer tampering defense-in-depth, CLI/docs Product Truth contract, and packaged template resolution test suite (`tests/test_v3_release_readiness.py`).

### Changed
- Updated `rapid guide` to present the 8-step Rapid OS v3 governance loop alongside read-only vs. state-writing command classifications.
- Enhanced `--help` descriptions across `rapid` and all v3 subcommands (`spec`, `policy`, `run`, `harness`, `evidence`, `eval`) to indicate read-only vs. write behavior.
- Improved `resolve_paths()` in `rapid_os.core.paths` to fall back to packaged `rapid_os.templates` resources when installed via wheel outside a repository checkout.
- Updated `install.sh` and `install.ps1` to pin stable installations to the `v3.0.0` tag (`git fetch --tags --force origin` and `git checkout --detach v3.0.0`) with `.git` repository verification and safe path quoting.

### Fixed
- Removed obsolete legacy harness constant/import in `rapid_os.domain.context` and `rapid_os.domain.execution` in favor of canonical `BUILTIN_HARNESS_IDS` and `validate_harness_id()`.
- Removed ghost CLI flags/commands (`--root`, `rapid update`, unsupported `rapid init` flags) from `docs/cli.md` so documentation matches the exact CLI parser.
- Clarified `RAPID1110`, `RAPID1209`, `RAPID1211`, `RAPID1225`, and `RAPID1226` diagnostic and CLI error messages with actionable remediation guidance.

### Security & Hardening
- Enforced strict path containment (`ensure_path_within_root`, `resolve_child_path`), symlink rejection, secret-value filtering in evidence payloads and `.env` scanning, atomic writes, crash-orphan detection (`RAPID1209` / `RAPID1211`), and mandatory semantic replay of persisted evaluation reports (`RAPID1223`).

### Documentation
- Added `docs/getting-started.md`, `docs/governance-loop.md`, `docs/release-v3.0.0.md`, `docs/release-checklist.md`, and `CHANGELOG.md`.
- Updated `README.md`, `docs/cli.md`, `docs/architecture/rapid-os-v3.md`, and marked `docs/architecture/rapid-os-v2.md` as historical reference.

---

## [2.0.0] - 2026-03-15

### Added
- Modular package architecture (`rapid_os.cli`, `rapid_os.core`, `rapid_os.domain`, `rapid_os.adapters`) with `rapid.py` compatibility entrypoint.
- Agent adapter registry supporting Cursor (`.cursorrules`), Claude Code (`CLAUDE.md`), Google Antigravity (`.agent/rules/constitution.md`), VS Code (`INSTRUCTIONS.md`), and Codex (`AGENTS.md`).
- Structured scope artifact workflow (`rapid scope` generating `SPECS.md`, `TASKS.md`, and `ACCEPTANCE.md`).
- Project validation and diagnostics (`rapid validate`, `rapid doctor`, `rapid inspect-context`).
- Initial project scanner for `rapid init` suggestions and structured multi-editor MCP configuration (`rapid mcp`).
