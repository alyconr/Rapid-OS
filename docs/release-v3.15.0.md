# Rapid OS v3.15.0 release notes

**Release Version**: `3.15.0`

**Prepared on December 21, 2026** · Python 3.10+

You can now follow a run in Pi, inspect the evidence behind a verdict and practice explaining a change before approving it.

## Follow a run in Pi

Run `rapid pi ui install` at the project root. After reviewing and trusting the project, use `/reload` in Pi and open `/rapid`. Eight views cover progress, tasks, gates, usage, quality, evidence, actions and settings. The dashboard targets Pi 1.10.0 and includes compatibility checks for Pi 1.4.0 on Windows and Linux.

- Compare session totals with the observed usage of a run or exploration. Partial measurements and missing prices are labeled.
- Open Evidence to review checks or the journal of an exploration. A closed exploration retains its conclusion and workspace information.
- Use `rapid status --json --full` to read the same project state from a terminal. An open story no longer hides the previous verdict. Human approval stays in your own terminal.

## Explain a change with Comprehend

The twelfth shortcut, `/rapid-comprehend`, works in all seven supported agents. Select a commit, file, run or exploration. Try `/rapid-comprehend interview` to practice answering questions before seeing feedback. Request a sequence diagram, offline HTML page or Markdown study guide. Reviews never count as tests or approval.

## Keep team settings and project files intact

- Setup checks Ponytail skills and CodeGraph MCP registrations per agent. Missing local tools leave shared rules intact. Linked worktrees use the main checkout's index.
- `rapid extras remove codegraph --harness pi` removes the local registration. Keeping the CLI installed no longer activates automatic rules. Use `rapid extras use codegraph --off` for a project-wide opt-out.
- `rapid init` respects your answer before editing an existing `.gitignore`. Rapid preserves a project-owned `JOURNAL.md` and detects edits after approval. Adding a generated note alone does not require another approval.

## Upgrade

Install `v3.15.0` and verify `rapid --version`. Refresh your shortcuts with `rapid shortcuts install`, adding `--global` for a user installation. For Pi projects with enforcement, run `rapid shortcuts install --harness pi --hooks`. Install or refresh the dashboard separately.

The governance core still uses only the Python standard library. Optional integrations can require Node.js, `npx` and network access.

[Upgrade guide](https://alyconr.github.io/Rapid-OS/installation/upgrade) · [Pi lab](https://alyconr.github.io/Rapid-OS/tutorials/pi-lab) · [Comprehend](https://alyconr.github.io/Rapid-OS/guides/comprehend) · [Extras](https://alyconr.github.io/Rapid-OS/guides/extras)
