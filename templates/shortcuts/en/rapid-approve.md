---
description: "Shows the pending Rapid OS human gates and the exact command to approve them in your terminal."
argument-hint: "[gate]"
context-command: rapid status --json
disable-model-invocation: true
allowed-commands: status
---
# Rapid OS: approve gates

{{context_step}}

Only a person approves a human gate, in their own terminal. From the output of `rapid status --json`:

1. List the gates pending human approval (types `peer_review`, `security_review`, `migration_review`, `manual_approval` and `final_verification`; ids such as `gate.peer-review`).
2. For each one, summarize the recorded evidence that backs the review.
3. Give the exact command with the gate's id, for the person to run in another terminal, outside the agent, and answer `y`: `rapid approve <gate>` (with a single pending gate `rapid approve` is enough). Before asking it shows the summary (criteria, tasks, result of `gate.tests` and `gate.architecture`); if the person answers `N` or Enter, nothing changes. To reject it, the command is `rapid approve <gate> --reject --reason "<reason>"` (it asks for its own `[y/N]` confirmation). If the person named a gate as the argument, give only that command. After the last approval, if the run has a worktree the next step is `rapid finish --merge` (it makes the commit on `rapid/<run-id>` and the merge after its `[y/N]`); without a worktree, `rapid finish`. Do not suggest running it from this session (neither with the exclamation prefix nor in any other way) and always use the exact id of the gate.

Say once that, if the person could not explain this change in their own words, they can use `/rapid-comprehend` (`$rapid-comprehend` in Codex) before approving. It is optional and blocks nothing.

Never run `rapid approve`, `rapid run gate` or `rapid evidence add`, and never edit `.rapid-os/`. If there are no pending gates, say so.
