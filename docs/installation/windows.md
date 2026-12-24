---
title: Install on Windows
description: Step-by-step guide to installing and configuring Rapid OS on Windows 10 and 11 with PowerShell.
---

# Install on Windows

This guide covers installing Rapid OS on Windows 10 and Windows 11 with PowerShell.

## 1. Windows prerequisites

Make sure Python and Git are installed and available on your system `PATH`:

1. **Python 3.10+:** Download it from [python.org](https://www.python.org/downloads/windows/). Select **Add python.exe to PATH** during installation.
2. **Git for Windows:** Download it from [git-scm.com](https://git-scm.com/download/win).
3. **PowerShell:** Open Windows PowerShell or PowerShell 7.

Verify in your console:

```powershell
python --version
git --version
```

## 2. Method A: PowerShell installer (recommended)

The official installer downloads the repository to `$HOME\.rapid-os`, pins stable version `v3.18.0`, and installs a `rapid.exe` executable on your user PATH:

```powershell
irm https://raw.githubusercontent.com/alyconr/Rapid-OS/v3.18.0/install.ps1 | iex
```

### What does this script do?
1. Checks that `git` and `python` (3.10+) are available.
2. Clones the official repository into `$HOME\.rapid-os`.
3. Checks out stable version `v3.18.0`.
4. Creates a dedicated Python environment in `$HOME\.rapid-os\.venv` and installs Rapid OS into it.
5. Copies `rapid.exe` to `$HOME\.rapid-os\bin` and adds that directory to your user PATH. Only `rapid.exe` is added; the environment's `python.exe` does not replace yours.
6. Removes a `rapid` function left in `$PROFILE` by an older installer, saving a `.rapid-os.bak` copy.
7. Open a new PowerShell window so it picks up the updated PATH.

:::note Global shortcuts (since 3.2.0)
At the end, the installer asks which agents should receive shortcuts in your user directory. Enter yours (for example, `claude`) to make `/rapid-init`, `/rapid-feature`, and the other shortcuts available in every project. This is equivalent to `rapid shortcuts install --global --harness <id>`. The prompt appears only when the installed `rapid` supports `--global` and the terminal is interactive; nothing is installed without your response. Versions before 3.2.0 do not support `--global`, so they do not prompt; with them, install shortcuts in each project with `rapid init --shortcuts` instead.
:::

:::note Third-party extras (since 3.2.0)
If you named any agents for the shortcuts, the installer then asks, one at a time and with `[s/N]`, whether to install the **ponytail** skill and the **CodeGraph** MCP for them. Only `s` installs; without a terminal nothing is installed. CodeGraph needs Node.js and is installed with npm at a pinned version. In a configured project, `rapid setup finish` picks up installed extras, updates the agent rules and prepares the local CodeGraph index. See [Third-party extras](../guides/extras.md).
:::

:::warning Shortcuts and hooks need `rapid` on PATH
Claude Code runs shortcut and hook commands in Git Bash, not PowerShell. `rapid` must therefore be an executable on PATH: a PowerShell function or a command in a virtual environment activated only in your terminal is not visible to the agent. The installer (Method A) and `pipx` handle this. Check inside Claude Code with `! which rapid`.
:::

:::tip PowerShell execution policy
If PowerShell reports `Running scripts is disabled on this system`, adjust the execution policy for the current user:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```
:::

## 3. Method B: Install in a Python virtual environment (`venv`)

With this method, `rapid` is available only while the environment is activated. For shortcuts and hooks with your agent, use Method A or `pipx install git+https://github.com/alyconr/Rapid-OS.git@v3.18.0`.

```powershell
# 1. Create the virtual environment
python -m venv rapid-env

# 2. Activate the environment
.\rapid-env\Scripts\Activate.ps1

# 3. Install the stable version from GitHub
python -m pip install git+https://github.com/alyconr/Rapid-OS.git@v3.18.0

# 4. Verify
rapid --version
```

## 4. Method C: Install from source (development)

To work on the development `main` branch or contribute to Rapid OS:

```powershell
git clone https://github.com/alyconr/Rapid-OS.git
cd Rapid-OS
python -m pip install -e .
python rapid.py guide
```

## 5. Verify

Check that the commands respond:
```powershell
rapid --version
rapid doctor
```

Continue to [Detailed installation verification](./verification.md).

## 6. Line endings in git {#line-endings-in-git}

Rapid OS verifies evidence byte by byte. Git for Windows comes with `core.autocrlf=true`, which changes line endings in both directions: `git add` stores LF for a file that has some CRLF, and a checkout turns LF into CRLF. Without protection, `rapid evidence verify`, `rapid eval show`, and `rapid validate` fail in a clone with `RAPID1205` and `RAPID1223`.

`rapid setup finish` and `rapid init` add this rule to `.gitattributes`, in a managed block that leaves the rest of the file alone. Commit the file together with `.rapid-os/`:

```text
# RAPID-OS:BEGIN
.rapid-os/** -text
# RAPID-OS:END
```

`rapid doctor` warns with `RAPID1436` when the rule is missing. Run `rapid setup finish` to add it; a `.rapid-os/** -text` line you wrote yourself outside the block also counts, and Rapid OS does not add the block again. If `.rapid-os/` is already committed:

- **In the copy where `rapid evidence verify` passes** (it holds the bytes Rapid OS wrote): add the rule, run `git add --renormalize .rapid-os/`, and commit.
- **In a clone that already fails:** do not renormalize, because it would store the converted bytes. Bring `.rapid-os/` from the good copy.

Verification stays strict: it does not accept a converted file. With mixed line endings the original cannot be rebuilt from the converted one, so `RAPID1437` names the probable cause without trying to prove it.

## 7. Sending specs and documents from PowerShell {#text-from-powershell}

Windows PowerShell 5.1 converts to ASCII whatever it pipes to a native program such as `rapid`: accents and `ñ` arrive as `?` (`creación` becomes `creaci?n`, and the spec id `reserva-p-blica` instead of `reserva-publica`). Rapid OS cannot recover the text, so it refuses it with `RAPID1415` and writes nothing: `rapid start <mode> --spec-file -`, `rapid spec create`, `rapid spec revise`, and `rapid setup doc --source drafted`.

Send specs and documents through a temporary UTF-8 file outside `.rapid-os`:

```powershell
$spec | Set-Content -Encoding utf8 $env:TEMP\rapid-spec.json
rapid start feature --spec-file $env:TEMP\rapid-spec.json

$doc | Set-Content -Encoding utf8 $env:TEMP\rapid-business.md
rapid setup doc business --source drafted --file $env:TEMP\rapid-business.md
```

`Set-Content -Encoding utf8` writes a BOM in 5.1; Rapid OS accepts it. In bash or zsh (Git Bash, WSL, macOS, Linux) stdin with a heredoc is fine. The `/rapid-<mode>` and `/rapid-init` shortcuts tell the agent the same rule, and when a command answers `RAPID1415` the agent rewrites the text to a file instead of piping it again.

## 8. Start using shortcuts

If you selected your agent in the installer's final prompt, open it in your project folder and enter:
```text
/rapid-init
```

If you skipped the prompt, run `rapid shortcuts install --global --harness claude` once (replace `claude` with your agent). With VS Code, a version before 3.2.0, or if you want to version shortcuts with the repository, install them at the project root:
```powershell
rapid init --shortcuts
```

Then enter `/rapid-feature <goal>` in your agent. See the [shortcuts guide](../guides/shortcuts.md) and [Getting Started](../getting-started.md).
