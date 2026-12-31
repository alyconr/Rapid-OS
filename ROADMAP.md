# Rapid OS Roadmap

This roadmap shares the current direction of Rapid OS so users and contributors know what is being worked on, what is planned next, and what is intentionally out of scope.

Items are organized by horizon rather than fixed dates. Priorities evolve based on real usage, community feedback in [GitHub Discussions](https://github.com/alyconr/Rapid-OS/discussions), and accepted [RFCs](rfcs/README.md).

## Where Rapid OS Is Today

Rapid OS provides deterministic, standard-library-only governance for AI coding harnesses:

- **7 supported harnesses** (`Claude Code`, `Codex`, `Cursor`, `VS Code`, `Antigravity`, `OpenCode`, `Pi`) with shortcuts and hooks/plugins.
- **6 engineering modes** (`feature`, `bugfix`, `refactor`, `hardening`, `research`, `deploy`) plus the `prototype` archetype and exploration sessions (`rapid explore`, `rapid note`, `rapid prototype graduate`).
- **Verifiable evidence & approvals:** chained append-only evidence (`RAPID1452`), SSH-signed human approvals (`RAPID1453`–`RAPID1455`), and terminal-only human gates (`RAPID1310`).
- **Hardened test strength (Ruleset 7):** baseline falsification, per-case AC attribution, static bypass hardening (comments, early returns, tautologies, assertionless `fails_to_load`), and selective per-file revert `[!]` warnings—implemented natively with Python stdlib + Git.
- **Bilingual CLI & documentation portal:** English and Spanish (`rapid config language es`), with [hands-on labs](docs/tutorials/index.md).

See [CHANGELOG.md](CHANGELOG.md) for detailed release history and `[Unreleased]` work on `main`.

## Distribution pilot

Try the [booking pilot](benchmarks/booking-idempotency/README.md) in a disposable repository. Report the first step that blocked you, the harness and version, whether hooks were enabled, time to first verification and any manual corrections. Remove credentials and private project details. Use [bug reports](https://github.com/alyconr/Rapid-OS/issues/new?template=bug_report.yml) for reproducible failures and [Discussions](https://github.com/alyconr/Rapid-OS/discussions) for feedback. Report security concerns [privately](SECURITY.md).

The pilot will compare the same task with an agent alone, a written specification, and Rapid OS. Independent acceptance tests will score all three. Results are pending.

## Next Priorities

### 1. More Coding Harnesses
- Expand official harness adapters, shortcuts, and pre-tool/stop hooks beyond the current 7 harnesses as additional AI coding tools stabilize their skill and hook interfaces.
- Keep per-harness enforcement guarantees documented honestly in [The trust model](docs/concepts/trust-model.md) and verified by golden and hook tests.
- Make adding a new harness adapter predictable through a documented [RFC](rfcs/README.md) checklist.

### 2. CI and Monorepo Improvements
- Improve ergonomics for multi-package and monorepo repositories: scoped workspaces, multi-component `test_command` execution, and clearer per-package reporting in `rapid check`, `rapid arch check`, and `rapid status`.
- Strengthen CI/CD integration recipes (`rapid eval run --require-pass`, `rapid validate --strict`, evidence chain and signature checks in pull requests).
- Reduce friction for teams running Rapid OS checks across mixed-language monorepos in GitHub Actions, GitLab CI, and Jenkins.

### 3. New Behavioral Evaluation Rules
- Evolve `BehavioralEvaluator` through explicit, versioned rulesets (`ruleset_version: 8+`) while strictly preserving immutable semantic replay for all older rulesets (`1`–`7`).
- Broaden per-case test-failure parsing and static assertion analysis across more languages and test runners.
- Explore additional deterministic, stdlib-only pre-approval signals that catch real verification gaps without adding external binary dependencies or false-positive noise.

## Exploring (Community Input Welcome)

These ideas are open for exploration and would benefit from real-world use cases in [GitHub Discussions](https://github.com/alyconr/Rapid-OS/discussions) or an [RFC](rfcs/README.md):

- Community-contributed stack definitions, architecture rules, and deployment profiles backed by verifiable upstream sources.
- Team-scale governance workflows: reusable policy templates, multi-approver sign-off patterns, and audit export formats.
- Additional language localizations for the CLI and shortcuts beyond English and Spanish.

### Proposals for community review

These proposals have no assigned release. Start with the [draft examples and review questions](.github/distribution/README.md). Follow the [RFC process](rfcs/README.md) before changing contracts, evaluation rules, dependencies or persisted data.

| Proposal | First question to answer |
| --- | --- |
| [Engineering simplicity](.github/distribution/issues/E1.md) | Which increases in complexity deserve a review warning on changed code? |
| [Requirements traceability](.github/distribution/issues/E2.md) | How can a requirement retain its identity across revisions and renamed files? |
| [Mutation testing](.github/distribution/issues/E3.md) | Can optional reports reveal missed boundaries within a predictable time budget? |
| [Independent verification](.github/distribution/issues/E4.md) | Which claims beyond design checks can CI reproduce from a trusted base? |

## Non-Goals

To keep Rapid OS trustworthy, simple to audit, and dependency-free, the following are **explicitly out of scope** (see [Product Limits and Boundaries](docs/concepts/product-boundaries.md)):

- **No LLM runner or LLM-as-a-judge:** Rapid OS will not invoke model APIs, orchestrate autonomous background agents, or replace deterministic rules with probabilistic model judgments.
- **Zero runtime dependencies:** `pyproject.toml` stays `dependencies = []` (Python standard library + Git). Core governance will not require external binaries or cloud services.
- **No automatic human approval:** Rapid OS will never auto-approve, auto-waive, or auto-reject human gates, nor delegate approval to an agent or hook.
- **No silent commits or automatic deployments:** Rapid OS generates and verifies deployment artifacts; it never deploys infrastructure or commits silently on the person's behalf.
- **Not an OS sandbox:** Rapid OS complements—and does not replace—OS containers, permissions, or code review.

## How to Influence the Roadmap

- **Share a use case or idea:** Start a thread in [GitHub Discussions](https://github.com/alyconr/Rapid-OS/discussions).
- **Request a focused enhancement:** Open a [Feature Request](https://github.com/alyconr/Rapid-OS/issues/new?template=feature_request.yml).
- **Propose a major change:** Follow the lightweight [RFC Process](rfcs/README.md).
