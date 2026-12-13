"""The iOS (Swift) stack of the `mobile` component (3.3): catalog, test summaries, Swift modules, scanner, CI, macOS."""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from rapid_os.domain.architecture import architecture_document, check_architecture, load_rules, rules_for
from rapid_os.domain.catalog import FACTOR_KEYS, MOBILE_FACTOR_KEYS, load_catalog, macos_note
from rapid_os.domain.scanner import scan_project, suggest_init_choices
from rapid_os.domain.security import ci_component_dirs, ci_language, render_ci_workflow, render_security_standard
from rapid_os.domain.setup import SetupState, StackChoice
from rapid_os.orchestration.check import parse_test_summaries
from rapid_os.orchestration.setup_apply import set_decision
from rapid_os.orchestration.setup_conductor import catalog_test_commands
from tests.test_onboarding_templates import Project

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"
CATALOG = load_catalog(TEMPLATES)
MOBILE_TOPOLOGIES = ("mobile-desktop-backend", "mobile-only", "mobile-backend", "mobile-baas", "web-mobile-baas", "web-mobile-backend")
SRC = "Modules/Sources/"
PBXPROJ = "// !$*UTF8*$!\n{\n\tbuildSettings = {\n\t\tSDKROOT = iphoneos;\n\t};\n}\n"


def suggested(files: dict) -> tuple[dict, str | None]:
    with tempfile.TemporaryDirectory() as tmp:
        for relative, content in files.items():
            path = Path(tmp) / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        suggestions = suggest_init_choices(scan_project(Path(tmp)))
    stacks = {c: s.value for c, s in (suggestions.stacks or {}).items()}
    return stacks, suggestions.topology.value if suggestions.topology else None


class CatalogTests(unittest.TestCase):
    def test_ios_is_a_mobile_stack_distributed_on_the_app_store(self):
        entry = CATALOG.stacks["ios-swift"]
        self.assertEqual((entry.component, entry.covers, entry.default_topology), ("mobile", ("mobile",), "mobile-only"))
        self.assertEqual(entry.compatible_topologies, tuple(sorted(MOBILE_TOPOLOGIES)))
        self.assertEqual(set(entry.factors), {*FACTOR_KEYS, *MOBILE_FACTOR_KEYS})
        for urls in entry.factor_sources.values():
            self.assertTrue(urls and all(url.startswith("https://") for url in urls))
        self.assertEqual(entry.factors["hosting_fit"], "app-store")
        for item in ("xcuserdata/", ".build/", "*.ipa", "*.p12", "*.mobileprovision"):
            self.assertIn(item, entry.gitignore)
        text = (TEMPLATES / "stacks" / "mobile" / "ios-swift.md").read_text(encoding="utf-8")
        for needed in ("Runtime", "Framework", "Navigation", "Secure storage", "Testing", "Build & signing"):
            self.assertIn(f"**{needed}:**", text)

    def test_swift_test_points_at_the_local_package_of_the_app(self):
        entry = CATALOG.stacks["ios-swift"]
        self.assertEqual(entry.test_command(), ["swift", "test", "--package-path", "Modules"])
        state = SetupState(stacks={"mobile": StackChoice("ios-swift", "catalog"), "backend": StackChoice("go", "catalog")})
        items = {item["component"]: item for item in catalog_test_commands(state, CATALOG)}
        self.assertEqual(items["mobile"]["command"], ["swift", "test", "--package-path", "mobile/Modules"])


class TestSummaryTests(unittest.TestCase):
    def test_xctest_counts_its_executed_skipped_and_failed_tests(self):
        output = "Test Suite 'All tests' failed.\n\t Executed 6 tests, with 1 test skipped and 2 failures (0 unexpected) in 0.012 (0.013) seconds\n"
        self.assertEqual(parse_test_summaries(output), [{"runner": "xctest", "passed": 3, "failed": 2, "skipped": 1}])
        self.assertEqual(parse_test_summaries("Executed 1 test, with 1 failure (0 unexpected) in 0.1 (0.1) seconds\n")[0]["failed"], 1)

    def test_swift_testing_counts_tests_and_error_issues(self):
        passed = "◇ Test run started.\n✔ Test run with 5 tests in 2 suites passed after 0.003 seconds.\n"
        self.assertEqual(parse_test_summaries(passed), [{"runner": "swift testing", "passed": 5, "failed": 0, "skipped": 0}])
        failed = "✘ Test run with 5 tests in 2 suites failed after 0.004 seconds with 3 issues (including 1 warning).\n"
        self.assertEqual(parse_test_summaries(failed)[0]["failed"], 2)

    def test_swift_test_prints_both_frameworks(self):
        output = "\t Executed 0 tests, with 0 failures (0 unexpected) in 0.0 (0.0) seconds\n✔ Test run with 4 tests in 1 suite passed after 0.01 seconds.\n"
        self.assertEqual([s["runner"] for s in parse_test_summaries(output)], ["xctest", "swift testing"])


class ArchitectureTests(unittest.TestCase):
    def config(self, stacks):
        return next(c for c in load_rules(architecture_document(stacks)) if c.component == "mobile")

    def test_a_feature_imports_no_other_feature_and_model_no_ui_framework(self):
        report = check_architecture(self.config({"mobile": "ios-swift"}), {
            SRC + "Auth/Views/LoginView.swift": "import SwiftUI\nimport Shared\nimport Cart\n@testable import Foundation\n",
            SRC + "Auth/Model/User.swift": "import Foundation\nimport SwiftUI\n// import UIKit\n",
            SRC + "Cart/Model/Item.swift": "import struct Foundation.Date\n",
            SRC + "Shared/Theme.swift": "import SwiftUI\nimport Auth\n",
            "App/ShopApp.swift": "import SwiftUI\nimport Auth\nimport Cart\n",
        })
        found = sorted((v.rule, v.file.rsplit("/", 1)[1], v.imported) for v in report.violations)
        self.assertEqual(found, [
            ("cross_module", "LoginView.swift", "Cart"),
            ("domain_forbidden_import", "User.swift", "SwiftUI"),
            ("shared", "Theme.swift", "Auth"),
        ])

    def test_on_a_baas_the_swift_sdk_stays_in_data_and_the_shared_client(self):
        for provider, module, client in (("firebase", "FirebaseFirestore", "FirebaseClient.swift"),
                                         ("supabase", "Supabase", "SupabaseClient.swift")):
            with self.subTest(provider=provider):
                report = check_architecture(self.config({"mobile": "ios-swift", "baas": provider}), {
                    SRC + "Notes/Views/NotesView.swift": f"import {module}\n",
                    SRC + "Notes/Data/NotesRepository.swift": f"import {module}\n",
                    SRC + f"Shared/{client}": f"import {module}\n",
                })
                restricted = [v.file.rsplit("/", 1)[1] for v in report.violations if v.rule == "restricted_import"]
                self.assertEqual(restricted, ["NotesView.swift"])

    def test_beside_a_backend_the_app_lives_in_mobile(self):
        roots = {c: root for c, _s, _spec, root in rules_for({"mobile": "ios-swift", "backend": "python-fastapi"})}
        self.assertEqual(roots, {"backend": "backend", "mobile": "mobile"})


class ScannerTests(unittest.TestCase):
    def test_an_xcode_project_for_ios_is_an_ios_app(self):
        stacks, topology = suggested({"Shop.xcodeproj/project.pbxproj": PBXPROJ, "Modules/Package.swift": "// swift-tools-version: 6.0\n"})
        self.assertEqual((stacks, topology), ({"mobile": "ios-swift"}, "mobile-only"))

    def test_an_ios_app_with_a_backend(self):
        stacks, topology = suggested({
            "mobile/Podfile": "platform :ios, '15.0'\n",
            "backend/pyproject.toml": "[project]\ndependencies = ['fastapi']\n",
            "backend/app/main.py": "from fastapi import FastAPI\n",
        })
        self.assertEqual((stacks, topology), ({"mobile": "ios-swift", "backend": "python-fastapi"}, "mobile-backend"))

    def test_a_swift_package_alone_is_no_app_and_host_folders_are_skipped(self):
        self.assertEqual(suggested({"Package.swift": "// swift-tools-version: 6.0\n"})[0], {})
        flutter = {"pubspec.yaml": "name: app\ndependencies:\n  flutter:\n    sdk: flutter\n",
                   "ios/Runner.xcodeproj/project.pbxproj": PBXPROJ, "ios/Podfile": "platform :ios, '15.0'\n"}
        self.assertEqual(suggested(flutter), ({"mobile": "flutter"}, "mobile-only"))


class SecurityTests(unittest.TestCase):
    TEMPLATE = (TEMPLATES / "ci" / "swift-security.yml").read_text(encoding="utf-8")

    def test_the_app_gets_the_swift_workflow_in_its_folder(self):
        self.assertEqual(ci_language("ios-swift"), "swift")
        self.assertEqual(ci_language("generic", ["swift"]), "swift")
        self.assertEqual(ci_component_dirs({"mobile": "ios-swift", "backend": "go"}), {"go": ["backend"], "swift": ["mobile"]})
        for archetype in ("mvp", "corporate"):
            text = render_ci_workflow(self.TEMPLATE, archetype=archetype, language="swift", dirs=["mobile"])
            with self.subTest(archetype=archetype):
                self.assertIn("\nname: rapid-security-swift\n", text)
                self.assertIn('dir: ["mobile"]', text)
                self.assertIn("Package.resolved", text)
                self.assertIn("Podfile.lock", text)
                for ref in re.findall(r"uses:\s*(\S+)", text):
                    self.assertRegex(ref, r"^[\w./-]+@[0-9a-f]{40}$")
                self.assertEqual("anchore/sbom-action@" in text, archetype == "corporate")
        baseline = (TEMPLATES / "security" / "baseline.md").read_text(encoding="utf-8")
        self.assertIn("OWASP MASVS", render_security_standard(baseline, archetype="mvp", stack_id=["ios-swift"], ai=False))

    def test_every_package_resolved_is_audited_with_a_pinned_osv_scanner(self):
        # 3.3 only checked that the lockfiles were committed; OSV-Scanner 2.7.1 reads Package.resolved (SwiftURL).
        text = render_ci_workflow(self.TEMPLATE, archetype="mvp", language="swift", dirs=["mobile"])
        self.assertIn("osv-scanner_linux_amd64", text)
        self.assertIn("sha256sum -c", text)
        self.assertIn('"$RUNNER_TEMP/osv-scanner" scan source "${args[@]}"', text)
        self.assertIn("find . -name Package.resolved -not -path '*/.build/*' -not -path '*/checkouts/*'", text)
        self.assertIn('if [ "$status" -eq 128 ]', text)  # no packages is not a failure
        self.assertIn("OSV has no CocoaPods ecosystem", text)  # the pods are still reviewed by hand
        self.assertIn("Missing Podfile.lock", text)  # and the lockfiles must still be committed
        dart = (TEMPLATES / "ci" / "dart-security.yml").read_text(encoding="utf-8")
        install = re.search(r"curl -sSfL .*\n.*sha256sum -c -", text).group(0)
        self.assertIn(install, dart)  # the same pinned binary as Dart


class MacosTests(Project):
    def test_the_note_is_only_for_an_ios_stack_off_macos(self):
        self.assertIsNone(macos_note(["ios-swift"], "darwin"))
        self.assertIsNone(macos_note(["expo", "go"], "win32"))
        self.assertTrue(macos_note(["ios-swift", "go"], "linux").startswith("RAPID1451 ios-swift needs macOS"))

    def test_choosing_the_stack_off_macos_says_so(self):
        with mock.patch("rapid_os.orchestration.setup_apply.sys.platform", "win32"):
            _state, notes = set_decision(SetupState(), "stack", "ios-swift", CATALOG, (), component="mobile")
        self.assertTrue(any(note.startswith("RAPID1451") for note in notes))
        with mock.patch("rapid_os.orchestration.setup_apply.sys.platform", "darwin"):
            _state, notes = set_decision(SetupState(), "stack", "ios-swift", CATALOG, (), component="mobile")
        self.assertFalse(any(note.startswith("RAPID1451") for note in notes))

    def test_doctor_warns_off_macos(self):
        self.rapid("setup", "set", "topology", "mobile-only")
        self.rapid("setup", "set", "stack", "ios-swift", "--component", "mobile")
        codes = {d["code"]: d for d in json.loads(self.rapid("doctor", "--json").stdout)["diagnostics"]}
        import sys

        if sys.platform == "darwin":
            self.assertNotIn("RAPID1451", codes)
        else:
            self.assertEqual(codes["RAPID1451"]["level"], "warning")


if __name__ == "__main__":
    unittest.main()
