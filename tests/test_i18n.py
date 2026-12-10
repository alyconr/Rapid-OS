"""The language of the output: English by default, Spanish on request (`rapid config language`, RAPID_LANG)."""

import ast
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from rapid_os.core import i18n
from rapid_os.i18n.es import MESSAGES
from rapid_os.orchestration.deploy import DEPLOY_TEXT_KEYS
from rapid_os.orchestration.playbooks import UNTRANSLATED_SPEC_KEYS

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "rapid_os"
PLACEHOLDER = re.compile(r"(?<!\{)\{([A-Za-z_][A-Za-z0-9_]*)[^{}]*\}")


def catalog_msgids():
    """Every literal passed to tr() or N_() in the package, with the file and line it is in."""
    found = {}
    for path in PACKAGE.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id in ("tr", "N_")
                and node.args
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)
            ):
                found.setdefault(node.args[0].value, f"{path.relative_to(ROOT)}:{node.lineno}")
    for msgid, where in template_msgids().items():
        found.setdefault(msgid, where)
    return found


def template_msgids():
    """The catalog texts that are shown through tr(): the stack questions, the descriptions of the stacks and
    the texts of the mode playbooks (except the values under UNTRANSLATED_SPEC_KEYS), the texts of the deploy
    data (the values under DEPLOY_TEXT_KEYS and the labels of the needs) and the title and questions of each
    onboarding document.

    Of a stack: `summary`, `fits`, `avoid_if`, every factor except `hosting_fit` (values the code reads) and
    the `notes` and `schema_validation` of its data access options. Names are not translated."""
    templates = ROOT / "templates"
    found = {}
    questions = json.loads((templates / "setup" / "stack-questions.json").read_text(encoding="utf-8"))
    for question in questions["questions"]:
        found.setdefault(question["text"], f"stack-questions.json:{question['id']}")
    for path in sorted((templates / "stacks").rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        where = str(path.relative_to(ROOT))
        texts = [data.get("summary"), *(data.get("fits") or []), *(data.get("avoid_if") or [])]
        texts += [text for key, text in (data.get("factors") or {}).items() if key != "hosting_fit"]
        for option in (data.get("data_access") or {}).get("options") or []:
            texts += [option.get("notes"), option.get("schema_validation")]
        for text in texts:
            if isinstance(text, str) and text:
                found.setdefault(text, where)
    for path in sorted((templates / "modes").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        where = str(path.relative_to(ROOT))
        pending = [("", data["spec_template"]), ("", data["instructions"]), ("", data.get("extras") or {})]
        while pending:
            key, node = pending.pop()
            if key in UNTRANSLATED_SPEC_KEYS:
                continue
            if isinstance(node, str):
                found.setdefault(node, where)
            elif isinstance(node, list):
                pending.extend((key, item) for item in node)
            elif isinstance(node, dict):
                pending.extend(node.items())
    for name in ("profiles.json", "free-tiers.json"):
        data = json.loads((templates / "deploy" / name).read_text(encoding="utf-8"))
        where = f"templates/deploy/{name}"
        pending = [("", data)] + [("note", label) for label in (data.get("needs") or {}).values()]
        while pending:
            key, node = pending.pop()
            if isinstance(node, str) and key in DEPLOY_TEXT_KEYS:
                found.setdefault(node, where)
            elif isinstance(node, list):
                pending.extend((key, item) for item in node)
            elif isinstance(node, dict):
                pending.extend(node.items())
    for path in sorted((templates / "setup" / "docs").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        where = str(path.relative_to(ROOT))
        for text in [data["title"], *(question["text"] for question in data["questions"])]:
            found.setdefault(text, where)
    return found


SPANISH_CHARACTERS = re.compile(r"[áéíóúñÁÉÍÓÚÑ¿¡]")
# Spanish words that are not English words; the short ones that are (no, un, la...) count from three on.
SPANISH_WORDS = re.compile(
    r"\b(que|los|las|del|para|una|unos|unas|sin|cada|persona|archivo|archivos|debe|hay|tiene|falta|puede|ejecuta|"
    r"usa|por|con|este|esta|esto|ese|esa|aquí|ahora|todavía|ya|también|pero|porque|cuando|donde|después|antes|"
    r"nunca|siempre|nada|ninguna|ninguno|otra|otro|sus|desde|hasta|entre|sobre|según|cambios|proyecto|comando|"
    r"agente|ruta|rama|sesión|nota|notas|borrador|decisión|aviso|error|el|la|lo|le|se|es|son|no|un|en|de|y|o)\b",
    re.IGNORECASE,
)
WEAK_SPANISH_WORDS = frozenset({
    "no", "un", "en", "de", "y", "o", "el", "la", "lo", "le", "se", "es", "son", "con", "error", "nota", "notas",
    "ruta", "este", "esta", "ese", "esa", "para", "sin", "ya", "por", "del", "una", "los", "las", "que",
})
# Spanish that stays in the package on purpose, by file: a substring of each literal allowed. An entry that no
# longer matches anything fails the test, so the list only shrinks.
SPANISH_ALLOWED = {
    # Answers and texts written before the output was in English, still accepted when read back.
    "rapid_os/adapters/setup_store.py": ("La velocidad nunca rebaja",),
    "rapid_os/orchestration/setup_apply.py": ("## Verificación", "sí"),
    "rapid_os/cli/main.py": ("sí",),
    "rapid_os/orchestration/lifecycle.py": ("sí", "Scaffold mínimo con un test que pase", "¡?¿"),
    "rapid_os/domain/evals.py": ("La fuerza de los tests no se comprobó",),
    "rapid_os/domain/specs.py": ("El estado de cada tarea vive en el run", "ñ turned into"),
    # The detector of text that lost its accents: it names the Spanish characters it looks for.
    "rapid_os/domain/project_docs.py": ("¿", "ñ turned into"),
}


def literals_outside_docstrings(tree):
    """The string literals of a module that are not docstrings."""
    docstrings = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                docstrings.add(id(first.value))
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings:
            yield node


def looks_spanish(text):
    if SPANISH_CHARACTERS.search(text):
        return True
    words = {word.lower() for word in SPANISH_WORDS.findall(text)}
    return bool(words - WEAK_SPANISH_WORDS) or len(words) >= 3


def import_time_tr_calls(tree):
    """The tr() calls that run when the module is imported (outside every function and lambda)."""
    found = []

    def visit(node, inside):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            inside = True
        if not inside and isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "tr":
            found.append(node.lineno)
        for child in ast.iter_child_nodes(node):
            visit(child, inside)

    visit(tree, False)
    return found


def run_rapid(args, cwd, env_overrides):
    env = dict(os.environ)
    env.pop("RAPID_LANG", None)
    env.update(env_overrides)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run(
        [sys.executable, "-m", "rapid_os", *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


class LanguageResolutionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.project = self.root / "project"
        (self.project / ".rapid-os").mkdir(parents=True)
        self.config_home = self.root / "config"
        self.config_home.mkdir()
        cwd = os.getcwd()
        os.chdir(self.project)
        self.addCleanup(os.chdir, cwd)
        patcher = mock.patch.dict(os.environ, {"RAPID_CONFIG_HOME": str(self.config_home)})
        patcher.start()
        self.addCleanup(patcher.stop)
        os.environ.pop("RAPID_LANG", None)
        i18n.reset_language_cache()
        self.addCleanup(i18n.reset_language_cache)

    def write(self, path, data):
        path.write_text(json.dumps(data), encoding="utf-8")

    def test_without_any_setting_the_language_is_english(self):
        self.assertEqual(i18n.resolve_language(), ("en", "default"))
        self.assertEqual(i18n.tr("Option: "), "Option: ")

    def test_the_user_configuration_chooses_spanish(self):
        self.write(self.config_home / "config.json", {"language": "es"})
        self.assertEqual(i18n.resolve_language(), ("es", "user"))
        self.assertEqual(i18n.tr("Option: "), MESSAGES["Option: "])

    def test_the_project_takes_precedence_over_the_user(self):
        self.write(self.config_home / "config.json", {"language": "es"})
        self.write(self.project / ".rapid-os" / "config.json", {"tools": ["claude"], "language": "en"})
        self.assertEqual(i18n.resolve_language(), ("en", "project"))

    def test_the_environment_takes_precedence_over_everything(self):
        self.write(self.project / ".rapid-os" / "config.json", {"tools": ["claude"], "language": "en"})
        os.environ["RAPID_LANG"] = "es_ES.UTF-8"
        self.assertEqual(i18n.resolve_language(), ("es", "env"))

    def test_an_unsupported_value_is_ignored(self):
        os.environ["RAPID_LANG"] = "fr"
        self.write(self.config_home / "config.json", {"language": "klingon"})
        self.assertEqual(i18n.resolve_language(), ("en", "default"))

    def test_normalizes_locale_names(self):
        for value, expected in (("ES", "es"), ("es-MX", "es"), ("en_US.UTF-8", "en"), ("", None), (None, None)):
            self.assertEqual(i18n.normalize_language(value), expected, value)

    def test_a_message_without_translation_stays_in_english(self):
        os.environ["RAPID_LANG"] = "es"
        self.assertEqual(i18n.tr("A message nobody translated."), "A message nobody translated.")


class CatalogTests(unittest.TestCase):
    def test_every_message_has_a_spanish_translation(self):
        missing = {msgid: where for msgid, where in catalog_msgids().items() if msgid not in MESSAGES}
        self.assertEqual(missing, {}, "messages without a Spanish translation in rapid_os/i18n/es.py")

    def test_the_catalog_has_no_orphan_entries(self):
        used = catalog_msgids()
        orphans = sorted(msgid for msgid in MESSAGES if msgid not in used)
        self.assertEqual(orphans, [], "entries of rapid_os/i18n/es.py that no tr()/N_() uses")

    def test_translations_keep_the_placeholders_and_the_error_code(self):
        for msgid, translation in MESSAGES.items():
            self.assertEqual(
                sorted(PLACEHOLDER.findall(msgid)), sorted(PLACEHOLDER.findall(translation)), msgid
            )
            code = re.match(r"(WARNING )?RAPID\d+", msgid)
            if code:
                self.assertTrue(translation.startswith(code.group(0)), msgid)


    def test_no_tr_call_runs_when_a_module_is_imported(self):
        # The language is resolved on the first tr(): a constant translated at import keeps the language of
        # whatever imported it first. Constants are marked with N_() and translated where they are shown.
        found = []
        for path in sorted(PACKAGE.rglob("*.py")):
            for line in import_time_tr_calls(ast.parse(path.read_text(encoding="utf-8"))):
                found.append(f"{path.relative_to(ROOT).as_posix()}:{line}")
        self.assertEqual(found, [], "tr() at import time: use N_() for the constant and tr() where it is shown")

    def test_no_spanish_is_left_outside_the_catalog(self):
        left, used = [], set()
        for path in sorted(PACKAGE.rglob("*.py")):
            name = path.relative_to(ROOT).as_posix()
            if name == "rapid_os/i18n/es.py":
                continue
            allowed = SPANISH_ALLOWED.get(name, ())
            for node in literals_outside_docstrings(ast.parse(path.read_text(encoding="utf-8"))):
                if not looks_spanish(node.value):
                    continue
                match = next((entry for entry in allowed if entry in node.value), None)
                if match is None:
                    left.append(f"{name}:{node.lineno}: {node.value[:80]!r}")
                else:
                    used.add((name, match))
        self.assertEqual(left, [], "Spanish text outside rapid_os/i18n/es.py: write it in English with tr()")
        stale = [f"{name}: {entry!r}" for name, entries in SPANISH_ALLOWED.items() for entry in entries
                 if (name, entry) not in used]
        self.assertEqual(stale, [], "SPANISH_ALLOWED entries that no longer match anything: remove them")


class ConfigLanguageCommandTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.config_home = self.root / "config"
        self.env = {"RAPID_CONFIG_HOME": str(self.config_home)}

    def test_shows_english_by_default_and_stores_spanish_for_the_user(self):
        shown = run_rapid(["config", "language", "--json"], self.root, self.env)
        self.assertEqual(shown.returncode, 0, shown.stderr)
        self.assertEqual(json.loads(shown.stdout)["language"], "en")

        stored = run_rapid(["config", "language", "es"], self.root, self.env)
        self.assertEqual(stored.returncode, 0, stored.stderr)
        self.assertIn("Idioma guardado", stored.stdout)
        self.assertEqual(json.loads((self.config_home / "config.json").read_text(encoding="utf-8")), {"language": "es"})

        doctor = run_rapid(["doctor", "--json"], self.root, self.env)
        self.assertIn("RAPID910", doctor.stdout)
        self.assertIn("Idioma: es", doctor.stdout)

        forced = run_rapid(["config", "language", "--json"], self.root, {**self.env, "RAPID_LANG": "en"})
        self.assertEqual(json.loads(forced.stdout)["source"], "env")

    def test_project_setting_keeps_the_rest_of_the_config(self):
        project = self.root / "project"
        (project / ".rapid-os").mkdir(parents=True)
        config = project / ".rapid-os" / "config.json"
        config.write_text(json.dumps({"tools": ["claude"]}), encoding="utf-8")
        result = run_rapid(["config", "language", "es", "--project"], project, self.env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(config.read_text(encoding="utf-8")), {"tools": ["claude"], "language": "es"})
        shown = run_rapid(["config", "language", "--json"], project, self.env)
        self.assertEqual(json.loads(shown.stdout)["source"], "project")

    def test_refuses_an_unsupported_language_and_project_outside_a_project(self):
        bad = run_rapid(["config", "language", "fr"], self.root, self.env)
        self.assertEqual(bad.returncode, 1)
        self.assertIn("RAPID1413", bad.stderr)
        self.assertFalse((self.config_home / "config.json").exists())
        outside = run_rapid(["config", "language", "es", "--project"], self.root, self.env)
        self.assertEqual(outside.returncode, 1)
        self.assertIn("RAPID1413", outside.stderr)

    def test_the_same_error_prints_in_each_language(self):
        english = run_rapid(["config", "language", "fr"], self.root, {**self.env, "RAPID_LANG": "en"})
        spanish = run_rapid(["config", "language", "fr"], self.root, {**self.env, "RAPID_LANG": "es"})
        self.assertIn("Unsupported language 'fr'", english.stderr)
        self.assertIn("Idioma no admitido 'fr'", spanish.stderr)


class OlderSpanishFilesTests(unittest.TestCase):
    """What Rapid OS wrote in a project before its files were in English is still read as its own."""

    def test_the_spanish_security_baseline_is_still_rapid_os_s(self):
        from rapid_os.orchestration.setup_apply import is_rapid_security

        with tempfile.TemporaryDirectory() as tmp:
            security = Path(tmp) / "security.md"
            security.write_text("# SEGURIDAD: BASE OBLIGATORIA\n\nReglas.\n", encoding="utf-8")
            self.assertTrue(is_rapid_security(security))
            security.write_text("# Our own security rules\n", encoding="utf-8")
            self.assertFalse(is_rapid_security(security))

    def test_the_spanish_ai_section_still_counts(self):
        from rapid_os.domain.security import security_has_ai_section

        self.assertTrue(security_has_ai_section("# X\n\n## Seguridad de IA (LLM y agentes)\n\n- Regla.\n"))
        self.assertTrue(security_has_ai_section("# X\n\n## AI security (LLMs and agents)\n\n- Rule.\n"))
        self.assertFalse(security_has_ai_section("# X\n\n## Supply chain (SLSA 1.2)\n"))

    def test_the_spanish_mvp_coding_rules_still_name_the_archetype(self):
        from rapid_os.adapters.setup_store import _derive_archetype

        templates = ROOT / "templates"
        current = (templates / "archetypes" / "mvp" / "coding-rules.md").read_text(encoding="utf-8")
        older = current.replace(
            "4. **Base:** Speed never lowers the security baseline or the modular architecture.",
            "4. **Base:** La velocidad nunca rebaja la base de seguridad ni la arquitectura modular.",
        )
        self.assertNotEqual(older, current)
        self.assertEqual(_derive_archetype(current, templates), "mvp")
        self.assertEqual(_derive_archetype(older, templates), "mvp")


if __name__ == "__main__":
    unittest.main()
