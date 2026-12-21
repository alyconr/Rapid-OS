---
title: Review code with Comprehend
description: Practice explaining a change, trace a failure with a sequence diagram and rehearse an interview using local code.
---

# Review code with Comprehend

Can you explain what happens when two people request the same time slot? Use `/rapid-comprehend` in your coding agent to work through that decision, compare your prediction with the implementation and find the test that would catch a regression.

## Start a review

Refresh the [shortcuts](./shortcuts.md) for your agent using a build that includes `rapid-comprehend`. For example, in the project terminal for Pi, run `rapid shortcuts install --harness pi`. In a trusted Pi project run `/reload`. You can use the shortcut without the [Pi dashboard](../integrations/pi.md).

Choose **one** request in the agent chat. Replace the example path or ID with one from your checkout.

| Goal | Request |
| --- | --- |
| Review the current or most recent work | `/rapid-comprehend` |
| Study one file in an existing repository | `/rapid-comprehend booking.py` |
| Rehearse a junior Python interview on a commit | `/rapid-comprehend interview commit 0713357 Python junior` |
| Revisit a prototype and its own journal | `/rapid-comprehend exploration E001` |

In a governed run, pause at `await_human_approval` or review after closure. If a check, implementation or finish step is pending, return to the run first. The review cannot approve a gate, run checks or add evidence. You can also study a repository without initializing Rapid OS. The agent uses available files, local Git history and design records.

## Choose how to learn

**Guided review.** Pick a numbered design decision from the map. Predict the behavior before seeing the implementation. Try a counterexample, then compare your proposal with the cited lines. Ask which reasons were recorded in the spec, commit or journal and which the agent inferred. Finish by applying the idea to a different problem.

**Interview.** Answer one question at a time. Explain which parts you wrote, reviewed or verified yourself. The interviewer saves feedback, diagrams and corrected answers for the end. Follow-ups keep their original numbers so you can distinguish an initial mistake from a later correction.

## Trace a failure with a sequence diagram

After your attempt, or during the final interview review, try this prompt in the [booking lab](../tutorials/pi-lab.md).

> Draw a Mermaid sequence diagram for Ana booking 10:00 and Luis requesting the same slot with spaces around it. Show who receives the error, whether storage changes and which test supports each conclusion. Mark any inferred step.

A sequence diagram (`sequenceDiagram`) follows the calls and replies in time order. For a different question, ask for a dependency map (`flowchart`), entity relationships (`erDiagram`), state transitions (`stateDiagram-v2`) or a before-and-after comparison. Each diagram should identify its source files. In a terminal, expect a text sketch with arrows.

## Save or resume

- Ask for a **Markdown study guide** and name an output path. It can include Mermaid source, a one-minute explanation, mistakes, exercises and review questions.
- Ask for an **offline HTML page** to compare the proposal and implementation. By default it goes into the system temporary directory. The page uses embedded styles and needs no scripts, CDN or network access.
- After a provider interruption in Pi, stay on the same conversation branch and type `continue`. Recovery requires the updated hook and the original request in context. After `/new`, repeat the mode and target.

Exports require an explicit request. Review them for project details before sharing. A progress count in Pi reflects the assistant's report. For verified results, consult the run's tests and evidence.
