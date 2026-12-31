# Examples Catalog — RAPID OS Hands-on Labs

This directory contains reproducible, self-contained example projects for the RAPID OS v3 hands-on labs.

## Structure

The classic Python labs provide a `starter/` project, a `solution/` for comparison and a `README.md` with validation commands. Copy the starter into a separate repository before working on it. See the [tutorial index](../docs/tutorials/index.md) for the full learning path.

## Lab catalog

For an end-to-end check in Pi, use the [two-terminal walkthrough](../docs/tutorials/pi-lab.md) or the [example instructions in Spanish](pi-lab/README.md). Choose a booking feature or a pricing bugfix.

1. [`first-governed-project/`](first-governed-project/README.md) — Task Tracker CLI (Tutorial: [first-governed-project.md](../docs/tutorials/first-governed-project.md)).
2. [`feature-lab/`](feature-lab/README.md) — In-memory booking system with availability control (Tutorial: [feature-lab.md](../docs/tutorials/feature-lab.md)).
3. [`bugfix-lab/`](bugfix-lab/README.md) — Fix for the discount calculation in invoicing (Tutorial: [bugfix-lab.md](../docs/tutorials/bugfix-lab.md)).
4. [`refactor-lab/`](refactor-lab/README.md) — Decoupling the commission calculation (Tutorial: [refactor-lab.md](../docs/tutorials/refactor-lab.md)).
5. [`hardening-lab/`](hardening-lab/README.md) — Hardening and strict input validation (Tutorial: [hardening-lab.md](../docs/tutorials/hardening-lab.md)).
6. [`research-lab/`](research-lab/README.md) — Comparative spike: JSON vs SQLite (Tutorial: [research-lab.md](../docs/tutorials/research-lab.md)).

### Labs that show the pains Rapid OS solves

7. [`catch-the-agent-lab/`](catch-the-agent-lab/README.md) — Coupon codes; a hollow test and a weakened test to plant on purpose (Tutorial: [catch-the-agent-lab.md](../docs/tutorials/catch-the-agent-lab.md)).
8. [`existing-project-lab/`](existing-project-lab/README.md) — Warehouse inventory with an open issue and no Rapid OS files (Tutorial: [existing-project-lab.md](../docs/tutorials/existing-project-lab.md)).
9. [`prototype-lab/`](prototype-lab/README.md) — FAQ answers without a model, explored as a prototype (Tutorial: [prototype-lab.md](../docs/tutorials/prototype-lab.md)).
10. [`deploy-lab/`](deploy-lab/README.md) — A standard-library HTTP service to prepare for Cloud Run (Tutorial: [deploy-lab.md](../docs/tutorials/deploy-lab.md)).

## Other ways to practice

- [Selective TDD](../docs/tutorials/adaptive-tdd-lab.md) starts with a prototype you create yourself.
- [Desktop applications](desktop/README.md) includes PySide6, Electron and Tauri projects with their own toolchains and lockfiles. See the [desktop lab](../docs/tutorials/desktop-lab.md) for prerequisites.
- The [booking benchmark](../benchmarks/booking-idempotency/README.md) compares three workflows in isolated copies of the same task. Keep the reviewer's files outside the agent workspace.

The classic Python exercises use the standard library. Check each guide for additional tools needed to run the harness or build a native application.
