# Rapid OS RFC Process

Requests for Comments (RFCs) provide a lightweight, transparent way for anyone in the community to propose and review significant changes to Rapid OS before writing large amounts of code.

## When an RFC Is Needed

Open an RFC before implementing changes that:

- Add a new behavioral evaluation ruleset (`ruleset_version`) or alter evaluation rules.
- Change schemas, file layouts, or digest calculations under `.rapid-os/`.
- Add a new engineering mode or change contract requirements of an existing mode.
- Add official support for a new coding harness (adapter, shortcuts, hooks/plugins, or process ancestry detection).
- Propose a new third-party extra or any external dependency.
- Modify or add exceptions to the [Rapid OS invariants](../CONTRIBUTING.md#rapid-os-invariants) or [Product Limits and Boundaries](../docs/concepts/product-boundaries.md).

## When an RFC Is NOT Needed

Use a regular issue or pull request instead for:

- Bug fixes and regression tests.
- Documentation updates, translations (EN/ES), and hands-on labs.
- Stack catalog updates or pinned action/version bumps.
- Internal refactorings that preserve CLI behavior, digests, and tests.
- Small CLI flags or ergonomic improvements that fit existing contracts.

When unsure, start a short thread in [GitHub Discussions](https://github.com/alyconr/Rapid-OS/discussions) first.

## Lifecycle

1. **Discuss (optional):** Share the problem and rough idea in [GitHub Discussions](https://github.com/alyconr/Rapid-OS/discussions) to get early feedback.
2. **Draft:** Either:
   - Open an [RFC issue](https://github.com/alyconr/Rapid-OS/issues/new?template=rfc.yml) for early design review, **or**
   - Open a pull request adding `rfcs/NNNN-short-title.md` copied from [`0000-template.md`](0000-template.md) (use `0000` until a number is assigned during review).
3. **Review (at least 7 calendar days):** Community members and maintainers review the proposal against real user pains, alternatives, backward compatibility / semantic replay, and [Rapid OS invariants](../CONTRIBUTING.md#rapid-os-invariants).
4. **Decision:** Following [GOVERNANCE.md](../GOVERNANCE.md):
   - **Accepted:** Status changes to `Accepted`, the RFC PR is merged into `rfcs/`, and implementation PRs link back to it.
   - **Rejected:** Closed with a clear written explanation of why (e.g., conflicts with invariants or non-goals).
   - **Withdrawn:** Closed by the author if they decide not to pursue it.

## RFC Index

| RFC | Title | Status | Link |
| :--- | :--- | :--- | :--- |
| `0000` | RFC Template | Template | [`0000-template.md`](0000-template.md) |
