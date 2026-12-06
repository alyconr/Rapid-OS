"""Store releases with EAS and fastlane end to end: scaffold writes eas.json and the release pipeline under the app's folder,
verify checks them, and Rapid OS never builds, signs or submits the app.

An Expo app beside a FastAPI backend (`mobile-backend`): the app lives in `mobile/`. The project is a real git
repository, so the signing check reads `git ls-files`; npx and actionlint are missing, so their checks are SKIPPED."""

from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

from rapid_os.domain import deploy_checks
from rapid_os.domain.deploy_plan import DeployPlan
from rapid_os.domain.security import render_conditionals
from rapid_os.domain.setup import DocState, SetupState, StackChoice
from rapid_os.orchestration.deploy_artifacts import DeployRun, app_dir, eas_json, scaffold, scaffold_items, verify

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"
EXPO_GITIGNORE = json.loads((TEMPLATES / "stacks" / "mobile" / "expo.json").read_text(encoding="utf-8"))["gitignore"]
PLAN = {
    "profile": "mvp",
    "platform": "eas",
    "iac": "native",
    "ci": "github-actions",
    "environments": ["internal", "production"],
    "stores": ["app-store", "google-play"],
    "secrets_strategy": "EXPO_TOKEN en los secretos del CI; firma y claves de las tiendas en EAS",
    "rollback": "Detener el despliegue por fases en Google Play; pausar la publicación por fases en la App Store",
    "smoke_check": "El build de la pista internal se instala y abre",
}
# What Rapid OS must never run: a build, an upload, the credentials of the stores.
FORBIDDEN = ("submit", "build", "credentials", "deliver", "supply", "pilot", "upload_to_")
WORKFLOW = ".github/workflows/rapid-release-mobile.yml"


def plan(**changes) -> DeployPlan:
    return DeployPlan.from_dict({**PLAN, **changes})


def git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


class SpyRunner:
    """Records every argv; answers like the real tool for git, succeeds for anything else."""

    def __init__(self):
        self.calls: list[list[str]] = []

    def __call__(self, argv, **kwargs):
        self.calls.append(list(argv))
        return subprocess.run(argv, **kwargs) if Path(argv[0]).stem == "git" else subprocess.CompletedProcess(
            argv, 0, stdout="", stderr="")


@unittest.skipUnless(shutil.which("git"), "git is needed for the signing check")
class EasScaffoldAndVerifyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        state = SetupState(
            stacks={"mobile": StackChoice("expo", "catalog"), "backend": StackChoice("python-fastapi", "catalog")},
            topology="mobile-backend", archetype="mvp", ai=False, agents=("codex",), test_command=(), services=(),
            docs={"brief": DocState("skipped")},
        )
        (self.root / ".rapid-os").mkdir()
        (self.root / ".rapid-os" / "setup.json").write_text(json.dumps(state.to_dict()), encoding="utf-8")
        (self.root / "mobile").mkdir()
        (self.root / "mobile" / ".gitignore").write_text("\n".join(EXPO_GITIGNORE) + "\n", encoding="utf-8")
        (self.root / "mobile" / "package.json").write_text('{"dependencies": {"expo": "*"}}', encoding="utf-8")
        git(self.root, "init", "-q")
        git(self.root, "add", "mobile")
        git(self.root, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "init")

    def tearDown(self):
        self.temp.cleanup()

    def run_of(self, deploy_plan: DeployPlan) -> DeployRun:
        return DeployRun("run-1", deploy_plan, self.root, self.root)

    def fill_placeholders(self):
        for path in (self.root / "mobile" / "eas.json", self.root / WORKFLOW):
            lines = []
            for line in path.read_text(encoding="utf-8").splitlines():
                if not line.lstrip().startswith(("#", "//")):
                    line = re.sub(r"<<[A-Z0-9_]+>>", "1234567890", line)
                lines.append(line)
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def verify(self, deploy_plan: DeployPlan, runner=None):
        which = lambda name: shutil.which(name) if name == "git" else None  # noqa: E731
        return verify(self.run_of(deploy_plan), TEMPLATES, which=which, runner=runner or subprocess.run)

    def statuses(self, result) -> dict[str, str]:
        return {item["check"]: item["status"] for item in result["checks"]}

    def test_the_app_lives_in_mobile(self):
        self.assertEqual(app_dir(self.root), "mobile")

    def test_scaffold_writes_eas_json_and_the_release_pipeline(self):
        result = scaffold(self.run_of(plan()), TEMPLATES)
        self.assertEqual(result["written"], ["mobile/eas.json", WORKFLOW])
        eas = json.loads((self.root / "mobile" / "eas.json").read_text(encoding="utf-8"))
        self.assertEqual(eas["build"]["preview"]["distribution"], "internal")
        self.assertEqual(set(eas["submit"]), {"internal", "production"})
        self.assertEqual(eas["submit"]["production"]["android"]["releaseStatus"], "inProgress")
        workflow = (self.root / WORKFLOW).read_text(encoding="utf-8")
        self.assertIn("working-directory: mobile", workflow)
        self.assertIn("eas build --platform all --profile production", workflow)
        self.assertIn("submit-internal:", workflow)
        self.assertIn("submit-production:", workflow)
        self.assertNotIn("submit-beta:", workflow)
        self.assertNotIn("# if ", workflow)
        self.assertEqual(deploy_checks.store_release_without_approval("github-actions", workflow), [])
        self.assertEqual(deploy_checks.unpinned_actions(workflow), [])

    def test_scaffold_never_overwrites(self):
        (self.root / "mobile" / "eas.json").write_text("{}", encoding="utf-8")
        result = scaffold(self.run_of(plan()), TEMPLATES)
        self.assertIn("mobile/eas.json.new", result["beside"])
        self.assertEqual((self.root / "mobile" / "eas.json").read_text(encoding="utf-8"), "{}")

    def test_verify_passes_once_filled_with_missing_tools_skipped(self):
        scaffold(self.run_of(plan()), TEMPLATES)
        self.fill_placeholders()
        result = self.verify(plan())
        statuses = self.statuses(result)
        self.assertTrue(result["passed"], result["checks"])
        for check in ("eas.json: builds y submit por pista", "subidas a las tiendas con aprobación manual",
                      "material de firma fuera de git", ".gitignore cubre el material de firma"):
            self.assertEqual(statuses[check], "PASS", check)
        self.assertEqual(statuses["expo config"], "SKIPPED")
        self.assertEqual(statuses["actionlint"], "SKIPPED")
        self.assertEqual(result["person_commands"], ["eas credentials", "eas build --profile preview"])
        self.assertIn("no construye, no firma ni publica", result["note"])

    def test_a_placeholder_left_fails(self):
        scaffold(self.run_of(plan()), TEMPLATES)
        result = self.verify(plan())
        self.assertFalse(result["passed"])
        self.assertEqual(self.statuses(result)["sin marcadores <<…>>"], "FAIL")
        self.assertIn("<<ASC_APP_ID>>", next(c for c in result["checks"] if c["check"] == "sin marcadores <<…>>")["detail"])

    def test_a_tracked_keystore_fails(self):
        scaffold(self.run_of(plan()), TEMPLATES)
        self.fill_placeholders()
        (self.root / "mobile" / "upload.jks").write_bytes(b"\x00")
        git(self.root, "add", "-f", "mobile/upload.jks")
        result = self.verify(plan())
        self.assertFalse(result["passed"])
        self.assertEqual(self.statuses(result)["material de firma fuera de git"], "FAIL")

    def test_a_submit_without_approval_fails(self):
        scaffold(self.run_of(plan()), TEMPLATES)
        self.fill_placeholders()
        path = self.root / WORKFLOW
        path.write_text(path.read_text(encoding="utf-8").replace("    environment: production\n", ""),
                        encoding="utf-8")
        result = self.verify(plan())
        self.assertEqual(self.statuses(result)["subidas a las tiendas con aprobación manual"], "FAIL")

    def test_rapid_os_never_builds_signs_or_submits(self):
        scaffold(self.run_of(plan()), TEMPLATES)
        self.fill_placeholders()
        (self.root / "mobile" / "node_modules" / "expo").mkdir(parents=True)
        spy = SpyRunner()
        which = lambda name: shutil.which(name) or f"/bin/{name}"  # noqa: E731  every tool "installed"
        verify(self.run_of(plan()), TEMPLATES, which=which, runner=spy)
        self.assertTrue(spy.calls)
        self.assertIn(["expo", "config", "--json"], [call[1:] for call in spy.calls])
        for call in spy.calls:
            for token in FORBIDDEN:
                with self.subTest(call=call, token=token):
                    self.assertFalse(any(token in part for part in call[1:]), call)


class EasTemplateTests(unittest.TestCase):
    def test_every_ci_template_holds_its_uploads_behind_an_approval(self):
        sources = {"github-actions": "github_actions/eas.yml", "gitlab-ci": "gitlab_ci/eas.yml",
                   "jenkins": "jenkins/eas.Jenkinsfile"}
        for ci, source in sources.items():
            for stores in (["app-store"], ["google-play"], ["app-store", "google-play"]):
                with self.subTest(ci=ci, stores=stores):
                    deploy_plan = plan(ci=ci, stores=stores, environments=["internal", "beta", "production"])
                    items, _notes = scaffold_items(deploy_plan, TEMPLATES, None, "mobile")
                    item = next(i for i in items if i.source.name == Path(source).name)
                    from rapid_os.domain.security import render_conditionals
                    text = render_conditionals(item.source.read_text(encoding="utf-8"), item.regions)
                    for old, new in item.substitutions.items():
                        text = text.replace(old, new)
                    self.assertEqual(deploy_checks.store_release_without_approval(ci, text), [])
                    self.assertEqual(text.count("eas submit --platform"), 3)
                    self.assertNotIn("<<APP_DIR>>", text)
                    self.assertNotIn("<<EAS_PLATFORM>>", text)

    def test_the_check_finds_an_upload_without_approval_in_each_ci(self):
        cases = {
            "github-actions": "jobs:\n  ship:\n    runs-on: ubuntu-latest\n    steps:\n      - run: eas submit -p ios\n",
            "gitlab-ci": "ship:\n  script:\n    - bundle exec fastlane android release\n",
            "jenkins": "stage('Ship') {\n  steps {\n    sh 'bundle exec fastlane ios release'\n  }\n}\n",
        }
        for ci, text in cases.items():
            with self.subTest(ci=ci):
                self.assertEqual(len(deploy_checks.store_release_without_approval(ci, text)), 1)

    def test_eas_json_matches_the_plan(self):
        for stores in (["app-store"], ["google-play"], ["app-store", "google-play"]):
            with self.subTest(stores=stores):
                deploy_plan = plan(stores=stores, environments=["internal", "beta", "production"])
                text = eas_json(deploy_plan)
                self.assertEqual(deploy_checks.eas_json_problems(text, stores, deploy_plan.environments), [])
                data = json.loads(text)
                self.assertEqual("android" in data["submit"]["beta"], "google-play" in stores)
                self.assertEqual("ios" in data["submit"]["beta"], "app-store" in stores)

    def test_eas_json_problems(self):
        problems = deploy_checks.eas_json_problems('{"build": {}, "submit": {"internal": {"ios": {}}}}',
                                                   ["app-store", "google-play"], ["internal", "production"])
        self.assertTrue(any("production" in p and "build" in p for p in problems))
        self.assertTrue(any("preview" in p for p in problems))
        self.assertTrue(any("`internal` no tiene `android`" in p for p in problems))
        self.assertTrue(any("submit `production`" in p for p in problems))
        self.assertTrue(deploy_checks.eas_json_problems("{", [], [])[0].startswith("no es JSON"))

    def test_signing_checks(self):
        self.assertEqual(len(deploy_checks.tracked_signing_material(
            ["mobile/upload.jks", "android/key.properties", "ios/dist.p12", "src/app.ts"])), 3)
        self.assertEqual(deploy_checks.gitignore_signing_gaps(["\n".join(EXPO_GITIGNORE)]), [])
        self.assertEqual(len(deploy_checks.gitignore_signing_gaps(["node_modules/\n*.jks\n"])), 4)


def rendered(item) -> str:
    text = render_conditionals(item.source.read_text(encoding="utf-8"), item.regions or frozenset())
    for old, new in item.substitutions.items():
        text = text.replace(old, new)
    return text


def project_with(root: Path, mobile: str, gitignore: list[str]) -> None:
    """A mobile app beside a FastAPI backend, in a git repository: the app lives in `mobile/`."""
    state = SetupState(
        stacks={"mobile": StackChoice(mobile, "catalog"), "backend": StackChoice("python-fastapi", "catalog")},
        topology="mobile-backend", archetype="mvp", ai=False, agents=("codex",), test_command=(), services=(),
        docs={"brief": DocState("skipped")},
    )
    (root / ".rapid-os").mkdir()
    (root / ".rapid-os" / "setup.json").write_text(json.dumps(state.to_dict()), encoding="utf-8")
    (root / "mobile").mkdir()
    (root / "mobile" / ".gitignore").write_text("\n".join(gitignore) + "\n", encoding="utf-8")
    git(root, "init", "-q")
    git(root, "add", "mobile")
    git(root, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "init")


FLUTTER_GITIGNORE = json.loads(
    (TEMPLATES / "stacks" / "mobile" / "flutter.json").read_text(encoding="utf-8"))["gitignore"]


@unittest.skipUnless(shutil.which("git"), "git is needed for the signing check")
class FastlaneFlutterTests(unittest.TestCase):
    """A Flutter app released with fastlane to both stores, through GitHub Actions."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        project_with(self.root, "flutter", FLUTTER_GITIGNORE)
        self.plan = plan(platform="fastlane", environments=["internal", "beta", "production"])
        self.run_ = DeployRun("run-1", self.plan, self.root, self.root)

    def tearDown(self):
        self.temp.cleanup()

    def fill(self):
        for path in [self.root / "mobile" / "fastlane" / "Fastfile", self.root / "mobile" / "fastlane" / "Appfile",
                     self.root / WORKFLOW]:
            lines = [line if line.lstrip().startswith(("#", "//")) else re.sub(r"<<[A-Z0-9_]+>>", "demo", line)
                     for line in path.read_text(encoding="utf-8").splitlines()]
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def verify(self, runner=None, which=None):
        which = which or (lambda name: shutil.which(name) if name == "git" else None)
        return verify(self.run_, TEMPLATES, which=which, runner=runner or subprocess.run)

    def test_scaffold_writes_the_fastlane_files_and_the_pipeline(self):
        result = scaffold(self.run_, TEMPLATES)
        self.assertEqual(result["written"], ["mobile/fastlane/Fastfile", "mobile/fastlane/Appfile", "mobile/Gemfile",
                                             WORKFLOW])
        fastfile = (self.root / "mobile" / "fastlane" / "Fastfile").read_text(encoding="utf-8")
        self.assertIn('sh("flutter", "build", "appbundle", "--release")', fastfile)
        self.assertIn('sh("flutter", "build", "ipa", "--release")', fastfile)
        self.assertNotIn("gradle(task:", fastfile)
        self.assertNotIn("<<IOS_SCHEME>>", fastfile)
        self.assertIn("<<TESTFLIGHT_GROUP>>", fastfile)
        workflow = (self.root / WORKFLOW).read_text(encoding="utf-8")
        for job in ("android-internal", "android-beta", "android-production", "ios-internal", "ios-beta",
                    "ios-production"):
            self.assertIn(f"  {job}:", workflow)
        self.assertIn("android/key.properties", workflow)
        self.assertIn("subosito/flutter-action", workflow)

    def test_verify_passes_once_filled(self):
        scaffold(self.run_, TEMPLATES)
        self.fill()
        result = self.verify()
        statuses = {item["check"]: item["status"] for item in result["checks"]}
        self.assertTrue(result["passed"], result["checks"])
        for check in ("Fastfile: lanes beta y release por plataforma", "subidas a las tiendas con aprobación manual",
                      "iOS en macOS", "material de firma fuera de git", ".gitignore cubre el material de firma"):
            self.assertEqual(statuses[check], "PASS", check)
        self.assertEqual(statuses["fastlane lanes"], "SKIPPED")
        self.assertEqual(result["person_commands"],
                         ["bundle exec fastlane ios beta", "bundle exec fastlane android beta"])

    def test_signing_literals_and_an_ios_job_on_linux_fail(self):
        scaffold(self.run_, TEMPLATES)
        self.fill()
        gradle = self.root / "mobile" / "android" / "app" / "build.gradle.kts"
        gradle.parent.mkdir(parents=True)
        gradle.write_text('android {\n  signingConfigs { create("release") { storePassword = "hunter2" } }\n}\n',
                          encoding="utf-8")
        workflow = self.root / WORKFLOW
        workflow.write_text(workflow.read_text(encoding="utf-8").replace("runs-on: macos-latest", "runs-on: ubuntu-latest"),
                            encoding="utf-8")
        result = self.verify()
        statuses = {item["check"]: item["status"] for item in result["checks"]}
        self.assertFalse(result["passed"])
        self.assertEqual(statuses["Gradle: sin contraseñas de firma"], "FAIL")
        self.assertEqual(statuses["iOS en macOS"], "FAIL")

    def test_rapid_os_only_lists_the_lanes(self):
        scaffold(self.run_, TEMPLATES)
        self.fill()
        (self.root / "mobile" / "Gemfile.lock").write_text("GEM\n", encoding="utf-8")
        spy = SpyRunner()
        verify(self.run_, TEMPLATES, which=lambda name: shutil.which(name) or f"/bin/{name}", runner=spy)
        self.assertIn(["exec", "fastlane", "lanes"], [call[1:] for call in spy.calls])
        for call in spy.calls:
            if "fastlane" in call:
                self.assertEqual(call[call.index("fastlane") + 1:], ["lanes"])
            for token in (*FORBIDDEN, "match"):
                with self.subTest(call=call, token=token):
                    self.assertFalse(any(token in part for part in call[1:]), call)


class FastlaneTemplateTests(unittest.TestCase):
    CI = {"github-actions": "fastlane.yml", "gitlab-ci": "fastlane.yml", "jenkins": "fastlane.Jenkinsfile"}
    STORES = {"flutter": (["app-store"], ["google-play"], ["app-store", "google-play"]),
              "android-kotlin": (["google-play"],), "ios-swift": (["app-store"],)}
    TRACKS = (["internal"], ["internal", "production"], ["internal", "beta", "production"])

    def test_every_combination_renders_a_sound_fastfile_and_pipeline(self):
        for stack, store_sets in self.STORES.items():
            for stores in store_sets:
                for tracks in self.TRACKS:
                    for ci in self.CI:
                        with self.subTest(stack=stack, stores=stores, tracks=tracks, ci=ci):
                            deploy_plan = plan(platform="fastlane", ci=ci, stores=stores, environments=tracks)
                            items, _notes = scaffold_items(deploy_plan, TEMPLATES, None, "mobile", stack)
                            texts = {item.target: rendered(item) for item in items}
                            fastfile = texts["mobile/fastlane/Fastfile"]
                            self.assertEqual(deploy_checks.fastfile_problems(fastfile, stores), [])
                            self.assertNotRegex(fastfile, r"(?m)^#\s*(if \S+|endif)\s*$")
                            self.assertEqual("platform :android" in fastfile, "google-play" in stores)
                            self.assertEqual("platform :ios" in fastfile, "app-store" in stores)
                            self.assertEqual("<<TESTFLIGHT_GROUP>>" in fastfile,
                                             "app-store" in stores and "beta" in tracks)
                            pipeline = next(text for target, text in texts.items() if "mobile/" not in target)
                            self.assertEqual(deploy_checks.store_release_without_approval(ci, pipeline), [])
                            self.assertEqual(deploy_checks.ios_job_without_macos(ci, pipeline), [])
                            uploads = len(re.findall(r"fastlane (?:android|ios) (?:beta|release)", pipeline))
                            self.assertEqual(uploads, len(stores) * len(tracks))
                            if ci == "github-actions":
                                self.assertEqual(deploy_checks.unpinned_actions(pipeline), [])

    @unittest.skipUnless(shutil.which("ruby"), "ruby checks the Fastfile syntax")
    def test_the_fastfiles_are_valid_ruby(self):
        for stack, store_sets in self.STORES.items():
            for stores in store_sets:
                deploy_plan = plan(platform="fastlane", stores=stores, environments=["internal", "beta", "production"])
                items, _notes = scaffold_items(deploy_plan, TEMPLATES, None, "", stack)
                for item in items:
                    if item.target.startswith("fastlane/") or item.target == "Gemfile":
                        with self.subTest(stack=stack, stores=stores, file=item.target):
                            proc = subprocess.run(["ruby", "-c", "-e", rendered(item)], capture_output=True, text=True)
                            self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_an_expo_app_gets_a_note_instead_of_a_fastfile(self):
        items, notes = scaffold_items(plan(platform="fastlane"), TEMPLATES, None, "mobile", "expo")
        self.assertFalse([item for item in items if "Fastfile" in item.target])
        self.assertTrue(any("npx expo prebuild" in note for note in notes))

    def test_the_fastlane_checks(self):
        self.assertEqual(len(deploy_checks.fastfile_problems("platform :android do\n  lane :beta do\n  end\nend\n",
                                                             ["google-play", "app-store"])), 3)
        self.assertEqual(len(deploy_checks.fastfile_problems(
            'platform :android do\n  lane :beta do\n  end\n  lane :release do\n'
            '    upload_to_play_store(json_key: "play.json")\n  end\nend\n', ["google-play"])), 1)
        self.assertEqual(deploy_checks.gradle_signing_literals('storePassword = System.getenv("P")\n'), [])
        self.assertEqual(len(deploy_checks.gradle_signing_literals("keyPassword 'secret'\n")), 1)
        jobs = "jobs:\n  ios:\n    runs-on: ubuntu-latest\n    steps:\n      - run: bundle exec fastlane ios beta\n"
        self.assertEqual(len(deploy_checks.ios_job_without_macos("github-actions", jobs)), 1)


if __name__ == "__main__":
    unittest.main()
