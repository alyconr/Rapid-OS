"""`rapid arch check` for a stack with no imports to read: it asks the stack's own tool.

Ruby on Rails loads its code by convention, so there is nothing in the source text for a static
reader. Its rule delegates to packwerk (`bin/packwerk check`). When packwerk is not there the check
does not pass: a gate that cannot look must not look satisfied.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from rapid_os.core.i18n import N_, tr

# Shown through tr() (the error code stays first).
PACKWERK_MISSING = N_(
    "RAPID1420 packwerk is not available: Ruby on Rails has no imports to read and the rule delegates to "
    "`bin/packwerk check`. Install it (`bundle add packwerk --group development && bundle binstub packwerk`) "
    "and run `rapid arch check` again; until then the gate is not satisfied."
)
SUPPORTED_DELEGATES = ("packwerk",)


@dataclass(frozen=True)
class DelegateResult:
    ok: bool
    output: str
    missing: bool = False


def run_delegate(delegate: str, project_root: Path | str) -> DelegateResult:
    root = Path(project_root)
    if delegate != "packwerk":
        return DelegateResult(False, tr("RAPID1420 unknown delegated tool: {delegate}.").format(delegate=delegate), missing=True)
    binstub = root / "bin" / "packwerk"
    if binstub.is_file():
        command = ["ruby", str(binstub), "check"] if os.name == "nt" else [str(binstub), "check"]
        if os.name == "nt" and shutil.which("ruby") is None:
            return DelegateResult(False, tr(PACKWERK_MISSING), missing=True)
    elif shutil.which("packwerk"):
        command = ["packwerk", "check"]
    else:
        return DelegateResult(False, tr(PACKWERK_MISSING), missing=True)
    try:
        proc = subprocess.run(
            command, cwd=str(root), capture_output=True, text=True, encoding="utf-8", errors="replace",
            check=False, shell=False, timeout=600,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return DelegateResult(False, tr("RAPID1420 could not run packwerk: {exc}").format(exc=exc), missing=True)
    output = "\n".join(part for part in (proc.stdout.strip(), proc.stderr.strip()) if part)
    return DelegateResult(proc.returncode == 0, output)
