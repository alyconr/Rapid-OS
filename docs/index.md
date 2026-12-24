---
id: index
slug: /
title: Rapid OS
description: Your agent says "done". Rapid OS checks it. Evidence it runs itself and your approval, before any AI-written change counts as finished.
---

import Link from '@docusaurus/Link';

# Rapid OS

<div className="hero--rapid">

## Your agent says "done". Rapid OS checks it.

Rapid OS works next to the coding agent you already use: Claude Code, Codex, Cursor, VS Code, Antigravity, OpenCode or Pi. The agent still writes the code. Rapid OS gives it the project's decisions as context, runs the tests itself, records what happened, and asks a person before the work counts as finished.

It is a local CLI with no mandatory dependencies beyond Python. It never invokes an LLM, never commits on its own and never deploys.

</div>

## What it solves

<div className="rapid-grid">
  <div className="rapid-card">
    <h3>"Done" without proof</h3>
    <p>Rapid OS runs the test command itself, and each new test must fail without the change. Weakened tests block the run (<code>RAPID1467</code>).</p>
  </div>
  <div className="rapid-card">
    <h3>The agent approves itself</h3>
    <p>Human gates are approved only in your terminal (<code>RAPID1310</code>), with hooks in seven harnesses and approvals signed with your SSH key.</p>
  </div>
  <div className="rapid-card">
    <h3>Records that can be rewritten</h3>
    <p>Each evidence record is chained to the one before it (<code>RAPID1452</code>), and a signed approval stops matching if the evidence changes.</p>
  </div>
  <div className="rapid-card">
    <h3>Context amnesia</h3>
    <p>The stack, rules and documents you confirm reach the agent with their provenance, in a budget per run, and each story starts in a clean session.</p>
  </div>
  <div className="rapid-card">
    <h3>Scope and architecture drift</h3>
    <p>Each mode has its rules: a bugfix reproduces the bug first, a refactor keeps the tests, and <code>gate.architecture</code> checks the imports.</p>
  </div>
  <div className="rapid-card">
    <h3>Prototypes and deploys</h3>
    <p>Explore with a hypothesis and a journal, graduate on purpose, and get deployment artifacts that are verified but never deployed for you.</p>
  </div>
</div>

Every problem, explained with what you see when Rapid OS acts: [Why Rapid OS](./concepts/why-rapid-os.md). Every capability, with the release it arrived in: [What Rapid OS 3.18 does](./concepts/capabilities.md). The picture of who does what, and why a verdict can be trusted: [How Rapid OS works](./concepts/how-it-works.md) and [The trust model](./concepts/trust-model.md).

## Get started in 3 steps

You don't need to learn commands: you work with **shortcuts** (`/rapid-…`) inside your coding agent, and in your terminal you only install and approve.

**1. Install Rapid OS** ([Installation](./installation/index.md)). At the end, the installer asks which agents to install the shortcuts for: type yours (for example `claude`). If you skipped it, run this once:

```bash
rapid shortcuts install --global --harness claude
```

**2. Describe your project in the agent.** It proposes the stack, the test command, and the documents; you decide:

```text
/rapid-init a Python API to validate usernames
```

**3. Ask for the work:**

```text
/rapid-feature add CSV export to the monthly report
```

When it finishes, the agent stops and gives you the command to approve in **your** terminal (for example `rapid approve gate.final-verification`). Then type `/rapid-next` to close out.

| You want to… | Type in your agent |
| :--- | :--- |
| Set up the project | `/rapid-init <description>` |
| A new feature | `/rapid-feature <goal>` |
| Fix a bug | `/rapid-bugfix <what fails>` |
| Refactor without breaking tests | `/rapid-refactor <scope>` |
| Harden security | `/rapid-hardening <area>` |
| Research an option | `/rapid-research <question>` |
| Explore a prototype idea | `/rapid-explore <hypothesis>` |
| Prepare a deployment | `/rapid-deploy <platform or environment>` |
| See where things stand or continue | `/rapid-status` · `/rapid-next` |
| Understand the code and be able to explain it | `/rapid-comprehend` |

In Codex they are typed with `$` (`$rapid-init`). In VS Code, and if you prefer to version the shortcuts with the repository, install them in the project with `rapid init --shortcuts`. Per-agent details are in the [shortcuts guide](./guides/shortcuts.md).

## Choose your path

[Follow a run in Pi](./tutorials/pi-lab.md) or [explain a change with Comprehend](./guides/comprehend.md). Check [upgrade and compatibility](./installation/upgrade.md) before trying the new commands.

<div className="rapid-grid">
  <div className="rapid-card">
    <h3>I use an agent on my own</h3>
    <p>Try the governed loop on a small example in about 15 minutes.</p>
    <p><Link to="/tutorials/feature-lab">Feature lab →</Link></p>
  </div>
  <div className="rapid-card">
    <h3>I don't trust my agent's "done"</h3>
    <p>Play a lazy agent on purpose: hollow tests, weakened tests, self-approval. See each one refused.</p>
    <p><Link to="/tutorials/catch-the-agent-lab">Catch the Agent lab →</Link></p>
  </div>
  <div className="rapid-card">
    <h3>I have an existing repository</h3>
    <p>Set up Rapid OS without touching your business code, then run your first governed change.</p>
    <p><Link to="/tutorials/existing-project-lab">Existing Project lab →</Link></p>
  </div>
  <div className="rapid-card">
    <h3>I lead a team</h3>
    <p>Hooks for every agent, signed approvals, CI and the <code>corporate</code> archetype.</p>
    <p><Link to="/getting-started/next-steps">Adoption path →</Link></p>
  </div>
  <div className="rapid-card">
    <h3>I'm prototyping</h3>
    <p>A short onboarding, a hypothesis, a journal and a demo, then graduation to <code>mvp</code>.</p>
    <p><Link to="/tutorials/prototype-lab">From Prototype to MVP lab →</Link></p>
  </div>
  <div className="rapid-card">
    <h3>I need to deploy</h3>
    <p>Platform, IaC and CI/CD agreed with you, generated and verified. You or the pipeline deploy.</p>
    <p><Link to="/tutorials/deploy-lab">Prepare a Deployment lab →</Link></p>
  </div>
</div>

## New in 3.18

Choose how strict the [design rules](./concepts/architecture.md) are: `rapid arch suggest --level basic|standard|strict` proposes them, and you activate them in your terminal. FastAPI projects can now verify Unit of Work, CQRS and Value Object, besides Adapter and Decorator. Rules check Python, TypeScript, JavaScript and Java code.

Read the [3.18.0 release notes](./release-v3.18.0.md). You can also try the [Pi dashboard](./integrations/pi.md) and [Comprehend](./guides/comprehend.md).

## Advanced mode

Underneath the shortcuts, the v3 commands (`rapid scan`, `rapid spec`, `rapid run`, `rapid evidence`, `rapid eval`…) remain available for CI, debugging, and auditing. Rapid OS **does not autonomously run an LLM**, does not approve human gates, only creates a worktree with `rapid start --worktree`, runs the configured `test_command`, the argv of `rapid check` or the selected pytest cases in `rapid arch ci` (the plumbing runs nothing), and does not use an LLM as a judge. See the [v3 governance loop](./governance-loop.md), the [manual walkthrough](./tutorials/first-governed-project.md) and the [CLI reference](./cli.md).
