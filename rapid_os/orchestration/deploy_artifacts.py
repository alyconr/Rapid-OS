"""`rapid deploy scaffold` and `rapid deploy verify`: the files of a deploy run, generated and checked.

Both read the `deploy_plan` of the active run and work in its workspace (the isolated worktree, or the project).
`scaffold` copies templates and never overwrites a file: one that exists gets `<file>.new` beside it, except a
Dockerfile or a wrangler file the project already has, which is reused. `verify` runs the built-in checks and, when
they are on PATH, terraform, docker, actionlint and wrangler; a missing tool is SKIPPED. Neither deploys, and
`verify` never runs `terraform plan` or `apply`: it prints the plan command for the person."""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Mapping, Sequence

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
        raise DeployError(SCAFFOLD_CODE, "No hay un run activo. Empieza uno con `rapid start deploy \"<objetivo>\"`.")
    try:
        contract = RunRegistry(project_root, rapid_dir).get_contract(session.active_run_id)
        revision = SpecRegistry(project_root, rapid_dir).get_revision(contract.spec_id, contract.spec_revision)
    except Exception as exc:
        raise DeployError(SCAFFOLD_CODE, f"No se pudo leer la spec del run {session.active_run_id}: {exc}") from exc
    plan = getattr(revision, "deploy_plan", None)
    if plan is None:
        raise DeployError(
            SCAFFOLD_CODE,
            f"El run {session.active_run_id} no tiene deploy_plan: es un run de modo "
            f"{getattr(revision.mode, 'value', revision.mode)}. Usa un run de modo deploy (/rapid-deploy).",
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


def scaffold_items(
    plan: DeployPlan, templates_dir: Path, language: str | None, app_folder: str = "", stack: str | None = None
) -> tuple[list[ScaffoldItem], list[str]]:
    """What `scaffold` writes for this plan, and notes on what it cannot generate (no template)."""
    deploy_dir = Path(templates_dir) / "deploy"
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
                "No hay plantilla de Fastfile para " + (stack or "esta app") + ": una app Expo se publica con "
                "eas; con fastlane, genera antes sus carpetas nativas (`npx expo prebuild`) y escribe el Fastfile "
                "con las lanes beta y release a partir de la guía (`rapid deploy --target fastlane`)."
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
                    stages = "mobile-build y mobile-release" if plan.platform == "eas" else "mobile-release"
                    notes.append(f"Incluye {target} desde .gitlab-ci.yml (include: local) y añade sus stages "
                                 f"{stages}.")
                elif plan.ci == "jenkins":
                    notes.append(f"Crea en Jenkins un pipeline con Script Path {target}.")
            else:
                items.append(ScaffoldItem(source, target, regions=ci_regions(plan)))
                if plan.ci == "jenkins" and plan.platform in TERRAFORM_PLATFORMS and plan.ci_auth == "oidc":
                    notes.append(
                        "Lo hace la persona en Jenkins: instalar el plugin OpenID Connect Provider, comprobar que la "
                        "nube puede leer su emisor (HTTPS accesible o un emisor alternativo), crear las credenciales "
                        "que lista la cabecera del Jenkinsfile y rellenar jenkins_issuer_url y jenkins_subject (la "
                        "claim sub del job) en cada .tfvars."
                    )
                elif plan.ci == "jenkins" and plan.platform in TERRAFORM_PLATFORMS:
                    notes.append(
                        "El Jenkinsfile lee claves de larga duración del almacén de credenciales de Jenkins "
                        "(ci_auth store): dales permisos solo sobre ese entorno, rótalas y dilo en la entrega. Con el "
                        "plugin OpenID Connect Provider y un emisor que la nube pueda leer, usa ci_auth oidc."
                    )
        else:
            notes.append(
                f"No hay plantilla de {plan.ci} para {plan.platform}: escribe el pipeline a partir de la guía "
                f"(`rapid deploy --target {plan.platform}`) o usa la integración con git de la plataforma."
            )
    if needs_image(plan):
        template = DOCKER_LANGUAGES.get(language or "")
        if template:
            items.append(ScaffoldItem(deploy_dir / "docker" / f"{template}.Dockerfile", "Dockerfile",
                                      reuse_existing=True))
        else:
            notes.append(
                f"No hay plantilla de Dockerfile para {language or 'el lenguaje del proyecto'}: escríbelo multi-stage, "
                "con un USER sin privilegios y un HEALTHCHECK (verify lo comprueba)."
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
    store = run.plan.platform in STORE_PLATFORMS
    folder = app_dir(run.project_root) if store else ""
    stack = mobile_stack(run.project_root) if store else None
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
            "Ya existían: " + ", ".join(path[: -len(".new")] for path in beside)
            + ". Rapid OS no los sobrescribe: integra cada `.new` en su archivo y bórralo (verify falla mientras exista)."
        )
    return {
        "run_id": run.run_id,
        "workspace": str(run.workspace),
        "plan": run.plan.to_dict(),
        "written": written,
        "beside": beside,
        "reused": reused,
        "notes": notes,
        "next": "Rellena los <<…>> fuera de los comentarios y ejecuta "
                "`rapid check --gate gate.deploy-verification -- rapid deploy verify`.",
    }


def expected_artifacts(run: DeployRun, templates_dir: Path) -> list[str]:
    """The files the plan implies (what scaffold writes or reuses) plus the plan's own `artifacts`."""
    store = run.plan.platform in STORE_PLATFORMS
    folder = app_dir(run.project_root) if store else ""
    stack = mobile_stack(run.project_root) if store else None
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


Check = dict  # {"check", "status": PASS|FAIL|SKIPPED, "detail"}


def _check(name: str, problems: Sequence[str], ok: str = "") -> Check:
    if problems:
        return {"check": name, "status": "FAIL", "detail": "; ".join(problems)}
    return {"check": name, "status": "PASS", "detail": ok}


def _skipped(name: str, tool: str) -> Check:
    return {"check": name, "status": "SKIPPED", "detail": f"{TOOL_MISSING_CODE} {tool} no está en el PATH."}


def _run_tool(name: str, argv: Sequence[str], cwd: Path, runner: Callable, timeout: int) -> Check:
    try:
        proc = runner(list(argv), cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                      text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"check": name, "status": "FAIL", "detail": f"superó {timeout} s"}
    except OSError as exc:
        return {"check": name, "status": "FAIL", "detail": str(exc)}
    if proc.returncode == 0:
        return {"check": name, "status": "PASS", "detail": ""}
    output = (proc.stdout or "").strip().splitlines()
    return {"check": name, "status": "FAIL", "detail": " | ".join(output[-5:]) or f"salió con {proc.returncode}"}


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
    checks.append(_check("artefactos", [f"falta {path}" for path in missing], f"{len(present)} archivos"))
    pending = [path for path in (f"{p}.new" for p in paths) if (workspace / path).is_file()]
    checks.append(_check("sin .new pendientes", [f"integra y borra {path}" for path in pending]))

    texts = {path: (workspace / path).read_text(encoding="utf-8", errors="replace") for path in present}
    placeholders = [f"{path} {problem}" for path, text in texts.items()
                    for problem in deploy_checks.leftover_placeholders(text)]
    checks.append(_check("sin marcadores <<…>>", placeholders))
    secrets = [f"{path} {problem}" for path, text in texts.items() for problem in deploy_checks.secret_literals(text)]
    checks.append(_check("sin secretos en claro", secrets))

    dockerfiles = [path for path in present if Path(path).name == "Dockerfile" or path.endswith(".Dockerfile")]
    if dockerfiles:
        checks.append(_check("Dockerfile: USER y HEALTHCHECK", [
            f"{path}: {problem}" for path in dockerfiles for problem in deploy_checks.dockerfile_problems(texts[path])
        ]))
    workflows = [path for path in present if path.startswith(".github/workflows/")]
    if workflows:
        checks.append(_check("acciones fijadas por SHA", [
            f"{path}: {problem}" for path in workflows for problem in deploy_checks.unpinned_actions(texts[path])
        ]))
    ci_file = ci_target(plan)
    store = plan.platform in STORE_PLATFORMS
    if store and ci_file and ci_file in texts:
        checks.append(_check("subidas a las tiendas con aprobación manual",
                             deploy_checks.store_release_without_approval(plan.ci, texts[ci_file])))
        if "app-store" in plan.stores:
            checks.append(_check("iOS en macOS", deploy_checks.ios_job_without_macos(plan.ci, texts[ci_file])))
    elif ci_file and "production" in plan.environments and ci_file in texts:
        checks.append(_check("aprobación manual de producción",
                             deploy_checks.missing_production_approval(plan.ci, texts[ci_file])))
    if ci_file in texts and plan.platform in TERRAFORM_PLATFORMS and plan.keyless:
        checks.append(_check("CI sin claves de larga duración", [
            f"{ci_file} {problem}" for problem in deploy_checks.static_cloud_credentials(texts[ci_file])
        ]))
    tomls = [path for path in present if path.endswith(".toml")]
    if tomls:
        checks.append(_check("TOML válido", [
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
                           "detail": f"{TOOL_MISSING_CODE} docker está instalado pero su daemon no responde."})
        elif os_type == "windows":
            # A daemon in Windows-container mode cannot build the Linux images the templates describe.
            checks.append({"check": "docker build", "status": "SKIPPED",
                           "detail": f"{TOOL_MISSING_CODE} el daemon de docker usa contenedores Windows; "
                                     "el Dockerfile es de Linux."})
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
                           "detail": f"{TOOL_MISSING_CODE} hace falta npx y wrangler en las dependencias del proyecto."})

    failed = [item for item in checks if item["status"] == "FAIL"]
    skipped = [item for item in checks if item["status"] == "SKIPPED"]
    return {
        "run_id": run.run_id,
        "workspace": str(workspace),
        "passed": not failed,
        "checks": checks,
        "skipped": [item["check"] for item in skipped],
        "person_commands": store_person_commands(plan) if store else terraform_plan_commands(plan),
        "note": ("Rapid OS no construye, no firma ni publica la app en las tiendas." if store
                 else "Rapid OS no ejecuta terraform plan/apply ni el despliegue."),
    }


def _store_checks(run: DeployRun, texts: Mapping[str, str], which: Callable, runner: Callable) -> list[Check]:
    """eas.json, the signing material git tracks, the .gitignore of the app, and `expo config` when it can run."""
    plan, workspace = run.plan, run.workspace
    folder = app_dir(run.project_root)
    checks: list[Check] = []
    eas_file = _in_app(folder, "eas.json")
    if plan.platform == "eas" and eas_file in texts:
        checks.append(_check("eas.json: builds y submit por pista",
                             deploy_checks.eas_json_problems(texts[eas_file], plan.stores, plan.environments)))
    git = which("git")
    tracked = _git_files(git, workspace, runner) if git else None
    if tracked is None:
        checks.append({"check": "material de firma fuera de git", "status": "SKIPPED",
                       "detail": f"{TOOL_MISSING_CODE} git no está en el PATH o el workspace no es un repositorio."})
    else:
        checks.append(_check("material de firma fuera de git", deploy_checks.tracked_signing_material(tracked)))
    ignores = [workspace / _in_app(f, ".gitignore") for f in dict.fromkeys(("", folder))]
    ignore_texts = [path.read_text(encoding="utf-8", errors="replace") for path in ignores if path.is_file()]
    checks.append(_check(".gitignore cubre el material de firma", deploy_checks.gitignore_signing_gaps(ignore_texts)))
    app = workspace / folder if folder else workspace
    gradle_files = [name for name in GRADLE_BUILD_FILES if (app / name).is_file()]
    if "google-play" in plan.stores and gradle_files:
        checks.append(_check("Gradle: sin contraseñas de firma", [
            f"{_in_app(folder, name)}: {problem}" for name in gradle_files
            for problem in deploy_checks.gradle_signing_literals(
                (app / name).read_text(encoding="utf-8", errors="replace"))
        ]))
    if plan.platform == "fastlane":
        fastfile = _in_app(folder, "fastlane/Fastfile")
        if fastfile in texts:
            checks.append(_check("Fastfile: lanes beta y release por plataforma",
                                 deploy_checks.fastfile_problems(texts[fastfile], plan.stores)))
        bundle = which("bundle")
        if bundle and (app / "Gemfile.lock").is_file() and (app / "fastlane" / "Fastfile").is_file():
            checks.append(_run_tool("fastlane lanes", [bundle, "exec", "fastlane", "lanes"], app, runner,
                                    TOOL_TIMEOUT))
        else:
            checks.append({"check": "fastlane lanes", "status": "SKIPPED",
                           "detail": f"{TOOL_MISSING_CODE} hace falta bundle, el Fastfile y Gemfile.lock "
                                     "(bundle install) en la app."})
    if plan.platform == "eas":
        npx = which("npx")
        if npx and (app / "node_modules" / "expo").is_dir():
            checks.append(_run_tool("expo config", [npx, "expo", "config", "--json"], app, runner, TOOL_TIMEOUT))
        else:
            checks.append({"check": "expo config", "status": "SKIPPED",
                           "detail": f"{TOOL_MISSING_CODE} hace falta npx y expo instalado en la app (npm ci)."})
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
        lines.append(f"  {item['status']:<7} {item['check']}{detail}")
    if result.get("skipped"):
        lines.append("Comprobaciones omitidas (díselas a la persona en la aprobación): " + ", ".join(result["skipped"]))
    commands = result.get("person_commands") or []
    if commands:
        lines.append("La persona ejecuta con sus credenciales (Rapid OS no lo hace):")
        lines.extend(f"  {command}" for command in commands)
    lines.append(str(result.get("note", "")))
    if not result.get("passed"):
        lines.append(f"{VERIFY_CODE} La verificación del despliegue falló: corrige los FAIL y vuelve a ejecutarla.")
    return lines


def scaffold_lines(result: Mapping) -> list[str]:
    lines = [f"rapid deploy scaffold ({result.get('workspace')})"]
    for label, key in (("Escrito", "written"), ("Junto al existente", "beside"), ("Reutilizado", "reused")):
        for path in result.get(key, []):
            lines.append(f"  {label}: {path}")
    lines.extend(f"  Nota: {note}" for note in result.get("notes", []))
    lines.append(str(result.get("next", "")))
    return lines
