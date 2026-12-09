"""Turn the test strength check (ruleset 5, RAPID1467) off for tests that are about something else.

Their runs change code with tests that were never meant to fail without it; tests/test_test_strength.py covers
the check itself. Call it after `rapid init` and before `rapid start`: the run records the setting in its contract.
"""

import json
from pathlib import Path


def without_test_strength(project_root: Path | str) -> None:
    config_path = Path(project_root) / ".rapid-os" / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8")) if config_path.is_file() else {}
    config["test_strength"] = False
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")


def strength_off_after_init(rapid):
    """Wrap a test module's `rapid(cwd, *argv, ...)` helper: every `rapid init` it runs turns the check off."""

    def run(cwd, *argv, **kwargs):
        result = rapid(cwd, *argv, **kwargs)
        if argv and argv[0] == "init" and result.returncode == 0:
            without_test_strength(cwd)
        return result

    return run
