"""The Flutter stack of the `mobile` component (3.3): catalog, layout, Dart architecture, scanner, CI and tests."""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path

from rapid_os.domain.architecture import architecture_document, check_architecture, load_rules, rules_for
from rapid_os.domain.catalog import DISTRIBUTION_FITS, FACTOR_KEYS, MOBILE_FACTOR_KEYS, load_catalog
from rapid_os.domain.scanner import scan_project, suggest_init_choices
from rapid_os.domain.security import (
    ci_component_dirs,
    ci_language,
    render_ci_workflow,
    render_security_standard,
)
from rapid_os.domain.setup import SetupState, StackChoice
from rapid_os.orchestration.check import parse_test_summaries
from rapid_os.orchestration.setup_conductor import catalog_test_commands

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"
CATALOG = load_catalog(TEMPLATES)
MOBILE_TOPOLOGIES = ("mobile-desktop-backend", "mobile-only", "mobile-backend", "mobile-baas", "web-mobile-baas", "web-mobile-backend")
PUBSPEC = "name: app\nenvironment:\n  sdk: ^3.9.0\ndependencies:\n  flutter:\n    sdk: flutter\n"


def suggested(files: dict) -> tuple[dict, str | None, set]:
    with tempfile.TemporaryDirectory() as tmp:
        for relative, content in files.items():
            path = Path(tmp) / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        scan = scan_project(Path(tmp))
        suggestions = suggest_init_choices(scan)
    stacks = {c: s.value for c, s in (suggestions.stacks or {}).items()}
    return stacks, suggestions.topology.value if suggestions.topology else None, set(scan.values("language"))


class CatalogTests(unittest.TestCase):
    def test_flutter_is_a_mobile_stack_with_the_mobile_factors(self):
        entry = CATALOG.stacks["flutter"]
        self.assertEqual((entry.component, entry.covers, entry.default_topology), ("mobile", ("mobile",), "mobile-only"))
        self.assertEqual(entry.compatible_topologies, tuple(sorted(MOBILE_TOPOLOGIES)))
        self.assertEqual(set(entry.factors), {*FACTOR_KEYS, *MOBILE_FACTOR_KEYS})
        for urls in entry.factor_sources.values():
            self.assertTrue(urls and all(url.startswith("https://") for url in urls))
        self.assertTrue({t.strip() for t in entry.factors["hosting_fit"].split(",")} <= set(DISTRIBUTION_FITS))
        for item in (".dart_tool/", "build/", "*.jks", "key.properties", "*.mobileprovision"):
            self.assertIn(item, entry.gitignore)
        text = (TEMPLATES / "stacks" / "mobile" / "flutter.md").read_text(encoding="utf-8")
        for needed in ("Runtime", "Framework", "Navigation", "Secure storage", "Testing", "Build & signing"):
            self.assertIn(f"**{needed}:**", text)

    def test_flutter_test_runs_inside_the_app_folder(self):
        entry = CATALOG.stacks["flutter"]
        self.assertEqual((entry.test_command(), entry.test_dir()), (["flutter", "test"], ""))
        self.assertEqual((entry.test_command("mobile"), entry.test_dir("mobile")), (["flutter", "test"], "mobile"))
        state = SetupState(stacks={"mobile": StackChoice("flutter", "catalog"), "backend": StackChoice("python-fastapi", "catalog")})
        items = {item["component"]: item for item in catalog_test_commands(state, CATALOG)}
        self.assertEqual(items["mobile"]["root"], "mobile")
        self.assertEqual(items["mobile"]["command"], ["flutter", "test"])


class TestSummaryTests(unittest.TestCase):
    def test_the_last_line_of_flutter_test_gives_the_counts(self):
        output = "00:00 +0: loading test/a_test.dart\n00:03 +12 ~1 -2: Some tests failed.\n"
        self.assertEqual(parse_test_summaries(output), [{"runner": "flutter test", "passed": 12, "failed": 2, "skipped": 1}])
        self.assertEqual(parse_test_summaries("00:01 +4: All tests passed!\n")[0]["passed"], 4)
        self.assertEqual(parse_test_summaries("00:00 ~3: All tests skipped.\n")[0]["skipped"], 3)

    def test_a_progress_line_is_not_a_summary(self):
        self.assertEqual(parse_test_summaries("00:02 +5: test/widget_test.dart: counter increments\n"), [])


class ArchitectureTests(unittest.TestCase):
    def config(self, stacks=None):
        return next(c for c in load_rules(architecture_document(stacks or {"mobile": "flutter"})) if c.component == "mobile")

    def test_the_rule_lives_under_lib_and_its_folder(self):
        rules = {c: (spec.language, root) for c, _s, spec, root in rules_for({"mobile": "flutter", "backend": "python-fastapi"})}
        self.assertEqual(rules["mobile"], ("dart", "mobile"))
        config = self.config({"mobile": "flutter", "backend": "python-fastapi"})
        self.assertEqual((config.modules_root, config.public_entry), ("mobile/lib/features", "{m}.dart"))

    def test_model_is_plain_dart_and_features_meet_through_their_public_file(self):
        report = check_architecture(self.config(), {
            "lib/features/auth/model/user.dart": (
                "import 'package:flutter/material.dart';\nimport 'dart:io';\nimport 'package:meta/meta.dart';\n"
                "// import 'package:dio/dio.dart';\n"
            ),
            "lib/features/auth/ui/login.dart": (
                "import '../data/auth_repository.dart';\n"
                "import 'package:app/features/cart/model/item.dart';\n"
                "import 'package:app/features/cart/cart.dart';\n"
            ),
            "lib/features/auth/data/auth_repository.dart": "import '../model/user.dart';\n",
            "lib/features/auth/auth.dart": "export 'ui/login.dart';\n",
            "lib/features/cart/model/item.dart": "class Item {}\n",
            "lib/features/cart/cart.dart": "export 'model/item.dart';\n",
        })
        found = sorted((v.rule, v.file, v.imported) for v in report.violations)
        self.assertEqual(found, [
            ("cross_module", "lib/features/auth/ui/login.dart", "package:app/features/cart/model/item.dart"),
            ("domain_forbidden_import", "lib/features/auth/model/user.dart", "dart:io"),
            ("domain_forbidden_import", "lib/features/auth/model/user.dart", "package:flutter/material.dart"),
            ("layer", "lib/features/auth/ui/login.dart", "../data/auth_repository.dart"),
        ])

    def test_the_package_name_resolves_package_imports_exactly(self):
        document = architecture_document({"mobile": "flutter"})
        document["namespace_root"] = "shop"
        config = next(c for c in load_rules(document) if c.component == "mobile")
        report = check_architecture(config, {
            "lib/features/auth/ui/login.dart": "import 'package:shop/features/cart/model/item.dart';\n",
            "lib/features/auth/auth.dart": "export 'ui/login.dart';\n",
            "lib/features/cart/cart.dart": "export 'model/item.dart';\n",
            "lib/features/cart/model/item.dart": "import 'package:other/features/x/y.dart';\n",
        })
        self.assertEqual([v.rule for v in report.violations], ["cross_module"])

    def test_on_a_baas_the_dart_sdk_is_imported_only_from_data_or_the_shared_client(self):
        report = check_architecture(self.config({"mobile": "flutter", "baas": "supabase"}), {
            "lib/features/notes/ui/list.dart": "import 'package:supabase_flutter/supabase_flutter.dart';\n",
            "lib/features/notes/data/notes.dart": "import 'package:supabase_flutter/supabase_flutter.dart';\n",
            "lib/features/notes/notes.dart": "export 'ui/list.dart';\n",
            "lib/shared/supabase_client.dart": "import 'package:supabase_flutter/supabase_flutter.dart';\n",
        })
        self.assertEqual([v.file for v in report.violations if v.rule == "restricted_import"], ["lib/features/notes/ui/list.dart"])


class ScannerTests(unittest.TestCase):
    def test_flutter_alone_is_mobile_only_and_its_host_folders_add_nothing(self):
        stacks, topology, languages = suggested({
            "pubspec.yaml": PUBSPEC,
            "lib/main.dart": "void main() {}\n",
            "android/app/build.gradle.kts": 'plugins { id("kotlin-android") }\n',
            "android/build.gradle.kts": "// kotlin\n",
            "ios/Runner.xcodeproj/project.pbxproj": "{}\n",
        })
        self.assertEqual((stacks, topology), ({"mobile": "flutter"}, "mobile-only"))
        self.assertEqual(languages, {"dart"})

    def test_flutter_with_fastapi_is_mobile_backend(self):
        stacks, topology, _languages = suggested({
            "mobile/pubspec.yaml": PUBSPEC,
            "backend/pyproject.toml": "[project]\ndependencies = ['fastapi']\n",
            "backend/app/main.py": "from fastapi import FastAPI\n",
        })
        self.assertEqual((stacks, topology), ({"mobile": "flutter", "backend": "python-fastapi"}, "mobile-backend"))

    def test_a_plain_dart_package_is_not_an_app(self):
        stacks, _topology, languages = suggested({"pubspec.yaml": "name: tool\ndependencies:\n  http: ^1.5.0\n"})
        self.assertEqual((stacks, languages), ({}, {"dart"}))


class SecurityTests(unittest.TestCase):
    TEMPLATE = (TEMPLATES / "ci" / "dart-security.yml").read_text(encoding="utf-8")

    def test_flutter_gets_the_dart_workflow_in_its_folder(self):
        self.assertEqual(ci_language("flutter"), "dart")
        self.assertEqual(ci_language("generic", ["dart"]), "dart")
        self.assertEqual(ci_component_dirs({"mobile": "flutter", "backend": "python-fastapi"}),
                         {"dart": ["mobile"], "python": ["backend"]})

    def test_the_dependencies_are_audited_with_a_pinned_osv_scanner(self):
        for archetype in ("mvp", "corporate"):
            text = render_ci_workflow(self.TEMPLATE, archetype=archetype, language="dart", dirs=["mobile"])
            with self.subTest(archetype=archetype):
                self.assertIn("\nname: rapid-security-dart\n", text)
                self.assertIn('dir: ["mobile"]', text)
                self.assertIn('"$RUNNER_TEMP/osv-scanner" scan -L pubspec.lock', text)
                self.assertIn("osv-scanner_linux_amd64", text)
                self.assertIn("sha256sum -c", text)
                for ref in re.findall(r"uses:\s*(\S+)", text):
                    self.assertRegex(ref, r"^[\w./-]+@[0-9a-f]{40}$")
                self.assertEqual("anchore/sbom-action@" in text, archetype == "corporate")

    def test_an_app_in_flutter_gets_the_masvs_section(self):
        baseline = (TEMPLATES / "security" / "baseline.md").read_text(encoding="utf-8")
        self.assertIn("OWASP MASVS", render_security_standard(baseline, archetype="mvp", stack_id=["flutter"], ai=False))


if __name__ == "__main__":
    unittest.main()
