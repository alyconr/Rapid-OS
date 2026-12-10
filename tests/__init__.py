"""Rapid OS test package."""

import os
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
