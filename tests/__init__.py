"""Rapid OS test package."""

import os
import shutil
import sys
import tempfile


sys.dont_write_bytecode = True

# H-82: the CLI subprocesses of the suite must not take the harness of whoever runs it (Claude Code, Codex): this
# turns off only the harness detection from the process tree (step 3b of detect_harness). The RAPID1310 barrier
# of approve and the other person-only decisions does not read it. Tests that exercise the tree inject it.
os.environ["RAPID_HARNESS_FROM_ANCESTRY"] = "0"


# The language of the output: the suite runs in English and never reads the user configuration of whoever runs
# it (`rapid config language`). Tests of the Spanish output set RAPID_LANG=es themselves.
os.environ["RAPID_LANG"] = "en"
os.environ["RAPID_CONFIG_HOME"] = tempfile.mkdtemp(prefix="rapid-config-")

# The suite never runs the CodeGraph of whoever runs it: `rapid init` would index every temporary project with it
# and, on Windows, its open database blocks the cleanup. Tests that need the CLI inject their own. A folder that
# also holds git, node or python stays on PATH.
os.environ["PATH"] = os.pathsep.join(
    folder for folder in os.environ.get("PATH", "").split(os.pathsep)
    if not shutil.which("codegraph", path=folder)
    or any(shutil.which(tool, path=folder) for tool in ("git", "node", "python"))
)
