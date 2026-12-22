---
title: "Comprehend: understand and explain code"
sidebar_label: Comprehend (/rapid-comprehend)
description: Install /rapid-comprehend in your agent, choose what to review, practice an interview, draw diagrams and save offline study materials.
---

# Comprehend: understand and explain code

`/rapid-comprehend` is the twelfth Rapid OS shortcut. It helps you understand code you did not write until you can explain it at work or in an interview. It asks how you would build each part, compares your design with the real code and draws diagrams. It works on a Rapid OS run, a commit, a file, an exploration or a whole repository, including one that does not use Rapid OS.

It only reads. It never approves a gate, runs checks, adds evidence or grades you. It writes a file only when you ask for one.

## Install

Comprehend arrived in Rapid OS 3.15.0. Check with `rapid --version`. The shortcut is installed with the other shortcuts, so refresh them after upgrading.

```bash
rapid shortcuts install                                          # the agents of this project
rapid shortcuts install --harness pi --only rapid-comprehend     # only this shortcut, for one agent
rapid shortcuts install --global --harness claude                # for your user, in every repository
rapid shortcuts list                                             # what is installed where
```

`--global` is not available for VS Code. To study a repository that does not use Rapid OS, install the shortcuts with `--global` and open your agent in that repository. Then reload your agent so it picks up the new shortcut.

| Agent | How to invoke it | After installing |
| :--- | :--- | :--- |
| Claude Code | `/rapid-comprehend` | |
| Codex CLI and IDE extension | `$rapid-comprehend`, or pick it from `/skills` | In Codex CLI, `/` does not list skills. |
| Cursor | `/rapid-comprehend` in the Agent chat | Cursor 2.4 or later. |
| VS Code (Copilot) | `/rapid-comprehend` in the chat | Project installation only. |
| Antigravity | `/rapid-comprehend` | |
| OpenCode | `/rapid-comprehend` | |
| Pi | `/rapid-comprehend` | Trust the project with `/trust`, then run `/reload`. See [Pi](../integrations/pi.md). |

The folders each agent reads are in the [shortcuts guide](./shortcuts.md#2-harnesses-which-folder-is-generated-and-how-it-is-invoked).

## Start a review

Can you explain what happens when two people request the same time slot? Use `/rapid-comprehend` to work through that decision, compare your prediction with the implementation and find the test that would catch a regression.

Choose **one** request in the agent chat. Replace the example path or ID with one from your checkout.

| Goal | Request |
| --- | --- |
| Review the current or most recent work | `/rapid-comprehend` |
| Study one file in an existing repository | `/rapid-comprehend booking.py` |
| Study a folder | `/rapid-comprehend src/billing` |
| Rehearse a junior Python interview on a commit | `/rapid-comprehend interview commit 0713357 Python junior` |
| Revisit a prototype and its own journal | `/rapid-comprehend exploration E001` |

In a governed run, pause at `await_human_approval` or review after closure. If a check, implementation or finish step is pending, the agent tells you to return to the run first. You can also study a repository without initializing Rapid OS. The agent uses available files, local Git history and design records.

## What you can ask for

| Part of the request | Accepted values | What happens |
| :--- | :--- | :--- |
| Target | Nothing, a path, `commit <id>`, a run id, `exploration <id>`, or the whole repository | Without a target the agent uses the active or last run. When the latest activity is an exploration and there is no active run, it uses that exploration's journal and prototype. An explicit target always wins. |
| Mode | Nothing, or `interview` (`entrevista` also works) | Without a mode you get guided learning. In interview mode you get one question per turn and all feedback at the end. |
| Level and language | Free text, for example `Python junior` | Adapts the vocabulary and the difficulty of the questions. |
| Diagram | Ask for it in your own words | Architecture (`flowchart`), sequence (`sequenceDiagram`), entities (`erDiagram`), states (`stateDiagram-v2`) or before and after. A terminal shows a text sketch. |
| Files | "an HTML page", "a Markdown study guide", with a path | Written only on request, never in `.rapid-os/`. The HTML page goes to the system temporary directory by default. |

## Choose how to learn

**Guided review.** Pick a numbered design decision from the map. Predict the behavior before seeing the implementation. Try a counterexample, then compare your proposal with the cited lines. Ask which reasons were recorded in the spec, commit or journal and which the agent inferred. Finish by applying the idea to a different problem.

**Interview.** Answer one question at a time. Explain which parts you wrote, reviewed or verified yourself. The interviewer saves feedback, diagrams and corrected answers for the end. Follow-ups keep their original numbers so you can distinguish an initial mistake from a later correction.

Both end the same way: you explain the change in 60 seconds, then the agent gives a spoken version of 110 to 140 words. It marks each concept as solved independently, with help, through self-correction, needing practice or not yet tested.

## Trace a failure with a sequence diagram

After your attempt, or during the final interview review, try this prompt in the [booking lab](../tutorials/pi-lab.md).

> Draw a Mermaid sequence diagram for Ana booking 10:00 and Luis requesting the same slot with spaces around it. Show who receives the error, whether storage changes and which test supports each conclusion. Mark any inferred step.

A sequence diagram (`sequenceDiagram`) follows the calls and replies in time order. For a different question, ask for a dependency map (`flowchart`), entity relationships (`erDiagram`), state transitions (`stateDiagram-v2`) or a before-and-after comparison. Each diagram should identify its source files. In a terminal, expect a text sketch with arrows.

## Save or resume

- Ask for a **Markdown study guide** and name an output path. It can include Mermaid source, a one-minute explanation, mistakes, exercises and review questions.
- Ask for an **offline HTML page** to compare the proposal and implementation. By default it goes into the system temporary directory. The page uses embedded styles and needs no scripts, CDN or network access.
- After a provider interruption in Pi, stay on the same conversation branch and type `continue`. Recovery requires the updated hook and the original request in context. After `/new`, repeat the mode and target.

Exports require an explicit request. Review them for project details before sharing.

## Repositories without Rapid OS

Install the shortcut for your user with `rapid shortcuts install --global --harness <id>` and open your agent in the repository. The agent starts with a map of entry points and dependencies, and you choose an area. It looks for reasons in the Git history, ADRs, comments, changelog and tests. A shallow clone has little history, so more reasons are marked as inferred. It never fetches, installs dependencies or runs the repository's code, tests or scripts.

## In the Pi dashboard

With the [Pi dashboard](../integrations/pi.md#reviewing-with-comprehend) installed, **Actions** prepares `/rapid-comprehend` or `/rapid-comprehend interview` when a review is possible, for example before approval or after closing an exploration. Check the draft before sending it. `Comprehend · 2/4` in Overview means the assistant reported two completed blocks. That count reflects the assistant's report: for verified results, consult the run's tests and evidence.

## Common problems

| What you see | What to do |
| :--- | :--- |
| `/rapid-comprehend` does not appear | Run `rapid shortcuts install` again with a Rapid OS 3.15.0 or later on PATH, then reload the agent. In Pi, check that the project is trusted. |
| Nothing happens when typing `/` in Codex CLI | Type `$rapid-comprehend`. |
| The agent says the run has pending work | A check, an implementation or `rapid finish` is pending. Continue the run with `/rapid-next`, then review at approval or after closure. |
| The agent reviews the wrong change | Name the target explicitly: a path, `commit <id>` or `exploration <id>`. |
| `RAPID1321` | The same shortcut is installed for your user and in the project. Keep one copy. Both work. |
| An interview lost its place after a model change | In Pi, type `continue` on the same branch. After `/new`, repeat the mode and target. |
