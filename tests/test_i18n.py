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
    the texts of the mode playbooks (except the values under UNTRANSLATED_SPEC_KEYS).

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


if __name__ == "__main__":
    unittest.main()
