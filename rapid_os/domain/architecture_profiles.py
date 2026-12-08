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
    "api": "Entrada (HTTP, eventos)",
    "application": "Aplicación (casos de uso y puertos)",
    "domain": "Dominio (reglas sin framework)",
    "infrastructure": "Infraestructura (persistencia y adaptadores)",
    "contract": "Contrato público del módulo",
    "ui": "Interfaz (componentes)",
    "state": "Estado de la funcionalidad",
    "data-access": "Acceso a datos (llamadas a la API)",
    "model": "Modelo (tipos y reglas de presentación)",
}
ROLE_TEXT = {
    "api": "entrada: HTTP, eventos y esquemas de entrada y salida",
    "application": "casos de uso; aquí viven los puertos si el módulo es hexagonal",
    "domain": "entidades, reglas e invariantes, sin framework web ni ORM",
    "infrastructure": "repositorios, ORM y adaptadores de sistemas externos",
    "ui": "componentes de la funcionalidad",
    "state": "estado de la funcionalidad",
    "data-access": "llamadas a la API",
    "model": "tipos y reglas de presentación, sin framework de interfaz",
}
PYTHON_INIT_NOTE = (
    "El `__init__.py` de un módulo está vacío o solo reexporta desde su `public.py`; nunca importa de `api`, "
    "`application`, `domain` ni `infrastructure`. Si no, importar el paquete del módulo sería una puerta trasera a sus capas."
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
        f"  shared/                      # componentes y utilidades mínimas, sin importar funcionalidades\n"
        f"  features/\n"
        f"    <f>/\n"
        f"      index.ts                 # único punto público de la funcionalidad\n"
        f"      ui/                      # componentes\n"
        f"      state/                   # estado\n"
        f"      data-access/             # llamadas a la API\n"
        f"      model/                   # tipos y reglas de presentación\n"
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
        f"  shared/                      # configuración, cliente de BD, errores base\n"
        f"  modules/\n"
        f"    <m>/\n"
        f"      {public.replace('{m}', '<m>'):<24} # único punto público del módulo\n"
        f"      {api_dir}/\n"
        f"      application/             # casos de uso (y puertos si es hexagonal)\n"
        f"      domain/                  # entidades, reglas, invariantes\n"
        f"      infrastructure/          # repositorios, ORM, adaptadores\n"
    ) + tree_extra
    return RuleSpec(
        component="backend", language=language, modules_root=root, shared_root=shared, public_entry=public,
        roles=_roles(api_dir, "application", "domain", "infrastructure"), forbidden=tuple(forbidden),
        tree=tree, module_pattern=f"{root}/<m>/", public_contract=public.replace("{m}", "<m>"),
        aliases={"@/": "src/"},
    )


PYTHON_TREE = """app/
  main.py                      # composición: crea la app y conecta los módulos
  shared/                      # configuración, sesión de BD, errores base
  modules/
    <m>/
      public.py                # único punto público del módulo
      api/                     # rutas y esquemas
      application/             # casos de uso (y puertos si es hexagonal)
      domain/                  # entidades, reglas, invariantes
      infrastructure/          # repositorios, ORM, adaptadores
"""

DJANGO_TREE = """manage.py
config/                        # settings y urls: la composición
apps/
  shared/                      # utilidades mínimas, sin importar apps de negocio
  <m>/                         # una app de Django por módulo
    public.py                  # único punto público de la app
    api/                       # vistas y serializers
    services/                  # casos de uso
    domain/                    # reglas puras, sin Django
    models.py                  # ORM: infraestructura
"""

GO_TREE = """cmd/<app>/main.go             # composición
internal/                      # el compilador impide importar internal/ desde fuera del módulo de Go
  shared/                      # configuración y utilidades mínimas
  <m>/
    <m>.go                     # paquete raíz del módulo = contrato público (identificadores exportados)
    http/                      # entrada: handlers y rutas
    app/                       # casos de uso (y puertos)
    domain/                    # entidades y reglas, sin net/http ni database/sql
    store/                     # persistencia y adaptadores (también puede llamarse adapters/)
"""

RUST_TREE = """src/
  main.rs                      # composición: crea el router y conecta los módulos
  shared/                      # configuración y errores base
  modules/
    mod.rs
    <m>/
      mod.rs                   # `pub use` = contrato público; el resto es pub(crate)
      routes.rs                # entrada
      application.rs           # casos de uso (y puertos)
      domain.rs                # entidades y reglas
      infra.rs                 # persistencia y adaptadores
"""

RAILS_TREE = """packs/
  <m>/                         # un pack de packwerk por módulo
    package.yml                # enforce_dependencies: true
    app/
      controllers/             # entrada
      use_cases/               # casos de uso
      domain/                  # POROs: reglas sin Rails
      models/                  # Active Record: infraestructura
      public/                  # contrato público del pack
"""

DOTNET_TREE = """src/
  Host/                        # composición: Program.cs
  Shared/                      # utilidades mínimas
  Modules/
    <M>/
      <M>.Api/                 # entrada
      <M>.Application/         # casos de uso (y puertos)
      <M>.Domain/              # entidades y reglas
      <M>.Infrastructure/      # EF Core y adaptadores
      <M>.Contracts/           # contrato público del módulo
"""

JAVA_TREE = """src/main/{lang}/com/example/app/    # sustituye com.example.app por tu organización y aplicación
  shared/                      # configuración y utilidades mínimas
  <m>/                         # paquete del módulo: sus tipos públicos son el contrato (Spring Modulith)
    web/                       # entrada: controladores
    application/               # casos de uso (y puertos)
    domain/                    # entidades y reglas
    infrastructure/            # persistencia y adaptadores
"""

LARAVEL_TREE = """app/
  Shared/                      # utilidades mínimas
  Modules/
    <M>/
      <M>ServiceProvider.php   # un ServiceProvider por módulo
      Http/                    # entrada: controladores y requests
      Application/             # casos de uso (y puertos)
      Domain/                  # entidades y reglas
      Infrastructure/          # Eloquent y adaptadores
      Contracts/               # contrato público del módulo
"""


def _spring(lang: str) -> RuleSpec:
    root = f"src/main/{lang}/com/example/app"
    return RuleSpec(
        component="backend", language="java" if lang == "java" else "kotlin", modules_root=root,
        shared_root=f"{root}/shared", public_entry="(paquete raíz del módulo)",
        roles=_roles("web", "application", "domain", "infrastructure"), forbidden=tuple(JAVA_FORBIDDEN),
        tree=JAVA_TREE.replace("{lang}", lang), module_pattern=f"{root}/<m>/",
        public_contract="los tipos del paquete raíz del módulo (Spring Modulith)",
        public_policy="root", namespace_root="com.example.app",
        complementary="Spring Modulith: `ApplicationModules.of(Application.class).verify()` como test complementario",
        notes="Cambia `com.example.app` por tu paquete real en `architecture.json` (`namespace_root`, `modules_root`, `shared_root`).",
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
        notes="Cada módulo es una app de Django dentro de `apps/`; `models.py` (o el paquete `models/`) es la infraestructura. "
        + PYTHON_INIT_NOTE,
    ),
    "node-nestjs": RuleSpec(
        component="backend", language="typescript", modules_root="src/modules", shared_root="src/shared",
        public_entry="{m}.module.ts|index.ts", roles=_roles("controllers", "application", "domain", "infrastructure"),
        forbidden=tuple(NEST_FORBIDDEN),
        tree="""src/
  main.ts
  app.module.ts                # composición
  shared/                      # configuración y errores base
  modules/
    <m>/
      <m>.module.ts            # exports = contrato público del módulo
      controllers/             # entrada
      application/             # casos de uso (providers) y puertos
      domain/                  # entidades y reglas, sin decoradores de Nest
      infrastructure/          # repositorios, ORM y adaptadores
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
        public_entry="(paquete raíz del módulo)",
        roles=_roles("http", "app", "domain", ("store", "adapters")), forbidden=tuple(GO_FORBIDDEN),
        tree=GO_TREE, module_pattern="internal/<m>/", public_contract="paquete raíz del módulo (identificadores exportados)",
        public_policy="root",
        notes="`internal/` es una regla del compilador de Go: nada fuera del módulo de Go puede importarlo.",
    ),
    "rust-axum": RuleSpec(
        component="backend", language="rust", modules_root="src/modules", shared_root="src/shared",
        public_entry="mod.rs", roles=_roles("routes", "application", "domain", "infra"),
        forbidden=tuple(RUST_FORBIDDEN), tree=RUST_TREE, module_pattern="src/modules/<m>/",
        public_contract="mod.rs (pub use)", public_policy="root",
        notes="Usa `pub(crate)` para todo lo que no sea contrato. Si el sistema crece, cada módulo puede ser un crate del workspace.",
    ),
    "ruby-rails": RuleSpec(
        component="backend", language="ruby", modules_root="packs", shared_root="packs/shared",
        public_entry="app/public/", roles=_roles("controllers", "use_cases", "domain", "models"),
        forbidden=(), tree=RAILS_TREE, module_pattern="packs/<m>/", public_contract="app/public/ del pack",
        public_policy="root", delegate="packwerk",
        complementary="packwerk: `bin/packwerk check` (el gate delega en él)",
        notes="Rails carga el código por convención y no tiene imports que leer: `rapid arch check` ejecuta `bin/packwerk check`.",
    ),
    "dotnet-aspnetcore": RuleSpec(
        component="backend", language="csharp", modules_root="src/Modules", shared_root="src/Shared",
        public_entry="{m}.Contracts", roles=_roles("{m}.Api", "{m}.Application", "{m}.Domain", "{m}.Infrastructure"),
        forbidden=tuple(CSHARP_FORBIDDEN), tree=DOTNET_TREE, module_pattern="src/Modules/<M>/",
        public_contract="el proyecto <M>.Contracts", public_policy="root", public_dirs=("{m}.Contracts",),
        namespace_root="App",
        complementary="NetArchTest: pruebas arquitectónicas con `NetArchTest.Rules` como test complementario",
        notes="Las referencias entre proyectos (`.csproj`) imponen las capas; cambia `namespace_root` si tu espacio de nombres raíz no es `App`.",
    ),
    "java-spring-boot": _spring("java"),
    "kotlin-spring-boot": _spring("kotlin"),
    "php-laravel": RuleSpec(
        component="backend", language="php", modules_root="app/Modules", shared_root="app/Shared",
        public_entry="Contracts", roles=_roles("Http", "Application", "Domain", "Infrastructure"),
        forbidden=tuple(PHP_FORBIDDEN), tree=LARAVEL_TREE, module_pattern="app/Modules/<M>/",
        public_contract="Contracts/ del módulo", public_policy="root", public_dirs=("Contracts",),
        namespace_root="App",
        complementary="Deptrac: `vendor/bin/deptrac` como test complementario",
        notes="Cada módulo registra sus bindings en su propio ServiceProvider (`bootstrap/providers.php`).",
    ),
    # Frameworks that also host the backend: their server code is a TypeScript modular monolith.
    "nextjs": _ts_modules("src/modules", "src/shared", TS_FORBIDDEN, tree_extra="  app/                         # rutas de Next.js: Route Handlers y páginas, solo importan el punto público\n"),
    "nuxt": _ts_modules("server/modules", "server/shared", ["h3", "nitropack", "@prisma/client", "pg"]),
    "sveltekit": _ts_modules("src/lib/server/modules", "src/lib/server/shared", ["@sveltejs/kit", "@prisma/client", "pg"]),
}

# The server functions of a BaaS provider follow the module rule too: one folder per function.
SUPABASE_TREE = """supabase/
  config.toml                  # lo crea `supabase init`
  migrations/                  # el esquema y las políticas RLS, versionados
  tests/                       # pruebas pgTAP: `supabase test db`
  functions/
    _shared/                   # código compartido, sin importar funciones
    <m>/
      index.ts                 # único punto público de la función (Deno.serve)
      api/                     # entrada: validación de la petición y respuesta
      application/             # casos de uso (y puertos)
      domain/                  # entidades y reglas, sin SDK del proveedor
      infrastructure/          # acceso a datos con la clave secreta, adaptadores
"""
FIREBASE_TREE = """firebase.json                  # reglas, emuladores y hosting
firestore.rules                # deny por defecto, probadas en el emulador
storage.rules                  # deny por defecto
functions/
  src/
    index.ts                   # exporta las funciones (composición)
    shared/                    # código compartido, sin importar funciones
    <m>/
      index.ts                 # único punto público de la función
      api/                     # entrada: validación de la petición y respuesta
      application/             # casos de uso (y puertos)
      domain/                  # entidades y reglas, sin firebase-admin ni firebase-functions
      infrastructure/          # Admin SDK y adaptadores
"""
BAAS_RULES: Mapping[str, RuleSpec] = {
    "supabase": RuleSpec(
        component="baas", language="typescript", modules_root="supabase/functions",
        shared_root="supabase/functions/_shared", public_entry="index.ts",
        roles=_roles("api", "application", "domain", "infrastructure"), forbidden=("@supabase",),
        tree=SUPABASE_TREE, module_pattern="supabase/functions/<m>/", public_contract="index.ts",
        notes=(
            "Cada Edge Function es un módulo de `supabase/functions/`. Lo privilegiado (la clave secreta, `service_role`) "
            "solo existe aquí, nunca en el cliente. Los imports de Deno (`npm:`, `jsr:`) se leen sin el esquema."
        ),
    ),
    "firebase": RuleSpec(
        component="baas", language="typescript", modules_root="functions/src", shared_root="functions/src/shared",
        public_entry="index.ts", roles=_roles("api", "application", "domain", "infrastructure"),
        forbidden=("firebase-admin", "firebase-functions", "firebase"),
        tree=FIREBASE_TREE, module_pattern="functions/src/<m>/", public_contract="index.ts",
        notes=(
            "Cada Cloud Function vive en un módulo de `functions/src/`; `functions/src/index.ts` las exporta. "
            "El Admin SDK y las credenciales de cuenta de servicio solo existen aquí."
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
    "nextjs": _feature_rule("src/features", "src/shared", {"@/": "src/"}, notes="`src/app/` contiene las rutas de Next.js y solo importa el `index.ts` de cada funcionalidad."),
    "angular": _feature_rule("src/app/features", "src/app/shared", {}, notes="Los imports son relativos o por ruta absoluta desde `src/`."),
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
        "ensambla las dependencias en app/main.py o en el public.py del módulo, y deja que api/ las reciba "
        "(por ejemplo con Depends) en lugar de construir infrastructure/ él mismo"
    ),
    "python-django": (
        "ensambla en config/urls.py (o en el public.py de la app) y pasa a las vistas servicios ya construidos; "
        "api/ no importa models ni infrastructure"
    ),
    "node-nestjs": (
        "declara los providers en <m>.module.ts (la composición) y deja que los controllers reciban la dependencia "
        "por inyección, sin importar infrastructure/"
    ),
    "node-fastify": (
        "arma las dependencias en el index.ts del módulo o en la composición de la app (app.ts) y pásalas a routes/ "
        "como argumentos"
    ),
    "hono": (
        "arma las dependencias en el index.ts del módulo o en la composición de la app (app.ts), con los bindings de "
        "c.env, y pásalas a routes/ como argumentos"
    ),
    "go": (
        "construye los adaptadores en cmd/<app>/main.go (o en el paquete raíz del módulo) y pásalos a http/ como "
        "interfaces"
    ),
    "rust-axum": "construye el estado (AppState) con los adaptadores en main.rs y pásalo a api/ con State",
    "ruby-rails": "inyecta las dependencias desde un initializer o desde el servicio de app/, no desde el controlador",
    "dotnet-aspnetcore": (
        "registra la infraestructura en una extensión AddInfrastructure del proyecto Infrastructure y llámala desde "
        "Program.cs; <M>.Api solo conoce las interfaces de Application"
    ),
    "java-spring-boot": (
        "declara los beans en una clase @Configuration del paquete raíz del módulo; web/ recibe las dependencias por "
        "inyección"
    ),
    "kotlin-spring-boot": (
        "declara los beans en una clase @Configuration del paquete raíz del módulo; web/ recibe las dependencias por "
        "inyección"
    ),
    "php-laravel": "enlaza las implementaciones en el ServiceProvider del módulo; Http/ recibe las interfaces",
    "nextjs": "arma las dependencias en el index.ts del módulo (o en el cableado de app/) y pásalas a api/",
    "nuxt": "arma las dependencias en el index.ts del módulo (o en un plugin de Nitro) y pásalas a api/",
    "sveltekit": "arma las dependencias en el index.ts del módulo (o en hooks.server.ts) y pásalas a api/",
}
FRONTEND_COMPOSITION = (
    "ui/ no importa data-access/: conecta el acceso a datos desde state/ (hooks, stores o servicios de la "
    "funcionalidad) y deja que ui/ consuma ese estado"
)
BACKEND_RULES = {k: replace(v, composition=BACKEND_COMPOSITION.get(k, "")) for k, v in BACKEND_RULES.items()}
FRONTEND_RULES = {k: replace(v, composition=FRONTEND_COMPOSITION) for k, v in FRONTEND_RULES.items()}

# The app of the `mobile` component: always a client, like a frontend, with its own folder next to the others.
MOBILE_RULES: Mapping[str, RuleSpec] = {
    "expo": replace(
        _feature_rule(
            "src/features", "src/shared", {"@/": "src/"},
            extra_tree="  app/                         # rutas de Expo Router: solo importan el index.ts de cada funcionalidad\n",
            notes=(
                "`src/app/` contiene las rutas de Expo Router y solo importa el `index.ts` de cada funcionalidad. "
                "model/ no importa React Native ni los módulos de Expo: lo que toca el dispositivo vive en data-access/."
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
            "  main.dart                    # arranque: monta la app y sus dependencias\n"
            "  shared/                      # widgets y utilidades mínimas, sin importar funcionalidades\n"
            "  features/\n"
            "    <f>/\n"
            "      <f>.dart                 # único punto público de la funcionalidad (exports)\n"
            "      ui/                      # pantallas y widgets\n"
            "      state/                   # estado (notifiers, blocs, controllers)\n"
            "      data/                    # repositorios y llamadas a la API o al dispositivo\n"
            "      model/                   # tipos y reglas en Dart puro\n"
        ),
        module_pattern="lib/features/<f>/", public_contract="<f>.dart",
        layers=FRONTEND_LAYERS, pure_layer="model",
        notes=(
            "Otra funcionalidad importa solo `lib/features/<f>/<f>.dart`, que exporta lo público. "
            "model/ es Dart puro: no importa Flutter, `dart:ui`, `dart:io` ni el cliente HTTP. "
            "Pon en `namespace_root` el `name` de pubspec.yaml para que los imports `package:` se resuelvan exactos."
        ),
        composition=(
            "ui/ no importa data/: conecta el acceso a datos desde state/ (notifiers, blocs o controllers de la "
            "funcionalidad) y deja que ui/ consuma ese estado"
        ),
    ),
}

MOBILE_RULES["android-kotlin"] = RuleSpec(
    component="mobile", language="kotlin", modules_root="app/src/main/java/com/example/app/feature",
    shared_root="app/src/main/java/com/example/app/core", public_entry="(paquete raíz de la funcionalidad)",
    roles=ANDROID_ROLE_DIRS, forbidden=tuple(ANDROID_FORBIDDEN),
    tree=(
        "app/src/main/java/com/example/app/\n"
        "  MainActivity.kt               # arranque: la actividad y la navegación\n"
        "  core/                         # diseño, red y utilidades mínimas, sin importar funcionalidades\n"
        "  feature/\n"
        "    <f>/\n"
        "      <F>Navigation.kt          # contrato público: lo que está en el paquete raíz de la funcionalidad\n"
        "      ui/                       # pantallas de Compose y su ViewModel\n"
        "      domain/                   # casos de uso en Kotlin puro (capa opcional)\n"
        "      data/                     # repositorios y fuentes de datos (Room, Retrofit, DataStore)\n"
    ),
    module_pattern="app/src/main/java/com/example/app/feature/<f>/",
    public_contract="los tipos del paquete raíz de la funcionalidad",
    layers=ANDROID_LAYERS, pure_layer="domain", public_policy="root", namespace_root="com.example.app.feature",
    notes=(
        "Cambia `com.example.app` por el `namespace` de tu app en `architecture.json` (`namespace_root`, `modules_root`, "
        "`shared_root`); si el código vive en `src/main/kotlin/`, cambia también esa parte de las rutas. "
        "domain/ no importa Android, Compose, ViewModel, Room, Retrofit ni OkHttp."
    ),
)

MOBILE_RULES["ios-swift"] = RuleSpec(
    component="mobile", language="swift", modules_root="Modules/Sources", shared_root="Modules/Sources/Shared",
    public_entry="(ninguno: una funcionalidad no importa otra)", roles=SWIFT_ROLE_DIRS, forbidden=tuple(SWIFT_FORBIDDEN),
    tree=(
        "App/                           # el target de la app en Xcode: arranque y navegación, importa las funcionalidades\n"
        "Modules/                       # paquete local de Swift (Package.swift)\n"
        "  Sources/\n"
        "    Shared/                    # target compartido: diseño, red y utilidades, sin importar funcionalidades\n"
        "    <F>/                       # un target por funcionalidad; lo público lleva `public`\n"
        "      Views/                   # vistas de SwiftUI\n"
        "      State/                   # modelos observables (@Observable)\n"
        "      Data/                    # repositorios y llamadas a la API o al dispositivo\n"
        "      Model/                   # tipos y reglas sin SwiftUI ni UIKit\n"
        "  Tests/\n"
        "    <F>Tests/\n"
    ),
    module_pattern="Modules/Sources/<F>/", public_contract="las declaraciones `public` del target (las impone el compilador)",
    layers=FRONTEND_LAYERS, pure_layer="model", public_policy="none",
    notes=(
        "Cada funcionalidad es un target del paquete `Modules/`: no importa otra funcionalidad (lo común va en Shared) "
        "y la app las une. Un import de Swift nombra el módulo entero, así que las capas dentro de un target no se "
        "comprueban; Model/ no importa SwiftUI, UIKit ni AppKit."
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
    lines.append(f"  {(shared + '/'):<29}# configuración, sesión y errores base; no importa ninguna capa")
    return replace(
        spec,
        modules_root=root,
        tree="\n".join(lines) + "\n",
        module_pattern=f"{root}/",
        public_contract="(no hay módulos: las capas se importan según su dirección)",
        public_policy="root",
        public_dirs=(),
        notes="",
        complementary="",
        layout="layered",
    )
