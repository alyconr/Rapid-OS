---
title: Use Cases
description: Practical scenarios where Rapid OS provides context, governance, and evidence.
---

# Use Cases

Rapid OS is useful when the goal is not only to "generate code," but to show **what was requested, under which constraints the work ran, and what evidence exists for the result**.

## 1. Implement a feature with controlled context

A team needs to add a feature without letting the agent improvise architecture or business rules, or report "done" with tests that prove nothing.

With shortcuts, use `/rapid-feature <goal>`; the agent drafts the spec, creates the run, runs tests verified for test strength (`RAPID1467`), and stops at human gates. See the [Feature lab](../tutorials/feature-lab.md) and the [Catch the Agent lab](../tutorials/catch-the-agent-lab.md).

Advanced workflow (v3 commands):

```bash
rapid scan --write
rapid spec create --title "New feature" --mode feature --status ready
rapid context --spec new-feature --harness codex --manifest
rapid run create --spec new-feature --harness codex
```

Rapid OS pins a spec, compiles context with provenance, and creates an execution contract before the harness changes code.

## 2. Adopt in an existing repository or refactor a legacy system

With shortcuts, run `rapid scan` (read-only), then `/rapid-init` so onboarding leaves business code untouched. Use `/rapid-bugfix <description>` to require a test that reproduces the bug on the old code, or `/rapid-refactor <scope>` to block the run if the passing test baseline decreases. See the [Existing Project lab](../tutorials/existing-project-lab.md) and [An existing project](../getting-started/existing-project.md).

In a legacy system, `rapid init` and `rapid scan` help distinguish:

- signals detected in the repository;
- rules confirmed by the team;
- standards the agent must follow;
- the explicit scope of the refactor.

This reduces the chance that the agent copies outdated patterns just because they exist in the current code.

## 3. High-risk changes

Use `/rapid-hardening <area>` for work in an isolated worktree (`rapid start --worktree`), `/rapid-bugfix <description>` to fix a defect, or `/rapid-research <question>` for investigation without mandatory tests.

A schema migration, authentication, infrastructure, or security change can raise risk to `high` or `critical`. Rapid OS may require an isolated workspace, a baseline, manual review, tests, security review, migration review, and final verification. The run cannot bypass the contract's preconditions.

## 4. Mixed-agent teams

A team can mix **Claude Code, Codex, Cursor, VS Code, Antigravity, OpenCode, and Pi** on the same repository and share one workflow, one language setting (`rapid config language`), and one set of standards:

- Run `rapid shortcuts install --harness <id> --hooks` (or `rapid init --shortcuts --hooks`) to generate the same `/rapid-*` shortcuts and hooks for each harness; see [Shortcuts by harness](./shortcuts.md#if-you-combine-harnesses) and [The trust model](../concepts/trust-model.md).
- Run `rapid mcp --ide all` to configure MCP servers for every chosen agent that supports them.
- Use the `corporate` archetype and `rapid signing setup` so each approver signs human gates with their SSH key against `.rapid-os/allowed_signers`; see [Signed approvals](./signed-approvals.md) and the [Adoption path](../getting-started/next-steps.md).

Rapid OS models built-in profiles for `claude`, `codex`, `cursor`, `vscode`, `antigravity`, `opencode`, `pi`, and custom harnesses. This lets you answer: **Does this harness declare support for every capability required by this run?** The resolution can be `compatible`, `incompatible`, or `unresolved`.

## 5. Prototypes and hackathons that graduate to MVP

When you need speed to validate an idea without losing track of what worked and what did not, start with the `prototype` archetype:

- Explore with `/rapid-explore "<hypothesis>" --timebox 2h` and record decisions, learnings, dead ends, and debt with `rapid note` (into `JOURNAL.md`).
- Generate `DEMO.md` from the facts with `rapid prototype summary`.
- When the idea is worth keeping, graduate from your own terminal with `rapid prototype graduate` (`GRADUATION.md`) and switch to governed runs.

See the [From Prototype to MVP lab](../tutorials/prototype-lab.md) and [Prototypes and hackathons](./prototype.md).

## 6. Prepare a deployment without letting the agent deploy

When a service works locally and needs a container image, IaC, environments, and a rollback plan, `/rapid-deploy` guides the preparation without ever touching your cloud or running `terraform apply`:

- `rapid deploy recommend` ranks platforms for your stack and archetype (`prototype`, `mvp`, or `corporate`).
- `rapid deploy scaffold` generates the `Dockerfile`, pipeline, or Terraform files with explicit markers.
- `rapid deploy verify` checks that no placeholders remain, actions are pinned by SHA, CI uses no long-lived keys, and production requires manual approval.

Deploying stays with your pipeline after merge, or with you. See the [Prepare a Deployment lab](../tutorials/deploy-lab.md) and [Deploy mode](./modes/deploy.md).

## 7. Mobile apps

Teams building mobile apps with React Native (Expo), Flutter, Android (Kotlin), or iOS (Swift) get a mobile stack catalog, a security baseline based on OWASP MASVS, and store release preparation (`Fastfile`, release checklists, and verification) without Rapid OS uploading builds for you. See [Mobile apps](./mobile.md).

## 8. Evidence for CI or review processes

This is the advanced-mode path: CI uses v3 commands, not shortcuts. See [CI/CD integration](./ci-cd-integration.md).

After an external tool runs tests or reviews, its results can be recorded as evidence:

```bash
rapid evidence add --run checkout-r1-run-001 --input test-evidence.json
rapid evidence verify --run checkout-r1-run-001
rapid eval run --run checkout-r1-run-001 --require-pass
```

Rapid OS validates bindings, sequence, digests, sizes, and semantic rules before returning a verdict.

## 9. Reusable context engineering

Legacy workflows remain useful for generating agent rules, maintaining project standards, preparing MCP for editors, installing skills, recording visual references, generating deployment guides, and creating structured prompts.

## When Rapid OS is not needed

Rapid OS may be excessive for very small exploratory tasks that need no traceability, policy, or evidence. It provides the most value when an organization needs **consistency, control, repeatability, and auditing**.
