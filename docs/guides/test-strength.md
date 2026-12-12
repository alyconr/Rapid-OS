---
title: Test strength
description: How Rapid OS checks that the tests an agent wrote prove the change, by running them on the code without the implementation, so you do not have to read every test before approving.
---

# Test strength

The evidence of a run proves that the tests ran and passed and that nobody changed the result afterwards. It does not prove that the tests check anything. A test that asserts `True`, or one that never calls the new code, passes too.

From ruleset 5 (every `feature`, `bugfix` or `hardening` run with a `gate.tests` since 3.8), Rapid OS answers four questions for you before you approve:

1. **Do the run's tests fail without the implementation?** A test that passes with and without the change does not test the change.
2. **Does every acceptance criterion have such a test?**
3. **Are the tests that already existed as strong as before?** An agent must not make an old test pass by removing its assertions, commenting them out, returning early, replacing them with tautologies, skipping them, or deleting them.
4. **Did any changed production file escape test coverage?** When a run edits 2 to 8 production files, Rapid OS checks whether reverting each production file individually still lets the tests pass, and flags uncovered files with `[!]` for your review.

It answers them by running the tests, not with a model reading them. The result is recorded as evidence in the same chain as the rest of the run.

## How it works

When `rapid check --gate gate.tests` passes, Rapid OS also:

1. builds a temporary git worktree of the commit the run started from (`start_head`): the code **without** the implementation;
2. copies there the test files the run added or changed;
3. runs the project's `test_command` there and reads which test files and individual test cases fail (`pytest`, `unittest`, `vitest`, `jest`, `go test -v`, `cargo test`).
4. when the run changed 2 to 8 production code files (skipping comment-only diffs), the baseline run finished within 15 seconds, and the tests failed on the baseline, selectively reverts each changed production file one by one inside the same temporary worktree (keeping the rest of the run's changes and tests, within a 60-second total budget) and re-runs `test_command`. Any production file whose changes can be reverted while all tests still pass is listed as an **uncovered changed file** (`[!]`).

Each test file of the run gets one outcome:

| Outcome | Meaning |
| :--- | :--- |
| fails without the implementation | Some of its tests fail on the old code: it proves something the change made true. |
| fails without the implementation (only because it does not load) | It imports code the run created, so it cannot load on the old code. From ruleset 7 it must still contain at least one real assertion (and every test case naming an acceptance criterion must contain a real assertion), or it blocks (`RAPID1467`). |
| the runner does not say which | The runner counts failures but names no file (`go test`, `cargo test`). The run's tests fail there as a whole. |
| **hollow** | All its tests pass on the old code too. It does not test the change. |

Support files under a test folder (`conftest.py`, `__init__.py`, fixtures, helpers) are copied but not judged.

## Acceptance criteria and their tests

The acceptance criteria of the spec are numbered by position: `AC1`, `AC2`... A test says which criterion it covers by naming its id, in the test name (`test_ac1_includes_the_name`, `shouldRejectOverlapAC2`) or in a comment or docstring. When the runner reports per-case failures (`pytest`, `unittest`, `vitest`, `jest`, `go test -v`, `cargo test`), Rapid OS checks **per test case** inside each failing file so one failing test cannot hide a hollow test for another criterion in the same file. Each criterion is then:

- **proved**: a test case naming it fails without the implementation (or, when the runner reports only file names or the id is mentioned only at module level, a failing file names it); if the criterion is named only by cases that passed on the baseline **and** at least one such case has a real comparing assertion (a regression guard for unchanged behavior), it stays proved and is marked with `passed on the baseline too — verify it guards unchanged behavior`;
- **hollow**: only hollow test files name it, or (under per-case attribution) every test case naming it passed on the baseline without a real comparing assertion;
- **untested**: no test file of the run names it.

The shortcuts tell the agent to write tests this way. Naming an id is a claim; failing without the implementation is what proves it.

## What you see

`rapid check --gate gate.tests` and `rapid next` (when it asks for your approval) print a block like this, and `rapid approve` shows it before asking `[y/N]`:

```text
Test strength (E012): there are tests that do not prove the change
  [ok] AC1 the greeting includes the name: fails without the implementation (tests/test_greet.py)
  [X]  AC2 an empty name greets without a name: only hollow tests, they pass without the implementation (tests/test_empty.py)
  Test files of the run:
    [ok] tests/test_greet.py: fails without the implementation
    [X]  tests/test_empty.py: HOLLOW: passes without the implementation too
  Tests that already existed, weakened by the run:
    [X]  tests/test_api.py: 2 assertions fewer in test_rejects_overlap
  Tests using non-proving assertions:
    [X]  tests/test_new.py: one tautology assertion in test_ac2_smoke
  Production files not proved by tests (tests still pass if reverted):
    [!]  app/audit.py: tests still pass with this file's changes reverted — review its diff
  Warning: tests/test_greet.py: test without assertions: test_ac2_logs
```

Read the diff where you see `[X]`, `[!]`, or a warning. `rapid next --json` carries the same data in `action.test_strength`, and `rapid status` shows the latest result in one line (`run.test_strength` with `--json`). When the spec defines `business_rules`, `rapid next` and `rapid approve` also print them right after the acceptance criteria so you can review them alongside the test proof.

## Tests that already existed

Each test file the run changed or deleted is compared with its version on the commit the run started from, **test by test** (by name: `def test_x`, `it("...")`, `func TestX`). The run weakened them when:

- an existing test has fewer assertions than at the start (`assert`, `expect(`, `assertEqual`, `t.Error`, `XCTAssert`...);
- an existing test has fewer assertions that compare a value: an assertion that compared (`assertEqual`, `==`, `toBe(`, `assert_eq!`...) now only checks that something is true or exists (`assertTrue`, `toBeTruthy()`, `assert x`);
- an existing test is gone;
- the file has more skips than at the start (`@skip`, `it.skip`, `t.Skip`, `@Disabled`...);
- a test file was deleted.

A test that is no longer there under its name, or a deleted test file, is not weakened when all its assertion lines are still in that file or in another test file of the run: it was renamed or moved. Comparing test by test means that new tests in the same file do not hide an assertion removed from an old one. A file where some test has no name the rules can read (`@Test` in Java, `#[test]` in Rust) is compared by its total of assertions. Assertion lines are compared without spaces and with any quotes taken as the same, so reformatting a test you move does not count as losing its assertions.

From ruleset 6 (runs created since 3.9) a weakened test blocks the run like a hollow one (`RAPID1467`). A run of ruleset 5 (created by 3.8.0) keeps its rules: there the weakened tests are shown as warnings.

From ruleset 7, static analysis is hardened against common bypasses:

- **Comments are stripped** (`#`, `//`, `/* ... */`, preserving string literals, Rust `#[test]`/`#[ignore]`, and Swift `#expect`/`#require`), so commenting out an assertion counts as removing it.
- **Unconditional top-level `return`** inside a test body discards any trailing unreachable assertions (guarded `if ...: return` blocks at deeper indentation are kept).
- **Tautological assertions** (`assert True`, `assert 1 == 1`, `assertEqual(1, 1)`, `expect(true).toBe(true)`, `assert_eq!(1, 1)`, `XCTAssertTrue(true)`…) do not count as real assertions and block the run (`tautology_assertions`, `RAPID1467`). For new test files the whole file is checked; for modified existing files only added lines are checked.
- **`fails_to_load` files must contain real assertions**: a test file that fails on the baseline only because it imports new code blocks (`no_assertions_on_load`, `RAPID1467`) if it has no real assertions or if any test case naming an acceptance criterion has zero real assertions.

If the change is right (the behavior it checked no longer exists, two assertions became one, the test moved to another file), say so: the person accepts the tests as they are (below).

**Warnings** never decide the gate: new test cases with no assertion in files that failed dynamically, and production files flagged with `[!]` by selective per-file revert. Whether tests prove the change is what running them on the old code tells.

## When the tests do not prove the change

A hollow test file, a criterion without a failing test, a weakened existing test, or a run that changed no test file blocks the run: `rapid next` returns `blocked` with `RAPID1467` and says which files and criteria. The agent rewrites those tests and runs `rapid check --gate gate.tests` again. `rapid check` itself still exits 0 (the tests passed) and prints the reason as a warning.

When Rapid OS cannot tell (on the old code the test command printed no summary it can count, for example because a build step or a service is missing there), `rapid next` is blocked too and the message gives the log.

In both cases you can decide to accept the tests as they are, in your own terminal (an agent cannot: `RAPID1310`):

```bash
rapid check --gate gate.tests --accept-weak-tests "the greeting was checked by hand with the product owner"
```

It runs the check again, shows the block, and asks `Do you accept the tests as they are? [y/N]`. The reason needs at least 10 characters that are not only yes/no (`RAPID1467`). With `y`, a `review` evidence (`via: rapid:check`, `accepts: test_strength`) is recorded after the check, and the run can end at best in `PASS_WITH_WAIVERS`. A later `gate.tests` check needs a new decision.

## When it does not apply

- `refactor` runs: their tests must pass on the old code; a refactor is kept from losing tests by its own rule (the baseline count).
- `research` and `deploy` runs.
- A run that started without a commit: there is no old code to run the tests on. The check is recorded as `not_applicable`.
- Runs created before ruleset 5 keep the rules they started with. Runs of ruleset 5 judge the new tests but only warn about weakened existing ones.
- A project can turn it off for new runs with `"test_strength": false` in `.rapid-os/config.json`. The contract of each run records whether it judges test strength (`test_strength_criteria`, the number of criteria), so changing the config does not change a run that already started.

## Limits

- Per-case attribution works when the runner names individual failed test cases (`pytest`, `unittest`, `vitest`, `jest`, `go test -v`, `cargo test`) and the acceptance criterion id is inside a named test case. For other runners, or criteria mentioned only at module level, attribution falls back to the test file.
- Weakened tests are found by name and by their assertion lines. A test renamed while losing an assertion shows as a test removed, and an assertion reworded (not only reformatted) while moving a test counts as lost: accept the tests if the change is right. An assertion replaced by a weaker one is seen when a comparing assertion becomes one that only checks truth or existence, or becomes a tautology; a comparison against a looser value (`== 3` replaced by `> 0`) is not.
- A test that only fails to load on the old code (it imports a module the run created) proves less than one that fails an assertion. From ruleset 7 it must contain real assertions (`no_assertions_on_load`), but it still cannot verify runtime behavior against the baseline.
- Load errors are told apart for pytest and unittest. Other runners count them as failures.
- Selective per-file revert runs for 2 to 8 non-comment changed production files when the baseline run takes at most 15 seconds (60-second total budget) and is an informational `[!]` warning, not a block. It checks file-level coverage, not line-level mutation testing: edge cases and boundaries still need human review.
