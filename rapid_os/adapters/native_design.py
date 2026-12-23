"""Trusted, fixed compiler bridges. No commands, plugins or configuration from a candidate tree."""

import base64
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from rapid_os.domain.design_facts import Fact


def _command(root: Path, language: str) -> list[str]:
    java = language == "java"
    runtime = "java" if java else "node"
    executable = shutil.which(runtime)
    if not executable or Path(executable).resolve().is_relative_to(root):
        raise ValueError(f"{language}: install a trusted {'JDK 17+' if java else 'Node.js'} outside the project.")
    if java:
        return [executable, "--source", "17", str(Path(__file__).with_name("DesignAnalyzer.java").resolve())]
    default = Path.home() / ".rapid-os/tools/node_modules/typescript/lib/typescript.js"
    compiler = Path(os.environ.get("RAPID_TYPESCRIPT", str(default)))
    if not compiler.is_absolute() or not compiler.is_file() or compiler.resolve().is_relative_to(root):
        raise ValueError("Set RAPID_TYPESCRIPT to an absolute, trusted typescript/lib/typescript.js outside the project.")
    return [executable, str(Path(__file__).with_name("design_typescript.cjs").resolve()), str(compiler.resolve())]


def analyze(root: Path, language: str, sources: dict[str, str]) -> dict[str, list[Fact]]:
    """One process per language and batch. Only extensions and encoded text cross the boundary."""
    if not sources:
        return {}
    command = _command(root.resolve(), language)
    paths = sorted(sources)
    payload = "".join(
        Path(p).suffix + ":" + base64.b64encode(sources[p].encode()).decode("ascii") + "\n" for p in paths
    )
    env = {k: v for k, v in os.environ.items() if k.upper() not in {
        "NODE_OPTIONS", "NODE_PATH", "JDK_JAVA_OPTIONS", "JAVA_TOOL_OPTIONS", "_JAVA_OPTIONS", "CLASSPATH",
    }}
    try:
        with tempfile.TemporaryDirectory(prefix="rapid-parser-") as work:
            result = subprocess.run(command, input=payload, cwd=work, env=env, capture_output=True,
                                    timeout=45, encoding="utf-8", errors="replace", check=True)
        facts = {p: [] for p in paths}
        index = 0
        for row in result.stdout.splitlines():
            number, line, kind, name, owner = row.split("\t")
            if int(number) != index or index >= len(paths) or int(line) < 1:
                raise ValueError("unexpected source index")
            if kind == "done":
                index += 1
            elif kind in {"class", "port", "method", "hidden", "function", "import", "call", "error"}:
                facts[paths[index]].append(Fact(kind, int(line), base64.b64decode(name, validate=True).decode(),
                                                base64.b64decode(owner, validate=True).decode()))
            else:
                raise ValueError("unknown analyzer output")
        if index != len(paths):
            raise ValueError("incomplete analyzer output")
        return facts
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        tool = "JDK 17+" if language == "java" else "Node.js and RAPID_TYPESCRIPT"
        raise ValueError(f"{language}: native analysis failed. Check {tool} ({type(exc).__name__}).") from exc
