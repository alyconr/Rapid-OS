# Rapid OS v3.14.0 release notes

**Release Version**: `3.14.0`

**Prepared on December 13, 2026** · Python 3.10+

Rapid OS now supports desktop applications and lets teams choose when to use test-driven development during exploration.

## Build your first desktop application

Start with `/rapid-init` and choose Tauri, Electron or Python with PySide6. The five topologies cover a local app, an app with its own API, a managed backend, and a shared API with a web or mobile client. Select Windows, macOS or Linux targets and choose files, SQLite or no local persistence.

Setup records the architecture. The first feature task opens a window, connects a use case and tests a domain rule. Try the [inventory examples](https://github.com/alyconr/Rapid-OS/tree/v3.14.0/examples/desktop) to compare the three stacks. The Python example also exercises backups, migrations and conflicting offline edits. Each application decides how to resolve conflicts.

The desktop deployment plan generates native packaging jobs for GitHub Actions, GitLab CI or Jenkins. Local verification checks configuration. CI runs the packaged application and saves the artifact and its SHA-256 checksum. A person controls signing, notarization and publication.

## Choose how to test a hypothesis

`/rapid-explore` proposes `tdd` for business rules or algorithms and `off` for visual exploration. Confirm the proposal or choose a different strategy. With the direct CLI, `rapid explore start` still defaults to `off`. Use `--testing adaptive` to choose interactively or pass `--testing tdd` in scripts.

In TDD mode, `rapid next` and `rapid explore status` warn when code changes without a corresponding test file change or the project lacks a test command. These warnings never block exploration. `DEMO.md` and `GRADUATION.md` distinguish observed file changes from test execution. At graduation, review inherited tests before the first governed feature establishes its baseline.

## Upgrade

Existing sessions and projects need no migration. After upgrading, check `rapid --version` and run `rapid shortcuts install` in existing projects. Use `--global` for global shortcuts.

The governance core still uses only the Python standard library. Optional integrations may use Node.js, `npx` and network access. Desktop examples require their respective toolchains and native build dependencies.

[Upgrade guide](https://alyconr.github.io/Rapid-OS/installation/upgrade) · [Desktop guide](https://alyconr.github.io/Rapid-OS/guides/desktop) · [Selective TDD lab](https://alyconr.github.io/Rapid-OS/tutorials/adaptive-tdd-lab)
