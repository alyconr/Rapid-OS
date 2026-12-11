---
title: How Rapid OS works
description: The conceptual architecture of Rapid OS 3.12. Who does what, the three layers, a run step by step, the chain that makes a verdict believable, and where the state lives.
---

# How Rapid OS works

This page is the picture to keep in mind. It shows who does what, the three layers, what happens during a run, and why its verdict can be trusted. The details live in the pages it links to.

## Who does what

Three actors share the work, and each one does only its part:

```text
   YOU                          YOUR AGENT                       RAPID OS (local CLI)
   ───                          ──────────                       ────────────────────
   ask for the work      ──►    drafts the spec          ──►     records the spec and the contract
   (/rapid-feature …)           writes the code                  runs the test command itself
                                runs rapid start/check/finish    records the evidence, chained
                                stops when a person is needed    checks that the tests prove the change
   approve or reject     ◄──    gives you the exact command      refuses that decision to the agent
   in YOUR terminal                                              computes the verdict (no LLM)
   review and commit
```

- **You** decide: what to build, whether to accept the result, and what to commit.
- **Your agent** (Claude Code, Codex, Cursor, VS Code, Antigravity, OpenCode or Pi) does the engineering work. It drives the run with the shortcuts.
- **Rapid OS** sets the rules of the run, observes and records what happens, and returns a verdict. It never writes your code, never approves for you, and never calls a model.

## Three layers

```text
  Shortcuts and hooks        /rapid-feature, /rapid-bugfix, …      what you type in the agent;
  (one set per harness)      pre-tool and stop hooks               the hooks keep the agent inside the rules
          │
          ▼
  Porcelain                  rapid start · next · check · task     drives one run: asks what is missing,
  (the daily verbs)          attach · finish · approve · status    runs the test command, records evidence
          │
          ▼
  Plumbing                   rapid spec · run · evidence · eval    immutable records and deterministic rules:
  (the governance engine)    policy · harness · context · scan     specs, contracts, evidence, verdicts
          │
          ▼
  .rapid-os/ + Git           specs/ runs/ evidence/ evals/         the append-only ledger, versioned with the code
```

- **Shortcuts** are files that teach your agent the loop: ask `rapid next` what to do, do it, check it, repeat. The **hooks** deny the agent the commands reserved for a person and any write inside `.rapid-os/`.
- **The porcelain** is what the shortcuts run. At its centre is the Conductor, a pure function that asks the evaluator what is still missing and answers with the next action. `rapid next` never changes anything, so the agent can ask as often as it needs.
- **The plumbing** is the v3 engine. It keeps immutable specs and contracts, an append-only run history, evidence bound by SHA-256, and a behavioral evaluator that applies fixed rules. You use it directly only in advanced mode: CI, debugging, auditing.

Details: [Orchestration architecture](../architecture/orchestration.md) and [v3 architecture](../architecture/rapid-os-v3.md).

## A run, step by step

A run is one piece of governed work: one spec, in one mode, from start to verdict.

```text
 1  /rapid-feature <goal>               you, in the agent
 2  rapid next  → author_spec           the agent drafts the spec: objective, AC1…ACn, tasks
 3  rapid start feature                 Rapid OS records the spec revision, the contract and the
                                        starting commit; the baseline runs the test command
 4  implement_task  (T001, T002, …)     the agent writes code and tests;
    rapid check / rapid task done       Rapid OS runs the test command and records the evidence
 5  verify  → rapid check --gate gate.tests
                                        the test gate; then test strength: the new tests must fail
                                        on the starting commit and name each AC (RAPID1467)
 6  await_human_approval                the agent STOPS and prints the command for you
 7  rapid approve gate.final-verification
                                        you, in your terminal: a summary, [y/N], signed with your
                                        SSH key when the project signs (corporate always)
 8  /rapid-next  → rapid finish         records the changed files, evaluates, prints the verdict:
                                        pass · pass_with_waivers · fail · unverified
 9  you review and commit; the next story starts in a clean session (/clear, /new, a new chat)
```

Each mode changes some steps:

- `bugfix` first reproduces the bug with a test that fails (`rapid check --expect fail`).
- `refactor` cannot lose passing tests.
- `hardening` works in an isolated worktree and ends with `rapid finish --merge`.
- `research` attaches its findings with `rapid attach`.
- `deploy` generates and verifies deployment artifacts.

See [Engineering modes](../guides/modes/index.md) and [When the agent stops](../getting-started/when-the-agent-stops.md).

## Why the verdict can be trusted

A `pass` is only worth what stands behind it. Each link below closes a way an agent could reach "done" without doing the work:

```text
  the test command ran            only rapid check, running the project's test_command,
                                  satisfies gate.tests (evidence added by hand cannot)
          │
  the tests prove the change      each new test file fails on the starting commit;
                                  each acceptance criterion is named by one          RAPID1467
          │
  no test was weakened            existing tests keep their assertions, are not
                                  skipped or removed                                 RAPID1467
          │
  something actually changed      no PASS for a tree equal to the starting one        RAPID1441
          │
  nothing was rewritten           each evidence record chains to the one before       RAPID1452
          │
  a person approved               only from a terminal, never from the agent         RAPID1310
                                  signed over the evidence it saw (corporate)         RAPID1454
          │
  the verdict                     deterministic rules over that evidence; no LLM judge
```

These checks are strong, but each has a limit: the hooks' analysis of shell commands is best-effort, and a key without a passphrase can be used by an agent that runs as you. [The trust model](trust-model.md) lists, harness by harness, what is enforced and what is not.

## Where the state lives

The state of the work is not in the chat:

| What | Where |
| :--- | :--- |
| The project's decisions (stack, test command, architecture rule, security baseline) | `.rapid-os/config.json`, `.rapid-os/setup.json`, `.rapid-os/standards/` |
| The project documents (brief, business rules, data model, architecture) | `docs/`, with their provenance: provided, drafted or skipped |
| Each spec and its immutable revisions | `.rapid-os/specs/<id>/` |
| Each run: contract, compiled context, state history | `.rapid-os/runs/<run-id>/` |
| The evidence and the verdicts | `.rapid-os/evidence/<run-id>/`, `.rapid-os/evals/<run-id>/` |
| The active run | `.rapid-os/session.json` (disposable, not versioned) |
| The code | your working tree and Git |

The state lives in files, so any session can pick a run up with `/rapid-next`. That is also why each story should start in a clean context window: the agent loses nothing it needs, and it stops carrying the previous story's assumptions. With the hooks installed, the session that finished a run cannot start the next one (`RAPID1468`).

The full layout: [File structure](../guides/project-layout.md).

## What runs where

The boundaries, as [Product Limits and Boundaries](product-boundaries.md) states them:

- **It does not use LLM-as-a-judge.** The evaluations are deterministic, standard-library Python.
- **Plumbing executes nothing from the repository; porcelain executes only what it is asked to.** That is the `test_command`, the argv of `rapid check`, the git commands that record a run's changes, and, in deploy mode, the read-only checks of `rapid deploy verify`.
- **It never approves human gates.** A person runs `rapid approve` in their terminal.
- **Hooks deny tools to the agent, but Rapid OS does not invoke agents.**
- **Rapid OS generates and verifies deployment artifacts; it never deploys.**

## Next

- [The trust model: what each harness enforces](trust-model.md)
- [What Rapid OS 3.12 does](capabilities.md)
- [Getting Started](../getting-started.md)
- [Core concepts (the data models)](core-concepts.md)
