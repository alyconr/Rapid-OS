---
title: Adoption path
description: What to do after your first job with Rapid OS. A first day alone with the labs, a first week on your own repository, a team rollout, and special tracks for prototypes and deployments. Each step says what you should see.
---

# Adoption path

You already know the essentials: `/rapid-init` once per project, `/rapid-<mode>` for each job and `rapid approve` when the agent asks you to. This page orders what comes next. Each step says what you should see when it worked.

## Day 1: alone, about 30 minutes

| Step | Do | You should see |
| :--- | :--- | :--- |
| 1 | [Install Rapid OS](../installation/index.md) and its shortcuts for your agent | `rapid doctor` with no errors; `/rapid-init` in your agent |
| 2 | [Feature lab](../tutorials/feature-lab.md) | A run that stops for your approval and ends with a `pass` verdict |
| 3 | [Catch the Agent lab](../tutorials/catch-the-agent-lab.md) | A hollow test and a weakened test blocked with `RAPID1467`; the agent's own approval refused with `RAPID1310` |

After Day 1 you know the loop, and you know that an agent's "done" is checked, not taken on trust.

## Week 1: your own repository

| Step | Do | You should see |
| :--- | :--- | :--- |
| 4 | [Existing Project lab](../tutorials/existing-project-lab.md), then the same steps on your repository ([guide](existing-project.md)) | `rapid scan` reads without writing; after `/rapid-init` only Rapid OS files change |
| 5 | A real bug with `/rapid-bugfix` ([lab](../tutorials/bugfix-lab.md)) | The fix task closes only when a test fails on the old code and passes now |
| 6 | A real change with `/rapid-feature` or `/rapid-refactor` ([lab](../tutorials/refactor-lab.md)) | The test strength block (`[ok]` per criterion) before you approve |
| 7 | Read [When the agent stops](when-the-agent-stops.md) | You know how to approve, reject, waive and abort |

Choose the mode by the job:

| If you are going to… | Use | What Rapid OS requires |
| :--- | :--- | :--- |
| Build something new | `/rapid-feature` | Tests that fail without the change, and your final approval |
| Fix a bug | `/rapid-bugfix` | The root cause, and a test that reproduces the bug before the fix |
| Reorganize code without changing what it does | `/rapid-refactor` | The tests that were passing do not regress |
| Improve security | `/rapid-hardening` | An isolated copy and a human review |
| Investigate or compare options | `/rapid-research` | Findings recorded; no tests required |
| Prepare a deployment | `/rapid-deploy` | An agreed plan and verified artifacts; it never deploys |

Each mode has its guide in [Engineering modes](../guides/modes/index.md).

## Team rollout

| Step | Do | Why |
| :--- | :--- | :--- |
| 8 | Choose the `corporate` archetype for governed products (`/rapid-init`, or `rapid setup set archetype corporate`) | Approvals must be signed: `rapid approve` refuses until you run `rapid signing setup` (`RAPID1453`) |
| 9 | Version the shortcuts with the repository: `rapid init --shortcuts` at the project root | Everyone uses the same workflow, whatever their agent |
| 10 | Install the hooks of each agent the team uses: `rapid shortcuts install --harness claude --hooks` (one per agent) | The agent is stopped before it runs a command reserved for a person. What each agent enforces is in [the trust model](../concepts/trust-model.md) |
| 11 | Each approver runs `rapid signing setup` once and commits their line of `.rapid-os/allowed_signers` | Approvals are signed with SSH keys, and `rapid finish` checks them: [Signed approvals](../guides/signed-approvals.md) |
| 12 | `rapid setup ci`, then [CI/CD integration](../guides/ci-cd-integration.md) | The security workflows run on every change, and CI checks the runs without an agent |
| 13 | Each person picks the language of the messages and shortcuts: `rapid config language es` (or `en`) | Spanish and English speakers share one project |
| 14 | Optional: `rapid mcp --ide all` | It writes the MCP server configuration for every agent of the project that takes one ([CLI reference](../cli.md)) |

After updating Rapid OS, repeat the command you used to install the shortcuts to refresh the ones that changed.

## Special tracks

- **Hackathons and proofs of concept:** the [From Prototype to MVP lab](../tutorials/prototype-lab.md), then the [prototypes guide](../guides/prototype.md). You should see a journal of decisions and dead ends, a `DEMO.md`, and a project that only you can graduate.
- **Shipping:** the [Prepare a Deployment lab](../tutorials/deploy-lab.md), then [Deploy mode](../guides/modes/deploy.md). You should see a verified `Dockerfile` and pipeline, an approval before production, and nothing deployed by Rapid OS.
- **Mobile apps:** [Mobile](../guides/mobile.md) covers the stacks, the MASVS baseline and the store releases.

## If something fails

Rapid OS messages carry a `RAPIDxxxx` code. Look it up in the [diagnostics catalog](../troubleshooting/diagnostics.md); the most common cases with shortcuts are in [common problems](../troubleshooting/tutorials.md).

---

## Advanced mode

You do not need it to work with shortcuts. If you want to understand what Rapid OS records at each step (contracts, evidence, evaluation), this is the full cycle with the v3 commands.

<details>
<summary>See the governance cycle under the hood</summary>

## The full 8-phase cycle

1. `rapid scan`: what the repository contains.
2. `rapid spec`: the contract of the work.
3. `rapid context`: the context the agent receives.
4. `rapid policy` and `rapid run`: the rules and the run.
5. `rapid harness resolve`: whether the agent can do what the run needs.
6. The agent works, outside Rapid OS.
7. `rapid evidence add`: what ran, recorded.
8. `rapid eval run` and `rapid validate`: the verdict.

---

## The advanced governance stages

### 1. Execution policies (`rapid policy`)
Sets the team's corporate and risk rules in `.rapid-os/policy.json`: which risk levels (`low`, `medium`, `high`, `critical`) require isolated workspaces and which quality gates are indispensable.

### 2. Contracts and Run lifecycle (`rapid run`)
Create a run with `rapid run create --spec <spec-id> --harness <harness-id>`. This generates an immutable `ExecutionContract` and opens the state ledger (`RunState`) to monitor task progress (`T001`...) and gate disposition (`gate.tests`...).

### 3. Capability resolution (`rapid harness`)
Use `rapid harness resolve` to check whether the selected agent's profile declares support for the operations the contract requires. If the contract requires modifying files and the harness does not declare `repository.write`, the process flags the incompatibility before starting.

### 4. Physical evidence ingestion (`rapid evidence`)
When the agent's work ends, collect the execution results (command logs, test reports, Git diffs) with `rapid evidence add`. The files are copied to `.rapid-os/evidence/<run-id>/artifacts/` with their size and immutable SHA-256 hash. The plumbing alone never satisfies a test gate or a human gate: only the daily commands do.

### 5. Deterministic behavioral evaluations (`rapid eval`)
Run `rapid eval run --run <run-id>`. The evaluation engine analyzes the collected evidence and issues a verdict (`PASS`, `PASS_WITH_WAIVERS`, `UNVERIFIED` or `FAIL`), so that no task counts as complete without proof.

---

## Recommended resources

- **[How Rapid OS works](../concepts/how-it-works.md):** the layers, a run step by step and the trust chain.
- **[Detailed v3 governance loop](../governance-loop.md):** state transitions, cross hashes and logical rules.
- **[Harness capabilities and permissions](../guides/permissions-capabilities.md):** canonical catalog of capabilities and AI tool profiles.
- **[File structure and boundaries](../guides/project-layout.md):** which directories Rapid OS creates and which are immutable.
- **[Full CLI reference](../cli.md):** all the commands, arguments, options and exit codes of the `rapid` executable.

</details>
