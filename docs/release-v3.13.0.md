# Rapid OS v3.13.0 release notes

**Release Version**: `3.13.0`
**Release date:** December 12, 2026

**Python:** 3.10 and later

Rapid OS v3.13.0 hardens test strength before human approval natively through **Ruleset 7 (`rule.gate.test_strength.v3`)**—closing static and dynamic test bypasses without adding external binary dependencies—ships four new pain-driven adoption labs plus a restructured documentation portal (EN/ES), and establishes community governance, a public roadmap, a lightweight RFC process, and GitHub Discussions.

The governance core still uses only the Python standard library. Optional integrations can use Node.js and `npx`, and may require network access depending on the selected feature.

## Upgrading from 3.12.x

- Reinstall with the official installer from tag `v3.13.0` (or upgrade via `pip`) and confirm `rapid --version` prints `Rapid OS 3.13.0`.
- Runs created before 3.13.0 keep their recorded `ruleset_version` (1–6) and continue to validate and replay identically; no migration under `.rapid-os/` is required.
- New `feature`, `bugfix`, and `hardening` runs record `ruleset_version: 7`: commented-out assertions, unconditional early returns, tautologies, assertionless `fails_to_load` files, and hollow per-case criteria block with `RAPID1467`. Runs touching 2 to 8 production files also show non-blocking `[!]` warnings for uncovered files in `rapid check`, `rapid next`, and `rapid approve`.

## Included changes

- **Hardened test strength (`ruleset_version: 7`, `rule.gate.test_strength.v3`):**
  - Comment-safe static scanning (`#`, `//`, `/* ... */`, preserving string literals, Rust `#[test]`/`#[ignore]`, and Swift `#expect`/`#require`) and dead-code truncation after an unconditional top-level `return`.
  - Blocking rules (`RAPID1467`) for tautological assertions (`tautology_assertions`) and assertionless `fails_to_load` test files (`no_assertions_on_load`), while rulesets 5 and 6 keep their exact replay behavior.
  - Per-case test failure parsing (`pytest`, `unittest`, `vitest`, `jest`, `go test -v`, `cargo test`) and per-case AC attribution distinguishing hollow tests from regression-guard assertions (`baseline_passed`).
  - Selective per-file production revert flagging uncovered changed production files with `[!]` (`uncovered_files`) in `rapid check`, `rapid next`, and `rapid approve`.
  - `business_rules` displayed alongside acceptance criteria in both `rapid next` (text and `action.business_rules` in `--json`) and `rapid approve` (EN and ES).
  - External git diff isolation (`--no-ext-diff` injected on `git diff` calls in `rapid_os/orchestration/git.py`).
- **Positioning, conceptual architecture, and four new adoption labs (EN and ES):**
  - New conceptual pages (`What Rapid OS 3.13 does`, `How Rapid OS works`, `The trust model`), reorganized portal navigation, rewritten README and adoption path, and 7-harness comparison.
  - Four new stdlib-only Python labs under `examples/`: `catch-the-agent-lab`, `existing-project-lab`, `prototype-lab`, and `deploy-lab`.
- **Community distribution and governance:**
  - Added `GOVERNANCE.md`, `MAINTAINERS.md`, `ROADMAP.md`, and the lightweight RFC process (`rfcs/README.md`, `rfcs/0000-template.md`, `.github/ISSUE_TEMPLATE/rfc.yml`).
  - Enabled GitHub Discussions on `alyconr/Rapid-OS` and refreshed issue templates for all 7 harnesses and all engineering modes.
