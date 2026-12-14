"""The modular-monolith rule in the idiom of each stack. Pure data: no I/O.

The responsibilities never change: an entry (HTTP, events), an application (use cases and ports),
a domain (rules without a framework), an infrastructure (persistence and adapters) and the public
contract of the module. What changes between stacks is the name of the folder or package that
holds each one and the mechanism that makes the contract public. Each profile below gives the
machine-readable rule (`architecture.json`) and the text the agent reads (`architecture.md`).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Iterable, Mapping

BACKEND_LAYERS: Mapping[str, list[str]] = {
    "api": ["application", "domain"],
    "application": ["domain"],
    "domain": [],
    "infrastructure": ["application", "domain"],
}
FRONTEND_LAYERS: Mapping[str, list[str]] = {
    "ui": ["state", "model"],
    "state": ["data-access", "model"],
    "data-access": ["model"],
    "model": [],
}
CANONICAL = {
    "api": "Entry (HTTP, events)",
    "application": "Application (use cases and ports)",
    "domain": "Domain (rules without a framework)",
    "infrastructure": "Infrastructure (persistence and adapters)",
    "contract": "Public contract of the module",
    "ui": "Interface (components)",
    "state": "State of the feature",
    "data-access": "Data access (API calls)",
    "model": "Model (types and presentation rules)",
}
ROLE_TEXT = {
    "api": "entry: HTTP, events and input and output schemas",
    "application": "use cases; the ports live here if the module is hexagonal",
    "domain": "entities, rules and invariants, with no web framework or ORM",
    "infrastructure": "repositories, ORM and adapters of external systems",
    "ui": "components of the feature",
    "state": "state of the feature",
    "data-access": "API calls",
    "model": "types and presentation rules, with no UI framework",
}
PYTHON_INIT_NOTE = (
    "The `__init__.py` of a module is empty or only re-exports from its `public.py`; it never imports from `api`, "
    "`application`, `domain` or `infrastructure`. Otherwise, importing the module's package would be a back door to its layers."
)
BACKEND_ROLES = ("api", "application", "domain", "infrastructure")
FRONTEND_ROLES = ("ui", "state", "data-access", "model")

PY_FORBIDDEN = ["fastapi", "sqlalchemy", "starlette", "httpx"]
DJANGO_FORBIDDEN = ["django", "rest_framework"]
TS_FORBIDDEN = ["next", "react", "express", "@prisma/client"]
NEST_FORBIDDEN = ["@nestjs", "typeorm", "@prisma/client", "drizzle-orm", "kysely", "express"]
FASTIFY_FORBIDDEN = ["fastify", "@fastify", "@prisma/client", "drizzle-orm", "kysely", "pg"]
HONO_FORBIDDEN = ["hono", "@hono", "@prisma/client", "drizzle-orm", "kysely", "pg", "mysql2"]
GO_FORBIDDEN = ["net/http", "database/sql", "gorm.io", "github.com/gin-gonic"]
RUST_FORBIDDEN = ["axum", "sqlx", "diesel", "tokio_postgres", "tower"]
JAVA_FORBIDDEN = ["org.springframework", "jakarta.persistence", "jakarta.servlet", "javax.persistence"]
CSHARP_FORBIDDEN = ["Microsoft.AspNetCore", "Microsoft.EntityFrameworkCore", "Npgsql"]
PHP_FORBIDDEN = ["Illuminate", "Symfony\\Component\\HttpFoundation"]
UI_FORBIDDEN = ["react", "react-dom", "vue", "svelte", "@angular/core", "next", "nuxt", "@sveltejs/kit", "astro"]
# A trailing `*` matches every package that starts with the text before it (`expo-*`: expo-camera...).
EXPO_FORBIDDEN = ["react", "react-native", "expo", "expo-*", "@expo/*", "@react-navigation/*"]
# model/ of a Flutter feature is plain Dart: no widgets, no engine, no I/O and no HTTP client.
FLUTTER_FORBIDDEN = ["flutter", "dart:ui", "dart:io", "http", "dio"]
# Effective Dart names folders lowercase_with_underscores: the data-access layer lives in data/.
FLUTTER_ROLE_DIRS = {"ui": ("ui",), "state": ("state",), "data-access": ("data",), "model": ("model",)}
# Android's architecture guide: the UI layer depends on the (optional) domain layer and on the data layer, and
# the domain layer on the data layer. The data layer is called data-access, like in the other clients.
ANDROID_LAYERS: Mapping[str, list[str]] = {"ui": ["domain", "data-access"], "domain": ["data-access"], "data-access": []}
ANDROID_ROLE_DIRS = {"ui": ("ui",), "domain": ("domain",), "data-access": ("data",)}
# The use cases of domain/ are plain Kotlin: no Android framework, no UI toolkit, no HTTP client or database.
# Model/ of a Swift feature holds plain types: no UI framework.
SWIFT_FORBIDDEN = ["SwiftUI", "UIKit", "AppKit"]
SWIFT_ROLE_DIRS = {"ui": ("Views",), "state": ("State",), "data-access": ("Data",), "model": ("Model",)}
ANDROID_FORBIDDEN = ["android", "androidx.compose", "androidx.lifecycle", "androidx.room", "retrofit2", "okhttp3"]


@dataclass(frozen=True)
class RuleSpec:
    """One rule of `architecture.json` plus the text that explains it."""

    component: str  # backend | frontend | mobile
    language: str
    modules_root: str
    shared_root: str
    public_entry: str
    roles: Mapping[str, tuple[str, ...]]
    forbidden: tuple[str, ...]
    tree: str
    module_pattern: str
    public_contract: str
    layers: Mapping[str, list[str]] = None  # type: ignore[assignment]
    pure_layer: str = "domain"
    public_policy: str = "entry"
    public_dirs: tuple[str, ...] = ()
    namespace_root: str = ""
    aliases: Mapping[str, str] = None  # type: ignore[assignment]
    delegate: str = ""
    complementary: str = ""
    notes: str = ""
    # Where the dependencies are assembled in this stack, said when the entry layer reaches for infrastructure.
    composition: str = ""
    # Libraries only some places may import (the BaaS SDK): [{provider, libraries, scope, allowed_layers, allowed_files}].
    restricted: tuple[Mapping[str, object], ...] = ()
    # `modular`: one folder per module under `modules_root`, each with the layers. `layered`: the layers
    # sit directly under `modules_root`, with no modules (the start of a `prototype`).
    layout: str = "modular"

    def to_dict(self, root: str = "") -> dict:
        data: dict = {
            "language": self.language,
            "component": self.component,
            "modules_root": self.modules_root,
            "shared_root": self.shared_root,
            "public_entry": self.public_entry,
            "module_pattern": self.module_pattern,
            "public_contract": self.public_contract,
            "public_policy": self.public_policy,
            "layers": {k: list(v) for k, v in (self.layers or BACKEND_LAYERS).items()},
            "roles": {k: (v[0] if len(v) == 1 else list(v)) for k, v in self.roles.items()},
            "domain_forbidden_imports": list(self.forbidden),
        }
        if self.pure_layer != "domain":
            data["pure_layer"] = self.pure_layer
        if self.public_dirs:
            data["public_dirs"] = list(self.public_dirs)
        if self.namespace_root:
            data["namespace_root"] = self.namespace_root
        if self.aliases:
            data["aliases"] = dict(self.aliases)
        if self.delegate:
            data["delegate"] = self.delegate
        if self.complementary:
            data["complementary"] = self.complementary
        if self.composition:
            data["composition"] = self.composition
        if self.restricted:
            data["restricted_imports"] = [
                {k: (list(v) if isinstance(v, (list, tuple)) else v) for k, v in item.items()} for item in self.restricted
            ]
        if self.layout != "modular":
            # Only a layered rule says it: a modular architecture.json (and its digest) stays as it was.
            data["layout"] = self.layout
        if root:
            data["root"] = root
        return data


def _roles(api, application, domain, infrastructure) -> dict[str, tuple[str, ...]]:
    def one(value):
        return (value,) if isinstance(value, str) else tuple(value)

    return {
        "api": one(api),
        "application": one(application),
        "domain": one(domain),
        "infrastructure": one(infrastructure),
    }


FRONTEND_ROLE_DIRS = {"ui": ("ui",), "state": ("state",), "data-access": ("data-access",), "model": ("model",)}


def _feature_rule(
    features: str,
    shared: str,
    aliases: Mapping[str, str],
    extra_tree: str = "",
    notes: str = "",
    component: str = "frontend",
    forbidden: Iterable[str] = UI_FORBIDDEN,
) -> RuleSpec:
    base = features.rsplit("/", 1)[0]
    tree = (
        f"{base}/\n"
        f"  shared/                      # minimal components and utilities, importing no feature\n"
        f"  features/\n"
        f"    <f>/\n"
        f"      index.ts                 # the feature's single public entry\n"
        f"      ui/                      # components\n"
        f"      state/                   # state\n"
        f"      data-access/             # API calls\n"
        f"      model/                   # types and presentation rules\n"
    ) + extra_tree
    return RuleSpec(
        component=component, language="typescript", modules_root=features, shared_root=shared,
        public_entry="index.ts", roles=FRONTEND_ROLE_DIRS, forbidden=tuple(forbidden),
        tree=tree, module_pattern=f"{features}/<f>/", public_contract="index.ts",
        layers=FRONTEND_LAYERS, pure_layer="model", aliases=aliases, notes=notes,
    )


def _ts_modules(root: str, shared: str, forbidden, api_dir="api", tree_extra="", public="index.ts", language="typescript") -> RuleSpec:
    tree = (
        f"{root.rsplit('/', 1)[0]}/\n"
        f"  shared/                      # configuration, DB client, base errors\n"
        f"  modules/\n"
        f"    <m>/\n"
        f"      {public.replace('{m}', '<m>'):<24} # the module's single public entry\n"
        f"      {api_dir}/\n"
        f"      application/             # use cases (and ports if hexagonal)\n"
        f"      domain/                  # entities, rules, invariants\n"
        f"      infrastructure/          # repositories, ORM, adapters\n"
    ) + tree_extra
    return RuleSpec(
        component="backend", language=language, modules_root=root, shared_root=shared, public_entry=public,
        roles=_roles(api_dir, "application", "domain", "infrastructure"), forbidden=tuple(forbidden),
        tree=tree, module_pattern=f"{root}/<m>/", public_contract=public.replace("{m}", "<m>"),
        aliases={"@/": "src/"},
    )


PYTHON_TREE = """app/
  main.py                      # composition: creates the app and wires the modules
  shared/                      # configuration, DB session, base errors
  modules/
    <m>/
      public.py                # the module's single public entry
      api/                     # routes and schemas
      application/             # use cases (and ports if hexagonal)
      domain/                  # entities, rules, invariants
      infrastructure/          # repositories, ORM, adapters
"""

DJANGO_TREE = """manage.py
config/                        # settings and urls: the composition
apps/
  shared/                      # minimal utilities, importing no business app
  <m>/                         # one Django app per module
    public.py                  # the app's single public entry
    api/                       # views and serializers
    services/                  # use cases
    domain/                    # pure rules, without Django
    models.py                  # ORM: infrastructure
"""

GO_TREE = """cmd/<app>/main.go             # composition
internal/                      # the compiler forbids importing internal/ from outside the Go module
  shared/                      # configuration and minimal utilities
  <m>/
    <m>.go                     # root package of the module = public contract (exported identifiers)
    http/                      # entry: handlers and routes
    app/                       # use cases (and ports)
    domain/                    # entities and rules, without net/http or database/sql
    store/                     # persistence and adapters (it can also be called adapters/)
"""

RUST_TREE = """src/
  main.rs                      # composition: creates the router and wires the modules
  shared/                      # configuration and base errors
  modules/
    mod.rs
    <m>/
      mod.rs                   # `pub use` = public contract; the rest is pub(crate)
      routes.rs                # entry
      application.rs           # use cases (and ports)
      domain.rs                # entities and rules
      infra.rs                 # persistence and adapters
"""

RAILS_TREE = """packs/
  <m>/                         # one packwerk pack per module
    package.yml                # enforce_dependencies: true
    app/
      controllers/             # entry
      use_cases/               # use cases
      domain/                  # POROs: rules without Rails
      models/                  # Active Record: infrastructure
      public/                  # public contract of the pack
"""

DOTNET_TREE = """src/
  Host/                        # composition: Program.cs
  Shared/                      # minimal utilities
  Modules/
    <M>/
      <M>.Api/                 # entry
      <M>.Application/         # use cases (and ports)
      <M>.Domain/              # entities and rules
      <M>.Infrastructure/      # EF Core and adapters
      <M>.Contracts/           # public contract of the module
"""

JAVA_TREE = """src/main/{lang}/com/example/app/    # replace com.example.app with your organization and app
  shared/                      # configuration and minimal utilities
  <m>/                         # package of the module: its public types are the contract (Spring Modulith)
    web/                       # entry: controllers
    application/               # use cases (and ports)
    domain/                    # entities and rules
    infrastructure/            # persistence and adapters
"""

LARAVEL_TREE = """app/
  Shared/                      # minimal utilities
  Modules/
    <M>/
      <M>ServiceProvider.php   # one ServiceProvider per module
      Http/                    # entry: controllers and requests
      Application/             # use cases (and ports)
      Domain/                  # entities and rules
      Infrastructure/          # Eloquent and adapters
      Contracts/               # public contract of the module
"""


def _spring(lang: str) -> RuleSpec:
    root = f"src/main/{lang}/com/example/app"
    return RuleSpec(
        component="backend", language="java" if lang == "java" else "kotlin", modules_root=root,
        shared_root=f"{root}/shared", public_entry="(root package of the module)",
        roles=_roles("web", "application", "domain", "infrastructure"), forbidden=tuple(JAVA_FORBIDDEN),
        tree=JAVA_TREE.replace("{lang}", lang), module_pattern=f"{root}/<m>/",
        public_contract="the types of the root package of the module (Spring Modulith)",
        public_policy="root", namespace_root="com.example.app",
        complementary="Spring Modulith: `ApplicationModules.of(Application.class).verify()` as a complementary test",
        notes="Replace `com.example.app` with your real package in `architecture.json` (`namespace_root`, `modules_root`, `shared_root`).",
    )


BACKEND_RULES: Mapping[str, RuleSpec] = {
    "python-fastapi": RuleSpec(
        component="backend", language="python", modules_root="app/modules", shared_root="app/shared",
        public_entry="public.py", roles=_roles("api", "application", "domain", "infrastructure"),
        forbidden=tuple(PY_FORBIDDEN), tree=PYTHON_TREE, module_pattern="app/modules/<m>/",
        public_contract="public.py", notes=PYTHON_INIT_NOTE,
    ),
    "python-django": RuleSpec(
        component="backend", language="python", modules_root="apps", shared_root="apps/shared",
        public_entry="public.py", roles=_roles("api", "services", "domain", ("models", "infrastructure")),
        forbidden=tuple(DJANGO_FORBIDDEN), tree=DJANGO_TREE, module_pattern="apps/<m>/",
        public_contract="public.py",
        notes="Each module is a Django app inside `apps/`; `models.py` (or the `models/` package) is the infrastructure. "
        + PYTHON_INIT_NOTE,
    ),
    "node-nestjs": RuleSpec(
        component="backend", language="typescript", modules_root="src/modules", shared_root="src/shared",
        public_entry="{m}.module.ts|index.ts", roles=_roles("controllers", "application", "domain", "infrastructure"),
        forbidden=tuple(NEST_FORBIDDEN),
        tree="""src/
  main.ts
  app.module.ts                # composition
  shared/                      # configuration and base errors
  modules/
    <m>/
      <m>.module.ts            # exports = public contract of the module
      controllers/             # entry
      application/             # use cases (providers) and ports
      domain/                  # entities and rules, without Nest decorators
      infrastructure/          # repositories, ORM and adapters
""",
        module_pattern="src/modules/<m>/", public_contract="<m>.module.ts (exports)", aliases={"@/": "src/"},
    ),
    "node-fastify": _ts_modules(
        "src/modules", "src/shared", FASTIFY_FORBIDDEN, api_dir="routes",
    ),
    "hono": _ts_modules(
        "src/modules", "src/shared", HONO_FORBIDDEN, api_dir="routes",
    ),
    "go": RuleSpec(
        component="backend", language="go", modules_root="internal", shared_root="internal/shared",
        public_entry="(root package of the module)",
        roles=_roles("http", "app", "domain", ("store", "adapters")), forbidden=tuple(GO_FORBIDDEN),
        tree=GO_TREE, module_pattern="internal/<m>/", public_contract="root package of the module (exported identifiers)",
        public_policy="root",
        notes="`internal/` is a rule of the Go compiler: nothing outside the Go module can import it.",
    ),
    "rust-axum": RuleSpec(
        component="backend", language="rust", modules_root="src/modules", shared_root="src/shared",
        public_entry="mod.rs", roles=_roles("routes", "application", "domain", "infra"),
        forbidden=tuple(RUST_FORBIDDEN), tree=RUST_TREE, module_pattern="src/modules/<m>/",
        public_contract="mod.rs (pub use)", public_policy="root",
        notes="Use `pub(crate)` for everything that is not contract. If the system grows, each module can be a crate of the workspace.",
    ),
    "ruby-rails": RuleSpec(
        component="backend", language="ruby", modules_root="packs", shared_root="packs/shared",
        public_entry="app/public/", roles=_roles("controllers", "use_cases", "domain", "models"),
        forbidden=(), tree=RAILS_TREE, module_pattern="packs/<m>/", public_contract="app/public/ of the pack",
        public_policy="root", delegate="packwerk",
        complementary="packwerk: `bin/packwerk check` (the gate delegates to it)",
        notes="Rails loads the code by convention and has no imports to read: `rapid arch check` runs `bin/packwerk check`.",
    ),
    "dotnet-aspnetcore": RuleSpec(
        component="backend", language="csharp", modules_root="src/Modules", shared_root="src/Shared",
        public_entry="{m}.Contracts", roles=_roles("{m}.Api", "{m}.Application", "{m}.Domain", "{m}.Infrastructure"),
        forbidden=tuple(CSHARP_FORBIDDEN), tree=DOTNET_TREE, module_pattern="src/Modules/<M>/",
        public_contract="the <M>.Contracts project", public_policy="root", public_dirs=("{m}.Contracts",),
        namespace_root="App",
        complementary="NetArchTest: architecture tests with `NetArchTest.Rules` as a complementary test",
        notes="The references between projects (`.csproj`) enforce the layers; change `namespace_root` if your root namespace is not `App`.",
    ),
    "java-spring-boot": _spring("java"),
    "kotlin-spring-boot": _spring("kotlin"),
    "php-laravel": RuleSpec(
        component="backend", language="php", modules_root="app/Modules", shared_root="app/Shared",
        public_entry="Contracts", roles=_roles("Http", "Application", "Domain", "Infrastructure"),
        forbidden=tuple(PHP_FORBIDDEN), tree=LARAVEL_TREE, module_pattern="app/Modules/<M>/",
        public_contract="Contracts/ of the module", public_policy="root", public_dirs=("Contracts",),
        namespace_root="App",
        complementary="Deptrac: `vendor/bin/deptrac` as a complementary test",
        notes="Each module registers its bindings in its own ServiceProvider (`bootstrap/providers.php`).",
    ),
    # Frameworks that also host the backend: their server code is a TypeScript modular monolith.
    "nextjs": _ts_modules("src/modules", "src/shared", TS_FORBIDDEN, tree_extra="  app/                         # Next.js routes: Route Handlers and pages, they import only the public entry\n"),
    "nuxt": _ts_modules("server/modules", "server/shared", ["h3", "nitropack", "@prisma/client", "pg"]),
    "sveltekit": _ts_modules("src/lib/server/modules", "src/lib/server/shared", ["@sveltejs/kit", "@prisma/client", "pg"]),
}

# The server functions of a BaaS provider follow the module rule too: one folder per function.
SUPABASE_TREE = """supabase/
  config.toml                  # created by `supabase init`
  migrations/                  # the schema and the RLS policies, versioned
  tests/                       # pgTAP tests: `supabase test db`
  functions/
    _shared/                   # shared code, importing no function
    <m>/
      index.ts                 # the function's single public entry (Deno.serve)
      api/                     # entry: request validation and response
      application/             # use cases (and ports)
      domain/                  # entities and rules, without the provider's SDK
      infrastructure/          # data access with the secret key, adapters
"""
FIREBASE_TREE = """firebase.json                  # rules, emulators and hosting
firestore.rules                # deny by default, tested in the emulator
storage.rules                  # deny by default
functions/
  src/
    index.ts                   # exports the functions (composition)
    shared/                    # shared code, importing no function
    <m>/
      index.ts                 # the function's single public entry
      api/                     # entry: request validation and response
      application/             # use cases (and ports)
      domain/                  # entities and rules, without firebase-admin or firebase-functions
      infrastructure/          # Admin SDK and adapters
"""
BAAS_RULES: Mapping[str, RuleSpec] = {
    "supabase": RuleSpec(
        component="baas", language="typescript", modules_root="supabase/functions",
        shared_root="supabase/functions/_shared", public_entry="index.ts",
        roles=_roles("api", "application", "domain", "infrastructure"), forbidden=("@supabase",),
        tree=SUPABASE_TREE, module_pattern="supabase/functions/<m>/", public_contract="index.ts",
        notes=(
            "Each Edge Function is a module of `supabase/functions/`. What is privileged (the secret key, `service_role`) "
            "exists only here, never in the client. The Deno imports (`npm:`, `jsr:`) are read without the scheme."
        ),
    ),
    "firebase": RuleSpec(
        component="baas", language="typescript", modules_root="functions/src", shared_root="functions/src/shared",
        public_entry="index.ts", roles=_roles("api", "application", "domain", "infrastructure"),
        forbidden=("firebase-admin", "firebase-functions", "firebase"),
        tree=FIREBASE_TREE, module_pattern="functions/src/<m>/", public_contract="index.ts",
        notes=(
            "Each Cloud Function lives in a module of `functions/src/`; `functions/src/index.ts` exports them. "
            "The Admin SDK and the service account credentials exist only here."
        ),
    ),
}

# The provider SDK, and the only places that may import it from the frontend.
BAAS_SDK = {
    "supabase": {
        "libraries": ("@supabase/supabase-js", "@supabase/ssr"),
        "client_files": ("supabase-client",),
        "server_files": ("supabase-server", "supabase-middleware"),
    },
    "firebase": {
        "libraries": ("firebase", "firebase-admin"),
        "client_files": ("firebase-client",),
        "server_files": ("firebase-server",),
    },
}
# The same SDKs for a Dart app (pub.dev packages, file names in snake_case) and a Kotlin app (packages: supabase-kt
# 3.x is `io.github.jan.supabase`, renamed `io.supabase` on its main branch; the Firebase Android SDK is
# `com.google.firebase`; the single client is a Kotlin file in PascalCase).
BAAS_SDK_BY_LANGUAGE = {
    # supabase-swift's products are Supabase, Auth, PostgREST, Realtime, Storage and Functions: only the ones whose
    # names cannot be a feature's are listed. Every product of firebase-ios-sdk starts with `Firebase`.
    "swift": {
        "supabase": {"libraries": ("Supabase", "PostgREST", "Realtime"), "client_files": ("SupabaseClient",), "server_files": ()},
        "firebase": {"libraries": ("Firebase*",), "client_files": ("FirebaseClient",), "server_files": ()},
    },
    "kotlin": {
        "supabase": {"libraries": ("io.github.jan.supabase", "io.supabase"), "client_files": ("SupabaseClient",), "server_files": ()},
        "firebase": {"libraries": ("com.google.firebase",), "client_files": ("FirebaseClient",), "server_files": ()},
    },
    "dart": {
        "supabase": {
            "libraries": ("supabase_flutter", "supabase"),
            "client_files": ("supabase_client",),
            "server_files": (),
        },
        "firebase": {
            "libraries": (
                "firebase_core", "firebase_auth", "cloud_firestore", "firebase_database", "firebase_storage",
                "cloud_functions", "firebase_messaging", "firebase_app_check",
            ),
            "client_files": ("firebase_client",),
            "server_files": (),
        },
    },
}


def with_baas_sdk(spec: RuleSpec, provider: str, *, server_rendered: bool) -> RuleSpec:
    """The frontend rule of a project on a BaaS: the SDK is imported from `data-access` and from one client in `shared`."""
    sdk = BAAS_SDK_BY_LANGUAGE.get(spec.language, BAAS_SDK).get(provider)
    if sdk is None:
        return spec
    files = (*sdk["client_files"], *(sdk["server_files"] if server_rendered else ()))
    scope = spec.modules_root.split("/")[0]
    return replace(
        spec,
        restricted=(
            {
                "provider": provider,
                "libraries": list(sdk["libraries"]),
                "scope": scope,
                "allowed_layers": ["data-access"],
                "allowed_files": list(files),
            },
        ),
    )


FRONTEND_RULES: Mapping[str, RuleSpec] = {
    "react-vite": _feature_rule("src/features", "src/shared", {"@/": "src/"}),
    "nextjs": _feature_rule("src/features", "src/shared", {"@/": "src/"}, notes="`src/app/` holds the Next.js routes and imports only the `index.ts` of each feature."),
    "angular": _feature_rule("src/app/features", "src/app/shared", {}, notes="The imports are relative or by absolute path from `src/`."),
    "vue-vite": _feature_rule("src/features", "src/shared", {"@/": "src/"}),
    "nuxt": _feature_rule("app/features", "app/shared", {"~/": "app/", "@/": "app/"}),
    "svelte-vite": _feature_rule("src/features", "src/shared", {"@/": "src/"}),
    "sveltekit": _feature_rule("src/lib/features", "src/lib/shared", {"$lib/": "src/lib/"}),
    "astro": _feature_rule("src/features", "src/shared", {"@/": "src/"}),
}

# Where the dependencies of a module are put together, per stack. The entry layer (`api/`, `web/`, `Http/`...)
# receives what was built; it does not import `infrastructure/` to build it.
BACKEND_COMPOSITION = {
    "python-fastapi": (
        "assemble the dependencies in app/main.py or in the module's public.py, and let api/ receive them "
        "(for example with Depends) instead of building infrastructure/ itself"
    ),
    "python-django": (
        "assemble in config/urls.py (or in the app's public.py) and pass already built services to the views; "
        "api/ does not import models or infrastructure"
    ),
    "node-nestjs": (
        "declare the providers in <m>.module.ts (the composition) and let the controllers receive the dependency "
        "by injection, without importing infrastructure/"
    ),
    "node-fastify": (
        "build the dependencies in the module's index.ts or in the app's composition (app.ts) and pass them to routes/ "
        "as arguments"
    ),
    "hono": (
        "build the dependencies in the module's index.ts or in the app's composition (app.ts), with the bindings of "
        "c.env, and pass them to routes/ as arguments"
    ),
    "go": (
        "build the adapters in cmd/<app>/main.go (or in the module's root package) and pass them to http/ as "
        "interfaces"
    ),
    "rust-axum": "build the state (AppState) with the adapters in main.rs and pass it to api/ with State",
    "ruby-rails": "inject the dependencies from an initializer or from the service of app/, not from the controller",
    "dotnet-aspnetcore": (
        "register the infrastructure in an AddInfrastructure extension of the Infrastructure project and call it from "
        "Program.cs; <M>.Api only knows the interfaces of Application"
    ),
    "java-spring-boot": (
        "declare the beans in a @Configuration class of the module's root package; web/ receives the dependencies by "
        "injection"
    ),
    "kotlin-spring-boot": (
        "declare the beans in a @Configuration class of the module's root package; web/ receives the dependencies by "
        "injection"
    ),
    "php-laravel": "bind the implementations in the module's ServiceProvider; Http/ receives the interfaces",
    "nextjs": "build the dependencies in the module's index.ts (or in the wiring of app/) and pass them to api/",
    "nuxt": "build the dependencies in the module's index.ts (or in a Nitro plugin) and pass them to api/",
    "sveltekit": "build the dependencies in the module's index.ts (or in hooks.server.ts) and pass them to api/",
}
FRONTEND_COMPOSITION = (
    "ui/ does not import data-access/: wire the data access from state/ (hooks, stores or services of the "
    "feature) and let ui/ consume that state"
)
BACKEND_RULES = {k: replace(v, composition=BACKEND_COMPOSITION.get(k, "")) for k, v in BACKEND_RULES.items()}
FRONTEND_RULES = {k: replace(v, composition=FRONTEND_COMPOSITION) for k, v in FRONTEND_RULES.items()}

def _desktop_ui(root: str, tauri: bool) -> RuleSpec:
    ui = _feature_rule(f"{root}/features", f"{root}/shared", {"@/": root + "/"}, component="desktop")
    restricted = {
        "provider": "Tauri" if tauri else "Electron / Node",
        "libraries": ("@tauri-apps/*",) if tauri else ("electron", "node:*", "fs", "child_process", "net", "os"),
        "scope": root, "allowed_layers": ("data-access",) if tauri else (), "allowed_files": (),
    }
    return replace(ui, restricted=(restricted,), notes="Use a typed bridge for native commands. Validate input in the host.")


DESKTOP_RULES = {
    "tauri": (
        _desktop_ui("src", True),
        replace(BACKEND_RULES["rust-axum"], component="desktop",
                roles=_roles("commands", "application", "domain", "infrastructure"),
                forbidden=("tauri", "rusqlite", "sqlx", "reqwest", "std::fs"),
                tree="src/modules/<m>/\n  mod.rs\n  commands/\n  application/\n  domain/\n  infrastructure/\n",
                composition="register validated commands and inject adapters in main.rs"),
    ),
    "electron": (
        _desktop_ui("src/renderer", False),
        replace(_ts_modules("src/main/modules", "src/main/shared",
                            ["electron", "fs", "node:fs", "node:child_process", "better-sqlite3"], api_dir="ipc"),
                component="desktop", notes="Expose individual capabilities through src/preload. Share types in src/contracts."),
    ),
    "python-pyside6": (
        replace(BACKEND_RULES["python-fastapi"], component="desktop",
                roles=_roles("presentation", "application", "domain", "infrastructure"),
                forbidden=("PySide6", "sqlite3", "sqlalchemy", "requests", "httpx", "urllib", "socket"),
                tree="app/modules/<m>/\n  public.py\n  presentation/\n  application/\n  domain/\n  infrastructure/\n",
                composition="inject adapters and use cases into the window in main.py"),
    ),
}


def desktop_rules(stack_id: str, provider: str | None):
    for spec in DESKTOP_RULES.get(stack_id, ()):
        if provider in BAAS_RULES:
            # Keep provider access inside the adapter for this language, retaining IPC boundaries.
            libs = {"python": ("supabase", "firebase_admin"), "rust": ("supabase", "firebase")}.get(
                spec.language, ("@supabase/*", "firebase"))
            restriction = {"provider": provider, "libraries": libs, "scope": layered_root(spec),
                           "allowed_layers": ("data-access",) if spec.pure_layer == "model" else ("infrastructure",),
                           "allowed_files": ()}
            spec = replace(spec, restricted=(*spec.restricted, restriction))
        yield spec


# The app of the `mobile` component: always a client, like a frontend, with its own folder next to the others.
MOBILE_RULES: Mapping[str, RuleSpec] = {
    "expo": replace(
        _feature_rule(
            "src/features", "src/shared", {"@/": "src/"},
            extra_tree="  app/                         # Expo Router routes: they import only the index.ts of each feature\n",
            notes=(
                "`src/app/` holds the Expo Router routes and imports only the `index.ts` of each feature. "
                "model/ does not import React Native or the Expo modules: what touches the device lives in data-access/."
            ),
            component="mobile",
            forbidden=EXPO_FORBIDDEN,
        ),
        composition=FRONTEND_COMPOSITION,
    ),
    "flutter": RuleSpec(
        component="mobile", language="dart", modules_root="lib/features", shared_root="lib/shared",
        public_entry="{m}.dart", roles=FLUTTER_ROLE_DIRS, forbidden=tuple(FLUTTER_FORBIDDEN),
        tree=(
            "lib/\n"
            "  main.dart                    # startup: mounts the app and its dependencies\n"
            "  shared/                      # minimal widgets and utilities, importing no feature\n"
            "  features/\n"
            "    <f>/\n"
            "      <f>.dart                 # the feature's single public entry (exports)\n"
            "      ui/                      # screens and widgets\n"
            "      state/                   # state (notifiers, blocs, controllers)\n"
            "      data/                    # repositories and calls to the API or the device\n"
            "      model/                   # types and rules in plain Dart\n"
        ),
        module_pattern="lib/features/<f>/", public_contract="<f>.dart",
        layers=FRONTEND_LAYERS, pure_layer="model",
        notes=(
            "Another feature imports only `lib/features/<f>/<f>.dart`, which exports what is public. "
            "model/ is plain Dart: it does not import Flutter, `dart:ui`, `dart:io` or the HTTP client. "
            "Put the `name` of pubspec.yaml in `namespace_root` so the `package:` imports resolve exactly."
        ),
        composition=(
            "ui/ does not import data/: wire the data access from state/ (notifiers, blocs or controllers of the "
            "feature) and let ui/ consume that state"
        ),
    ),
}

MOBILE_RULES["android-kotlin"] = RuleSpec(
    component="mobile", language="kotlin", modules_root="app/src/main/java/com/example/app/feature",
    shared_root="app/src/main/java/com/example/app/core", public_entry="(root package of the feature)",
    roles=ANDROID_ROLE_DIRS, forbidden=tuple(ANDROID_FORBIDDEN),
    tree=(
        "app/src/main/java/com/example/app/\n"
        "  MainActivity.kt               # startup: the activity and the navigation\n"
        "  core/                         # design, network and minimal utilities, importing no feature\n"
        "  feature/\n"
        "    <f>/\n"
        "      <F>Navigation.kt          # public contract: what is in the feature's root package\n"
        "      ui/                       # Compose screens and their ViewModel\n"
        "      domain/                   # use cases in plain Kotlin (optional layer)\n"
        "      data/                     # repositories and data sources (Room, Retrofit, DataStore)\n"
    ),
    module_pattern="app/src/main/java/com/example/app/feature/<f>/",
    public_contract="the types of the root package of the feature",
    layers=ANDROID_LAYERS, pure_layer="domain", public_policy="root", namespace_root="com.example.app.feature",
    notes=(
        "Replace `com.example.app` with the `namespace` of your app in `architecture.json` (`namespace_root`, "
        "`modules_root`, `shared_root`); if the code lives in `src/main/kotlin/`, change that part of the paths too. "
        "domain/ does not import Android, Compose, ViewModel, Room, Retrofit or OkHttp."
    ),
)

MOBILE_RULES["ios-swift"] = RuleSpec(
    component="mobile", language="swift", modules_root="Modules/Sources", shared_root="Modules/Sources/Shared",
    public_entry="(none: a feature does not import another)", roles=SWIFT_ROLE_DIRS, forbidden=tuple(SWIFT_FORBIDDEN),
    tree=(
        "App/                           # the app's Xcode target: startup and navigation, imports the features\n"
        "Modules/                       # local Swift package (Package.swift)\n"
        "  Sources/\n"
        "    Shared/                    # shared target: design, network and utilities, importing no feature\n"
        "    <F>/                       # one target per feature; what is public carries `public`\n"
        "      Views/                   # SwiftUI views\n"
        "      State/                   # observable models (@Observable)\n"
        "      Data/                    # repositories and calls to the API or the device\n"
        "      Model/                   # types and rules without SwiftUI or UIKit\n"
        "  Tests/\n"
        "    <F>Tests/\n"
    ),
    module_pattern="Modules/Sources/<F>/", public_contract="the `public` declarations of the target (the compiler enforces them)",
    layers=FRONTEND_LAYERS, pure_layer="model", public_policy="none",
    notes=(
        "Each feature is a target of the `Modules/` package: it does not import another feature (what is common goes in "
        "Shared) and the app joins them. A Swift import names the whole module, so the layers inside a target are not "
        "checked; Model/ does not import SwiftUI, UIKit or AppKit."
    ),
)

# Stacks that get no rule: `generic`, `docs-modern` and a stack the person wrote themselves.


# --- the layered monolith (the start of a `prototype`) -------------------------------------

# The folder that holds the modules (`app/modules`) ends in one of these: the layers of a layered
# monolith go in the folder above it (`app/api`, `app/domain`...). Otherwise they go in the folder itself
# (`internal/http` in Go, `.../com/example/app/web` in Spring).
_MODULE_FOLDERS = ("modules", "Modules", "features", "feature")
# Stacks whose modular rule cannot be read as layers: a Django app, a packwerk pack, a .NET project or a
# Swift target per module, the functions of a BaaS. They keep their modular rule in every archetype.
LAYERED_UNSUPPORTED = ("python-django", "ruby-rails", "dotnet-aspnetcore", "ios-swift", "supabase", "firebase")


def layered_root(spec: RuleSpec) -> str:
    """Where the layers of the layered form of `spec` live."""
    parent, _, last = spec.modules_root.rpartition("/")
    return parent if last in _MODULE_FOLDERS and parent else spec.modules_root


def layered_variant(stack_id: str, spec: RuleSpec) -> RuleSpec | None:
    """The same layers, names and forbidden libraries as `spec`, once, without modules; None when the
    stack keeps its modular rule (`LAYERED_UNSUPPORTED`)."""
    if stack_id in LAYERED_UNSUPPORTED or spec.delegate or spec.layout == "layered":
        return None
    root = layered_root(spec)
    layers = spec.layers or BACKEND_LAYERS
    shared = spec.shared_root[len(root) + 1:] if spec.shared_root.startswith(root + "/") else spec.shared_root
    lines = [f"{root}/"]
    for role in layers:
        for name in spec.roles.get(role) or (role,):
            lines.append(f"  {(name + '/'):<29}# {ROLE_TEXT.get(role, role)}")
    lines.append(f"  {(shared + '/'):<29}# configuration, session and base errors; imports no layer")
    return replace(
        spec,
        modules_root=root,
        tree="\n".join(lines) + "\n",
        module_pattern=f"{root}/",
        public_contract="(there are no modules: the layers import each other by their direction)",
        public_policy="root",
        public_dirs=(),
        notes="",
        complementary="",
        layout="layered",
    )
