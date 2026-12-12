# RFC NNNN: Short Descriptive Title

- **Status:** Draft | Review | Accepted | Rejected | Withdrawn
- **Author(s):** `@github-handle`
- **Created:** YYYY-MM-DD
- **Discussion / Issue:** `#<number>` (optional)

## Summary

One short paragraph explaining what is being proposed and what user or team problem it solves.

## Motivation and Problem

- What concrete pain or gap exists today?
- Why cannot existing commands, modes, or rules solve it cleanly?
- Include reproducible examples or observed failure modes where applicable.

## Proposed Design

Describe the exact behavior, CLI interface (commands, flags, JSON fields, exit codes, `RAPIDxxxx` diagnostics), data schemas, or ruleset changes.

Keep the design concrete enough that someone else could implement and test it without guessing.

## Rapid OS Invariants and Trust Model Impact

Explain how this proposal upholds every invariant in [`CONTRIBUTING.md`](../CONTRIBUTING.md#rapid-os-invariants):

- [ ] **No fabricated evidence:** Does not let unverified or manual claims satisfy machine gates.
- [ ] **Human approval stays human:** Does not auto-approve, auto-waive, or bypass `rapid approve`.
- [ ] **Zero runtime dependencies:** Uses Python standard library + Git only (`dependencies = []`).
- [ ] **Deterministic & offline evaluation:** Does not introduce LLM-as-a-judge or non-deterministic verdicts.
- [ ] **Explicit limits:** Clearly states what this feature does *not* protect or guarantee.

## Backward Compatibility and Replay Impact

- Does this introduce a new `ruleset_version` or schema field?
- Confirm that existing runs, evidence chains, digests, and stored evaluation reports from older versions continue to validate and replay identically.
- Describe any migration path needed for existing repositories.

## Alternatives Considered

What other approaches (including external tools or doing nothing) were evaluated, and why is this design preferred?

## Rollout, Tests, and Documentation Plan

- **Tests:** Unit, golden, and end-to-end tests to add (and whether any belong in `SLOW_MODULES`).
- **Documentation (EN & ES):** Which pages in `docs/` and `website/i18n/es/docusaurus-plugin-content-docs/current/` will be updated.
- **Localization:** User-facing CLI strings to add to `rapid_os/i18n/es.py`.

## Unresolved Questions

List open questions to resolve during the 7-day review window before acceptance.
