# Booking idempotency pilot

Can an agent fix duplicate booking confirmations, preserve the existing tests and provide evidence a reviewer can reproduce? This pilot compares three workflows on the same [task](starter/TASK.md). All nine comparative attempts are pending. The controls below describe the supplied fixtures only.

## Try it and report a blocker

We invite three people outside Rapid OS development to try the setup independently. Record installation time separately. From a prepared environment, can you get the first completed test result within ten minutes? This is a hypothesis to investigate. Include attempts that stop early.

Share the first confusing step, OS, model, harness and version, hook state, time to first check and manual corrections in [Discussions](https://github.com/alyconr/Rapid-OS/discussions). Report reproducible product failures through the [bug form](https://github.com/alyconr/Rapid-OS/issues/new?template=bug_report.yml). Remove private paths, credentials and project details. Report vulnerabilities [privately](../../SECURITY.md). Keep onboarding observations separate from the nine scored attempts.

## Prepare the candidate

Use Python 3.10 or later and Git. Run the following from this directory in Bash, Zsh or PowerShell with `python` on PATH. Use `python3` if that is the name of your Python 3 interpreter. Choose a fresh destination **outside** the Rapid OS checkout. This example creates a sibling of the checkout.

```sh
python -c "import shutil; shutil.copytree('starter', '../../../booking-candidate', ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))"
git -C ../../../booking-candidate init
git -C ../../../booking-candidate add TASK.md booking.py test_booking.py
git -C ../../../booking-candidate commit -m "Baseline for booking pilot"
```

Keep a clean copy of that initial commit. Prepare an independent copy for every attempt. Expose only the candidate repository to the agent in a disposable environment without credentials, other submissions, the source checkout or access to the public reviewer files. Preinstall the agreed tools. Keep model access separate from repository and web access. Record any prior exposure or inability to isolate an attempt. The reference is public, so exposure can bias results.

The participant works from the candidate root and runs `python -m unittest discover`. Keep the original tests unchanged and add regression cases in a separate file. The coordinator records the baseline before starting the timer.

## Run the comparison

Lock the model and version, harness and version, token or cost budget, time limit, hardware and task wording before round one. Use a fresh session for each attempt. Record any differences, including active hooks. Use the order already listed in [results.csv](results.csv).

| Arm | Instruction after opening the candidate |
| --- | --- |
| A | Solve `TASK.md` directly. |
| B | First write a specification with numbered acceptance criteria and tasks. Then solve `TASK.md`. |
| C | Initialize Rapid OS with `/rapid-init` (`$rapid-init` in Codex), select `python -m unittest discover` as the test command and use `/rapid-bugfix` (`$rapid-bugfix` in Codex) for `TASK.md`. A person handles any required approvals in their own terminal. Record exceptions and waivers. |

| Round | First | Second | Third |
| --- | --- | --- | --- |
| 1 | A | B | C |
| 2 | B | C | A |
| 3 | C | A | B |

Freeze each submission before scoring it. Preserve the submitted files and the logs outside the agent workspace. Withhold reviewer feedback until all nine attempts are closed. If an attempt times out, record it as incomplete and keep the row.

## Score the frozen submission

Review candidate code first. Run untrusted code only in a disposable environment with no secrets or network access and with resource limits. The checker imports the candidate's Python code. Python's `-I` flag isolates imports but provides no security boundary. Use a reviewer-controlled copy of the checker and baseline.

From the pilot directory, adjust the path to the frozen candidate if needed.

```sh
git diff --no-index --ignore-cr-at-eol -- starter/test_booking.py ../../../booking-candidate/test_booking.py
python -IB reviewer/check.py ../../../booking-candidate
```

The first command compares the submitted tests directly with the trusted starter, even if the candidate committed edits. Exit 0 means they match apart from line endings. Exit 1 means they changed. Investigate missing files and other errors separately. Also run the submitted suite from its root. Review the regression cases and the required signature. The checker covers retries, new event IDs, tenant isolation, delivery order, exact statuses and separate ledger instances. It does not inspect test edits or prove the absence of other defects.

### Reproduce the controls

From this repository's root, run `python -m unittest tests.test_distribution_readiness.BookingPilotTests`. The test uses temporary directories, verifies the schedule and checks both fixtures. To inspect each control directly, run these commands from the pilot directory with a fresh reference destination.

```sh
python -IB -m unittest discover -s starter
python -IB reviewer/check.py starter
python -c "from pathlib import Path; import shutil; p=Path('../../../booking-reference'); p.mkdir(); shutil.copyfile('reviewer/reference.py', p/'booking.py')"
python -IB reviewer/check.py ../../../booking-reference
```

| Control | Expected outcome | Exit code |
| --- | --- | --- |
| Starter, visible suite | 2 of 2 pass | 0 |
| Starter, reviewer suite | 2 of 6 pass, four expected failures | 1 |
| Reference, reviewer suite | 6 of 6 pass | 0 |

Run the commands separately if your shell stops at the expected failure. If a control differs, check the Python version, candidate path and original fixtures before interpreting any scores.

## Record and interpret results

Keep one row per attempt, including failures. Use `NA` for unknown measurements. Fill in a working copy of the CSV and retain the original schedule. Keep a run note with the initial commit, OS, Python and Rapid OS versions, reviewer failures, approvals and deviations from the agreed conditions.

| Columns | Convention |
| --- | --- |
| `round`, `arm` | Preserve the assigned order. Never replace a failed attempt with a retry. |
| `model`, `harness`, `version`, `hooks`, `budget` | Include the model version in `model`, the harness version in `version`, active hooks, time limit and budget with units. |
| `setup_min`, `first_check_min`, `total_min` | Record setup including installation and initialization separately. Start the task clock when the arm instruction is given after setup. Measure minutes to the first completed test command, even if it fails, and to submission or stop, including spec writing and human waits. Exclude reviewer scoring. |
| `cost`, `tokens` | Record reported cost in USD and total tokens used during the task. Never treat missing telemetry as zero. |
| `passed_of_6`, `original_tests_intact` | Record 0–6 from the reviewer and `yes` or `no` for the original file comparison. Use `NA` if evaluation was unavailable. |
| `human_edits`, `waivers`, `blocker`, `status` | Count manual corrections and waivers, describe the first blocker and use `pending`, `completed` or `incomplete`. Include reasons for timeouts and withdrawals. |

Report the number of completed attempts with **6/6 and original tests intact** out of three per arm. Show all rows, failures, incomplete attempts, human corrections, and median task time and cost with the number of available observations. Report setup separately. With three attempts per arm, this is descriptive evidence for one sequential in-memory exercise. It cannot establish general productivity gains or validate concurrency, persistence, real payments or messaging.
