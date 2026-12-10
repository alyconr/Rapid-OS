---
description: "Shows the state of the active Rapid OS run: tasks, gates and last verdict."
context-command: rapid status --json
allowed-commands: status
---
# Rapid OS: status

{{context_step}}

Sum up for the person the state of the active run from the output of `rapid status --json`:

- Mode, run and overall state.
- Completed tasks against the total and the list of `run.tasks`: each task with its state (`status`), its title and the evidence ids that back it (`evidence_ids`). The checkboxes of the spec's `tasks.md` are not the progress: they stay `[ ]` even when the task is done.
- Gates with their state (`status`), which ones wait for human approval, and the last verdict.

If `session` is `null`, say there is no active run; if `last_run` exists, also sum up its tasks and gates as those of the last run. Suggest `/rapid-feature` or another `/rapid-<mode>` (in Codex: `$rapid-feature` or `$rapid-<mode>`). If the output carries `person_actions`, show them as they are with their explanation (`why`) and ask the person to run them in their own terminal; do not run them yourself. This command is read-only: do not run anything else and do not edit `.rapid-os/`.
