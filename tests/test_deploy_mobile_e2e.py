"""Store releases with EAS end to end: scaffold writes eas.json and the release pipeline under the app's folder,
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


if __name__ == "__main__":
    unittest.main()
