---
title: Why Rapid OS
description: The six problems of building software with AI agents, what Rapid OS does about each one, and what you see when it works.
---

# Why Rapid OS

AI coding agents (Claude Code, Codex, Cursor, VS Code with Copilot, Antigravity, OpenCode, Pi) write code fast. In a real team, speed without proof turns into risk: the agent says "done", and nobody knows what was actually checked.

Rapid OS sits next to your agent. The agent still writes the code. Rapid OS gives it the project's decisions as context, sets the rules of each piece of work, runs the tests itself, records what happened, and asks a person before anything counts as finished.

**Your agent says "done". Rapid OS checks it.**

---

## Six problems and what Rapid OS does about them

### 1. "Done" without proof

**What happens today.** The agent writes *"I implemented it and all tests pass"*. Sometimes the tests did not run. Sometimes the new test passes with or without the change, so it proves nothing. Sometimes an old test lost an assertion so the suite could go green.

**What Rapid OS does.**

- The test gate counts only the tests Rapid OS ran itself with the project's `test_command`.
- Each new or changed test file must fail on the commit the run started from, and each acceptance criterion must be named by one.
- An existing test that lost assertions, was skipped or was removed blocks the run.
- A run that changed nothing does not pass.

**What you see.** `rapid next` stops with `RAPID1467` and names the test file or the criterion that is not proven. A run without a change gets `RAPID1441`. See [Test strength](../guides/test-strength.md).

### 2. The agent approves its own work

**What happens today.** The agent has a shell. Nothing stops it from running the command that marks the review as done.

**What Rapid OS does.**

- Human gates are approved only by `rapid approve` in a person's own terminal.
- The hooks of each harness deny the agent the reserved commands and the writes to `.rapid-os/`.
- In `corporate` projects each approval is signed with the person's SSH key.

**What you see.** From the agent, `rapid approve` fails with `RAPID1310`. The agent stops and gives you the exact command to run. See [When the agent stops](../getting-started/when-the-agent-stops.md) and [Signed approvals](../guides/signed-approvals.md).

### 3. Context loss and drift

**What happens today.** The agent forgets the architecture rules, uses a library version the project does not use, or fills gaps with assumptions. A long conversation makes it worse.

**What Rapid OS does.**

- The onboarding (`/rapid-init`) records the stack, the test command, the architecture rule and the project documents.
- What the agent drafted reaches the context marked as an assumption until you confirm it.
- Each run gets a context built for its spec, within a budget.
- After a run, the next story starts in a clean session: the state lives in `.rapid-os/` and Git, not in the chat.

**What you see.** The agent's instructions name their sources and say which ones are drafts. Starting a new story in the old session is refused with `RAPID1468`. See [What the agent knows about your project](../getting-started/first-context.md).

### 4. Volatile prompts instead of specifications

**What happens today.** A chat message has no version, no acceptance criteria and no stated scope. Two weeks later nobody knows what was asked.

**What Rapid OS does.** Each run starts from a spec with an objective, acceptance criteria (`AC1`, `AC2`…) and tasks, stored as an immutable revision. The agent drafts it from your request; the run is bound to that exact revision.

**What you see.** `rapid status` shows the spec, its tasks and their state. See [Writing the spec](../getting-started/first-spec.md).

### 5. Scope creep

**What happens today.** Asked to fix a bug in the login form, the agent also refactors two components and changes a dependency.

**What Rapid OS does.**

- Each engineering mode (`feature`, `bugfix`, `refactor`, `hardening`, `research`, `deploy`) has its own rules and gates.
- A bugfix must name its root cause and reproduce the bug first.
- A refactor must keep the tests that passed.
- Hardening runs in an isolated worktree.
- `gate.architecture` checks the imports against the project's architecture rule.

**What you see.** A warning when none of the files the run changed is under the paths its spec names (`RAPID1442`), and a gate that fails when a layer imports what it should not. See [Engineering modes](../guides/modes/index.md).

### 6. No record of what happened

**What happens today.** After the merge, the only trace is the diff and a chat log.

**What Rapid OS does.**

- Every check is recorded as evidence, with the command, its result and a SHA-256 digest of each artifact.
- Each record carries the digest of the one before it.
- The verdict is derived from the evidence by deterministic rules, never by an LLM.

**What you see.** `rapid finish` prints a verdict (`pass`, `pass_with_waivers`, `fail`, `unverified`). A record rewritten by hand is reported as `RAPID1452`. See the [Evidence Engine](../cookbooks/evidence-engine.md).

---

## Without and with Rapid OS

| | Without Rapid OS | With Rapid OS 3.12 |
| :--- | :--- | :--- |
| **Tests** | The agent says they pass. | Rapid OS runs them, and checks that they fail without the change. |
| **Approval** | Whoever has the shell. | A person, in their terminal, signed with their SSH key if the project requires it. |
| **Context** | Whatever fits in the chat. | The project's decisions, with their provenance, in a budget per run. |
| **Specification** | A chat message. | An immutable spec revision with acceptance criteria. |
| **Scope** | Whatever the agent decides. | A mode with its rules, gates and architecture check. |
| **Record** | A diff and a chat log. | Chained evidence and a deterministic verdict. |

The complete list, with the release each capability arrived in, is in [What Rapid OS 3.12 does](capabilities.md).

## Who it is for

- **Developers** who use an AI agent every day and want to trust its "done" without re-checking everything by hand.
- **Tech leads and architects** who want the project's architecture and security rules to hold, whichever agent each person uses.
- **Teams** that need traceability from the request to the spec, the tests and the approval.
- **QA and compliance** who need a record that cannot change silently, and a verdict no model produced.
- **Hackathon and prototype teams** who want to move fast, keep a journal, and graduate the prototype on purpose.

## When you don't need it

- One-off scripts or throwaway experiments where nobody will rely on the result.
- Work without tests and without the intention to add them: most of the guarantees rest on a test command.
- Changes you review line by line anyway, in a codebase too small for drift to matter.

## Next

- [What Rapid OS 3.12 does](capabilities.md)
- [Install Rapid OS](../installation/index.md)
- [Getting Started](../getting-started.md)
- [Hands-on labs](../tutorials/index.md)
