"""`/rapid-deploy` units: the deploy plan, the recommendation, the policy, the checks, scaffold and verify.

Rapid OS generates and verifies deployment artifacts; it never deploys. End-to-end runs are in
test_deploy_mode_e2e.py."""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

from rapid_os.domain import deploy_checks
from rapid_os.domain.deploy_plan import PROFILES, TERRAFORM_PLATFORMS, DeployPlan, deploy_plan_error, deploy_platforms
from rapid_os.domain.evals import is_deploy_verify_label
from rapid_os.domain.policy import DEPLOY_GATE_ID, ExecutionClass, ExecutionPolicyEvaluator, RiskLevel
from rapid_os.domain.scanner import build_project_model
from rapid_os.domain.specs import SpecMode, SpecRevision
from rapid_os.orchestration import deploy
from rapid_os.orchestration.deploy_artifacts import (
    CI_PLATFORMS,
    CI_TEMPLATE_SUFFIX,
    DeployRun,
    scaffold,
    scaffold_items,
    verify,
)

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"
DEPLOY = TEMPLATES / "deploy"

PLAN = {
    "profile": "mvp",
    "platform": "gcp",
    "iac": "terraform",
    "ci": "github-actions",
    "environments": ["staging", "production"],
    "secrets_strategy": "Secret Manager",
    "rollback": "Revisión anterior",
    "smoke_check": "GET /health",
}


def tfvars_alignment(text: str) -> list[str]:
    """What `terraform fmt` would change in a tfvars of simple `key = value` lines: in each run of consecutive
    assignments, the `=` sits one space after the longest key (a blank or comment line ends the run)."""
    problems, block = [], []

    def close():
        if block:
            width = max(len(key) for _number, key, _gap in block)
            problems.extend(f"línea {number}: {key}" for number, key, gap in block if len(key) + len(gap) != width + 1)
        block.clear()

    for number, line in enumerate(text.splitlines(), start=1):
        match = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)( +)= ", line)
        if match:
            block.append((number, match.group(1), match.group(2)))
        else:
            close()
    close()
    return problems


def plan(**changes) -> DeployPlan:
    return DeployPlan.from_dict({**PLAN, **changes})


def spec(mode=SpecMode.DEPLOY, deploy_plan=None, **extra) -> SpecRevision:
    return SpecRevision(spec_id="deploy-demo", title="Despliegue", mode=mode, deploy_plan=deploy_plan, **extra)


class DeployPlanTests(unittest.TestCase):
    def test_ci_auth_chooses_how_jenkins_reaches_the_cloud(self):
        keyless = plan(ci="jenkins", platform="aws", ci_auth="OIDC")
        self.assertEqual(keyless.ci_auth, "oidc")
        self.assertTrue(keyless.keyless)
        self.assertEqual(DeployPlan.from_dict(keyless.to_dict()), keyless)
        self.assertIsNone(deploy_plan_error(keyless.to_dict(), TEMPLATES))
        self.assertFalse(plan(ci="jenkins").keyless)
        self.assertTrue(plan(ci="gitlab-ci").keyless)
        # Without the fields the plan, and so the spec digest, is the same as before 3.4.
        self.assertNotIn("ci_auth", plan(ci="jenkins").to_dict())
        self.assertNotIn("ci_auth_reason", plan(ci="jenkins").to_dict())
        with self.assertRaises(ValueError):
            plan(ci="jenkins", ci_auth="vault")

        for changes, needle in (
            ({"ci": "github-actions", "ci_auth": "oidc"}, "is only used with ci 'jenkins'"),
            ({"ci": "jenkins", "platform": "cloudflare", "iac": "native", "ci_auth": "oidc"}, "is only used with ci"),
            ({"ci": "jenkins", "ci_auth": "oidc", "ci_auth_reason": "x"}, "ci_auth_reason is only used"),
        ):
            with self.subTest(changes=changes):
                self.assertIn(needle, deploy_plan_error(plan(**changes).to_dict(), TEMPLATES))

    def test_corporate_jenkins_is_keyless_or_says_why(self):
        corporate = {"profile": "corporate", "ci": "jenkins"}
        for changes, ok in (({}, False), ({"ci_auth": "store"}, False), ({"ci_auth": "oidc"}, True),
                            ({"ci_auth": "store", "ci_auth_reason": "Jenkins está en una red sin salida"}, True)):
            with self.subTest(changes=changes):
                error = deploy_plan_error(plan(**corporate, **changes).to_dict(), TEMPLATES)
                if ok:
                    self.assertIsNone(error)
                else:
                    self.assertIn("RAPID1445", error)
                    self.assertIn("ci_auth 'oidc'", error)
        # An MVP may keep the credential store without a reason.
        self.assertIsNone(deploy_plan_error(plan(ci="jenkins", ci_auth="store").to_dict(), TEMPLATES))

    def test_a_valid_plan_round_trips(self):
        original = plan(code_facts=[{"fact": "Puerto 8000", "source": "app.py:3"}], cost="paid")
        self.assertEqual(DeployPlan.from_dict(original.to_dict()), original)
        self.assertIsNone(deploy_plan_error(original.to_dict(), TEMPLATES))

    def test_the_profile_rules(self):
        cases = {
            "prototype con Terraform": {"profile": "prototype"},
            "corporate sin Terraform": {"profile": "corporate", "iac": "native"},
            "corporate sin CI": {"profile": "corporate", "ci": "none"},
            "Terraform fuera de las nubes": {"platform": "vercel"},
        }
        for label, changes in cases.items():
            with self.subTest(label):
                message = deploy_plan_error({**PLAN, **changes}, TEMPLATES)
                self.assertIsNotNone(message)
                self.assertTrue(message.startswith("RAPID1445"), message)

    def test_shape_errors(self):
        for changes in ({"environments": []}, {"environments": ["prod", "PROD"]}, {"artifacts": ["../x"]},
                        {"artifacts": [".rapid-os/x"]}, {"cost": "cheap"}, {"platform": "heroku"},
                        {"code_facts": [{"fact": "", "source": "a.py"}]}, {"unknown": 1}):
            with self.subTest(changes=changes):
                self.assertTrue(deploy_plan_error({**PLAN, **changes}, TEMPLATES).startswith("RAPID1445"))
        self.assertTrue(deploy_plan_error(None, TEMPLATES).startswith("RAPID1445"))

    def test_a_spec_without_a_plan_keeps_its_digest_payload(self):
        without = spec(mode=SpecMode.FEATURE)
        self.assertNotIn("deploy_plan", without._canonical_content_payload())
        with_plan = spec(deploy_plan=plan())
        self.assertEqual(with_plan._canonical_content_payload()["deploy_plan"]["platform"], "gcp")
        self.assertNotEqual(without.content_digest, with_plan.content_digest)

    def test_every_platform_has_a_guide(self):
        platforms = set(deploy_platforms(TEMPLATES))
        self.assertTrue({"gcp", "aws", "azure", "cloudflare", "vercel"} <= platforms)
        self.assertFalse(platforms & {"recommend", "scaffold", "verify"})


class DeployPolicyTests(unittest.TestCase):
    def decide(self, deploy_plan):
        return ExecutionPolicyEvaluator().evaluate(spec(deploy_plan=deploy_plan))

    def test_mvp_is_architectural_with_the_deploy_gate(self):
        decision = self.decide(plan())
        self.assertEqual(decision.classification, ExecutionClass.ARCHITECTURAL)
        self.assertEqual(decision.risk, RiskLevel.HIGH)
        gates = {gate.id: gate for gate in decision.gates}
        self.assertIn(DEPLOY_GATE_ID, gates)
        self.assertFalse(gates[DEPLOY_GATE_ID].waivable)
        self.assertNotIn("gate.architecture", gates)

    def test_a_prototype_is_bounded(self):
        decision = self.decide(plan(profile="prototype", platform="vercel", iac="native", ci="none",
                                    environments=["production"]))
        self.assertEqual(decision.classification, ExecutionClass.BOUNDED)
        self.assertEqual(decision.risk, RiskLevel.MEDIUM)
        self.assertIn(DEPLOY_GATE_ID, {gate.id for gate in decision.gates})

    def test_corporate_adds_the_security_review(self):
        decision = self.decide(plan(profile="corporate"))
        self.assertIn("gate.security-review", {gate.id for gate in decision.gates})

    def test_only_rapid_deploy_verify_counts_for_the_gate(self):
        for label in ("rapid deploy verify", "rapid.exe deploy verify --json", "RAPID deploy verify"):
            self.assertTrue(is_deploy_verify_label(label), label)
        for label in ("python -c print(1)", "rapid deploy scaffold", "rapid deploy", None, "echo rapid deploy verify"):
            self.assertFalse(is_deploy_verify_label(label), label)


class RecommendTests(unittest.TestCase):
    def recommend(self, **kwargs):
        args = {"profile": None, "archetype": None, "workloads": {"static": False, "ssr": [], "server": []},
                "services": [], "detected": [], "docker": False, "needs": [], "templates_dir": TEMPLATES}
        args.update(kwargs)
        return deploy.recommend(**args)

    def platforms(self, result):
        return [option["platform"] for option in result["options"]]

    def test_the_profile_defaults_to_the_archetype(self):
        self.assertEqual(self.recommend(archetype="corporate")["profile"], "corporate")
        self.assertEqual(self.recommend(archetype="mvp")["profile"], "mvp")
        self.assertEqual(self.recommend()["profile_source"], "default")

    def test_a_static_frontend_goes_to_static_hosting(self):
        result = self.recommend(profile="prototype", workloads={"static": True, "ssr": [], "server": []})
        self.assertTrue(set(self.platforms(result)) <= {"vercel", "netlify", "cloudflare", "firebase-hosting"},
                        result["options"])

    def test_a_python_api_with_postgres_and_redis_fits_free_tiers_as_a_prototype(self):
        result = self.recommend(profile="prototype", workloads={"static": False, "ssr": [], "server": ["Python"]},
                                services=[("database", "postgresql"), ("cache", "redis")])
        first = result["options"][0]
        self.assertEqual(first["free_tier"]["coverage"], "full", first)
        self.assertEqual(first["iac"], "native")
        for item in first["free_tier"]["items"]:
            self.assertTrue(item["source"].startswith("https://"))
            self.assertRegex(item["checked"], r"^\d{4}-\d{2}-\d{2}$")

    def test_a_role_without_a_free_option_is_named(self):
        result = self.recommend(profile="prototype", workloads={"static": False, "ssr": [], "server": ["Python"]},
                                services=[("stream", "kafka")])
        coverages = {option["free_tier"]["coverage"] for option in result["options"]}
        self.assertNotIn("full", coverages)
        self.assertIn("stream (kafka)", json.dumps(result["options"]))

    def test_corporate_goes_to_a_cloud_with_terraform(self):
        result = self.recommend(profile="corporate", workloads={"static": False, "ssr": [], "server": ["Python"]},
                                services=[("database", "postgresql")])
        self.assertTrue(set(self.platforms(result)) <= set(TERRAFORM_PLATFORMS), result["options"])
        self.assertTrue(all(option["iac"] == "terraform" for option in result["options"]))
        self.assertTrue(all(option["ci"] != "none" for option in result["options"]))

    def test_existing_configuration_is_reused(self):
        result = self.recommend(profile="mvp", workloads={"static": False, "ssr": ["TypeScript"], "server": []},
                                detected=["vercel", "jenkins"])
        self.assertEqual(result["options"][0]["platform"], "vercel")
        self.assertEqual(result["options"][0]["ci"], "jenkins")

    def test_needs_exclude_platforms_and_say_why(self):
        result = self.recommend(profile="prototype", workloads={"static": False, "ssr": [], "server": ["TypeScript"]},
                                needs=["local-files"])
        self.assertNotIn("cloudflare", self.platforms(result))
        self.assertIn("cloudflare", [item["platform"] for item in result["excluded"]])

    def test_unknown_profile_or_need_is_rapid1449(self):
        for kwargs in ({"profile": "startup"}, {"needs": ["gpu"]}):
            with self.subTest(kwargs=kwargs), self.assertRaises(deploy.DeployError) as caught:
                self.recommend(**kwargs)
            self.assertEqual(caught.exception.code, "RAPID1449")

    def test_profiles_data_agrees_with_the_plan_rules(self):
        profiles, free = deploy.load_deploy_data(TEMPLATES)
        guides = set(deploy_platforms(TEMPLATES))
        self.assertEqual(set(profiles["profiles"]), set(PROFILES))
        for profile_id, rules in profiles["profiles"].items():
            for platform in rules["prefer"]:
                with self.subTest(profile=profile_id, platform=platform):
                    self.assertIn(platform, profiles["platforms"])
                    self.assertIn(platform, guides)
        for entry in free["entries"]:
            with self.subTest(entry=entry.get("service")):
                self.assertTrue(entry["source"].startswith("https://"))
                self.assertRegex(entry["checked"], r"^\d{4}-\d{2}-\d{2}$")

    def test_codegraph_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = deploy._codegraph_state(root, {}, which=lambda _name: None)
            self.assertEqual(state, {"cli": "missing", "indexed": False, "in_project_rules": False})
            (root / ".codegraph").mkdir()
            state = deploy._codegraph_state(root, {"extras": ["codegraph"]}, which=lambda name: f"/bin/{name}")
            self.assertEqual(state["indexed"], True)
            self.assertEqual(state["cli"], "installed")
            disabled = deploy._codegraph_state(root, {"extras_disabled": ["codegraph"]}, which=lambda name: name)
            self.assertEqual(disabled, {"cli": "disabled", "indexed": False, "in_project_rules": False})


class DeployChecksTests(unittest.TestCase):
    def test_placeholders_in_comments_are_hints(self):
        text = "# Comprobación: <<SMOKE_CHECK>>\n// <<X>>\nname = \"<<APP_NAME>>\"\nport = <<PORT_2>>\n"
        self.assertEqual(deploy_checks.leftover_placeholders(text), ["line 3: <<APP_NAME>>", "line 4: <<PORT_2>>"])

    def test_actions_must_be_pinned_with_their_version(self):
        sha = "a" * 40
        text = (f"- uses: actions/checkout@{sha} # v7.0.1\n- uses: actions/setup-node@v4\n"
                f"- uses: foo/bar@{sha}\n- uses: ./local\n")
        problems = deploy_checks.unpinned_actions(text)
        self.assertEqual(len(problems), 2)
        self.assertIn("actions/setup-node@v4", problems[0])

    def test_dockerfile_user_and_healthcheck(self):
        good = "FROM a AS b\nUSER root\nFROM c\nUSER app\nHEALTHCHECK CMD true\n"
        self.assertEqual(deploy_checks.dockerfile_problems(good), [])
        self.assertEqual(len(deploy_checks.dockerfile_problems("FROM c\nRUN x\n")), 2)
        self.assertIn("USER 0", deploy_checks.dockerfile_problems("FROM c\nUSER 0\nHEALTHCHECK CMD true\n")[0])

    def test_production_approval_per_ci(self):
        self.assertEqual(deploy_checks.missing_production_approval("github-actions", "    environment: production\n"), [])
        self.assertEqual(deploy_checks.missing_production_approval("gitlab-ci", "      when: manual\n"), [])
        self.assertEqual(deploy_checks.missing_production_approval("jenkins", "input message: 'ok'"), [])
        self.assertTrue(deploy_checks.missing_production_approval("github-actions", "environment: staging\n"))

    def test_secret_literals(self):
        self.assertTrue(deploy_checks.secret_literals("key = AKIAABCDEFGHIJKLMNOP"))
        self.assertTrue(deploy_checks.secret_literals("-----BEGIN RSA PRIVATE KEY-----"))
        self.assertEqual(deploy_checks.secret_literals("token = ${{ secrets.CLOUDFLARE_API_TOKEN }}"), [])

    def test_static_cloud_credentials(self):
        """A keyless pipeline names no long-lived cloud key: not in a variable, a login or a key file."""
        for line in ('    AWS_SECRET_ACCESS_KEY: $KEY',
                     '- az login --service-principal --username "$ID" --password "$AZURE_CLIENT_SECRET" -t "$T"',
                     '- az login --service-principal -u "$ID" -p "$SECRET" -t "$T"',
                     '- gcloud auth activate-service-account --key-file "$GCP_CREDENTIALS"',
                     "    credentials_json: ${{ secrets.GCP_KEY }}"):
            with self.subTest(line=line):
                self.assertEqual(len(deploy_checks.static_cloud_credentials(f"stages: []\n{line}\n")), 1)
        keyless = ("# Antes: AWS_SECRET_ACCESS_KEY y --key-file\n"
                   "- az login --service-principal -u \"$ID\" -t \"$T\" --federated-token \"$GITLAB_OIDC_TOKEN\"\n"
                   "- gcloud auth login --cred-file /tmp/gcp-credentials.json\n")
        self.assertEqual(deploy_checks.static_cloud_credentials(keyless), [])
        self.assertEqual(deploy_checks.static_cloud_credentials("x\nAWS_SECRET_ACCESS_KEY: y\n"),
                         ["line 2: an AWS access key (AWS_SECRET_ACCESS_KEY)"])


class TemplateContractTests(unittest.TestCase):
    def test_every_ci_template_exists_and_asks_before_production(self):
        for ci, suffix in CI_TEMPLATE_SUFFIX.items():
            for platform in CI_PLATFORMS:
                path = DEPLOY / "ci" / ci.replace("-", "_") / f"{platform}{suffix}"
                with self.subTest(path=path.name, ci=ci):
                    text = path.read_text(encoding="utf-8")
                    self.assertEqual(deploy_checks.missing_production_approval(ci, text), [])
                    self.assertEqual(deploy_checks.secret_literals(text), [])
                    if ci == "github-actions":
                        self.assertEqual(deploy_checks.unpinned_actions(text), [])

    def test_cloud_pipelines_are_keyless(self):
        """GitHub Actions and GitLab CI/CD reach AWS, Azure and GCP with OIDC: the audience each GitLab job asks for
        is the one the Terraform module trusts, and no pipeline names a long-lived key."""
        audiences = {"aws": ("aud: sts.amazonaws.com", 'client_id_list = ["sts.amazonaws.com"]'),
                     "azure": ("aud: api://AzureADTokenExchange", 'audience                  = ["api://AzureADTokenExchange"]'),
                     "gcp": ("aud: $CI_SERVER_URL", "allowed_audiences = [local.gitlab_url]")}
        for platform in TERRAFORM_PLATFORMS:
            main = (DEPLOY / "terraform" / platform / "main.tf").read_text(encoding="utf-8")
            for ci in ("github-actions", "gitlab-ci"):
                path = DEPLOY / "ci" / ci.replace("-", "_") / f"{platform}{CI_TEMPLATE_SUFFIX[ci]}"
                text = path.read_text(encoding="utf-8")
                with self.subTest(platform=platform, ci=ci):
                    self.assertEqual(deploy_checks.static_cloud_credentials(text), [])
                    if ci == "gitlab-ci":
                        self.assertIn("id_tokens:\n    GITLAB_OIDC_TOKEN:\n      " + audiences[platform][0], text)
                        self.assertIn(audiences[platform][1], main)
            with self.subTest(platform=platform, module="trust"):
                self.assertIn('variable "gitlab_project_path"',
                              (DEPLOY / "terraform" / platform / "variables.tf").read_text(encoding="utf-8"))
                if platform == "gcp":
                    self.assertIn("assertion.project_path == '${var.gitlab_project_path}'", main)
                    self.assertIn("assertion.environment == '${var.environment}'", main)
                    self.assertIn('issuer_uri        = "${local.gitlab_url}/"', main)
                else:
                    self.assertIn("project_path:${var.gitlab_project_path}:ref_type:branch:ref:${var.gitlab_ref}",
                                  main)

    def test_every_terraform_module_pins_its_providers(self):
        providers = {
            "aws": {"aws": "6.75.0"},
            "azure": {"azurerm": "5.16.0", "random": "3.9.1"},
            "gcp": {"google": "8.12.0", "random": "3.9.1"},
        }
        for platform in TERRAFORM_PLATFORMS:
            text = (DEPLOY / "terraform" / platform / "versions.tf").read_text(encoding="utf-8")
            with self.subTest(platform=platform):
                self.assertIn("required_providers", text)
                for provider, version in providers[platform].items():
                    self.assertIn(f'source  = "hashicorp/{provider}"\n      version = "= {version}"', text)
                self.assertNotIn("~>", text)
                self.assertRegex(text, r"required_version")
                self.assertTrue((DEPLOY / "terraform" / platform / "environment.tfvars").is_file())

    def test_every_dockerfile_is_non_root_with_a_healthcheck(self):
        for path in sorted((DEPLOY / "docker").glob("*.Dockerfile")):
            with self.subTest(path=path.name):
                self.assertEqual(deploy_checks.dockerfile_problems(path.read_text(encoding="utf-8")), [])

    def test_the_wrangler_template_parses(self):
        text = (DEPLOY / "native" / "cloudflare" / "wrangler.toml").read_text(encoding="utf-8")
        self.assertEqual(deploy_checks.toml_problems(text), [])
        self.assertIn("[env.staging]", text)

    def test_the_playbook_asks_for_the_profile_and_uses_codegraph(self):
        playbook = json.loads((TEMPLATES / "modes" / "deploy.json").read_text(encoding="utf-8"))
        author = playbook["instructions"]["author_spec"]
        for needle in ("rapid deploy recommend --json", "codegraph_explore", "codegraph init",
                       "by reading the files", "Ask the profile first", "prototype never has Terraform"):
            self.assertIn(needle, author)
        self.assertIsNone(deploy_plan_error(playbook["spec_template"]["deploy_plan"], TEMPLATES))

    def test_the_shortcut_never_deploys(self):
        text = (TEMPLATES / "shortcuts" / "en" / "rapid-deploy.md").read_text(encoding="utf-8")
        self.assertIn("mode: deploy", text)
        self.assertIn("allowed-commands: next start check task finish status scan deploy", text)
        self.assertIn("it never deploys", text)
        self.assertIn("rapid deploy verify", text)


class ScaffoldAndVerifyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        # A Python project: scaffold picks the Python Dockerfile.
        (self.root / "pyproject.toml").write_text("[project]\nname = 'demo'\n", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def run_for(self, deploy_plan):
        return DeployRun("run-1", deploy_plan, self.root, self.root)

    def test_what_each_plan_scaffolds(self):
        items, notes = scaffold_items(plan(), TEMPLATES, "python")
        targets = [item.target for item in items]
        self.assertIn("infra/terraform/main.tf", targets)
        self.assertIn("infra/terraform/staging.tfvars", targets)
        self.assertIn(".github/workflows/rapid-deploy.yml", targets)
        self.assertIn("Dockerfile", targets)
        self.assertEqual(notes, [])

        prototype = plan(profile="prototype", iac="native", ci="none", environments=["production"])
        self.assertEqual(scaffold_items(prototype, TEMPLATES, "python"), ([], []))

        worker = plan(platform="cloudflare", iac="native", ci="gitlab-ci")
        targets = [item.target for item in scaffold_items(worker, TEMPLATES, None)[0]]
        self.assertEqual(targets, [".gitlab-ci.yml", "wrangler.toml"])

        _items, notes = scaffold_items(plan(platform="render", iac="native", ci="jenkins"), TEMPLATES, "rust")
        self.assertEqual(len(notes), 2)  # no Jenkins template for Render, no Rust Dockerfile

    def test_the_tfvars_ask_only_for_the_ci_of_the_plan(self):
        for ci, present, absent in (
            ("github-actions", ['github_repository = "<<GITHUB_REPOSITORY>>"'], ["gitlab_"]),
            ("gitlab-ci", ['gitlab_project_path = "<<GITLAB_PROJECT_PATH>>"', 'gitlab_url          = "<<GITLAB_URL>>"',
                           'gitlab_ref          = "<<GITLAB_REF>>"'], ["GITHUB_REPOSITORY"]),
            ("jenkins", [], ["GITHUB_REPOSITORY", "gitlab_"]),
        ):
            for platform in TERRAFORM_PLATFORMS:
                with self.subTest(ci=ci, platform=platform), tempfile.TemporaryDirectory() as tmp:
                    scaffold(DeployRun("run-1", plan(platform=platform, ci=ci), Path(tmp), Path(tmp)), TEMPLATES)
                    text = (Path(tmp) / "infra" / "terraform" / "staging.tfvars").read_text(encoding="utf-8")
                    self.assertNotRegex(text, r"(?m)^#\s*(if|endif)\b")
                    self.assertRegex(text, r'(?m)^environment += "staging"$')
                    self.assertEqual(tfvars_alignment(text), [])
                    for needle in present:
                        self.assertIn(needle, text)
                    for needle in absent:
                        self.assertNotIn(needle, text)

    def test_the_tfvars_are_terraform_fmt_clean_for_every_ci(self):
        """Removing a region must not leave the other lines aligned to a key that is gone (terraform fmt -check,
        which verify runs, would fail)."""
        for platform in TERRAFORM_PLATFORMS:
            for ci, ci_auth in (("github-actions", ""), ("gitlab-ci", ""), ("jenkins", "oidc"), ("jenkins", "store"),
                                ("none", "")):
                with self.subTest(platform=platform, ci=ci, ci_auth=ci_auth), tempfile.TemporaryDirectory() as tmp:
                    changes = {"profile": "mvp", "platform": platform, "ci": ci, "ci_auth": ci_auth}
                    scaffold(DeployRun("run-1", plan(**changes), Path(tmp), Path(tmp)), TEMPLATES)
                    for path in (Path(tmp) / "infra" / "terraform").glob("*.tfvars"):
                        self.assertEqual(tfvars_alignment(path.read_text(encoding="utf-8")), [], path.name)

    def test_jenkins_renders_oidc_or_the_credential_store(self):
        for platform in TERRAFORM_PLATFORMS:
            for ci_auth in ("oidc", "store", ""):
                with self.subTest(platform=platform, ci_auth=ci_auth), tempfile.TemporaryDirectory() as tmp:
                    run = DeployRun("run-1", plan(platform=platform, ci="jenkins", ci_auth=ci_auth), Path(tmp), Path(tmp))
                    result = scaffold(run, TEMPLATES)
                    pipeline = (Path(tmp) / "Jenkinsfile").read_text(encoding="utf-8")
                    tfvars = (Path(tmp) / "infra" / "terraform" / "production.tfvars").read_text(encoding="utf-8")
                    self.assertNotRegex(pipeline, r"(?m)^\s*//\s*(if|endif)\b")
                    self.assertNotRegex(tfvars, r"(?m)^#\s*(if|endif)\b")
                    self.assertEqual(deploy_checks.missing_production_approval("jenkins", pipeline), [])
                    notes = " ".join(result["notes"])
                    if ci_auth == "oidc":
                        self.assertIn('file(credentialsId: "oidc-${target}"', pipeline)
                        self.assertEqual(deploy_checks.static_cloud_credentials(pipeline), [])
                        self.assertIn('jenkins_subject    = "<<JENKINS_SUBJECT>>"', tfvars)
                        self.assertIn("OpenID Connect Provider", notes)
                    else:
                        self.assertNotIn("oidc-", pipeline)
                        self.assertTrue(deploy_checks.static_cloud_credentials(pipeline))
                        self.assertNotIn("jenkins_", tfvars)
                        self.assertIn("long-lived keys", notes)
            with self.subTest(platform=platform, module="trust"):
                main = (DEPLOY / "terraform" / platform / "main.tf").read_text(encoding="utf-8")
                self.assertIn('variable "jenkins_subject"',
                              (DEPLOY / "terraform" / platform / "variables.tf").read_text(encoding="utf-8"))
                self.assertIn("var.jenkins_subject", main)

    def test_verify_checks_a_keyless_jenkins_pipeline(self):
        checks = {}
        for ci_auth in ("oidc", "store"):
            with tempfile.TemporaryDirectory() as tmp:
                run = DeployRun("run-1", plan(ci="jenkins", ci_auth=ci_auth), Path(tmp), Path(tmp))
                scaffold(run, TEMPLATES)
                checks[ci_auth] = {item["check"]: item["status"]
                                   for item in verify(run, TEMPLATES, which=lambda _name: None)["checks"]}
        self.assertEqual(checks["oidc"]["CI without long-lived keys"], "PASS")
        self.assertNotIn("CI without long-lived keys", checks["store"])

    def test_a_gitlab_pipeline_with_static_keys_fails_verify(self):
        run = self.run_for(plan(ci="gitlab-ci"))
        scaffold(run, TEMPLATES)
        for path in [*self.root.joinpath("infra", "terraform").glob("*"), self.root / ".gitlab-ci.yml",
                     self.root / "Dockerfile"]:
            lines = [line if line.lstrip().startswith("#") else
                     re.sub(r"<<[A-Z0-9_]+>>", "0" if "<<PORT>>" in line or "<<CACHE" in line else "demo", line)
                     for line in path.read_text(encoding="utf-8").splitlines()]
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        result = verify(run, TEMPLATES, which=lambda _name: None)
        self.assertTrue(result["passed"], json.dumps(result["checks"], ensure_ascii=False))
        keyless = next(item for item in result["checks"] if item["check"] == "CI without long-lived keys")
        self.assertEqual(keyless["status"], "PASS")

        pipeline = self.root / ".gitlab-ci.yml"
        pipeline.write_text(pipeline.read_text(encoding="utf-8").replace(
            "  script:\n", '  script:\n    - gcloud auth activate-service-account --key-file "$GCP_CREDENTIALS"\n', 1),
            encoding="utf-8")
        result = verify(run, TEMPLATES, which=lambda _name: None)
        self.assertFalse(result["passed"])
        keyless = next(item for item in result["checks"] if item["check"] == "CI without long-lived keys")
        self.assertEqual(keyless["status"], "FAIL")
        self.assertIn(".gitlab-ci.yml line", keyless["detail"])

        jenkins = verify(self.run_for(plan(ci="jenkins")), TEMPLATES, which=lambda _name: None)
        self.assertNotIn("CI without long-lived keys", [item["check"] for item in jenkins["checks"]])

    def test_scaffold_never_overwrites(self):
        (self.root / "Jenkinsfile").write_text("pipeline {}\n", encoding="utf-8")
        (self.root / "wrangler.jsonc").write_text("{}\n", encoding="utf-8")
        result = scaffold(self.run_for(plan(platform="cloudflare", iac="native", ci="jenkins")), TEMPLATES)
        self.assertEqual(result["beside"], ["Jenkinsfile.new"])
        self.assertEqual(result["reused"], ["wrangler.jsonc"])
        self.assertEqual((self.root / "Jenkinsfile").read_text(encoding="utf-8"), "pipeline {}\n")
        self.assertFalse((self.root / "wrangler.toml").exists())

    def test_verify_runs_terraform_when_present_and_never_plan(self):
        scaffold(self.run_for(plan(platform="aws")), TEMPLATES)
        calls = []

        def runner(argv, **kwargs):
            calls.append(argv)
            return subprocess.CompletedProcess(argv, 0, "", "")

        result = verify(self.run_for(plan(platform="aws")), TEMPLATES, which=lambda name: f"/bin/{name}",
                        runner=runner)
        self.assertEqual(calls[:3], [["terraform", "fmt", "-check", "-recursive"],
                                     ["terraform", "init", "-backend=false", "-input=false"],
                                     ["terraform", "validate"]])
        self.assertNotIn("plan", [arg for argv in calls for arg in argv if argv[0] == "terraform"])
        self.assertNotIn("apply", [arg for argv in calls for arg in argv])
        self.assertIn(["docker", "build", "-f", "Dockerfile", "."], calls)
        self.assertFalse(result["passed"])  # the placeholders are still there
        self.assertEqual(result["skipped"], [])

    def test_a_windows_container_daemon_skips_the_linux_build(self):
        scaffold(self.run_for(plan()), TEMPLATES)
        calls = []

        def runner(argv, **kwargs):
            calls.append(argv)
            return subprocess.CompletedProcess(argv, 0, "windows\n" if argv[:2] == ["docker", "info"] else "", "")

        result = verify(self.run_for(plan()), TEMPLATES, which=lambda name: name if name == "docker" else None,
                        runner=runner)
        build = next(item for item in result["checks"] if item["check"] == "docker build")
        self.assertEqual(build["status"], "SKIPPED")
        self.assertIn("RAPID1448", build["detail"])
        self.assertNotIn(["docker", "build", "-f", "Dockerfile", "."], calls)

    def test_a_tool_that_times_out_fails(self):
        scaffold(self.run_for(plan()), TEMPLATES)

        def runner(argv, **kwargs):
            raise subprocess.TimeoutExpired(argv, kwargs.get("timeout"))

        result = verify(self.run_for(plan()), TEMPLATES, which=lambda name: name if name == "terraform" else None,
                        runner=runner)
        fmt = next(item for item in result["checks"] if item["check"] == "terraform fmt")
        self.assertEqual(fmt["status"], "FAIL")
        self.assertIn("took longer than", fmt["detail"])

    def test_without_tools_everything_is_skipped_and_named(self):
        scaffold(self.run_for(plan()), TEMPLATES)
        result = verify(self.run_for(plan()), TEMPLATES, which=lambda _name: None)
        self.assertEqual(result["skipped"], ["terraform fmt/validate", "docker build", "actionlint"])
        for item in result["checks"]:
            if item["status"] == "SKIPPED":
                self.assertIn("RAPID1448", item["detail"])

    def test_a_missing_artifact_fails(self):
        result = verify(self.run_for(plan(platform="vercel", iac="native", ci="none", artifacts=["vercel.json"])),
                        TEMPLATES, which=lambda _name: None)
        self.assertFalse(result["passed"])
        self.assertIn("missing vercel.json", json.dumps(result, ensure_ascii=False))


class ScannerDeployDetectionTests(unittest.TestCase):
    def test_ci_and_iac_files_are_deploy_providers(self):
        files = {"Jenkinsfile": "jenkins", ".gitlab-ci.yml": "gitlab-ci", "cloudbuild.yaml": "gcp",
                 "azure.yaml": "azure", "render.yaml": "render", "serverless.yml": "aws", "cdk.json": "aws",
                 "infra/main.tf": "terraform"}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in files:
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text("x\n", encoding="utf-8")
            values = {fact.value for fact in build_project_model(root).facts if fact.category == "deploy_provider"}
        self.assertTrue(set(files.values()) <= values, values)


class DeployCliTests(unittest.TestCase):
    def rapid(self, *args, cwd):
        import os
        import sys

        env = dict(os.environ)
        env["PYTHONPATH"] = str(ROOT)
        return subprocess.run([sys.executable, "-m", "rapid_os.cli.main", *args], cwd=str(cwd), capture_output=True,
                              text=True, encoding="utf-8", env=env)

    def test_recommend_is_read_only_and_a_platform_still_prints_its_guide(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = self.rapid("deploy", "recommend", "--profile", "prototype", "--json", cwd=tmp)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(json.loads(res.stdout)["profile"], "prototype")
            self.assertEqual(list(Path(tmp).iterdir()), [])
            guide = self.rapid("deploy", "gcp", cwd=tmp)
            self.assertEqual(guide.returncode, 0, guide.stderr)
            self.assertIn("Cloud Run", guide.stdout)
            self.assertTrue(re.search(r"rapid setup doc deployment --reopen", guide.stdout))


if __name__ == "__main__":
    unittest.main()
