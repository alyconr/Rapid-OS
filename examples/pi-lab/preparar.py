"""Prepara una copia de trabajo nueva. No inicia Pi ni aprueba acciones."""

import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

LABS = Path(__file__).resolve().parents[1]
# Carpeta inicial, archivo de la aplicación, archivo de pruebas y símbolo que debe encontrar CodeGraph.
CASES = {
    "reservas": ("feature-lab", "booking.py", "test_booking.py", "create_booking"),
    "precios": ("bugfix-lab", "pricer.py", "test_pricer.py", "calculate_total"),
}
MODES = ("feature", "bugfix", "refactor", "hardening", "research", "deploy", "explore")
TEST_COMMAND = "python -m unittest discover -s tests -t ."


def require(ok, message):
    if not ok:
        raise SystemExit(f"ERROR: {message}")


def enter_project(folder: Path) -> str:
    if os.name == "nt":
        quoted = str(folder).replace("'", "''")
        return f"Set-Location -LiteralPath '{quoted}'"
    return f"cd {shlex.quote(str(folder))}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--caso", choices=CASES, default="reservas", help="reservas (Feature) o precios (Bugfix)")
    parser.add_argument("--carpeta", type=Path, help="carpeta nueva del proyecto. Sin ella se crea una temporal")
    parser.add_argument("--idioma", choices=("en", "es"),
                        help="idioma de este proyecto. Sin él se conserva el tuyo, inglés si no lo cambiaste")
    options = parser.parse_args()
    lab, app, app_tests, symbol = CASES[options.caso]
    starter = LABS / lab / "starter"
    scripts = Path(sys.executable).parent
    env = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1", CODEGRAPH_TELEMETRY="0")
    env["PATH"] = str(scripts) + os.pathsep + env["PATH"]
    env.pop("RAPID_LANG", None)
    rapid = scripts / ("rapid.exe" if os.name == "nt" else "rapid")
    require(rapid.is_file(), "Ejecuta este archivo con el Python del entorno de Rapid OS.")
    graph = shutil.which("codegraph.cmd" if os.name == "nt" else "codegraph")
    require(graph and shutil.which("pi.cmd" if os.name == "nt" else "pi"), "Falta Pi o CodeGraph en PATH.")
    if options.carpeta:
        folder = options.carpeta.expanduser().resolve()
        require(not folder.exists(), f"Usa una carpeta nueva. Ya existe {folder}")
        inside = next((p for p in folder.parents if (p / ".git").exists()), None)
        require(inside is None, f"Elige una carpeta fuera del repositorio {inside}")
        folder.mkdir(parents=True)
    else:
        folder = Path(tempfile.mkdtemp(prefix=f"rapid-pi-{options.caso}-"))
    print(f"Proyecto nuevo en {folder}", flush=True)

    def run(*args, **overrides):
        result = subprocess.run(
            args, cwd=folder, env={**env, **overrides}, capture_output=True, encoding="utf-8"
        )
        require(result.returncode == 0, f"{args}\n{result.stdout}\n{result.stderr}")
        return result.stdout.strip()

    def query(*args, **overrides):
        return json.loads(run(rapid, *args, "--json", **overrides))

    require("--full" in run(rapid, "status", "--help"), "Este Rapid no incluye la interfaz de Pi.")
    extras = query("extras", "list", "--harness", "pi")
    states = {e["extra"]: e["state"] for e in extras["entries"] if e["harness"] == "pi"}
    require(states.get("ponytail") == "installed" and states.get("codegraph") == "registered"
            and extras["codegraph"]["cli"] == "installed", f"Comprueba los extras de Pi: {states}")
    print(f"OK  {run(rapid, '--version')} | Ponytail instalado | CodeGraph registrado para Pi")

    run("git", "init", "-q", "-b", "main")
    (folder / ".gitignore").write_text(
        "__pycache__/\n*.pyc\n.codegraph/\n.rapid-os/*.bak\n", encoding="utf-8"
    )
    (folder / "tests").mkdir()
    for relative in (app, f"tests/{app_tests}"):
        shutil.copyfile(starter / relative, folder / relative)
    (folder / "tests/__init__.py").touch()
    if options.caso == "precios":
        # El ejemplo trae una prueba que fija el error y otra que falla. Se quitan para que el agente
        # escriba la suya y no tenga que cambiar una prueba original al corregirlo.
        file = folder / "tests" / app_tests
        text = file.read_text(encoding="utf-8")
        file.write_text(text[:text.index("    def test_defect_characterization")].rstrip() + "\n\n"
                        + text[text.index("if __name__"):], encoding="utf-8")
    run(*TEST_COMMAND.split())
    print("OK  Pruebas originales antes de inicializar Rapid")
    run(rapid, "init", "--yes", "--agents", "pi", "--archetype", "mvp", "--skip-docs",
        "--shortcuts", "--hooks", "--test-command", TEST_COMMAND,
        **({"RAPID_LANG": options.idioma} if options.idioma else {}))
    if options.idioma:
        run(rapid, "config", "language", options.idioma, "--project")
    query("pi", "ui", "install")
    ui = query("pi", "ui", "status")
    require(ui["files"] and all(f["state"] == "installed" for f in ui["files"]),
            "Revisa rapid pi ui status --json.")
    require((folder / ".pi/extensions/rapid-os.ts").is_file(), "Faltan los hooks de Rapid.")
    require((folder / ".pi/extensions/rapid-os-ui/index.ts").is_file(), "Falta la interfaz de Pi.")
    rules = (folder / "AGENTS.md").read_text(encoding="utf-8").lower()
    require("codegraph_explore" in rules and "ponytail" in rules, "Revisa AGENTS.md.")
    require((folder / ".codegraph").is_dir(), "Rapid no pudo inicializar el índice local.")
    require(app in run(graph, "explore", symbol), f"CodeGraph no encontró {app}.")
    print("OK  Hooks e interfaz independientes | AGENTS.md | CodeGraph encuentra " + symbol)

    require(query("next")["action"]["kind"] == "author_spec", "Revisa rapid next --json.")
    for mode in MODES:
        require((folder / f".pi/prompts/rapid-{mode}.md").is_file(), f"Falta /rapid-{mode}.")
        args = ("explore", "status") if mode == "explore" else ("start", mode)
        action = query(*args, RAPID_HARNESS="pi")["action"]
        instructions = str(action["instructions"]).lower()
        require(action["kind"] == ("explore" if mode == "explore" else "author_spec")
                and "codegraph" in instructions and "ponytail" in instructions,
                f"Revisa las instrucciones de {mode}.")
        print(f"OK  /rapid-{mode} con referencias a ambos extras")
    for lang in ("en", "es"):
        state = query("status", "--full", RAPID_LANG=lang)
        require(state["language"] == lang and state["run"] is None, f"Revisa el estado en {lang}.")
    language = query("status", "--full")["language"]
    require(options.idioma in (None, language), "No se guardó el idioma del proyecto.")
    # La detección del proyecto puede generar project.json al pedir las instrucciones.
    run("git", "add", "--all")
    run("git", "-c", "user.name=Rapid Pi Lab", "-c", "user.email=lab@example.invalid",
        "-c", "commit.gpgsign=false", "commit", "-qm", f"Estado inicial del laboratorio de {options.caso}")
    require(not run("git", "status", "--porcelain"), "El proyecto contiene cambios tras la preparación.")
    print(f"OK  Inglés y español | Idioma del proyecto: {language} | Git limpio y sin ejecución activa")
    print(enter_project(folder))


if __name__ == "__main__":
    main()
