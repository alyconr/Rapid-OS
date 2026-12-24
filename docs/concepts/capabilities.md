---
title: What Rapid OS 3.18 does
description: Every capability of Rapid OS 3.18, grouped by the problem it solves, with the command, the release it arrived in and the diagnostic code you see.
---

# What Rapid OS 3.18 does

Each section starts with a problem teams run into when an AI agent writes their code. Under it are the parts of Rapid OS that deal with that problem. Each row gives the command or shortcut, the release it arrived in, and the `RAPIDxxxx` code you see when the rule stops something. The codes are listed in the [diagnostics catalog](../troubleshooting/diagnostics.md).

You don't need to learn these commands to benefit from them. You type `/rapid-<mode>` in your agent; the agent runs the commands; you approve in your terminal. See [Getting Started](../getting-started.md).

## Design checks in 3.18

Propose [design rules](architecture.md) with `rapid arch suggest --level basic|standard|strict` and activate them in your terminal. Rules check imports, calls and methods in Python, TypeScript, JavaScript or Java. FastAPI projects can also verify Adapter, Decorator, Unit of Work, CQRS and Value Object. `rapid arch rules` lists every rule, and design rules are checked at task completion. Use `rapid arch ci` to check a change against the base branch's rules. Violations produce `RAPID1420`.

## Review the work in 3.15

- [Pi](../integrations/pi.md) reads `rapid status --json --full` to show the evidence, verdict, next action and exploration journal. The optional dashboard also measures usage observed in the current session.
- [Comprehend](../guides/comprehend.md) helps you explain a commit, run or prototype. It separates recorded decisions from inferences and saves study materials on request.
- [Extras](../guides/extras.md) keep shared project rules when a local installation is missing. Automatic CodeGraph activation checks the agent's MCP registration.

## "Done" without proof

The agent says the tests pass. Rapid OS checks it.

| Capability | How | Since | Code |
| :--- | :--- | :--- | :--- |
| The test gate counts only the tests Rapid OS ran itself | `rapid check --gate gate.tests` runs the project's `test_command`; evidence written by hand (`rapid evidence add`) cannot satisfy it | 3.2 | `RAPID1430`, `RAPID1431` |
| No PASS without a change | A run whose tree does not differ from where it started does not pass | 3.2 | `RAPID1441` |
| A bugfix fixes the cause | The spec names the `root_cause`; the run's tests must reproduce the bug on the starting commit | 3.2 | `RAPID1438`, `RAPID1439` |
| The tests must prove the change | Each new or changed test file must fail on the starting commit, and each acceptance criterion (`AC1`, `AC2`…) must be named by such a file | 3.8 | `RAPID1467` |
| Existing tests cannot be weakened | A test that lost assertions (including commented-out assertions or dead code after an unconditional `return`), had a comparison turned into a truth check, was removed or skipped blocks the run | 3.9 (hardened in 3.13) | `RAPID1467` |
| Static bypasses, hollow criteria in multi-test files, and uncovered production files are surfaced | Tautological assertions and assertionless `fails_to_load` files block (`RAPID1467`); per-case attribution checks each criterion inside failing files; selective per-file revert flags uncovered production files with `[!]` | 3.13 (ruleset 7) | `RAPID1467` |
| The approval summary shows the result per criterion and business rules | You read the diff where it is marked (`[X]`, `[!]`), alongside any `business_rules` from the spec | 3.8 (extended in 3.13) | — |

Details: [Test strength](../guides/test-strength.md).

## The agent approves its own work

Every human gate is decided by a person in their own terminal.

| Capability | How | Since | Code |
| :--- | :--- | :--- | :--- |
| Human gates only from a person's terminal | `rapid approve` needs a TTY and refuses when an ancestor process is an agent harness | 3.1, extended in 3.2 and 3.5 | `RAPID1310` |
| Hooks in all seven harnesses | Claude Code, Codex, Cursor, VS Code, Antigravity, OpenCode and Pi deny the agent the reserved commands and the writes to `.rapid-os/` | Claude Code 3.1, the others 3.5 | — |
| Approvals signed with the person's SSH key | `rapid signing setup` once; `rapid approve` signs; `rapid finish` verifies. Required in `corporate` projects | 3.5 | `RAPID1453`–`RAPID1455` |
| Test commands other than the baseline's need the person | `rapid finish` stops until you accept it in your terminal | 3.2 | `RAPID1435` |

Details: [Signed approvals](../guides/signed-approvals.md) and [The trust model](trust-model.md).

## Records that can be rewritten

What the run recorded cannot change silently after the fact.

| Capability | How | Since | Code |
| :--- | :--- | :--- | :--- |
| Chained evidence | Each evidence record carries the digest of the one before it | 3.5 (ruleset 4) | `RAPID1452` |
| An approval bound to the evidence it saw | The signature covers the evidence set digest; evidence changed after it does not verify | 3.5 | `RAPID1454` |
| A journal of decisions, chained and sealed | `rapid note` chains each entry; `rapid note seal` signs it | 3.6, seals 3.7 | `RAPID1459`, `RAPID1465` |

## Context amnesia and drift

The agent works from what the project has decided, not from what it guesses.

| Capability | How | Since | Code |
| :--- | :--- | :--- | :--- |
| Conversational onboarding | `/rapid-init` proposes the stack per component, the test command and the project documents, one decision at a time | 3.2 | — |
| Visible provenance | What the agent drafted stays a draft, and reaches the context marked as an assumption, until you confirm it | 3.2 | — |
| Options checked online before you decide | The agent checks the recommended stack and the alternative in their official sources and records it | 3.4 | — |
| A context budget that fits the run | Essential sources (spec, criteria, tasks, stack, security rules) always enter, plus 20% | 3.10 | — |
| A clean context window per story | The state lives in `.rapid-os/` and Git; the session that finished a run cannot start the next one | 3.10 | `RAPID1468` |

Details: [Project documents and their provenance](project-docs.md) and [What the agent knows about your project](../getting-started/first-context.md).

## Architecture and security drift

The rules the project chose are checked on every run.

| Capability | How | Since | Code |
| :--- | :--- | :--- | :--- |
| An architecture rule per stack | A modular monolith by default; `gate.architecture` reads the imports on every run | 3.2 | — |
| A security baseline | `security.md` follows OWASP ASVS 5.0.0, the OWASP Top 10, NIST SSDF and SLSA; MASVS 2.1.0 when there is a mobile app | 3.2, MASVS 3.3 | `RAPID1444` |
| Security workflows per language | One `rapid-security-<language>.yml` per component language; Rapid OS writes them, CI runs them | 3.2 | `RAPID1443` |
| Leaked keys | Warnings for a tracked `.env` and for an API key a client can read | 3.6 | `RAPID1458`, `RAPID1463` |
| Risky work in isolation | `hardening` runs in a worktree Rapid OS creates; `rapid finish --merge` merges after your yes | 3.2 | `RAPID1450` |
| Executable design rules | Layers, injected dependencies, patterns and named pytest cases checked at `rapid task done`, `gate.tests` and `rapid finish` | 3.16 | `RAPID1420` |
| Design rules protected in CI | `rapid arch ci` checks a change against a trusted copy of the rules; `rapid setup ci --design` adds the GitHub Actions workflow | 3.16 | `RAPID1420` |
| Project rules in several languages | `custom` and `layer` rules in Python, TypeScript, JavaScript and Java; Adapter and Decorator in FastAPI | 3.17 | `RAPID1420` |
| A proposal before enforcing | `rapid arch suggest` shows coverage and findings; the person activates the rules with `rapid setup set design-rules` | 3.17 | — |
| Enforcement levels | `rapid arch suggest --level` proposes `basic`, `standard` or `strict` rules; `/rapid-init` offers the levels; under `strict` a port can keep several operations | 3.18 | — |
| Unit of Work, CQRS and Value Object | FastAPI rules that check these patterns in the code; Unit of Work and CQRS also need a pytest case that uses a substitute | 3.18 | `RAPID1420` |

Details: [Reference architecture](architecture.md) and [Security baseline](security-baseline.md).

## Prototypes that never become products

Explore freely, keep what you learned, and graduate on purpose.

| Capability | How | Since | Code |
| :--- | :--- | :--- | :--- |
| A `prototype` archetype | A short onboarding, a layered monolith and a security floor that is never relaxed | 3.6 | — |
| Exploration sessions | `rapid explore start "<hypothesis>" --timebox 48h`; in `mvp` and `corporate` projects the code lives in its own worktree | 3.6, worktree 3.7 | `RAPID1460` |
| [Selective TDD](../tutorials/adaptive-tdd-lab.md) | `/rapid-explore` proposes a strategy. Warnings based on observed changes never block the session. | 3.14 | — |
| From exploration to a governed run | `rapid start <mode> --from-exploration <id>` hands the agent the hypothesis, the notes and the commits | 3.7 | `RAPID1466` |
| A demo and a graduation | `rapid prototype summary` writes `DEMO.md`; `rapid prototype graduate` (the person) moves it to `mvp` with a `GRADUATION.md` | 3.6 | `RAPID1461` |

Details: [Prototypes and hackathons](../guides/prototype.md).

## Shipping

Rapid OS generates and verifies deployment artifacts; it never deploys.

| Capability | How | Since | Code |
| :--- | :--- | :--- | :--- |
| A deploy mode | `/rapid-deploy` agrees the platform (AWS, Azure, GCP, Cloudflare and PaaS), the IaC and the CI/CD with you, then `rapid deploy scaffold` and `rapid deploy verify` | 3.2 | `RAPID1447` |
| Keyless CI | GitHub Actions, GitLab and Jenkins deploy to AWS, Azure and GCP with short-lived OIDC tokens | GitHub 3.2, GitLab and Jenkins 3.4 | `RAPID1445` |
| Mobile apps | Expo, Flutter, Android and iOS stacks; App Store and Google Play releases with EAS or fastlane, each upload behind an approval | 3.3 | `RAPID1451` |
| [Desktop applications](../guides/desktop.md) | Tauri, Electron and PySide6 with package checks on Windows, macOS and Linux. A person signs and publishes. | 3.14 | — |

Details: [Deploy mode](../guides/modes/deploy.md) and [Mobile apps](../guides/mobile.md).

## Teams with different agents and languages

| Capability | How | Since |
| :--- | :--- | :--- |
| Seven harnesses | Claude Code, Codex, Cursor, VS Code, Antigravity, OpenCode and Pi, each with its shortcuts and hooks | OpenCode and Pi 3.5 |
| One command for every editor's MCP | `rapid mcp --ide all` | 3.11 |
| Third-party extras, only if you accept them | The ponytail skill and the CodeGraph MCP (`rapid extras`), never installed by default | 3.2 |
| English or Spanish | `rapid config language es` for the CLI, the shortcuts and the deployment guides; generated files stay in English | 3.12 |

Details: [Shortcuts per harness](../guides/shortcuts.md), [Integrations](../integrations/index.md) and [Language](../cli.md#language).

## What Rapid OS does not do

Rapid OS does not invoke agents or LLMs, does not judge with an LLM, never makes commits on its own, never deploys and never approves human gates. The full list is in [Product Limits and Boundaries](product-boundaries.md).
