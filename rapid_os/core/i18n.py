"""The language of what Rapid OS prints: English by default, Spanish on request.

Messages are written in English in the code and passed through `tr()`: the English text is the key of the
Spanish catalog (`rapid_os.i18n.es`). The language comes from, first match wins:

1. the `RAPID_LANG` environment variable (`en`, `es`, `es_ES.UTF-8`...);
2. `"language"` in the project's `.rapid-os/config.json`;
3. `"language"` in the user configuration (`rapid config language es`);
4. English.

A value that is not a supported language is ignored; a message without a translation is printed in English.
What Rapid OS writes under `.rapid-os/` does not go through `tr()`: it is the same whoever runs the command.
"""

import json
import os
import sys
from pathlib import Path

DEFAULT_LANGUAGE = "en"
SUPPORTED_LANGUAGES = ("en", "es")
LANGUAGE_ENV = "RAPID_LANG"
CONFIG_HOME_ENV = "RAPID_CONFIG_HOME"

SOURCE_ENV = "env"
SOURCE_PROJECT = "project"
SOURCE_USER = "user"
SOURCE_DEFAULT = "default"

_resolved: tuple[str, str] | None = None


def normalize_language(value) -> str | None:
    """`es`, `ES`, `es_ES.UTF-8`, `es-MX` -> `es`; anything that is not a supported language -> None."""
    if not isinstance(value, str):
        return None
    code = value.strip().lower().replace("-", "_").split(".", 1)[0].split("_", 1)[0]
    return code if code in SUPPORTED_LANGUAGES else None


def user_config_dir() -> Path:
    """Where the user configuration lives: `RAPID_CONFIG_HOME`, `%APPDATA%\\rapid-os` or `~/.config/rapid-os`."""
    override = os.environ.get(CONFIG_HOME_ENV)
    if override:
        return Path(override)
    if sys.platform == "win32" and os.environ.get("APPDATA"):
        return Path(os.environ["APPDATA"]) / "rapid-os"
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "rapid-os"


def user_config_file() -> Path:
    return user_config_dir() / "config.json"


def project_config_file() -> Path:
    return Path.cwd() / ".rapid-os" / "config.json"


def _read_json(path: Path) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def resolve_language() -> tuple[str, str]:
    """The language in effect and where it came from (`env`, `project`, `user` or `default`)."""
    from_env = normalize_language(os.environ.get(LANGUAGE_ENV))
    if from_env:
        return from_env, SOURCE_ENV
    from_project = normalize_language(_read_json(project_config_file()).get("language"))
    if from_project:
        return from_project, SOURCE_PROJECT
    from_user = normalize_language(_read_json(user_config_file()).get("language"))
    if from_user:
        return from_user, SOURCE_USER
    return DEFAULT_LANGUAGE, SOURCE_DEFAULT


def current_language() -> str:
    """The language in effect, resolved once per process."""
    global _resolved
    if _resolved is None:
        _resolved = resolve_language()
    return _resolved[0]


def reset_language_cache() -> None:
    """Forget the resolved language (tests, and `rapid config language` after it writes a new value)."""
    global _resolved
    _resolved = None


def _catalog(language: str) -> dict:
    if language == "es":
        from rapid_os.i18n.es import MESSAGES

        return MESSAGES
    return {}


def tr(message: str, language: str | None = None) -> str:
    """`message` (English) in `language`, or in the language in effect; English when there is no translation."""
    return _catalog(language or current_language()).get(message, message)


def N_(message: str) -> str:
    """Marks an English message for the catalog without translating it yet (module constants)."""
    return message
