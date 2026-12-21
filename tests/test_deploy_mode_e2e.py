"""`/rapid-deploy` end to end: a deploy run scaffolds its files in the worktree, verifies them and hands over a plan.

Rapid OS generates and verifies deployment artifacts; it never deploys. These tests drive the CLI on the feature lab
with tools missing from PATH (terraform, docker, actionlint), so verify reports them SKIPPED."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

from tests.test_intent_loop import LabScenarioBase

PLAN = {
    "profile": "mvp",
    "platform": "gcp",
    "iac": "terraform",
    "ci": "github-actions",
    "environments": ["staging", "production"],
    "secrets_strategy": "Secret Manager por entorno; CI con Workload Identity Federation",
    "rollback": "Tráfico a la revisión anterior de Cloud Run",
    "smoke_check": "GET /health devuelve 200",
    "code_facts": [{"fact": "Escucha en PORT", "source": "app.py:3"}],
}
SPEC = {
    "title": "Despliegue en Cloud Run",
    "business_objective": "Publicar la API con staging y producción",
    "problem_statement": "Hoy no se despliega",
    "acceptance_criteria": ["rapid deploy verify pasa"],
    "deploy_plan": PLAN,
    "tasks": ["T001: Generar los artefactos con rapid deploy scaffold", "T002: Verificar con rapid deploy verify"],
}


def _only_python_and_git(bin_dir: Path) -> str:
    """A PATH where terraform, docker, actionlint and npx are not found.

    On POSIX, python and git often share /usr/bin with docker, so the PATH is a folder of links to just those two.
    On Windows their folders do not hold those tools and links need privileges, so the folders themselves are used."""
    git = Path(shutil.which("git"))
    if os.name == "nt":
        return os.pathsep.join(sorted({str(Path(sys.executable).parent), str(git.parent)}))
    for name, target in (("git", git), ("python", Path(sys.executable)), ("python3", Path(sys.executable))):
        (bin_dir / name).symlink_to(target)
    return str(bin_dir)


class DeployModeScenarioTests(LabScenarioBase):
    LAB = "feature"

    def setUp(self):
        # Before the base setUp: it already runs rapid with this environment.
        bin_dir = tempfile.TemporaryDirectory()
        self.addCleanup(bin_dir.cleanup)
        self.only_python_and_git = _only_python_and_git(Path(bin_dir.name))
        super().setUp()

    def _work(self) -> Path:
        session = json.loads((self.project / ".rapid-os" / "session.json").read_text(encoding="utf-8"))
        return Path(session.get("workspace_path") or self.project)

    def _env(self, extra=None):
        env = super()._env(extra)
        env["PATH"] = self.only_python_and_git
        return env

    def _deploy(self, *args):
        return self._rapid("deploy", *args)

    def _fill_placeholders(self, work: Path):
        """What the agent does after scaffold: every <<NAME>> outside comments gets a value."""
        for path in [*work.joinpath("infra", "terraform").glob("*"), work / "Dockerfile",
                     work / ".github" / "workflows" / "rapid-deploy.yml"]:
            lines = []
            for line in path.read_text(encoding="utf-8").splitlines():
                if not line.lstrip().startswith(("#", "//")):
                    line = (line.replace("<<PORT>>", "8000").replace("<<CACHE_MEMORY_GB>>", "0")
                            .replace("<<START_COMMAND>>", '["python", "app.py"]'))
                    line = re.sub(r"<<[A-Z0-9_]+>>", "demo", line)
                lines.append(line)
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def test_a_spec_without_a_valid_plan_is_refused(self):
        spec = {**SPEC, "deploy_plan": {**PLAN, "profile": "prototype"}}
        res = self._rapid("start", "deploy", "--spec-file", "-", "--json", input_str=json.dumps(spec))
        self.assertEqual(res.returncode, 1)
        self.assertIn("RAPID1445", res.stderr)
        self.assertIn("Terraform", res.stderr)

    def test_scaffold_without_a_deploy_run_is_rapid1447(self):
        res = self._deploy("scaffold")
        self.assertEqual(res.returncode, 1)
        self.assertIn("RAPID1447", res.stderr)

    def test_the_template_carries_a_deploy_plan(self):
        template = json.loads(self._rapid("start", "deploy", "--json").stdout)["action"]["spec_template"]
        self.assertEqual(template["deploy_plan"]["profile"], "mvp")
        self.assertIn("rapid deploy scaffold", " ".join(template["implementation_tasks"]))

    def test_scaffold_verify_and_hand_over(self):
        started = self._start("deploy", SPEC, "--worktree")
        self.assertTrue(started["run_id"])
        snapshot = json.loads(self._rapid("status", "--json", "--full").stdout)
        self.assertFalse(snapshot["diagnostics"])
        self.assertEqual(snapshot["spec"]["deploy"]["plan"]["profile"], SPEC["deploy_plan"]["profile"])
        self.assertEqual(snapshot["next_action"]["kind"], json.loads(self._rapid("next", "--json").stdout)["action"]["kind"])
        work = self._work()
        self.assertNotEqual(work, self.project)

        scaffolded = self._deploy("scaffold", "--json")
        self.assertEqual(scaffolded.returncode, 0, scaffolded.stderr)
        result = json.loads(scaffolded.stdout)
        self.assertIn(".github/workflows/rapid-deploy.yml", result["written"])
        self.assertIn("infra/terraform/main.tf", result["written"])
        self.assertIn("infra/terraform/staging.tfvars", result["written"])
        self.assertIn("infra/terraform/production.tfvars", result["written"])
        self.assertIn("Dockerfile", result["written"])
        self.assertTrue((work / "infra" / "terraform" / "main.tf").is_file())
        self.assertFalse((self.project / "infra").exists())
        tfvars = (work / "infra" / "terraform" / "production.tfvars").read_text(encoding="utf-8")
        self.assertRegex(tfvars, r'(?m)^environment += "production"$')

        # Placeholders are still there: verify fails and names them.
        failing = self._deploy("verify")
        self.assertEqual(failing.returncode, 1, failing.stdout)
        self.assertIn("RAPID1446", failing.stdout)
        self.assertIn("<<APP_NAME>>", failing.stdout)

        # A second scaffold never overwrites: the new copy goes beside the file.
        again = json.loads(self._deploy("scaffold", "--json").stdout)
        self.assertIn(".github/workflows/rapid-deploy.yml.new", again["beside"])
        self.assertIn("Dockerfile", again["reused"])
        pending = json.loads(self._deploy("verify", "--json").stdout)
        self.assertIn("merge and delete", json.dumps(pending, ensure_ascii=False))
        for path in work.rglob("*.new"):
            path.unlink()

        self._fill_placeholders(work)

        passing = self._deploy("verify", "--json")
        self.assertEqual(passing.returncode, 0, passing.stdout)
        report = json.loads(passing.stdout)
        self.assertTrue(report["passed"])
        self.assertIn("terraform fmt/validate", report["skipped"])
        self.assertIn("docker build", report["skipped"])
        self.assertIn("RAPID1448", passing.stderr)
        self.assertEqual(report["person_commands"][0], "terraform -chdir=infra/terraform init")


    def test_the_conductor_proposes_the_gate_and_hands_over_the_plan(self):
        self._start("deploy", SPEC, "--worktree")
        work = self._work()
        proposed = []

        def implement(action):
            if action["task_id"] == "T001":
                self.assertEqual(self._deploy("scaffold").returncode, 0)
                self._fill_placeholders(work)

        def on_next(action):
            proposed.append(action.get("command"))

        original_next = self._next

        def tracking_next():
            action = original_next()
            on_next(action)
            return action

        self._next = tracking_next
        action, _trace = self._drive(implement)
        self.assertEqual(action["kind"], "await_human_approval", action)
        self.assertIn(["rapid", "check", "--gate", "gate.deploy-verification", "--", "rapid", "deploy", "verify"],
                      proposed)
        payload = json.loads(self._rapid("next", "--json").stdout)
        deploy = payload["action"]["deploy"]
        self.assertEqual(deploy["plan"]["platform"], "gcp")
        self.assertEqual(deploy["person_commands"][1], "terraform -chdir=infra/terraform plan -var-file=<environment>.tfvars")
        self.assertIn("Rapid OS does not run terraform apply", deploy["never"])
        text = self._rapid("next").stdout
        self.assertIn("Deployment plan:", text)
        self.assertIn("From the code: Escucha en PORT (app.py:3)", text)
