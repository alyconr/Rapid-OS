# Distribution readiness

These are drafts for community review. The four proposals ask for examples and measurements before a maintainer decides whether to proceed, revise or defer. None has a target release. See the [roadmap](../../ROADMAP.md#proposals-for-community-review) for the questions behind them.

To contribute, look for the title in [open issues](https://github.com/alyconr/Rapid-OS/issues). Comment there before starting. If a draft has no issue, bring a concrete example to [Discussions](https://github.com/alyconr/Rapid-OS/discussions). Read [Your first contribution](../../CONTRIBUTING.md#your-first-contribution) for setup and checks.

| Wave | Proposal | First task | Second task |
| --- | --- | --- | --- |
| 1 | [E1 · Measure complexity on changed code](issues/E1.md) | [E1-1 · Add a Python complexity example](issues/E1-1.md) | [E1-2 · Document a false positive for complexity scoring](issues/E1-2.md) |
| 1 | [E2 · Trace requirements across revisions](issues/E2.md) | [E2-1 · Model a requirement reordered between two specs](issues/E2-1.md) | [E2-2 · Illustrate a test rename and a missing link](issues/E2-2.md) |
| 2 | [E3 · Evaluate optional mutation reports](issues/E3.md) | [E3-1 · Build a boundary mutation exercise](issues/E3-1.md) | [E3-2 · Specify mutation report edge cases](issues/E3-2.md) |
| 2 | [E4 · Define independent verification beyond design CI](issues/E4.md) | [E4-1 · Document the two-checkout design check](issues/E4-1.md) | [E4-2 · Draft an evidence freshness review matrix](issues/E4-2.md) |

## For maintainers

Use the [label catalog](labels.md), [project design](project.md) and [publication checklist](publishing.md) together. The identifiers in this table are local references. Each draft starts with its proposed title and suggested labels, followed by the issue body. Keeping these files here creates no GitHub issues or settings.

Keep the [booking pilot](../../benchmarks/booking-idempotency/README.md) separate from feature proposals. Its controls check the exercise. They cannot establish how well a particular agent or workflow performs.
