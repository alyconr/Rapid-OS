# Label catalog

Compare the [live labels](https://github.com/alyconr/Rapid-OS/labels) with this catalog before requesting changes. Preserve existing labels and their colors. Create only missing entries after approval. If a name already has a different meaning, resolve the conflict with a maintainer first.

| Proposed name | Color | GitHub description |
| --- | --- | --- |
| `epic` | `#5319E7` | Parent issue grouping related deliverables |
| `proposal` | `#8250DF` | Under evaluation, with no release commitment |
| `rfc` | `#B60205` | Formal design review under the RFC process |
| `benchmark` | `#006B75` | Reproducible measurements, controls or pilot feedback |
| `area: complexity` | `#1D76DB` | Complexity of changed code and reviewer signals |
| `area: traceability` | `#1D76DB` | Requirements and evidence across revisions |
| `area: mutation` | `#1D76DB` | Mutation examples and interpretation of optional reports |
| `area: verification` | `#1D76DB` | Trusted inputs, evidence freshness and independent checks |

## Applying labels

- Give each parent `epic`, `proposal`, `enhancement` and its area. Give each child the same area and one invitation label. Use `documentation` when the deliverable is written guidance or a diagram.
- Use `good first issue` for the small, self-contained tasks E1-1, E2-1 and E3-1. Use `help wanted` for E1-2, E2-2, E3-2, E4-1 and E4-2, which need more review context.
- Use `benchmark` for pilot work and add `bug` for a reproducible product failure. Route general feedback to Discussions and security reports to the [private channel](../../SECURITY.md).
- Reserve `rfc` for the [formal issue template](../ISSUE_TEMPLATE/rfc.yml) or a formal RFC PR. Discovery alone confers no RFC status. Keep progress and priority in the [project](project.md).
