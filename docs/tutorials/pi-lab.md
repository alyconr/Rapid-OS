---
title: Verify a change with Pi
description: Run a booking feature or a pricing bugfix in a temporary project and compare the dashboard with the CLI.
---

# Verify a change with Pi

Use two terminals. In Pi you ask for the change. In PowerShell you reproduce the problem, inspect the diff and decide whether to approve. Choose bookings for a feature or pricing for a bugfix.

## Prepare a disposable project

Use a checkout containing `examples/pi-lab` and the [Pi dashboard](../integrations/pi.md). The commands below assume Windows PowerShell, Git, Pi (reference version 1.10.0) and a Python virtual environment with this checkout installed. Run them from the Rapid OS repository with that environment active. The scripts use Spanish argument names in both languages.

```powershell
$repo = (Get-Location).Path
Get-Command rapid -All
rapid status --help | Select-String -SimpleMatch '--full'
rapid extras list --harness pi --json
```

The automatic lab checks for the full Ponytail installation, a registered CodeGraph MCP server for Pi and the pinned CLI on PATH. These [extras](../guides/extras.md) are optional outside this lab. If a check fails, review the installation instructions before continuing. If several copies of Rapid appear, put the virtual environment first on PATH in both terminals.

Choose a **new folder outside any repository**. To try pricing instead, change `reservas` to `precios` and use a different folder.

```powershell
$lab = Join-Path $HOME 'rapid-pi-reservas'
python -B "$repo\examples\pi-lab\preparar.py" --caso reservas --carpeta "$lab" --idioma en
```

Wait for the setup checks to pass. The script initializes Git, runs the original tests and installs project prompts, hooks and the dashboard. Keep this terminal open for independent checks.

```powershell
Set-Location -LiteralPath $lab
python -B "$repo\examples\pi-lab\comprobar.py" antes
rapid next --json
```

The booking system accepts two reservations at 10:00. The pricing system charges −900 for a 10% discount on 100. In both cases the original tests can pass while the defect is present.

## Ask for the change in Pi

Open the new project in your second terminal and launch `pi`. Inspect the project before using `/trust`, then run `/reload` and `/rapid`. Expect no active run and `author_spec` in the CLI. Send the prompt for your chosen project.

**Bookings**

```text
/rapid-feature Prevent duplicate bookings regardless of the user. Ignore outer spaces in the slot. If Ana booked 10:00, reject Luis at 10:00 and " 10:00 " with SlotAlreadyBookedError inheriting RuntimeError. Preserve Ana's booking and give Luis ID 2 at 11:00. Add regression tests.
```

**Pricing**

```text
/rapid-bugfix Reproduce the percentage error in OrderPricer.calculate_total with a failing test before fixing it. On a subtotal of 100, discounts of 10% and 25% must return 90 and 75. Keep input validation and rounding.
```

## Check the evidence before deciding

In Pi, open `/rapid evidence`. Expand a group with Enter. Multiple IDs on one line represent separate records. In a bugfix, look for the expected failing reproduction, then the passing regression check. In `/rapid quality` compare the criteria with the tests. A passing automatic check can still have a pending formal gate until closure.

When Pi pauses for approval, run these commands in your first terminal.

```powershell
git diff
python -B -m unittest discover -s tests -t . -v
python -B "$repo\examples\pi-lab\comprobar.py" despues
$next = rapid next --json | ConvertFrom-Json
$next.action.kind
$next.awaiting_human
```

If the action is `await_human_approval`, you can ask [Comprehend](../guides/comprehend.md) to help you explain the change. Only if you accept it and the listed gate is `gate.final-verification`, run `rapid approve gate.final-verification` in your own terminal. Review the confirmation. Use `/rapid-next` in Pi to continue.

## Read the result

Run the following after closure.

```powershell
$panel = rapid status --json --full | ConvertFrom-Json
$panel.last_run | Select-Object mode, status, last_verdict
$panel.next_action.kind
$panel.evidence.Count
```

Read `last_verdict` even when `status` is `finished`. A new story can put `author_spec` in `next_action.kind` while the last verdict is still `unverified`. Compare `/rapid usage` with `/session` for the whole session. The run total covers only the observed part of that run.

**Optional exploration.** After committing the booking change, start `/new` and ask `/rapid-explore` to prototype a waiting list. Use `rapid note list --session E001 --json` with the actual exploration ID. The Evidence view shows that exploration's journal. Observing a test file does not prove the test passed. The person chooses the outcome and decides separately whether to keep the prototype worktree.
