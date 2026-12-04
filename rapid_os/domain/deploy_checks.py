"""Pure checks of deployment artifacts: text in, problems out. `rapid deploy verify` runs them on the files of a run.

Each function returns a list of problems (empty: the check passes). None reads files or runs tools."""

from __future__ import annotations

import re

PLACEHOLDER = re.compile(r"<<[A-Z0-9_]+>>")
USES = re.compile(r"^[\s-]*uses:\s*(\S+)(.*)$", re.M)
PINNED = re.compile(r"^[^@\s]+@[0-9a-f]{40}$")
VERSION_COMMENT = re.compile(r"^\s*#\s*v?\d+(\.\d+)*\s*$")
# Literals that are credentials in any file: a cloud key, a private key, a GitHub or Slack token.
SECRET_PATTERNS = (
    ("clave de acceso de AWS", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("clave privada", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("token de GitHub", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("token de Slack", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("clave de cuenta de servicio de Google", re.compile(r'"private_key"\s*:\s*"-----BEGIN')),
)
# How each CI system asks a person before production.
APPROVAL_PATTERNS = {
    "github-actions": (re.compile(r"^\s*environment:\s*(name:\s*)?['\"]?production['\"]?\s*$", re.M),
                       "un job con `environment: production` (con revisores obligatorios en GitHub)"),
    "gitlab-ci": (re.compile(r"^\s*when:\s*manual\s*$", re.M), "un job de producción con `when: manual`"),
    "jenkins": (re.compile(r"\binput\b"), "un paso `input` antes de producción"),
}
COMMENT_PREFIXES = ("#", "//")


def leftover_placeholders(text: str) -> list[str]:
    """`<<NAME>>` still in a line that is not a comment ("line N: <<NAME>>"). Comments may keep them as hints."""
    problems = []
    for number, line in enumerate(text.splitlines(), start=1):
        if line.lstrip().startswith(COMMENT_PREFIXES):
            continue
        for match in PLACEHOLDER.finditer(line):
            problems.append(f"línea {number}: {match.group(0)}")
    return problems


def unpinned_actions(text: str) -> list[str]:
    """Every `uses:` of a GitHub workflow must name a 40-character commit SHA and its version in a comment."""
    problems = []
    for match in USES.finditer(text):
        target, comment = match.group(1), match.group(2)
        if target.startswith(("./", "docker://")):
            continue
        if not PINNED.match(target):
            problems.append(f"{target} no está fijada a un SHA de 40 caracteres")
        elif not VERSION_COMMENT.match(comment):
            problems.append(f"{target} no lleva su versión en un comentario (# vX.Y.Z)")
    return problems


def dockerfile_problems(text: str) -> list[str]:
    """A non-root `USER` in the final stage and a `HEALTHCHECK`."""
    final_stage = re.split(r"^\s*FROM\s", text, flags=re.M | re.I)[-1]
    users = re.findall(r"^\s*USER\s+(\S+)", final_stage, flags=re.M | re.I)
    problems = []
    if not users:
        problems.append("la imagen final corre como root: falta `USER` con un usuario sin privilegios")
    elif users[-1].split(":")[0] in ("root", "0"):
        problems.append(f"la imagen final corre como root (`USER {users[-1]}`)")
    if not re.search(r"^\s*HEALTHCHECK\s", text, flags=re.M | re.I):
        problems.append("falta `HEALTHCHECK`")
    return problems


def missing_production_approval(ci: str, text: str) -> list[str]:
    pattern = APPROVAL_PATTERNS.get(ci)
    if pattern is None or pattern[0].search(text):
        return []
    return [f"producción se despliega sin aprobación manual: falta {pattern[1]}"]


def secret_literals(text: str) -> list[str]:
    problems = []
    for number, line in enumerate(text.splitlines(), start=1):
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(line):
                problems.append(f"línea {number}: parece una {label}")
    return problems


def toml_problems(text: str) -> list[str]:
    """The file parses as TOML (stdlib from Python 3.11, `tomli` on 3.10; without either, nothing is said)."""
    try:
        import tomllib as toml  # type: ignore[import-not-found]
    except ModuleNotFoundError:  # Python 3.10
        try:
            import tomli as toml  # type: ignore[import-not-found,no-redef]
        except ModuleNotFoundError:
            return []
    try:
        toml.loads(text)
    except Exception as exc:  # tomllib.TOMLDecodeError
        return [f"no es TOML válido: {exc}"]
    return []
