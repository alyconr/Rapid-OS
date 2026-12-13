"""The Android (Kotlin) stack of the `mobile` component (3.3): catalog, Gradle summary, architecture, scanner, CI."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from rapid_os.domain.architecture import architecture_document, check_architecture, load_rules, rules_for
from rapid_os.domain.catalog import DISTRIBUTION_FITS, FACTOR_KEYS, MOBILE_FACTOR_KEYS, load_catalog
from rapid_os.domain.scanner import scan_project, suggest_init_choices
from rapid_os.domain.security import ci_component_dirs, ci_language, render_ci_workflow, render_security_standard
from rapid_os.domain.setup import SetupState, StackChoice
from rapid_os.orchestration.check import parse_test_summaries
from rapid_os.orchestration.setup_conductor import catalog_test_commands

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"
CATALOG = load_catalog(TEMPLATES)
MOBILE_TOPOLOGIES = ("mobile-desktop-backend", "mobile-only", "mobile-backend", "mobile-baas", "web-mobile-baas", "web-mobile-backend")
BASE = "app/src/main/java/com/example/app/"
APP_GRADLE = 'plugins {\n    alias(libs.plugins.android.application)\n    alias(libs.plugins.kotlin.compose)\n}\n'
EXPO = '{"dependencies": {"expo": "~58.0.16", "react": "19.3.0", "react-native": "0.88.0"}}'
PUBSPEC = "name: app\ndependencies:\n  flutter:\n    sdk: flutter\n"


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
    def test_android_is_a_mobile_stack_distributed_on_google_play(self):
        entry = CATALOG.stacks["android-kotlin"]
        self.assertEqual((entry.component, entry.covers, entry.default_topology), ("mobile", ("mobile",), "mobile-only"))
        self.assertEqual(entry.compatible_topologies, tuple(sorted(MOBILE_TOPOLOGIES)))
        self.assertEqual(set(entry.factors), {*FACTOR_KEYS, *MOBILE_FACTOR_KEYS})
        for urls in entry.factor_sources.values():
            self.assertTrue(urls and all(url.startswith("https://") for url in urls))
        self.assertEqual(entry.factors["hosting_fit"], "google-play")
        self.assertIn("google-play", DISTRIBUTION_FITS)
        for item in (".gradle/", "build/", "local.properties", "*.jks", "*.keystore", "key.properties"):
            self.assertIn(item, entry.gitignore)
        text = (TEMPLATES / "stacks" / "mobile" / "android-kotlin.md").read_text(encoding="utf-8")
        for needed in ("Runtime", "Framework", "Navigation", "Secure storage", "Testing", "Build & signing"):
            self.assertIn(f"**{needed}:**", text)

    def test_the_gradle_wrapper_runs_inside_the_app_folder(self):
        entry = CATALOG.stacks["android-kotlin"]
        self.assertEqual((entry.test_command("mobile"), entry.test_dir("mobile")), (["./gradlew", "testDebugUnitTest"], "mobile"))
        state = SetupState(stacks={"mobile": StackChoice("android-kotlin", "catalog"), "backend": StackChoice("go", "catalog")})
        items = {item["component"]: item for item in catalog_test_commands(state, CATALOG)}
        self.assertEqual((items["mobile"]["root"], items["backend"]["root"]), ("mobile", "backend"))


class GradleSummaryTests(unittest.TestCase):
    def test_a_failed_test_task_gives_its_counts(self):
        output = "> Task :app:testDebugUnitTest FAILED\n\n6 tests completed, 1 failed, 2 skipped\n\nFAILURE: Build failed with an exception.\n"
        self.assertEqual(parse_test_summaries(output), [{"runner": "gradle", "passed": 3, "failed": 1, "skipped": 2}])
        self.assertEqual(parse_test_summaries("1 test completed, 1 failed\n")[0]["failed"], 1)

    def test_a_passing_run_prints_no_counts(self):
        self.assertEqual(parse_test_summaries("> Task :app:testDebugUnitTest\n\nBUILD SUCCESSFUL in 4s\n"), [])


class ArchitectureTests(unittest.TestCase):
    def config(self, stacks):
        return next(c for c in load_rules(architecture_document(stacks)) if c.component == "mobile")

    def test_the_layers_follow_the_android_architecture_guide(self):
        report = check_architecture(self.config({"mobile": "android-kotlin"}), {
            BASE + "feature/auth/domain/LoginUseCase.kt": (
                "package com.example.app.feature.auth.domain\n"
                "import android.content.Context\n"
                "import com.example.app.feature.auth.data.AuthRepository\n"
                "import kotlinx.coroutines.flow.Flow\n"
            ),
            BASE + "feature/auth/ui/LoginScreen.kt": (
                "import com.example.app.feature.cart.data.CartRepository\n"
                "import com.example.app.feature.cart.CartNavigation\n"
                "import com.example.app.feature.auth.domain.LoginUseCase\n"
            ),
            BASE + "feature/auth/data/AuthRepository.kt": "import com.example.app.feature.auth.ui.LoginScreen\n",
            BASE + "feature/auth/AuthNavigation.kt": "",
            BASE + "feature/cart/CartNavigation.kt": "",
            BASE + "feature/cart/data/CartRepository.kt": "",
            BASE + "core/Util.kt": "import com.example.app.feature.cart.CartNavigation\n",
        })
        found = sorted((v.rule, v.file.rsplit("/", 1)[1], v.imported) for v in report.violations)
        self.assertEqual(found, [
            ("cross_module", "LoginScreen.kt", "com.example.app.feature.cart.data.CartRepository"),
            ("domain_forbidden_import", "LoginUseCase.kt", "android.content.Context"),
            ("layer", "AuthRepository.kt", "com.example.app.feature.auth.ui.LoginScreen"),
            ("shared", "Util.kt", "com.example.app.feature.cart.CartNavigation"),
        ])

    def test_on_a_baas_the_kotlin_sdk_stays_in_data_and_the_core_client(self):
        for provider, library in (("firebase", "com.google.firebase.auth.FirebaseAuth"),
                                  ("supabase", "io.github.jan.supabase.createSupabaseClient")):
            client = "FirebaseClient.kt" if provider == "firebase" else "SupabaseClient.kt"
            with self.subTest(provider=provider):
                report = check_architecture(self.config({"mobile": "android-kotlin", "baas": provider}), {
                    BASE + "feature/notes/ui/NotesScreen.kt": f"import {library}\n",
                    BASE + "feature/notes/data/NotesRepository.kt": f"import {library}\n",
                    BASE + f"core/{client}": f"import {library}\n",
                })
                restricted = [v.file.rsplit("/", 1)[1] for v in report.violations if v.rule == "restricted_import"]
                self.assertEqual(restricted, ["NotesScreen.kt"])

    def test_beside_a_backend_the_app_lives_in_mobile(self):
        roots = {c: root for c, _s, _spec, root in rules_for({"mobile": "android-kotlin", "backend": "java-spring-boot"})}
        self.assertEqual(roots, {"backend": "backend", "mobile": "mobile"})
        self.assertEqual(self.config({"mobile": "android-kotlin", "backend": "go"}).modules_root, "mobile/" + BASE + "feature")


class ScannerTests(unittest.TestCase):
    def test_an_android_app_is_mobile_only(self):
        stacks, topology = suggested({
            "settings.gradle.kts": 'include(":app")\n',
            "build.gradle.kts": "plugins {\n    alias(libs.plugins.android.application) apply false\n}\n",
            "app/build.gradle.kts": APP_GRADLE,
        })
        self.assertEqual((stacks, topology), ({"mobile": "android-kotlin"}, "mobile-only"))

    def test_an_android_app_beside_a_java_spring_backend(self):
        stacks, topology = suggested({
            "mobile/app/build.gradle.kts": 'plugins {\n    id("com.android.application")\n    kotlin("android")\n}\n',
            "backend/pom.xml": "<project><parent><artifactId>spring-boot-starter-parent</artifactId></parent></project>\n",
        })
        self.assertEqual((stacks, topology), ({"mobile": "android-kotlin", "backend": "java-spring-boot"}, "mobile-backend"))

    def test_an_android_library_is_not_an_app(self):
        stacks, _topology = suggested({"lib/build.gradle.kts": 'plugins {\n    id("com.android.library")\n}\n'})
        self.assertNotIn("mobile", stacks)

    def test_the_host_folders_of_expo_and_flutter_are_not_android_apps(self):
        gradle = 'plugins {\n    id("com.android.application")\n}\n'
        self.assertEqual(suggested({"package.json": EXPO, "android/app/build.gradle": gradle}), ({"mobile": "expo"}, "mobile-only"))
        self.assertEqual(suggested({"pubspec.yaml": PUBSPEC, "android/app/build.gradle.kts": gradle}),
                         ({"mobile": "flutter"}, "mobile-only"))


class SecurityTests(unittest.TestCase):
    def test_the_app_gets_the_kotlin_workflow_and_the_masvs_section(self):
        self.assertEqual(ci_language("android-kotlin"), "kotlin")
        self.assertEqual(ci_component_dirs({"mobile": "android-kotlin", "backend": "python-fastapi"}),
                         {"kotlin": ["mobile"], "python": ["backend"]})
        workflow = render_ci_workflow((TEMPLATES / "ci" / "kotlin-security.yml").read_text(encoding="utf-8"),
                                      archetype="mvp", language="kotlin")
        self.assertIn("dependency-review-action", workflow)
        baseline = (TEMPLATES / "security" / "baseline.md").read_text(encoding="utf-8")
        self.assertIn("OWASP MASVS", render_security_standard(baseline, archetype="mvp", stack_id=["android-kotlin"], ai=False))

    def test_no_template_closes_a_region_it_never_opened(self):
        for path in sorted((TEMPLATES / "ci").glob("*-security.yml")):
            depth = 0
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.startswith("# if "):
                    depth += 1
                elif line.strip() == "# endif":
                    depth -= 1
                    self.assertGreaterEqual(depth, 0, path.name)
            self.assertEqual(depth, 0, path.name)


if __name__ == "__main__":
    unittest.main()
