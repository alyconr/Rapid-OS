---
title: Prototypes and hackathons
description: The prototype archetype for proofs of concept, weekend prototypes and hackathons. It brings a short onboarding, a layered monolith, a security floor that is never relaxed, and a CI that blocks only on secrets.
---

# Prototypes and hackathons

The `prototype` archetype is for work whose goal is to learn: a proof of concept, a weekend prototype, a hackathon. It asks for less, lets you discover the implementation as you go, and keeps a floor of security that is never relaxed.

Choose it during the onboarding (`/rapid-init`) or with:

```bash
rapid setup set archetype prototype
```

## What changes compared with `mvp`

| | `prototype` | `mvp` |
|---|---|---|
| Onboarding documents | Only the brief, written as the hypothesis. The others are skipped. | Brief, business rules, data model, architecture and deployment |
| Test command | Optional (`none` is fine) | Asked for |
| Architecture | Layered monolith: the layers of the stack once, no modules | Modular monolith: modules by business capability |
| Architecture check | `rapid arch check` warns | `gate.architecture` blocks a run |
| Security | The baseline as practice, plus a floor that is never relaxed | OWASP ASVS 5.0.0 L1 |
| CI | Blocks on secrets (gitleaks); the dependency audit only warns | Secrets, static analysis and dependencies |
| Deploy profile | `prototype` (demo platforms, no production) | `mvp` |

## The short onboarding

With `prototype`, `rapid setup set archetype prototype` marks every document except the brief as skipped. You can write any of them later with `rapid setup doc <id> --reopen`. The brief becomes the hypothesis:
- what you want to prove;
- how you will know it worked;
- what is out of scope.

The test command is still proposed from the stack; answer `none` if you do not want tests yet.

## The layered monolith

A prototype starts with the layers of its stack once, at the root of the code, without modules. For example:
- FastAPI: `app/api`, `app/application`, `app/domain`, `app/infrastructure`;
- React: `src/ui`, `src/state`, `src/data-access`, `src/model`.

`architecture.json` carries `"layout": "layered"`, and `architecture.md` describes the layers in the stack's own names. `rapid arch check` still checks two things:
- the direction between layers, for example the domain does not import infrastructure;
- that the pure layer (domain, or model in a client) imports no framework.

There are no modules to cross. In a prototype the check only warns.

Six stacks keep their modular rule, because their modules cannot be read as layers:
- Django (an app per module);
- Rails (packwerk);
- .NET (a project per layer and module);
- the Swift app (a target per feature);
- the functions of Supabase and Firebase.

## Exploring

A prototype has no runs: `rapid start` is refused with `RAPID1461`. Ask the agent `/rapid-explore` with what you want to prove:

```text
/rapid-explore Can we answer support emails with the docs as the only source? --timebox 48h
```

The agent opens a session with `rapid explore start "<hypothesis>" --timebox 48h --testing off`, builds in small steps and records each step in the journal. `rapid next` and `rapid explore status` show:
- the time left;
- the files whose content changed since the last note (or since the session started);
- a new violation of the layers;
- an API key in the client.

None of them blocks. With hooks installed, the stop hook reminds the agent once per turn to note what it changed. When the timebox ends nothing stops: the agent proposes to close or to extend (`rapid explore extend 4h`), and `rapid doctor` mentions it (`RAPID1464`). The session ends with an answer:

```bash
rapid explore end --outcome validated --conclusion "It works for 80% of the emails; the rest need a person"
```

The outcome is `validated`, `refuted` or `open`, and it goes to the journal as a `learning` note. One session is active at a time; start another for the next hypothesis.

### Exploring in an `mvp` or `corporate` project

You do not need a separate project to try an idea. In an `mvp` or `corporate` project, `/rapid-explore` works the same, with one difference: the exploration's code is not governed, so it never goes in your checkout.

- `rapid explore start` creates a worktree next to the checkout, `../<repo>-explore-E001`, on branch `rapid/explore-E001`. The agent writes and commits there; your checkout does not change.
- The notes go to the same journal, with the commit and the files of the worktree.
- While the session is active, no run starts (`RAPID1460`).
- When it ends, the worktree and its branch stay as a reference. The code enters the product through a normal run (`/rapid-feature`), with its tests and your approval, as is usual with a spike.
- Ask for that run from the exploration (`/rapid-feature from E001`): the agent runs `rapid start feature --from-exploration E001` and writes the spec from the hypothesis, the conclusion and the notes, without repeating the dead ends. The run starts from your checkout, not from the exploration's branch, and the journal records that it comes from `E001`.
- In a `corporate` project, read `JOURNAL.md` and seal it first (`rapid note seal`, see [the journal](#the-journal)): a run does not start from an exploration whose notes nobody vouched for (`RAPID1466`).
- When you no longer need it, remove the worktree in your terminal with `rapid explore clean E001`. The branch stays unless you add `--delete-branch`.

## The journal

A prototype leaves a conclusion, not only code. While it builds, the agent records each step with `rapid note`, in one sentence:

```bash
rapid note decision "SQLite instead of Postgres: one file, enough for the demo"
rapid note learning "The provider's API answers in 2 s; we need a cache"
rapid note dead-end "WebSockets through the free plan's proxy: connections drop"
rapid note debt "No input validation in /upload"
rapid note question "Will the provider's free tier hold 50 users?"
```

Each note keeps the time, the commit, who wrote it and the files changed since the previous note. `JOURNAL.md`, at the project root, gathers them by kind; commit it with the code. The notes are chained: one changed, removed or inserted by hand is reported by `rapid doctor` and `rapid validate` with `RAPID1459`. `rapid note list` shows them, and `rapid note` works in `mvp` and `corporate` too.

To vouch for what the journal says, seal it in your own terminal once you have read it:

```bash
rapid note seal
```

The seal is your SSH signature (the key of [signed approvals](./signed-approvals.md)) over the last note, and the chain makes it cover every note before it. It goes to `.rapid-os/journal/seals.jsonl`; commit it with the journal. A note changed after the seal, or a key swapped in `allowed_signers`, breaks it: `rapid doctor` and `rapid validate` report `RAPID1465`. The agent cannot seal (`RAPID1310`).

## The security floor

`security.md` of a prototype does not verify an ASVS level. It keeps the baseline as good practice, and starts with a floor that is mandatory:
- **No secrets in the repository.** Keys go in `.env`, ignored by git, or in the platform's secret store. The CI runs gitleaks on every change. `rapid doctor` warns with `RAPID1458` when git tracks an `.env` file or would not ignore one.
- **No API keys in the client.** No key for AI models, payments or the cloud goes in frontend or mobile code, or in a public variable (`NEXT_PUBLIC_*`, `VITE_*`, `EXPO_PUBLIC_*`, `NUXT_PUBLIC_*`, `PUBLIC_*`, `REACT_APP_*`). `rapid doctor` warns with `RAPID1463`, in every archetype. The keys that are public by design are left out: Supabase's publishable or anon key, Firebase's web config, Stripe's publishable key.
- **Fake data only.** No real personal or customer data, and no copies of production databases.
- **No production.** The deploy profile is `prototype`: demo platforms, never production accounts, databases or stores.
- **Pinned dependencies.** Keep a committed lockfile. The CI audits it and reports known vulnerabilities without failing.

## Moving on

### The demo

`rapid prototype summary` writes `DEMO.md`, which tells:
- the hypothesis and its outcome;
- the commits and files of the prototype;
- every kind of note;
- the next steps.

It is built from the facts alone, so you can run it again at any time. Ask the agent to polish its wording for a demo or a pitch.

### Graduating to `mvp`

When the prototype becomes a product, run this in your own terminal (the agent cannot):

```bash
rapid prototype graduate
```

After your `s`:
- The project becomes an `mvp`: governed runs with tests and your approval.
- The architecture stays a layered monolith, and from now on `gate.architecture` checks it in every run.
- `coding-rules.md` and `security.md` are regenerated, with copies in `.rapid-os/backups/`.
- The documents the prototype skipped are asked for again: `/rapid-init` drafts them from `JOURNAL.md` and `GRADUATION.md`, and you confirm them.
- `GRADUATION.md` lists:
  - the open layer violations;
  - the debt and the questions;
  - what an mvp still needs (a test command, `rapid setup ci --regenerate`);
  - the decisions of the prototype.

The journal stays. When signing is set up on your machine, graduating also seals it with your key.

Once the prototype had an exploration session, graduating is the only way out of `prototype`: `rapid setup set archetype mvp` is refused with `RAPID1461`. Before any session you can still correct the archetype chosen in the onboarding. The other way, turning an `mvp` or `corporate` project into a prototype drops the human approvals, so only you can do it, in your own terminal.

### From layers to modules

As the product grows, group the code by business capability. In your terminal:

```bash
rapid setup set architecture-style modular
```

It rewrites `architecture.json` and `architecture.md` with the modular rule of the stack, keeping `.bak` copies. Then a `/rapid-refactor` run moves the code; its `gate.architecture` checks the new rule. Staying layered is also valid: `rapid doctor` only mentions it (`RAPID1462`).

## Selective TDD

The direct CLI defaults to `off`. `adaptive` asks for `tdd` or `off` in an interactive terminal. Scripts and `--json` require a final choice when using the option. `/rapid-explore` proposes a strategy and waits for confirmation unless given a final choice. `action.observed_test_files` lists observed files and `action.testing_warnings` carries advisory warnings.

For rules or calculations, begin with a test that fails for the expected reason. Exercise the logic separately from the UI. Visual exploration can skip tests. `DEMO.md` and `GRADUATION.md` distinguish strategy from observed files. File changes cannot establish execution or red → green order. Graduation also inventories current test files. Review drafts before establishing the first `/rapid-feature` baseline. [Practice this workflow](../tutorials/adaptive-tdd-lab.md).
