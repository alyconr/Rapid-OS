"""`/rapid-deploy` for a mobile app: the store plan, its rules, the store options of recommend and the hand-over.

Rapid OS never builds, signs or publishes the app: these tests cover only what it plans and tells the person."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest

from rapid_os.domain.deploy_plan import (
    PROFILES,
    STORE_PLATFORMS,
    STORE_TRACKS,
    DeployPlan,
    deploy_plan_error,
    deploy_platforms,
    profile_rule_error,
)
from rapid_os.domain.scanner import build_project_model
from rapid_os.orchestration import deploy
from rapid_os.orchestration.deploy_artifacts import scaffold_items

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"

STORE_PLAN = {
    "profile": "mvp",
    "platform": "eas",
    "iac": "native",
    "ci": "github-actions",
    "environments": ["internal", "production"],
    "stores": ["app-store", "google-play"],
    "secrets_strategy": "EXPO_TOKEN y las credenciales de EAS en el gestor de secretos del CI",
    "rollback": "Detener el despliegue por fases en Google Play; pausar la publicación por fases en la App Store",
    "smoke_check": "El build de la pista internal se instala y abre",
}
HOSTING_PLAN = {
    "profile": "mvp",
    "platform": "render",
    "iac": "native",
    "ci": "github-actions",
    "environments": ["staging", "production"],
    "secrets_strategy": "Variables de Render",
    "rollback": "Rollback de Render",
    "smoke_check": "GET /health",
}


def store_plan(**changes) -> DeployPlan:
    return DeployPlan.from_dict({**STORE_PLAN, **changes})


def recommend(**kwargs):
    args = {"profile": None, "archetype": None, "workloads": {"static": False, "ssr": [], "server": []},
            "services": [], "detected": [], "docker": False, "needs": [], "templates_dir": TEMPLATES}
    args.update(kwargs)
    return deploy.recommend(**args)


class StorePlanTests(unittest.TestCase):
    def test_a_store_plan_round_trips_and_is_valid(self):
        original = store_plan()
        self.assertEqual(original.stores, ("app-store", "google-play"))
        self.assertEqual(DeployPlan.from_dict(original.to_dict()), original)
        self.assertIsNone(deploy_plan_error(original.to_dict(), TEMPLATES))

    def test_stores_enter_the_payload_only_when_set(self):
        self.assertNotIn("stores", DeployPlan.from_dict(HOSTING_PLAN).to_dict())
        self.assertEqual(store_plan().to_dict()["stores"], ["app-store", "google-play"])

    def test_an_unknown_or_repeated_store_is_invalid(self):
        for stores in (["play-store"], ["app-store", "app-store"]):
            with self.subTest(stores=stores), self.assertRaises(ValueError):
                store_plan(stores=stores)

    def test_the_store_rules(self):
        cases = {
            "necesita stores": {"stores": []},
            "iac 'native'": {"iac": "none"},
            "son pistas": {"environments": ["staging", "production"]},
            "un prototipo no sale a producción": {"profile": "prototype", "ci": "none"},
            "una pista de prueba": {"environments": ["production"]},
            "pipeline de CI/CD": {"profile": "corporate", "ci": "none",
                                  "environments": ["internal", "beta", "production"]},
        }
        for needle, changes in cases.items():
            with self.subTest(needle=needle):
                error = profile_rule_error(store_plan(**changes))
                self.assertIsNotNone(error)
                self.assertIn(needle, error)
                self.assertTrue(deploy_plan_error({**STORE_PLAN, **changes}, TEMPLATES).startswith("RAPID1445"))

    def test_every_profile_accepts_its_recommended_tracks(self):
        profiles, _free = deploy.load_deploy_data(TEMPLATES)
        for profile_id in PROFILES:
            environments = profiles["profiles"][profile_id]["store_environments"]
            ci = "none" if profile_id == "prototype" else "github-actions"
            for platform in STORE_PLATFORMS:
                with self.subTest(profile=profile_id, platform=platform):
                    self.assertTrue(set(environments) <= set(STORE_TRACKS))
                    plan = store_plan(profile=profile_id, platform=platform, ci=ci, environments=environments)
                    self.assertIsNone(profile_rule_error(plan))

    def test_a_hosting_plan_has_no_stores(self):
        error = profile_rule_error(DeployPlan.from_dict({**HOSTING_PLAN, "stores": ["google-play"]}))
        self.assertIn("plataforma de tiendas", error)

    def test_store_platforms_have_guides_with_official_sources(self):
        guides = set(deploy_platforms(TEMPLATES))
        for platform in STORE_PLATFORMS:
            with self.subTest(platform=platform):
                self.assertIn(platform, guides)
                text = (TEMPLATES / "deploy" / f"{platform}.md").read_text(encoding="utf-8")
                self.assertIn("## Fuentes oficiales", text)
                self.assertIn("no construye, no firma ni publica", text)
                for track in STORE_TRACKS:
                    self.assertIn(f"| {track} |", text)


class StoreCiTargetTests(unittest.TestCase):
    def test_a_store_plan_writes_its_own_pipeline(self):
        expected = {
            "github-actions": ".github/workflows/rapid-release-mobile.yml",
            "gitlab-ci": ".gitlab/ci/rapid-mobile.yml",
            "jenkins": "Jenkinsfile.mobile",
        }
        for ci, target in expected.items():
            with self.subTest(ci=ci):
                self.assertEqual(deploy.ci_target(store_plan(ci=ci)), target)
                hosting = DeployPlan.from_dict({**HOSTING_PLAN, "ci": ci})
                self.assertEqual(deploy.ci_target(hosting), deploy.CI_TARGETS[ci])
        self.assertIsNone(deploy.ci_target(store_plan(ci="none")))

    def test_scaffold_without_a_template_says_so(self):
        items, notes = scaffold_items(store_plan(platform="fastlane"), TEMPLATES, "TypeScript", "", "expo")
        self.assertEqual([item.target for item in items], [".github/workflows/rapid-release-mobile.yml"])
        self.assertTrue(any("No hay plantilla de Fastfile para expo" in note for note in notes))


class StoreRecommendTests(unittest.TestCase):
    def test_an_app_alone_gets_only_store_options(self):
        result = recommend(workloads={"static": False, "ssr": [], "server": [], "mobile": ["expo"]})
        self.assertEqual(result["options"], [])
        options = result["mobile_options"]
        self.assertEqual([option["platform"] for option in options], ["eas", "fastlane"])
        self.assertEqual(options[0]["stores"], ["app-store", "google-play"])
        self.assertEqual(options[0]["environments"], ["internal", "production"])
        self.assertEqual(options[0]["iac"], "native")
        self.assertIn("EAS Build", options[0]["free_tier"]["items"][0]["service"])
        self.assertEqual({account["store"] for account in result["store_accounts"]}, {"app-store", "google-play"})
        for account in result["store_accounts"]:
            self.assertTrue(account["source"].startswith("https://"))
        self.assertIn("tiendas", result["note"])

    def test_a_native_app_reaches_its_store_and_skips_eas(self):
        for stack, store in (("android-kotlin", "google-play"), ("ios-swift", "app-store")):
            with self.subTest(stack=stack):
                result = recommend(workloads={"static": False, "ssr": [], "server": [], "mobile": [stack]})
                self.assertEqual([o["platform"] for o in result["mobile_options"]], ["fastlane"])
                self.assertEqual(result["mobile_options"][0]["stores"], [store])
                self.assertIn("eas", [item["platform"] for item in result["excluded"]])

    def test_an_app_with_a_backend_gets_both_lists(self):
        result = recommend(workloads={"static": False, "ssr": [], "server": ["Python"], "mobile": ["flutter"]})
        self.assertTrue(result["options"])
        self.assertEqual([o["platform"] for o in result["mobile_options"]], ["fastlane"])

    def test_what_the_repository_uses_goes_first(self):
        result = recommend(workloads={"mobile": ["expo"]}, detected=["fastlane"])
        self.assertEqual(result["mobile_options"][0]["platform"], "fastlane")

    def test_corporate_and_prototype_tracks(self):
        corporate = recommend(profile="corporate", workloads={"mobile": ["expo"]})
        self.assertEqual(corporate["mobile_options"][0]["environments"], ["internal", "beta", "production"])
        prototype = recommend(profile="prototype", workloads={"mobile": ["expo"]})
        self.assertEqual(prototype["mobile_options"][0]["environments"], ["internal"])
        self.assertEqual(prototype["mobile_options"][0]["ci"], "none")

    def test_without_an_app_nothing_changes(self):
        result = recommend(workloads={"static": True, "ssr": [], "server": []})
        self.assertNotIn("mobile_options", result)
        self.assertNotIn("store_accounts", result)

    def test_the_mobile_stack_is_a_workload(self):
        stack = lambda stack_id: SimpleNamespace(id=stack_id)  # noqa: E731
        state = SimpleNamespace(stacks={"mobile": stack("expo"), "backend": stack("python-fastapi")})
        workloads = deploy.workloads_from_setup(state, TEMPLATES)
        self.assertEqual(workloads["mobile"], ["expo"])
        self.assertTrue(workloads["server"])
        self.assertNotIn("mobile", deploy.workloads_from_setup(SimpleNamespace(stacks={}), TEMPLATES))

    def test_the_lines_show_the_stores_and_the_accounts(self):
        lines = "\n".join(deploy.recommend_lines(recommend(workloads={"mobile": ["expo"]})))
        self.assertIn("App móvil, a las tiendas:", lines)
        self.assertIn("1. eas (expo)", lines)
        self.assertIn("Cuenta de app-store", lines)
        self.assertIn("Cuenta de google-play", lines)

    def test_profiles_data_for_the_stores(self):
        profiles, _free = deploy.load_deploy_data(TEMPLATES)
        guides = set(deploy_platforms(TEMPLATES))
        for profile_id, rules in profiles["profiles"].items():
            for platform in rules["prefer"]:
                self.assertEqual(profiles["platforms"][platform]["kind"], "hosting", platform)
            for platform in rules["mobile_prefer"]:
                with self.subTest(profile=profile_id, platform=platform):
                    self.assertEqual(profiles["platforms"][platform]["kind"], "store")
                    self.assertIn(platform, guides)
                    self.assertIn(platform, STORE_PLATFORMS)


class StoreHandoverTests(unittest.TestCase):
    def test_eas_hands_over_the_commands_and_never_publishes(self):
        handover = deploy.deploy_handover(store_plan())
        self.assertEqual(handover["person_commands"], ["eas credentials", "eas build --profile preview"])
        self.assertIn(".github/workflows/rapid-release-mobile.yml", handover["who_deploys"])
        self.assertIn("aprobación manual", handover["who_deploys"])
        self.assertIn("no construye, no firma ni publica", handover["never"])
        self.assertIn("  Tiendas: app-store, google-play", deploy.deploy_handover_lines(handover))

    def test_fastlane_hands_over_a_beta_lane_per_store(self):
        handover = deploy.deploy_handover(store_plan(platform="fastlane", ci="none"))
        self.assertEqual(handover["person_commands"],
                         ["bundle exec fastlane ios beta", "bundle exec fastlane android beta"])
        self.assertIn("desde su máquina", handover["who_deploys"])

    def test_a_hosting_handover_is_unchanged(self):
        handover = deploy.deploy_handover(DeployPlan.from_dict(HOSTING_PLAN))
        self.assertIn(".github/workflows/rapid-deploy.yml", handover["who_deploys"])
        self.assertNotIn("Tiendas", "\n".join(deploy.deploy_handover_lines(handover)))


class StoreDetectionAndPlaybookTests(unittest.TestCase):
    def test_eas_json_and_a_fastfile_are_deploy_providers(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "eas.json").write_text("{}", encoding="utf-8")
            (root / "fastlane").mkdir()
            (root / "fastlane" / "Fastfile").write_text("default_platform(:android)\n", encoding="utf-8")
            (root / "Fastfile").write_text("", encoding="utf-8")
            facts = [fact for fact in build_project_model(root).facts if fact.category == "deploy_provider"]
            self.assertEqual(sorted(fact.value for fact in facts), ["eas", "fastlane"])

    def test_the_playbook_and_the_shortcut_cover_the_stores(self):
        playbook = json.loads((TEMPLATES / "modes" / "deploy.json").read_text(encoding="utf-8"))
        author = playbook["instructions"]["author_spec"]
        for needle in ("mobile_options", "dos veces", "store_accounts", "Info.plist", "pausar la publicación por fases",
                       "Nunca ejecutes `eas build`"):
            self.assertIn(needle, author)
        shortcut = (TEMPLATES / "shortcuts" / "rapid-deploy.md").read_text(encoding="utf-8")
        self.assertIn("nunca publica en las tiendas", shortcut)


if __name__ == "__main__":
    unittest.main()
