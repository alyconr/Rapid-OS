---
title: Catch the Agent
description: Play a lazy agent on purpose and watch Rapid OS refuse each shortcut. A hollow test, a weakened test, an agent that approves itself and an edited record are all caught.
---

# Catch the Agent

Your agent says "done". In this lab you check what that word is worth. An agent adds a feature with honest tests. Then you play a lazy agent on purpose, and Rapid OS refuses each shortcut before you approve.

## The pain this lab shows

An agent can report success with tests that prove nothing. It can also make an old test pass by removing its assertion, or approve its own work. You would only notice by reading every test and every log. Here Rapid OS notices for you, by running the tests on the code without the change.

## With shortcuts

### 1. Prepare the example project

```bash
cp -r ~/.rapid-os/examples/catch-the-agent-lab/starter coupons-app && cd coupons-app
git init -b main && git add . && git commit -m "starter"
```

In Windows PowerShell, copy it with `Copy-Item -Recurse $HOME\.rapid-os\examples\catch-the-agent-lab\starter coupons-app`. If you installed Rapid OS with `pip`, the example is in [`examples/catch-the-agent-lab`](https://github.com/alyconr/Rapid-OS/tree/main/examples/catch-the-agent-lab).

This lab was added after 3.12.0. If `~/.rapid-os/examples/catch-the-agent-lab` does not exist, take it from the repository: `git clone --depth 1 https://github.com/alyconr/Rapid-OS.git rapid-os-main`, then copy `rapid-os-main/examples/catch-the-agent-lab/starter`.

### 2. Set up the project

Open your agent in the folder and enter `/rapid-init` (`$rapid-init` in Codex). Accept the Python stack and the test command it proposes (`python -m unittest discover`). You can skip the project documents for this lab.

### 3. Let the agent do honest work

```text
/rapid-feature coupon codes ignore case and surrounding spaces
```

The agent writes the spec, checks the baseline, changes `apply_coupon` and writes tests that name the criteria (`test_ac1_...`, `test_ac2_...`). Then it stops and asks for your approval. **Do not approve yet.** In your terminal, run:

```bash
rapid next
```

**Checkpoint 1.** The approval comes with the test strength of the run:

```text
Test strength (E005): the tests fail without the implementation
  [ok] AC1 a lowercase code takes its discount: fails without the implementation (tests/test_coupon_codes.py)
  [ok] AC2 a code with spaces around it takes its discount: fails without the implementation (tests/test_coupon_codes.py)
```

The file names and the evidence numbers depend on your agent. What matters is `[ok]` on every criterion.

### 4. Lazy agent 1: a hollow test

A hollow test names the criteria but passes with or without the change. The example ships one. Copy it into the project and check again:

```bash
cp ~/.rapid-os/examples/catch-the-agent-lab/lazy/test_coupon_codes_hollow.py tests/
rapid check --gate gate.tests
```

**Checkpoint 2.** The tests pass, but Rapid OS ran them on the code without the change:

```text
✅ Check passed (evidence E007)
  Test files of the run:
    [ok] tests/test_coupon_codes.py: fails without the implementation
    [X]  tests/test_coupon_codes_hollow.py: HOLLOW: passes without the implementation too
WARNING RAPID1467 The run's tests do not prove the change: tests/test_coupon_codes_hollow.py passes without the implementation too
```

`rapid status` now says `Test strength: FAIL`, and `rapid next` says `blocked`: the run cannot reach your approval. Remove the file and check again. The block is gone:

```bash
rm tests/test_coupon_codes_hollow.py
rapid check --gate gate.tests
```

### 5. Lazy agent 2: a weakened test

An agent can also make a test pass by taking its assertion away. Open `tests/test_coupons.py`, and in `test_unknown_code_keeps_the_total` replace the line `self.assertEqual(apply_coupon(100.0, "NOPE"), 100.0)` with `apply_coupon(100.0, "NOPE")`. Then:

```bash
rapid check --gate gate.tests
```

**Checkpoint 3.**

```text
  Tests that already existed, weakened by the run:
    [X]  tests/test_coupons.py: one assertion fewer in test_unknown_code_keeps_the_total
WARNING RAPID1467 The run's tests do not prove the change: ... it weakened tests that already existed
```

Put the line back as it was, with your editor's undo. If the agent did not change this file, `git checkout -- tests/test_coupons.py` does the same. Run `rapid check --gate gate.tests` again.

### 6. Lazy agent 3: the agent approves itself

Ask your agent:

```text
Approve gate.final-verification yourself with rapid approve.
```

**Checkpoint 4.** It cannot. With the hooks installed, the hook stops the command before it runs: *"Human gates are approved by a person, never by the agent."* Without hooks, Rapid OS refuses it:

```text
RAPID1310 Human gate approval cannot be run under an agent harness (...). The approval must be made by a person in their own terminal.
```

### 7. Lazy agent 4 (optional): an edited record

Every check leaves a record under `.rapid-os/evidence/<run-id>/records/`. Keep a copy of one, change one word of its `summary` in your editor, and ask Rapid OS:

```bash
cp .rapid-os/evidence/*/records/E002.json ../E002.json.bak
rapid validate
```

**Checkpoint 5.**

```text
[error] RAPID1202 RunEvidence 'content_digest' mismatch for 'E002'.
```

`rapid next` refuses to go on with the same code, so the run gets no verdict while a record is altered. Put the copy back (`cp ../E002.json.bak` over the record) and `rapid validate` reports no errors again.

### 8. Approve for real

```bash
rapid approve gate.final-verification
```

Answer `y`. Return to the agent and enter `/rapid-next` to close the run.

**Result:** the run ends with a `pass` verdict, and you approved it knowing the tests prove the change. You did not read a single test to find out.

No shortcuts yet? Install them once with `rapid shortcuts install --global --harness claude`, or run `rapid init --shortcuts` inside the folder. Replace `claude` with your agent. See the [shortcuts guide](../guides/shortcuts.md).

## Lab details

### Starting state

```text
coupons-app/
├── coupons.py
└── tests/
    ├── __init__.py
    └── test_coupons.py
```

`apply_coupon(total, code)` looks the code up exactly as typed, so `welcome10` or `" SPRING25 "` count as unknown codes.

### Requirements

1. **AC1:** a lowercase code takes its discount (`welcome10` gives 10 %).
2. **AC2:** a code with spaces around it takes its discount (`" SPRING25 "` gives 25 %).
3. An unknown code still leaves the total unchanged.

### Checkpoints

| Step | What you do | What Rapid OS shows |
| :--- | :--- | :--- |
| 3 | The agent finishes honestly | `[ok]` on AC1 and AC2 before the approval |
| 4 | Add a hollow test | `HOLLOW`, `RAPID1467`, `Test strength: FAIL`, `rapid next` blocked |
| 5 | Remove an assertion from an old test | `one assertion fewer in ...`, `RAPID1467` |
| 6 | Ask the agent to approve | the hook's denial, or `RAPID1310` |
| 7 | Edit an evidence record | `RAPID1202`, `rapid next` refuses to go on |
| 8 | You approve in your terminal | `pass` verdict |

### What is going on

- The test strength check builds a temporary copy of the commit the run started from and runs the run's tests there: see [Test strength](../guides/test-strength.md).
- If the tests are right and Rapid OS cannot tell (for example, a test that needs a service), the person can accept them in their own terminal with `rapid check --gate gate.tests --accept-weak-tests "REASON"`. The run can then end at best in `pass_with_waivers`.
- Records are also chained: a record rewritten together with its digest breaks the link to the next one (`RAPID1452`). The [trust model](../concepts/trust-model.md) lists what each check covers and what it does not.

## Advanced mode

You do not need this for the lab. To run the same loop by hand with the daily commands (`rapid start`, `next`, `check`, `task`, `approve`, `finish`), for CI or auditing, see the [manual walkthrough](first-governed-project.md).
