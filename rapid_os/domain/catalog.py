"""Stack and topology catalog read from JSON sidecars (RAPID1401 on invalid data)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from rapid_os.domain.project import ProjectModel
from rapid_os.domain.stack_aliases import LEGACY_STACKS
from rapid_os.core.i18n import tr

CATALOG_SCHEMA_VERSION = 1
GENERIC_STACK_ID = "generic"
GENERIC_STACK_HEADER = "# TECH STACK: GENERIC"
GENERIC_STACK_RULE = "Follow the existing conventions of the repository."


class CatalogError(ValueError):
    """Invalid catalog sidecar (RAPID1401)."""

    code = "RAPID1401"


COMPONENTS = ("frontend", "backend", "mobile", "desktop", "baas", "docs")
# The order in which a project's components are listed and the one that stands for the project.
COMPONENT_ORDER = ("backend", "frontend", "mobile", "desktop", "baas", "docs")
# The qualitative factors every catalog stack of a component describes, each with its sources.
FACTOR_KEYS = (
    "performance",
    "memory_footprint",
    "cold_start",
    "concurrency_model",
    "typing",
    "productivity",
    "learning_curve",
    "maintainability",
    "ecosystem_maturity",
    "hiring_pool",
    "hosting_fit",
)
# What a BaaS provider describes besides the factors above: the data model, auth, realtime, the
# server-side functions, local development and the way out (self-hosting or lock-in).
BAAS_FACTOR_KEYS = (
    "data_model",
    "auth",
    "realtime",
    "server_functions",
    "local_development",
    "exit_strategy",
)
# What a mobile stack describes besides the factors above: the platforms it builds for, its access to native
# APIs, what building it needs (macOS for iOS...), over-the-air updates, the size of the app and its UI.
MOBILE_FACTOR_KEYS = (
    "platforms",
    "native_access",
    "build_requirements",
    "ota_updates",
    "app_size",
    "ui_fidelity",
)
DESKTOP_TARGETS = ("windows", "macos", "linux")
DESKTOP_FACTOR_KEYS = MOBILE_FACTOR_KEYS + ("architectures", "storage", "signing", "licensing")
HOSTING_FITS = ("serverless", "containers", "PaaS", "edge")
# An app is not hosted: it is distributed through the stores (`hosting_fit` of a mobile stack).
DISTRIBUTION_FITS = ("app-store", "google-play")
# Stacks whose tests and builds need macOS with Xcode (RAPID1451 on any other system).
MACOS_ONLY_STACKS = frozenset({"ios-swift"})
MACOS_CODE = "RAPID1451"


def macos_note(stack_ids, platform: str) -> str | None:
    """The warning for a project with an iOS stack on a system that is not macOS (`platform` is `sys.platform`)."""
    needs = sorted(set(stack_ids) & MACOS_ONLY_STACKS)
    if not needs or platform == "darwin":
        return None
    return (
        tr((
            "{MACOS_CODE} {needs_list} needs macOS with Xcode: its tests (swift test) and its build do not run here. "
            "Write the code here and run the tests on a Mac or on a macOS CI runner."
        )).format(MACOS_CODE=MACOS_CODE, needs_list=', '.join(needs))
    )
# Where a data access option runs (`data_access.options[].runtimes`).
RUNTIMES = (
    "node", "bun", "deno", "workers", "python", "python-workers", "jvm", "dotnet", "go", "rust", "php", "ruby",
)
DATA_ACCESS_KINDS = ("orm", "query-builder", "driver", "odm")
DATA_ACCESS_MODELS = ("relational", "document")
# The data model of each database engine of the catalog.
ENGINE_DATA_MODEL = {"postgresql": "relational", "mysql": "relational", "mariadb": "relational", "mongodb": "document"}
# An argv token of a migration command: plain text or a `<placeholder>`, nothing a shell would interpret.
_ARGV_TOKEN = re.compile(r"^(?:[A-Za-z0-9_@%+=:,./-]+|<[a-z][a-z0-9-]*>)$")


@dataclass(frozen=True)
class DataAccessMigrations:
    tool: str
    # None: the tool has no command that writes a migration (they are written by hand).
    generate: tuple[str, ...] | None
    apply: tuple[str, ...]

    def to_dict(self) -> dict:
        return {
            "tool": self.tool,
            "generate": None if self.generate is None else list(self.generate),
            "apply": list(self.apply),
        }


@dataclass(frozen=True)
class DataAccessOption:
    """One way a stack reaches its database: an ORM, a query builder, a driver or an ODM."""

    id: str
    name: str
    kind: str
    models: tuple[str, ...]
    engines: tuple[str, ...]
    runtimes: tuple[str, ...]
    migrations: DataAccessMigrations | None
    schema_validation: str | None
    notes: str
    sources: tuple[str, ...]
    # engine -> {"driver", "url"} when this option needs another client than the stack's (sync SQLAlchemy).
    drivers: dict[str, dict[str, str]] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "kind": self.kind,
            "models": list(self.models),
            "engines": list(self.engines),
            "runtimes": list(self.runtimes),
            "migrations": None if self.migrations is None else self.migrations.to_dict(),
            "schema_validation": tr(self.schema_validation) if self.schema_validation else None,
            "notes": tr(self.notes),
            "sources": list(self.sources),
        }


@dataclass(frozen=True)
class DataAccess:
    default: dict[str, str]
    options: tuple[DataAccessOption, ...]

    def option(self, option_id: str) -> DataAccessOption | None:
        return next((o for o in self.options if o.id == option_id), None)

    def for_engine(self, engine: str) -> tuple[DataAccessOption, ...]:
        return tuple(o for o in self.options if engine in o.engines)


@dataclass(frozen=True)
class StackEntry:
    id: str
    summary: str
    language: str
    fits: tuple[str, ...]
    avoid_if: tuple[str, ...]
    compatible_topologies: tuple[str, ...]
    default_topology: str
    # `<role>:<engine>` the stack proposes as a minimum (a suggestion, never a decision).
    suggested_services: tuple[str, ...] = ()
    # Roles of infrastructure services the stack can use; None means all of them.
    service_roles: tuple[str, ...] | None = None
    # The component the stack is listed under (None: a flat sidecar such as `generic`) and the
    # components it fills when it is chosen without `--component`.
    component: str | None = None
    covers: tuple[str, ...] = ()
    factors: dict[str, str] = field(default_factory=dict)
    factor_sources: dict[str, tuple[str, ...]] = field(default_factory=dict)
    default_test_command: tuple[str, ...] = ()
    # The test command by place: at the project root, and when the component lives in `<root>/`
    # (`{root}` is the folder). Empty: `default_test_command` serves for the root.
    test_command_root: tuple[str, ...] = ()
    test_command_subdir: tuple[str, ...] = ()
    # True when the command must run inside the component's folder (`flutter test`, `./gradlew`): the folder
    # becomes its working directory instead of an argument (`test_commands: {"cwd": "{root}"}`).
    test_command_in_folder: bool = False
    # What the stack generates or installs and the repository should not track (`node_modules/`, `.next/`...).
    gitignore: tuple[str, ...] = ()
    native_test: tuple[str, tuple[str, ...]] | None = None
    package_manager: str = ""
    # engine -> {"driver": ..., "url": ...}; None means every engine of the catalog.
    supported_services: dict[str, dict[str, str]] | None = None
    # Id of the idiomatic architecture profile (`rapid_os.domain.architecture.PROFILES`).
    architecture: str = ""
    # Directory of the Markdown template below `templates/stacks`.
    template: str = ""
    # How the stack reaches its database (the ORM...), chosen in the onboarding. None: not declared.
    data_access: DataAccess | None = None
    # engine -> what to use instead, for an engine the stack rejects.
    service_alternatives: dict[str, str] = field(default_factory=dict)
    # When the version claims of the stack's Markdown were last checked against their official sources
    # (YYYY-MM-DD). The onboarding shows it beside the stack, so the person knows how old the catalog is.
    checked: str = ""
    # The version claims of the stack's Markdown (its Runtime, Framework, Testing... lines): what the agent
    # checks online before the person decides.
    claims: tuple[str, ...] = ()

    def test_command(self, root: str = "") -> list[str]:
        """The test command for this stack, run from the project root: `root` is the component's folder.

        A stack that runs inside its folder (`test_command_in_folder`) keeps its command: `test_dir` gives the
        folder to run it in."""
        if root and self.test_command_subdir:
            return [token.replace("{root}", root) for token in self.test_command_subdir]
        return list(self.test_command_root or self.default_test_command)

    def test_dir(self, root: str = "") -> str:
        """The working directory of the test command, relative to the project root (`""`: the root)."""
        return root if root and self.test_command_in_folder else ""

    @property
    def monolith(self) -> bool:
        """A backend framework that also covers the frontend (Rails, Django, Laravel...)."""
        return self.component is not None and len(set(self.covers)) > 1 and self.component != "frontend"


SERVICE_ROLES = ("database", "cache", "queue", "stream", "search", "object-storage")
SERVICE_LANGUAGES = ("python", "typescript")


@dataclass(frozen=True)
class ServiceEntry:
    """An infrastructure engine Rapid OS can run locally in a container (`templates/services`)."""

    id: str
    role: str
    image: str
    ports: tuple[int, ...]
    env: dict[str, str]
    fixed_env: dict[str, str]
    healthcheck: dict
    volume: dict[str, str] | None
    connection_env: str
    drivers: dict[str, dict[str, str]]
    sources: tuple[str, ...]
    hostname: str | None = None
    migrations: dict[str, str] | None = None
    # The image is a long-term-support line (MySQL 9.7): `tech-stack.md` says so.
    lts: bool = False

    @property
    def version(self) -> str:
        return self.image.rsplit(":", 1)[-1]


@dataclass(frozen=True)
class TopologyEntry:
    id: str
    summary: str
    fits: tuple[str, ...]
    avoid_if: tuple[str, ...]
    # The components the topology needs a stack for, in the order they are asked.
    components: tuple[str, ...] = ()


DOC_SITE_TOPOLOGY = "doc-site"


@dataclass(frozen=True)
class Catalog:
    stacks: dict[str, StackEntry]
    topologies: dict[str, TopologyEntry]
    # Markdown templates without a sidecar (RAPID1412): still usable, compatible with every
    # topology except doc-site.
    sidecarless_stacks: tuple[str, ...] = ()
    sidecarless_topologies: tuple[str, ...] = ()
    services: dict[str, ServiceEntry] = field(default_factory=dict)

    def engines_for_role(self, role: str) -> tuple[str, ...]:
        return tuple(sorted(s.id for s in self.services.values() if s.role == role))

    @property
    def topology_ids(self) -> tuple[str, ...]:
        return tuple(sorted(set(self.topologies) | set(self.sidecarless_topologies)))

    def entry(self, stack_id: str) -> StackEntry | None:
        """The catalog entry of a stack id; a legacy id (`python-api`...) resolves to the stack it maps to."""
        entry = self.stacks.get(stack_id)
        if entry is not None:
            return entry
        legacy = LEGACY_STACKS.get(stack_id)
        if legacy is not None:
            return self.stacks.get(legacy.primary_id())
        return None

    def components_of(self, topology_id: str | None) -> tuple[str, ...]:
        """The components a topology needs a stack for (empty when the topology is unknown)."""
        entry = self.topologies.get(topology_id or "")
        if entry is not None:
            return entry.components
        return DEFAULT_TOPOLOGY_COMPONENTS.get(topology_id or "", ())

    def options_for(self, component: str) -> tuple[StackEntry, ...]:
        """Stacks that can fill a component: the ones listed under it and the monolithic ones that cover it."""
        return tuple(
            entry
            for entry in self.stacks.values()
            if entry.component == component or component in entry.covers
        )

    def compatible_topologies(self, stack_id: str) -> tuple[str, ...] | None:
        """Compatible topologies for a known stack, None when the stack is not in the catalog."""
        legacy = LEGACY_STACKS.get(stack_id)
        if legacy is not None and legacy.topologies:
            return tuple(t for t in legacy.topologies if t in self.topology_ids)
        entry = self.entry(stack_id)
        if entry is not None:
            return entry.compatible_topologies
        if stack_id in self.sidecarless_stacks:
            return tuple(t for t in self.topology_ids if t != DOC_SITE_TOPOLOGY)
        return None

    def is_compatible(self, stack_id: str, topology_id: str) -> bool | None:
        """True/False for known stacks, None when the stack is not in the catalog."""
        compatible = self.compatible_topologies(stack_id)
        if compatible is None:
            return None
        return topology_id in compatible

    def default_topology_for_stack(
        self, stack_name: str, suggested_topology: str | None, topologies
    ) -> str | None:
        """Topology for `rapid init --yes` when nothing was asked: coherent with the stack.

        A stack that only fits doc-site gets it; any other stack never defaults to doc-site.
        A scanner suggestion is kept only when it does not contradict the chosen stack.
        """
        compatible = self.compatible_topologies(stack_name)
        if compatible == (DOC_SITE_TOPOLOGY,):
            return DOC_SITE_TOPOLOGY if DOC_SITE_TOPOLOGY in topologies else None
        if (
            suggested_topology in topologies
            and suggested_topology != DOC_SITE_TOPOLOGY
            and self.is_compatible(stack_name, suggested_topology) is not False
        ):
            return suggested_topology
        entry = self.entry(stack_name)
        if entry is not None and entry.default_topology in topologies:
            return entry.default_topology
        for name in topologies:
            if name != DOC_SITE_TOPOLOGY:
                return name
        return None


def _fail(path: Path, message: str) -> CatalogError:
    return CatalogError(f"RAPID1401 Invalid catalog sidecar '{path.name}': {message}")


def _read_sidecar(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise _fail(path, f"cannot be read as JSON ({exc}).") from exc
    if not isinstance(data, dict):
        raise _fail(path, "must contain a JSON object.")
    version = data.get("schema_version")
    if isinstance(version, bool) or version != CATALOG_SCHEMA_VERSION:
        raise _fail(path, f"schema_version must be {CATALOG_SCHEMA_VERSION}.")
    if data.get("id") != path.stem:
        raise _fail(path, f"id '{data.get('id')}' does not match the file name '{path.stem}'.")
    return data


def _text(path: Path, data: dict, field: str) -> str:
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        raise _fail(path, f"missing or empty field '{field}'.")
    return value


def _text_list(path: Path, data: dict, field: str, *, non_empty: bool = False) -> tuple[str, ...]:
    value = data.get(field)
    if not isinstance(value, list) or not all(
        isinstance(item, str) and item.strip() for item in value
    ):
        raise _fail(path, f"field '{field}' must be a list of non-empty strings.")
    if non_empty and not value:
        raise _fail(path, f"field '{field}' must not be empty.")
    return tuple(value)


DEFAULT_TOPOLOGY_COMPONENTS = {
    "backend-only": ("backend",),
    "front-end-only": ("frontend",),
    "fullstack-separated": ("frontend", "backend"),
    "fullstack-baas": ("frontend", "baas"),
    "doc-site": ("docs",),
}


def _load_topology(path: Path) -> TopologyEntry:
    data = _read_sidecar(path)
    if "components" in data:
        components = _text_list(path, data, "components", non_empty=True)
    else:
        components = DEFAULT_TOPOLOGY_COMPONENTS.get(data["id"])
        if components is None:
            raise _fail(path, "missing field 'components'.")
    unknown = [item for item in components if item not in COMPONENTS]
    if unknown:
        raise _fail(path, f"components references unknown component: {', '.join(unknown)}.")
    return TopologyEntry(
        id=data["id"],
        summary=_text(path, data, "summary"),
        fits=_text_list(path, data, "fits"),
        avoid_if=_text_list(path, data, "avoid_if"),
        components=tuple(components),
    )


def _check_services_fields(path: Path, data: dict) -> tuple[tuple[str, ...], tuple[str, ...] | None]:
    suggested = _text_list(path, data, "suggested_services") if "suggested_services" in data else ()
    for item in suggested:
        role, _, engine = item.partition(":")
        if role not in SERVICE_ROLES or not engine:
            raise _fail(path, f"suggested_services entry '{item}' must be '<role>:<engine>' with a known role.")
    service_roles = None
    if "service_roles" in data:
        service_roles = _text_list(path, data, "service_roles")
        unknown_roles = [r for r in service_roles if r not in SERVICE_ROLES]
        if unknown_roles:
            raise _fail(path, f"service_roles references unknown role: {', '.join(unknown_roles)}.")
    return suggested, service_roles


def _load_stack(path: Path, topologies: dict[str, TopologyEntry], known_topologies: set[str]) -> StackEntry:
    """A flat sidecar (`generic`, `docs-modern`) lists its topologies; one under a component
    directory is compatible with the topologies that include its component."""
    data = _read_sidecar(path)
    suggested, service_roles = _check_services_fields(path, data)
    if path.parent.name in COMPONENTS:
        return _load_component_stack(path, data, topologies, suggested, service_roles)
    compatible = _text_list(path, data, "compatible_topologies", non_empty=True)
    default = _text(path, data, "default_topology")
    unknown = [item for item in compatible if item not in known_topologies]
    if unknown:
        raise _fail(path, f"compatible_topologies references unknown topology: {', '.join(unknown)}.")
    if default not in compatible:
        raise _fail(path, f"default_topology '{default}' is not listed in compatible_topologies.")
    covers = _text_list(path, data, "covers") if "covers" in data else ()
    return StackEntry(
        id=data["id"],
        summary=_text(path, data, "summary"),
        language=_text(path, data, "language"),
        fits=_text_list(path, data, "fits"),
        avoid_if=_text_list(path, data, "avoid_if"),
        compatible_topologies=compatible,
        default_topology=default,
        suggested_services=suggested,
        service_roles=service_roles,
        covers=tuple(covers),
        template=data["id"],
        checked=_checked(path, data, required=False),
        claims=stack_claims(path.with_suffix(".md")),
    )


# The lines of a stack's Markdown that state versions: what the agent checks in the official sources.
CLAIM_LABELS = ("Runtime", "Language", "Framework", "Testing", "Backend as a service")
_CLAIM_LINE = re.compile(r"^- \*\*(" + "|".join(re.escape(label) for label in CLAIM_LABELS) + r"):\*\* (.+)$")


def stack_claims(markdown: Path) -> tuple[str, ...]:
    """`Label: text` of the version lines of a stack's Markdown; empty without the file."""
    try:
        text = markdown.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ()
    claims = []
    for line in text.splitlines():
        match = _CLAIM_LINE.match(line.strip())
        if match:
            # `{python_version}` is filled per project when tech-stack.md is written.
            claims.append(f"{match.group(1)}: {match.group(2)}".replace("{python_version}", "(the project's)"))
    return tuple(claims)


def checked_date(value: object, *, today: "date | None" = None) -> str | None:
    """The `YYYY-MM-DD` text of a real date that is not in the future, or None."""
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return None
    try:
        day = date.fromisoformat(value)
    except ValueError:
        return None
    return value if day <= (today or date.today()) else None


def _checked(path: Path, data: dict, *, required: bool) -> str:
    if "checked" not in data and not required:
        return ""
    value = checked_date(data.get("checked"))
    if value is None:
        raise _fail(path, "field 'checked' must be the date (YYYY-MM-DD, not in the future) when the stack's version "
                          "claims were checked against their official sources.")
    return value


def _url_list(path: Path, value: object, label: str) -> tuple[str, ...]:
    if (
        not isinstance(value, list)
        or not value
        or not all(isinstance(item, str) and item.startswith("https://") for item in value)
    ):
        raise _fail(path, f"{label} must be a non-empty list of https URLs.")
    return tuple(value)


def _argv(path: Path, value: object, label: str) -> tuple[str, ...]:
    if (
        not isinstance(value, list)
        or not value
        or not all(isinstance(token, str) and _ARGV_TOKEN.match(token) for token in value)
    ):
        raise _fail(path, f"{label} must be a non-empty argv without shell metacharacters.")
    return tuple(value)


def _optional_text(path: Path, data: dict, name: str) -> str | None:
    value = data.get(name)
    if value is not None and (not isinstance(value, str) or not value.strip()):
        raise _fail(path, f"data_access field '{name}' must be null or a non-empty text.")
    return value


def _load_data_access_option(path: Path, raw: object, supported: dict) -> DataAccessOption:
    if not isinstance(raw, dict):
        raise _fail(path, "each data_access option must be an object.")
    option_id = _text(path, raw, "id")
    label = f"data_access option '{option_id}'"
    kind = _text(path, raw, "kind")
    if kind not in DATA_ACCESS_KINDS:
        raise _fail(path, f"{label}: kind must be one of {', '.join(DATA_ACCESS_KINDS)}.")
    models = _text_list(path, raw, "models", non_empty=True)
    if any(model not in DATA_ACCESS_MODELS for model in models):
        raise _fail(path, f"{label}: models must be of {', '.join(DATA_ACCESS_MODELS)}.")
    engines = _text_list(path, raw, "engines", non_empty=True)
    outside = [engine for engine in engines if engine not in supported]
    if outside:
        raise _fail(path, f"{label}: engines outside the stack's supported_services: {', '.join(outside)}.")
    for engine in engines:
        if ENGINE_DATA_MODEL.get(engine) not in models:
            raise _fail(path, f"{label}: engine '{engine}' does not fit the models {', '.join(models)}.")
    runtimes = _text_list(path, raw, "runtimes", non_empty=True)
    unknown = [runtime for runtime in runtimes if runtime not in RUNTIMES]
    if unknown:
        raise _fail(path, f"{label}: unknown runtime: {', '.join(unknown)}.")
    raw_migrations = raw.get("migrations")
    migrations = None
    if raw_migrations is not None:
        if not isinstance(raw_migrations, dict):
            raise _fail(path, f"{label}: migrations must be null or {{tool, generate, apply}}.")
        generate = raw_migrations.get("generate")
        migrations = DataAccessMigrations(
            _text(path, raw_migrations, "tool"),
            None if generate is None else _argv(path, generate, f"{label}: migrations.generate"),
            _argv(path, raw_migrations.get("apply"), f"{label}: migrations.apply"),
        )
    schema_validation = _optional_text(path, raw, "schema_validation")
    if "document" in models and schema_validation is None:
        raise _fail(path, f"{label}: a document option must say how the shape is validated (schema_validation).")
    drivers = raw.get("drivers", {})
    if not isinstance(drivers, dict) or not all(
        engine in engines and isinstance(item, dict) and item.get("driver") and item.get("url")
        for engine, item in drivers.items()
    ):
        raise _fail(path, f"{label}: drivers must map its engines to {{driver, url}}.")
    return DataAccessOption(
        id=option_id,
        name=_text(path, raw, "name"),
        kind=kind,
        models=models,
        engines=engines,
        runtimes=runtimes,
        migrations=migrations,
        schema_validation=schema_validation,
        notes=_text(path, raw, "notes"),
        sources=_url_list(path, raw.get("sources"), f"{label}: sources"),
        drivers={engine: dict(item) for engine, item in drivers.items()},
    )


def _load_data_access(path: Path, data: dict, supported: dict) -> DataAccess | None:
    raw = data.get("data_access")
    if raw is None:
        return None
    if not isinstance(raw, dict) or not isinstance(raw.get("options"), list) or not raw["options"]:
        raise _fail(path, "field 'data_access' must have a non-empty list of options.")
    options = tuple(_load_data_access_option(path, item, supported) for item in raw["options"])
    ids = [option.id for option in options]
    if len(set(ids)) != len(ids):
        raise _fail(path, "data_access has two options with the same id.")
    default = raw.get("default")
    if not isinstance(default, dict) or not default or not all(isinstance(v, str) for v in default.values()):
        raise _fail(path, "data_access.default must map each model to an option id.")
    access = DataAccess(dict(default), options)
    for model, option_id in default.items():
        if model not in DATA_ACCESS_MODELS:
            raise _fail(path, f"data_access.default: unknown model '{model}'.")
        option = access.option(option_id)
        if option is None:
            raise _fail(path, f"data_access.default.{model}: '{option_id}' is not among the options.")
        if model not in option.models:
            raise _fail(path, f"data_access.default.{model}: '{option_id}' is not a {model} option.")
    for model in DATA_ACCESS_MODELS:
        if model not in default and any(model in option.models for option in options):
            raise _fail(path, f"data_access.default must name the {model} option.")
    return access


def _load_component_stack(
    path: Path,
    data: dict,
    topologies: dict[str, TopologyEntry],
    suggested: tuple[str, ...],
    service_roles: tuple[str, ...] | None,
) -> StackEntry:
    component = _text(path, data, "component")
    if component != path.parent.name:
        raise _fail(path, f"component '{component}' does not match its directory '{path.parent.name}'.")
    covers = _text_list(path, data, "covers", non_empty=True)
    unknown = [item for item in covers if item not in COMPONENTS]
    if unknown or component not in covers:
        raise _fail(path, "covers must list known components and include the stack's own component.")
    raw_factors = data.get("factors")
    extra_keys = {"baas": BAAS_FACTOR_KEYS, "mobile": MOBILE_FACTOR_KEYS, "desktop": DESKTOP_FACTOR_KEYS}.get(component, ())
    factor_keys = (*FACTOR_KEYS, *extra_keys)
    if not isinstance(raw_factors, dict) or set(raw_factors) != set(factor_keys):
        raise _fail(path, f"field 'factors' must have exactly: {', '.join(factor_keys)}.")
    factors: dict[str, str] = {}
    for key in factor_keys:
        value = raw_factors[key]
        if not isinstance(value, str) or not value.strip():
            raise _fail(path, f"factor '{key}' must be a non-empty text.")
        factors[key] = value
    hosting = [token.strip() for token in factors["hosting_fit"].split(",")]
    fits = {"mobile": DISTRIBUTION_FITS, "desktop": DESKTOP_TARGETS}.get(component, HOSTING_FITS)
    if not all(token in fits for token in hosting):
        raise _fail(path, f"factor 'hosting_fit' must list values of: {', '.join(fits)}.")
    raw_sources = data.get("sources")
    if not isinstance(raw_sources, dict) or set(raw_sources) != set(factor_keys):
        raise _fail(path, "field 'sources' must give the sources of every factor.")
    sources = {key: _url_list(path, raw_sources[key], f"sources.{key}") for key in factor_keys}
    # A BaaS provider adds nothing to the project's test command: gate.tests passes without Docker or Java.
    # The tests of its rules run in CI and as a person action (`rapid_os.domain.baas`).
    if component == "baas":
        if "default_test_command" in data:
            raise _fail(path, "a BaaS provider has no default_test_command: its rules tests are not gate.tests.")
        command: tuple[str, ...] = ()
    else:
        command = _text_list(path, data, "default_test_command", non_empty=True)
    gitignore = _text_list(path, data, "gitignore") if "gitignore" in data else ()
    test_commands = data.get("test_commands")
    command_root: tuple[str, ...] = ()
    command_subdir: tuple[str, ...] = ()
    in_folder = False
    if isinstance(test_commands, dict) and set(test_commands) == {"cwd"}:
        # The command runs in the component's folder, unchanged: nothing to rewrite with {root}.
        if test_commands["cwd"] != "{root}":
            raise _fail(path, 'test_commands.cwd must be "{root}" (the component folder).')
        in_folder = True
    elif test_commands is not None:
        if not isinstance(test_commands, dict) or set(test_commands) != {"root", "subdir"}:
            raise _fail(path, "field 'test_commands' must have exactly: root, subdir (or only cwd).")
        command_root = _text_list(path, test_commands, "root", non_empty=True)
        command_subdir = _text_list(path, test_commands, "subdir", non_empty=True)
        if not any("{root}" in token for token in command_subdir):
            raise _fail(path, "test_commands.subdir must name the component folder with {root}.")
    native_test = None
    if "native_test" in data:
        native = data["native_test"]
        if not isinstance(native, dict) or native.get("dir") != "src-tauri" or component != "desktop":
            raise _fail(path, "Invalid desktop native_test.")
        native_test = (native["dir"], _text_list(path, native, "command", non_empty=True))
    supported = data.get("supported_services")
    if not isinstance(supported, dict) or not all(
        isinstance(engine, str)
        and isinstance(item, dict)
        and isinstance(item.get("driver"), str)
        and item["driver"]
        and isinstance(item.get("url"), str)
        and item["url"]
        for engine, item in supported.items()
    ):
        raise _fail(path, "field 'supported_services' must map each engine to {driver, url}.")
    alternatives = _str_map(path, data, "service_alternatives", required=False)
    overlap = [engine for engine in alternatives if engine in supported]
    if overlap:
        raise _fail(path, f"service_alternatives names an engine the stack supports: {', '.join(overlap)}.")
    compatible = tuple(
        topology_id
        for topology_id, topology in sorted(topologies.items())
        if component in topology.components
    )
    if not compatible:
        raise _fail(path, "no topology includes the stack's component.")
    default = data.get("default_topology") or (
        "fullstack-separated" if component == "backend" or len(covers) > 1 else "front-end-only"
    )
    if default not in compatible:
        default = compatible[0]
    return StackEntry(
        id=data["id"],
        summary=_text(path, data, "summary"),
        language=_text(path, data, "language"),
        fits=_text_list(path, data, "fits", non_empty=True),
        avoid_if=_text_list(path, data, "avoid_if", non_empty=True),
        compatible_topologies=compatible,
        default_topology=default,
        suggested_services=suggested,
        service_roles=service_roles,
        component=component,
        covers=tuple(covers),
        factors=factors,
        factor_sources=sources,
        default_test_command=tuple(command),
        native_test=native_test,
        test_command_root=tuple(command_root),
        test_command_subdir=tuple(command_subdir),
        test_command_in_folder=in_folder,
        gitignore=tuple(gitignore),
        package_manager=_text(path, data, "package_manager"),
        supported_services={engine: dict(item) for engine, item in supported.items()},
        architecture=_text(path, data, "architecture"),
        template=f"{component}/{data['id']}",
        data_access=_load_data_access(path, data, supported),
        service_alternatives=alternatives,
        checked=_checked(path, data, required=True),
        claims=stack_claims(path.with_suffix(".md")),
    )


def _str_map(path: Path, data: dict, field_name: str, *, required: bool = True) -> dict[str, str]:
    value = data.get(field_name, {} if not required else None)
    if not isinstance(value, dict) or not all(
        isinstance(k, str) and k and isinstance(v, str) for k, v in value.items()
    ):
        raise _fail(path, f"field '{field_name}' must be an object of strings.")
    return dict(value)


def _load_service(path: Path) -> ServiceEntry:
    data = _read_sidecar(path)
    role = _text(path, data, "role")
    if role not in SERVICE_ROLES:
        raise _fail(path, f"role '{role}' must be one of {', '.join(SERVICE_ROLES)}.")
    image = _text(path, data, "image")
    name, _, tag = image.rpartition(":")
    if not name or not tag or tag == "latest" or "/" in tag:
        raise _fail(path, f"image '{image}' must pin a version (name:tag, not latest).")
    ports = data.get("ports")
    if (
        not isinstance(ports, list)
        or not ports
        or not all(isinstance(p, int) and not isinstance(p, bool) and 0 < p < 65536 for p in ports)
    ):
        raise _fail(path, "field 'ports' must be a non-empty list of TCP ports.")
    env = _str_map(path, data, "env")
    fixed_env = _str_map(path, data, "fixed_env", required=False)
    health = data.get("healthcheck")
    if not isinstance(health, dict):
        raise _fail(path, "field 'healthcheck' must be an object.")
    test = health.get("test")
    if not isinstance(test, list) or len(test) < 2 or not all(isinstance(t, str) and t for t in test):
        raise _fail(path, "healthcheck 'test' must be a Compose test list such as [\"CMD\", ...].")
    if test[0] not in ("CMD", "CMD-SHELL"):
        raise _fail(path, "healthcheck 'test' must start with CMD or CMD-SHELL.")
    for key in ("interval", "timeout"):
        if not isinstance(health.get(key), str) or not health[key]:
            raise _fail(path, f"healthcheck '{key}' must be a duration such as '10s'.")
    retries = health.get("retries")
    if isinstance(retries, bool) or not isinstance(retries, int) or retries <= 0:
        raise _fail(path, "healthcheck 'retries' must be a positive integer.")
    if "start_period" in health and (not isinstance(health["start_period"], str) or not health["start_period"]):
        raise _fail(path, "healthcheck 'start_period' must be a duration such as '30s'.")
    lts = data.get("lts", False)
    if not isinstance(lts, bool):
        raise _fail(path, "field 'lts' must be a boolean.")
    volume = data.get("volume")
    if volume is not None:
        if (
            not isinstance(volume, dict)
            or not isinstance(volume.get("name"), str)
            or not volume["name"]
            or not isinstance(volume.get("path"), str)
            or not volume["path"].startswith("/")
        ):
            raise _fail(path, "field 'volume' must be null or {name, path} with an absolute path.")
        volume = {"name": volume["name"], "path": volume["path"]}
    drivers = data.get("drivers")
    if not isinstance(drivers, dict) or set(drivers) != set(SERVICE_LANGUAGES):
        raise _fail(path, f"field 'drivers' must have exactly: {', '.join(SERVICE_LANGUAGES)}.")
    clean_drivers: dict[str, dict[str, str]] = {}
    for language, driver in drivers.items():
        if (
            not isinstance(driver, dict)
            or not isinstance(driver.get("package"), str)
            or not driver["package"]
            or not isinstance(driver.get("url"), str)
            or not driver["url"]
            or not all(isinstance(v, str) for v in driver.values())
        ):
            raise _fail(path, f"drivers.{language} must be an object of strings with 'package' and 'url'.")
        clean_drivers[language] = dict(driver)
    sources = _text_list(path, data, "sources", non_empty=True)
    if not all(s.startswith("https://") for s in sources):
        raise _fail(path, "every entry of 'sources' must be an https URL.")
    migrations = data.get("migrations")
    if migrations is not None:
        migrations = _str_map(path, data, "migrations")
    hostname = data.get("hostname")
    if hostname is not None and (not isinstance(hostname, str) or not hostname):
        raise _fail(path, "field 'hostname' must be a non-empty string.")
    return ServiceEntry(
        id=data["id"],
        role=role,
        image=image,
        ports=tuple(ports),
        env=env,
        fixed_env=fixed_env,
        healthcheck=dict(health),
        volume=volume,
        connection_env=_text(path, data, "connection_env"),
        drivers=clean_drivers,
        sources=sources,
        hostname=hostname,
        migrations=migrations,
        lts=lts,
    )


def load_services(templates_dir: Path) -> dict[str, ServiceEntry]:
    """`templates/services/<engine>.json`; a templates folder without it has no services."""
    directory = Path(templates_dir) / "services"
    services = {}
    if directory.is_dir():
        for path in sorted(directory.glob("*.json")):
            entry = _load_service(path)
            services[entry.id] = entry
    return services


def _sidecarless(directory: Path) -> tuple[str, ...]:
    """Ids of Markdown templates that have no .json sidecar next to them."""
    return tuple(
        markdown.stem
        for markdown in sorted(directory.glob("*.md"))
        if not markdown.with_suffix(".json").exists()
    )


def load_catalog(templates_dir: Path) -> Catalog:
    templates_dir = Path(templates_dir)
    topology_dir = templates_dir / "topologies"
    stack_dir = templates_dir / "stacks"
    sidecarless_topologies = _sidecarless(topology_dir)
    sidecarless_stacks = _sidecarless(stack_dir)

    topologies = {}
    for path in sorted(topology_dir.glob("*.json")):
        entry = _load_topology(path)
        topologies[entry.id] = entry
    known_topologies = set(topologies) | set(sidecarless_topologies)
    stacks = {}
    for path in [*sorted(stack_dir.glob("*.json")), *sorted(stack_dir.glob("*/*.json"))]:
        entry = _load_stack(path, topologies, known_topologies)
        if entry.id in stacks:
            raise _fail(path, f"the stack id '{entry.id}' is defined twice.")
        stacks[entry.id] = entry
    services = load_services(templates_dir)
    for entry in stacks.values():
        unknown = [engine for engine in (entry.supported_services or {}) if engine not in services]
        if services and unknown:
            raise CatalogError(
                f"RAPID1401 Invalid catalog sidecar '{entry.id}.json': supported_services names an engine "
                f"that is not in the catalog: {', '.join(unknown)}."
            )
        for option in entry.data_access.options if entry.data_access else ():
            bad = [e for e in option.engines if e not in services or services[e].role != "database"]
            if services and bad:
                raise CatalogError(
                    f"RAPID1401 Invalid catalog sidecar '{entry.id}.json': data_access option '{option.id}' names "
                    f"an engine that is not a database of the catalog: {', '.join(bad)}."
                )
    return Catalog(
        stacks=stacks,
        topologies=topologies,
        sidecarless_stacks=sidecarless_stacks,
        sidecarless_topologies=sidecarless_topologies,
        services=services,
    )


_LANGUAGE_NAMES = {
    "python": "Python",
    "typescript": "TypeScript",
    "javascript": "JavaScript",
    "go": "Go",
    "rust": "Rust",
    "java": "Java",
    "csharp": "C#",
    "php": "PHP",
    "ruby": "Ruby",
}


def _display(category: str, value: str) -> str:
    if category == "language":
        return _LANGUAGE_NAMES.get(value.lower(), value)
    return value


def _detected(model: ProjectModel, category: str) -> str:
    seen: list[str] = []
    for value in model.values(category):
        shown = _display(category, value)
        if shown not in seen:
            seen.append(shown)
    return ", ".join(seen) if seen else "not detected"


def is_generic_stack(content: str) -> bool:
    """True when the text carries the exact header written by build_generic_stack."""
    return any(line.strip() == GENERIC_STACK_HEADER for line in content.splitlines())


NOT_SCANNED = "not scanned (--no-scan)"


def build_generic_stack(model: ProjectModel, *, scanned: bool = True) -> str:
    """Render a tech-stack.md from what the scanner detected (pure).

    With `scanned=False` nothing was searched, so facts read "not scanned" instead of
    claiming "not detected".
    """

    def value(category: str) -> str:
        return _detected(model, category) if scanned else NOT_SCANNED

    lines = [
        GENERIC_STACK_HEADER,
        f"- **Language:** {value('language')}.",
        f"- **Package manager:** {value('package_manager')}.",
        f"- **Framework:** {value('framework')}.",
        f"- **Testing:** {value('testing')}.",
        f"- **Convention:** {GENERIC_STACK_RULE}",
        "- **Version Control:** Git.",
    ]
    return "\n".join(lines) + "\n"


CUSTOM_STACK_ID = "custom"
CUSTOM_STACK_SECTIONS = ("Runtime", "Framework", "Testing")


def missing_custom_stack_sections(text: str) -> tuple[str, ...]:
    """Sections a harness-written tech-stack.md must carry (RAPID1409 when any is missing).

    A section is a heading (`## Runtime`) or a labelled line (`- **Runtime:** ...`, `Runtime: ...`).
    """
    missing = []
    for section in CUSTOM_STACK_SECTIONS:
        label = re.escape(section)
        pattern = re.compile(
            rf"^[ \t]*(?:#{{1,6}}[ \t]+(?:\*\*|__)?{label}\b"
            rf"|(?:[-*+][ \t]+)?(?:\*\*|__)?{label}[ \t]*(?:\*\*|__)?[ \t]*:)",
            re.IGNORECASE | re.MULTILINE,
        )
        if not pattern.search(text):
            missing.append(section)
    return tuple(missing)


SETUP_DOC_IDS = ("brief", "business", "data-model", "architecture", "deployment")
_CONTEXT_PRIORITIES = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}


@dataclass(frozen=True)
class SetupQuestion:
    id: str
    text: str
    required: bool = True
    options: tuple[str, ...] = ()
    # Asked only when this condition holds (like a conditional section); None is always.
    when: str | None = None


@dataclass(frozen=True)
class RequiredSection:
    """A section the drafted doc must contain; any of `titles` (aliases) satisfies it."""

    id: str
    titles: tuple[str, ...]


@dataclass(frozen=True)
class ConditionalSection:
    """A section required only while `when` holds (e.g. `service:database`)."""

    id: str
    titles: tuple[str, ...]
    when: str


CONDITION_PREFIXES = ("service:", "stack:", "model:")


@dataclass(frozen=True)
class SetupDocBank:
    id: str
    file: str
    title: str
    questions: tuple[SetupQuestion, ...]
    required_sections: tuple[RequiredSection, ...]
    max_chars: int
    context_priority: str
    conditional_sections: tuple[ConditionalSection, ...] = ()


def _questions(path: Path, data: dict) -> tuple[SetupQuestion, ...]:
    raw = data.get("questions")
    if not isinstance(raw, list) or not raw:
        raise _fail(path, "field 'questions' must be a non-empty list.")
    questions = []
    for item in raw:
        if not isinstance(item, dict):
            raise _fail(path, "each question must be an object.")
        required = item.get("required", True)
        if not isinstance(required, bool):
            raise _fail(path, "question 'required' must be a boolean.")
        options = item.get("options", [])
        if not isinstance(options, list) or not all(isinstance(o, str) and o for o in options):
            raise _fail(path, "question 'options' must be a list of non-empty strings.")
        when = item.get("when")
        if when is not None and (
            not isinstance(when, str) or not when.startswith(CONDITION_PREFIXES) or not when.partition(":")[2]
        ):
            raise _fail(path, f"question 'when' must start with one of {', '.join(CONDITION_PREFIXES)}.")
        questions.append(
            SetupQuestion(_text(path, item, "id"), _text(path, item, "text"), required, tuple(options), when)
        )
    return tuple(questions)


def _required_sections(path: Path, data: dict) -> tuple[RequiredSection, ...]:
    raw = data.get("required_sections")
    if not isinstance(raw, list) or not raw:
        raise _fail(path, "field 'required_sections' must be a non-empty list.")
    sections = []
    for item in raw:
        if not isinstance(item, dict):
            raise _fail(path, "each required section must be an object with 'id' and 'titles'.")
        sections.append(
            RequiredSection(_text(path, item, "id"), _text_list(path, item, "titles", non_empty=True))
        )
    return tuple(sections)


def _conditional_sections(path: Path, data: dict) -> tuple[ConditionalSection, ...]:
    raw = data.get("conditional_sections", [])
    if not isinstance(raw, list):
        raise _fail(path, "field 'conditional_sections' must be a list.")
    sections = []
    for item in raw:
        if not isinstance(item, dict):
            raise _fail(path, "each conditional section must be an object with 'id', 'titles' and 'when'.")
        when = _text(path, item, "when")
        if not when.startswith(CONDITION_PREFIXES) or not when.partition(":")[2]:
            raise _fail(path, f"conditional section 'when' must start with one of {', '.join(CONDITION_PREFIXES)}.")
        sections.append(
            ConditionalSection(_text(path, item, "id"), _text_list(path, item, "titles", non_empty=True), when)
        )
    return tuple(sections)


def load_setup_doc_banks(templates_dir: Path) -> dict[str, SetupDocBank]:
    directory = Path(templates_dir) / "setup" / "docs"
    banks = {}
    for doc_id in SETUP_DOC_IDS:
        path = directory / f"{doc_id}.json"
        data = _read_sidecar(path)
        max_chars = data.get("max_chars")
        if isinstance(max_chars, bool) or not isinstance(max_chars, int) or max_chars <= 0:
            raise _fail(path, "field 'max_chars' must be a positive integer.")
        priority = _text(path, data, "context_priority").upper()
        if priority not in _CONTEXT_PRIORITIES:
            raise _fail(path, f"context_priority must be one of {sorted(_CONTEXT_PRIORITIES)}.")
        questions = _questions(path, data)
        sections = _required_sections(path, data)
        conditional = _conditional_sections(path, data)
        question_ids = {question.id for question in questions}
        missing = [section.id for section in (*sections, *conditional) if section.id not in question_ids]
        if missing:
            raise _fail(path, f"required sections without a question of the same id: {', '.join(missing)}.")
        banks[doc_id] = SetupDocBank(
            id=doc_id,
            file=_text(path, data, "file"),
            title=_text(path, data, "title"),
            questions=questions,
            required_sections=sections,
            max_chars=max_chars,
            context_priority=priority,
            conditional_sections=conditional,
        )
    return banks


def load_stack_questions(templates_dir: Path) -> tuple[SetupQuestion, ...]:
    path = Path(templates_dir) / "setup" / "stack-questions.json"
    return _questions(path, _read_sidecar(path))
