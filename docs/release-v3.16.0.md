# Rapid OS v3.16.0 release notes

**Release Version**: `3.16.0`

December 22, 2026 · Python 3.10+

## Check design rules before closing a task

In Python/FastAPI projects, run `rapid arch rules` to see the available checks. For example, use a layer rule to reject database imports in application code. Use an injected port rule to require a use case to obtain its dependency through the constructor and delegate a call to it.

- Configure a reviewed policy with `rapid setup set design-rules rules.json` or add rules to a feature specification. Existing projects opt in.
- Inspect `rapid arch check --json` for violations and folder coverage. A task with a design violation stays open, including with `--no-check`. Final verification checks the code again.
- For behavioral rules, name an exact pytest case. Rapid checks that it passes and observes the declared interactions. Review assertions and untested branches separately.

## Verify a change in CI

Run `rapid arch ci --base-dir ../base` against a separate trusted checkout. The base supplies the project rules. Removing a protected class, weakening an existing required test or editing protected configuration blocks verification. New files inside a scope are checked automatically.

Install the optional workflow with `rapid setup ci --design`. In each consuming repository, set `RAPID_OS_COMMIT` to the full reviewed commit SHA for this release. Protect the workflow and require the check before merging. Run project tests on isolated runners without secrets.

## Upgrade

Install `v3.16.0`, verify `rapid --version` and refresh your shortcuts with `rapid shortcuts install`. The Pi lab now prints shell-specific commands for Bash, Zsh and PowerShell.

The governance core still uses only the Python standard library. Behavioral rules require pytest in the testing environment. Optional integrations may need Node.js, `npx` and network access.

[Design rules and CI](https://alyconr.github.io/Rapid-OS/concepts/architecture) · [Upgrade guide](https://alyconr.github.io/Rapid-OS/installation/upgrade)
