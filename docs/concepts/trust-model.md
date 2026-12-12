---
title: The trust model
description: What Rapid OS enforces in each of the seven harnesses, the three layers of protection, what each one does not protect, and what a team should set up.
---

# The trust model

Rapid OS runs on the same machine, as the same user, as the agent it governs. It is not a sandbox. The threat it addresses is an agent that ignores its instructions: it approves its own work, records evidence it did not produce, or changes the records afterwards.

This page gives the protection in three parts:

- what is **enforced** in each harness;
- the **three layers** of protection;
- what a team should **set up** to get all of it.

The same threat model, with how to report a vulnerability, is in [SECURITY.md](https://github.com/alyconr/Rapid-OS/blob/main/SECURITY.md).

## What each harness enforces

In every harness the shortcuts tell the agent not to approve its own work, not to pass the test gate with plumbing, and not to write `.rapid-os/`. The table covers what is **enforced** when the agent ignores that.

| Harness | Approving a human gate from the agent | Passing the test gate with plumbing | Writing to `.rapid-os/` directly |
| :-- | :-- | :-- | :-- |
| **Claude Code** (with hooks) | **Refused**: `rapid approve` detects `CLAUDE_CODE_CHILD_SESSION=1`, a Claude Code ancestor process and the lack of a TTY (`RAPID1310`), and the `PreToolUse` hook denies the command. Best-effort, not attestation. | **Refused** (see below). | **Denied by the `PreToolUse` hook** in file tools and in shell commands. Shell analysis is best-effort: a command built at runtime can get past it. |
| **Codex** (with hooks) | **Refused by the `PreToolUse` hook**, once you trust it in `/hooks`. Without hooks, only the TTY check: Rapid OS does not recognize this harness's processes, so an agent with a real terminal or a pty wrapper can get past it. | **Refused** (see below). | **Denied by the `PreToolUse` hook** in `apply_patch` and in shell commands. Shell analysis is best-effort. Without hooks, not prevented. |
| **Cursor** (with hooks) | **Refused by the `beforeShellExecution` hook.** Without hooks, only the TTY check, with the same limit as Codex. | **Refused** (see below). | **Denied by the hooks** in `Write`, `Edit` and `Delete` and in shell commands. Shell analysis is best-effort. Without hooks, not prevented. |
| **VS Code** (with hooks, Copilot sessions) | **Refused by the `preToolUse` hook.** Without hooks, only the TTY check, with the same limit as Codex. | **Refused** (see below). | **Denied by the `preToolUse` hook** in the edit tools and in shell commands. Shell analysis is best-effort. Without hooks, not prevented. |
| **Antigravity** (with hooks) | **Refused by the `PreToolUse` hook.** Without hooks, only the TTY check, with the same limit as Codex. | **Refused** (see below). | **Denied by the `PreToolUse` hook** in `write_file`, `edit_file` and `run_command`. Shell analysis is best-effort. Without hooks, not prevented. |
| **OpenCode** | **Refused** when launched from OpenCode: `rapid approve` recognizes an `opencode` ancestor process and requires a TTY (`RAPID1310`). | **Refused** (see below). | **Denied by the Rapid OS plugin** (`.opencode/plugins/rapid-os.js`) in the edit tools and in shell commands. There is no stop hook. Without the plugin, not prevented. |
| **Pi** | **Refused** when launched from Pi: `rapid approve` recognizes a `pi` ancestor process (or Node running `pi-coding-agent`) and requires a TTY (`RAPID1310`). | **Refused** (see below). | **Denied by the Rapid OS extension** (`.pi/extensions/rapid-os.ts`), once you trust the project. Without it, not prevented. |

- **The plumbing rules are the same in all seven.** In runs with ruleset 3 or later:
  - test gates count only evidence that `rapid check` produced from a counted test summary or the exact `test_command`;
  - `rapid evidence add` refuses the reserved producers (`rapid:*`), a `review` from `user` and the review fields only Rapid OS writes (`RAPID1430`);
  - `rapid run gate` refuses human gates (`RAPID1431`);
  - a test command other than the baseline's blocks `rapid finish` until you accept it in your terminal (`RAPID1435`).
- **The hooks.** Every harness has two:
  - one denies the reserved commands and the writes to `.rapid-os/`;
  - one keeps the agent working until the run needs a person. OpenCode has no event for this one.

  In OpenCode and Pi they are a plugin and an extension that Rapid OS writes. `rapid setup finish` adds them for each chosen agent; otherwise use `rapid init --hooks` or `rapid shortcuts install --hooks`. If `rapid` is not on the `PATH` the hooks cannot start, and `rapid doctor` warns (`RAPID1339`).
- **A clean session per story.** After `rapid finish`, the pre-tool hook also refuses `rapid start` in the agent session that finished the run (`RAPID1468`).

## The three layers

Each layer detects or prevents something different. None of them covers what the others do.

### 1. Integrity of the evidence

**What it protects:** the records of a run, as they were written.

- Records are append-only and content-addressed, and their artifacts are bound by SHA-256.
- Since 3.5, each record carries the digest of the one before it. A record changed, removed or written by hand breaks the chain, and the run stops (`RAPID1452`). `rapid evidence verify`, `rapid validate` and `rapid doctor` name the first record that does not chain.
- Each run's contract binds its spec revision, its compiled context and its policy by digest.

**What it does not protect:** the chain makes a change visible, but it is not a signature. Someone who can write `.rapid-os/` can rewrite every record after the one they changed, and the chain verifies again. Layer 2 is what binds the records to a person.

### 2. Signatures of the approvals

**What it protects:** that each human approval was made by a person listed in `.rapid-os/allowed_signers`, and that nothing they vouched for changed afterwards.

- `rapid approve` signs each approval with the person's SSH key. The signed statement covers:
  - the run and its contract;
  - the gate, the decision and its reason;
  - the approved working tree;
  - the digest of every evidence record before the approval.
- `rapid finish` verifies each signature. If the review, an earlier record or the key changed, the run stays open with no verdict (`RAPID1454`).
- Signing is required in `corporate` projects (`RAPID1453`) and optional in `mvp` ones. The same key seals the exploration journal (`rapid note seal`).

**What it does not protect:**

- A key without a passphrase, or one already unlocked in an ssh-agent, can be used by any program that runs as you, the agent included. A passphrase or a FIDO key (`ed25519-sk`) adds the human step.
- Whoever can commit to the repository can add a key to `allowed_signers`. Review changes to it as you would review code that deploys.
- Projects that do not sign: there, rewriting the whole chain goes unnoticed.

### 3. Execution controls

**What they protect:** the decisions reserved for a person, and the ledger, while the agent works.

- **Approvals only from a person's terminal.** `rapid approve` refuses without a TTY or under a recognized agent session (`RAPID1310`).
- **Hooks in every harness**, as in the table above.
- **No plumbing past the gates**, as listed above.
- **Tests that prove the change.** In `feature`, `bugfix` and `hardening` runs, the tests must fail without the implementation, name each acceptance criterion (checked per test case when the runner names failing cases), avoid tautological assertions or assertionless load-only test files, and not weaken the tests that already existed (`RAPID1467`). When 2 to 8 production files change, selective per-file revert also flags uncovered production files with `[!]` for review. Only the person can accept weaker tests. See [Test strength](../guides/test-strength.md).

**What they do not protect:**

- The hooks' analysis of shell commands is best-effort: a command built at runtime can get past it.
- Without hooks, the agent can write `.rapid-os/` directly. The same is true when the harness does not run the hooks: they are not trusted, or `rapid` is not on the `PATH`.
- The detection of agent sessions is best-effort, not attestation.
- Test strength checks per test case only when the runner reports failing case names (`pytest`, `unittest`, `vitest`, `jest`, `go test -v`, `cargo test`), does not perform line-level mutation testing, and does not catch a comparison made looser against a weaker value (`== 3` replaced by `> 0`). Your review is what catches that.

## What a team should set up

| To get… | Do this |
| :--- | :--- |
| The hooks in every agent | `rapid setup finish` with your agents chosen, or `rapid shortcuts install --hooks --harness <id>` |
| Hooks that actually run | Trust them in Codex (`/hooks`), trust the project in Pi (`/trust`), trust the folder in VS Code, and keep `rapid` on the `PATH` (`rapid doctor`) |
| Signed approvals | The `corporate` archetype, or `rapid signing setup` for each approver in their own terminal. Use a key with a passphrase or a FIDO key, and commit `.rapid-os/allowed_signers` |
| Line endings that don't break digests | `.rapid-os/** -text` in `.gitattributes` (`rapid setup finish` adds it; `rapid doctor` warns with `RAPID1436`) |
| A review that catches what rules cannot | Read the approval summary. It marks each acceptance criterion and the tests that do not prove it |

See [Signed approvals](../guides/signed-approvals.md), [Shortcuts per harness](../guides/shortcuts.md) and [Product Limits and Boundaries](product-boundaries.md).
