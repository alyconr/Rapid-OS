"""`/rapid-deploy`: recommend a deployment for the repository, scaffold its artifacts and verify them.

Rapid OS generates and verifies deployment artifacts; it never deploys. `recommend` is read-only and deterministic:
it crosses the deploy profile (prototype, MVP, corporate) with what the repository is (setup stacks, services,
scanner facts) and the data in `templates/deploy/profiles.json` and `free-tiers.json`. The agent adds what only the
code says (ports, environment variables, workers) by reading it, with CodeGraph when the project has it."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Iterable, Mapping, Sequence

from rapid_os.core.i18n import tr
from rapid_os.domain.deploy_plan import PROFILES, STORE_PLATFORMS, STORES, TERRAFORM_PLATFORMS, DeployPlan

RECOMMEND_SCHEMA_VERSION = 1
# Frontend stacks that build to static files; the other frontend stacks render on a server (SSR).
STATIC_FRONTENDS = frozenset({"react-vite", "vue-vite", "svelte-vite", "angular"})
# Where each kind of CI or IaC lives once generated (also what `scaffold` writes).
CI_TARGETS = {
    "github-actions": ".github/workflows/rapid-deploy.yml",
    "gitlab-ci": ".gitlab-ci.yml",
    "jenkins": "Jenkinsfile",
}
# A store release lives beside the hosting pipeline, so a project with a backend and an app keeps both.
STORE_CI_TARGETS = {
    "github-actions": ".github/workflows/rapid-release-mobile.yml",
    "gitlab-ci": ".gitlab/ci/rapid-mobile.yml",
    "jenkins": "Jenkinsfile.mobile",
}
# The stores each mobile stack reaches: a native app targets one; Expo and Flutter build for both.
STORES_BY_STACK = {"ios-swift": ("app-store",), "android-kotlin": ("google-play",)}
# The commands the person runs from the fastlane folder, per store (Rapid OS never runs a lane).
FASTLANE_PLATFORM = {"app-store": "ios", "google-play": "android"}
TERRAFORM_DIR = "infra/terraform"
DETECTED_CI = ("github-actions", "gitlab-ci", "jenkins")
DETECTED_IAC = ("terraform",)
# The texts of profiles.json and free-tiers.json shown to a person (in English, translated at load); the other
# values are identifiers, names, dates and URLs.
DEPLOY_TEXT_KEYS = frozenset({"summary", "effort", "lock_in", "needs_macos", "limits", "caveats", "fee", "note"})


def ci_target(plan: DeployPlan) -> str | None:
    """The pipeline file this plan writes: the store release has its own; None without CI."""
    if plan.platform == "desktop":
        return {"github-actions": ".github/workflows/rapid-desktop.yml", "gitlab-ci": ".gitlab/ci/rapid-desktop.yml",
                "jenkins": "Jenkinsfile.desktop"}.get(plan.ci)
    targets = STORE_CI_TARGETS if plan.platform in STORE_PLATFORMS else CI_TARGETS
    return targets.get(plan.ci)


class DeployError(ValueError):
    """A deploy command that cannot go on (no plan, unknown profile, unreadable data)."""

    def __init__(self, code: str, message: str):
        super().__init__(f"{code} {message}")
        self.code = code


def load_deploy_data(templates_dir: Path) -> tuple[dict, dict]:
    deploy_dir = Path(templates_dir) / "deploy"
    profiles = json.loads((deploy_dir / "profiles.json").read_text(encoding="utf-8"))
    free_tiers = json.loads((deploy_dir / "free-tiers.json").read_text(encoding="utf-8"))
    profiles = _translated_texts(profiles)
    profiles["needs"] = {need: tr(label) for need, label in (profiles.get("needs") or {}).items()}
    return profiles, _translated_texts(free_tiers)


def _translated_texts(node, key: str = ""):
    """The data with tr() applied to the strings under DEPLOY_TEXT_KEYS."""
    if isinstance(node, dict):
        return {k: _translated_texts(v, k) for k, v in node.items()}
    if isinstance(node, list):
        return [_translated_texts(item, key) for item in node]
    if isinstance(node, str) and key in DEPLOY_TEXT_KEYS:
        return tr(node)
    return node


def default_profile(archetype: str | None) -> str:
    """The profile the setup archetype suggests: the archetype's own (`prototype`, `corporate`), `mvp` otherwise."""
    return archetype if archetype in ("prototype", "corporate") else "mvp"


def _stack_language(templates_dir: Path, component: str, stack_id: str) -> str | None:
    path = Path(templates_dir) / "stacks" / component / f"{stack_id}.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    language = data.get("language")
    return language if isinstance(language, str) else None


def workloads_from_setup(state, templates_dir: Path) -> dict[str, list[str] | bool]:
    """What has to be hosted: static files, a server-rendered frontend (with its language), servers."""
    result: dict[str, list[str] | bool] = {"static": False, "ssr": [], "server": []}
    if state is None:
        return result
    stacks = getattr(state, "stacks", {}) or {}
    frontend = stacks.get("frontend")
    backend = stacks.get("backend")
    if frontend is not None:
        language = _stack_language(templates_dir, "frontend", frontend.id) or "TypeScript"
        if frontend.id in STATIC_FRONTENDS:
            result["static"] = True
        else:
            result["ssr"] = [language]
    # A full-stack framework (Next.js) is stored under frontend and backend: it is one SSR server.
    if backend is not None and (frontend is None or backend.id != frontend.id):
        language = _stack_language(templates_dir, "backend", backend.id) or "*"
        result["server"] = [language]
    # An app is not hosted: it goes to the stores, so it is its own workload (only when there is one).
    if "desktop" in stacks:
        result["desktop"] = [stacks["desktop"].id]
        result["desktop_targets"] = list(state.desktop_targets)
    mobile = stacks.get("mobile")
    if mobile is not None:
        result["mobile"] = [mobile.id]
    return result


def workloads_from_facts(facts: Iterable) -> dict[str, list[str] | bool]:
    """A repository without onboarding: a Dockerfile means a server; otherwise, nothing is assumed."""
    languages = sorted({fact.value for fact in facts if fact.category == "language"})
    docker = any(fact.category == "docker" for fact in facts)
    return {"static": False, "ssr": [], "server": (languages or ["*"]) if docker else []}


def _supports(allowed: object, languages: Sequence[str]) -> bool:
    if allowed == "*":
        return True
    if not isinstance(allowed, list):
        return False
    return all(language in allowed for language in languages)


def _workload_gap(platform: Mapping, workloads: Mapping) -> str | None:
    supported = platform.get("workloads", {})
    if workloads.get("static") and supported.get("static") is None:
        return tr("does not host static files")
    for kind, label in (("ssr", tr("the server-rendered frontend")), ("server", tr("the backend"))):
        languages = list(workloads.get(kind) or [])
        if not languages:
            continue
        allowed = supported.get(kind)
        if allowed == "*":
            continue
        if not allowed or "*" in languages or not _supports(allowed, languages):
            return tr("does not run {label} ({languages})").format(label=label, languages=", ".join(languages))
    return None


def _free_tier(platform_id: str, roles: Sequence[tuple[str, str]], ci: str, free_data: Mapping) -> dict:
    """Whether the platform plus free external services cover every role: `full`, `partial` or `none`."""
    entries = [e for e in free_data.get("entries", []) if isinstance(e, Mapping)]
    own = [e for e in entries if e.get("provider") == platform_id]
    hosting = [e for e in own if e.get("role") == "hosting"]
    if not hosting:
        return {"coverage": "none", "uncovered": ["hosting"], "providers": [], "items": []}
    items = [hosting[0]]
    uncovered: list[str] = []
    for role, engine in roles:
        match = next(
            (e for e in own if e.get("role") == role and engine in e.get("engines", [])),
            None,
        ) or next(
            (
                e for e in entries
                if e.get("provider") not in TERRAFORM_PLATFORMS
                and e.get("provider") != platform_id
                and e.get("role") == role
                and engine in e.get("engines", [])
                and not any(x.get("provider") == e.get("provider") and x.get("role") == "hosting" for x in entries)
            ),
            None,
        )
        if match is None:
            uncovered.append(f"{role} ({engine})")
        elif match not in items:
            items.append(match)
    ci_engine = ci if ci in CI_TARGETS else None
    if ci_engine:
        ci_entry = next((e for e in entries if e.get("role") == "ci" and ci_engine in e.get("engines", [])), None)
        if ci_entry is not None:
            items.append(ci_entry)
    providers = sorted({str(e.get("provider")) for e in items if e.get("role") != "ci"})
    return {
        "coverage": "partial" if uncovered else "full",
        "uncovered": uncovered,
        "providers": providers,
        "items": [
            {key: e.get(key) for key in ("provider", "service", "role", "limits", "caveats", "source", "checked")}
            for e in items
        ],
    }


def _codegraph_state(project_root: Path, config: Mapping, which=shutil.which) -> dict[str, object]:
    from rapid_os.adapters.extras import project_extras, resolve_codegraph

    disabled = config.get("extras_disabled")
    if isinstance(disabled, list) and "codegraph" in disabled:
        # Deploy can also find an index independently of project rules. Respect an explicit opt-out.
        return {"cli": "disabled", "indexed": False, "in_project_rules": False}
    return {
        "cli": "installed" if resolve_codegraph(which_fn=which) else "missing",
        "indexed": (Path(project_root) / ".codegraph").is_dir(),
        "in_project_rules": "codegraph" in project_extras(config),
    }


def recommend(
    *,
    profile: str | None,
    archetype: str | None,
    workloads: Mapping,
    services: Sequence[tuple[str, str]],
    detected: Sequence[str],
    docker: bool,
    needs: Sequence[str],
    templates_dir: Path,
    codegraph: Mapping | None = None,
) -> dict[str, object]:
    """Pure: the ranked deployment options for these inputs (2-3 options, plus what was excluded and why)."""
    profiles_data, free_data = load_deploy_data(templates_dir)
    known_needs = profiles_data.get("needs", {})
    unknown = [need for need in needs if need not in known_needs]
    if unknown:
        raise DeployError(
            "RAPID1449", tr("Unknown need: {unknown}. Valid: {valid}.").format(
                unknown=", ".join(unknown), valid=", ".join(known_needs))
        )
    chosen = profile or default_profile(archetype)
    if chosen not in PROFILES:
        raise DeployError("RAPID1449", tr("Unknown profile '{profile}'. Valid: {valid}.").format(
            profile=chosen, valid=", ".join(PROFILES)))
    rules = profiles_data["profiles"][chosen]
    platforms = profiles_data["platforms"]
    detected_platforms = [d for d in detected if d in platforms]
    detected_ci = [d for d in detected if d in DETECTED_CI]
    detected_iac = [d for d in detected if d in DETECTED_IAC]

    options: list[dict[str, object]] = []
    excluded: list[dict[str, str]] = []
    mobile = [str(stack) for stack in (workloads.get("mobile") or [])]
    hosting = any(workloads.get(kind) for kind in ("static", "ssr", "server"))
    # An app alone has nothing to host: the hosting options would answer a question nobody asked.
    prefer = rules["prefer"] if hosting or not (mobile or workloads.get("desktop")) else []
    for order, platform_id in enumerate(prefer):
        platform = platforms[platform_id]
        gap = _workload_gap(platform, workloads)
        blocked = [need for need in needs if need in platform.get("unsupported_needs", [])]
        if gap or blocked:
            reason = gap or tr("does not support: {needs}").format(needs=", ".join(known_needs[n] for n in blocked))
            excluded.append({"platform": platform_id, "reason": reason})
            continue
        managed = {engine: ("platform" if engine in platform.get("managed", []) else "external") for _, engine in services}
        if detected_ci:
            ci = detected_ci[0]
        elif chosen == "prototype":
            ci = "none"
        else:
            ci = "github-actions"
        if chosen == "corporate" and platform_id in TERRAFORM_PLATFORMS:
            iac = "terraform"
        elif "terraform" in detected_iac and platform_id in TERRAFORM_PLATFORMS and chosen != "prototype":
            iac = "terraform"
        else:
            iac = "native"
        reasons: list[str] = []
        score = order * 10
        if platform_id in detected_platforms:
            score -= 1000
            reasons.append(tr("the repository already has configuration for this platform: it is reused"))
        external = [engine for engine, where in managed.items() if where == "external"]
        if external and chosen != "prototype":
            score += 5 * len(external)
        if not external and services:
            reasons.append(tr("manages every service of the project: {services}").format(
                services=", ".join(engine for _, engine in services)))
        option: dict[str, object] = {
            "platform": platform_id,
            "iac": iac,
            "ci": ci,
            "environments": list(rules["environments"]),
            "managed": managed,
            "effort": platform.get("effort", ""),
            "lock_in": platform.get("lock_in", ""),
            "reasons": reasons,
        }
        if chosen == "prototype":
            free = _free_tier(platform_id, services, ci, free_data)
            option["free_tier"] = free
            if free["coverage"] == "full":
                score -= 500 - 10 * len(free["providers"])
                reasons.append(tr("fits entirely in free tiers ({providers})").format(providers=", ".join(free["providers"])))
            elif free["coverage"] == "partial":
                score -= 200
                reasons.append(tr("partial free tier: missing {uncovered}").format(uncovered=", ".join(free["uncovered"])))
        if docker and platform_id in ("render", "railway", "gcp", "aws", "azure", "dokploy"):
            reasons.append(tr("runs the Dockerfile the repository already has"))
        option["_score"] = score
        options.append(option)
    options.sort(key=lambda item: item["_score"])  # type: ignore[arg-type,return-value]
    for item in options:
        item.pop("_score")
    mobile_options = _mobile_options(mobile, chosen, rules, platforms, detected, detected_ci, free_data, excluded)
    note = tr("Rapid OS generates and verifies the deployment; it never deploys. Free tiers change: confirm the "
              "limits at the source of each one.")
    if mobile:
        note += " " + tr("It never builds, signs or publishes the app to the stores: the pipeline or the person "
                         "does.")
    result: dict[str, object] = {
        "schema_version": RECOMMEND_SCHEMA_VERSION,
        "profile": chosen,
        "profile_source": "chosen" if profile else ("archetype" if archetype else "default"),
        "profiles": {pid: data["summary"] for pid, data in profiles_data["profiles"].items()},
        "workloads": dict(workloads),
        "services": [{"role": role, "engine": engine} for role, engine in services],
        "needs": list(needs),
        "detected": {"platforms": detected_platforms, "ci": detected_ci, "iac": detected_iac, "docker": docker},
        "codegraph": dict(codegraph) if codegraph is not None else None,
        "options": options[:3],
        "excluded": excluded,
        "note": note,
    }
    if workloads.get("desktop"):
        result["desktop_options"] = [{"platform": "desktop", "stack": stack, "iac": "native",
                                      "desktop_targets": workloads.get("desktop_targets", []),
                                      "environments": ["internal"], "ci": "github-actions"}
                                     for stack in workloads["desktop"]]
    if mobile:
        result["mobile_options"] = mobile_options
        result["store_accounts"] = [dict(item) for item in free_data.get("store_accounts", [])]
    return result


def _mobile_options(
    mobile: Sequence[str],
    chosen: str,
    rules: Mapping,
    platforms: Mapping,
    detected: Sequence[str],
    detected_ci: Sequence[str],
    free_data: Mapping,
    excluded: list[dict[str, str]],
) -> list[dict[str, object]]:
    """The store options for the app, ranked like the hosting ones: what the repository uses goes first."""
    if not mobile:
        return []
    stack = mobile[0]
    stores = list(STORES_BY_STACK.get(stack, STORES))
    ranked: list[tuple[int, dict[str, object]]] = []
    for order, platform_id in enumerate(rules.get("mobile_prefer", [])):
        platform = platforms[platform_id]
        if stack not in platform.get("stacks", []):
            excluded.append({"platform": platform_id, "reason": tr("does not build a {stack} app").format(stack=stack)})
            continue
        reasons: list[str] = []
        score = order * 10
        if platform_id in detected:
            score -= 1000
            reasons.append(tr("the repository already has configuration for this platform: it is reused"))
        ci = detected_ci[0] if detected_ci else ("none" if chosen == "prototype" else "github-actions")
        option: dict[str, object] = {
            "platform": platform_id,
            "stack": stack,
            "stores": stores,
            "iac": "native",
            "ci": ci,
            "environments": list(rules.get("store_environments", ["internal"])),
            "effort": platform.get("effort", ""),
            "lock_in": platform.get("lock_in", ""),
            "needs_macos": platform.get("needs_macos", ""),
            "reasons": reasons,
        }
        free = [
            {key: e.get(key) for key in ("provider", "service", "role", "limits", "caveats", "source", "checked")}
            for e in free_data.get("entries", [])
            if isinstance(e, Mapping) and e.get("provider") == platform_id and e.get("role") == "mobile-build"
        ]
        if free:
            option["free_tier"] = {"coverage": "full", "items": free}
        ranked.append((score, option))
    ranked.sort(key=lambda item: item[0])
    return [option for _, option in ranked]


def recommend_for_project(
    project_root: Path,
    rapid_dir: Path,
    templates_dir: Path,
    *,
    profile: str | None,
    needs: Sequence[str],
) -> dict[str, object]:
    """`recommend` with the inputs read from the project: setup, config, scanner facts, CodeGraph."""
    from rapid_os.adapters.setup_store import read_setup_file
    from rapid_os.core.config import load_project_config
    from rapid_os.domain.scanner import build_project_model

    state, _error = read_setup_file(Path(rapid_dir))
    facts = build_project_model(Path(project_root)).facts
    workloads = workloads_from_setup(state, templates_dir)
    if not any(workloads.values()):
        workloads = workloads_from_facts(facts)
    services = [
        (choice.role, choice.engine)
        for choice in (getattr(state, "services", None) or ())
        if getattr(choice, "when", "now") == "now"
    ]
    detected = sorted({fact.value for fact in facts if fact.category == "deploy_provider"})
    docker = any(fact.category == "docker" for fact in facts)
    config = load_project_config(Path(rapid_dir) / "config.json")
    return recommend(
        profile=profile,
        archetype=getattr(state, "archetype", None),
        workloads=workloads,
        services=services,
        detected=detected,
        docker=docker,
        needs=needs,
        templates_dir=templates_dir,
        codegraph=_codegraph_state(project_root, config),
    )


def recommend_lines(result: Mapping) -> list[str]:
    """The recommendation for a person: the profile, what was detected, and each option with its reasons."""
    detected = result.get("detected", {}) or {}
    lines = [tr("Profile: {profile} ({source})").format(profile=result.get("profile"), source=result.get("profile_source"))]
    found = [*detected.get("platforms", []), *detected.get("ci", []), *detected.get("iac", [])]
    for desktop in result.get("desktop_options", []):
        lines.append(tr("Desktop packages for {stack}: {targets}. Sign and publish manually.").format(
            stack=desktop["stack"], targets=", ".join(desktop["desktop_targets"]) or "—"))
    if detected.get("docker"):
        found.append("Dockerfile")
    if found:
        lines.append(tr("Detected in the repository: {found}").format(found=", ".join(found)))
    codegraph = result.get("codegraph") or {}
    if codegraph:
        state = (tr("indexed") if codegraph.get("indexed")
                 else tr("CLI {cli}, no index").format(cli=codegraph.get("cli")))
        lines.append(f"CodeGraph: {state}")
    for number, option in enumerate(result.get("options", []), start=1):
        lines.append(
            tr("{number}. {platform} · IaC {iac} · CI/CD {ci} · environments {environments} · effort {effort} · "
               "lock-in {lock_in}").format(
                number=number, platform=option["platform"], iac=option["iac"], ci=option["ci"],
                environments=", ".join(option["environments"]), effort=option.get("effort"),
                lock_in=option.get("lock_in"))
        )
        lines.extend(f"   - {reason}" for reason in option.get("reasons", []))
        free = option.get("free_tier")
        if free:
            lines.append("   " + tr("free tier: {coverage}").format(coverage=free["coverage"]))
            for item in free.get("items", []):
                caveats = "; ".join(item.get("caveats") or [])
                lines.append(
                    f"     {item.get('service')} ({item.get('role')}): {item.get('limits')}"
                    + (f" — {caveats}" if caveats else "")
                    + f" [{item.get('checked')}: {item.get('source')}]"
                )
    mobile_options = result.get("mobile_options") or []
    if mobile_options:
        lines.append(tr("Mobile app, to the stores:"))
    for number, option in enumerate(mobile_options, start=1):
        lines.append(
            tr("{number}. {platform} ({stack}) · stores {stores} · CI/CD {ci} · tracks {tracks} · effort {effort} · "
               "lock-in {lock_in}").format(
                number=number, platform=option["platform"], stack=option.get("stack"),
                stores=", ".join(option["stores"]), ci=option["ci"], tracks=", ".join(option["environments"]),
                effort=option.get("effort"), lock_in=option.get("lock_in"))
        )
        lines.extend(f"   - {reason}" for reason in option.get("reasons", []))
        if option.get("needs_macos"):
            lines.append(f"   macOS: {option['needs_macos']}")
        for item in (option.get("free_tier") or {}).get("items", []):
            caveats = "; ".join(item.get("caveats") or [])
            lines.append(
                "   " + tr("free tier: {service}: {limits}").format(service=item.get("service"), limits=item.get("limits"))
                + (f" — {caveats}" if caveats else "")
                + f" [{item.get('checked')}: {item.get('source')}]"
            )
    for account in result.get("store_accounts") or []:
        lines.append(
            tr("Account for {store}: {fee}").format(store=account.get("store"), fee=account.get("fee"))
            + f" [{account.get('checked')}: {account.get('source')}]"
        )
    for item in result.get("excluded", []):
        lines.append(tr("Ruled out {platform}: {reason}").format(platform=item["platform"], reason=item["reason"]))
    lines.append(str(result.get("note", "")))
    return lines


def terraform_plan_commands(plan: DeployPlan) -> list[str]:
    if plan.iac != "terraform":
        return []
    return [
        f"terraform -chdir={TERRAFORM_DIR} init",
        f"terraform -chdir={TERRAFORM_DIR} plan -var-file=" + tr("<environment>") + ".tfvars",
    ]


def store_person_commands(plan: DeployPlan) -> list[str]:
    """What the person runs to set up signing and try the first build: Rapid OS never runs them."""
    if plan.platform == "eas":
        return ["eas credentials", "eas build --profile preview"]
    if plan.platform == "fastlane":
        return [f"bundle exec fastlane {FASTLANE_PLATFORM[store]} beta" for store in plan.stores]
    return []


def deploy_handover(plan: DeployPlan) -> dict[str, object]:
    """What the person needs at the approval: the plan, the commands they run, and who deploys after the merge."""
    target = ci_target(plan)
    if plan.platform == "desktop":
        return {"plan": plan.to_dict(), "person_commands": [],
                "who_deploys": tr("Run {target} on each target and review the packages and checksums.").format(target=target),
                "never": tr("A person controls desktop signing and publication.")}
    if plan.platform in STORE_PLATFORMS:
        stores = ", ".join(plan.stores)
        if target:
            deploys = tr("The pipeline ({ci}, {target}) builds and uploads the app to {stores} after the merge; "
                         "the upload to production only after a manual approval.").format(
                ci=plan.ci, target=target, stores=stores)
        else:
            deploys = tr("The person builds and uploads the app to {stores} with {platform}, from their machine.").format(
                stores=stores, platform=plan.platform)
        return {
            "plan": plan.to_dict(),
            "person_commands": store_person_commands(plan),
            "who_deploys": deploys,
            "never": tr("Rapid OS does not build, sign or publish the app to the stores: the pipeline or the person does."),
        }
    if target:
        deploys = tr("The pipeline ({ci}, {target}) deploys after the merge, with a manual approval for production.").format(
            ci=plan.ci, target=target)
    else:
        deploys = tr("The git integration of {platform} (or its CLI, by hand) deploys after the merge.").format(
            platform=plan.platform)
    return {
        "plan": plan.to_dict(),
        "person_commands": terraform_plan_commands(plan),
        "who_deploys": deploys,
        "never": tr("Rapid OS does not run terraform apply or the deployment: the pipeline or the person runs them."),
    }


def deploy_handover_lines(handover: Mapping) -> list[str]:
    plan = handover.get("plan", {})
    lines = [
        tr("Deployment plan:"),
        "  " + tr("Profile: {profile} · Platform: {platform} · IaC: {iac} · CI/CD: {ci}").format(
            profile=plan.get("profile"), platform=plan.get("platform"), iac=plan.get("iac"), ci=plan.get("ci")),
        "  " + tr("Environments: {environments}").format(environments=", ".join(plan.get("environments", []))),
    ]
    if plan.get("stores"):
        lines.append("  " + tr("Stores: {stores}").format(stores=", ".join(plan.get("stores", []))))
    lines += [
        "  " + tr("Secrets: {value}").format(value=plan.get("secrets_strategy")),
        "  " + tr("Rollback: {value}").format(value=plan.get("rollback")),
        "  " + tr("Check after deploying: {value}").format(value=plan.get("smoke_check")),
    ]
    if plan.get("cost"):
        lines.append("  " + tr("Cost: {value}").format(value=plan.get("cost")))
    for fact in plan.get("code_facts", []) or []:
        lines.append("  " + tr("From the code: {fact} ({source})").format(fact=fact.get("fact"), source=fact.get("source")))
    commands = handover.get("person_commands") or []
    if commands:
        lines.append(tr("Before the merge, with your credentials (Rapid OS does not run it):"))
        lines.extend(f"  {command}" for command in commands)
    lines.append(str(handover.get("who_deploys", "")))
    lines.append(str(handover.get("never", "")))
    return lines
