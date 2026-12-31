# Rapid OS — Distribution Readiness

This is a proposed GitHub Project for [Rapid OS](https://github.com/alyconr/Rapid-OS). Before creating anything, check [linked projects](https://github.com/alyconr/Rapid-OS/projects) and the owner's existing boards with authorized access. If access is incomplete, resolve it before creating a duplicate. Reuse a suitable project with owner approval or create one under `alyconr` and link the repository. Confirm public visibility separately and keep private data off the board.

## Fields and columns

Group the board by the single-select **Status** field. Move cards manually during triage.

| Status | Entry condition | Next action |
| --- | --- | --- |
| Discovery | A proposal needs examples or a decision. | Identify missing evidence and link the tasks. |
| Ready | The deliverable and checks are clear and work is available. | A contributor comments with a plan. |
| In Progress | A contributor has started the agreed work. | Submit a PR or a reviewable artifact. |
| In Review | The deliverable or proposal decision is ready for review. | Record feedback or accept the work. |
| Blocked | A dependency or decision prevents progress. | Record the blocker and who can clear it, then return to the previous status. |
| Done | The task is accepted or a maintainer records a decision on a proposal. | Link the evidence and close with the reason. |

Use GitHub's **Parent issue** and **Sub-issues progress** fields for relationships. Add these single-select fields.

| Field | Options | How to assign |
| --- | --- | --- |
| Area | Complexity, Traceability, Mutation, Verification, Benchmark | Match the area label or the pilot. |
| Wave | 1, 2, Pilot | Use the [draft index](README.md) or Pilot for adoption feedback. |
| Priority | P1, P2, P3 | P1 blocks participation or valid measurement. P2 is normal work. P3 is optional follow-up. |

## Saved views

| View | Layout | Selection |
| --- | --- | --- |
| Community Board | Board by Status | Published tasks in waves 1 and 2. Hide parents. Show area and assignee. |
| Roadmap & Proposals | Table grouped by Wave | Filter by `epic`. Show sub-issue progress, status and priority. Link evidence and the written decision in each parent. |
| Benchmark & Adoption | Table grouped by Status | Filter by `benchmark`. Show priority and assignee. Link only anonymized reports. |

Start published parents in Discovery and their reviewed tasks in Ready, with P2 by default. A completed pair of tasks still requires a written decision on its parent. Leave unpublished drafts in the repository until their wave is authorized. Keep auto-add and automatic closure out of this rollout.
