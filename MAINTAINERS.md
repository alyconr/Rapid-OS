# Rapid OS Maintainers

This file lists the people who currently maintain Rapid OS, the areas of the codebase they steward, and how new contributors can join the maintainer team.

Rapid OS is actively open to welcoming additional triagers and maintainers. See [GOVERNANCE.md](GOVERNANCE.md) for how project decisions are made.

## Current Maintainers

| Name | GitHub | Role | Focus Areas |
| :--- | :--- | :--- | :--- |
| Aly Contreras | [@alyconr](https://github.com/alyconr) | Lead Maintainer | Core & Plumbing, Porcelain & Orchestration, Harnesses, Documentation, Tests & Benchmarks, Community, Releases & Security |

## Maintenance Areas

Contributors can help maintain one area at a time. [CODEOWNERS](.github/CODEOWNERS) routes review requests to the current maintainer. When ownership changes, update the table and the matching paths together after confirming write access. The [governance process](GOVERNANCE.md) governs appointments and decisions.

- **Core & Plumbing** (`rapid_os/core/`, `rapid_os/domain/`, `rapid_os/adapters/`): specs, execution contracts, immutable evidence chains, `BehavioralEvaluator` rulesets, and replay compatibility.
- **Porcelain & Orchestration** (`rapid_os/orchestration/`, `rapid_os/cli/`): workflow loop (`start`/`next`/`check`/`task`/`approve`/`finish`), test strength, worktrees, and CLI ergonomics.
- **Harness Adapters, Hooks & Shortcuts** (`rapid_os/adapters/agents/`, `templates/shortcuts/`, `rapid_os/orchestration/hooks.py`, `pi-ui/`): official support for coding harnesses and hook/plugin enforcement.
- **Stacks, Security & Deploy Templates** (`templates/stacks/`, `templates/deploy/`, `templates/security/`): stack catalog verification, security workflows, and IaC/CI templates.
- **Documentation, Labs & Localization** (`docs/`, `website/`, `website/i18n/es/`, `examples/`): English and Spanish documentation parity, hands-on labs, and portal build health.
- **Tests and benchmarks** (`tests/`, `benchmarks/`) cover regression checks, reproducible pilot controls, candidate isolation and reporting limitations.
- **Community and releases** (`.github/`, `rfcs/`) cover issue triage, the [publication guide](.github/distribution/publishing.md), RFC review and release workflows.

## Responsibilities

Maintainers are expected to:

- Review pull requests constructively and check adherence to the [Rapid OS invariants](CONTRIBUTING.md#rapid-os-invariants).
- Ensure changes include tests, pass the full local suite (`python scripts/test.py --all`), and keep English and Spanish documentation in sync.
- Triage issues and engage with questions and ideas in [GitHub Discussions](https://github.com/alyconr/Rapid-OS/discussions).
- Participate in [RFC](rfcs/README.md) reviews for architectural or ruleset changes.
- Handle vulnerability reports privately per [SECURITY.md](SECURITY.md) and uphold [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## How to Become a Triager or Maintainer

There is no hidden requirement or employer restriction. The path is straightforward:

1. **Contribute consistently:** Submit well-tested PRs, review others' PRs, or help users in Issues and [GitHub Discussions](https://github.com/alyconr/Rapid-OS/discussions).
2. **Demonstrate care for invariants:** Show sound judgment around determinism, append-only replay, `dependencies = []`, and honest product boundaries.
3. **Nomination or self-nomination:** An existing maintainer may invite you, or you can express interest in a Discussion or reach out to a current maintainer.
4. **Onboarding:** Once current maintainers agree, a PR adds your name and focus areas to this file and grants the corresponding GitHub repository role.

## Emeritus Maintainers

Maintainers who have stepped back from active duties are listed here in recognition of their past contributions.

*(None yet.)*
