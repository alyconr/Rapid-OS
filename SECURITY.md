# Security Policy

## Supported versions

| Version | Supported |
| :-- | :-- |
| 3.16.x | Yes |
| Earlier versions | No: please upgrade first and check whether the problem is still there |

## Reporting a vulnerability

Report it privately through GitHub: open the [Security Advisories page](https://github.com/alyconr/Rapid-OS/security/advisories/new) of the repository ("Report a vulnerability"). Please do not open a public issue, pull request or discussion for a vulnerability.

A useful report includes the output of `rapid --version`, your operating system and shell, the harness involved, the steps to reproduce and what an attacker gains.

## What to expect

Rapid OS is maintained by a small team, so these times are goals, not contractual deadlines:

| Step | Goal |
| :-- | :-- |
| Acknowledge the report | Within 5 business days |
| First assessment (accepted, needs more information, or out of scope) | Within 15 business days |
| Fix or mitigation for an accepted report | Depends on severity; we keep you informed in the advisory at least every 30 days |

We coordinate the publication date with you and credit you in the advisory unless you prefer otherwise.

## Threat model

Rapid OS runs on the same machine and as the same operating-system user as the agent it governs. The threat it addresses is an agent that ignores its instructions: it approves its own work, records evidence it did not produce, or changes the records afterwards. It is not a sandbox. Its protections fall into three layers. Each one detects or prevents something different, and none of them covers what the others do.

### 1. Integrity of the evidence

What it protects: the records of a run (`.rapid-os/evidence/`) as they were written.

- Records are append-only and content-addressed: each one carries the `content_digest` of its content, and its artifacts are bound by hash.
- Since 3.5, the evidence of a run is chained (ruleset 4 and later): each record carries the `content_digest` of the one before it. A record changed, removed or written by hand breaks the chain, and the run stops (`RAPID1452`). `rapid evidence verify`, `rapid validate` and `rapid doctor` report the first record that does not chain.
- The contract of each run binds its spec revision, its compiled context and its policy by digest.

What it does not protect: the chain makes a change to one record visible, but it is not a signature. Someone who can write `.rapid-os/` can rewrite every record after the one they changed, and the chain verifies again. Layer 2 is what binds the records to a person.

### 2. Signatures of the approvals

What it protects: that the human approvals of a run were made by a person listed in `.rapid-os/allowed_signers`, and that nothing they vouched for changed afterwards.

- Since 3.5, `rapid approve` signs each approval with the person's SSH key (`ssh-keygen -Y sign`, namespace `rapid-os-approval`). The statement covers the run, its contract, the gate, the decision and its reason, the approved working tree, and the digest of every evidence record before the approval.
- `rapid finish` verifies each signature against `.rapid-os/allowed_signers`. If the review, an earlier record or the key changed, the run stays open with no verdict (`RAPID1454`).
- Signing is required in `corporate` projects (`RAPID1453`) and optional in `mvp` ones. The same key seals the exploration journal (`rapid note seal`, namespace `rapid-os-journal`).

What it does not protect:

- A key without a passphrase, or one already unlocked in an ssh-agent, can be used by any program that runs as you, the agent included. A passphrase or a FIDO key (`ed25519-sk`) is what adds the human step.
- Whoever can commit to the repository can add a key to `allowed_signers`: review changes to it as you would review code that deploys.
- The verdict of `rapid finish` is not signed by the person. It is bound to their signed approval instead: `finish` refuses if what they signed changed.
- Approvals made before signing was set up, and runs of projects that do not sign, are not signed. There, rewriting the whole chain goes unnoticed.

See [Signed approvals](https://alyconr.github.io/Rapid-OS/guides/signed-approvals).

### 3. Execution controls

What they protect: the decisions reserved for a person, and the ledger, while the agent works.

- **Approvals from a person's terminal.** `rapid approve` (and the other decisions reserved for a person) refuses to run without a TTY or under an agent session (`RAPID1310`). It recognizes Claude Code (`CLAUDE_CODE_CHILD_SESSION`, a `claude` ancestor process), OpenCode and Pi ancestor processes.
- **Hooks in every harness.** Claude Code, Codex, Cursor, VS Code, Antigravity, OpenCode (a plugin) and Pi (an extension) get Rapid OS hooks. Before each tool call they deny:
  - the commands reserved for a person (`rapid approve`, `rapid abort`, `rapid run gate`, `rapid evidence add`, `rapid spec status`...);
  - any write inside `.rapid-os/`;
  - the use of the person's signing key.

  A stop hook keeps the agent working until the run needs a person (OpenCode has no such event). Codex runs the hooks once you trust them in `/hooks`, and Pi once you trust the project.
- **No plumbing past the gates.** Test gates count only evidence that `rapid check` produced from a counted test summary or the exact `test_command`. `rapid evidence add` refuses the producers and review fields reserved to Rapid OS (`RAPID1430`), and `rapid run gate` refuses human gates (`RAPID1431`). A test command other than the baseline's needs the person's acceptance (`RAPID1435`).
- **Tests that prove the change.** In `feature`, `bugfix` and `hardening` runs, the tests must fail without the implementation, name each acceptance criterion (checked per failing test case when the runner names cases), avoid tautological assertions or assertionless load-only test files (ruleset 7), and not weaken the tests that already existed (`RAPID1467`). When 2 to 8 production files change, selective per-file revert also flags uncovered production files with `[!]` for review. Only the person can accept weaker tests.

What they do not protect:

- The hooks' analysis of shell commands is best-effort: a command built at runtime can get past it.
- Without hooks, or with hooks the harness does not run (not trusted, `rapid` not on the `PATH`: `RAPID1339`), the agent can write `.rapid-os/` directly. Without hooks, the only check against an agent approving its own work is the TTY check, and an agent with a real terminal or a pty wrapper can get past it in harnesses whose processes Rapid OS does not recognize.
- The detection of agent sessions is best-effort, not attestation.
- Test strength checks per test case only when the runner reports failing case names (`pytest`, `unittest`, `vitest`, `jest`, `go test -v`, `cargo test`), does not perform line-level mutation testing, and does not catch a comparison made looser against a weaker value (`== 3` replaced by `> 0`). Human review covers that.

The [README](README.md#harness-guarantees) lists what is enforced for each harness.

## In scope

Bugs where Rapid OS breaks a promise it makes, for example:

- `rapid evidence add` accepting a producer or a review field reserved to Rapid OS.
- A run reaching `PASS` without the real test run or the human approval its contract requires, using only Rapid OS commands.
- An evidence record changed in place without the chain reporting it (`RAPID1452`), in a run of ruleset 4 or later.
- `rapid finish` accepting a signed approval after the review, an earlier record or `allowed_signers` changed.
- `rapid approve` working from an agent session where Rapid OS documents the refusal, or a hook letting through a reserved command or a write to `.rapid-os/` written plainly (not built at runtime).
- A malicious repository making Rapid OS run a program just by being read.
- Rapid OS writing outside the project when it says it does not, or path traversal through its inputs.

## Out of scope

- What the threat model above lists as not protected: rewriting the whole chain in a project that does not sign, a signing key the agent can use, a shell command built at runtime, a harness without hooks.
- Rapid OS is not an operating-system sandbox: a harness capability is a declaration, not an enforced restriction.
- The commands you ask it to run: `test_command` and the argv of `rapid check` run with your permissions.
- The behavior or the security of the harnesses, the models and the MCP servers themselves.
- Vulnerabilities in the code an agent writes. A `PASS` verdict certifies that the contract and the recorded evidence were satisfied, not that the software is free of defects.
- Versions that are no longer supported.
