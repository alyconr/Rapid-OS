"""`rapid deploy scaffold` and `rapid deploy verify`: the files of a deploy run, generated and checked.

Both read the `deploy_plan` of the active run and work in its workspace (the isolated worktree, or the project).
`scaffold` copies templates and never overwrites a file: one that exists gets `<file>.new` beside it, except a
Dockerfile or a wrangler file the project already has, which is reused. `verify` runs the built-in checks and, when
they are on PATH, terraform, docker, actionlint and wrangler; a missing tool is SKIPPED. Neither deploys, and
`verify` never runs `terraform plan` or `apply`: it prints the plan command for the person."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Mapping, Sequence

from rapid_os.core.i18n import N_, tr
from rapid_os.domain import deploy_checks
from rapid_os.domain.deploy_plan import STORE_PLATFORMS, TERRAFORM_PLATFORMS, DeployPlan
from rapid_os.domain.security import render_conditionals
from rapid_os.orchestration.deploy import (
    TERRAFORM_DIR,
    DeployError,
    ci_target,
    store_person_commands,
    terraform_plan_commands,
)

SCAFFOLD_CODE = "RAPID1447"
VERIFY_CODE = "RAPID1446"
TOOL_MISSING_CODE = "RAPID1448"

# Platforms with a generated pipeline (the other platforms deploy with their own git integration).
CI_PLATFORMS = ("aws", "azure", "gcp", "cloudflare", "eas", "fastlane")
# The mobile stacks with a Fastfile template (an Expo app goes to EAS, or gets its native folders first).
FASTLANE_STACKS = ("flutter", "android-kotlin", "ios-swift")
# Where Gradle reads the release signing of each stack (relative to the app's folder).
GRADLE_BUILD_FILES = ("app/build.gradle.kts", "app/build.gradle", "android/app/build.gradle.kts",
                      "android/app/build.gradle")
# The `--platform` of eas build and eas submit for the stores of the plan.
EAS_PLATFORM = {frozenset({"app-store", "google-play"}): "all", frozenset({"app-store"}): "ios",
                frozenset({"google-play"}): "android"}
# The first share of users a staged production rollout on Google Play reaches (the person raises it).
PLAY_FIRST_ROLLOUT = 0.1
CI_TEMPLATE_SUFFIX = {"github-actions": ".yml", "gitlab-ci": ".yml", "jenkins": ".Jenkinsfile"}
# Platforms that run a container image: AWS and Azure always; the PaaS and Cloud Run build from the source for a
# prototype, so they get a Dockerfile only from the MVP profile up.
IMAGE_PLATFORMS = ("aws", "azure")
IMAGE_PLATFORMS_ABOVE_PROTOTYPE = ("gcp", "render", "railway", "dokploy")
DOCKER_LANGUAGES = {"python": "python", "typescript": "typescript", "javascript": "typescript", "go": "go",
                    "java": "java", "kotlin": "java"}
WRANGLER_FILES = ("wrangler.toml", "wrangler.json", "wrangler.jsonc")
TOOL_TIMEOUT = 300
DOCKER_BUILD_TIMEOUT = 600


@dataclass(frozen=True)
class DeployRun:
    run_id: str
    plan: DeployPlan
    workspace: Path
    project_root: Path


@dataclass(frozen=True)
class ScaffoldItem:
    source: Path
    target: str
    substitutions: Mapping[str, str] = field(default_factory=dict)
    # A file the project already has is kept as it is and checked by `verify` (Dockerfile, wrangler).
    reuse_existing: bool = False
    # The regions of the template kept by `render_conditionals` (the stores and tracks of a store plan).
    regions: frozenset[str] | None = None
    # Generated text instead of a template (eas.json, built from the plan so it is always valid JSON).
    content: str | None = None


def active_deploy_run(current_dir: Path, project_rapid_dir: Path) -> DeployRun:
    """The active run and its deploy plan. Raises `DeployError` (RAPID1447) without a deploy run or a plan."""
    from rapid_os.adapters.run_registry import RunRegistry
    from rapid_os.adapters.spec_registry import SpecRegistry
    from rapid_os.orchestration.architecture_rule import main_project_rapid_dir
    from rapid_os.orchestration.session import load_session

    rapid_dir = main_project_rapid_dir(Path(current_dir)) or Path(project_rapid_dir)
    project_root = rapid_dir.parent
    session = load_session(rapid_dir)
    if session is None or not session.active_run_id:
        raise DeployError(SCAFFOLD_CODE, tr("No active run. Start one with `rapid start deploy \"<goal>\"`."))
    try:
        contract = RunRegistry(project_root, rapid_dir).get_contract(session.active_run_id)
        revision = SpecRegistry(project_root, rapid_dir).get_revision(contract.spec_id, contract.spec_revision)
    except Exception as exc:
        raise DeployError(SCAFFOLD_CODE, tr("Could not read the spec of run {run_id}: {exc}").format(
            run_id=session.active_run_id, exc=exc)) from exc
    plan = getattr(revision, "deploy_plan", None)
    if plan is None:
        raise DeployError(
            SCAFFOLD_CODE,
            tr("Run {run_id} has no deploy_plan: it is a {mode} mode run. Use a deploy mode run "
               "(/rapid-deploy).").format(run_id=session.active_run_id, mode=getattr(revision.mode, 'value', revision.mode)),
        )
    workspace = Path(session.workspace_path) if session.workspace_path else project_root
    return DeployRun(session.active_run_id, plan, workspace, project_root)


def project_language(project_root: Path, templates_dir: Path, workspace: Path) -> str | None:
    """The language of the server the image runs: the setup backend (or the SSR frontend), else the scanner."""
    from rapid_os.adapters.setup_store import read_setup_file
    from rapid_os.orchestration.deploy import _stack_language

    state, _error = read_setup_file(Path(project_root) / ".rapid-os")
    stacks = getattr(state, "stacks", {}) or {}
    for component in ("backend", "frontend"):
        stack = stacks.get(component)
        if stack is not None:
            language = _stack_language(templates_dir, component, stack.id)
            if language:
                return language.lower()
    from rapid_os.domain.scanner import build_project_model

    languages = [fact.value for fact in build_project_model(Path(workspace)).facts if fact.category == "language"]
    for preferred in ("typescript", "python", "go", "java", "kotlin", "javascript"):
        if preferred in languages:
            return preferred
    return languages[0] if languages else None


def _setup_stacks(project_root: Path) -> dict[str, str | None]:
    from rapid_os.adapters.setup_store import read_setup_file

    state, _error = read_setup_file(Path(project_root) / ".rapid-os")
    stacks = getattr(state, "stacks", {}) or {}
    return {component: getattr(stack, "id", None) for component, stack in stacks.items()}


def app_dir(project_root: Path) -> str:
    """The folder of the mobile app (`""` is the project root), by the same rule as the rest of Rapid OS."""
    from rapid_os.domain.layout import component_roots

    return component_roots(_setup_stacks(project_root)).get("mobile", "")


def mobile_stack(project_root: Path) -> str | None:
    """The mobile stack of the setup, or None."""
    return _setup_stacks(project_root).get("mobile")


def _in_app(folder: str, name: str) -> str:
    return f"{folder}/{name}" if folder else name


def eas_json(plan: DeployPlan) -> str:
    """eas.json for the plan: an internal `preview` build, a `production` build, and a submit profile per track."""
    submit: dict[str, dict] = {}
    for track in plan.environments:
        profile: dict[str, dict] = {}
        if "google-play" in plan.stores:
            android: dict[str, object] = {"track": track}
            if track == "production":
                android.update({"releaseStatus": "inProgress", "rollout": PLAY_FIRST_ROLLOUT})
            profile["android"] = android
        if "app-store" in plan.stores:
            profile["ios"] = {"ascAppId": "<<ASC_APP_ID>>"}
        submit[track] = profile
    data = {
        "cli": {"appVersionSource": "remote"},
        "build": {
            "development": {"developmentClient": True, "distribution": "internal"},
            "preview": {"distribution": "internal"},
            "production": {"autoIncrement": True},
        },
        "submit": submit,
    }
    return json.dumps(data, indent=2) + "\n"


def needs_image(plan: DeployPlan) -> bool:
    return plan.platform in IMAGE_PLATFORMS or (
        plan.platform in IMAGE_PLATFORMS_ABOVE_PROTOTYPE and plan.profile != "prototype"
    )


def ci_regions(plan: DeployPlan) -> frozenset[str]:
    """The regions of the cloud CI templates and the tfvars: the CI system and, for Jenkins, how it authenticates
    (`oidc` or `store`; `store` without ci_auth, as before 3.4)."""
    if plan.ci == "jenkins":
        return frozenset({plan.ci, plan.ci_auth or "store"})
    return frozenset({plan.ci})


def _app_settings(run: DeployRun) -> tuple[str, str | None]:
    from rapid_os.domain.layout import component_roots

    if run.plan.platform == "desktop":
        stacks = _setup_stacks(run.project_root)
        return component_roots(stacks).get("desktop", ""), stacks.get("desktop")
    if run.plan.platform in STORE_PLATFORMS:
        return app_dir(run.project_root), mobile_stack(run.project_root)
    return "", None


def _desktop_items(plan: DeployPlan, base: Path, folder: str, stack: str | None) -> list[ScaffoldItem]:
    runners = {"windows": "windows-2025", "macos": "macos-15", "linux": "ubuntu-24.04"}
    formats = {"tauri": ("nsis", "dmg", "appimage"), "electron": ("zip", "zip", "zip"),
               "python-pyside6": ("zip", "app.tar.gz", "tar.gz")}
    target = ci_target(plan)
    if stack not in formats or not target:
        raise DeployError(SCAFFOLD_CODE, tr("Choose a supported desktop stack and CI first."))
    targets = plan.desktop_targets
    release = {
        "app_id": plan.app_id, "app_version": plan.app_version, "root": folder or ".", "stack": stack,
        "desktop_targets": list(targets), "channels": list(plan.environments),
        "architectures": {t: "arm64" if t == "macos" else "x86_64" for t in targets},
        "formats": {t: fmt for t, fmt in zip(runners, formats[stack]) if t in targets},
        "signing": "manual", "publication": "manual",
    }
    source = base / "ci" / plan.ci.replace("-", "_") / ("desktop.Jenkinsfile" if plan.ci == "jenkins" else "desktop.yml")
    matrix = "\n".join(f"          - target: {t}\n            runner: {runners[t]}" for t in targets)
    stages = []
    for t in targets:
        command = "bat" if t == "windows" else "sh"
        stages.append(f"        stage('{t}') {{\n            agent {{ label '{t}' }}\n"
                      f"            steps {{ {command} 'python rapid-desktop-build.py {t}'\n"
                      "                    archiveArtifacts artifacts: 'desktop-packages/*', fingerprint: true }\n        }")
    pipeline = source.read_text(encoding="utf8").replace("<<MATRIX>>", matrix).replace(
        "<<STAGES>>", "\n".join(stages)).replace("<<TARGETS>>", ", ".join(targets))
    return [
        ScaffoldItem(base / "desktop.md", "desktop-release.json", content=json.dumps(release, indent=2) + "\n"),
        ScaffoldItem(base / "desktop-build.py.tpl", "rapid-desktop-build.py"),
        ScaffoldItem(source, target, content=pipeline),
    ]


def _desktop_checks(run: DeployRun, templates: Path, texts: Mapping[str, str]) -> list[str]:
    """Check the unsigned build recipe only. Compilation and smoke results belong to CI."""
    from rapid_os.adapters.setup_store import read_setup_file
    from rapid_os.orchestration.git import run_git

    state, _ = read_setup_file(run.project_root / ".rapid-os")
    folder, stack = _app_settings(run)
    problems = []
    if state and state.desktop_targets and not set(run.plan.desktop_targets) <= set(state.desktop_targets):
        problems.append(tr("A desktop target is outside the configured platforms."))
    for item in _desktop_items(run.plan, templates / "deploy", folder, stack):
        expected = item.content if item.content is not None else item.source.read_text(encoding="utf8")
        actual = texts.get(item.target, "")
        if item.target == ci_target(run.plan):
            actual = re.sub(r"(?<=Rapid-OS.git@)[a-fA-F0-9]{40}(?=\")", "<<RAPID_REF>>", actual)
        if actual.strip() != expected.strip():
            problems.append(tr("Review the desktop build recipe: {file} differs from the generated version.").format(file=item.target))
    required = ["pyproject.toml", "uv.lock", "main.py"] if stack == "python-pyside6" else ["package.json", "pnpm-lock.yaml"]
    if stack == "tauri":
        required += ["src-tauri/Cargo.lock", "src-tauri/tauri.conf.json", "src-tauri/Cargo.toml"]
    for path in required:
        if not (run.workspace / folder / path).is_file():
            problems.append(tr("missing {path}").format(path=_in_app(folder, path)))
    try:
        proc = run_git(run.workspace, "ls-files", "-z")
        if proc.returncode:
            raise OSError
        for name in proc.stdout.split("\0"):
            if name.lower().endswith((".pfx", ".pem", ".p12", ".key", ".p8")):
                problems.append(tr("Check tracked signing material: {path}").format(path=name))
    except OSError:
        problems.append(tr("Cannot inspect tracked signing material."))
    return problems


def scaffold_items(
    plan: DeployPlan, templates_dir: Path, language: str | None, app_folder: str = "", stack: str | None = None
) -> tuple[list[ScaffoldItem], list[str]]:
    """What `scaffold` writes for this plan, and notes on what it cannot generate (no template)."""
    deploy_dir = Path(templates_dir) / "deploy"
    if plan.platform == "desktop":
        return _desktop_items(plan, deploy_dir, app_folder, stack), []
    items: list[ScaffoldItem] = []
    notes: list[str] = []
    if plan.platform == "eas":
        items.append(ScaffoldItem(deploy_dir / "eas.md", _in_app(app_folder, "eas.json"), content=eas_json(plan)))
    regions = frozenset(plan.stores) | frozenset(plan.environments) | frozenset({stack} if stack else ())
    if plan.platform == "fastlane":
        if stack in FASTLANE_STACKS:
            fastlane_dir = deploy_dir / "native" / "fastlane"
            for name, target in (("Fastfile", "fastlane/Fastfile"), ("Appfile", "fastlane/Appfile"),
                                 ("Gemfile", "Gemfile")):
                items.append(ScaffoldItem(fastlane_dir / name, _in_app(app_folder, target), regions=regions))
        else:
            notes.append(
                tr("There is no Fastfile template for {stack}: an Expo app is published with eas; with fastlane, "
                   "first generate its native folders (`npx expo prebuild`) and write the Fastfile with the beta "
                   "and release lanes from the guide (`rapid deploy --target fastlane`).").format(
                    stack=stack or tr("this app"))
            )
    if plan.iac == "terraform":
        tf_dir = deploy_dir / "terraform" / plan.platform
        for source in sorted(tf_dir.glob("*.tf")):
            items.append(ScaffoldItem(source, f"{TERRAFORM_DIR}/{source.name}"))
        for environment in plan.environments:
            # Each CI system has its own keyless identity: the tfvars only ask for the plan's.
            items.append(ScaffoldItem(tf_dir / "environment.tfvars", f"{TERRAFORM_DIR}/{environment}.tfvars",
                                      {"<<ENVIRONMENT>>": environment}, regions=ci_regions(plan)))
    target = ci_target(plan)
    if target:
        source = deploy_dir / "ci" / plan.ci.replace("-", "_") / f"{plan.platform}{CI_TEMPLATE_SUFFIX[plan.ci]}"
        if plan.platform in CI_PLATFORMS and source.is_file():
            if plan.platform in STORE_PLATFORMS:
                items.append(ScaffoldItem(
                    source, target,
                    {"<<APP_DIR>>": app_folder or ".", "<<EAS_PLATFORM>>": EAS_PLATFORM[frozenset(plan.stores)]},
                    regions=regions,
                ))
                if plan.ci == "gitlab-ci":
                    stages = tr("mobile-build and mobile-release") if plan.platform == "eas" else "mobile-release"
                    notes.append(tr("Include {target} from .gitlab-ci.yml (include: local) and add its stages "
                                    "{stages}.").format(target=target, stages=stages))
                elif plan.ci == "jenkins":
                    notes.append(tr("Create a pipeline in Jenkins with Script Path {target}.").format(target=target))
            else:
                items.append(ScaffoldItem(source, target, regions=ci_regions(plan)))
                if plan.ci == "jenkins" and plan.platform in TERRAFORM_PLATFORMS and plan.ci_auth == "oidc":
                    notes.append(
                        tr("The person does this in Jenkins: install the OpenID Connect Provider plugin, check that "
                           "the cloud can read its issuer (reachable HTTPS or an alternative issuer), create the "
                           "credentials the Jenkinsfile header lists and fill in jenkins_issuer_url and "
                           "jenkins_subject (the sub claim of the job) in each .tfvars.")
                    )
                elif plan.ci == "jenkins" and plan.platform in TERRAFORM_PLATFORMS:
                    notes.append(
                        tr("The Jenkinsfile reads long-lived keys from the Jenkins credential store (ci_auth "
                           "store): give them permissions on that environment only, rotate them and say so in the "
                           "handoff. With the OpenID Connect Provider plugin and an issuer the cloud can read, use "
                           "ci_auth oidc.")
                    )
        else:
            notes.append(
                tr("There is no {ci} template for {platform}: write the pipeline from the guide "
                   "(`rapid deploy --target {platform}`) or use the platform's git integration.").format(
                    ci=plan.ci, platform=plan.platform)
            )
    if needs_image(plan):
        template = DOCKER_LANGUAGES.get(language or "")
        if template:
            items.append(ScaffoldItem(deploy_dir / "docker" / f"{template}.Dockerfile", "Dockerfile",
                                      reuse_existing=True))
        else:
            notes.append(
                tr("There is no Dockerfile template for {language}: write it multi-stage, with an unprivileged "
                   "USER and a HEALTHCHECK (verify checks them).").format(
                    language=language or tr("the project's language"))
            )
    if plan.platform == "cloudflare" and plan.iac == "native":
        items.append(ScaffoldItem(deploy_dir / "native" / "cloudflare" / "wrangler.toml", "wrangler.toml",
                                  reuse_existing=True))
    return items, notes


def _existing_wrangler(workspace: Path) -> str | None:
    for name in WRANGLER_FILES:
        if (workspace / name).is_file():
            return name
    return None


def scaffold(run: DeployRun, templates_dir: Path) -> dict[str, object]:
    language = project_language(run.project_root, templates_dir, run.workspace) if needs_image(run.plan) else None
    folder, stack = _app_settings(run)
    items, notes = scaffold_items(run.plan, templates_dir, language, folder, stack)
    written: list[str] = []
    beside: list[str] = []
    reused: list[str] = []
    for item in items:
        target = run.workspace / item.target
        if item.target == "wrangler.toml" and _existing_wrangler(run.workspace):
            reused.append(_existing_wrangler(run.workspace) or item.target)
            continue
        if target.exists() and item.reuse_existing:
            reused.append(item.target)
            continue
        text = item.content if item.content is not None else item.source.read_text(encoding="utf-8")
        if item.regions is not None:
            text = render_conditionals(text, item.regions)
        for old, new in item.substitutions.items():
            text = text.replace(old, new)
        if target.exists():
            target = target.with_name(target.name + ".new")
            beside.append(f"{item.target}.new")
        else:
            written.append(item.target)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
    if beside:
        notes.append(
            tr("Already there: {paths}. Rapid OS does not overwrite them: merge each `.new` into its file and "
               "delete it (verify fails while it exists).").format(
                paths=", ".join(path[: -len(".new")] for path in beside))
        )
    return {
        "run_id": run.run_id,
        "workspace": str(run.workspace),
        "plan": run.plan.to_dict(),
        "written": written,
        "beside": beside,
        "reused": reused,
        "notes": notes,
        "next": tr("Fill in the <<…>> outside the comments and run "
                   "`rapid check --gate gate.deploy-verification -- rapid deploy verify`."),
    }


def expected_artifacts(run: DeployRun, templates_dir: Path) -> list[str]:
    """The files the plan implies (what scaffold writes or reuses) plus the plan's own `artifacts`."""
    folder, stack = _app_settings(run)
    items, _notes = scaffold_items(run.plan, templates_dir, "python", folder, stack)  # language: the template
    paths: list[str] = []
    for item in items:
        if not needs_image(run.plan) and item.target == "Dockerfile":
            continue
        target = item.target
        if target == "wrangler.toml":
            target = _existing_wrangler(run.workspace) or target
        paths.append(target)
    for path in run.plan.artifacts:
        if path not in paths:
            paths.append(path)
    return paths


Check = dict  # {"check", "status": PASS|FAIL|SKIPPED, "detail"}; "check" is an English name, translated at display


def _check(name: str, problems: Sequence[str], ok: str = "") -> Check:
    if problems:
        return {"check": name, "status": "FAIL", "detail": "; ".join(problems)}
    return {"check": name, "status": "PASS", "detail": ok}


def _skipped(name: str, tool: str) -> Check:
    return {"check": name, "status": "SKIPPED", "detail": f"{TOOL_MISSING_CODE} " + tr("{tool} is not on the PATH.").format(tool=tool)}


def _run_tool(name: str, argv: Sequence[str], cwd: Path, runner: Callable, timeout: int) -> Check:
    try:
        proc = runner(list(argv), cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                      text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"check": name, "status": "FAIL", "detail": tr("took longer than {timeout} s").format(timeout=timeout)}
    except OSError as exc:
        return {"check": name, "status": "FAIL", "detail": str(exc)}
    if proc.returncode == 0:
        return {"check": name, "status": "PASS", "detail": ""}
    output = (proc.stdout or "").strip().splitlines()
    return {"check": name, "status": "FAIL", "detail": " | ".join(output[-5:]) or tr("exited with {code}").format(code=proc.returncode)}


def _docker_os_type(cwd: Path, runner: Callable) -> str | None:
    """The daemon's OSType ("linux" or "windows"), or None when it does not answer."""
    try:
        proc = runner(["docker", "info", "--format", "{{.OSType}}"], cwd=str(cwd), stdout=subprocess.PIPE,
                      stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", timeout=30)
    except (subprocess.TimeoutExpired, OSError):
        return None
    if proc.returncode != 0:
        return None
    return (proc.stdout or "").strip().lower()


def _has_wrangler_dependency(workspace: Path) -> bool:
    try:
        manifest = json.loads((workspace / "package.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return any("wrangler" in (manifest.get(key) or {}) for key in ("dependencies", "devDependencies"))


def verify(
    run: DeployRun,
    templates_dir: Path,
    *,
    which: Callable[[str], str | None] = shutil.which,
    runner: Callable = subprocess.run,
) -> dict[str, object]:
    plan, workspace = run.plan, run.workspace
    checks: list[Check] = []
    paths = expected_artifacts(run, templates_dir)
    present = [path for path in paths if (workspace / path).is_file()]
    missing = [path for path in paths if path not in present]
    checks.append(_check(N_("artifacts"), [tr("missing {path}").format(path=path) for path in missing],
                         tr("{count} files").format(count=len(present))))
    pending = [path for path in (f"{p}.new" for p in paths) if (workspace / path).is_file()]
    checks.append(_check(N_("no pending .new files"), [tr("merge and delete {path}").format(path=path) for path in pending]))

    texts = {path: (workspace / path).read_text(encoding="utf-8", errors="replace") for path in present}
    placeholders = [f"{path} {problem}" for path, text in texts.items()
                    for problem in deploy_checks.leftover_placeholders(text)]
    checks.append(_check(N_("no <<…>> placeholders"), placeholders))
    secrets = [f"{path} {problem}" for path, text in texts.items() for problem in deploy_checks.secret_literals(text)]
    checks.append(_check(N_("no plain-text secrets"), secrets))

    dockerfiles = [path for path in present if Path(path).name == "Dockerfile" or path.endswith(".Dockerfile")]
    if dockerfiles:
        checks.append(_check(N_("Dockerfile: USER and HEALTHCHECK"), [
            f"{path}: {problem}" for path in dockerfiles for problem in deploy_checks.dockerfile_problems(texts[path])
        ]))
    workflows = [path for path in present if path.startswith(".github/workflows/")]
    if workflows:
        checks.append(_check(N_("actions pinned by SHA"), [
            f"{path}: {problem}" for path in workflows for problem in deploy_checks.unpinned_actions(texts[path])
        ]))
    ci_file = ci_target(plan)
    store = plan.platform in STORE_PLATFORMS
    if plan.platform == "desktop":
        checks.append(_check(N_("unsigned desktop packaging configuration"), _desktop_checks(run, templates_dir, texts)))
    elif store and ci_file and ci_file in texts:
        checks.append(_check(N_("store uploads with a manual approval"),
                             deploy_checks.store_release_without_approval(plan.ci, texts[ci_file])))
        if "app-store" in plan.stores:
            checks.append(_check(N_("iOS on macOS"), deploy_checks.ios_job_without_macos(plan.ci, texts[ci_file])))
    elif ci_file and "production" in plan.environments and ci_file in texts:
        checks.append(_check(N_("manual production approval"),
                             deploy_checks.missing_production_approval(plan.ci, texts[ci_file])))
    if ci_file in texts and plan.platform in TERRAFORM_PLATFORMS and plan.keyless:
        checks.append(_check(N_("CI without long-lived keys"), [
            f"{ci_file} {problem}" for problem in deploy_checks.static_cloud_credentials(texts[ci_file])
        ]))
    tomls = [path for path in present if path.endswith(".toml")]
    if tomls:
        checks.append(_check(N_("valid TOML"), [
            f"{path}: {problem}" for path in tomls for problem in deploy_checks.toml_problems(texts[path])
        ]))

    if store:
        checks.extend(_store_checks(run, texts, which, runner))

    if plan.iac == "terraform":
        tf_dir = workspace / TERRAFORM_DIR
        if not which("terraform"):
            checks.append(_skipped("terraform fmt/validate", "terraform"))
        elif tf_dir.is_dir():
            checks.append(_run_tool("terraform fmt", ["terraform", "fmt", "-check", "-recursive"], tf_dir, runner,
                                    TOOL_TIMEOUT))
            init = _run_tool("terraform init", ["terraform", "init", "-backend=false", "-input=false"], tf_dir,
                             runner, TOOL_TIMEOUT)
            checks.append(init)
            if init["status"] == "PASS":
                checks.append(_run_tool("terraform validate", ["terraform", "validate"], tf_dir, runner, TOOL_TIMEOUT))
    if dockerfiles and "Dockerfile" in present:
        if not which("docker"):
            checks.append(_skipped("docker build", "docker"))
        elif (os_type := _docker_os_type(workspace, runner)) is None:
            checks.append({"check": "docker build", "status": "SKIPPED",
                           "detail": f"{TOOL_MISSING_CODE} " + tr("docker is installed but its daemon does not answer.")})
        elif os_type == "windows":
            # A daemon in Windows-container mode cannot build the Linux images the templates describe.
            checks.append({"check": "docker build", "status": "SKIPPED",
                           "detail": f"{TOOL_MISSING_CODE} " + tr("the docker daemon uses Windows containers; the Dockerfile is "
                                                             "for Linux.")})
        else:
            checks.append(_run_tool("docker build", ["docker", "build", "-f", "Dockerfile", "."], workspace, runner,
                                    DOCKER_BUILD_TIMEOUT))
    if workflows:
        if which("actionlint"):
            checks.append(_run_tool("actionlint", ["actionlint", *workflows], workspace, runner, TOOL_TIMEOUT))
        else:
            checks.append(_skipped("actionlint", "actionlint"))
    if plan.platform == "cloudflare":
        if which("npx") and _has_wrangler_dependency(workspace):
            checks.append(_run_tool("wrangler deploy --dry-run", ["npx", "wrangler", "deploy", "--dry-run"],
                                    workspace, runner, TOOL_TIMEOUT))
        else:
            checks.append({"check": "wrangler deploy --dry-run", "status": "SKIPPED",
                           "detail": f"{TOOL_MISSING_CODE} " + tr("it needs npx, and wrangler in the project's dependencies.")})

    failed = [item for item in checks if item["status"] == "FAIL"]
    skipped = [item for item in checks if item["status"] == "SKIPPED"]
    return {
        "run_id": run.run_id,
        "workspace": str(workspace),
        "passed": not failed,
        "checks": checks,
        "skipped": [item["check"] for item in skipped],
        "person_commands": store_person_commands(plan) if store else terraform_plan_commands(plan),
        "note": (tr("Configuration only. CI must build and launch every desktop package.") if plan.platform == "desktop"
                 else tr("Rapid OS does not build, sign or publish the app to the stores.") if store
                 else tr("Rapid OS does not run terraform plan/apply or the deployment.")),
    }


def _store_checks(run: DeployRun, texts: Mapping[str, str], which: Callable, runner: Callable) -> list[Check]:
    """eas.json, the signing material git tracks, the .gitignore of the app, and `expo config` when it can run."""
    plan, workspace = run.plan, run.workspace
    folder = app_dir(run.project_root)
    checks: list[Check] = []
    eas_file = _in_app(folder, "eas.json")
    if plan.platform == "eas" and eas_file in texts:
        checks.append(_check(N_("eas.json: builds and submit per track"),
                             deploy_checks.eas_json_problems(texts[eas_file], plan.stores, plan.environments)))
    git = which("git")
    tracked = _git_files(git, workspace, runner) if git else None
    if tracked is None:
        checks.append({"check": N_("signing material outside git"), "status": "SKIPPED",
                       "detail": f"{TOOL_MISSING_CODE} "
                                 + tr("git is not on the PATH or the workspace is not a repository.")})
    else:
        checks.append(_check(N_("signing material outside git"), deploy_checks.tracked_signing_material(tracked)))
    ignores = [workspace / _in_app(f, ".gitignore") for f in dict.fromkeys(("", folder))]
    ignore_texts = [path.read_text(encoding="utf-8", errors="replace") for path in ignores if path.is_file()]
    checks.append(_check(N_(".gitignore covers the signing material"),
                         deploy_checks.gitignore_signing_gaps(ignore_texts)))
    app = workspace / folder if folder else workspace
    gradle_files = [name for name in GRADLE_BUILD_FILES if (app / name).is_file()]
    if "google-play" in plan.stores and gradle_files:
        checks.append(_check(N_("Gradle: no signing passwords"), [
            f"{_in_app(folder, name)}: {problem}" for name in gradle_files
            for problem in deploy_checks.gradle_signing_literals(
                (app / name).read_text(encoding="utf-8", errors="replace"))
        ]))
    if plan.platform == "fastlane":
        fastfile = _in_app(folder, "fastlane/Fastfile")
        if fastfile in texts:
            checks.append(_check(N_("Fastfile: beta and release lanes per platform"),
                                 deploy_checks.fastfile_problems(texts[fastfile], plan.stores)))
        bundle = which("bundle")
        if bundle and (app / "Gemfile.lock").is_file() and (app / "fastlane" / "Fastfile").is_file():
            checks.append(_run_tool("fastlane lanes", [bundle, "exec", "fastlane", "lanes"], app, runner,
                                    TOOL_TIMEOUT))
        else:
            checks.append({"check": "fastlane lanes", "status": "SKIPPED",
                           "detail": f"{TOOL_MISSING_CODE} " + tr("it needs bundle, the Fastfile and Gemfile.lock "
                                                             "(bundle install) in the app.")})
    if plan.platform == "eas":
        npx = which("npx")
        if npx and (app / "node_modules" / "expo").is_dir():
            checks.append(_run_tool("expo config", [npx, "expo", "config", "--json"], app, runner, TOOL_TIMEOUT))
        else:
            checks.append({"check": "expo config", "status": "SKIPPED",
                           "detail": f"{TOOL_MISSING_CODE} " + tr("it needs npx, and expo installed in the app (npm ci).")})
    return checks


def _git_files(git: str, workspace: Path, runner: Callable) -> list[str] | None:
    try:
        proc = runner([git, "ls-files"], cwd=str(workspace), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                      text=True, encoding="utf-8", errors="replace", timeout=60)
    except (subprocess.TimeoutExpired, OSError):
        return None
    if proc.returncode != 0:
        return None
    return [line for line in (proc.stdout or "").splitlines() if line.strip()]


def verify_lines(result: Mapping) -> list[str]:
    lines = [f"rapid deploy verify ({result.get('workspace')})"]
    for item in result.get("checks", []):
        detail = f" — {item['detail']}" if item.get("detail") else ""
        lines.append(f"  {item['status']:<7} {tr(item['check'])}{detail}")
    if result.get("skipped"):
        lines.append(tr("Skipped checks (tell the person at the approval): {checks}").format(
            checks=", ".join(tr(check) for check in result["skipped"])))
    commands = result.get("person_commands") or []
    if commands:
        lines.append(tr("The person runs, with their credentials (Rapid OS does not):"))
        lines.extend(f"  {command}" for command in commands)
    lines.append(str(result.get("note", "")))
    if not result.get("passed"):
        lines.append(f"{VERIFY_CODE} " + tr("The deployment verification failed: fix the FAIL items and run it again."))
    return lines


def scaffold_lines(result: Mapping) -> list[str]:
    lines = [f"rapid deploy scaffold ({result.get('workspace')})"]
    for label, key in ((N_("Written"), "written"), (N_("Beside the existing file"), "beside"), (N_("Reused"), "reused")):
        for path in result.get(key, []):
            lines.append(f"  {tr(label)}: {path}")
    lines.extend("  " + tr("Note: {note}").format(note=note) for note in result.get("notes", []))
    lines.append(str(result.get("next", "")))
    return lines
