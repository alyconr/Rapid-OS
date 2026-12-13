"""The deployment plan a `deploy` spec declares: profile, platform, IaC, CI and how it is verified and undone.

Rapid OS generates and verifies deployment artifacts; it never deploys. The plan is what `rapid deploy scaffold`
and `rapid deploy verify` read, and what the person approves. The profile (prototype, MVP, corporate) decides how
much infrastructure is acceptable: a prototype never gets Terraform; a corporate deploy to a cloud always does."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Iterable, Mapping

from rapid_os.core.i18n import N_, tr
from rapid_os.domain.catalog import DESKTOP_TARGETS

DEPLOY_PLAN_CODE = "RAPID1445"

PROFILES = ("prototype", "mvp", "corporate")
IAC_TOOLS = ("terraform", "native", "none")
CI_SYSTEMS = ("github-actions", "gitlab-ci", "jenkins", "none")
COSTS = ("free-tier", "paid", "unknown")
# How a Jenkins pipeline reaches aws, azure or gcp: a short-lived OIDC token (the OpenID Connect Provider plugin) or
# long-lived keys in the Jenkins credential store. GitHub Actions and GitLab CI/CD are always keyless. Without the
# field a Jenkins plan uses the store, as before 3.4.
CI_AUTH = ("oidc", "store")
# The clouds Rapid OS has Terraform modules for: every other platform deploys with its own file (`native`).
TERRAFORM_PLATFORMS = ("aws", "azure", "gcp")
# The platforms that take a mobile app to the stores: their environments are store tracks, not servers.
STORE_PLATFORMS = ("eas", "fastlane")
STORES = ("app-store", "google-play")
# internal: Play internal testing / TestFlight internal; beta: a closed track / TestFlight external;
# production: the public release, staged on Play and phased on the App Store.
STORE_TRACKS = ("internal", "beta", "production")

DEPLOY_PLAN_KEYS = (
    "profile",
    "platform",
    "iac",
    "ci",
    "environments",
    "secrets_strategy",
    "rollback",
    "smoke_check",
    "registry",
    "artifacts",
    "cost",
    "code_facts",
    "stores",
    "ci_auth",
    "ci_auth_reason",
    "desktop_targets", "app_id", "app_version",
)
# Shown in RAPID1445 (through tr()).
DEPLOY_PLAN_SHAPE = N_(
    '"deploy_plan": {"profile": "prototype|mvp|corporate", "platform": "<rapid deploy recommend>", '
    '"iac": "terraform|native|none", "ci": "github-actions|gitlab-ci|jenkins|none", '
    '"environments": ["production"], "secrets_strategy": "...", "rollback": "...", "smoke_check": "...", '
    '"artifacts": ["<relative path>"]}; with platform eas or fastlane add "stores": ["app-store", "google-play"] '
    '(and "environments" are tracks: internal, beta, production); with ci jenkins on aws, azure or gcp add '
    '"ci_auth": "oidc|store" (store in corporate needs "ci_auth_reason")'
)


def _text(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"deploy_plan.{name} must be a non-empty string")
    return value.strip()


def _relative_path(raw: object) -> str:
    if not isinstance(raw, str):
        raise ValueError("deploy_plan.artifacts must be relative paths")
    text = raw.strip().replace("\\", "/")
    while text.startswith("./"):
        text = text[2:]
    path = PurePosixPath(text)
    if (
        not text
        or path.is_absolute()
        or (len(text) > 1 and text[1] == ":")
        or ".." in path.parts
        or path.parts[0] == ".rapid-os"
    ):
        raise ValueError(f"deploy_plan.artifacts: '{raw}' must be a path inside the project, outside .rapid-os/")
    return path.as_posix()


def _items(raw: object, name: str) -> tuple:
    if raw is None:
        return ()
    if isinstance(raw, (str, bytes, Mapping)) or not isinstance(raw, Iterable):
        raise ValueError(f"deploy_plan.{name} must be a list")
    return tuple(raw)


@dataclass(frozen=True)
class CodeFact:
    """Something the code does that the deployment depends on, and where it was seen (`file:line`)."""

    fact: str
    source: str

    def __post_init__(self):
        object.__setattr__(self, "fact", _text(self.fact, "code_facts[].fact"))
        object.__setattr__(self, "source", _text(self.source, "code_facts[].source"))

    def to_dict(self) -> dict[str, str]:
        return {"fact": self.fact, "source": self.source}


@dataclass(frozen=True)
class DeployPlan:
    profile: str
    platform: str
    iac: str
    ci: str
    environments: tuple[str, ...]
    secrets_strategy: str
    rollback: str
    smoke_check: str
    registry: str = ""
    artifacts: tuple[str, ...] = ()
    cost: str = ""
    code_facts: tuple[CodeFact, ...] = ()
    stores: tuple[str, ...] = ()
    ci_auth: str = ""
    ci_auth_reason: str = ""
    desktop_targets: tuple[str, ...] = ()
    app_id: str = ""
    app_version: str = ""

    def __post_init__(self):
        for name, allowed in (("profile", PROFILES), ("iac", IAC_TOOLS), ("ci", CI_SYSTEMS)):
            value = _text(getattr(self, name), name).lower()
            if value not in allowed:
                raise ValueError(f"deploy_plan.{name} '{value}' must be one of: {', '.join(allowed)}")
            object.__setattr__(self, name, value)
        object.__setattr__(self, "platform", _text(self.platform, "platform").lower())
        for name in ("secrets_strategy", "rollback", "smoke_check"):
            object.__setattr__(self, name, _text(getattr(self, name), name))
        environments = tuple(_text(item, "environments[]").lower() for item in _items(self.environments, "environments"))
        if not environments:
            raise ValueError("deploy_plan.environments needs at least one environment")
        if len(environments) != len(set(environments)):
            raise ValueError("deploy_plan.environments must not repeat an environment")
        object.__setattr__(self, "environments", environments)
        if not isinstance(self.registry, str):
            raise ValueError("deploy_plan.registry must be a string")
        object.__setattr__(self, "registry", self.registry.strip())
        artifacts = tuple(_relative_path(item) for item in _items(self.artifacts, "artifacts"))
        if len(artifacts) != len(set(artifacts)):
            raise ValueError("deploy_plan.artifacts must not repeat a path")
        object.__setattr__(self, "artifacts", artifacts)
        if not isinstance(self.cost, str):
            raise ValueError("deploy_plan.cost must be a string")
        cost = self.cost.strip().lower()
        if cost and cost not in COSTS:
            raise ValueError(f"deploy_plan.cost '{cost}' must be one of: {', '.join(COSTS)}")
        object.__setattr__(self, "cost", cost)
        facts = tuple(
            item if isinstance(item, CodeFact) else _code_fact(item) for item in _items(self.code_facts, "code_facts")
        )
        object.__setattr__(self, "code_facts", facts)
        stores = tuple(_text(item, "stores[]").lower() for item in _items(self.stores, "stores"))
        for store in stores:
            if store not in STORES:
                raise ValueError(f"deploy_plan.stores '{store}' must be one of: {', '.join(STORES)}")
        if len(stores) != len(set(stores)):
            raise ValueError("deploy_plan.stores must not repeat a store")
        object.__setattr__(self, "stores", stores)
        targets = _items(self.desktop_targets, "desktop_targets")
        if self.platform == "desktop":
            if not targets or any(t not in DESKTOP_TARGETS for t in targets) or len(set(targets)) != len(targets):
                raise ValueError("desktop_targets needs distinct values from windows, macos, linux")
            object.__setattr__(self, "app_id", _text(self.app_id, "app_id"))
            object.__setattr__(self, "app_version", _text(self.app_version, "app_version"))
            if not re.fullmatch(r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", self.app_id):
                raise ValueError("app_id must be a reverse DNS identifier")
            if not re.fullmatch(r"\d+\.\d+\.\d+(?:-[A-Za-z0-9.-]+)?", self.app_version):
                raise ValueError("app_version must be a version such as 1.0.0")
        elif targets or self.app_id or self.app_version:
            raise ValueError("desktop fields only apply to desktop distribution")
        object.__setattr__(self, "desktop_targets", targets)
        for name in ("ci_auth", "ci_auth_reason"):
            if not isinstance(getattr(self, name), str):
                raise ValueError(f"deploy_plan.{name} must be a string")
        ci_auth = self.ci_auth.strip().lower()
        if ci_auth and ci_auth not in CI_AUTH:
            raise ValueError(f"deploy_plan.ci_auth '{ci_auth}' must be one of: {', '.join(CI_AUTH)}")
        object.__setattr__(self, "ci_auth", ci_auth)
        object.__setattr__(self, "ci_auth_reason", self.ci_auth_reason.strip())

    @property
    def keyless(self) -> bool:
        """The pipeline reaches the cloud with OIDC: GitHub Actions, GitLab CI/CD, or Jenkins with ci_auth oidc."""
        return self.ci in ("github-actions", "gitlab-ci") or (self.ci == "jenkins" and self.ci_auth == "oidc")

    def to_dict(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "profile": self.profile,
            "platform": self.platform,
            "iac": self.iac,
            "ci": self.ci,
            "environments": list(self.environments),
            "secrets_strategy": self.secrets_strategy,
            "rollback": self.rollback,
            "smoke_check": self.smoke_check,
        }
        if self.registry:
            payload["registry"] = self.registry
        if self.artifacts:
            payload["artifacts"] = list(self.artifacts)
        if self.cost:
            payload["cost"] = self.cost
        if self.code_facts:
            payload["code_facts"] = [fact.to_dict() for fact in self.code_facts]
        if self.desktop_targets:
            payload.update(desktop_targets=list(self.desktop_targets), app_id=self.app_id, app_version=self.app_version)
        if self.stores:
            payload["stores"] = list(self.stores)
        # Only when set: the digest of a plan without them does not change.
        if self.ci_auth:
            payload["ci_auth"] = self.ci_auth
        if self.ci_auth_reason:
            payload["ci_auth_reason"] = self.ci_auth_reason
        return payload

    @classmethod
    def from_dict(cls, payload: Mapping[str, object]) -> "DeployPlan":
        if not isinstance(payload, Mapping):
            raise ValueError("deploy_plan must be an object")
        unknown = set(payload) - set(DEPLOY_PLAN_KEYS)
        if unknown:
            raise ValueError(f"deploy_plan has unexpected fields: {sorted(unknown)}")
        return cls(
            profile=payload.get("profile", ""),  # type: ignore[arg-type]
            platform=payload.get("platform", ""),  # type: ignore[arg-type]
            iac=payload.get("iac", ""),  # type: ignore[arg-type]
            ci=payload.get("ci", ""),  # type: ignore[arg-type]
            environments=payload.get("environments", ()),  # type: ignore[arg-type]
            secrets_strategy=payload.get("secrets_strategy", ""),  # type: ignore[arg-type]
            rollback=payload.get("rollback", ""),  # type: ignore[arg-type]
            smoke_check=payload.get("smoke_check", ""),  # type: ignore[arg-type]
            registry=payload.get("registry", "") or "",  # type: ignore[arg-type]
            artifacts=payload.get("artifacts", ()),  # type: ignore[arg-type]
            cost=payload.get("cost", "") or "",  # type: ignore[arg-type]
            code_facts=payload.get("code_facts", ()),  # type: ignore[arg-type]
            desktop_targets=payload.get("desktop_targets", ()),
            app_id=payload.get("app_id", ""),
            app_version=payload.get("app_version", ""),
            stores=payload.get("stores", ()) or (),  # type: ignore[arg-type]
            ci_auth=payload.get("ci_auth", "") or "",  # type: ignore[arg-type]
            ci_auth_reason=payload.get("ci_auth_reason", "") or "",  # type: ignore[arg-type]
        )


def _code_fact(raw: object) -> CodeFact:
    if not isinstance(raw, Mapping) or set(raw) - {"fact", "source"}:
        raise ValueError('deploy_plan.code_facts items must be {"fact": "...", "source": "file:line"}')
    return CodeFact(fact=raw.get("fact", ""), source=raw.get("source", ""))  # type: ignore[arg-type]


def deploy_platforms(templates_dir: Path) -> tuple[str, ...]:
    """The platforms Rapid OS has a guide for: the stems of `templates/deploy/*.md`."""
    return tuple(sorted(path.stem for path in (Path(templates_dir) / "deploy").glob("*.md")))


def profile_rule_error(plan: DeployPlan) -> str | None:
    """Which profile rule the plan breaks, in words; None when it fits its profile."""
    if plan.platform == "desktop":
        if plan.stores or plan.iac != "native" or plan.ci == "none" or plan.ci_auth:
            return tr("Desktop packaging needs native tooling and a CI pipeline without cloud credentials or stores.")
        if any(e not in STORE_TRACKS for e in plan.environments):
            return tr("Use internal, beta or production for desktop distribution.")
        if "production" in plan.environments and (plan.profile == "prototype" or plan.environments[0] == "production"):
            return tr("Desktop production requires an MVP or corporate project and a test channel first.")
        return None
    if plan.platform in STORE_PLATFORMS:
        return _store_rule_error(plan)
    if plan.stores:
        return (
            tr("stores is only used with a store platform ({platforms}); '{platform}' hosts servers or files.")
            .format(platforms=", ".join(STORE_PLATFORMS), platform=plan.platform)
        )
    cloud = plan.platform in TERRAFORM_PLATFORMS
    auth = _ci_auth_rule_error(plan, cloud)
    if auth:
        return auth
    if plan.iac == "terraform" and not cloud:
        return (
            tr("iac 'terraform' is only available for {platforms}; '{platform}' deploys with its own file "
               "(iac 'native').").format(platforms=", ".join(TERRAFORM_PLATFORMS), platform=plan.platform)
        )
    if plan.profile == "prototype" and plan.iac == "terraform":
        return (
            tr("a prototype has no Terraform: use iac 'native' (the platform's file) or 'none', or change the "
               "profile to 'mvp' or 'corporate'.")
        )
    if plan.profile == "corporate":
        if cloud and plan.iac != "terraform":
            return tr("a corporate deployment on {platform} needs iac 'terraform'.").format(platform=plan.platform)
        if plan.ci == "none":
            return tr("a corporate deployment needs a CI/CD pipeline (github-actions, gitlab-ci or jenkins).")
    return None


def _ci_auth_rule_error(plan: DeployPlan, cloud: bool) -> str | None:
    """ci_auth chooses how Jenkins reaches aws, azure or gcp; corporate asks for OIDC or a reason for the keys."""
    if plan.ci_auth and not (plan.ci == "jenkins" and cloud):
        return (
            tr("ci_auth is only used with ci 'jenkins' on {platforms}: GitHub Actions and GitLab CI/CD always "
               "deploy without keys (OIDC).").format(platforms=", ".join(TERRAFORM_PLATFORMS))
        )
    if plan.ci_auth_reason and plan.ci_auth != "store":
        return tr("ci_auth_reason is only used with ci_auth 'store': it explains why Jenkins keeps cloud keys.")
    if plan.profile == "corporate" and plan.ci == "jenkins" and cloud and plan.ci_auth != "oidc" \
            and not plan.ci_auth_reason:
        return (
            tr("a corporate deployment with Jenkins uses ci_auth 'oidc' (tokens from the OpenID Connect Provider "
               "plugin, without keys), or ci_auth 'store' with ci_auth_reason: why the cloud cannot read the "
               "Jenkins issuer.")
        )
    return None


def _store_rule_error(plan: DeployPlan) -> str | None:
    """The rules of a store release: stores, tracks as environments, a native file, a test track first."""
    if not plan.stores:
        return (
            tr("a store deployment with {platform} needs stores ({stores}): which stores the app goes to.")
            .format(platform=plan.platform, stores=", ".join(STORES))
        )
    if plan.iac != "native":
        return (
            tr("a store deployment uses iac 'native': the configuration is the {platform} file (eas.json or "
               "the Fastfile), without Terraform.").format(platform=plan.platform)
        )
    unknown = [env for env in plan.environments if env not in STORE_TRACKS]
    if unknown:
        return (
            tr("the environments of a store deployment are tracks ({tracks}); {unknown} is not one.")
            .format(tracks=", ".join(STORE_TRACKS), unknown=", ".join(unknown))
        )
    if plan.profile == "prototype" and "production" in plan.environments:
        return (
            tr("a prototype does not go to production in the stores: use the internal or beta track, or change "
               "the profile to 'mvp' or 'corporate'.")
        )
    if "production" in plan.environments and not {"internal", "beta"} & set(plan.environments):
        return tr("production in the stores needs a test track first: add internal or beta.")
    if plan.profile == "corporate" and plan.ci == "none":
        return tr("a corporate deployment needs a CI/CD pipeline (github-actions, gitlab-ci or jenkins).")
    return None


def deploy_plan_error(raw: object, templates_dir: Path) -> str | None:
    """RAPID1445 when a deploy spec's `deploy_plan` is missing or invalid, naming what is wrong; else None."""
    if raw is None or raw == {} or raw == "":
        return (
            f"{DEPLOY_PLAN_CODE} " + tr("A deploy spec requires deploy_plan: run `rapid deploy recommend --json`, "
                                        "agree on the profile, the platform, the CI and the environments with the "
                                        "person and add it: {shape}.").format(shape=tr(DEPLOY_PLAN_SHAPE))
        )
    if isinstance(raw, DeployPlan):
        plan = raw
    else:
        try:
            plan = DeployPlan.from_dict(raw)  # type: ignore[arg-type]
        except ValueError as exc:
            return f"{DEPLOY_PLAN_CODE} " + tr("deploy_plan is not valid: {exc}. Shape: {shape}.").format(
                exc=exc, shape=tr(DEPLOY_PLAN_SHAPE))
    platforms = deploy_platforms(templates_dir)
    if plan.platform not in platforms:
        return (
            f"{DEPLOY_PLAN_CODE} " + tr("deploy_plan.platform '{platform}' is not a Rapid OS platform. "
                                        "Available: {platforms}.").format(
                platform=plan.platform, platforms=", ".join(platforms))
        )
    rule = profile_rule_error(plan)
    if rule:
        return f"{DEPLOY_PLAN_CODE} deploy_plan ({plan.profile}): {rule}"
    return None
