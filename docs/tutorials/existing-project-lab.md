---
title: Adopt Rapid OS in an Existing Project
description: Bring Rapid OS into a repository that already has code, tests and a bug report. Look before anything is written, check that the business code is untouched, and fix a real issue with a governed bugfix.
---

# Adopt Rapid OS in an Existing Project

Most teams do not start from an empty folder. In this lab you adopt Rapid OS in a small inventory app that already has code, tests and an open issue. You check what Rapid OS writes and what it leaves alone, then fix the issue with a governed bugfix.

## The pain this lab shows

Adopting a new tool in a real repository is a risk: it might rewrite files, reformat code or need a migration. And a bug fix that "works" often has no test that would have caught the bug. Here you see that onboarding touches no business code, and that the fix only closes once a test reproduces the bug on the old code.

## With shortcuts

### 1. Prepare the example project

```bash
cp -r ~/.rapid-os/examples/existing-project-lab/starter inventory-app && cd inventory-app
git init -b main && git add . && git commit -m "inventory app"
```

In Windows PowerShell, copy it with `Copy-Item -Recurse $HOME\.rapid-os\examples\existing-project-lab\starter inventory-app`. If you installed Rapid OS with `pip`, the example is in [`examples/existing-project-lab`](https://github.com/alyconr/Rapid-OS/tree/main/examples/existing-project-lab).

This lab was added after 3.12.0. If `~/.rapid-os/examples/existing-project-lab` does not exist, take it from the repository: `git clone --depth 1 https://github.com/alyconr/Rapid-OS.git rapid-os-main`, then copy `rapid-os-main/examples/existing-project-lab/starter`.

### 2. Look before anything is written

```bash
rapid scan
rapid doctor
```

**Checkpoint 1.** `rapid scan` only reads. It reports what it found:

```text
Languages
  python                 low      (language.python)
Testing
  tests-directory        medium   (testing.tests-directory)
```

`rapid doctor` ends with `RAPID907 No Rapid OS project detected in the current directory.` Nothing was written yet: `git status` is clean.

### 3. Set up Rapid OS

Open your agent in the folder and enter `/rapid-init` (`$rapid-init` in Codex). It proposes a stack and the test command from what it found (`python -m unittest discover`). Accept them. You can skip the project documents for now, or let the agent draft them from the code.

**Checkpoint 2.** Look at what changed:

```bash
git status
git diff -- inventory.py reports.py tests
```

The second command prints nothing: your business code and your tests are untouched. `git status` lists only Rapid OS files:
- `.rapid-os/`, the project's configuration and standards;
- your agent's instructions, for example `CLAUDE.md`;
- your agent's settings with the hooks, for example `.claude/settings.json`;
- `.gitattributes`;
- `docs/`, only if you let the agent draft the project documents.

If a file Rapid OS writes already existed, it keeps a `.bak` copy first. Commit the onboarding:

```bash
git add . && git commit -m "adopt rapid os"
rapid doctor
```

**Checkpoint 3.** `rapid doctor` now reports the stack (`RAPID400`), the test command (`RAPID909`) and `0 error` in its summary.

### 4. Fix the issue

`ISSUE.md` reports that an order larger than the stock leaves it negative. The tests pass because none covers that case. Ask your agent:

```text
/rapid-bugfix fix the bug reported in ISSUE.md
```

The agent finds the cause (`Inventory.remove`) and declares it in the spec. It writes a test that reproduces the issue and records it red with `rapid check --expect fail`. Then it fixes the code.

**Checkpoint 4.** When the agent closes the fix task, Rapid OS runs the new test on the code without the fix:

```text
The reproduction test fails on the baseline tree (...): 2 failed with the run's tests (tests/test_issue_42_negative_stock.py) against 0 without them (...), and it passes on the current one.
```

If the test did not fail on the old code, the fix task would not close (`RAPID1439`). A bugfix spec without a root cause is refused before the run starts (`RAPID1438`).

### 5. Approve in your terminal

The agent stops. `rapid next` in your terminal shows what you are approving:

```text
Root cause: inventory.py · Inventory.remove
Reproduction: the test fails on the baseline and passes now (evidence: E007)
```

```bash
rapid approve gate.final-verification
```

Answer `y`, return to the agent and enter `/rapid-next`.

**Result:** the run ends with a `pass` verdict. Rapid OS does not commit: review the change and commit it yourself.

No shortcuts yet? Install them once with `rapid shortcuts install --global --harness claude`, or run `rapid init --shortcuts` inside the folder. Replace `claude` with your agent. See the [shortcuts guide](../guides/shortcuts.md).

## Lab details

### Starting state

```text
inventory-app/
├── ISSUE.md
├── inventory.py
├── reports.py
└── tests/
    ├── __init__.py
    ├── test_inventory.py
    └── test_reports.py
```

`Inventory.remove(sku, quantity)` subtracts without comparing the quantity with the stock. `reports.low_stock` lists SKUs under a threshold. There are no Rapid OS files.

### Requirements

1. An order larger than the stock is refused with an error, and the stock stays as it was.
2. An order for all the stock is still accepted.
3. The tests that already existed keep passing.

### Checkpoints

| Step | What you do | What Rapid OS shows |
| :--- | :--- | :--- |
| 2 | `rapid scan`, `rapid doctor` | the facts it found; `RAPID907`; nothing written |
| 3 | `/rapid-init` | only Rapid OS files change; `rapid doctor` reports the stack and the test command |
| 4 | `/rapid-bugfix` | the fix task closes only when the test fails on the old code and passes now |
| 5 | You approve in your terminal | the root cause and the reproduction, then a `pass` verdict |

### Your own repository

The same steps work on your code. [An existing project](../getting-started/existing-project.md) explains what the scanner reads, what it never reads (`.env`, keys) and how `rapid init` treats the files you already have.

## Advanced mode

You do not need this for the lab. The steps with v3 commands (`rapid scan --write`, `rapid validate`) are in [An existing project](../getting-started/existing-project.md). The full loop typed by hand is in the [manual walkthrough](first-governed-project.md).
