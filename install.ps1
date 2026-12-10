$ErrorActionPreference = "Stop"

$RepoUrl = "https://github.com/alyconr/Rapid-OS.git"
$RapidVersion = "v3.11.0"
$InstallDir = Join-Path $HOME ".rapid-os"
$VenvDir = Join-Path $InstallDir ".venv"
$BinDir = Join-Path $InstallDir "bin"

function Assert-LastExit([string]$What) {
    if ($LASTEXITCODE -ne 0) {
        Write-Error "$What failed (exit code $LASTEXITCODE)."
    }
}

$ReleaseKind = if ($RapidVersion -like "*-rc*") { "release candidate" } else { "stable release" }
Write-Host "🚀 Installing Rapid OS $RapidVersion ($ReleaseKind) for Windows..." -ForegroundColor Cyan

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Error "Git is not installed. Please install Git first."
}
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Error "Python is not installed. Please install Python 3.10+ first."
}
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"
if ($LASTEXITCODE -ne 0) {
    Write-Error "Rapid OS needs Python 3.10 or newer (found: $(python --version 2>&1))."
}

if (Test-Path (Join-Path $InstallDir ".git")) {
    Write-Host "🔄 Fetching and checking out Rapid OS $RapidVersion in $InstallDir..."
    git -C $InstallDir fetch --quiet --force --no-tags origin "refs/tags/${RapidVersion}:refs/tags/${RapidVersion}"; Assert-LastExit "git fetch"
    git -C $InstallDir -c advice.detachedHead=false checkout --detach $RapidVersion --quiet; Assert-LastExit "git checkout $RapidVersion"
} elseif (Test-Path $InstallDir) {
    Write-Error "$InstallDir already exists and is not a Git repository. Remove or rename it, or install via 'pip install .'."
} else {
    Write-Host "⬇️ Cloning Rapid OS repository and checking out $RapidVersion..."
    git clone --quiet $RepoUrl $InstallDir; Assert-LastExit "git clone"
    git -C $InstallDir fetch --quiet --force --no-tags origin "refs/tags/${RapidVersion}:refs/tags/${RapidVersion}"; Assert-LastExit "git fetch"
    git -C $InstallDir -c advice.detachedHead=false checkout --detach $RapidVersion --quiet; Assert-LastExit "git checkout $RapidVersion"
}

# Keep the private environment and the launcher folder out of `git status` in the checkout.
$ExcludeFile = Join-Path $InstallDir ".git\info\exclude"
foreach ($Entry in @(".venv/", "bin/")) {
    if (-not ((Test-Path $ExcludeFile) -and (Select-String -Path $ExcludeFile -SimpleMatch -Pattern $Entry -Quiet))) {
        Add-Content -Path $ExcludeFile -Value $Entry
    }
}

# A real rapid.exe on the user PATH, not a PowerShell function: coding harnesses (Claude Code runs
# commands in Git Bash on Windows) and their hooks cannot see functions from a PowerShell profile.
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Host "📦 Creating a private Python environment in $VenvDir..."
    python -m venv $VenvDir; Assert-LastExit "python -m venv"
}

Write-Host "📦 Installing the rapid command..."
& $VenvPython -m pip install --quiet --disable-pip-version-check -e $InstallDir; Assert-LastExit "pip install"

New-Item -ItemType Directory -Path $BinDir -Force | Out-Null
# pip's rapid.exe launcher embeds the path to the environment's python.exe, so a copy runs from
# any folder. Only rapid.exe goes on PATH: the environment's own python.exe never shadows yours.
Copy-Item -Path (Join-Path $VenvDir "Scripts\rapid.exe") -Destination (Join-Path $BinDir "rapid.exe") -Force

$UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
$PathEntries = @()
if ($UserPath) { $PathEntries = $UserPath.Split(";") | Where-Object { $_ } }
if ($PathEntries -notcontains $BinDir) {
    [Environment]::SetEnvironmentVariable("Path", (($PathEntries + $BinDir) -join ";"), "User")
    Write-Host "✅ Added $BinDir to your user PATH." -ForegroundColor Green
}
if (($env:Path.Split(";")) -notcontains $BinDir) {
    $env:Path = "$env:Path;$BinDir"
}

# Installers before v3.1.1 added a 'rapid' function to the PowerShell profile; it would shadow
# rapid.exe in PowerShell, so remove it (with a backup).
$ProfilePath = $PROFILE
if ($ProfilePath -and (Test-Path $ProfilePath) -and (Select-String -Path $ProfilePath -Pattern "^function rapid\b" -Quiet)) {
    Copy-Item -Path $ProfilePath -Destination "$ProfilePath.rapid-os.bak" -Force
    $Kept = Get-Content -Path $ProfilePath | Where-Object { $_ -notmatch "^function rapid\b" -and $_ -ne "# Rapid OS CLI" }
    Set-Content -Path $ProfilePath -Value $Kept
    Write-Host "🧹 Removed the old 'rapid' function from $ProfilePath (backup: $ProfilePath.rapid-os.bak)."
}

$Installed = & (Join-Path $BinDir "rapid.exe") --version; Assert-LastExit "rapid --version"
Write-Host "✅ $Installed installed at $BinDir\rapid.exe" -ForegroundColor Green
Write-Host "👉 Terminals and coding agents that were already open do not see the new PATH: open a new terminal (and restart your agent: claude, codex, cursor...) and check 'rapid --version' there."

# Opt-in, never by default and never without a terminal: /rapid-init and the /rapid-<mode>
# shortcuts in your user-level skills folder, so they work in every project without a per-project
# install. Supported: claude, codex, cursor, antigravity, opencode, pi (VS Code has no user-level folder).
# Only offered when the installed version has `--global` (releases before 3.2.0 do not).
$HasGlobal = (& (Join-Path $BinDir "rapid.exe") shortcuts install --help | Out-String) -match "--global"
$HarnessArgs = @()
if (-not $HasGlobal) {
    # This version has no user-level install: nothing to offer.
} elseif (-not [Console]::IsInputRedirected -and -not [Console]::IsOutputRedirected) {
    $Harnesses = Read-Host "Install /rapid-init and the /rapid-* shortcuts for your coding agents in your home folder (all projects)? Harnesses (comma-separated: claude,codex,cursor,antigravity,opencode,pi) or Enter for none"
    if ($Harnesses -and $Harnesses.Trim()) {
        foreach ($H in ($Harnesses -split "[,\s]+" | Where-Object { $_ })) { $HarnessArgs += @("--harness", $H) }
        & (Join-Path $BinDir "rapid.exe") shortcuts install --global @HarnessArgs
        if ($LASTEXITCODE -ne 0) { Write-Host "WARNING: Could not install the shortcuts; run 'rapid shortcuts install --global $($HarnessArgs -join ' ')' later." }
    }
} else {
    Write-Host "Tip: 'rapid shortcuts install --global --harness claude' installs /rapid-init and the /rapid-* shortcuts for all your projects."
}

# Opt-in third-party extras for the agents chosen above, one question each, never by default and never
# without a terminal: the ponytail skill (a copy bundled with Rapid OS) and the CodeGraph MCP (npm, pinned
# version). Only offered when the installed version has `rapid extras`.
$HasExtras = $HasGlobal -and ((& (Join-Path $BinDir "rapid.exe") extras --help 2>$null | Out-String) -match "ponytail")
if ($HasExtras -and $HarnessArgs.Count -gt 0) {
    $Chosen = (($HarnessArgs | Where-Object { $_ -ne "--harness" }) -join ",")
    $Answer = Read-Host "¿Instalar la skill ponytail para ${Chosen}? [s/N]"
    if ($Answer.Trim() -match "^(s|si|y|yes)$") {
        & (Join-Path $BinDir "rapid.exe") extras install ponytail @HarnessArgs
        if ($LASTEXITCODE -ne 0) { Write-Host "WARNING: Could not install ponytail; run 'rapid extras install ponytail $($HarnessArgs -join ' ')' later." }
    }
    $Answer = Read-Host "¿Instalar CodeGraph (MCP; npm @colbymchenry/codegraph en versión fijada, necesita Node.js) para ${Chosen}? [s/N]"
    if ($Answer.Trim() -match "^(s|si|y|yes)$") {
        & (Join-Path $BinDir "rapid.exe") extras install codegraph @HarnessArgs
        if ($LASTEXITCODE -ne 0) { Write-Host "WARNING: Could not install CodeGraph; run 'rapid extras install codegraph $($HarnessArgs -join ' ')' later." }
    }
} elseif ($HasExtras -and ([Console]::IsInputRedirected -or [Console]::IsOutputRedirected)) {
    Write-Host "Tip: 'rapid extras install ponytail --harness claude' and 'rapid extras install codegraph --harness claude' add the ponytail skill and the CodeGraph MCP (optional)."
}
