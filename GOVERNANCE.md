# Rapid OS Governance

This document explains how decisions are made on Rapid OS, how the project protects its core invariants, and how contributors become maintainers.

Rapid OS is an open-source project under the [MIT License](LICENSE). Participation in all project spaces is governed by the [Code of Conduct](CODE_OF_CONDUCT.md).

## Principles

1. **Product truth over promises.** Every documented guarantee must be verifiable in code, tests, or recorded evidence. Known limits are stated explicitly.
2. **Invariants come first.** Rapid OS exists to give humans verifiable control over AI-assisted engineering. Changes that weaken the [Rapid OS invariants](CONTRIBUTING.md#rapid-os-invariants) are not merged regardless of convenience.
3. **Open by default.** Design discussions, roadmap priorities, and architectural proposals happen publicly on GitHub (Issues, [Discussions](https://github.com/alyconr/Rapid-OS/discussions), Pull Requests, and [RFCs](rfcs/README.md)). Only security vulnerabilities are handled privately per [SECURITY.md](SECURITY.md).
4. **Lightweight process.** Process exists to prevent accidental breakage of contracts, digests, and historical replay—not to slow down bug fixes or documentation improvements.

## Project Roles

- **Community members:** Anyone using Rapid OS, asking or answering questions in [GitHub Discussions](https://github.com/alyconr/Rapid-OS/discussions), reporting reproducible bugs, or commenting on RFCs.
- **Contributors:** Community members who submit pull requests (code, tests, documentation in EN/ES, labs, or templates).
- **Triagers:** Trusted contributors who help reproduce issues, apply labels, guide questions in Discussions, and perform initial PR reviews.
- **Maintainers:** Contributors with merge rights who steward code quality, uphold Rapid OS invariants, review RFCs, and help cut releases. Current maintainers are listed in [MAINTAINERS.md](MAINTAINERS.md).
- **Lead Maintainer:** Currently the project founder (`@alyconr`), who acts as final tie-breaker while the maintainer group is small. As additional maintainers join, day-to-day governance operates by lazy consensus across all maintainers.

## How Decisions Are Made

### Routine changes (no RFC required)

Bug fixes, tests, documentation updates, stack catalog updates, small CLI improvements, and internal refactorings that do not change ledger schemas, contracts, or invariants are decided directly on a Pull Request:

- Any maintainer may review and approve.
- All automated checks and [CONTRIBUTING.md](CONTRIBUTING.md) requirements must pass.

### High-impact changes (RFC required)

Changes that affect the long-term architecture or guarantees of Rapid OS require a lightweight [RFC](rfcs/README.md) before implementation is merged:

- Adding a new behavioral evaluation ruleset (`ruleset_version`) or changing evaluation semantics.
- Changing append-only ledger formats or digest calculations under `.rapid-os/`.
- Adding a new engineering mode or changing an existing mode's contract rules.
- Adding official support for a new coding harness (shortcuts, hooks, or ancestry detection).
- Introducing a new third-party extra or proposing any runtime dependency.
- Modifying, clarifying, or adding to the [Rapid OS invariants](CONTRIBUTING.md#rapid-os-invariants) or [Product Limits and Boundaries](docs/concepts/product-boundaries.md).

### Consensus and tie-breaking

1. **Lazy consensus:** Once an RFC has been open for public comment for at least **7 calendar days**, it is accepted if at least one maintainer approves and there are no unresolved blocking objections from other maintainers.
2. **Resolution:** Maintainers work to resolve objections by refining the proposal, documenting limits, or recording alternatives considered.
3. **Tie-breaker:** If consensus cannot be reached, the Lead Maintainer makes the final decision and documents the rationale publicly on the RFC or PR.

## Growing the Maintainer Team

Rapid OS is explicitly open to new maintainers and triagers. Maintainership is earned through sustained, high-quality participation—not organizational affiliation.

- **Becoming a Maintainer or Triager:** See the concrete criteria and areas of ownership in [MAINTAINERS.md](MAINTAINERS.md). Any existing maintainer can nominate a contributor, and contributors are welcome to express interest directly. Adding a new maintainer requires agreement from current maintainers and a PR updating [MAINTAINERS.md](MAINTAINERS.md).
- **Stepping down:** Maintainers may step down at any time and move to the **Emeritus Maintainers** list with full credit preserved.
- **Inactivity:** If a maintainer has been inactive across repositories, reviews, and Discussions for 6 months, current maintainers may reach out and—if unreachable or preferring a break—move them to Emeritus status. Emeritus maintainers may request to return at any time.

## Security and Code of Conduct

- Security reports are handled privately by maintainers according to [SECURITY.md](SECURITY.md).
- Code of Conduct enforcement is handled confidentially by community leaders per [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## Amending This Document

Changes to `GOVERNANCE.md` follow the RFC process (or a pull request open for at least 7 calendar days of public review) and require approval by the maintainers.
