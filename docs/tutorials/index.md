---
title: Rapid OS Hands-on Labs
description: Practice Rapid OS engineering modes with Python projects, selective TDD and native desktop apps.
---

# Rapid OS Hands-on Labs

Most labs use a small Python project without dependencies. The desktop lab needs its native tools. For labs with starter projects, follow these steps:

1. **Prepare the example:** copy the `starter` folder and make a commit.
2. Run **`/rapid-init`** in your agent and accept its proposals.
3. Ask for the work with a shortcut (`/rapid-<mode>`); the agent does it.
4. Run **`rapid approve`** in your terminal when prompted, then use `/rapid-next` to close the run.

You do not need to learn any other commands. If you do not have shortcuts yet, install them once with `rapid shortcuts install --global --harness claude` (replace `claude` with your agent). See the [shortcuts guide](../guides/shortcuts.md).

Not sure where to start? The [adoption path](../getting-started/next-steps.md) orders these labs for a first day, a first week on your own repository and a team rollout.

## Learn the modes

**Using Pi?** [Verify a change in two terminals](./pi-lab.md). The lab sets up its own project. Choose bookings or pricing, then inspect the evidence and review the change with Comprehend.

One lab per engineering mode. Start with Feature.

| Lab | Shortcut | What you will practice |
|---|---|---|
| [1. Feature](feature-lab.md) | `/rapid-feature` | Add a feature with acceptance criteria and tests. Start here. |
| [2. Bugfix](bugfix-lab.md) | `/rapid-bugfix` | Reproduce a bug with a failing test before fixing it. |
| [3. Refactor](refactor-lab.md) | `/rapid-refactor` | Change structure without reducing the passing test count. |
| [4. Hardening](hardening-lab.md) | `/rapid-hardening` | Improve security in an isolated repository copy with human review. |
| [5. Research](research-lab.md) | `/rapid-research` | Run a spike comparing options and record the findings. |

## See the pains it solves

Four labs built around a pain. Each one has checkpoints: the exact output and `RAPID` codes you should see.

| Lab | Shortcuts | The pain it shows |
|---|---|---|
| [Catch the Agent](catch-the-agent-lab.md) | `/rapid-feature` | An agent says "done" with hollow or weakened tests, or approves itself. You play that agent and watch each shortcut refused. |
| [Existing Project](existing-project-lab.md) | `/rapid-init`, `/rapid-bugfix` | Adopting a tool in a real repository without touching its code, and fixing a reported bug with a test that reproduces it. |
| [From Prototype to MVP](prototype-lab.md) | `/rapid-explore` | Prototypes that leave no record and ship with unwritten debt. Explore, keep a journal, write the demo, graduate. |
| [Selective TDD](adaptive-tdd-lab.md) | `/rapid-explore` | Observe tests during exploration. |
| [Desktop applications](desktop-lab.md) | `/rapid-init`, `/rapid-feature` | Open a window, test a rule and prepare a native package. |
| [Prepare a Deployment](deploy-lab.md) | `/rapid-deploy` | An agent that deploys with your keys, or writes a pipeline with long-lived secrets. The plan is agreed and the files verified; nothing is deployed. |

The official installer places the [examples](https://github.com/alyconr/Rapid-OS/tree/v3.15.0/examples) in `~/.rapid-os/examples/`. The original labs include `starter/` and `solution/`. Selective TDD uses a prototype and the desktop lab has three runnable apps in `examples/desktop/`. Upgrade to `v3.15.0` for all the examples.

## What Rapid OS does and what your agent does

- **Your agent** edits code, runs tests, and drafts the spec.
- **Rapid OS** sets the run rules (tasks, gates, required tests), records evidence of what ran, and returns a verdict. It never approves for you: you approve human gates in your terminal.

## Advanced mode

The labs do not use the v3 commands. To do the work manually (for CI, auditing, or to understand what Rapid OS records at each step), follow the [manual walkthrough](first-governed-project.md), in the **Reference and Advanced Mode** section.

If anything fails, see [Troubleshooting the labs](../troubleshooting/tutorials.md).
