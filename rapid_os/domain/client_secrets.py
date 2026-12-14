"""API keys where a client can read them (RAPID1463). Pure: the caller reads the files.

A web, desktop or mobile client ships its code and its public variables to every user: a key there is a
key anyone can use. Two things are looked for:

- a public variable (`NEXT_PUBLIC_`, `VITE_`, `EXPO_PUBLIC_`, `NUXT_PUBLIC_`, `PUBLIC_`, `REACT_APP_`)
  whose name says it is a secret (`KEY`, `SECRET`, `TOKEN`, `PASSWORD`, `PRIVATE`), except the keys that
  are public by design (Supabase's publishable or anon key, Firebase's web config, Stripe's publishable
  key, a reCAPTCHA site key), in an `.env*` file or in the client's code;
- a value with the shape of a known secret key (OpenAI, Anthropic, Stripe, AWS, GitHub, Slack) in the
  client's code.

It is a heuristic: it reports what it sees, with the file and the line, and never reads a value out.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable
from rapid_os.core.i18n import tr

CLIENT_SECRET_CODE = "RAPID1463"
PUBLIC_PREFIXES = ("NEXT_PUBLIC_", "VITE_", "EXPO_PUBLIC_", "NUXT_PUBLIC_", "PUBLIC_", "REACT_APP_")
SECRET_WORDS = ("KEY", "SECRET", "TOKEN", "PASSWORD", "PRIVATE")
# Public by design: they identify the project and the provider's rules protect the data.
PUBLIC_BY_DESIGN = ("PUBLISHABLE", "ANON_KEY", "FIREBASE", "SITE_KEY", "VAPID_PUBLIC", "PUBLIC_KEY")
# The code of a client: what a bundler or an app build ships.
CLIENT_SUFFIXES = (
    ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".vue", ".svelte", ".astro", ".dart", ".kt", ".swift",
)
SKIPPED_DIRS = frozenset({
    "node_modules", ".git", "dist", "build", ".next", ".nuxt", ".svelte-kit", ".output", ".dart_tool",
    "Pods", ".gradle", "coverage", ".expo", ".rapid-os", "vendor",
})
_PUBLIC_NAME = re.compile(
    r"\b((?:" + "|".join(re.escape(p) for p in PUBLIC_PREFIXES) + r")[A-Z0-9_]+)\b"
)
# The shapes of secret keys; Google's `AIza...` is left out on purpose (Firebase's web key has it and is public).
KEY_PATTERNS = (
    ("Anthropic", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}")),
    ("OpenAI", re.compile(r"\bsk-(?!ant-)(?:proj-)?[A-Za-z0-9_-]{20,}")),
    ("Stripe", re.compile(r"\b(?:sk|rk)_live_[A-Za-z0-9]{16,}")),
    ("AWS", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GitHub", re.compile(r"\b(?:ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{40,})")),
    ("Slack", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
)


@dataclass(frozen=True)
class ClientSecret:
    path: str
    line: int
    what: str  # the variable's name, or the provider of the key (never the value)

    def message(self) -> str:
        if self.what.startswith(PUBLIC_PREFIXES):
            return tr("{path}:{line}: {what} is a public variable and its name says it is a secret").format(path=self.path, line=self.line, what=self.what)
        return tr("{path}:{line}: it looks like a secret key of {what} in client code").format(path=self.path, line=self.line, what=self.what)


def is_env_file(name: str) -> bool:
    return name == ".env" or name.startswith(".env.")


def _secret_public_name(name: str) -> bool:
    rest = name.upper()
    return any(word in rest for word in SECRET_WORDS) and not any(word in rest for word in PUBLIC_BY_DESIGN)


def scan_env(path: str, text: str) -> list[ClientSecret]:
    """The public variables of an `.env*` file whose name says they are a secret."""
    found = []
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        name = stripped.split("=", 1)[0].strip()
        if name.startswith("export "):
            name = name[len("export "):].strip()
        if name.startswith(PUBLIC_PREFIXES) and _secret_public_name(name):
            found.append(ClientSecret(path, number, name))
    return found


def scan_client_code(path: str, text: str) -> list[ClientSecret]:
    """Secret public variables named in the code of a client, and values shaped like a secret key."""
    found: list[ClientSecret] = []
    for number, line in enumerate(text.splitlines(), start=1):
        for match in _PUBLIC_NAME.finditer(line):
            if _secret_public_name(match.group(1)):
                found.append(ClientSecret(path, number, match.group(1)))
        for provider, pattern in KEY_PATTERNS:
            if pattern.search(line):
                found.append(ClientSecret(path, number, provider))
    return found


def is_client_source(path: str) -> bool:
    parts = path.split("/")
    return path.endswith(CLIENT_SUFFIXES) and not any(part in SKIPPED_DIRS for part in parts[:-1])


def dedupe(items: Iterable[ClientSecret]) -> list[ClientSecret]:
    seen: set[tuple[str, int, str]] = set()
    unique = []
    for item in items:
        key = (item.path, item.line, item.what)
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique
