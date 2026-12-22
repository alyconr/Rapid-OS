---
title: Verify a change with Pi
description: Run a booking feature or a pricing bugfix in a temporary project and compare the dashboard with the CLI.
---

# Verify a change with Pi

Use terminal 1 to reproduce the defect, inspect the diff and decide whether to approve. Use terminal 2 to run Pi. Follow only the block for your shell in each step.

## Prepare a disposable project

Start at the root of a [Rapid OS checkout](https://github.com/alyconr/Rapid-OS) containing `examples/pi-lab`. You need Git, Python 3.10+ with `venv`, Node.js, npm and [Pi](../integrations/pi.md). The script uses Spanish arguments in both languages. On a fresh checkout, create the environment once with `python3 -m venv .venv` on Linux or macOS, or `py -m venv .venv` on Windows. Use a fresh checkout if `.venv` already belongs to another project.

In terminal 1, install Rapid OS from that checkout and verify that `--full` appears in the help.

**Linux (Bash) and macOS (Zsh)**

```bash
repo="$PWD"
source "$repo/.venv/bin/activate"
python -m pip install -e "$repo"
type -a rapid
rapid status --help | grep -F -- '--full'
rapid extras list --harness pi --json
```

**Windows (PowerShell)**

```powershell
$repo = (Get-Location).Path
$env:Path = "$repo\.venv\Scripts;$env:Path"
python -m pip install -e "$repo"
Get-Command rapid -All
rapid status --help | Select-String -SimpleMatch '--full'
rapid extras list --harness pi --json
```

The lab needs Ponytail (`installed`), CodeGraph for Pi (`registered`) and its pinned CLI (`codegraph.cli` set to `installed`). These [extras](../guides/extras.md) are optional outside the lab. If missing, install only what you need for your user and check again. CodeGraph uses npm and network access.

```sh
rapid extras install ponytail --harness pi
rapid extras install codegraph --harness pi
rapid extras list --harness pi --json
```

Choose a **new folder outside any repository**. For pricing, replace `reservas` with `precios` in the case and folder name in both terminals. The script initializes Git, runs the original tests and installs the prompts, hooks and dashboard. Stop if preparation fails. If v3.15.0 prints `Set-Location` on Linux or macOS, use the `cd` command below.

**Linux (Bash) and macOS (Zsh)**

```bash
lab="$HOME/rapid-pi-reservas"
python -B "$repo/examples/pi-lab/preparar.py" --caso reservas --carpeta "$lab" --idioma en &&
cd "$lab" &&
python -B "$repo/examples/pi-lab/comprobar.py" antes &&
rapid next --json
```

**Windows (PowerShell)**

```powershell
$lab = Join-Path $HOME 'rapid-pi-reservas'
python -B "$repo\examples\pi-lab\preparar.py" --caso reservas --carpeta "$lab" --idioma en
Set-Location -LiteralPath $lab
python -B "$repo\examples\pi-lab\comprobar.py" antes
rapid next --json
```

The booking system accepts two reservations at 10:00. The pricing system charges −900 for a 10% discount on 100. In both cases the original tests can pass while the defect is present.

## Ask for the change in Pi

Keep terminal 1 open. Start terminal 2 in the same Rapid OS checkout. It needs its own environment and project path.

**Linux (Bash) and macOS (Zsh)**

```bash
source .venv/bin/activate
cd "$HOME/rapid-pi-reservas" && rapid --version && pi
```

**Windows (PowerShell)**

```powershell
$env:Path = "$PWD\.venv\Scripts;$env:Path"
Set-Location -LiteralPath (Join-Path $HOME 'rapid-pi-reservas')
rapid --version
pi.cmd
```

Inspect the project before using `/trust`, then run `/reload` and `/rapid`. Expect no active run and `author_spec` in the CLI. Send the prompt for your chosen project.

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

**Linux (Bash) and macOS (Zsh)**

```bash
git diff
python -B -m unittest discover -s tests -t . -v
python -B "$repo/examples/pi-lab/comprobar.py" despues
rapid next --json | python -c 'import json, sys
state = json.load(sys.stdin)
print(state["action"]["kind"], state["awaiting_human"])'
```

**Windows (PowerShell)**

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

**Linux (Bash) and macOS (Zsh)**

```bash
rapid status --json --full | python -c 'import json, sys
panel = json.load(sys.stdin)
run = panel["last_run"]
print(run["mode"], run["status"], run["last_verdict"])
print((panel["next_action"] or {}).get("kind"), len(panel["evidence"]))'
```

**Windows (PowerShell)**

```powershell
$panel = rapid status --json --full | ConvertFrom-Json
$panel.last_run | Select-Object mode, status, last_verdict
$panel.next_action.kind
$panel.evidence.Count
```

Read `last_verdict` even when `status` is `finished`. A new story can put `author_spec` in `next_action.kind` while the last verdict is still `unverified`. Compare `/rapid usage` with `/session` for the whole session. The run total covers only the observed part of that run.

**Optional exploration.** After committing the booking change, start `/new` and ask `/rapid-explore` to prototype a waiting list. Use `rapid note list --session E001 --json` with the actual exploration ID. The Evidence view shows that exploration's journal. Observing a test file does not prove the test passed. The person chooses the outcome and decides separately whether to keep the prototype worktree.
