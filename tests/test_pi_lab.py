"""Check the Pi lab in the same shell used in the platform's instructions."""

import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SHELL = "zsh" if sys.platform == "darwin" else "bash"


class PiLabTests(unittest.TestCase):
    def test_enter_project_handles_shell_metacharacters(self):
        enter = runpy.run_path(str(ROOT / "examples/pi-lab/preparar.py"))["enter_project"]
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "Ana's $lab [1]"
            project.mkdir()
            (project / "booking.py").touch()
            if os.name == "nt":
                cmd = ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                       enter(project) + "\nif (!(Test-Path -LiteralPath (Join-Path $PWD 'booking.py'))) { exit 1 }"]
            else:
                cmd = [SHELL, "-c", enter(project) + " && test -f ./booking.py"]
            subprocess.run(cmd, cwd=tmp, check=True)

    @unittest.skipIf(os.name == "nt", "Bash on Linux and Zsh on macOS")
    def test_shell_syntax_in_both_languages(self):
        for docs in ("docs", "website/i18n/es/docusaurus-plugin-content-docs/current"):
            for page in ("integrations/pi.md", "tutorials/pi-lab.md"):
                with self.subTest(docs=docs, page=page):
                    text = (ROOT / docs / page).read_text(encoding="utf-8")
                    blocks = re.findall(r"^```(?:bash|sh)\n(.*?)^```", text, re.M | re.S)
                    self.assertTrue(blocks)
                    for block in blocks:
                        subprocess.run([SHELL, "-n"], input=block, text=True, check=True)
