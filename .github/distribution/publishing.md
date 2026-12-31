# Publication checklist

Use the [draft index](README.md) as a queue. Publishing the preparation files, modifying GitHub settings, merging a PR and opening each wave of issues require separate approval from the repository owner.

## Before publication

- [ ] Confirm the approved changes and the target repository `alyconr/Rapid-OS`. Follow [CONTRIBUTING.md](../../CONTRIBUTING.md) and the [PR checklist](../PULL_REQUEST_TEMPLATE.md). Verify the approved files are available on `main` before linking to them.
- [ ] Check [labels](labels.md) and [Projects](project.md) against the live repository. Get approval for the exact changes before creating missing labels, linking or changing a board, or making it public. Never infer that a project is absent from a permissions error.
- [ ] Review every draft in the authorized wave. Search [issues](https://github.com/alyconr/Rapid-OS/issues) and [pull requests](https://github.com/alyconr/Rapid-OS/pulls) by title and topic across open and closed items. Reuse matching work, record its URL and skip duplicates. Resolve ambiguous overlaps before publishing.

## Publish one approved wave

1. Open the two parent proposals first. For each new issue, use the Markdown heading as the title without `# `. Apply the suggested labels through GitHub and paste the body below the label line. Preserve `[Proposal]`. Keep local draft IDs out of published titles.
2. Record the resulting URLs. Create or reuse the four child issues, replacing the parent text with a link to the real parent. Connect each as a GitHub sub-issue and link the two children in the parent's proposed tasks. Use actual issue numbers only after publication.
3. Add the six items to the [project](project.md). Verify labels, links, areas, wave, status and the two children under each parent. Record the URLs in the release or PR follow-up. If interrupted, reconcile existing URLs before resuming.

## Decide when to continue

| Checkpoint | Action |
| --- | --- |
| Wave 1 | Publish E1 and E2 plus their four tasks after explicit approval. |
| Review after two to three weeks | Count available, claimed and completed tasks. Review contributor questions, first blockers, time to first verification and any [pilot observations](../../benchmarks/booking-idempotency/README.md). Record missing data and revise unclear tasks. |
| Wave 2 | Present the review and request separate approval for E3 and E4 plus their four tasks. The elapsed time alone never triggers publication. |

For each proposal, summarize the evidence and limitations and record a reasoned decision to proceed, revise or defer. Follow [governance](../../GOVERNANCE.md) and the [RFC process](../../rfcs/README.md) for high-impact changes. Allow at least seven calendar days for public RFC review and obtain the required maintainer decision before implementation.

For a publication mistake, stop the wave and report the affected URLs. With approval, correct links or close a duplicate with a pointer to the canonical item. Preserve the discussion history.
