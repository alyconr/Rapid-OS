"""Refresh the bundled copy of ponytail (templates/extras/ponytail/) from a clone at a given commit.

Usage: python scripts/update_ponytail.py <path-to-ponytail-clone>

Standard library only. It copies skills/<name>/SKILL.md to templates/extras/ponytail/<name>.md and the
LICENSE to LICENSE.md, with LF line endings, and rewrites UPSTREAM.json (commit, date, sha256 of each file).
Check out the commit you want in the clone first; review the diff before committing it.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

REPO_URL = "https://github.com/DietrichGebert/ponytail"
SKILLS = ("ponytail", "ponytail-audit", "ponytail-debt", "ponytail-gain", "ponytail-help", "ponytail-review")
TARGET = Path(__file__).resolve().parents[1] / "templates" / "extras" / "ponytail"


def _lf(path: Path) -> str:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    clone = Path(argv[1])
    head = subprocess.run(
        ["git", "-C", str(clone), "log", "-1", "--format=%H %cI"], check=True, capture_output=True, text=True
    ).stdout.split()
    sources = {f"{name}.md": clone / "skills" / name / "SKILL.md" for name in SKILLS}
    sources["LICENSE.md"] = clone / "LICENSE"
    files = {}
    for target_name, source in sources.items():
        text = _lf(source)
        (TARGET / target_name).write_bytes(text.encode("utf-8"))
        files[target_name] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    upstream = {"repo": REPO_URL, "commit": head[0], "date": head[1], "license": "MIT", "files": files}
    (TARGET / "UPSTREAM.json").write_bytes((json.dumps(upstream, indent=2) + "\n").encode("utf-8"))
    print(f"ponytail {head[0][:12]} -> {TARGET}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
