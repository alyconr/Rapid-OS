import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

from rapid_os.domain.project import (
    FACT_CATEGORIES,
    PROJECT_MODEL_SCHEMA_VERSION,
    Confidence,
    Evidence,
    ProjectFact,
    ProjectModel,
    SourceType,
    canonical_detector_id,
    normalize_facts,
)


ENV_KEY_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
CONFIDENCE_HIGH = Confidence.HIGH.value
CONFIDENCE_MEDIUM = Confidence.MEDIUM.value
CONFIDENCE_LOW = Confidence.LOW.value

IGNORED_DIRS = {
    ".git",
    "node_modules",
    "target",
    "out",
    ".venv",
    "venv",
    "dist",
    "build",
    ".next",
    ".docusaurus",
    "coverage",
    ".rapid-os",
    # Build output and dependencies of mobile toolchains: never the project's own code.
    "Pods",
    ".gradle",
    ".dart_tool",
    ".expo",
    "DerivedData",
    ".build",
    ".swiftpm",
}

DETECTION_CATEGORIES = FACT_CATEGORIES

# Legacy alias: Detection is ProjectFact.
Detection = ProjectFact


@dataclass(frozen=True, init=False)
class ProjectScan:
    """Legacy compatibility facade wrapping the canonical `ProjectModel` without duplicating state."""

    model: ProjectModel

    def __init__(
        self,
        root: Path | ProjectModel = Path("."),
        detections: tuple[ProjectFact, ...] = (),
        *,
        model: ProjectModel | None = None,
    ):
        if isinstance(root, ProjectModel):
            resolved_model = root
        elif model is not None:
            resolved_model = model
        else:
            resolved_model = ProjectModel(
                schema_version=PROJECT_MODEL_SCHEMA_VERSION,
                root=Path(root),
                facts=tuple(detections),
            )
        object.__setattr__(self, "model", resolved_model)

    @classmethod
    def from_model(cls, model: ProjectModel) -> "ProjectScan":
        return cls(model=model)

    @property
    def schema_version(self) -> int:
        return self.model.schema_version

    @property
    def root(self) -> Path:
        return self.model.root

    @property
    def facts(self) -> tuple[ProjectFact, ...]:
        return self.model.facts

    @property
    def detections(self) -> tuple[ProjectFact, ...]:
        return self.model.facts

    def to_model(self) -> ProjectModel:
        return self.model

    def facts_for(self, category: str) -> tuple[ProjectFact, ...]:
        return self.model.facts_for(category)

    def by_category(self, category: str) -> tuple[ProjectFact, ...]:
        return self.model.facts_for(category)

    def values(self, category: str) -> tuple[str, ...]:
        return self.model.values(category)

    def has(
        self,
        category: str,
        value: str | None = None,
    ) -> bool:
        return self.model.has(category, value)

    def to_dict(self) -> dict[str, object]:
        return self.model.to_dict()

    def to_json(self, *, indent: int = 2) -> str:
        return self.model.to_json(indent=indent)


@dataclass(frozen=True)
class InitSuggestion:
    field: str
    value: str
    confidence: Confidence | str
    reason: str
    evidence: tuple[Evidence, ...] = ()

    def __post_init__(self):
        object.__setattr__(self, "confidence", Confidence.coerce(self.confidence))
        object.__setattr__(self, "evidence", tuple(self.evidence or ()))

    def to_dict(self):
        return {
            "field": self.field,
            "value": self.value,
            "confidence": self.confidence.value,
            "reason": self.reason,
            "evidence": [item.to_dict() for item in self.evidence],
        }


@dataclass(frozen=True)
class InitSuggestions:
    stack: InitSuggestion | None = None
    topology: InitSuggestion | None = None
    # The stack suggested for each component (`frontend`, `backend`, `docs`); `stack` is the first.
    stacks: "dict[str, InitSuggestion] | None" = None

    def has_any(self):
        return self.stack is not None or self.topology is not None

    def to_dict(self):
        data = {
            "stack": self.stack.to_dict() if self.stack else None,
            "topology": self.topology.to_dict() if self.topology else None,
        }
        if self.stacks:
            data["stacks"] = {component: item.to_dict() for component, item in self.stacks.items()}
        return data


def build_project_model(project_dir: Path) -> ProjectModel:
    """Run the Project Intelligence pipeline and return the canonical `ProjectModel`."""
    root = Path(project_dir)
    files = _collect_files(root)
    package_manifests = _load_package_manifests(files, root)
    raw_facts = _run_detectors(files, root, package_manifests)
    normalized_facts = normalize_facts(raw_facts, root=root)
    return ProjectModel(
        schema_version=PROJECT_MODEL_SCHEMA_VERSION,
        root=root,
        facts=normalized_facts,
    )


def scan_project(project_dir: Path) -> ProjectScan:
    """Scan `project_dir` and return a `ProjectScan` facade backed by `ProjectModel`."""
    model = build_project_model(project_dir)
    return ProjectScan.from_model(model)


def _run_detectors(files, root: Path, package_manifests) -> list[ProjectFact]:
    text_cache: dict[Path, str] = {}
    facts: list[ProjectFact] = []
    facts.extend(_detect_languages(files, root, package_manifests))
    facts.extend(_detect_frameworks(files, root, package_manifests, text_cache))
    facts.extend(_detect_ecosystems(files, root, text_cache))
    facts.extend(_detect_package_managers(files, root))
    facts.extend(_detect_docker(files, root))
    facts.extend(_detect_testing(files, root, package_manifests))
    facts.extend(_detect_monorepo(files, root, package_manifests))
    facts.extend(_detect_databases(files, root, package_manifests, text_cache))
    facts.extend(_detect_deploy_providers(files, root))
    return facts


def suggest_init_choices(scan: ProjectModel | ProjectScan) -> InitSuggestions:
    """The stack of each component the repository points at, and the topology that follows from them.

    Only unambiguous evidence suggests: two backends (or two frontends) in one repository suggest
    nothing for that component, and a documentation site is never mixed with an application."""
    model = scan.to_model() if isinstance(scan, ProjectScan) else scan
    frameworks = set(model.values("framework"))
    languages = set(model.values("language"))
    database_values = set(model.values("database"))

    def suggestion(stack_id, confidence, reason, category, value):
        return InitSuggestion("stack", stack_id, confidence, reason, _first_evidence(model, category, value))

    app_frameworks = frameworks & {"docusaurus", "nextjs", "fastapi", "django"}
    has_conflict = len(app_frameworks) > 1
    stacks: dict[str, InitSuggestion] = {}
    topology = None

    if model.has("framework", "docusaurus"):
        if not has_conflict:
            evidence = _first_evidence(model, "framework", "docusaurus")
            stacks["docs"] = InitSuggestion("stack", "docs-modern", Confidence.HIGH, "Docusaurus project detected.", evidence)
            topology = InitSuggestion(
                "topology", "doc-site", Confidence.HIGH, "Docusaurus projects match the doc-site topology.", evidence
            )
        return InitSuggestions(stack=stacks.get("docs"), topology=topology, stacks=stacks or None)
    if has_conflict:
        return InitSuggestions()

    # --- backend: one candidate or none
    backends: list[tuple[str, InitSuggestion]] = []
    if "fastapi" in frameworks and "python" in languages:
        backends.append(("python-fastapi", suggestion("python-fastapi", Confidence.HIGH, "Python and FastAPI project detected.", "framework", "fastapi")))
    if "django" in frameworks and "python" in languages:
        backends.append(("python-django", suggestion("python-django", Confidence.HIGH, "Python and Django project detected.", "framework", "django")))
    if "nestjs" in frameworks:
        backends.append(("node-nestjs", suggestion("node-nestjs", Confidence.HIGH, "NestJS project detected.", "framework", "nestjs")))
    if "fastify" in frameworks:
        backends.append(("node-fastify", suggestion("node-fastify", Confidence.HIGH, "Fastify project detected.", "framework", "fastify")))
    if "hono" in frameworks:
        backends.append(("hono", suggestion("hono", Confidence.HIGH, "Hono project detected.", "framework", "hono")))
    if "go" in languages:
        backends.append(("go", suggestion("go", Confidence.HIGH, "Go module detected.", "language", "go")))
    if "axum" in frameworks:
        backends.append(("rust-axum", suggestion("rust-axum", Confidence.HIGH, "Rust and Axum project detected.", "framework", "axum")))
    if "rails" in frameworks:
        backends.append(("ruby-rails", suggestion("ruby-rails", Confidence.HIGH, "Ruby on Rails project detected.", "framework", "rails")))
    if "aspnetcore" in frameworks:
        backends.append(("dotnet-aspnetcore", suggestion("dotnet-aspnetcore", Confidence.HIGH, "ASP.NET Core project detected.", "framework", "aspnetcore")))
    if "spring-boot" in frameworks:
        stack_id = "kotlin-spring-boot" if _spring_in_kotlin(model) else "java-spring-boot"
        backends.append((stack_id, suggestion(stack_id, Confidence.HIGH, "Spring Boot project detected.", "framework", "spring-boot")))
    if "laravel" in frameworks:
        backends.append(("php-laravel", suggestion("php-laravel", Confidence.HIGH, "Laravel project detected.", "framework", "laravel")))
    if not backends and _has_node_ai_hints(model):
        evidence = (
            _first_evidence(model, "framework", "langchain")
            or _first_evidence(model, "framework", "langgraph")
            or _first_evidence(model, "framework", "crewai")
        )
        backends.append(
            ("node-fastify", InitSuggestion("stack", "node-fastify", Confidence.MEDIUM, "Node.js AI framework hints were detected.", evidence))
        )

    # --- frontend: one candidate or none (Next.js, Nuxt and SvelteKit also host the backend)
    frontends: list[tuple[str, InitSuggestion]] = []
    if "nextjs" in frameworks:
        frontends.append(("nextjs", suggestion("nextjs", Confidence.HIGH, "Next.js project detected.", "framework", "nextjs")))
    elif "nuxt" in frameworks:
        frontends.append(("nuxt", suggestion("nuxt", Confidence.HIGH, "Nuxt project detected.", "framework", "nuxt")))
    elif "sveltekit" in frameworks:
        frontends.append(("sveltekit", suggestion("sveltekit", Confidence.HIGH, "SvelteKit project detected.", "framework", "sveltekit")))
    elif "angular" in frameworks:
        frontends.append(("angular", suggestion("angular", Confidence.HIGH, "Angular project detected.", "framework", "angular")))
    elif "astro" in frameworks:
        frontends.append(("astro", suggestion("astro", Confidence.HIGH, "Astro project detected.", "framework", "astro")))
    elif "vue" in frameworks:
        frontends.append(("vue-vite", suggestion("vue-vite", Confidence.MEDIUM, "Vue project detected.", "framework", "vue")))
    elif "svelte" in frameworks:
        frontends.append(("svelte-vite", suggestion("svelte-vite", Confidence.MEDIUM, "Svelte project detected.", "framework", "svelte")))
    elif "react" in frameworks and "vite" in frameworks:
        frontends.append(("react-vite", suggestion("react-vite", Confidence.MEDIUM, "React and Vite project detected.", "framework", "react")))

    if len(backends) == 1:
        stacks["backend"] = backends[0][1]
    if len(frontends) == 1:
        stacks["frontend"] = frontends[0][1]
        if frontends[0][0] in ("nextjs", "nuxt", "sveltekit") and "backend" not in stacks:
            stacks["backend"] = frontends[0][1]

    # --- mobile: the app of the repository (React Native without Expo has no catalog stack)
    mobiles = []
    if "expo" in frameworks:
        mobiles.append(suggestion("expo", Confidence.HIGH, "Expo (React Native) app detected.", "framework", "expo"))
    if "flutter" in frameworks:
        mobiles.append(suggestion("flutter", Confidence.HIGH, "Flutter app detected.", "framework", "flutter"))
    if "android" in frameworks:
        mobiles.append(suggestion("android-kotlin", Confidence.HIGH, "Android app detected.", "framework", "android"))
    if "ios" in frameworks:
        mobiles.append(suggestion("ios-swift", Confidence.HIGH, "iOS app detected.", "framework", "ios"))
    if len(mobiles) == 1:
        stacks["mobile"] = mobiles[0]

    # A BaaS provider with a frontend (and no backend of its own) is the fullstack-baas topology; two providers
    # in one repository are ambiguous and suggest nothing.
    providers = [name for name in ("supabase", "firebase") if name in database_values]
    provider = providers[0] if len(providers) == 1 else None
    own_backend = "backend" in stacks and ("frontend" not in stacks or stacks["backend"].value != stacks["frontend"].value)
    mobile_topology = _mobile_topology(stacks, provider)
    desktops = {"tauri", "electron", "python-pyside6"} & set(frameworks)
    if desktops:
        if len(desktops) != 1:
            return InitSuggestions(stacks=stacks or None)
        desktop = next(iter(desktops))
        stacks["desktop"] = suggestion(desktop, Confidence.HIGH, "Desktop app detected.", "framework", desktop)
        clients = [c for c in ("frontend", "mobile") if c in stacks]
        choice = None
        if "backend" in stacks and len(clients) <= 1:
            choice = ("web-" if "frontend" in clients else "mobile-" if clients else "") + "desktop-backend"
        elif not clients and len(providers) <= 1:
            choice = "desktop-baas" if provider else "desktop-only"
            if provider:
                stacks["baas"] = suggestion(provider, Confidence.MEDIUM, "Managed backend detected.", "database", provider)
        if choice:
            topology = InitSuggestion("topology", choice, Confidence.MEDIUM, "Desktop components detected.",
                                      stacks["desktop"].evidence)
    elif "mobile" in stacks:
        if mobile_topology is not None:
            topology_id, reason = mobile_topology
            if topology_id in ("mobile-baas", "web-mobile-baas"):
                stacks["baas"] = InitSuggestion(
                    "stack", provider, Confidence.MEDIUM, f"{provider.capitalize()} project detected.",
                    _first_evidence(model, "database", provider),
                )
            topology = InitSuggestion("topology", topology_id, Confidence.MEDIUM, reason, stacks["mobile"].evidence)
    elif provider and "frontend" in stacks and not own_backend:
        frontend = stacks["frontend"]
        label = {"nextjs": "Next.js", "nuxt": "Nuxt", "sveltekit": "SvelteKit"}.get(frontend.value, frontend.value)
        names = {"supabase": "Supabase", "firebase": "Firebase"}
        stacks["baas"] = InitSuggestion(
            "stack",
            provider,
            Confidence.MEDIUM,
            f"{names[provider]} project detected.",
            _first_evidence(model, "database", provider),
        )
        topology = InitSuggestion(
            "topology",
            "fullstack-baas",
            Confidence.MEDIUM,
            f"{label} and {names[provider]} hints were detected.",
            frontend.evidence + _first_evidence(model, "database", provider),
        )
    elif "backend" in stacks and "frontend" in stacks and stacks["backend"].value != stacks["frontend"].value:
        topology = InitSuggestion(
            "topology",
            "fullstack-separated",
            Confidence.MEDIUM,
            "A frontend and a backend were detected.",
            stacks["backend"].evidence,
        )
    elif "backend" in stacks and "frontend" not in stacks:
        topology = InitSuggestion(
            "topology",
            "fullstack-separated",
            Confidence.MEDIUM,
            "A backend usually acts as a separate service.",
            stacks["backend"].evidence,
        )
    elif "backend" not in stacks and _has_frontend_without_backend(model):
        evidence = _first_evidence(model, "framework", "react") or _first_evidence(model, "framework", "vite")
        topology = InitSuggestion(
            "topology",
            "front-end-only",
            Confidence.MEDIUM,
            "Frontend framework detected without backend or database hints.",
            evidence,
        )

    primary = stacks.get("backend") or stacks.get("frontend") or stacks.get("mobile") or stacks.get("desktop") or stacks.get("docs")
    return InitSuggestions(stack=primary, topology=topology, stacks=stacks or None)


def _mobile_topology(stacks: dict, provider: str | None) -> tuple[str, str] | None:
    """The mobile topology of the suggested stacks, or None when the app sits beside something none covers."""
    if "mobile" not in stacks:
        return None
    own_backend = "backend" in stacks and stacks["backend"].value != stacks.get("frontend", stacks["backend"]).value
    if provider and "frontend" in stacks and not own_backend:
        return "web-mobile-baas", "A web app and a mobile app on a managed backend were detected."
    if "backend" in stacks and "frontend" in stacks:
        return "web-mobile-backend", "A web app, a mobile app and a backend were detected."
    if "backend" in stacks:
        return "mobile-backend", "A mobile app and a backend were detected."
    if "frontend" in stacks:
        return None  # a web app with neither a backend nor a provider next to the app: no topology covers it
    if provider:
        return "mobile-baas", "A mobile app on a managed backend was detected."
    return "mobile-only", "A mobile app without a backend was detected."


def _collect_files(root: Path):
    files = []
    if not root.exists():
        return tuple(files)

    for current_root, dirnames, filenames in os.walk(root):
        current_path = Path(current_root)
        dirnames[:] = sorted(
            dirname
            for dirname in dirnames
            if dirname not in IGNORED_DIRS
            and not _is_ignored_path(current_path / dirname, root)
        )
        for filename in sorted(filenames):
            path = current_path / filename
            if not _is_ignored_path(path, root):
                files.append(path)

    return tuple(sorted(files))


def _is_ignored_path(path: Path, root: Path):
    try:
        relative = path.relative_to(root)
    except ValueError:
        relative = path
    return any(part in IGNORED_DIRS for part in relative.parts)


def _load_package_manifests(files, root: Path):
    manifests = {}
    for path in files:
        if path.name != "package.json":
            continue
        try:
            manifests[path] = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError, UnicodeDecodeError):
            manifests[path] = {}
    return manifests


def _detect_languages(files, root, package_manifests):
    facts = []
    names = {path.name: path for path in files}
    suffixes = {path.suffix.lower() for path in files}

    for filename in ("pyproject.toml", "requirements.txt", "Pipfile", "poetry.lock"):
        if filename in names:
            facts.append(
                _fact(
                    "language",
                    "python",
                    Confidence.HIGH,
                    names[filename],
                    filename,
                    source_type=SourceType.MANIFEST,
                )
            )
            break

    if "package.json" in names:
        facts.append(
            _fact(
                "language",
                "javascript",
                Confidence.MEDIUM,
                names["package.json"],
                "package.json",
                source_type=SourceType.MANIFEST,
            )
        )

    if "tsconfig.json" in names or ".ts" in suffixes or ".tsx" in suffixes:
        if "tsconfig.json" in names:
            evidence_path = names["tsconfig.json"]
            source_type = SourceType.CONFIG
        else:
            evidence_path = _first_file_with_suffix(files, (".ts", ".tsx"))
            source_type = SourceType.FILE
        facts.append(
            _fact(
                "language",
                "typescript",
                Confidence.HIGH,
                evidence_path,
                "TypeScript project files",
                source_type=source_type,
            )
        )

    if "go.mod" in names:
        facts.append(
            _fact(
                "language",
                "go",
                Confidence.HIGH,
                names["go.mod"],
                "go.mod",
                source_type=SourceType.MANIFEST,
            )
        )

    if "Cargo.toml" in names:
        facts.append(
            _fact(
                "language",
                "rust",
                Confidence.HIGH,
                names["Cargo.toml"],
                "Cargo.toml",
                source_type=SourceType.MANIFEST,
            )
        )

    if not any(f.value == "python" for f in facts) and ".py" in suffixes:
        facts.append(
            _fact(
                "language",
                "python",
                Confidence.LOW,
                _first_file_with_suffix(files, (".py",)),
                "Python source file",
                source_type=SourceType.FILE,
            )
        )

    for path, manifest in package_manifests.items():
        dependencies = _manifest_dependencies(manifest)
        if "typescript" in dependencies and not any(
            f.value == "typescript" for f in facts
        ):
            facts.append(
                _fact(
                    "language",
                    "typescript",
                    Confidence.MEDIUM,
                    path,
                    "typescript dependency",
                    source_type=SourceType.DEPENDENCY,
                )
            )

    return facts


def _detect_frameworks(files, root, package_manifests, text_cache):
    facts = []
    for path in files:
        name = path.name
        if _matches_config(name, "next.config"):
            facts.append(
                _fact(
                    "framework",
                    "nextjs",
                    Confidence.HIGH,
                    path,
                    name,
                    source_type=SourceType.CONFIG,
                )
            )
        if _matches_config(name, "docusaurus.config"):
            facts.append(
                _fact(
                    "framework",
                    "docusaurus",
                    Confidence.HIGH,
                    path,
                    name,
                    source_type=SourceType.CONFIG,
                )
            )
        if _matches_config(name, "vite.config"):
            facts.append(
                _fact(
                    "framework",
                    "vite",
                    Confidence.HIGH,
                    path,
                    name,
                    source_type=SourceType.CONFIG,
                )
            )

    for path, manifest in package_manifests.items():
        dependencies = _manifest_dependencies(manifest)
        electron = "electron" in dependencies and (manifest.get("main") or
            any(k.startswith("@electron-forge/") for k in dependencies))
        tauri = any((path.parent / "src-tauri" / n) in files for n in ("tauri.conf.json", "Tauri.toml")) and (
            path.parent / "src-tauri" / "Cargo.toml") in files
        for stack, detected in (("electron", electron), ("tauri", tauri)):
            if detected:
                facts.append(_fact("framework", stack, Confidence.HIGH, path, f"{stack} desktop manifest"))
        dependency_map = {
            "next": "nextjs",
            "react": "react",
            "@docusaurus/core": "docusaurus",
            "vite": "vite",
            "langchain": "langchain",
            "@langchain/core": "langchain",
            "@langchain/langgraph": "langgraph",
            "langgraph": "langgraph",
            "crewai": "crewai",
            "vue": "vue",
            "nuxt": "nuxt",
            "svelte": "svelte",
            "@sveltejs/kit": "sveltekit",
            "astro": "astro",
            "@angular/core": "angular",
            "@nestjs/core": "nestjs",
            "fastify": "fastify",
            "hono": "hono",
            "expo": "expo",
            "react-native": "react-native",
        }
        # A React Native app also depends on `react`: it is an app, not a web frontend.
        native = "expo" in dependencies or "react-native" in dependencies
        for dependency, framework in dependency_map.items():
            if (electron or tauri) and dependency in ("react", "vue", "svelte"):
                continue
            if dependency in dependencies and not (native and dependency == "react"):
                facts.append(
                    _fact(
                        "framework",
                        framework,
                        Confidence.MEDIUM,
                        path,
                        f"{dependency} dependency",
                        source_type=SourceType.DEPENDENCY,
                    )
                )

    for path in files:
        if path.suffix.lower() == ".py":
            content = _read_text(path, text_cache)
            if (
                "FastAPI(" in content
                or "from fastapi" in content
                or "import fastapi" in content
            ):
                facts.append(
                    _fact(
                        "framework",
                        "fastapi",
                        Confidence.LOW,
                        path,
                        "FastAPI reference",
                        source_type=SourceType.FILE,
                    )
                )

    for path in _python_manifest_files(files):
        content = _read_text(path, text_cache).lower()
        if re.search(r"(?m)^\s*(?:dependencies\s*=\s*\[\s*)?[\"\x27]?pyside6\b", content):
            facts.append(_fact("framework", "python-pyside6", Confidence.HIGH, path, "PySide6 dependency"))
        for framework in ("fastapi", "django", "langchain", "langgraph", "crewai"):
            if framework in content:
                facts.append(
                    _fact(
                        "framework",
                        framework,
                        Confidence.MEDIUM,
                        path,
                        f"{framework} manifest reference",
                        source_type=SourceType.DEPENDENCY,
                    )
                )

    return facts


# The Android application plugin: `id("com.android.application")`, `apply plugin: 'com.android.application'`, or its
# version-catalog alias `alias(libs.plugins.android.application)`. A library module (`com.android.library`) is no app.
_ANDROID_APPLICATION_PLUGIN = re.compile(r"""com\.android\.application\b|\blibs\.plugins\.android\.application\b""")
# An iOS app: an Xcode project built against the iOS SDK, or a Podfile for iOS. A Swift package alone (`Package.swift`)
# can be a server or a library, so it only says Swift.
_IOS_SDKROOT = re.compile(r"\bSDKROOT = iphoneos\b")
_IOS_PODFILE_PLATFORM = re.compile(r"^\s*platform\s+:ios\b", re.MULTILINE)
# An `expo` or `react-native` dependency in package.json.
_REACT_NATIVE_DEPENDENCY = re.compile(r""""(?:expo|react-native)"\s*:""")
# `dependencies:` -> `flutter:` -> `sdk: flutter` in pubspec.yaml (a plain Dart package has no such entry).
_FLUTTER_SDK_DEPENDENCY = re.compile(r"^[ \t]+flutter:[ \t]*\n[ \t]+sdk:[ \t]*flutter[ \t]*$", re.MULTILINE)


def _detect_ecosystems(files, root, text_cache):
    """Languages and frameworks of the other ecosystems, read from their manifests (never run)."""
    facts = []

    def add(category, value, confidence, path, reason, source_type=SourceType.MANIFEST):
        facts.append(_fact(category, value, confidence, path, reason, source_type=source_type))

    # A Flutter, Expo or React Native app carries the `android/` and `ios/` projects that host it: their Gradle
    # and Xcode files belong to the app, not to an Android or iOS app of their own.
    hosts = []
    for path in files:
        if path.name == "pubspec.yaml":
            add("language", "dart", Confidence.HIGH, path, "pubspec.yaml")
            if _FLUTTER_SDK_DEPENDENCY.search(_read_text(path, text_cache)):
                add("framework", "flutter", Confidence.HIGH, path, "flutter SDK dependency", SourceType.DEPENDENCY)
                hosts.extend((path.parent / "android", path.parent / "ios"))
        elif path.name == "package.json" and _REACT_NATIVE_DEPENDENCY.search(_read_text(path, text_cache)):
            hosts.extend((path.parent / "android", path.parent / "ios"))

    for path in files:
        if any(host in path.parents for host in hosts):
            continue
        name = path.name
        lowered = name.lower()
        if name == "angular.json":
            add("framework", "angular", Confidence.HIGH, path, name, SourceType.CONFIG)
        elif name == "Gemfile":
            add("language", "ruby", Confidence.HIGH, path, name)
            if re.search(r"^\s*gem\s+['\"]rails['\"]", _read_text(path, text_cache), re.MULTILINE):
                add("framework", "rails", Confidence.HIGH, path, "rails gem", SourceType.DEPENDENCY)
        elif name == "composer.json":
            add("language", "php", Confidence.HIGH, path, name)
            if "laravel/framework" in _read_text(path, text_cache):
                add("framework", "laravel", Confidence.HIGH, path, "laravel/framework dependency", SourceType.DEPENDENCY)
        elif lowered.endswith(".csproj"):
            add("language", "csharp", Confidence.HIGH, path, name)
            content = _read_text(path, text_cache)
            if "Microsoft.NET.Sdk.Web" in content or "Microsoft.AspNetCore" in content:
                add("framework", "aspnetcore", Confidence.HIGH, path, "ASP.NET Core project", SourceType.DEPENDENCY)
        elif name in ("pom.xml", "build.gradle", "build.gradle.kts"):
            content = _read_text(path, text_cache)
            kotlin = name == "build.gradle.kts" or "kotlin" in content.lower()
            add("language", "kotlin" if kotlin and "kotlin" in content.lower() else "java", Confidence.HIGH, path, name)
            if "spring-boot" in content or "org.springframework.boot" in content:
                add("framework", "spring-boot", Confidence.HIGH, path, "spring-boot dependency", SourceType.DEPENDENCY)
            if _ANDROID_APPLICATION_PLUGIN.search(content):
                add("framework", "android", Confidence.HIGH, path, "Android application plugin", SourceType.DEPENDENCY)
        elif name == "project.pbxproj" and path.parent.suffix == ".xcodeproj":
            add("language", "swift", Confidence.HIGH, path, path.parent.name, SourceType.CONFIG)
            if _IOS_SDKROOT.search(_read_text(path, text_cache)):
                add("framework", "ios", Confidence.HIGH, path, "SDKROOT = iphoneos", SourceType.CONFIG)
        elif name == "Podfile":
            if _IOS_PODFILE_PLATFORM.search(_read_text(path, text_cache)):
                add("language", "swift", Confidence.MEDIUM, path, name)
                add("framework", "ios", Confidence.HIGH, path, "platform :ios", SourceType.CONFIG)
        elif name == "Package.swift":
            add("language", "swift", Confidence.HIGH, path, name)
        elif name == "Cargo.toml":
            if re.search(r"^\s*axum\s*=", _read_text(path, text_cache), re.MULTILINE):
                add("framework", "axum", Confidence.HIGH, path, "axum dependency", SourceType.DEPENDENCY)
        elif name == "manage.py":
            if "django" in _read_text(path, text_cache).lower():
                add("framework", "django", Confidence.MEDIUM, path, "manage.py", SourceType.FILE)
        elif _matches_config(name, "nuxt.config"):
            add("framework", "nuxt", Confidence.HIGH, path, name, SourceType.CONFIG)
        elif _matches_config(name, "svelte.config"):
            add("framework", "svelte", Confidence.MEDIUM, path, name, SourceType.CONFIG)
        elif _matches_config(name, "astro.config"):
            add("framework", "astro", Confidence.HIGH, path, name, SourceType.CONFIG)
    return facts


def _detect_package_managers(files, root):
    mapping = {
        "package-lock.json": "npm",
        "pnpm-lock.yaml": "pnpm",
        "yarn.lock": "yarn",
        "poetry.lock": "poetry",
        "Pipfile.lock": "pipenv",
    }
    facts = []
    for path in files:
        if path.name in mapping:
            facts.append(
                _fact(
                    "package_manager",
                    mapping[path.name],
                    Confidence.HIGH,
                    path,
                    path.name,
                    source_type=SourceType.MANIFEST,
                )
            )
        elif path.name.startswith("bun.lock"):
            facts.append(
                _fact(
                    "package_manager",
                    "bun",
                    Confidence.HIGH,
                    path,
                    path.name,
                    source_type=SourceType.MANIFEST,
                )
            )
    return facts


def _detect_docker(files, root):
    docker_files = {
        "Dockerfile",
        "docker-compose.yml",
        "docker-compose.yaml",
        ".dockerignore",
    }
    return tuple(
        _fact(
            "docker",
            "present",
            Confidence.HIGH,
            path,
            path.name,
            source_type=SourceType.CONFIG,
        )
        for path in files
        if path.name in docker_files
    )


def _detect_testing(files, root, package_manifests):
    facts = []
    test_config_prefixes = {
        "jest.config": "jest",
        "vitest.config": "vitest",
        "playwright.config": "playwright",
        "cypress.config": "cypress",
    }
    for path in files:
        for prefix, value in test_config_prefixes.items():
            if _matches_config(path.name, prefix):
                facts.append(
                    _fact(
                        "testing",
                        value,
                        Confidence.HIGH,
                        path,
                        path.name,
                        source_type=SourceType.CONFIG,
                    )
                )
        if path.name == "pytest.ini":
            facts.append(
                _fact(
                    "testing",
                    "pytest",
                    Confidence.HIGH,
                    path,
                    "pytest.ini",
                    source_type=SourceType.CONFIG,
                )
            )
        if _relative_parts(path, root)[0:1] == ("tests",):
            facts.append(
                _fact(
                    "testing",
                    "tests-directory",
                    Confidence.MEDIUM,
                    root / "tests",
                    "tests directory",
                    source_type=SourceType.DIRECTORY,
                )
            )

    for path, manifest in package_manifests.items():
        dependencies = _manifest_dependencies(manifest)
        for package, value in (
            ("jest", "jest"),
            ("vitest", "vitest"),
            ("@playwright/test", "playwright"),
            ("cypress", "cypress"),
        ):
            if package in dependencies:
                facts.append(
                    _fact(
                        "testing",
                        value,
                        Confidence.MEDIUM,
                        path,
                        f"{package} dependency",
                        source_type=SourceType.DEPENDENCY,
                    )
                )

    for path in _python_manifest_files(files):
        if "pytest" in _read_text(path, {}).lower():
            facts.append(
                _fact(
                    "testing",
                    "pytest",
                    Confidence.MEDIUM,
                    path,
                    "pytest reference",
                    source_type=SourceType.DEPENDENCY,
                )
            )

    return facts


def _detect_monorepo(files, root, package_manifests):
    facts = []
    names = {path.name: path for path in files}
    for filename, value in (
        ("pnpm-workspace.yaml", "pnpm-workspace"),
        ("turbo.json", "turbo"),
        ("nx.json", "nx"),
    ):
        if filename in names:
            facts.append(
                _fact(
                    "monorepo",
                    value,
                    Confidence.HIGH,
                    names[filename],
                    filename,
                    source_type=SourceType.CONFIG,
                )
            )

    for path, manifest in package_manifests.items():
        if "workspaces" in manifest:
            facts.append(
                _fact(
                    "monorepo",
                    "package-workspaces",
                    Confidence.HIGH,
                    path,
                    "package.json workspaces",
                    source_type=SourceType.MANIFEST,
                )
            )

    root_dirs = (
        {path.name for path in root.iterdir() if path.is_dir()}
        if root.exists()
        else set()
    )
    if "apps" in root_dirs and "packages" in root_dirs:
        facts.append(
            ProjectFact(
                category="monorepo",
                value="apps-packages-layout",
                confidence=Confidence.MEDIUM,
                evidence=(
                    Evidence(
                        root / "apps",
                        "apps directory",
                        source_type=SourceType.DIRECTORY,
                    ),
                    Evidence(
                        root / "packages",
                        "packages directory",
                        source_type=SourceType.DIRECTORY,
                    ),
                ),
                detector=canonical_detector_id("monorepo", "apps-packages-layout"),
            )
        )

    return facts


def read_env_keys(path: Path) -> tuple[str, ...]:
    """Read only variable names before '=' from an env file, ignoring comments, invalid lines, and values."""
    keys = []
    seen = set()
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as env_file:
            for raw_line in env_file:
                stripped = raw_line.strip()
                if not stripped or stripped.startswith("#") or "=" not in stripped:
                    continue
                key_part, _, _ = stripped.partition("=")
                key_part = key_part.strip()
                if key_part.startswith("export "):
                    key_part = key_part[len("export ") :].strip()
                if not ENV_KEY_PATTERN.match(key_part):
                    continue
                if key_part not in seen:
                    seen.add(key_part)
                    keys.append(key_part)
    except OSError:
        return ()
    return tuple(keys)


def _detect_databases(files, root, package_manifests, text_cache):
    facts = []
    for path in files:
        relative = _relative_parts(path, root)
        if relative and relative[0] == "supabase":
            facts.append(
                _fact(
                    "database",
                    "supabase",
                    Confidence.HIGH,
                    path,
                    "supabase directory",
                    source_type=SourceType.DIRECTORY,
                )
            )
        if relative and len(relative) == 1 and relative[0] in ("firebase.json", ".firebaserc"):
            facts.append(
                _fact(
                    "database",
                    "firebase",
                    Confidence.HIGH,
                    path,
                    f"{relative[0]} file",
                    source_type=SourceType.CONFIG,
                )
            )
        if relative == ("prisma", "schema.prisma"):
            facts.append(
                _fact(
                    "database",
                    "prisma",
                    Confidence.HIGH,
                    path,
                    "prisma schema",
                    source_type=SourceType.CONFIG,
                )
            )
        if path.name.startswith(".env"):
            env_keys = tuple(key.upper() for key in read_env_keys(path))
            if any("FIREBASE" in key for key in env_keys):
                facts.append(
                    _fact(
                        "database",
                        "firebase",
                        Confidence.LOW,
                        path,
                        "FIREBASE env key",
                        source_type=SourceType.ENVIRONMENT_KEY,
                    )
                )
            if any("SUPABASE" in key for key in env_keys):
                facts.append(
                    _fact(
                        "database",
                        "supabase",
                        Confidence.LOW,
                        path,
                        "SUPABASE env key",
                        source_type=SourceType.ENVIRONMENT_KEY,
                    )
                )
            if any(
                key in {"DATABASE_URL", "POSTGRES_URL"} or "POSTGRES" in key
                for key in env_keys
            ):
                facts.append(
                    _fact(
                        "database",
                        "postgres",
                        Confidence.LOW,
                        path,
                        "database env key",
                        source_type=SourceType.ENVIRONMENT_KEY,
                    )
                )
            if any("MONGO" in key for key in env_keys):
                facts.append(
                    _fact(
                        "database",
                        "mongo",
                        Confidence.LOW,
                        path,
                        "mongo env key",
                        source_type=SourceType.ENVIRONMENT_KEY,
                    )
                )

    dependency_map = {
        "@supabase/supabase-js": "supabase",
        "firebase": "firebase",
        "firebase-admin": "firebase",
        "firebase-functions": "firebase",
        "pg": "postgres",
        "postgres": "postgres",
        "prisma": "prisma",
        "@prisma/client": "prisma",
        "mongoose": "mongo",
        "mongodb": "mongo",
    }
    for path, manifest in package_manifests.items():
        dependencies = _manifest_dependencies(manifest)
        for dependency, value in dependency_map.items():
            if dependency in dependencies:
                facts.append(
                    _fact(
                        "database",
                        value,
                        Confidence.MEDIUM,
                        path,
                        f"{dependency} dependency",
                        source_type=SourceType.DEPENDENCY,
                    )
                )

    for path in _python_manifest_files(files):
        content = _read_text(path, text_cache).lower()
        for package, value in (
            ("asyncpg", "postgres"),
            ("psycopg", "postgres"),
            ("pymongo", "mongo"),
            ("supabase", "supabase"),
        ):
            if package in content:
                facts.append(
                    _fact(
                        "database",
                        value,
                        Confidence.MEDIUM,
                        path,
                        f"{package} reference",
                        source_type=SourceType.DEPENDENCY,
                    )
                )

    return facts


# Deployment and CI configuration files, by name (`*.tf` is Terraform). `app.yaml` is App Engine's, but other tools
# use that name too: it is a MEDIUM fact.
DEPLOY_CONFIG_FILES = {
    "Jenkinsfile": "jenkins",
    ".gitlab-ci.yml": "gitlab-ci",
    "app.yaml": "gcp",
    "cloudbuild.yaml": "gcp",
    "azure.yaml": "azure",
    "render.yaml": "render",
    "serverless.yml": "aws",
    "cdk.json": "aws",
    "eas.json": "eas",
}


def _detect_deploy_providers(files, root):
    facts = []
    for path in files:
        relative = _relative_parts(path, root)
        if path.name == "vercel.json" or (relative and relative[0] == ".vercel"):
            facts.append(
                _fact(
                    "deploy_provider",
                    "vercel",
                    Confidence.HIGH,
                    path,
                    path.name,
                    source_type=SourceType.CONFIG,
                )
            )
        if path.name == "netlify.toml":
            facts.append(
                _fact(
                    "deploy_provider",
                    "netlify",
                    Confidence.HIGH,
                    path,
                    path.name,
                    source_type=SourceType.CONFIG,
                )
            )
        if path.name in ("wrangler.toml", "wrangler.json", "wrangler.jsonc"):
            facts.append(
                _fact(
                    "deploy_provider",
                    "cloudflare",
                    Confidence.HIGH,
                    path,
                    path.name,
                    source_type=SourceType.CONFIG,
                )
            )
        if path.name == "railway.json":
            facts.append(
                _fact(
                    "deploy_provider",
                    "railway",
                    Confidence.HIGH,
                    path,
                    path.name,
                    source_type=SourceType.CONFIG,
                )
            )
        if path.name == "fly.toml":
            facts.append(
                _fact(
                    "deploy_provider",
                    "fly",
                    Confidence.HIGH,
                    path,
                    path.name,
                    source_type=SourceType.CONFIG,
                )
            )
        value = DEPLOY_CONFIG_FILES.get(path.name) or ("terraform" if path.suffix == ".tf" else None)
        if value:
            facts.append(
                _fact(
                    "deploy_provider",
                    value,
                    Confidence.HIGH if value != "gcp" or path.name == "cloudbuild.yaml" else Confidence.MEDIUM,
                    path,
                    path.name,
                    source_type=SourceType.CONFIG,
                )
            )
        if path.name == "Fastfile" and path.parent.name == "fastlane":
            facts.append(
                _fact(
                    "deploy_provider",
                    "fastlane",
                    Confidence.HIGH,
                    path,
                    "fastlane/Fastfile",
                    source_type=SourceType.CONFIG,
                )
            )
        if len(relative) >= 3 and relative[0:2] == (".github", "workflows"):
            facts.append(
                _fact(
                    "deploy_provider",
                    "github-actions",
                    Confidence.HIGH,
                    path,
                    ".github/workflows",
                    source_type=SourceType.WORKFLOW,
                )
            )
    return facts


def _fact(
    category: str,
    value: str,
    confidence: Confidence | str,
    path: Path,
    reason: str,
    *,
    source_type: SourceType = SourceType.FILE,
    detector: str | None = None,
) -> ProjectFact:
    resolved_detector = detector or canonical_detector_id(category, value)
    return ProjectFact(
        category=category,
        value=value,
        confidence=Confidence.coerce(confidence),
        evidence=(
            Evidence(
                path=path,
                reason=reason,
                source_type=source_type,
                detector=resolved_detector,
            ),
        ),
        detector=resolved_detector,
    )


def _dedupe_detections(detections, root: Path | None = None):
    return normalize_facts(detections, root=root)


def _manifest_dependencies(manifest):
    dependencies = {}
    for key in (
        "dependencies",
        "devDependencies",
        "peerDependencies",
        "optionalDependencies",
    ):
        value = manifest.get(key, {})
        if isinstance(value, dict):
            dependencies.update(value)
    return dependencies


def _matches_config(filename, prefix):
    return filename == prefix or filename.startswith(prefix + ".")


def _read_text(path, cache):
    if path in cache:
        return cache[path]
    try:
        content = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        content = ""
    cache[path] = content
    return content


def _first_file_with_suffix(files, suffixes):
    for path in files:
        if path.suffix.lower() in suffixes:
            return path
    return Path(".")


def _python_manifest_files(files):
    names = {"pyproject.toml", "requirements.txt", "Pipfile"}
    return tuple(path for path in files if path.name in names)


def _relative_parts(path, root):
    try:
        return path.relative_to(root).parts
    except ValueError:
        return path.parts


def _first_evidence(scan: ProjectModel | ProjectScan, category, value):
    model = scan.to_model() if isinstance(scan, ProjectScan) else scan
    matched = model.fact(category, value)
    if matched is not None:
        return matched.evidence
    return ()


def _spring_in_kotlin(model: ProjectModel) -> bool:
    """Spring Boot is in Kotlin when a build file that declares Spring Boot is itself Kotlin.

    The language of the whole repository is not enough: an Android app in Kotlin beside a Java Spring backend
    would make the backend Kotlin."""
    spring = {e.path for e in _first_evidence(model, "framework", "spring-boot")}
    kotlin = {e.path for e in _first_evidence(model, "language", "kotlin")}
    return bool(spring & kotlin)


def _has_node_ai_hints(scan: ProjectModel | ProjectScan):
    ai_frameworks = {"langchain", "langgraph", "crewai"}
    return (
        "javascript" in scan.values("language")
        or "typescript" in scan.values("language")
    ) and bool(ai_frameworks & set(scan.values("framework")))


def _has_frontend_without_backend(scan: ProjectModel | ProjectScan):
    frontend_frameworks = {"react", "vite"}
    backend_frameworks = {"nextjs", "fastapi"}
    if {"expo", "react-native"} & set(scan.values("framework")):  # an app, not a web frontend
        return False
    return (
        bool(frontend_frameworks & set(scan.values("framework")))
        and not bool(backend_frameworks & set(scan.values("framework")))
        and not scan.values("database")
    )


# Extensions that count as source code. Configuration, documentation and data files do not.
SOURCE_SUFFIXES = frozenset(
    {
        ".py", ".pyi", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".vue", ".svelte",
        ".go", ".rs", ".java", ".kt", ".kts", ".scala", ".cs", ".rb", ".php", ".swift",
        ".c", ".cc", ".cpp", ".h", ".hpp", ".m", ".mm", ".lua", ".dart", ".ex", ".exs", ".clj", ".sh",
        ".astro",
    }
)


def is_empty_repository(project_dir: Path) -> bool:
    """A project that has no source code and no tests yet (a brand-new repository).

    No source file outside `docs/`, hidden folders (`.rapid-os/`, `.claude/`, `.github/`...) and
    the folders the scanner ignores, and the scanner detects no testing at all. Manifests such as
    `pyproject.toml` are configuration, not code: they do not make a repository non-empty.
    """
    root = Path(project_dir)
    files = _collect_files(root)
    for path in files:
        parts = _relative_parts(path, root)
        if not parts or parts[0].startswith(".") or parts[0] == "docs":
            continue
        if path.suffix.lower() in SOURCE_SUFFIXES:
            return False
    return not _detect_testing(files, root, _load_package_manifests(files, root))
