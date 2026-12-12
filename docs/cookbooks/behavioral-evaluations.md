---
title: Behavioral Evaluations (Behavioral Evals)
description: Cookbook for the deterministic evaluation of contracts, gates and evidence in RAPID OS.
---

# Behavioral Evaluations (Behavioral Evals)

The RAPID OS **Behavioral Evaluation** engine (`BehavioralEvaluator`) performs offline, deterministic audits of a run's execution. It evaluates the contract (`ExecutionContract`), the lifecycle state (`RunState`) and the set of immutable evidence (`RunEvidence[]`) against a set of canonical rules (`BehavioralRuleset`).

---

## Product Truth: The nature of the Evaluation

> **Product Truth Principle**:
> 1. RAPID OS does **not** invoke LLM models to evaluate code ("LLM-as-a-judge"). The evaluation is **100% mathematical, logical and reproducible**.
> 2. A state declaration (e.g. `GateDisposition.ACKNOWLEDGED`) is a user assertion; if it has no observable evidence backing it, the evaluator marks it as `UNVERIFIED`.
> 3. The `PASS` verdict certifies that the rules and gates required by the policy are satisfied by the recorded evidence. It **does not mathematically guarantee that the software is free of defects**.

---

## 1. The four Evaluation verdicts (`EvaluationVerdict`)

| Verdict | Meaning | CI requirement (`--require-pass`) |
| :--- | :--- | :--- |
| **`pass`** | All mandatory gates and requirements have valid evidence that satisfies them 100%. | **Passes** (Exit code `0`) |
| **`pass_with_waivers`** | All gates are satisfied, but one or more waivable gates were formally exempted with a justified waiver. | **Passes** (Exit code `0`) |
| **`unverified`** | There are acknowledged gates in the state that lack the corresponding observable evidence record. | **Fails** (Exit code `1`, diagnostic `RAPID1225`) |
| **`fail`** | At least one mandatory gate was rejected or skipped, or a test failed according to the recorded evidence. | **Fails** (Exit code `1`, diagnostic `RAPID1226`) |

---

## 2. Running the Evaluation (`rapid eval run`)

By default, the evaluation runs in read-only mode so you can inspect the result in the terminal:

```bash
# In-memory evaluation (Read-only)
rapid eval run --run my-run-001

# Evaluation in JSON format
rapid eval run --run my-run-001 --json
```

### Persist the evaluation report (`--write`)
To record the immutable report at `.rapid-os/evals/<run-id>/reports/eval_report_0001.json`:

```bash
rapid eval run --run my-run-001 --write
```

### Strict mode for continuous integration (`--require-pass`)
In CI/CD flows or pre-merge hooks, you can require the command to fail if the verdict is not `pass` or `pass_with_waivers`:

```bash
rapid eval run --run my-run-001 --require-pass
```

---

## 3. Inspection and Semantic Replay

RAPID OS lets you query the history of evaluation reports generated for a run:

```bash
# List generated reports
rapid eval list --run my-run-001

# Inspect the detail of a report revision
rapid eval show --run my-run-001 --revision 1
```

### Protection against manual tampering
Every time a report is loaded (`rapid eval show` or `rapid validate`), RAPID OS performs a **mandatory semantic replay**: it recomputes the assertions over the contract, the state and the actual evidence on disk. If someone manually altered the report file to change a `FAIL` into a `PASS`, the system detects the discrepancy and emits the diagnostic `RAPID1223`.

---

## 4. Structure of an Evaluation Report (`EvaluationReport`)

A generated report contains the following fundamental blocks:

```json
{
  "schema_version": 1,
  "run_id": "my-run-001",
  "revision": 1,
  "verdict": "pass",
  "ruleset_version": 1,
  "ruleset_digest": "3a4b5c6d...",
  "contract_digest": "e1f2a3b4...",
  "state_digest": "9f8e7d6c...",
  "evidence_set_digest": "4c3b2a1f...",
  "summary": {
    "total_assertions": 8,
    "satisfied": 8,
    "waived": 0,
    "unverified": 0,
    "failed": 0
  },
  "assertions": [
    {
      "id": "A001_contract_integrity",
      "category": "contract",
      "status": "satisfied",
      "target": "ExecutionContract",
      "reason": "Digest matches and spec is in ready state"
    },
    {
      "id": "A002_gate_implementation_tests",
      "category": "gate",
      "status": "satisfied",
      "target": "implementation_tests",
      "reason": "Evidence E001 (test_result) certifies 42 passing tests"
    }
  ]
}
```

---

## 5. Ruleset Versions: v1 vs v2 comparison

Starting with Rapid OS v3.2, the evaluation engine supports multiple rule versions (`BehavioralRuleset`):

| Feature | Ruleset v1 | Ruleset v2 |
| :--- | :--- | :--- |
| **Default version** | Compatible with historical runs | Active rule by default in `rapid eval run` |
| **Human Gates (`GateKind`)** | Accepted reviews issued by any producer (including `harness:*`) | **Rejects** `harness:*` producers for human review gates (`peer_review`, `security_review`, `migration_review`, `manual_approval`, `final_verification`). They stay `UNVERIFIED` if signed by a harness |
| **Automatic / Machine Gates** | Accepts `harness:*` and tools | Accepts `harness:*` and tools |
| **Expected Failures (`expectation: "fail"`)** | Evaluated as regular failures | Supported for defect reproduction verification (TDD/Bugfix); the evaluator produces `reproduction.<task-id>` assertions |
| **CLI `--ruleset`** | `--ruleset 1` | `--ruleset 2` (default for runs created before ruleset 3) |

### Ruleset v3

Every run created by Rapid OS 3.2 to 3.4 records `ruleset_version: 3` in its contract and is evaluated with it; a run whose contract has no `ruleset_version` was created by an earlier release and keeps ruleset 2. Ruleset 3 changes three rules:

| Rule | Ruleset v2 | Ruleset v3 |
| :--- | :--- | :--- |
| **Test gates** (`gate.tests`, `gate.baseline`) | A passing `test_result` (and, for the baseline, a `command_result`) with a log artifact, from any producer | Only evidence produced by `rapid:check`, with `counted: true` (the output had a test summary) or `test_command: true` (the argv was exactly `test_command`), at least one test executed when counted, and a recorded `tree`. Anything else is `UNVERIFIED` (`RAPID1432`), never `PASS`; failing evidence is still `FAIL` |
| **Human gates** | An approved `review` from `user`, `ci:*` or `external:*` | Only an approved `review` written by `rapid approve` (producer `user`, `via: rapid:approve`); `rapid evidence add` cannot write one (`RAPID1430`) and `rapid run gate` cannot acknowledge a human gate (`RAPID1431`) |
| **Fail closed** | A test evidence without `tree` is not judged | `rapid next`, `rapid approve` and `rapid finish` treat it as unverified code (`RAPID1434`); `rapid finish` also refuses code changed after the approval (`RAPID1433`) and a test command other than the baseline's unless the person accepts it (`RAPID1435`) |

`rapid eval run --ruleset 3` evaluates any run with it.

### Rulesets v4 to v7 (v7 is the default for new runs)

Every run created by Rapid OS 3.5 to 3.7 records `ruleset_version: 4`. Its behavioral rules are those of ruleset 3, so what these docs say of ruleset 3 also holds for 4. It adds the chain of evidence: each record carries the `content_digest` of the one before it, and a record that does not chain stops the run (`RAPID1452`, see [Evidence](evidence-engine.md)). Runs created before keep their ruleset and have no chain.

Every run created by Rapid OS 3.8 records `ruleset_version: 5`: the rules of ruleset 4 plus `rule.gate.test_strength.v1`. A `feature`, `bugfix` or `hardening` run with a required test gate also records `test_strength_criteria` in its contract (the number of acceptance criteria), unless `.rapid-os/config.json` has `"test_strength": false`. Its report then has a `gate.<tests gate>.strength` assertion: `pass` when every new or changed test file fails on the commit the run started from and every criterion is named by such a file, `fail` otherwise (`RAPID1467`), `unverified` when the check could not tell or did not run on the latest test check, `not_applicable` for a run without a start commit, and `waived` when the person accepted the tests (`rapid check --accept-weak-tests`) or the test gate was waived. See [Test strength](../guides/test-strength.md).

Every run created by Rapid OS 3.9 to 3.12 records `ruleset_version: 6`: the rules of ruleset 5 with `rule.gate.test_strength.v2` in place of v1. The `gate.<tests gate>.strength` assertion is also `fail` when the run weakened the tests that already existed (the `weakened` entries of the `tests_strength` check: fewer assertions in an existing test, a comparing assertion that now only checks truth, a test or test file gone, new skips), even when the check could not otherwise tell. Under ruleset 5 those entries are only warnings, so `rapid eval run --ruleset 5` on a new run shows how 3.8.0 would have judged it.

New runs record `ruleset_version: 7`: the rules of ruleset 6 with `rule.gate.test_strength.v3` in place of v2. In addition to the classic weakenings, `gate.<tests gate>.strength` also fails (`RAPID1467`) on `tautology_assertions` (tautological assertions such as `assert True` or `assertEqual(1, 1)`) and `no_assertions_on_load` (a `fails_to_load` test file lacking real assertions, or an AC-naming test case in it with zero real assertions), while static scanning strips comments and ignores dead code after an unconditional top-level `return`, and per-case attribution catches hollow criteria inside multi-test files. Under rulesets 5 and 6 those hardened entries do not block, preserving immutable semantic replay for historical runs (`rapid eval run --ruleset 6` replays under v2 rules). Uncovered production files (`uncovered_files`) recorded by selective per-file revert are informational warnings and never change the verdict.

> [!IMPORTANT]
> Reports saved with `--write` record their `ruleset_version`. When running `rapid eval show` or `rapid validate`, the semantic replay uses exactly the version declared in the report to guarantee immutable historical reproducibility.
