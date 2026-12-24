---
title: Upgrade Rapid OS
description: How to upgrade your Rapid OS installation to newer stable versions.
---

# Upgrade Rapid OS

Keeping Rapid OS up to date gives you new scan rules, performance improvements, and current diagnostics.

## 1. Upgrade with the official installer

If you installed Rapid OS with the official script in `$HOME/.rapid-os`:

### Windows (PowerShell)
Run the official installer again. It detects the existing directory and updates the Git tags:
```powershell
irm https://raw.githubusercontent.com/alyconr/Rapid-OS/v3.18.0/install.ps1 | iex
```

Or update manually from the installation directory:
```powershell
git -C "$HOME\.rapid-os" fetch --tags --force origin
git -C "$HOME\.rapid-os" checkout --detach v3.18.0
```

### Linux and macOS (Bash/Zsh)
```bash
curl -sL https://raw.githubusercontent.com/alyconr/Rapid-OS/v3.18.0/install.sh | bash
```

Or update manually:
```bash
git -C "$HOME/.rapid-os" fetch --tags --force origin
git -C "$HOME/.rapid-os" checkout --detach v3.18.0
```

## 2. Upgrade with `pip`

If Rapid OS is installed in a virtual environment:

```bash
# Activate the virtual environment
source .venv/bin/activate  # or .venv\Scripts\Activate.ps1 on Windows

# Upgrade from the desired tag
python -m pip install --upgrade git+https://github.com/alyconr/Rapid-OS.git@v3.18.0
```

## 3. Upgrade a development installation

If you use a local clone in editable mode (`pip install -e .`):

```bash
cd Rapid-OS
git pull origin main
rapid doctor
```

## 4. Verify after upgrading

Check that the version is expected and diagnostics report no unexpected issues:

```bash
rapid --version
rapid doctor
```

### Documents confirmed before a section was required

A new version can require sections that did not exist when a person confirmed a document (for example, `Tables` and `Migrations` in the data model). `rapid validate` reports that as `RAPID1403` at INFO level, so `--strict` keeps passing, and tells you to run `rapid setup doc <id> --reopen` to bring the document up to date. Rapid OS records the required sections at each confirmation; a document with no record counts as confirmed earlier. A document confirmed with the current sections that lacks one still gets the `RAPID1403` warning.

## 5. From 3.0 to 3.1

Rapid OS 3.1 adds the intent layer (`rapid start|next|check|...`), `/rapid-<mode>` shortcuts, and Claude Code hooks. The v3.0 commands and flags are unchanged, and **nothing needs to be migrated** in specs, runs, evidence, or evaluations. Existing evaluation reports (ruleset 1) remain valid; ruleset 2 is the default for new evaluations, and `--ruleset 1` remains available.

1. Upgrade the package and check its version:
   ```bash
   python -m pip install --upgrade git+https://github.com/alyconr/Rapid-OS.git@v3.1.1
   rapid --version   # Rapid OS 3.1.1
   ```
2. Reinstall shortcuts in each project (this is idempotent; manually changed files are backed up as `.bak`):
   ```bash
   rapid init --shortcuts          # new or uninitialized project
   rapid shortcuts install         # initialized project
   ```
3. Optional, Claude Code only: add hooks with `--hooks` (`rapid shortcuts install --hooks` or `rapid init --hooks`).
4. Add local session state to `.gitignore`:
   ```gitignore
   .rapid-os/session.json
   .rapid-os/scratch/
   ```
5. Set `test_command` in `.rapid-os/config.json` (for example, `"python -m unittest discover"`); `rapid check` uses it when no command is supplied.
6. Verify with `rapid doctor`.

See the [Rapid OS v3.1.1 release notes](../release-v3.1.1.md) for details and known limitations.

## 6. From 3.1 to 3.2

1. Reinstall with the official installer from the tag `v3.18.0` (section 1) and check that `rapid --version` says `Rapid OS 3.18.0`.
2. In each project, run `rapid doctor` and follow what it reports. A project initialized with 3.1 has no archetype recorded: start with `rapid setup set archetype <mvp|corporate> --refresh`, which brings `security.md` and `coding-rules.md` up to date (`RAPID1421`).
3. Then:
   ```bash
   rapid setup standards --regenerate
   rapid setup ci --regenerate
   rapid shortcuts install
   ```
4. Add `.rapid-os/** -text` to `.gitattributes` if `rapid doctor` reports `RAPID1436`.
5. Human gates are decided in your own terminal with `[y/N]`: `rapid approve <gate>` approves only with `y`, and rejecting is `rapid approve <gate> --reject --reason "<reason>"`.
6. Optional: the installer offers the ponytail skill and the CodeGraph MCP (`[s/N]`). Run `rapid setup finish` in each configured project to refresh its rules. See [Third-party extras](../guides/extras.md).

The 3.2.0 entry of the [CHANGELOG](https://github.com/alyconr/Rapid-OS/blob/main/CHANGELOG.md) lists what 3.2 brings, every upgrade step ("Upgrading from 3.1.x") and the known issues.

## 7. From 3.2 to 3.3

1. Reinstall with the official installer from the tag `v3.18.0` (section 1) and check that `rapid --version` says `Rapid OS 3.18.0`.
2. Run `rapid shortcuts install` again (with `--global` if you installed them that way): `/rapid-deploy` now prepares store releases and says that it never publishes to the stores.
3. Projects without a mobile app need nothing else.
4. A mobile project that used the `generic` stack can now choose a mobile topology and stack: run `/rapid-init` again, or `rapid setup set topology <mobile-only|mobile-backend|mobile-baas|web-mobile-backend|web-mobile-baas>` and `rapid setup set stack <expo|flutter|android-kotlin|ios-swift> --component mobile`, and answer what `rapid setup` asks next until `rapid setup finish`. Then run `rapid setup ci --regenerate` to get the Dart or Swift security workflow. With an app and other code, each component gets its own folder (`mobile/`, `backend/`, `frontend/` or `web/`); see [Mobile apps](../guides/mobile.md).

The 3.3.0 entry of the [CHANGELOG](https://github.com/alyconr/Rapid-OS/blob/main/CHANGELOG.md) lists what 3.3 brings and the known issues, the 3.3.1 entry adds the `web-mobile-baas` topology, and the 3.3.2 entry lists the fixes that close five of the known issues of 3.2 and 3.3.

## 8. From 3.3 to 3.4

1. Reinstall with the official installer from the tag `v3.18.0` (section 1) and check that `rapid --version` says `Rapid OS 3.18.0`.
2. Run `rapid shortcuts install` again (with `--global` if you installed them that way): `/rapid-init` now checks the recommended option and the alternative online before you decide, and records it with `rapid setup research`.
3. Nothing else is needed for the onboarding: a `setup.json` written by 3.3 loads as it is.
4. A project with a Swift app: run `rapid setup ci --regenerate` to get the dependency audit (OSV-Scanner over `Package.resolved`).
5. A project that deploys with GitLab CI/CD to AWS, Azure or GCP: run `rapid deploy scaffold` in a deploy run. An existing pipeline is not overwritten; the keyless one goes beside it as `.new`. Fill `gitlab_project_path` in the tfvars, run `terraform apply` to create the OIDC trust, set the CI/CD variables the pipeline header lists, and delete the long-lived cloud keys from GitLab. Jenkins keeps its credential store until the plan says `ci_auth: oidc`; see [Deploy mode](../guides/modes/deploy.md).
6. If you used `rapid mcp --ide antigravity`, run it again: it now writes `~/.gemini/config/mcp_config.json`.

The 3.4.0 entry of the [CHANGELOG](https://github.com/alyconr/Rapid-OS/blob/main/CHANGELOG.md) lists what 3.4 brings and the known issues.

## 9. From 3.4 to 3.5

1. Reinstall with the official installer from the tag `v3.18.0` (section 1) and check that `rapid --version` says `Rapid OS 3.18.0`.
2. In each project, run `rapid shortcuts install --harness <id> --hooks` for each agent you use: every harness now has Rapid OS hooks (see [Shortcuts](../guides/shortcuts.md)). Run `rapid shortcuts install --global` again if you installed the shortcuts that way.
3. Codex runs the new hooks only after you trust them in `/hooks`; VS Code needs a trusted workspace; Pi loads the extension once you trust the project (`/trust`).
4. A `corporate` project: each person who approves runs `rapid signing setup` once, in their own terminal, and commits `.rapid-os/allowed_signers`. Until then `rapid approve` fails with `RAPID1453`. See [Signed approvals](../guides/signed-approvals.md).
5. Runs started before keep their ruleset and are read as before. New runs use ruleset 4, with chained evidence.

The 3.5.0 entry of the [CHANGELOG](https://github.com/alyconr/Rapid-OS/blob/main/CHANGELOG.md) lists what 3.5 brings and the known issues.

## 10. From 3.5 to 3.6

1. Reinstall with the official installer from the tag `v3.18.0` (section 1) and check that `rapid --version` says `Rapid OS 3.18.0`.
2. Run `rapid shortcuts install` again (with `--global` if you installed them that way). This adds `/rapid-explore` and updates `/rapid-next` and `/rapid-init`.
3. Nothing else is required: `mvp` and `corporate` projects do not change, and a `setup.json` written by 3.5 loads as it is.
4. `rapid doctor` now warns, in every archetype, when git tracks an `.env` file or would not ignore one (`RAPID1458`), and when a client can read an API key (`RAPID1463`). Follow its hint: move the key to the backend and rotate it.
5. To try an idea, use the new `prototype` archetype in a new project; see [Prototypes and hackathons](../guides/prototype.md).

The 3.6.0 entry of the [CHANGELOG](https://github.com/alyconr/Rapid-OS/blob/main/CHANGELOG.md) lists what 3.6 brings and the known issues, and the 3.6.1 entry lists the fixes that close three of them.

**From 3.6.0 to 3.6.1** nothing is required beyond reinstalling from the tag `v3.6.1`. Two changes you may notice:
- Once a prototype had an exploration session, only `rapid prototype graduate` takes it out of `prototype` (`RAPID1461`), and turning an `mvp` or `corporate` project into a prototype is done by the person, in their own terminal (`RAPID1310`).
- An exploration session started with 3.6.0 keeps the old check for changes without a note until it ends; a new session finds them by content.

## 11. From 3.6 to 3.7

1. Reinstall with the official installer from the tag `v3.18.0` (section 1) and check that `rapid --version` says `Rapid OS 3.18.0`.
2. Run `rapid shortcuts install` again (with `--global` if you installed them that way). This updates `/rapid-explore` and `/rapid-feature`.
3. Nothing else is required: the journal format does not change, and prototypes keep exploring in their checkout.
4. An `mvp` or `corporate` project can now explore an idea without a separate prototype. `rapid explore start` creates the worktree `../<repo>-explore-<id>`; when the session ends, the code enters through `rapid start <mode> --from-exploration <id>`, and you remove the worktree with `rapid explore clean <id>`. See [Prototypes and hackathons](../guides/prototype.md#exploring-in-an-mvp-or-corporate-project).
5. To vouch for the journal, set up [signed approvals](../guides/signed-approvals.md) and run `rapid note seal` in your own terminal. In a `corporate` project, `rapid doctor` now warns about each closed exploration without a seal (`RAPID1466`), and `--from-exploration` refuses it until you seal.

The 3.7.0 entry of the [CHANGELOG](https://github.com/alyconr/Rapid-OS/blob/main/CHANGELOG.md) lists what 3.7 brings and the known issues.

## 12. From 3.7 to 3.8

1. Reinstall with the official installer from the tag `v3.18.0` (section 1) and check that `rapid --version` says `Rapid OS 3.18.0`.
2. Run `rapid shortcuts install` again (with `--global` if you installed them that way). This updates `/rapid-feature`, `/rapid-bugfix`, `/rapid-hardening` and `/rapid-next`: the agent names the criterion each test covers (`AC1`, `AC2`...) and writes tests that fail without the implementation.
3. Nothing else is required. A run started before keeps its ruleset and is evaluated as before.
4. New `feature`, `bugfix` and `hardening` runs check the strength of their tests (`RAPID1467`). To turn it off for a project, set `"test_strength": false` in `.rapid-os/config.json`. See [Test strength](../guides/test-strength.md).

The 3.8.0 entry of the [CHANGELOG](https://github.com/alyconr/Rapid-OS/blob/main/CHANGELOG.md) lists what 3.8 brings and the known issues.

## 13. From 3.8 to 3.9

1. Reinstall with the official installer from the tag `v3.18.0` (section 1) and check that `rapid --version` says `Rapid OS 3.18.0`.
2. Run `rapid shortcuts install` again (with `--global` if you installed them that way). The shortcuts already tell the agent not to weaken the tests that already existed; reinstalling keeps them in step with the CLI.
3. Nothing else is required. A run started with 3.8.0 keeps ruleset 5: weakened tests stay warnings there.
4. New `feature`, `bugfix` and `hardening` runs record ruleset 6: an existing test that lost assertions, had a comparing assertion turned into a truth check, is gone or got skipped, or a deleted test file, blocks the run (`RAPID1467`) until the agent gives the tests back what it removed or you accept them in your terminal (`rapid check --gate gate.tests --accept-weak-tests "<reason>"`). See [Test strength](../guides/test-strength.md#tests-that-already-existed).

The 3.9.0 entry of the [CHANGELOG](https://github.com/alyconr/Rapid-OS/blob/main/CHANGELOG.md) lists what 3.9 brings and the known issues.

## 14. From 3.9 to 3.10

1. Reinstall with the official installer from the tag `v3.18.0` (section 1) and check that `rapid --version` says `Rapid OS 3.18.0`.
2. Run `rapid shortcuts install` again (with `--global` if you installed them that way). The shortcuts now tell the agent not to start the next story in the conversation of the finished one.
3. Nothing else is required. The hooks you installed already call `rapid hook`, so they get the new check without reinstalling them. Runs created before keep their context.
4. After `rapid finish`, commit and clear the context window before the next story (`/clear` in Claude Code, `/new` in Codex, OpenCode and Pi, a new chat in Cursor, VS Code and Antigravity); with the hooks installed, the session that finished the run cannot start the next one (`RAPID1468`). To turn it off, set `"hooks": {"fresh_session": false}` in `.rapid-os/config.json`. See [Shortcuts](../guides/shortcuts.md#a-clean-context-window-for-each-story).
5. New runs compile a context budgeted from their essential sources (spec, criteria, tasks, tech stack, security rules) plus 20%, instead of 24,000 characters: fewer optional documents may enter. The run's `context-manifest.json` lists what was left out.

The 3.10.0 entry of the [CHANGELOG](https://github.com/alyconr/Rapid-OS/blob/main/CHANGELOG.md) lists what 3.10 brings and the known issues.

## 15. From 3.10 to 3.11

1. Reinstall with the official installer from the tag `v3.18.0` (section 1) and check that `rapid --version` says `Rapid OS 3.18.0`.
2. Run `rapid shortcuts install` again (with `--global` if you installed them that way). `/rapid-init` now asks whether the project uses Context7 or Firecrawl.
3. Nothing else is required. A `setup.json` written by 3.10 loads as it is, and a project that never answered keeps the tools in its `.rapid-os/config.json`.
4. To add the research servers to a finished onboarding, run `rapid setup set research-tools context7,firecrawl` (or `none`). Then `rapid mcp --ide all` writes them, with the database servers, for every agent of the project that takes MCP servers; fill in the API keys it leaves as placeholders. See the [CLI reference](../cli.md).

The 3.11.0 entry of the [CHANGELOG](https://github.com/alyconr/Rapid-OS/blob/main/CHANGELOG.md) lists what 3.11 brings and the known issues.

## 16. From 3.11 to 3.12

1. Reinstall with the official installer from `v3.18.0` (section 1) and check that `rapid --version` says `Rapid OS 3.18.0`.
2. Run `rapid config language es` to keep the previous Spanish CLI output. The project setting (`--project`) and `RAPID_LANG` can override the user setting.
3. Run `rapid shortcuts install` again after changing the language (add `--global` if you installed shortcuts globally). `rapid doctor` reports shortcuts installed in another language (`RAPID1344`).
4. Existing project files are not rewritten automatically. Run `rapid setup set archetype <id> --refresh` or `rapid setup ci --regenerate` to refresh the applicable files; Rapid OS keeps a backup. Files under `.rapid-os/` need no migration.

See the [v3.12.0 release notes](../release-v3.12.0.md) and the [CHANGELOG](https://github.com/alyconr/Rapid-OS/blob/main/CHANGELOG.md).

## 17. From 3.12 to 3.13

1. Reinstall with the official installer from `v3.18.0` (section 1) and check that `rapid --version` says `Rapid OS 3.18.0`.
2. Nothing else is required. Runs created before 3.13.0 keep their recorded `ruleset_version` (1–6) and continue to validate and replay identically; no `.rapid-os/` migration is needed.
3. New `feature`, `bugfix`, and `hardening` runs record `ruleset_version: 7` (`rule.gate.test_strength.v3`): commented-out assertions, unconditional early returns, tautologies, assertionless `fails_to_load` files, and hollow per-case acceptance criteria block with `RAPID1467`; runs modifying 2 to 8 production files also display `[!]` warnings for uncovered files in `rapid check`, `rapid next`, and `rapid approve`.

See the [v3.13.0 release notes](../release-v3.13.0.md) and the [CHANGELOG](https://github.com/alyconr/Rapid-OS/blob/main/CHANGELOG.md).

## 18. From 3.13 to 3.14

1. Install `v3.18.0` using one of the methods above. Verify that `rapid --version` prints `Rapid OS 3.18.0`.
2. Run `rapid shortcuts install` in each existing project. Add `--global` for globally installed shortcuts. This refreshes `/rapid-init`, `/rapid-explore` and `/rapid-deploy`.
3. Existing projects and sessions need no migration. Older sessions keep their history without an inferred testing strategy. Scripts calling `rapid explore start` still default to `off`. Pass `--testing tdd` to enable advisory checks.
4. For a new desktop app, choose a topology in `/rapid-init`, select the `desktop` stack and specify target systems and local storage.

See the [3.18.0 release notes](../release-v3.18.0.md) and [desktop guide](../guides/desktop.md).

## 19. From 3.14 to 3.15

Install `v3.15.0` and verify that `rapid --version` prints `Rapid OS 3.15.0` and `rapid status --help` lists `--full`. On Windows, `Get-Command rapid -All` shows which copies PowerShell can find. On macOS or Linux use `command -v rapid`. Launch Pi from the terminal with the intended executable first on PATH.

In a trusted project, refresh only the components you use. Run `rapid shortcuts install --harness pi` for the prompts. Add `--hooks` if you use run enforcement. Run `rapid pi ui install` for the optional dashboard. Use `/reload` in Pi and check `/rapid settings` for duplicate prompts or skills before removing any copies.

Try the [Pi lab](../tutorials/pi-lab.md) or [review a commit](../guides/comprehend.md). See [extras](../guides/extras.md) for the difference between removing a local registration and disabling a project rule.

## 20. From 3.15 to 3.16

Install `v3.16.0` and check `rapid --version` and `rapid arch rules layer`. Design rules are optional. To enable them in a Python/FastAPI project, review the selectors and run `rapid setup set design-rules rules.json` in your terminal before the next run. See the [design and CI guide](../concepts/architecture.md#protecting-design-rules-in-ci) before installing the workflow.

## 21. From 3.16 to 3.17

Install `v3.17.0`, verify `rapid --version` and run `rapid arch suggest --json`. Existing rules stay active. Follow the [analyzer guide](../concepts/architecture.md) before enabling other languages. Review the output of `rapid setup ci --design --regenerate` and pin `RAPID_OS_COMMIT` to the full reviewed release SHA.

## 22. From 3.17 to 3.18

Install `v3.18.0` and verify `rapid --version`. Existing rules stay active and need no migration. Run `rapid shortcuts install` again (add `--global` if you installed the shortcuts that way) so `/rapid-init` offers the enforcement levels. To try a level, run `rapid arch suggest --level strict --out rules.json`, review the file and activate it in your terminal with `rapid setup set design-rules rules.json`. If you use the design workflow, pin `RAPID_OS_COMMIT` to the full SHA of the reviewed release.
