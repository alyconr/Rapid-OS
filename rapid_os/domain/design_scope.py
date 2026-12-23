"""Project-relative source scopes. A single star never crosses a directory boundary."""

from fnmatch import fnmatchcase
import re


_JS = (".js", ".jsx", ".mjs", ".cjs")
EXTENSIONS = {"python": (".py",), "javascript": _JS, "typescript": (".ts", ".tsx", ".mts", ".cts", *_JS),
              "java": (".java",)}


def validate_scope(scope: str, class_pattern: str) -> None:
    parts = scope.split("/")
    if any(not re.fullmatch(r"[\w*?-][\w.*?-]*", p) or ("**" in p and p != "**")
           or p in ("node_modules", "__pycache__") for p in parts):
        raise ValueError("scope must be a relative path using /, * and whole ** segments.")
    if class_pattern and not re.fullmatch(r"[\w*?]+", class_pattern):
        raise ValueError("class_pattern must be a class name or a pattern using * and ?.")


def matches_scope(scope: str, path: str, *, language: str = "", directory: bool = False) -> bool:
    """Return whether a file matches, or a directory may contain a match. Plain folders recurse."""
    suffixes = EXTENSIONS[language or "python"]
    pattern = scope.split("/")
    if not any(c in pattern[-1] for c in "*?") and not scope.endswith(suffixes):
        pattern.append("**")
    parts = path.split("/")
    if not directory and not path.endswith(suffixes):
        return False
    if any(p.startswith(".") or p in ("node_modules", "__pycache__") for p in parts[:-1]):
        return False
    # Positions in the pattern reachable after each path component. ** can consume zero or more.
    positions = {0}
    for part in parts:
        next_positions = set()
        for index in positions:
            while index < len(pattern) and pattern[index] == "**":
                next_positions.add(index)
                index += 1
            if index < len(pattern) and fnmatchcase(part, pattern[index]):
                next_positions.add(index + 1)
        positions = next_positions
        if not positions:
            return False
    if directory:
        return any(i < len(pattern) for i in positions)
    return any(all(p == "**" for p in pattern[i:]) for i in positions)
