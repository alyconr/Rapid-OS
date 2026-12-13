"""Modular-monolith architecture rule and its import checker. Pure: no I/O.

The rule (`.rapid-os/standards/architecture.json`) says where the modules live, what each layer is
called in the stack's language, which layers a layer may import and which libraries the pure layer
must never touch. The checker takes the rule and the source text of the files under `modules_root`
and `shared_root` and returns the violations. Python is read with `ast`; TypeScript/JavaScript (and
the script of `.vue`, `.svelte` and `.astro` files), Go, Java, Kotlin, C#, Rust and PHP with regular
expressions: nothing is executed. Ruby on Rails has no imports to read; its rule delegates to
packwerk (`delegate`).
"""

from __future__ import annotations

import ast
import posixpath
import re
import sys
from dataclasses import dataclass, field
from typing import Iterable, Mapping

from rapid_os.domain.architecture_profiles import (
    BAAS_RULES,
    BACKEND_LAYERS,
    BACKEND_RULES,
    CANONICAL,
    DESKTOP_RULES,
    FRONTEND_RULES,
    MOBILE_RULES,
    ROLE_TEXT,
    RuleSpec,
    layered_variant,
    with_baas_sdk,
    desktop_rules,
)
from rapid_os.domain.layout import component_roots
from rapid_os.domain.topology_guide import SSR_FRONTENDS
from rapid_os.domain.stack_aliases import LEGACY_STACKS
from rapid_os.core.i18n import tr

ARCHITECTURE_SCHEMA_VERSION = 1
# The layers whose construction belongs to the composition root: reaching for them from the entry layer
# (or from the ones above) earns the stack's note on where the dependencies are assembled.
COMPOSITION_TARGET_LAYERS = ("infrastructure", "data-access")
ARCHITECTURE_CODE = "RAPID1420"
LANGUAGES = ("python", "typescript", "go", "java", "kotlin", "csharp", "rust", "php", "ruby", "dart", "swift")
LAYER_NAMES = ("api", "application", "domain", "infrastructure")
SOURCE_SUFFIXES: Mapping[str, tuple[str, ...]] = {
    "python": (".py",),
    "typescript": (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".vue", ".svelte", ".astro"),
    "go": (".go",),
    "java": (".java",),
    "kotlin": (".kt", ".kts"),
    "csharp": (".cs", ".csproj"),
    "rust": (".rs",),
    "php": (".php",),
    "ruby": (".rb",),
    "dart": (".dart",),
    "swift": (".swift",),
}
_ALL_SUFFIXES = tuple(sorted({s for suffixes in SOURCE_SUFFIXES.values() for s in suffixes}, key=len, reverse=True))
# entry: one file is the module's door; root: the types of its root package; none: no module imports another
# (Swift, where an import names a whole module and the compiler's access control decides what it exposes).
PUBLIC_POLICIES = ("entry", "root", "none")
# `modular`: modules under `modules_root`, each with the layers. `layered`: the layers once, no modules.
LAYOUTS = ("modular", "layered")

RULE_LAYER = "layer"
RULE_CROSS_MODULE = "cross_module"
RULE_SHARED = "shared"
RULE_DOMAIN_FORBIDDEN = "domain_forbidden_import"
RULE_INIT_REEXPORT = "init_reexport"
RULE_RESTRICTED = "restricted_import"


class ArchitectureConfigError(ValueError):
    """Invalid `architecture.json` (reported with RAPID1420)."""

    code = ARCHITECTURE_CODE


# --- the rule of a project ------------------------------------------------------------------


def stacks_of_legacy(stack_id: str) -> dict[str, str]:
    """`{component: stack}` for a stack id, accepting the ids of before the component catalog."""
    legacy = LEGACY_STACKS.get(stack_id)
    if legacy is not None:
        return dict(legacy.stacks)
    if stack_id in DESKTOP_RULES:
        return {"desktop": stack_id}
    if stack_id in BACKEND_RULES and stack_id not in FRONTEND_RULES:
        return {"backend": stack_id}
    if stack_id in FRONTEND_RULES and stack_id not in BACKEND_RULES:
        return {"frontend": stack_id}
    if stack_id in BACKEND_RULES:  # nextjs, nuxt, sveltekit: one stack for both
        return {"frontend": stack_id, "backend": stack_id}
    return {}


def rules_for(stacks: Mapping[str, str], style: str = "modular") -> list[tuple[str, str, RuleSpec, str]]:
    """`(component, stack_id, rule, root)` for each rule a project gets, backend first.

    A backend and a frontend that are different stacks live in `backend/` and `frontend/`; one
    stack that covers both (Next.js, Nuxt, SvelteKit) keeps its two rules at the project root, and a
    project with only one of them keeps it at the root too. With `style="layered"` each rule is its
    layered form (`layered_variant`) where the stack has one."""
    rules = _modular_rules_for(stacks)
    if style != "layered":
        return rules
    layered = []
    for component, stack_id, spec, root in rules:
        variant = layered_variant(stack_id, spec)
        layered.append((component, stack_id, variant or spec, root))
    return layered


def _modular_rules_for(stacks: Mapping[str, str]) -> list[tuple[str, str, RuleSpec, str]]:
    found: list[tuple[str, str, RuleSpec]] = []
    backend_id = stacks.get("backend")
    frontend_id = stacks.get("frontend")
    provider = stacks.get("baas")
    # A project on a BaaS has no backend of its own: its server code is the provider's functions.
    if backend_id in BACKEND_RULES and provider not in BAAS_RULES:
        found.append(("backend", backend_id, BACKEND_RULES[backend_id]))
    if frontend_id in FRONTEND_RULES and (frontend_id != backend_id or backend_id in BACKEND_RULES):
        frontend_spec = FRONTEND_RULES[frontend_id]
        if provider in BAAS_RULES:
            frontend_spec = with_baas_sdk(frontend_spec, provider, server_rendered=frontend_id in SSR_FRONTENDS)
        found.append(("frontend", frontend_id, frontend_spec))
    mobile_id = stacks.get("mobile")
    if mobile_id in MOBILE_RULES:
        mobile_spec = MOBILE_RULES[mobile_id]
        if provider in BAAS_RULES:
            mobile_spec = with_baas_sdk(mobile_spec, provider, server_rendered=False)
        found.append(("mobile", mobile_id, mobile_spec))
    desktop = stacks.get("desktop", "")
    for spec in desktop_rules(desktop, provider):
        found.append(("desktop", desktop, spec))
    roots = component_roots({c: sid for c, sid, _spec in found})
    rules = []
    for c, sid, spec in found:
        root = roots[c]
        if sid == "tauri" and spec.language == "rust":
            root = f"{root}/src-tauri" if root else "src-tauri"
        rules.append((c, sid, spec, root))
    if provider in BAAS_RULES:
        # The provider's folders (`supabase/`, `functions/`) sit at the project root, whatever the frontend does.
        rules.append(("baas", provider, BAAS_RULES[provider], ""))
    return rules


def architecture_document(stacks: Mapping[str, str], style: str = "modular") -> dict:
    """The content of `architecture.json` for the stacks of a project, or `{}` when none gets a rule."""
    rules = rules_for(stacks, style)
    if not rules:
        return {}
    dicts = [{"schema_version": ARCHITECTURE_SCHEMA_VERSION, **spec.to_dict(root)} for _c, _s, spec, root in rules]
    document = dict(dicts[0])
    if len(dicts) > 1:
        document["rules"] = dicts
    return document


def architecture_standard(stacks: Mapping[str, str], style: str = "modular") -> list[dict]:
    """What `standards/architecture.md` will state, per component, before that file exists.

    The architecture document is drafted during the onboarding and the standard is only written by
    `rapid setup finish`, so the draft has to start from this, taken from the same catalog: the
    modules folder, the public entry point, the layers and what each may import."""
    standard: list[dict] = []
    for component, stack_id, spec, root in rules_for(stacks, style):
        prefix = f"{root}/" if root else ""
        layers = spec.layers or BACKEND_LAYERS
        modules_root = prefix + spec.modules_root
        shared_root = prefix + spec.shared_root
        if spec.layout == "layered":
            rules = [
                f"The layers live once in {modules_root}/: {', '.join(layers)}. There are no modules.",
                *(
                    f"{layer} may import: {', '.join(allowed) if allowed else 'no other layer'}."
                    for layer, allowed in layers.items()
                ),
                f"{shared_root} imports no layer.",
            ]
            if spec.forbidden:
                rules.append(f"{spec.pure_layer} does not import: {', '.join(spec.forbidden)}.")
            standard.append(
                {
                    "component": component,
                    "stack": stack_id,
                    "root": root,
                    "layout": "layered",
                    "layers_root": modules_root,
                    "shared_root": shared_root,
                    "layers": [
                        {"layer": layer, "dirs": list(spec.roles.get(layer, (layer,))), "may_import": list(allowed)}
                        for layer, allowed in layers.items()
                    ],
                    "dependency_rules": rules,
                }
            )
            continue
        rules = [
            f"Each module lives in {modules_root}/<module>/ with the layers: {', '.join(layers)}.",
            *(
                f"{layer} may import: {', '.join(allowed) if allowed else 'no other layer'}."
                for layer, allowed in layers.items()
            ),
            f"A module imports from another only its public entry ({spec.public_contract}), never one of its layers.",
            f"{shared_root} imports no module.",
        ]
        if spec.forbidden:
            rules.append(f"{spec.pure_layer} does not import: {', '.join(spec.forbidden)}.")
        standard.append(
            {
                "component": component,
                "stack": stack_id,
                "root": root,
                "modules_root": modules_root,
                "shared_root": shared_root,
                "module_pattern": spec.module_pattern,
                "public_entry": spec.public_entry,
                "public_contract": spec.public_contract,
                "layers": [
                    {"layer": layer, "dirs": list(spec.roles.get(layer, (layer,))), "may_import": list(allowed)}
                    for layer, allowed in layers.items()
                ],
                "dependency_rules": rules,
            }
        )
    return standard


def default_config(stack_id: str) -> dict:
    """The machine-readable rule for one stack id (legacy ids included), or `{}`."""
    return architecture_document(stacks_of_legacy(stack_id))


# --- reading the rule -----------------------------------------------------------------------


@dataclass(frozen=True)
class RestrictedImport:
    """A library that only `data-access` layers and some files of `shared` may import (the BaaS SDK)."""

    provider: str
    libraries: tuple[str, ...]
    scope: str
    allowed_layers: tuple[str, ...]
    allowed_files: tuple[str, ...]


@dataclass(frozen=True)
class ArchitectureConfig:
    language: str
    modules_root: str
    shared_root: str
    public_entry: str
    layers: Mapping[str, tuple[str, ...]]
    domain_forbidden_imports: tuple[str, ...]
    roles: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    pure_layer: str = "domain"
    public_policy: str = "entry"
    public_dirs: tuple[str, ...] = ()
    namespace_root: str = ""
    aliases: Mapping[str, str] = field(default_factory=dict)
    delegate: str = ""
    component: str = "backend"
    root: str = ""
    # The test of the stack's own ecosystem (Spring Modulith, Deptrac, NetArchTest, packwerk) the scaffold adds.
    complementary: str = ""
    # Where this stack assembles a module's dependencies (said when the entry layer imports infrastructure).
    composition: str = ""
    restricted_imports: tuple[RestrictedImport, ...] = ()
    # `layered`: the layers sit directly under `modules_root` and there are no modules.
    layout: str = "modular"

    @property
    def public_stem(self) -> str:
        return _stem(self.public_entry.split("|")[0])

    @property
    def public_entries(self) -> tuple[str, ...]:
        return tuple(_stem(item) for item in self.public_entry.split("|"))

    @property
    def root_segments(self) -> tuple[str, ...]:
        return tuple(part for part in self.root.split("/") if part)

    @property
    def relative_modules_root(self) -> tuple[str, ...]:
        return tuple(self.modules_root.split("/"))[len(self.root_segments):]

    def role_dirs(self, role: str, module: str) -> tuple[str, ...]:
        dirs = self.roles.get(role) or (role,)
        return tuple(item.replace("{m}", module).replace("{M}", module) for item in dirs)

    @classmethod
    def from_dict(cls, data: object) -> "ArchitectureConfig":
        def fail(message: str) -> ArchitectureConfigError:
            return ArchitectureConfigError(tr("{ARCHITECTURE_CODE} invalid architecture.json: {message}").format(ARCHITECTURE_CODE=ARCHITECTURE_CODE, message=message))

        if not isinstance(data, dict):
            raise fail(tr("must be a JSON object."))
        version = data.get("schema_version")
        if isinstance(version, bool) or version != ARCHITECTURE_SCHEMA_VERSION:
            raise fail(tr("schema_version must be {version}.").format(version=ARCHITECTURE_SCHEMA_VERSION))
        language = data.get("language")
        if language not in LANGUAGES:
            raise fail(tr("language must be one of {values}.").format(values=list(LANGUAGES)))

        def relative(key: str, value: object) -> str:
            if not isinstance(value, str) or not value.strip() or value.startswith("/") or ".." in value.split("/"):
                raise fail(tr("{key} must be a non-empty relative path.").format(key=key))
            return value.strip().strip("/")

        root = data.get("root", "")
        root = relative("root", root) if root else ""
        paths = {key: relative(key, data.get(key)) for key in ("modules_root", "shared_root")}
        entry = data.get("public_entry")
        if not isinstance(entry, str) or not entry.strip() or entry.startswith("/") or ".." in entry.split("/"):
            raise fail(tr("public_entry must be a non-empty relative path."))
        raw_layers = data.get("layers")
        if not isinstance(raw_layers, dict) or not raw_layers:
            raise fail(tr("layers must be an object that maps each layer to the list of layers it may import."))
        layers: dict[str, tuple[str, ...]] = {}
        for layer, allowed in raw_layers.items():
            if not isinstance(layer, str) or not isinstance(allowed, list) or not all(
                isinstance(item, str) for item in allowed
            ):
                raise fail(tr("each layer of layers must map to a list of layer names."))
            unknown = [item for item in allowed if item not in raw_layers]
            if unknown:
                raise fail(tr("layers.{layer} allows layers that do not exist: {unknown_list}.").format(layer=layer, unknown_list=', '.join(unknown)))
            layers[layer] = tuple(allowed)
        forbidden = data.get("domain_forbidden_imports", [])
        if not isinstance(forbidden, list) or not all(isinstance(item, str) and item for item in forbidden):
            raise fail(tr("domain_forbidden_imports must be a list of library names."))
        raw_roles = data.get("roles", {})
        roles: dict[str, tuple[str, ...]] = {}
        if not isinstance(raw_roles, dict):
            raise fail(tr("roles must be an object that maps each layer to a folder or a list of folders."))
        for role, dirs in raw_roles.items():
            names = [dirs] if isinstance(dirs, str) else dirs
            if (
                role not in layers
                or not isinstance(names, list)
                or not names
                or not all(isinstance(item, str) and item for item in names)
            ):
                raise fail(tr("roles.{role} must name a layer of layers and a folder or list of folders.").format(role=role))
            roles[role] = tuple(names)
        pure_layer = data.get("pure_layer", "domain")
        if pure_layer not in layers:
            raise fail(tr("pure_layer '{pure_layer}' is not a layer of layers.").format(pure_layer=pure_layer))
        policy = data.get("public_policy", "entry")
        if policy not in PUBLIC_POLICIES:
            raise fail(tr("public_policy must be one of {values}.").format(values=list(PUBLIC_POLICIES)))
        public_dirs = data.get("public_dirs", [])
        if not isinstance(public_dirs, list) or not all(isinstance(item, str) and item for item in public_dirs):
            raise fail(tr("public_dirs must be a list of folders."))
        namespace_root = data.get("namespace_root", "")
        if not isinstance(namespace_root, str):
            raise fail(tr("{key} must be a string.").format(key="namespace_root"))
        aliases = data.get("aliases", {"@/": "src/"} if language == "typescript" else {})
        if not isinstance(aliases, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in aliases.items()):
            raise fail(tr("aliases must be an object that maps each prefix to a folder."))
        delegate = data.get("delegate", "")
        if not isinstance(delegate, str):
            raise fail(tr("{key} must be a string.").format(key="delegate"))
        component = data.get("component", "backend")
        if not isinstance(component, str) or not component:
            raise fail(tr("{key} must be a string.").format(key="component"))
        complementary = data.get("complementary", "")
        if not isinstance(complementary, str):
            raise fail(tr("{key} must be a string.").format(key="complementary"))
        composition = data.get("composition", "")
        if not isinstance(composition, str):
            raise fail(tr("{key} must be a string.").format(key="composition"))
        layout = data.get("layout", "modular")
        if layout not in LAYOUTS:
            raise fail(tr("layout must be one of {values}.").format(values=list(LAYOUTS)))
        restricted = []
        raw_restricted = data.get("restricted_imports", [])
        if not isinstance(raw_restricted, list):
            raise fail(tr("restricted_imports must be a list."))
        for item in raw_restricted:
            lists = ("libraries", "allowed_layers", "allowed_files")
            if (
                not isinstance(item, dict)
                or not isinstance(item.get("provider"), str)
                or not isinstance(item.get("scope"), str)
                or not item["scope"]
                or not all(
                    isinstance(item.get(key), list) and all(isinstance(entry, str) and entry for entry in item[key])
                    for key in lists
                )
                or not item["libraries"]
            ):
                raise fail(tr("each restricted_imports needs provider, scope, libraries, allowed_layers and allowed_files."))
            unknown = [layer for layer in item["allowed_layers"] if layer not in layers]
            if unknown:
                raise fail(tr("restricted_imports allows layers that do not exist: {unknown_list}.").format(unknown_list=', '.join(unknown)))
            restricted.append(
                RestrictedImport(
                    item["provider"],
                    tuple(item["libraries"]),
                    item["scope"].strip().strip("/"),
                    tuple(item["allowed_layers"]),
                    tuple(item["allowed_files"]),
                )
            )
        prefix = f"{root}/" if root else ""
        return cls(
            language=language,
            modules_root=prefix + paths["modules_root"],
            shared_root=prefix + paths["shared_root"],
            public_entry=entry.strip().strip("/") if "|" not in entry else entry.strip(),
            layers=layers,
            domain_forbidden_imports=tuple(forbidden),
            roles=roles,
            pure_layer=pure_layer,
            public_policy=policy,
            public_dirs=tuple(public_dirs),
            namespace_root=namespace_root,
            aliases={k: (v if v.endswith("/") or not v else v + "/") for k, v in aliases.items()},
            delegate=delegate,
            component=component,
            root=root,
            complementary=complementary,
            composition=composition,
            layout=layout,
            restricted_imports=tuple(
                RestrictedImport(r.provider, r.libraries, prefix + r.scope, r.allowed_layers, r.allowed_files)
                for r in restricted
            ),
        )


def load_rules(data: object) -> list[ArchitectureConfig]:
    """Every rule of an `architecture.json`: the `rules` list when it has one, else the file itself."""
    if isinstance(data, dict) and isinstance(data.get("rules"), list) and data["rules"]:
        version = data.get("schema_version")
        return [ArchitectureConfig.from_dict({"schema_version": version, **rule}) for rule in data["rules"]]
    return [ArchitectureConfig.from_dict(data)]


@dataclass(frozen=True)
class Violation:
    rule: str
    file: str
    line: int
    imported: str
    message: str

    def to_dict(self) -> dict[str, object]:
        return {
            "code": ARCHITECTURE_CODE,
            "rule": self.rule,
            "file": self.file,
            "line": self.line,
            "import": self.imported,
            "message": self.message,
        }

    def to_line(self) -> str:
        return tr("{code} {file}:{line} imports '{imported}': {message}").format(
            code=ARCHITECTURE_CODE, file=self.file, line=self.line, imported=self.imported, message=self.message
        )


@dataclass(frozen=True)
class ArchitectureReport:
    language: str
    modules: tuple[str, ...]
    checked_files: int
    violations: tuple[Violation, ...]
    skipped: tuple[str, ...] = ()
    delegate: str = ""
    # Notices that do not change the verdict, e.g. a file read without an AST.
    warnings: tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        return not self.violations


# --- where a file or an import target lives -------------------------------------------------


@dataclass(frozen=True)
class _Place:
    """A path inside the tree: `kind` is `module`, `shared` or `other`."""

    kind: str
    module: str | None = None
    layer: str | None = None  # the role of the first segment under the module, "" for the module's own files
    rest: tuple[str, ...] = ()  # the segments after the module (the layer first)


def _stem(segment: str) -> str:
    """`public.py` -> `public`, `pay.module.ts` -> `pay.module`; a directory such as `Pay.Api` keeps its dots."""
    for suffix in _ALL_SUFFIXES:
        if segment.endswith(suffix) and len(segment) > len(suffix):
            return segment[: -len(suffix)]
    return segment


def _role_of(config: ArchitectureConfig, module: str, segment: str) -> str | None:
    stem = _stem(segment)
    for role in config.layers:
        if stem in {_stem(item) for item in config.role_dirs(role, module)}:
            return role
    return None


def _locate(config: ArchitectureConfig, segments: tuple[str, ...], *, file: bool = False) -> _Place:
    """Where a path lives. A *file* directly in `modules_root` is not a module (only directories
    are); an *import* of `<modules_root>/<m>` does name the module."""
    modules_root = tuple(config.modules_root.split("/"))
    shared_root = tuple(config.shared_root.split("/"))
    if segments[: len(shared_root)] == shared_root:
        return _Place("shared")
    if config.layout == "layered":
        # One implicit module, the code root: a path is in a layer when its first folder there is one.
        if segments[: len(modules_root)] == modules_root and len(segments) > len(modules_root) + (1 if file else 0):
            rest = segments[len(modules_root):]
            layer = _role_of(config, "", rest[0])
            if layer is not None:
                return _Place("module", module=modules_root[-1], layer=layer, rest=rest)
        return _Place("other")
    if segments[: len(modules_root)] == modules_root and len(segments) > len(modules_root) + (1 if file else 0):
        module = segments[len(modules_root)]
        rest = segments[len(modules_root) + 1 :]
        layer = ""
        if rest:
            layer = _role_of(config, module, rest[0]) or _stem(rest[0])
        return _Place("module", module=module, layer=layer, rest=rest)
    return _Place("other")


def _is_public(config: ArchitectureConfig, module: str, rest: tuple[str, ...]) -> bool:
    """The module itself or what the rule calls its public contract; never one of its layers."""
    if config.public_policy == "none":
        return False
    if not rest:
        return True
    first = _stem(rest[0])
    if first in {_stem(item.replace("{m}", module).replace("{M}", module)) for item in config.public_dirs}:
        return True
    if config.public_policy == "root":
        return _role_of(config, module, rest[0]) is None
    return first in {_stem(item.replace("{m}", module).replace("{M}", module)) for item in config.public_entry.split("|")}


# Deno writes `npm:@supabase/supabase-js@2` and Dart `package:flutter/material.dart`: the library is what follows.
_RUNTIME_SCHEMES = ("npm:", "jsr:", "node:", "package:")


def _split(name: str) -> tuple[str, ...]:
    for scheme in _RUNTIME_SCHEMES:
        if name.startswith(scheme):
            name = name[len(scheme):]
            break
    return tuple(part for part in re.split(r"[./\\:]+", name) if part)


def _is_test_file(path: str) -> bool:
    parts = path.split("/")
    name = parts[-1]
    return bool(re.search(r"\.(test|spec)\.", name)) or any(part in ("__tests__", "tests", "e2e") for part in parts[:-1])


def _under(path: str, folder: str) -> bool:
    return path == folder or path.startswith(folder.rstrip("/") + "/")


def _restricted_violations(
    config: ArchitectureConfig, place: _Place, path: str, refs: Iterable[_Ref]
) -> list[Violation]:
    """Check provider adapters and the boundary between renderer and privileged code."""
    found: list[Violation] = []
    if _is_test_file(path):
        return found
    for restriction in config.restricted_imports:
        if not _under(path, restriction.scope):
            continue
        if place.kind == "module" and place.layer in restriction.allowed_layers:
            continue
        if place.kind == "shared" and {_stem(part) for part in path.split("/")[len(config.shared_root.split("/")):]} & set(
            restriction.allowed_files
        ):
            continue
        libraries = [_split(item) for item in restriction.libraries if not item.endswith("*")]
        prefixes = [item[:-1] for item in restriction.libraries if item.endswith("*")]
        for line, spelled, target, _top in refs:
            parts = _split(spelled)
            matches = any(parts[:len(lib)] == lib for lib in libraries if lib) or any(
                spelled.startswith(prefix) for prefix in prefixes
            )
            # A relative path or local alias can bypass the bridge just like a direct Node import.
            if restriction.provider == "Electron / Node":
                local = target[len(config.root_segments):] if target and target[:len(config.root_segments)] == config.root_segments else ()
                if not matches and local[:2] not in (("src", "main"), ("src", "preload")):
                    continue
                found.append(Violation(RULE_RESTRICTED, path, line, spelled,
                                       tr("Use the preload bridge instead of privileged renderer imports.")))
                continue
            if matches:
                if place.kind == "module":
                    where = tr("the layer '{layer}' of the module '{module}'").format(
                        layer=place.layer or tr("root"), module=place.module
                    )
                else:
                    where = "shared" if place.kind == "shared" else tr("this file")
                files = ", ".join(f"{config.shared_root}/{name}" for name in restriction.allowed_files)
                found.append(
                    Violation(
                        RULE_RESTRICTED, path, line, spelled,
                        tr((
                            "the {provider} SDK is only imported from the {allowed_layers_list} layer of a feature "
                            "or from the single client of shared ({files}), not from {where}"
                        )).format(provider=restriction.provider, allowed_layers_list=', '.join(restriction.allowed_layers), files=files, where=where),
                    )
                )
    return found


def _forbidden(config: ArchitectureConfig, top: str) -> bool:
    spelled = _split(top)
    for item in config.domain_forbidden_imports:
        if item.endswith("*"):  # `expo-*`: every package whose name starts with `expo-`
            if top.startswith(item[:-1]):
                return True
            continue
        lib = _split(item)
        if lib and spelled[: len(lib)] == lib:
            return True
    return False


# --- the check -----------------------------------------------------------------------------


def _parenthesized(text: str) -> str:
    """`(public.py)`; a text that already is a parenthesis (`(paquete raíz del módulo)`) is left alone."""
    return text if text.startswith("(") and text.endswith(")") else f"({text})"


def _violations_for_target(
    config: ArchitectureConfig,
    source: _Place,
    file: str,
    line: int,
    spelled: str,
    target_segments: tuple[str, ...] | None,
    top_package: str,
) -> list[Violation]:
    found: list[Violation] = []
    if source.layer == config.pure_layer and top_package and _forbidden(config, top_package):
        found.append(
            Violation(
                RULE_DOMAIN_FORBIDDEN, file, line, spelled,
                tr((
                    "{pure_layer} cannot import '{top_package}' (web framework, ORM or external client); the rule is "
                    "in domain_forbidden_imports of architecture.json"
                )).format(pure_layer=config.pure_layer, top_package=top_package),
            )
        )
    if target_segments is None:
        return found
    target = _locate(config, target_segments)
    if source.kind == "shared" and target.kind == "module":
        found.append(
            Violation(
                RULE_SHARED, file, line, spelled,
                tr("shared cannot import any layer (here, '{layer}')").format(layer=target.layer)
                if config.layout == "layered"
                else tr("shared cannot import any module (here, '{module}')").format(module=target.module),
            )
        )
    elif source.kind == "module" and target.kind == "module":
        if target.module != source.module:
            if config.public_policy == "none":
                found.append(
                    Violation(
                        RULE_CROSS_MODULE, file, line, spelled,
                        tr((
                            "the module '{module}' cannot import the module '{module2}': what they share goes in "
                            "{shared_root}"
                        )).format(module=source.module, module2=target.module, shared_root=config.shared_root),
                    )
                )
            elif not _is_public(config, target.module or "", target.rest):
                found.append(
                    Violation(
                        RULE_CROSS_MODULE, file, line, spelled,
                        tr((
                            "the module '{module}' can only import the public entry point {value} of the module "
                            "'{module2}', not its layer '{value2}'"
                        )).format(module=source.module, value=_parenthesized(config.public_entry.replace('{m}', target.module or '').replace('{M}', target.module or '')), module2=target.module, value2=target.layer or target.rest[0]),
                    )
                )
        elif source.layer in config.layers and target.layer in config.layers and target.layer != source.layer:
            if target.layer not in config.layers[source.layer]:
                allowed = ", ".join(config.layers[source.layer]) or tr("no layer")
                message = tr("the layer '{source}' cannot import the layer '{target}' (allowed: {allowed})").format(
                    source=source.layer, target=target.layer, allowed=allowed
                )
                if config.composition and target.layer in COMPOSITION_TARGET_LAYERS:
                    message += tr(". Where the composition goes: {composition}").format(composition=config.composition)
                found.append(Violation(RULE_LAYER, file, line, spelled, message))
    return found


def _init_violations(
    config: ArchitectureConfig, place: _Place, path: str, records: Iterable[_PyImport]
) -> list[Violation]:
    """The `__init__.py` at the root of a Python module may be empty or re-export only the
    module's own public entry. Anything else would let `from app.modules.pagos import Repo`
    reach an internal layer through the package, a back door around the public entry."""
    module_root = tuple(config.modules_root.split("/")) + (place.module or "",)
    public = module_root + (config.public_stem,)
    package = _python_package(path)
    root = config.root_segments
    message = tr("the __init__.py of the module '{module}' can only re-export its {public_entry}").format(module=place.module, public_entry=config.public_entry)
    found: list[Violation] = []
    for record in records:
        if record.plain:
            if (root + tuple(record.module.split(".")))[: len(public)] != public:
                found.append(Violation(RULE_INIT_REEXPORT, path, record.line, record.module, message))
            continue
        if record.level == 0 and record.module == "__future__":
            continue  # a compiler directive, not a re-export
        base, spelled, _top = _resolve_from(package, record.level, record.module, root)
        if base is not None:
            if tuple(base[: len(public)]) == public:
                continue  # from .public import x
            if tuple(base) == module_root and all(name == config.public_stem for name in record.names):
                continue  # from . import public
        found.append(Violation(RULE_INIT_REEXPORT, path, record.line, spelled, message))
    return found


def _dedupe(violations: Iterable[Violation]) -> list[Violation]:
    seen: set[tuple[str, int, str]] = set()
    unique: list[Violation] = []
    for item in violations:
        key = (item.file, item.line, item.rule)
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


def check_architecture(config: ArchitectureConfig, sources: Mapping[str, str]) -> ArchitectureReport:
    """`sources` maps a project-relative posix path to its text. Only files under `modules_root`
    and `shared_root` are expected; anything else is ignored."""
    if config.delegate:
        return ArchitectureReport(config.language, (), 0, (), (), delegate=config.delegate)
    violations: list[Violation] = []
    skipped: list[str] = []
    warnings: list[str] = []
    modules: set[str] = set()
    checked = 0
    # A Swift import names a module: the package's own modules are the folders that hold its sources.
    own_modules = frozenset(
        place.module for place in (_locate(config, tuple(p.split("/")), file=True) for p in sources)
        if place.kind == "module" and place.module
    ) | ({config.shared_root.rsplit("/", 1)[-1]} if config.language == "swift" else frozenset())
    for path in sorted(sources):
        place = _locate(config, tuple(path.split("/")), file=True)
        if place.kind == "other":
            # Outside the modules only the restricted libraries are judged (a route importing the BaaS SDK).
            if config.restricted_imports:
                violations.extend(_restricted_violations(config, place, path, list(_references(config, path, sources[path], own_modules))))
            continue
        if place.kind == "module" and place.module:
            modules.add(place.module)
        checked += 1
        records: list[_PyImport] = []
        if config.language == "python":
            records, by_lines = _python_records(path, sources[path])
            if by_lines:
                warnings.append(f"{path}: {_no_ast_warning()}")
            refs = list(_python_imports(records, _python_package(path), frozenset(config.layers), config.root_segments))
        else:
            refs = list(_references(config, path, sources[path], own_modules))
        for line, spelled, target_segments, top_package in refs:
            violations.extend(
                _violations_for_target(config, place, path, line, spelled, target_segments, top_package)
            )
        if config.restricted_imports:
            violations.extend(_restricted_violations(config, place, path, refs))
        if config.language == "python" and place.kind == "module" and place.rest == ("__init__.py",):
            violations.extend(_init_violations(config, place, path, records))
    return ArchitectureReport(
        language=config.language,
        modules=tuple(sorted(modules)),
        checked_files=checked,
        violations=tuple(_dedupe(violations)),
        skipped=tuple(skipped),
        warnings=tuple(warnings),
    )


# (line, spelled import, segments of the target inside the project or None, name for the forbidden-library rule)
_Ref = tuple[int, str, "tuple[str, ...] | None", str]


def _references(
    config: ArchitectureConfig, path: str, text: str, own_modules: frozenset[str] = frozenset()
) -> Iterable[_Ref]:
    language = config.language
    if language == "python":
        records, _by_lines = _python_records(path, text)
        return _python_imports(records, _python_package(path), frozenset(config.layers), config.root_segments)
    if language == "typescript":
        return _typescript_imports(path, _script_text(path, text), config.aliases, config.root_segments)
    if language == "go":
        return _go_imports(config, path, text)
    if language in ("java", "kotlin"):
        return _jvm_imports(config, path, text)
    if language == "csharp":
        return _csharp_refs(config, path, text)
    if language == "rust":
        return _rust_uses(config, path, text)
    if language == "php":
        return _php_uses(config, path, text)
    if language == "dart":
        return _dart_imports(config, path, text)
    if language == "swift":
        return _swift_imports(config, path, text, own_modules)
    return ()


# --- comments -------------------------------------------------------------------------------

_BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
_LINE_COMMENT = re.compile(r"(^|[\s;{}()])//[^\n]*")


def _strip_c_comments(text: str) -> str:
    text = _BLOCK_COMMENT.sub(lambda m: "\n" * m.group(0).count("\n"), text)
    return _LINE_COMMENT.sub(lambda m: m.group(1), text)


def _line_of(text: str, index: int) -> int:
    return text.count("\n", 0, index) + 1


# --- Python ---------------------------------------------------------------------------------


def _python_package(path: str) -> list[str]:
    """The package a file belongs to, as dotted-name parts from the project root."""
    parts = path[: -len(".py")].split("/")
    return parts[:-1]  # `pkg/__init__.py` and `pkg/mod.py` both live in `pkg`


@dataclass(frozen=True)
class _PyImport:
    """One import statement: `import a.b` (plain) or `from <dots><module> import <names>`."""

    line: int
    level: int
    module: str
    names: tuple[str, ...]
    plain: bool = False


def _no_ast_warning() -> str:
    return tr("read without AST: syntax newer than the Python of Rapid OS (3.{minor})").format(minor=sys.version_info.minor)


_TRIPLE_QUOTED = re.compile(r"(\"\"\"|\'\'\').*?\1", re.DOTALL)
_PY_FROM = re.compile(
    r"^[ \t]*from[ \t]+(\.*)([\w.]*)[ \t]*\bimport\b[ \t]*(\([^)]*\)|(?:\\\n|[^\n])*)", re.MULTILINE
)
_PY_IMPORT = re.compile(r"^[ \t]*import[ \t]+((?:\\\n|[^\n;])*)", re.MULTILINE)


def _python_records(path: str, text: str) -> "tuple[list[_PyImport], bool]":
    """Every import of a Python file and whether they were read without an AST.

    The project may use a newer Python than the one running Rapid OS (`except A, B:` from PEP 758),
    so a `SyntaxError` is not invalid code: the imports are then read line by line."""
    try:
        tree = ast.parse(text, filename=path)
    except (SyntaxError, ValueError):
        return _python_records_by_lines(text), True
    records: list[_PyImport] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                records.append(_PyImport(node.lineno, 0, alias.name, (), plain=True))
        elif isinstance(node, ast.ImportFrom):
            records.append(_PyImport(node.lineno, node.level, node.module or "", tuple(a.name for a in node.names)))
    return records, False


def _python_records_by_lines(text: str) -> list[_PyImport]:
    """`import` / `from ... import` statements, with parenthesized and backslash-continued lists."""
    blank = _TRIPLE_QUOTED.sub(lambda m: "\n" * m.group(0).count("\n"), text)
    records: list[_PyImport] = []

    def names_of(raw: str) -> list[str]:
        raw = re.sub(r"#[^\n]*", "", raw).replace("\\\n", " ").strip().strip("()")
        return [item.split()[0] for item in raw.split(",") if item.split() and item.split()[0] != "*"]

    for match in _PY_FROM.finditer(blank):
        line = _line_of(blank, match.start())
        records.append(_PyImport(line, len(match.group(1)), match.group(2), tuple(names_of(match.group(3)))))
    for match in _PY_IMPORT.finditer(blank):
        line = _line_of(blank, match.start())
        for name in names_of(match.group(1)):
            records.append(_PyImport(line, 0, name, (), plain=True))
    return sorted(records, key=lambda record: record.line)


def _resolve_from(
    package: list[str], level: int, module: str, root: tuple[str, ...] = ()
) -> "tuple[list[str] | None, str, str]":
    """(dotted parts of the module a `from` imports from, as spelled, top-level library name).

    The parts are None when a relative import climbs out of the project. An absolute import is
    written from the component's root (`app.modules...`), so `root` is put in front of it."""
    if level:
        if level - 1 > len(package):
            return None, "." * level + module, ""
        base = package[: len(package) - (level - 1)] + (module.split(".") if module else [])
        # A relative import is never a library.
        return base, "." * level + module, ""
    parts = module.split(".") if module else []
    return list(root) + parts, module, parts[0] if parts else ""


def _python_imports(
    records: Iterable[_PyImport], package: list[str], layer_names: frozenset[str], root: tuple[str, ...] = ()
) -> Iterable[_Ref]:
    """Every import of a Python file, absolute or relative, resolved from the project root.

    `from pkg import name` may bring an attribute or a submodule: the submodule is looked at
    only when `name` is one of the layers (`from app.modules.pagos import infrastructure`),
    because that is the case the rule is about and an attribute may be a re-export.
    """
    for record in records:
        if record.plain:
            parts = record.module.split(".")
            yield record.line, record.module, root + tuple(parts), parts[0]
            continue
        base, spelled, top = _resolve_from(package, record.level, record.module, root)
        if base is None:
            continue  # climbs out of the project: not ours to judge
        yield record.line, spelled, tuple(base), top
        for name in record.names:
            if name in layer_names:
                joined = spelled if spelled.endswith(".") or not spelled else spelled + "."
                yield record.line, f"{joined}{name}", tuple(base) + (name,), top


# --- TypeScript / JavaScript (and the script of .vue, .svelte and .astro) --------------------

_TS_IMPORT_PATTERNS = (
    re.compile(r"""\b(?:import|export)\b[^;'"]*?\bfrom\s*['"]([^'"\n]+)['"]""", re.DOTALL),
    re.compile(r"""\bimport\s*['"]([^'"\n]+)['"]"""),
    re.compile(r"""\bimport\s*\(\s*['"]([^'"\n]+)['"]\s*\)"""),
    re.compile(r"""\brequire\s*\(\s*['"]([^'"\n]+)['"]\s*\)"""),
)
_TS_EXTENSIONS = (".d.ts", ".tsx", ".ts", ".jsx", ".js", ".mjs", ".cjs", ".vue", ".svelte", ".astro")
_SCRIPT_BLOCK = re.compile(r"<script\b[^>]*>(.*?)</script>", re.DOTALL | re.IGNORECASE)
_ASTRO_FRONTMATTER = re.compile(r"\A\s*---[ \t]*\n(.*?)\n---", re.DOTALL)


def _script_text(path: str, text: str) -> str:
    """For a single-file component only the code inside `<script>` (and an Astro frontmatter) counts.

    Every other character becomes blank but newlines stay, so a line number is still the file's."""
    if not path.endswith((".vue", ".svelte", ".astro")):
        return text
    ranges = [(m.start(1), m.end(1)) for m in _SCRIPT_BLOCK.finditer(text)]
    if path.endswith(".astro"):
        front = _ASTRO_FRONTMATTER.match(text)
        if front is not None:
            ranges.append((front.start(1), front.end(1)))
    ranges.sort()
    out: list[str] = []
    cursor = 0
    for start, end in ranges:
        out.append("\n" * text.count("\n", cursor, start))
        out.append(text[start:end])
        cursor = end
    out.append("\n" * text.count("\n", cursor))
    return "".join(out)


def _ts_target(
    path: str, spec: str, aliases: Mapping[str, str], root: tuple[str, ...] = ()
) -> tuple[tuple[str, ...] | None, str]:
    """(segments of the target inside the project or None, top-level package for the domain rule).

    An alias or a bare `src/...` path is written from the component's root, which is put in front."""
    if spec.startswith("."):
        resolved = posixpath.normpath(posixpath.join(posixpath.dirname(path), spec))
        if resolved.startswith(".."):
            return None, spec
        return _ts_segments(resolved), spec
    for prefix, folder in aliases.items():
        if prefix and spec.startswith(prefix):
            return root + _ts_segments(folder + spec[len(prefix):]), spec
    first = spec.split("/")[0]
    if first in ("src", "app", "server"):
        return root + _ts_segments(spec), spec
    return None, spec


def _ts_segments(resolved: str) -> tuple[str, ...]:
    for extension in _TS_EXTENSIONS:
        if resolved.endswith(extension):
            resolved = resolved[: -len(extension)]
            break
    return tuple(part for part in resolved.split("/") if part and part != ".")


def _typescript_imports(
    path: str, text: str, aliases: Mapping[str, str], root: tuple[str, ...] = ()
) -> Iterable[_Ref]:
    clean = _strip_c_comments(text)
    for pattern in _TS_IMPORT_PATTERNS:
        for match in pattern.finditer(clean):
            spec = match.group(1)
            line = _line_of(clean, match.start(1))
            segments, top = _ts_target(path, spec, aliases, root)
            yield line, spec, segments, top


# --- Go ---------------------------------------------------------------------------------------

_GO_BLOCK = re.compile(r"\bimport\s*\((.*?)\)", re.DOTALL)
_GO_SINGLE = re.compile(r"""^[ \t]*import[ \t]+(?:[\w.]+[ \t]+)?"([^"\n]+)\"""", re.MULTILINE)
_GO_SPEC = re.compile(r"""^[ \t]*(?:[\w.]+[ \t]+)?"([^"\n]+)\"""", re.MULTILINE)


def _go_imports(config: ArchitectureConfig, path: str, text: str) -> Iterable[_Ref]:
    if path.endswith("_test.go"):
        return
    clean = _strip_c_comments(text)
    specs: list[tuple[int, str]] = []
    for block in _GO_BLOCK.finditer(clean):
        for item in _GO_SPEC.finditer(block.group(1)):
            specs.append((_line_of(clean, block.start(1) + item.start(1)), item.group(1)))
    for item in _GO_SINGLE.finditer(clean):
        specs.append((_line_of(clean, item.start(1)), item.group(1)))
    marker = config.relative_modules_root
    for line, spec in sorted(specs):
        parts = tuple(spec.split("/"))
        target = None
        for index in range(len(parts) - len(marker) + 1):
            if parts[index : index + len(marker)] == marker:
                target = config.root_segments + parts[index:]
                break
        yield line, spec, target, spec


# --- Java and Kotlin -------------------------------------------------------------------------

_JVM_IMPORT = re.compile(r"^[ \t]*import[ \t]+(?:static[ \t]+)?([\w.]+?)(?:\.\*)?(?:[ \t]+as[ \t]+\w+)?[ \t]*;?[ \t]*$", re.MULTILINE)


def _jvm_imports(config: ArchitectureConfig, path: str, text: str) -> Iterable[_Ref]:
    clean = _strip_c_comments(text)
    package = tuple(config.namespace_root.split(".")) if config.namespace_root else ()
    modules_root = tuple(config.modules_root.split("/"))
    for match in _JVM_IMPORT.finditer(clean):
        spec = match.group(1)
        parts = tuple(spec.split("."))
        target = None
        if package and parts[: len(package)] == package:
            target = modules_root + parts[len(package):]
        yield _line_of(clean, match.start(1)), spec, target, spec


# --- Dart -------------------------------------------------------------------------------------

# `import 'package:app/features/auth/auth.dart' as auth;`, `export 'src/x.dart';`, also `import 'a.dart' if (...) 'b.dart';`
# (the first URI counts). `part` files belong to the library that names them, so they are no dependency.
_DART_DIRECTIVE = re.compile(r"""^[ \t]*(?:import|export)[ \t]+(['"])([^'"\n]+)\1""", re.MULTILINE)


def _dart_imports(config: ArchitectureConfig, path: str, text: str) -> Iterable[_Ref]:
    """`package:<app>/<rest>` is `lib/<rest>` of the app; a relative URI is resolved against the file's folder.

    The app's package is `namespace_root` (the `name` of pubspec.yaml). Without it, a `package:` URI whose path
    starts with the modules or shared folder under `lib/` is taken as the app's own."""
    clean = _strip_c_comments(text)
    lib = config.root_segments + ("lib",)
    own_roots = [
        tuple(folder.split("/"))[len(lib):]
        for folder in (config.modules_root, config.shared_root)
        if tuple(folder.split("/"))[: len(lib)] == lib
    ]
    for match in _DART_DIRECTIVE.finditer(clean):
        spec = match.group(2)
        line = _line_of(clean, match.start(2))
        target = None
        if spec.startswith("package:"):
            name, _, rest = spec[len("package:"):].partition("/")
            parts = tuple(part for part in rest.split("/") if part)
            if config.namespace_root:
                own = name == config.namespace_root
            else:
                own = any(root and parts[: len(root)] == root for root in own_roots)
            if own:
                target = lib + parts
        elif ":" not in spec:  # `dart:io` is the SDK; anything else without a scheme is relative
            resolved = posixpath.normpath(posixpath.join(posixpath.dirname(path), spec))
            if not resolved.startswith(".."):
                target = tuple(part for part in resolved.split("/") if part and part != ".")
        yield line, spec, target, spec


# --- Swift ------------------------------------------------------------------------------------

# `import SwiftUI`, `@testable import Cart`, `@preconcurrency import Foo`, `import struct Cart.Item`, `import Cart.Sub`.
_SWIFT_IMPORT = re.compile(
    r"^[ \t]*(?:@\w+(?:\([^)\n]*\))?[ \t]+)*import[ \t]+"
    r"(?:(?:typealias|struct|class|enum|protocol|let|var|func)[ \t]+)?([A-Za-z_][\w.]*)",
    re.MULTILINE,
)


def _swift_imports(config: ArchitectureConfig, path: str, text: str, own_modules: frozenset[str]) -> Iterable[_Ref]:
    """An import names a whole module: one of the package's own targets (a folder under `modules_root`, or the
    shared one) or a library. Layers inside a target cannot be told apart from an import."""
    clean = _strip_c_comments(text)
    modules_root = tuple(config.modules_root.split("/"))
    for match in _SWIFT_IMPORT.finditer(clean):
        spec = match.group(1)
        module = spec.split(".")[0]
        target = modules_root + (module,) if module in own_modules else None
        yield _line_of(clean, match.start(1)), spec, target, spec


# --- C# -----------------------------------------------------------------------------------------

_CS_USING = re.compile(r"^[ \t]*(?:global[ \t]+)?using[ \t]+(?!static\b)(?:\w+[ \t]*=[ \t]*)?([\w.]+)[ \t]*;", re.MULTILINE)
_CS_PROJECT_REF = re.compile(r"""<ProjectReference\b[^>]*\bInclude\s*=\s*"([^"]+)\"""", re.IGNORECASE)
_CS_PACKAGE_REF = re.compile(r"""<PackageReference\b[^>]*\bInclude\s*=\s*"([^"]+)\"""", re.IGNORECASE)


def _csharp_refs(config: ArchitectureConfig, path: str, text: str) -> Iterable[_Ref]:
    modules_root = tuple(config.modules_root.split("/"))
    if path.endswith(".csproj"):
        for match in _CS_PROJECT_REF.finditer(text):
            spec = match.group(1).replace("\\", "/")
            resolved = posixpath.normpath(posixpath.join(posixpath.dirname(path), spec))
            if resolved.startswith(".."):
                continue
            project_dir = posixpath.dirname(resolved)
            yield _line_of(text, match.start(1)), spec, tuple(p for p in project_dir.split("/") if p), ""
        for match in _CS_PACKAGE_REF.finditer(text):
            yield _line_of(text, match.start(1)), match.group(1), None, match.group(1)
        return
    clean = _strip_c_comments(text)
    root = config.namespace_root
    for match in _CS_USING.finditer(clean):
        spec = match.group(1)
        parts = spec.split(".")
        target = None
        if root and parts[0] == root and len(parts) > 1:
            module = parts[1]
            tail = (f"{module}.{parts[2]}",) + tuple(parts[3:]) if len(parts) > 2 else ()
            target = modules_root + (module,) + tail
        yield _line_of(clean, match.start(1)), spec, target, spec


# --- Rust -------------------------------------------------------------------------------------

_RUST_USE = re.compile(r"\buse\s+([^;]+);", re.DOTALL)


def _rust_expand(path: str) -> list[str]:
    """`a::{b, c::{d, e}}` -> `a::b`, `a::c::d`, `a::c::e`; `as` renames and `*` are dropped."""
    path = path.strip()
    if "{" not in path:
        path = re.sub(r"\s+as\s+\w+$", "", path)
        return [path[: -len("::*")] if path.endswith("::*") else path]
    head, _, rest = path.partition("{")
    rest = rest[: rest.rindex("}")]
    items: list[str] = []
    depth = 0
    current = ""
    for char in rest:
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
        if char == "," and depth == 0:
            items.append(current)
            current = ""
        else:
            current += char
    items.append(current)
    base = head.rstrip(":")
    expanded: list[str] = []
    for item in items:
        item = item.strip()
        if not item:
            continue
        if item == "self":
            expanded.append(base)
            continue
        for sub in _rust_expand(item):
            expanded.append(f"{base}::{sub}" if base else sub)
    return expanded


def _rust_uses(config: ArchitectureConfig, path: str, text: str) -> Iterable[_Ref]:
    clean = _strip_c_comments(text)
    current = tuple(part for part in path[: -len(".rs")].split("/") if part)
    if current and current[-1] == "mod":
        current = current[:-1]
    crate_root = config.root_segments + ("src",)
    for match in _RUST_USE.finditer(clean):
        body = " ".join(match.group(1).split())
        line = _line_of(clean, match.start(1))
        for spelled in _rust_expand(body):
            parts = [p for p in spelled.split("::") if p]
            if not parts:
                continue
            if parts[0] == "crate":
                target = crate_root + tuple(parts[1:])
            elif parts[0] == "super":
                base = list(current)
                rest = list(parts)
                while rest and rest[0] == "super":
                    rest.pop(0)
                    if base:
                        base.pop()
                target = tuple(base) + tuple(rest)
            elif parts[0] == "self":
                target = current + tuple(parts[1:])
            else:
                yield line, spelled, None, spelled.replace("::", "/")
                continue
            yield line, spelled, target, ""


# --- PHP --------------------------------------------------------------------------------------

_PHP_USE = re.compile(r"^[ \t]*use[ \t]+(?:function[ \t]+|const[ \t]+)?([\\\w]+?)(?:\\\{[^}]*\})?(?:[ \t]+as[ \t]+\w+)?[ \t]*;", re.MULTILINE)


def _php_uses(config: ArchitectureConfig, path: str, text: str) -> Iterable[_Ref]:
    clean = _strip_c_comments(text)
    root = config.namespace_root
    for match in _PHP_USE.finditer(clean):
        spec = match.group(1).strip("\\")
        parts = spec.split("\\")
        target = None
        if root and parts[0] == root:
            target = config.root_segments + ("app",) + tuple(parts[1:])
        yield _line_of(clean, match.start(1)), spec, target, spec


# --- the text the agent reads ---------------------------------------------------------------


def canonical_table(spec: RuleSpec, root: str = "") -> str:
    """A table that maps the names of the stack's language to the canonical responsibilities."""
    rows = ["| Name in this stack | Canonical responsibility |", "|---|---|"]
    for role in spec.layers or BACKEND_LAYERS:
        names = spec.roles.get(role) or (role,)
        shown = " or ".join(f"`{n}`" for n in names)
        rows.append(f"| {shown} | {CANONICAL.get(role, role)} |")
    contract = spec.public_contract
    rows.append(f"| {_code(contract)} | {CANONICAL['contract']} |")
    return "\n".join(rows)


def _code(text: str) -> str:
    """A file or folder in code style; a sentence (the root package of a module...) as it is."""
    return text if " " in text else f"`{text}`"


def _layer_bullets(spec: RuleSpec) -> list[str]:
    bullets = []
    for role in spec.layers or BACKEND_LAYERS:
        names = spec.roles.get(role) or (role,)
        shown = " or ".join(f"`{n}`" if _stem(n) != n else f"`{n}/`" for n in names)
        bullets.append(f"- {shown}: {ROLE_TEXT.get(role, role)}.")
    bullets.append(f"- **A single public entry** ({_code(spec.public_contract)}): the only thing other modules may use.")
    return bullets


def render_architecture_markdown(template: str, items: list[tuple[str, str, RuleSpec, str]]) -> str:
    """`architecture.md`: the language-neutral rule of the template, then the structure of each
    stack with its own names and a table that maps them to the canonical responsibilities."""
    heading = "## Structure per stack"
    head = template.split(heading)[0].rstrip("\n")
    blocks = [head, "", heading, ""]
    for component, stack_id, spec, root in items:
        where = f" (in `{root}/`)" if root else ""
        blocks += [f"### {stack_id} — {component}{where}", "", "```text", spec.tree.rstrip("\n"), "```", ""]
        if spec.layout == "layered":
            blocks += [
                f"Layers in `{(root + '/' if root else '') + spec.module_pattern.lstrip('/')}`, once and without modules:",
                "",
                *_layer_bullets(spec)[:-1],
                "",
            ]
            continue
        blocks += [
            f"Modules in `{(root + '/' if root else '') + spec.module_pattern.lstrip('/')}`; public contract: {spec.public_contract}.",
            "",
            "Each module has:",
            "",
            *_layer_bullets(spec),
            "",
            canonical_table(spec, root),
            "",
        ]
        if spec.notes:
            blocks += [spec.notes, ""]
        if spec.complementary:
            blocks += [f"Complementary test (the gate is still `rapid arch check`): {spec.complementary}.", ""]
    tail = template.split(heading, 1)[1] if heading in template else ""
    verification = tail[tail.find("\n## Verification"):] if "\n## Verification" in tail else ""
    return "\n".join(blocks).rstrip("\n") + "\n" + verification
