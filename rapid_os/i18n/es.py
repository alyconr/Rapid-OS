"""Spanish translations of the Rapid OS messages: English message (the key in the code) -> Spanish."""

MESSAGES = {
    "\n## 🎯 GOAL: REFACTORING\n":
        "\n## 🎯 OBJETIVO: REFACTORIZACIÓN\n",
    "\n## 🚀 GOAL: PROJECT START\n":
        "\n## 🚀 OBJETIVO: INICIO DE PROYECTO\n",
    "\n### 🛠️ AVAILABLE SKILLS:\n":
        "\n### 🛠️ SKILLS DISPONIBLES:\n",
    "\n--- PROJECT DOCUMENTATION ---":
        "\n--- DOCUMENTACIÓN DEL PROYECTO ---",
    "\nAdd session files, scratch and tool artifacts (__pycache__, *.pyc, .pytest_cache) to .gitignore? [Y/n]: ":
        "\n¿Añadir archivos de sesión, scratch y artefactos de herramientas (__pycache__, *.pyc, .pytest_cache) a .gitignore? [Y/n]: ",
    "\nInstall the /rapid-<mode> shortcuts for your agents? [y/N]: ":
        "\n¿Instalar los shortcuts /rapid-<modo> para tus agentes? [y/N]: ",
    "\nTip: 'rapid shortcuts install' creates the /rapid-<mode> commands in your agents.":
        "\nTip: 'rapid shortcuts install' crea los comandos /rapid-<modo> en tus agentes.",
    "\nTo leave the project document (docs/DEPLOYMENT.md): rapid setup doc deployment --reopen":
        "\nPara dejar el documento del proyecto (docs/DEPLOYMENT.md): rapid setup doc deployment --reopen",
    "\n🌐 REMOTE SKILLS (Vercel Marketplace):":
        "\n🌐 SKILLS REMOTAS (Vercel Marketplace):",
    "\n🏗️  CHOOSE A TOPOLOGY:":
        "\n🏗️  SELECCIONA TOPOLOGÍA:",
    "\n📊 CHOOSE AN ARCHETYPE:":
        "\n📊 SELECCIONA ARQUETIPO:",
    "\n🔍 RESEARCH CAPABILITIES (optional):":
        "\n🔍 CAPACIDADES DE INVESTIGACIÓN (Opcional):",
    "\n🔮 PROMPT GENERATOR":
        "\n🔮 GENERADOR DE PROMPTS",
    "\n🚀 Rapid OS is active!":
        "\n🚀 ¡Rapid OS activo!",
    "\n🛠  CHOOSE A TECH STACK:":
        "\n🛠  SELECCIONA TECH STACK:",
    "\n🤖 CHOOSE YOUR AGENTS (comma-separated):":
        "\n🤖 SELECCIONA TUS AGENTES (Separados por coma):",
    "\n🧪 TEST COMMAND DETECTED: {cmd_display}":
        "\n🧪 COMANDO DE TEST DETECTADO: {cmd_display}",
    "\n🧰 LOCAL SKILLS (Templates):":
        "\n🧰 SKILLS LOCALES (Templates):",
    "  (no changes)":
        "  (sin cambios)",
    " (There are no local templates in templates/skills)":
        " (No hay templates locales en templates/skills)",
    " (and {value} more)":
        " (y {value} más)",
    " (architecture.md and architecture.json rewritten; previous copies as .bak)":
        " (architecture.md y architecture.json reescritos; copias anteriores como .bak)",
    " (decided by the agent: the person delegated)":
        " (decidido por el agente: la persona delegó)",
    " (no test summary in the output; the count comes from the exit code)":
        " (sin resumen de tests en la salida; el conteo sale del código de salida)",
    " (security.md and coding-rules.md regenerated; previous copies as .bak)":
        " (security.md y coding-rules.md regenerados; copias anteriores como .bak)",
    " -> mark added (the content does not change)":
        " -> marca añadida (el contenido no cambia)",
    " -> not touched; the new one is in {written}: compare them, carry your changes to the new one and rename it to the standard's name; after renaming it, run `{STANDARDS_REGENERATE_COMMAND}` again to regenerate AGENTS.md/CLAUDE.md":
        " -> no se toca; el nuevo está en {written}: compáralos, lleva tus cambios al nuevo y renómbralo al nombre del estándar; después de renombrarlo, vuelve a ejecutar `{STANDARDS_REGENERATE_COMMAND}` para regenerar AGENTS.md/CLAUDE.md",
    " -> not touched; the new one is in {written}: compare them, carry your changes to the new one and rename it to the workflow's name":
        " -> no se toca; el nuevo está en {written}: compáralos, lleva tus cambios al nuevo y renómbralo al nombre del workflow",
    " -> replaced (copy in .rapid-os/backups/)":
        " -> reemplazado (copia en .rapid-os/backups/)",
    " -> written":
        " -> escrito",
    " 1) Context7 (up-to-date library documentation)":
        " 1) Context7 (Documentación actualizada de librerías)",
    " 1) New project (Start)":
        " 1) Nuevo Proyecto (Start)",
    " 1) Paste or import a file (.md, .txt)":
        " 1) Pegar o importar un archivo (.md, .txt)",
    " 1) mvp        (Speed)":
        " 1) mvp        (Velocidad)",
    " 2) Firecrawl (web crawling and data extraction)":
        " 2) Firecrawl (Rastreo web y extracción de datos)",
    " 2) Refactoring (Refine)":
        " 2) Refactorización (Refine)",
    " 2) Write it here (finish with two empty lines)":
        " 2) Escribirlo aquí (termina con dos líneas vacías)",
    " 2) corporate  (Security)":
        " 2) corporate  (Seguridad)",
    " 3) Leave it to your agent (/rapid-init)":
        " 3) Dejarlo para tu agente (/rapid-init)",
    " 3) prototype  (Exploration: proof of concept, hackathon)":
        " 3) prototype  (Exploración: prueba de concepto, hackathon)",
    " 4) Skip":
        " 4) Omitir",
    " Agent files regenerated.":
        " Archivos de los agentes regenerados.",
    " E.g.: rapid skill add vercel-labs/agent-skills":
        " Ej: rapid skill add vercel-labs/agent-skills",
    " Fix it with `rapid setup set test-command '<command>'`.":
        " Corrígelo con `rapid setup set test-command '<comando>'`.",
    " For this project's stacks the catalog proposes {per_component}. Apply it with `rapid setup set test-command --recommended`.":
        " El catálogo propone, para los stacks de este proyecto, {per_component}. Aplícalo con `rapid setup set test-command --recommended`.",
    " No changes.":
        " Sin cambios.",
    " Use 'rapid skill add <name>' to install thousands of community skills.":
        " Usa 'rapid skill add <nombre>' para instalar miles de skills de la comunidad.",
    "## PROJECT CONTEXT\n":
        "## CONTEXTO DEL PROYECTO\n",
    "'extras' in .rapid-os/config.json has values Rapid OS does not know ({value}); they are ignored.":
        "'extras' de .rapid-os/config.json tiene valores que Rapid OS no conoce ({value}); se ignoran.",
    "'rapid extras use' writes the project's .rapid-os/config.json: run it in a Rapid OS project (after 'rapid init' or 'rapid setup').":
        "'rapid extras use' escribe .rapid-os/config.json del proyecto: ejecútalo en un proyecto Rapid OS (después de 'rapid init' o 'rapid setup').",
    "'{CI_REGENERATE_COMMAND}' does not overwrite it: it writes the new one next to it as .new so you can compare them.":
        "'{CI_REGENERATE_COMMAND}' no lo pisa: escribe el nuevo al lado como .new para compararlos.",
    "'{STANDARDS_REGENERATE_COMMAND}' adds the mark in place (the content does not change).":
        "'{STANDARDS_REGENERATE_COMMAND}' le añade la marca en su sitio (el contenido no cambia).",
    "'{STANDARDS_REGENERATE_COMMAND}' does not overwrite it: it writes the new one next to it as .new so you can compare them.":
        "'{STANDARDS_REGENERATE_COMMAND}' no lo pisa: escribe el nuevo al lado como .new para compararlos.",
    "'{local_path}' is a directory, not a file.":
        "'{local_path}' es un directorio, no un archivo.",
    "'{local_path}' is empty.":
        "'{local_path}' está vacío.",
    "(previous) {value}":
        "(previa) {value}",
    "(the spec has no acceptance criteria)":
        "(la spec no tiene criterios de aceptación)",
    "- Create the folder structure first.\n":
        "- Crea primero la estructura de carpetas.\n",
    "- Set up the base environment.\n":
        "- Configura el entorno base.\n",
    "--accept-reproduction only applies when the check is inconclusive.":
        "--accept-reproduction solo vale cuando la comprobación no es concluyente.",
    "--agents <list>":
        "--agents <lista>",
    "--hooks writes the hooks into the project (.claude/settings.json, .cursor/hooks.json, .codex/hooks.json...): run this command inside a Rapid OS project (the folder with .rapid-os/), or drop --hooks to install only the global skills.":
        "--hooks escribe los hooks en el proyecto (.claude/settings.json, .cursor/hooks.json, .codex/hooks.json...): ejecuta este comando dentro de un proyecto Rapid OS (la carpeta con .rapid-os/), o quita --hooks para instalar solo los skills globales.",
    "--merge did not integrate the worktree: the verdict was {value}.":
        "--merge no integró el worktree: el veredicto fue {value}.",
    ". Where the composition goes: {composition}":
        ". Dónde va la composición: {composition}",
    "1.  **ANALYSIS**: Read `business.md` and compare it with the current code.\n":
        "1.  **ANÁLISIS**: Lee `business.md` y compara con el código actual.\n",
    "1. Do not invent rules that contradict `business.md`.\n":
        "1. No inventes reglas que contradigan `business.md`.\n",
    "2.  **DETECTION**: Find violations of the new rules.\n":
        "2.  **DETECCIÓN**: Identifica violaciones a las nuevas reglas.\n",
    "2. If information is missing, ASK.\n":
        "2. Si falta información, PREGUNTA.\n",
    "3.  **PLAN**: List the changes before making them.\n":
        "3.  **PLAN**: Enumera los cambios antes de ejecutar.\n",
    "3. Use Clean Architecture and SOLID principles.\n":
        "3. Usa Clean Architecture y principios SOLID.\n",
    "4.  **ACTION**: Refactor, putting maintainability and compliance with the rules first.\n":
        "4.  **ACCIÓN**: Refactoriza priorizando la mantenibilidad y el cumplimiento de normas.\n",
    "; Codex runs them once you trust them with /hooks":
        "; Codex los ejecuta cuando confíes en ellos con /hooks",
    "; Copilot runs them in a trusted folder":
        "; Copilot los ejecuta en una carpeta de confianza",
    "; OpenCode loads the plugin when it opens the project":
        "; OpenCode carga el plugin al abrir el proyecto",
    "; Pi loads the extension once you trust the project with /trust":
        "; Pi carga la extensión cuando confías en el proyecto con /trust",
    "A Kotlin SQL library with a DSL and DAO. It does not apply its migration scripts: they are integrated into Flyway or Liquibase (Exposed offers no integration of its own with Liquibase).":
        "Librería SQL de Kotlin con DSL y DAO. No aplica sus scripts de migración: se integran en Flyway o Liquibase (Exposed no ofrece integración propia con Liquibase).",
    "A TypeScript ORM without its own engine: the schema is code and drizzle-kit generates SQL migrations.":
        "ORM de TypeScript sin motor propio: el esquema es código y drizzle-kit genera migraciones SQL.",
    "A TypeScript ORM without its own engine: the schema is code and drizzle-kit generates SQL migrations. In Workers it connects through Hyperdrive with `pg` ≥ 8.16.3 or `mysql2` ≥ 3.13.0 (Drizzle ≥ 0.26.2 on PostgreSQL). The migrations run from CI or locally against the direct connection string (`DATABASE_URL`), not from the Worker.":
        "ORM de TypeScript sin motor propio: el esquema es código y drizzle-kit genera migraciones SQL. En Workers conecta por Hyperdrive con `pg` ≥ 8.16.3 o `mysql2` ≥ 3.13.0 (Drizzle ≥ 0.26.2 en PostgreSQL). Las migraciones corren desde CI o local contra la cadena directa (`DATABASE_URL`), no desde el Worker.",
    "A full ORM. `AutoMigrate` does not drop columns or version: use versioned migrations. Migrations with goose (`GOOSE_DRIVER` and `GOOSE_DBSTRING` give the engine and the connection); golang-migrate is the alternative.":
        "ORM completo. `AutoMigrate` no borra columnas ni versiona: usa migraciones versionadas. Migraciones con goose (`GOOSE_DRIVER` y `GOOSE_DBSTRING` dan el motor y la conexión); golang-migrate es la alternativa.",
    "A minimal suggestion of the stack, not a decision: the person decides.":
        "Una sugerencia mínima del stack, no una decisión: la persona decide.",
    "A person must confirm the merge in their own terminal.":
        "El merge debe confirmarlo una persona en su propia terminal.",
    "A standard's template could not be read: {exc}":
        "No se pudo leer la plantilla de un estándar: {exc}",
    "A typed SQL query builder, not an ORM: the migrations are written by hand and run with its `Migrator` or with the optional kysely-ctl CLI (`kysely init` creates its configuration). MariaDB only has a third-party dialect: out.":
        "Query builder de SQL con tipos, no un ORM: las migraciones se escriben a mano y corren con su `Migrator` o con la CLI opcional kysely-ctl (`kysely init` crea su configuración). MariaDB solo tiene dialecto de terceros: fuera.",
    "A typed SQL query builder, not an ORM: the migrations are written by hand and run with its `Migrator` or with the optional kysely-ctl CLI (`kysely init` creates its configuration). MariaDB only has a third-party dialect: out. In Workers it connects through Hyperdrive with `pg` ≥ 8.16.3 or `mysql2` ≥ 3.13.0 (Kysely ≥ 0.26.3 on PostgreSQL).":
        "Query builder de SQL con tipos, no un ORM: las migraciones se escriben a mano y corren con su `Migrator` o con la CLI opcional kysely-ctl (`kysely init` crea su configuración). MariaDB solo tiene dialecto de terceros: fuera. En Workers conecta por Hyperdrive con `pg` ≥ 8.16.3 o `mysql2` ≥ 3.13.0 (Kysely ≥ 0.26.3 en PostgreSQL).",
    "AGENTS.md / CLAUDE.md regenerated with the new standards.":
        "AGENTS.md / CLAUDE.md regenerados con los estándares nuevos.",
    "AI agent services in TypeScript (with ai=yes)":
        "servicios de agentes de IA en TypeScript (con ai=yes)",
    "AI agents and data pipelines (with ai=yes)":
        "agentes de IA y pipelines de datos (con ai=yes)",
    "APIs deployed as a binary in containers":
        "APIs que se despliegan como un binario en contenedores",
    "ASGI and asyncio (async def for I/O); the CPython GIL limits CPU parallelism within a process":
        "ASGI y asyncio (async def para E/S); el GIL de CPython limita el paralelismo de CPU dentro de un proceso",
    "Acceptance criteria (acceptance.md of the run's revision):":
        "Criterios de aceptación (acceptance.md de la revisión del run):",
    "Acceptance criteria:":
        "Criterios de aceptación:",
    "Acceptance criteria: ":
        "Criterios de aceptación: ",
    "Accepted by {value}: {what}, reason \"{value2}\" ({id})":
        "Aceptado por {value}: {what}, motivo «{value2}» ({id})",
    "ActiveModel validations on each model: they apply in the application, not to writes made outside it.":
        "Validaciones de ActiveModel en cada modelo: aplican en la aplicación, no a las escrituras hechas fuera de ella.",
    "Added .codegraph/ to .gitignore.":
        "Añadido .codegraph/ a .gitignore.",
    "Affected files/modules, if known: ":
        "Archivos/módulos afectados si se conocen: ",
    "After renaming it, run '{STANDARDS_REGENERATE_COMMAND}' to regenerate AGENTS.md/CLAUDE.md.":
        "Después de renombrarlo, ejecuta '{STANDARDS_REGENERATE_COMMAND}' para regenerar AGENTS.md/CLAUDE.md.",
    "An ORM and query builder with types checked at compile time.":
        "ORM y query builder con tipos verificados al compilar.",
    "An asynchronous ODM on PyMongo; it includes data and schema migrations.":
        "ODM asíncrono sobre PyMongo; incluye migraciones de datos y de esquema.",
    "An asynchronous and dynamic ORM, built on sqlx (`sea-orm-cli migrate init` creates the migrations folder).":
        "ORM asíncrono y dinámico, construido sobre sqlx (`sea-orm-cli migrate init` crea la carpeta de migraciones).",
    "An entity framework whose schema is Go code; its versioned migrations are generated with Atlas.":
        "Framework de entidades cuyo esquema es código Go; sus migraciones versionadas se generan con Atlas.",
    "Android builds on macOS, Linux or Windows; building and publishing for iOS needs macOS with Xcode":
        "Android compila en macOS, Linux o Windows; compilar y publicar para iOS necesita macOS con Xcode",
    "Android only; the AndroidX libraries require Android 7 (API 24) or later by default, and Google Play requires targeting Android 16 (API 36) for new apps and updates":
        "solo Android; las bibliotecas de AndroidX piden por defecto Android 7 (API 24) o posterior, y Google Play exige apuntar a Android 16 (API 36) en apps nuevas y actualizaciones",
    "Architecture OK according to {delegate}.":
        "Arquitectura OK según {delegate}.",
    "Architecture OK: {checked} file(s) in {modules_count} module(s).":
        "Arquitectura OK: {checked} archivo(s) en {modules_count} módulo(s).",
    "Ask the questions the brief does not answer. Recommend one option and one alternative, and explain the difference with the catalog's factors applied to this product (e.g. memory use and concurrency against development speed). ":
        "Haz las preguntas que el brief no responda. Recomienda una opción y una alternativa, y explica la diferencia con los factors del catálogo aplicados a este producto (p. ej. consumo de memoria y concurrencia frente a velocidad de desarrollo). ",
    "AsyncSession on asyncpg or asyncmy; Alembic ships the `alembic init -t async` template. It does not run on Python Workers: async SQLAlchemy needs greenlet, which that environment does not have.":
        "AsyncSession sobre asyncpg o asyncmy; Alembic trae la plantilla `alembic init -t async`. No corre en Python Workers: SQLAlchemy async necesita greenlet, que ese entorno no tiene.",
    "Before the person decides, check online the versions and claims of the recommended option and of the alternative in their official sources (your harness's web tools or Context7), cite the URL and the date and record it with `rapid setup research`; if something differs from the catalog, tell the person and do not change the recommendation on your own. Without web access, say so and go on.":
        "Antes de que la persona decida, comprueba en línea las versiones y afirmaciones de la opción recomendada y de la alternativa en sus fuentes oficiales (herramientas web de tu harness o Context7), cita URL y fecha y regístralo con `rapid setup research`; si algo difiere del catálogo, díselo a la persona y no cambies la recomendación por tu cuenta. Sin acceso web, dilo y sigue.",
    "Built on SQLAlchemy and Pydantic, by the same author as FastAPI; it supports the SQLAlchemy databases. FastAPI says to use Alembic directly for the migrations.":
        "Basado en SQLAlchemy y Pydantic, del mismo autor que FastAPI; admite las bases de SQLAlchemy. FastAPI indica usar Alembic directamente para las migraciones.",
    "Business API in Python with FastAPI, Pydantic and asynchronous SQLAlchemy.":
        "API de negocio en Python con FastAPI, Pydantic y SQLAlchemy asíncrono.",
    "Business goal: ":
        "Objetivo de negocio: ",
    "Business rules: ":
        "Reglas de negocio: ",
    "C# API with ASP.NET Core: Minimal APIs or controllers, Entity Framework Core and Microsoft tooling.":
        "API en C# con ASP.NET Core: Minimal APIs o controladores, Entity Framework Core y herramientas de Microsoft.",
    "CLI: `supabase init`, `supabase start` (needs a container runtime such as Docker), `supabase db reset`, `supabase test db`":
        "CLI: `supabase init`, `supabase start` (necesita un runtime de contenedores como Docker), `supabase db reset`, `supabase test db`",
    "CPU parallelism within a process is needed":
        "se necesita paralelismo de CPU dentro de un proceso",
    "Calling Vercel Skills to install '{validated_skill}'...":
        "Invocando Vercel Skills para instalar '{validated_skill}'...",
    "Capabilities lock written to: {lock_path} ({profiles_count} profiles)":
        "Capabilities lock escrito en: {lock_path} ({profiles_count} profiles)",
    "Changes that will go into the commit (git -C \"{workspace}\" status --short):":
        "Cambios que entrarán al commit (git -C \"{workspace}\" status --short):",
    "Check the `claims` of each option (or, without them, what the catalog says about its version) in the official sources; `checked` is the date the catalog was reviewed. Record each checked option with `command`; with `differs`, add `--note` with what the source says. Recording decides nothing.":
        "Comprueba las `claims` de cada opción (o, sin ellas, lo que el catálogo afirma de su versión) en las fuentes oficiales; `checked` es la fecha en que se revisó el catálogo. Registra cada opción comprobada con `command`; con `differs`, añade `--note` con lo que dice la fuente. Registrar no decide nada.",
    "Check {shown} as done in {brief_file}":
        "Marca {shown} como hecha en {brief_file}",
    "Checking that the run's tests fail without the implementation...":
        "Comprobando que los tests del run fallan sin la implementación...",
    "Choose the MCP scope for {value}":
        "Selecciona scope MCP para {value}",
    "Closing the worktree by hand:":
        "Cierre manual del worktree:",
    "Cloud Functions can have cold starts on functions without active instances":
        "Cloud Functions puede tener arranque en frío en funciones sin instancias activas",
    "Cloud Functions for Firebase (Node.js 20 and 22); privileged work, with the Admin SDK, goes in functions or servers":
        "Cloud Functions for Firebase (Node.js 20 y 22); lo privilegiado, con el Admin SDK, va en funciones o servidores",
    "CodeGraph is installed with npm and Node.js/npm is not available: install Node.js (LTS) and run the command again.":
        "CodeGraph se instala con npm y Node.js/npm no está disponible: instala Node.js (LTS) y vuelve a ejecutar el comando.",
    "CodeGraph registered. Restart the agent; in each project: 'codegraph init' and 'rapid extras use codegraph'.":
        "CodeGraph registrado. Reinicia el agente; en cada proyecto: 'codegraph init' y 'rapid extras use codegraph'.",
    "CodeGraph {version} is already installed; npm install is skipped.":
        "CodeGraph {version} ya está instalado; se omite npm install.",
    "Commit {short_hash} ({subject}) created on rapid/{run_id} and merged into {value}.":
        "Commit {short_hash} ({subject}) creado en rapid/{run_id} y mergeado en {value}.",
    "Complete the documentation with /rapid-init or rapid setup next":
        "Completa la documentación con /rapid-init o rapid setup next",
    "Configuring MCP...":
        "Configurando MCP...",
    "Containment error while installing a local skill: {exc}":
        "Containment error al instalar skill local: {exc}",
    "Content-focused site in Astro with TypeScript: zero JavaScript by default and islands of interactivity.":
        "Sitio orientado a contenido en Astro con TypeScript: cero JavaScript por defecto e islas de interactividad.",
    "Could not read '{local_path}': {exc}":
        "No se pudo leer '{local_path}': {exc}",
    "Creates firebase.json, the rules and the functions folder, and configures the emulators. Requires the Firebase CLI installed.":
        "Crea firebase.json, las reglas y la carpeta de funciones, y configura los emuladores. Requiere la CLI de Firebase instalada.",
    "Creates supabase/ (config.toml, migrations, functions and tests). Requires the Supabase CLI installed.":
        "Crea supabase/ (config.toml, migraciones, funciones y pruebas). Requiere la CLI de Supabase instalada.",
    "Dart with static types and sound null safety, required since Dart 3":
        "Dart con tipos estáticos y null safety sólida, obligatoria desde Dart 3",
    "Data access: {name} is the only option of '{id}' for {engine}; it is set.":
        "Acceso a datos: {name} es la única opción de '{id}' para {engine}; queda fijada.",
    "Data impact: ":
        "Impacto en datos: ",
    "Documentation site built with Docusaurus.":
        "Sitio de documentación construido con Docusaurus.",
    "Does it need real time (chat, collaboration, live notifications)?":
        "¿Necesita tiempo real (chat, colaboración, notificaciones en vivo)?",
    "EAS Build builds iOS and Android in the cloud from macOS, Linux or Windows; building iOS locally needs macOS with Xcode":
        "EAS Build compila iOS y Android en la nube desde macOS, Linux o Windows; compilar iOS en local necesita macOS con Xcode",
    "EAS Update publishes JavaScript and asset changes without going through the store; a native change needs a new build":
        "EAS Update publica cambios de JavaScript y recursos sin pasar por la tienda; un cambio nativo necesita una compilación nueva",
    "Edge Functions in TypeScript on Deno (`supabase functions new`, `supabase functions serve`); privileged work goes there, not in the client":
        "Edge Functions en TypeScript sobre Deno (`supabase functions new`, `supabase functions serve`); lo privilegiado va ahí, no en el cliente",
    "Edge cases: ":
        "Casos borde: ",
    "Emulator Suite: `firebase emulators:start` and `firebase emulators:exec`; the emulators are not for production":
        "Emulator Suite: `firebase emulators:start` y `firebase emulators:exec`; los emuladores no son para producción",
    "Enterprise systems in Java with Spring Boot and Spring Modulith.":
        "Sistemas empresariales en Java con Spring Boot y Spring Modulith.",
    "Enterprise systems in Kotlin with Spring Boot and Spring Modulith.":
        "Sistemas empresariales en Kotlin con Spring Boot y Spring Modulith.",
    "Every draft is confirmed; there is nothing else to review":
        "Todos los borradores quedaron confirmados; no hay nada más que revisar",
    "Evidence '{id}' ({value}) recorded for run '{run_id}'.":
        "Evidence '{id}' ({value}) registrada para run '{run_id}'.",
    "Execution policy initialized in: {written_path}":
        "Execution policy inicializada en: {written_path}",
    "Exploration {id} ({outcome}): {hypothesis}":
        "Exploración {id} ({outcome}): {hypothesis}",
    "Expo SDK and community modules; your own native code goes in an Expo module (Swift and Kotlin) and a development build":
        "módulos del SDK de Expo y de la comunidad; el código nativo propio va en un módulo de Expo (Swift y Kotlin) y una compilación de desarrollo",
    "Firebase Authentication; the security rules authorize with request.auth and App Check verifies that the client is your app":
        "Firebase Authentication; las reglas de seguridad autorizan con request.auth y App Check verifica que el cliente sea tu app",
    "Firebase: Google's Firestore (documents), Authentication, Storage and Cloud Functions; security lives in the security rules and App Check.":
        "Firebase: Firestore (documentos), Authentication, Storage y Cloud Functions de Google; la seguridad vive en las reglas de seguridad y App Check.",
    "Firestore syncs changes in real time to the subscribed clients":
        "Firestore sincroniza cambios en tiempo real hacia los clientes suscritos",
    "Firestore with real-time listeners; Cloud Functions are stateless functions":
        "Firestore con escuchas en tiempo real; Cloud Functions son funciones sin estado",
    "Full-stack application in Nuxt (Vue) with TypeScript: universal rendering and server routes with Nitro.":
        "Aplicación full-stack en Nuxt (Vue) con TypeScript: renderizado universal y rutas de servidor con Nitro.",
    "Full-stack application in SvelteKit with TypeScript: server rendering and +server endpoints.":
        "Aplicación full-stack en SvelteKit con TypeScript: renderizado en servidor y endpoints +server.",
    "Full-stack web application in Next.js with TypeScript: interface and Route Handlers in the same project.":
        "Aplicación web full-stack en Next.js con TypeScript: interfaz y Route Handlers en el mismo proyecto.",
    "Git repository created on the branch {branch} (Rapid OS observes the changes with git)":
        "Repositorio git creado en la rama {branch} (Rapid OS observa los cambios con git)",
    "Give the name (e.g. vercel-labs/agent-skills).":
        "Especifica el nombre (ej. vercel-labs/agent-skills).",
    "Give the name of the local template.":
        "Especifica el nombre del template local.",
    "Gradle with JDK 17 or later; it builds on Windows, macOS, Linux and ChromeOS with Android Studio or with the command line alone":
        "Gradle con JDK 17 o posterior; compila en Windows, macOS, Linux y ChromeOS con Android Studio o solo con la línea de comandos",
    "Graduate the prototype? [y/N]: ":
        "¿Graduar el prototipo? [s/N]: ",
    "HTTP services in Go with the standard library: a self-contained binary and concurrency with goroutines.":
        "Servicios HTTP en Go con la biblioteca estándar: binario autocontenido y concurrencia con goroutines.",
    "HTTP services in Rust with Axum and Tokio: no garbage collector and strong static typing.":
        "Servicios HTTP en Rust con Axum y Tokio: sin recolector de basura y con tipado estático fuerte.",
    "Hardening findings:":
        "Hallazgos de hardening:",
    "Harness profile '{id}' written to: {path}":
        "Harness profile '{id}' escrito en: {path}",
    "I could not check {shown} in {brief_file} ({exc}); check it by hand":
        "No pude marcar {shown} en {brief_file} ({exc}); márcala a mano",
    "If the person delegates the decision (\"you decide\"), choose with the catalog's reasons, tell them which one you chose and why, and record the decision as taken by the agent with `--decided-by agent` (it is added to the command). A decision of the person goes without that flag. Never mark as decided by the person one they did not take.":
        "Si la persona delega la decisión («decide tú»), elige tú con las razones del catálogo, dile cuál elegiste y por qué, y registra la decisión como tomada por el agente con `--decided-by agent` (se añade al comando). Una decisión de la persona va sin esa bandera. Nunca marques como decidida por la persona una que ella no tomó.",
    "If the person delegates the decision (\"you decide\"), choose with those reasons, tell them which one you chose and why, and record it with `--decided-by agent`.":
        "Si la persona delega la decisión («decide tú»), elige tú con esas razones, dile cuál elegiste y por qué, y regístrala con `--decided-by agent`.",
    "If the person reviews the log and accepts the reproduction without checking, they decide it in their terminal: rapid task done {target_task_id} --accept-reproduction --reason \"<reason>\"":
        "Si la persona revisa el log y acepta la reproducción sin comprobar, la decide ella en su terminal: rapid task done {target_task_id} --accept-reproduction --reason \"<motivo>\"",
    "Image description: ":
        "Descripción imagen: ",
    "Implement the feature described in **SPECS.md** step by step.\n":
        "Implementa la funcionalidad descrita en **SPECS.md** paso a paso.\n",
    "Implementation tasks: ":
        "Tareas de implementación: ",
    "In a prototype the test command is optional: propose the stack's, and if the person does not want tests yet, set it to none.":
        "En un prototipo el comando de test es opcional: propón el del stack, y si la persona no quiere tests todavía, fíjalo como none.",
    "Initializing Rapid OS...":
        "Inicializando Rapid OS...",
    "Initiative name: ":
        "Nombre iniciativa: ",
    "Install git: Rapid OS runs need it to observe the changes":
        "Instala git: los runs de Rapid OS lo necesitan para observar los cambios",
    "Installing local template '{safe_skill_name}'...":
        "Instalando template local '{safe_skill_name}'...",
    "Integrate the run {run_id}? [y/N] ":
        "¿Integrar el run {run_id}? [s/N] ",
    "Invalid answer. Use y/n, or 0 to cancel.":
        "Respuesta no valida. Usa y/n o 0 para cancelar.",
    "Invalid configuration in {config_file} ({status}): {error}":
        "Configuracion invalida en {config_file} ({status}): {error}",
    "Invalid option. Use 1, 2, 3 or 4.":
        "Opción no válida. Usa 1, 2, 3 o 4.",
    "Invalid option. Use a number from the list, or 0 to exit.":
        "Opcion no valida. Usa un numero de la lista o 0 para salir.",
    "Invalid remote skill reference: {exc}":
        "Referencia de skill remota invalida: {exc}",
    "Is there intensive compute or AI/ML features?":
        "¿Hay cómputo intensivo o funcionalidades de IA/ML?",
    "Isolation:     {NO_ISOLATION_LINE}":
        "Aislamiento:   {NO_ISOLATION_LINE}",
    "It becomes a project rule: the agent follows it in every run without questioning it. You can turn it back into a draft with rapid setup doc <id> --reopen.":
        "Pasa a ser una regla del proyecto: el agente la cumple en cada run sin cuestionarla. Puedes devolverla a borrador con rapid setup doc <id> --reopen.",
    "It comes with Django; the migrations come from the models.":
        "Viene con Django; las migraciones salen de los modelos.",
    "It does not apply here: {source} takes precedence.":
        "Aquí no se aplica: manda {source}.",
    "It is not part of the test command (gate.tests passes without Docker or Java): it runs in the CI job and the person runs it with the provider up.":
        "No va en el comando de test (gate.tests pasa sin Docker ni Java): corre en el job de CI y la persona lo ejecuta con el proveedor levantado.",
    "It stays as an assumption: the agent receives it under the notice 'Assumptions drafted by the agent, not confirmed by the person', may question it, warns you at the start of each run and asks you before implementing something that depends on it. rapid start and rapid next list it as unconfirmed, and rapid validate and rapid doctor warn with RAPID1408. Confirm it whenever you want with rapid setup doc <id> --confirm.":
        "Queda como supuesto: el agente la recibe bajo el aviso 'Supuestos redactados por el agente, no confirmados por la persona', puede cuestionarla, te avisa al empezar cada run y te pregunta antes de implementar algo que dependa de ella. rapid start y rapid next la listan como sin confirmar, y rapid validate y rapid doctor avisan con RAPID1408. La confirmas cuando quieras con rapid setup doc <id> --confirm.",
    "JPA repositories on Hibernate. Versioned SQL migrations in `db/migration`, which Spring Boot applies at startup with `spring-boot-starter-flyway`; Liquibase (`liquibase update`) is the alternative.":
        "Repositorios JPA sobre Hibernate. Migraciones SQL versionadas en `db/migration`, que Spring Boot aplica al arrancar con `spring-boot-starter-flyway`; Liquibase (`liquibase update`) es la alternativa.",
    "JVM platform threads; virtual threads are available since Java 21":
        "hilos de la plataforma JVM; los hilos virtuales están disponibles desde Java 21",
    "Kotlin coroutines and flows between layers, with the main thread reserved for the interface":
        "corrutinas y flows de Kotlin entre capas, con el hilo principal reservado a la interfaz",
    "Kotlin with static types and nullability in the type system":
        "Kotlin con tipos estáticos y nulabilidad en el sistema de tipos",
    "Language saved in {path}.":
        "Idioma guardado en {path}.",
    "Language: {language} ({source})":
        "Idioma: {language} ({source})",
    "Laravel's ORM.":
        "El ORM de Laravel.",
    "Lay out the initial project following `tech-stack.md`.\n":
        "Estructura el proyecto inicial siguiendo el `tech-stack.md`.\n",
    "Line endings rule added by Rapid OS: commit it in the first commit":
        "Regla de finales de línea añadida por Rapid OS: súbela en el primer commit",
    "Local services added by Rapid OS: review them before starting them":
        "Servicios locales añadidos por Rapid OS: revísalos antes de levantarlos",
    "Local skill enabled.":
        "Skill local activada.",
    "MCP configuration ({ide}, {value}): {written_path}":
        "Configuracion MCP ({ide}, {value}): {written_path}",
    "MCP configuration cancelled.":
        "Configuracion MCP cancelada.",
    "MVPs and small teams that want auth, database, storage and realtime without writing a backend":
        "MVPs y equipos pequeños que quieren auth, base de datos, almacenamiento y realtime sin escribir un backend",
    "Main flow: ":
        "Flujo principal: ",
    "Mobile app for iOS and Android with Flutter, in Dart.":
        "App móvil para iOS y Android con Flutter, en Dart.",
    "Mobile app for iOS and Android with React Native and Expo, in TypeScript.":
        "App móvil para iOS y Android con React Native y Expo, en TypeScript.",
    "Mode [1]: ":
        "Modo [1]: ",
    "Models each collection with a schema.":
        "Modela cada colección con un esquema.",
    "MongoDB schema validation: `$jsonSchema` rules on each collection, declared in the repository.":
        "Validación de esquema de MongoDB: reglas `$jsonSchema` en cada colección, declaradas en el repositorio.",
    "Mongoose schemas: the validators are declared on each `SchemaType` and run in the application.":
        "Esquemas de Mongoose: los validadores se declaran en cada `SchemaType` y corren en la aplicación.",
    "Name of the local template: ":
        "Nombre del template local: ",
    "Native Android app in Kotlin with Jetpack Compose.":
        "App nativa de Android en Kotlin con Jetpack Compose.",
    "Native iOS app in Swift with SwiftUI.":
        "App nativa de iOS en Swift con SwiftUI.",
    "NestJS ships the `@nestjs/mongoose` package. Models each collection with a schema.":
        "NestJS trae el paquete `@nestjs/mongoose`. Modela cada colección con un esquema.",
    "NestJS ships the `@nestjs/typeorm` package. `migration:run` works on `.js`: with TypeScript use the `typeorm-ts-node-commonjs` executable (or `typeorm-ts-node-esm` in ESM).":
        "NestJS trae el paquete `@nestjs/typeorm`. `migration:run` trabaja sobre `.js`: con TypeScript usa el ejecutable `typeorm-ts-node-commonjs` (o `typeorm-ts-node-esm` en ESM).",
    "Next step: a `rapid start refactor` run (or /rapid-refactor) with the spec \"move to a modular monolith\"; its gate.architecture checks the new rule.":
        "Siguiente paso: un run `rapid start refactor` (o /rapid-refactor) con la spec «migrar a monolito modular»; su gate.architecture comprueba la regla nueva.",
    "No EF Core model layer: the shape is set by the code and the collection's validation.":
        "Sin capa de modelos de EF Core: la forma la fija el código y la validación de la colección.",
    "No Rapid OS initialization was found for MCP.":
        "No se detecto inicializacion Rapid OS para MCP.",
    "No Rapid OS project was found. Run 'rapid init' first.":
        "No se detectó un proyecto Rapid OS. Ejecuta 'rapid init' primero.",
    "No baseline: new project":
        "Sin baseline: proyecto nuevo",
    "No isolation: the repository has no commits yet":
        "Sin aislamiento: el repositorio aún no tiene commits",
    "No model layer: the shape of each document is set by the code and the collection's validation.":
        "Sin capa de modelos: la forma de cada documento la fija el código y la validación de la colección.",
    "No modules in {roots}/ yet: nothing to check.":
        "Sin módulos todavía en {roots}/: nada que verificar.",
    "No new commit was created; {short_hash} ({subject}) was merged from rapid/{run_id} into {value}.":
        "No se creó un commit nuevo; se mergeó {short_hash} ({subject}) desde rapid/{run_id} en {value}.",
    "No new violations: {checked} file(s) in {modules_count} module(s).":
        "Sin violaciones nuevas: {checked} archivo(s) en {modules_count} módulo(s).",
    "No stack templates were found in {stacks_path}":
        "No se encontraron templates de stack en {stacks_path}",
    "No standards to regenerate: the stack or the archetype is missing (rapid setup).":
        "Sin estándares que regenerar: faltan el stack o el arquetipo (rapid setup).",
    "Not integrated: {merge_reason}. The run did finish.":
        "No se integró: {merge_reason}. El run sí quedó terminado.",
    "Note: '{target_task_id}' is the bugfix's fix task: the tests run even if you pass --no-check.":
        "Nota: '{target_task_id}' es la tarea de corrección del bugfix: se ejecutan los tests aunque pases --no-check.",
    "Note: in research 'task done' does not run test_command; the task '{target_task_id}' is closed ":
        "Nota: en research 'task done' no ejecuta test_command; la tarea '{target_task_id}' se cierra ",
    "Note: {note}":
        "Nota: {note}",
    "Object mapper over ADO.NET; you write the SQL and it includes no migrations: decide the tool in the data document.":
        "Mapeador de objetos sobre ADO.NET; escribes el SQL y no incluye migraciones: decide la herramienta en el documento de datos.",
    "Official MongoDB backend (6.1.0, Production/Stable on PyPI); its version follows Django's. The migrations have no DDL transactions, support indexes only in part and do not detect changes in embedded models.":
        "Backend oficial de MongoDB (6.1.0, Production/Stable en PyPI); la versión sigue a la de Django. Las migraciones no tienen transacciones de DDL, soportan los índices solo en parte y no detectan cambios en modelos embebidos.",
    "Official `mongodb/laravel-mongodb` integration, maintained by MongoDB, Inc.":
        "Integración oficial `mongodb/laravel-mongodb`, mantenida por MongoDB, Inc.",
    "Official driver; its async API replaces Motor, which MongoDB deprecated on May 14, 2026.":
        "Driver oficial; su API async sustituye a Motor, que MongoDB deprecó el 14 de mayo de 2026.",
    "Official provider, in active development: it does not support migrations, foreign keys or `Select` projections.":
        "Proveedor oficial, en desarrollo activo: no soporta migraciones, claves foráneas ni proyecciones `Select`.",
    "On Python Workers it is the only supported variant (\"only synchronous SQLAlchemy ORMs are supported\"), with `compatibility_date` 2026-09-08 or later and serializing the operations with an `asyncio.Lock`. Hyperdrive tested psycopg and pg8000 on PostgreSQL and pymysql on MySQL. Alembic runs from CI or locally, not from the Worker.":
        "En Python Workers es la única variante admitida («only synchronous SQLAlchemy ORMs are supported»), con `compatibility_date` 2026-09-08 o posterior y serializando las operaciones con un `asyncio.Lock`. Hyperdrive probó psycopg y pg8000 en PostgreSQL y pymysql en MySQL. Alembic corre desde CI o local, no desde el Worker.",
    "Operation cancelled.":
        "Operacion cancelada.",
    "Option (e.g. 1,2, or Enter for none): ":
        "Opción (ej. 1,2 o Enter para ninguna): ",
    "Option [1]: ":
        "Opción [1]: ",
    "Option [3]: ":
        "Opción [3]: ",
    "Option: ":
        "Opción: ",
    "Optional: it does not block rapid setup finish. Ask it together with the agents; without tools, the value is none. Then the person runs rapid mcp --ide all in their terminal: it writes these servers, and the database ones, in the format of each agent of the project, with the API keys as placeholders they fill in by hand.":
        "Opcional: no bloquea rapid setup finish. Pregúntalo junto con los agentes; sin herramientas, el valor es none. Después la persona ejecuta rapid mcp --ide all en su terminal: escribe estos servidores, y los de la base de datos, en el formato de cada agente del proyecto, con las claves de API como marcadores que completa a mano.",
    "Out of scope: ":
        "Fuera de alcance: ",
    "PHP with type declarations; Pint and PHPStan help keep the code consistent":
        "PHP con declaraciones de tipos; Pint y PHPStan ayudan a mantener el código consistente",
    "Pin Prisma ORM 7: the npm `latest` tag points to the 8 prerelease (8.0.0-rc), which replaces these commands with `prisma migration plan` and `prisma db migrate` and does not yet give stable support for MySQL or MariaDB. Prisma 7 does not support MongoDB either (use `mongodb` or Mongoose). `migrate dev` never runs in production.":
        "Fija Prisma ORM 7: el tag `latest` de npm apunta a la prerelease 8 (8.0.0-rc), que cambia estos comandos por `prisma migration plan` y `prisma db migrate` y aún no da soporte estable a MySQL ni a MariaDB. Prisma 7 tampoco admite MongoDB (usa `mongodb` o Mongoose). `migrate dev` nunca se ejecuta en producción.",
    "Pin Prisma ORM 7: the npm `latest` tag points to the 8 prerelease (8.0.0-rc), which replaces these commands with `prisma migration plan` and `prisma db migrate` and does not yet give stable support for MySQL or MariaDB. Prisma 7 does not support MongoDB either (use `mongodb` or Mongoose). `migrate dev` never runs in production. In Workers it connects through Hyperdrive with `pg` ≥ 8.16.3 and `@prisma/adapter-pg`; the Cloudflare guide only covers PostgreSQL.":
        "Fija Prisma ORM 7: el tag `latest` de npm apunta a la prerelease 8 (8.0.0-rc), que cambia estos comandos por `prisma migration plan` y `prisma db migrate` y aún no da soporte estable a MySQL ni a MariaDB. Prisma 7 tampoco admite MongoDB (usa `mongodb` o Mongoose). `migrate dev` nunca se ejecuta en producción. En Workers conecta por Hyperdrive con `pg` ≥ 8.16.3 y `@prisma/adapter-pg`; la guía de Cloudflare solo cubre PostgreSQL.",
    "Pin Prisma ORM 7: the npm `latest` tag points to the 8 prerelease (8.0.0-rc), which replaces these commands with `prisma migration plan` and `prisma db migrate` and does not yet give stable support for MySQL or MariaDB. Prisma 7 does not support MongoDB either (use `mongodb` or Mongoose). `migrate dev` never runs in production. NestJS documents it in its Prisma recipe, without a package of its own.":
        "Fija Prisma ORM 7: el tag `latest` de npm apunta a la prerelease 8 (8.0.0-rc), que cambia estos comandos por `prisma migration plan` y `prisma db migrate` y aún no da soporte estable a MySQL ni a MariaDB. Prisma 7 tampoco admite MongoDB (usa `mongodb` o Mongoose). `migrate dev` nunca se ejecuta en producción. NestJS lo documenta en su receta de Prisma, sin paquete propio.",
    "PostgreSQL with Npgsql; MySQL and MariaDB with the Pomelo provider.":
        "PostgreSQL con Npgsql; MySQL y MariaDB con el proveedor Pomelo.",
    "Postgres managed by the provider; the Edge Functions are stateless functions on the Deno runtime":
        "Postgres gestionado por el proveedor; las Edge Functions son funciones sin estado sobre el runtime de Deno",
    "Problem to solve: ":
        "Problema a resolver: ",
    "Project extras: {listed}.":
        "Extras del proyecto: {listed}.",
    "Prompt for the AI: ACT AS ARCHITECT. REFINE:\n\n{value}":
        "Prompt para IA: ACT AS ARCHITECT. REFINE:\n\n{value}",
    "Propose the services from the brief and the business rules, with a one-line reason for each. Check online the version of each engine you propose (`image` and `sources` in the catalog) and record it with `verify.command`. Start with the minimum: a database. Propose cache, queues or streaming only if the brief justifies them (e.g. payment webhooks with retries -> queue; bulk WhatsApp notifications -> queue), and mark them @later if the first story does not need them. The person decides; do not set anything without their answer.":
        "Propón los servicios a partir del brief y las reglas de negocio, con una línea de porqué por cada uno. Comprueba en línea la versión de cada motor que propongas (`image` y `sources` del catálogo) y regístralo con `verify.command`. Empieza por lo mínimo: una base de datos. Propón caché, colas o streaming solo si el brief lo justifica (p. ej. webhooks de pago con reintentos -> cola; notificaciones masivas por WhatsApp -> cola), y márcalos @later si no hacen falta para la primera historia. La persona decide; no fijes nada sin su respuesta.",
    "Puma with threads (RAILS_MAX_THREADS) and processes (WEB_CONCURRENCY); the GVL limits CPU parallelism per process":
        "Puma con hilos (RAILS_MAX_THREADS) y procesos (WEB_CONCURRENCY); el GVL limita el paralelismo de CPU por proceso",
    "Pydantic models: the shape is validated in the application when reading and writing.":
        "Modelos Pydantic: la forma se valida en la aplicación al leer y escribir.",
    "Queries checked at compile time, without a DSL; it is not an ORM.":
        "Consultas verificadas al compilar, sin DSL; no es un ORM.",
    "RAPID1001 A 'rapid run' subcommand is required.":
        "RAPID1001 Subcomando 'rapid run' requerido.",
    "RAPID1005 A 'rapid policy' subcommand is required.":
        "RAPID1005 Subcomando 'rapid policy' requerido.",
    "RAPID1102 A 'rapid harness' subcommand is required (use: list, show, init, lock, resolve).":
        "RAPID1102 Subcomando 'rapid harness' requerido (use: list, show, init, lock, resolve).",
    "RAPID1202 A 'rapid evidence' subcommand is required (use: list, show, add, verify).":
        "RAPID1202 Subcomando 'rapid evidence' requerido (use: list, show, add, verify).",
    "RAPID1221 A 'rapid eval' subcommand is required (use: run, list, show).":
        "RAPID1221 Subcomando 'rapid eval' requerido (use: run, list, show).",
    "RAPID1301 `rapid check` without a command runs the project's test_command, and none is configured. {TEST_COMMAND_FIX}, or pass the command after `--` (rapid check -- <argv...>).":
        "RAPID1301 `rapid check` sin comando ejecuta el test_command del proyecto, y no hay uno configurado. {TEST_COMMAND_FIX}, o pasa el comando después de `--` (rapid check -- <argv...>).",
    "RAPID1302 Interactive input required but stdin is not a terminal. Use {value} to run 'rapid init' unattended.":
        "RAPID1302 Entrada interactiva requerida pero stdin no es una terminal. Usa {value} para ejecutar 'rapid init' de forma desatendida.",
    "RAPID1306 A task subcommand is required (start, done, skip).":
        "RAPID1306 Subcomando de tarea requerido (start, done, skip).",
    "RAPID1318 A shortcuts subcommand is required (install, list, remove).":
        "RAPID1318 Subcomando de shortcuts requerido (install, list, remove).",
    "RAPID1341 --merge requires a written confirmation in an interactive terminal.":
        "RAPID1341 --merge requiere confirmación escrita en una terminal interactiva.",
    "RAPID1341 --merge requires an active run with a worktree.":
        "RAPID1341 --merge requiere un run activo con worktree.",
    "RAPID1342 The run {run_id} already ended ({value}); start a new one with rapid start.":
        "RAPID1342 El run {run_id} ya terminó ({value}); empieza uno nuevo con rapid start.",
    "RAPID1413 --project needs a language: rapid config language es --project.":
        "RAPID1413 --project necesita un idioma: rapid config language es --project.",
    "RAPID1413 --project stores the language in .rapid-os/config.json: run it inside a Rapid OS project.":
        "RAPID1413 --project guarda el idioma en .rapid-os/config.json: ejecútalo dentro de un proyecto Rapid OS.",
    "RAPID1413 A config subcommand is required (language).":
        "RAPID1413 Subcomando de config requerido (language).",
    "RAPID1413 A setup subcommand is required ({SETUP_SUBCOMMANDS}).":
        "RAPID1413 Subcomando de setup requerido ({SETUP_SUBCOMMANDS}).",
    "RAPID1413 Give the platform with --target. Available: {available_list}.":
        "RAPID1413 Indica la plataforma con --target. Disponibles: {available_list}.",
    "RAPID1413 I could not reopen {value} in {file} ({exc})":
        "RAPID1413 No pude reabrir {value} en {file} ({exc})",
    "RAPID1413 Unknown platform '{target}'. Available: {available_list}.":
        "RAPID1413 Plataforma desconocida '{target}'. Disponibles: {available_list}.",
    "RAPID1413 Unsupported language '{value}'. Use one of: {languages}.":
        "RAPID1413 Idioma no admitido '{value}'. Usa uno de: {languages}.",
    "RAPID1413 {path} could not be read ({exc}); nothing was written.":
        "RAPID1413 No se pudo leer {path} ({exc}); no se escribió nada.",
    "RAPID1413 {path} is not a JSON object; nothing was written.":
        "RAPID1413 {path} no es un objeto JSON; no se escribió nada.",
    "RAPID1413 {value} does not exist in the stories of {file}; nothing changed":
        "RAPID1413 {value} no existe en las historias de {file}; no cambió nada",
    "RAPID1414 The shortcuts and hooks run rapid from the agent's shell, and rapid is not on the PATH. Install it with the installer or with pipx.":
        "RAPID1414 Los shortcuts y hooks ejecutan rapid desde el shell del agente, y rapid no está en el PATH. Instálalo con el instalador o con pipx.",
    "RAPID1417 You are not in a project: the .rapid-os of this directory ({rapid_dir}) is the Rapid OS installation, not a project. Go to your project's folder and run the command again; nothing was written.":
        "RAPID1417 No estás en un proyecto: el .rapid-os de este directorio ({rapid_dir}) es la instalación de Rapid OS, no un proyecto. Entra en la carpeta de tu proyecto y vuelve a ejecutar el comando; esto no escribió nada.",
    "RAPID1420 An arch subcommand is required (check).":
        "RAPID1420 Subcomando de arch requerido (check).",
    "RAPID1431 '{gate_id}' is a human gate ({value}): `rapid run gate` cannot change it. A person approves it with `rapid approve {gate_id}` in their own terminal (or waives it with `--waive --reason TEXT`, or rejects it with `--reject --reason TEXT`).":
        "RAPID1431 '{gate_id}' es un gate humano ({value}): `rapid run gate` no puede cambiarlo. Una persona lo aprueba con `rapid approve {gate_id}` en su propia terminal (o lo dispensa con `--waive --reason TEXTO`, o lo rechaza con `--reject --reason TEXTO`).",
    "RAPID1439 '--accept-reproduction' needs a reason: --reason \"<reason>\".":
        "RAPID1439 '--accept-reproduction' necesita un motivo: --reason \"<motivo>\".",
    "RAPID1439 --accept-reproduction only applies to the fix task of a bugfix run.":
        "RAPID1439 --accept-reproduction solo vale para la tarea de corrección de un run bugfix.",
    "RAPID1440 `--accept-test-command` accepts a command other than test_command: pass it after `--`. Without a command, `rapid check` already runs the configured one.":
        "RAPID1440 `--accept-test-command` acepta un comando distinto del test_command: pásalo después de `--`. Sin comando, `rapid check` ya ejecuta el configurado.",
    "RAPID1440 `--accept-test-command` only applies to a check of gate.tests or gate.baseline (`rapid check --gate gate.tests --accept-test-command \"REASON\" -- <command>`).":
        "RAPID1440 `--accept-test-command` solo vale para un check de gate.tests o gate.baseline (`rapid check --gate gate.tests --accept-test-command \"MOTIVO\" -- <comando>`).",
    "RAPID1453 A signing subcommand is required (setup, status, remove).":
        "RAPID1453 Subcomando de signing requerido (setup, status, remove).",
    "RAPID1467 --accept-weak-tests asks in the terminal: it cannot be combined with --json.":
        "RAPID1467 --accept-weak-tests pregunta en la terminal: no se combina con --json.",
    "RAPID1467 --accept-weak-tests only applies to the check of the tests gate (`rapid check --gate {value} --accept-weak-tests \"REASON\"`).":
        "RAPID1467 --accept-weak-tests solo vale en el check del gate de tests (`rapid check --gate {value} --accept-weak-tests \"MOTIVO\"`).",
    "RAPID1467 This run does not check test strength: there is nothing to accept.":
        "RAPID1467 Este run no comprueba la fuerza de los tests: no hay nada que aceptar.",
    "RAPID703 Context conflict in '{category}': {sources_list} ({winner} wins)":
        "RAPID703 Conflicto de contexto en '{category}': {sources_list} (prevalece {winner})",
    "RAPID801 A 'rapid spec' subcommand is required.":
        "RAPID801 Subcomando 'rapid spec' requerido.",
    "Rails's ORM.":
        "El ORM de Rails.",
    "Rapid OS added this workflow; review it before the first commit":
        "Rapid OS añadió este workflow; revísalo antes del primer commit",
    "Rapid OS does not commit: review the changes and commit them yourself":
        "Rapid OS no hace commit: revisa los cambios y haz commit tú",
    "Rapid OS installed the Claude Code hooks (Stop, PreToolUse) in the project; the /rapid-* shortcuts were not copied here (install them once for your user with `rapid shortcuts install --global --harness claude`)":
        "Rapid OS instaló los hooks de Claude Code (Stop, PreToolUse) en el proyecto; los /rapid-* no se copiaron aquí (instálalos una vez para tu usuario con `rapid shortcuts install --global --harness claude`)",
    "Rapid OS installed the {label} hooks ({events_list}) in the project":
        "Rapid OS instaló los hooks de {label} ({events_list}) en el proyecto",
    "Rapid OS will add this workflow when the onboarding closes; review it before the first commit":
        "Rapid OS añadirá este workflow al cerrar el onboarding; revísalo antes del primer commit",
    "Read successfully: {name}":
        "Leído correctamente: {name}",
    "Realtime offers Broadcast, Presence and Postgres Changes; public connections last at most 24 hours unless the user is authenticated":
        "Realtime ofrece Broadcast, Presence y Postgres Changes; las conexiones públicas duran como máximo 24 horas salvo autenticación de usuario",
    "Recommend `recommended` and an alternative, with the `notes` of each option applied to this product. Before the person decides, check online what the catalog states about both in their official `sources`, cite URL and date and record it with `verify.command`; if something differs, tell the person and do not change the recommendation on your own. Without web access, say so and go on. The person decides.":
        "Recomienda `recommended` y una alternativa, con las `notes` de cada opción aplicadas a este producto. Antes de que la persona decida, comprueba en línea lo que el catálogo afirma de las dos en sus `sources` oficiales, cita URL y fecha y regístralo con `verify.command`; si algo difiere, díselo a la persona y no cambies la recomendación por tu cuenta. Sin acceso web, dilo y sigue. La persona decide.",
    "Reference added":
        "Referencia agregada",
    "Rejecting leaves {gate_id} in FAIL for this run; then comes `rapid abort` and a new run that addresses the reason.":
        "Rechazar deja {gate_id} en FAIL para este run; después toca `rapid abort` y un run nuevo que atienda el motivo.",
    "Repositories on JDBC, without the JPA layer. Versioned SQL migrations in `db/migration`, which Spring Boot applies at startup with `spring-boot-starter-flyway`; Liquibase (`liquibase update`) is the alternative.":
        "Repositorios sobre JDBC, sin la capa de JPA. Migraciones SQL versionadas en `db/migration`, que Spring Boot aplica al arrancar con `spring-boot-starter-flyway`; Liquibase (`liquibase update`) es la alternativa.",
    "Reproduction accepted without checking; {target_task_id} is closed.":
        "Reproducción aceptada sin comprobar; {target_task_id} se cierra.",
    "Run 'codegraph init' at the root of the project.":
        "Ejecuta 'codegraph init' en la raíz del proyecto.",
    "Run 'rapid extras install codegraph --harness <id>'.":
        "Ejecuta 'rapid extras install codegraph --harness <id>'.",
    "Run 'rapid extras install ponytail --harness <id>'.":
        "Ejecuta 'rapid extras install ponytail --harness <id>'.",
    "Run 'rapid extras install ponytail --harness {harness_id}'.":
        "Ejecuta 'rapid extras install ponytail --harness {harness_id}'.",
    "Run 'rapid setup finish' to add it (with open decisions, add that line to .gitattributes by hand). {LINE_ENDINGS_REPAIR}":
        "Ejecuta 'rapid setup finish' para añadirla (con decisiones abiertas, añade esa línea a .gitattributes a mano). {LINE_ENDINGS_REPAIR}",
    "Run 'rapid setup set archetype {value} --refresh' to regenerate security.md and coding-rules.md (a .bak copy is kept).":
        "Ejecuta 'rapid setup set archetype {value} --refresh' para regenerar security.md y coding-rules.md (queda copia .bak).",
    "Run '{CI_REGENERATE_COMMAND}' to regenerate them (an edited workflow is not overwritten: the new one is left next to it as .new).":
        "Ejecuta '{CI_REGENERATE_COMMAND}' para regenerarlos (un workflow editado no se pisa: el nuevo queda al lado como .new).",
    "Run '{CI_REGENERATE_COMMAND}': it replaces it (copy in .rapid-os/backups/).":
        "Ejecuta '{CI_REGENERATE_COMMAND}': lo reemplaza (copia en .rapid-os/backups/).",
    "Run '{STANDARDS_REGENERATE_COMMAND}' to regenerate them (an edited one, or one without the mark, is not overwritten: the new one is left next to it as .new).":
        "Ejecuta '{STANDARDS_REGENERATE_COMMAND}' para regenerarlos (uno editado o sin marca no se pisa: el nuevo queda al lado como .new).",
    "Run '{STANDARDS_REGENERATE_COMMAND}': it replaces it (copy in .rapid-os/backups/) and regenerates AGENTS.md/CLAUDE.md.":
        "Ejecuta '{STANDARDS_REGENERATE_COMMAND}': lo reemplaza (copia en .rapid-os/backups/) y regenera AGENTS.md/CLAUDE.md.",
    "Run '{id}' created (spec={spec_id}@r{spec_revision}, status={value}, class={value2}, risk={label})":
        "Run '{id}' creado (spec={spec_id}@r{spec_revision}, status={value}, class={value2}, risk={label})",
    "Run `rapid approve {gate_id}` in your terminal and answer y: approving {gate_id} {after_approve}.":
        "Ejecuta `rapid approve {gate_id}` en tu terminal y responde s: aprobar {gate_id} {after_approve}.",
    "SEO or server rendering are requirements from the start":
        "el SEO o el renderizado en servidor son requisitos desde el inicio",
    "SEO or server rendering are requirements from the start (use Nuxt)":
        "el SEO o el renderizado en servidor son requisitos desde el inicio (usa Nuxt)",
    "SEO or server rendering are requirements from the start (use SvelteKit)":
        "el SEO o el renderizado en servidor son requisitos desde el inicio (usa SvelteKit)",
    "SQL and Postgres are very widespread skills; Supabase as a platform is newer than Firebase":
        "SQL y Postgres son habilidades muy extendidas; Supabase como plataforma es más reciente que Firebase",
    "Setup is valid":
        "Setup válido",
    "Shortcuts installed: {written_count} file(s) written.":
        "Shortcuts instalados: {written_count} archivo(s) escritos.",
    "Single-page application in Angular: a full framework with TypeScript, dependency injection and a CLI.":
        "Aplicación de una sola página en Angular: framework completo con TypeScript, inyección de dependencias y CLI.",
    "Single-page application in React with Vite and TypeScript.":
        "Aplicación de una sola página en React con Vite y TypeScript.",
    "Single-page application in Svelte 5 with Vite and TypeScript.":
        "Aplicación de una sola página en Svelte 5 con Vite y TypeScript.",
    "Single-page application in Vue 3 with Vite and TypeScript.":
        "Aplicación de una sola página en Vue 3 con Vite y TypeScript.",
    "Skill '{validated_skill}' installed.":
        "Skill '{validated_skill}' instalada.",
    "Snapshot written to: {snapshot_path}":
        "Snapshot escrito en: {snapshot_path}",
    "Spec '{id}' created (r{current_revision}, status={value})":
        "Spec '{id}' creada (r{current_revision}, status={value})",
    "Spec '{id}' registered (r{current_revision}, status={value})":
        "Spec '{id}' registrada (r{current_revision}, status={value})",
    "Spec '{id}' updated to r{current_revision} (status={value})":
        "Spec '{id}' actualizada a r{current_revision} (status={value})",
    "Spec ID (Enter to derive it from the name): ":
        "Spec ID (Enter para derivar del nombre): ",
    "Spring's programming model on MongoDB.":
        "Modelo de programación de Spring sobre MongoDB.",
    "Stack template not found: {stack_id}":
        "Template de stack no encontrado: {stack_id}",
    "Stack template not found: {stack_id} ({template})":
        "Template de stack no encontrado: {stack_id} ({template})",
    "Stack-agnostic baseline built from what the scanner detects in the repository.":
        "Base independiente del stack, construida a partir de lo que el escáner detecta en el repositorio.",
    "Starts Postgres, Auth, Storage and Edge Functions locally (needs Docker or another container runtime); the keys come from `supabase status`.":
        "Levanta Postgres, Auth, Storage y Edge Functions en local (necesita Docker u otro runtime de contenedores); las claves salen de `supabase status`.",
    "Starts the emulators (Authentication, Firestore, Functions, Storage) locally; they are not for production.":
        "Levanta los emuladores (Authentication, Firestore, Functions, Storage) en local; no son para producción.",
    "Supabase Auth; RLS policies authorize per row with `auth.uid()`, which returns null without a session":
        "Supabase Auth; las políticas RLS autorizan por fila con `auth.uid()` y sin sesión devuelve null",
    "Supabase: managed Postgres with Auth, Storage, Realtime and Edge Functions; security lives in the database (RLS).":
        "Supabase: Postgres administrado con Auth, Storage, Realtime y Edge Functions; la seguridad vive en la base de datos (RLS).",
    "Svelte sites and applications with SEO and server rendering":
        "sitios y aplicaciones Svelte con SEO y renderizado en servidor",
    "Svelte teams that want interface and API in a single project":
        "equipos Svelte que quieren interfaz y API en un solo proyecto",
    "Swift with static types and optionals in the type system":
        "Swift con tipos estáticos y opcionales en el sistema de tipos",
    "Technical constraints: ":
        "Restricciones técnicas: ",
    "Template '{safe_skill_name}' does not exist. Use 'add' to search remotely.":
        "Template '{safe_skill_name}' no existe. Usa 'add' para buscar en remoto.",
    "Templates not found in {stacks_path}":
        "Templates no encontrados en {stacks_path}",
    "Test strategy: ":
        "Estrategia de pruebas: ",
    "Tests accepted as they are; the run's verdict will be at most pass_with_waivers.":
        "Tests aceptados como están; el veredicto del run será como mucho pass_with_waivers.",
    "Tests the Firestore and Storage rules in the emulators (needs Java).":
        "Prueba las reglas de Firestore y Storage en los emuladores (necesita Java).",
    "Tests the RLS policies with pgTAP against the local Supabase.":
        "Prueba las políticas RLS con pgTAP contra el Supabase local.",
    "The BaaS provider already gives the database, authentication and storage: do not propose the database role (if the person asks for it, warn them that they would have two data sources and that the provider is the app's). Propose cache, queues or streaming only if the brief justifies them, with a one-line reason for each, and mark them @later if the first story does not need them; if nothing justifies them, `none`. The person decides.":
        "El proveedor BaaS ya da la base de datos, la autenticación y el almacenamiento: no propongas el rol database (si la persona lo pide, adviértele que tendría dos fuentes de datos y que el proveedor es la de la app). Propón caché, colas o streaming solo si el brief lo justifica, con una línea de porqué por cada uno, y márcalos @later si no hacen falta para la primera historia; si nada lo justifica, `none`. La persona decide.",
    "The ODM with official MongoDB support for Ruby.":
        "El ODM con soporte oficial de MongoDB para Ruby.",
    "The architecture stays a layered monolith. To move to modular, the person runs rapid setup set architecture-style modular in their terminal.":
        "La arquitectura sigue como monolito por capas. Para migrar a modular, la persona ejecuta rapid setup set architecture-style modular en su terminal.",
    "The backend does not support MongoDB schema validation yet: validate the shape in the application (Django models and forms).":
        "El backend aún no soporta la validación de esquema de MongoDB: valida la forma en la aplicación (modelos y formularios de Django).",
    "The coding rules could not be copied: {exc}":
        "No se pudo copiar las reglas de codigo: {exc}",
    "The command is the project's test_command: there is nothing to accept.":
        "El comando es el test_command del proyecto: no hace falta aceptarlo.",
    "The compose file could not be read as block YAML: Rapid OS leaves it untouched. Add the missing services by hand (see docs/concepts/infrastructure-services.md).":
        "No se pudo leer el archivo compose como YAML de bloques: Rapid OS no lo toca. Añade a mano los servicios que faltan (ver docs/concepts/infrastructure-services.md).",
    "The data access option '{id}' no longer fits; it is undecided again.":
        "La opción de acceso a datos '{id}' ya no encaja; vuelve a estar sin decidir.",
    "The file '{local_path}' does not exist.":
        "No existe el archivo '{local_path}'.",
    "The file does not exist":
        "Archivo no existe",
    "The git repository could not be created ({detail})":
        "No se pudo crear el repositorio git ({detail})",
    "The git repository was created (git init), but the branch {branch} could not be set ({detail}); HEAD stayed on the branch git chose":
        "Se creó el repositorio git (git init), pero no se pudo fijar la rama {branch} ({detail}); HEAD quedó en la rama que eligió git",
    "The image does not exist":
        "Imagen no existe",
    "The migrations section names this tool and these commands as they are; replace only what is between `<` and `>`. `generate` set to null means the migrations are written by hand.":
        "La sección de migraciones nombra esta herramienta y estos comandos tal cual; sustituye solo lo que va entre `<` y `>`. `generate` en null significa que las migraciones se escriben a mano.",
    "The npm package is still installed; to remove it: npm uninstall -g @colbymchenry/codegraph":
        "El paquete npm sigue instalado; para quitarlo: npm uninstall -g @colbymchenry/codegraph",
    "The path is empty.":
        "La ruta está vacía.",
    "The person decides.":
        "La persona decide.",
    "The person starts the services (docker compose up -d); with them up, use them (DATABASE_URL from .env) for the migrations and the integration tests":
        "La persona levanta los servicios (docker compose up -d); con ellos arriba, úsalos (DATABASE_URL de .env) para las migraciones y las pruebas de integración",
    "The project has no Rapid OS security workflows (no stack with a CI language).":
        "El proyecto no tiene workflows de seguridad de Rapid OS (ningún stack con lenguaje de CI).",
    "The project uses CodeGraph but 'codegraph' is not on the PATH.":
        "El proyecto usa CodeGraph pero 'codegraph' no está en el PATH.",
    "The project uses CodeGraph but is not indexed (.codegraph/ is missing).":
        "El proyecto usa CodeGraph pero no está indexado (falta .codegraph/).",
    "The project uses ponytail (its rules are in the agent files) but the skill is not installed for your user.":
        "El proyecto usa ponytail (sus reglas están en los archivos del agente) pero la skill no está instalada en tu usuario.",
    "The provider {id} already brings the database, auth and storage, and runs locally with its own CLI. Propose additional services (cache, queue) only if the brief justifies them; otherwise, `none`.":
        "El proveedor {id} ya aporta base de datos, auth y almacenamiento, y se levanta en local con su propia CLI. Propón servicios adicionales (caché, cola) solo si el brief los justifica; si no, `none`.",
    "The provider {id} already gives the app's database: a separate database service is a second data source. Keep it only if something outside the provider needs it.":
        "El proveedor {id} ya da la base de datos de la app: un servicio database aparte es una segunda fuente de datos. Mantenlo solo si algo fuera del proveedor lo necesita.",
    "The remote installation failed.":
        "Falló la instalación remota.",
    "The run {run_id} starts from the exploration {id} (decision note in JOURNAL.md).":
        "El run {run_id} parte de la exploración {id} (nota decision en JOURNAL.md).",
    "The run's commit could not be read.":
        "No se pudo leer el commit del run.",
    "The schema validation section starts from `schema_validation`: it is how the shape of each document is validated with this option.":
        "La sección de validación del esquema parte de `schema_validation`: es cómo se valida la forma de cada documento con esta opción.",
    "The security workflow could not be read: {exc}":
        "No se pudo leer el workflow de seguridad: {exc}",
    "The source checkout has uncommitted changes; no merge was done. Resolve them first: {value}":
        "El checkout de origen tiene cambios sin commit; no se hizo merge. Resuélvelos primero: {value}",
    "The spec '{id}' (r{current_revision}) contains \"{sample}\": UTF-8 read as cp1252. Stored specs are not rewritten (the registry has fingerprints): create a new revision with the right text (`rapid spec revise`). A revision fixes the text but not the id; if the id came out altered too, a new spec is needed.":
        "La spec '{id}' (r{current_revision}) contiene «{sample}»: UTF-8 leído como cp1252. Las specs guardadas no se reescriben (el registro tiene huellas): crea una revisión nueva con el texto correcto (`rapid spec revise`). Una revisión corrige el texto pero no el id; si el id también salió alterado, hace falta una spec nueva.",
    "The stack '{stack_ids_list}' is an AI stack: the security standard always includes the AI section.":
        "El stack '{stack_ids_list}' es de IA: el estándar de seguridad incluye siempre la sección de IA.",
    "The tests already show the change: there is nothing to accept.":
        "Los tests ya demuestran el cambio: no hace falta aceptarlos.",
    "The text lost characters (accents or ñ turned into '?'); send it with --file from a UTF-8 file":
        "El texto perdió caracteres (acentos o ñ convertidos en '?'); envíalo con --file desde un archivo UTF-8",
    "The work is in {workspace}, branch rapid/{run_id}.":
        "El trabajo está en {workspace}, rama rapid/{run_id}.",
    "The worktree is not on the branch rapid/{run_id}.":
        "El worktree no está en la rama rapid/{run_id}.",
    "There are no uncommitted changes in the worktree; no add or commit is needed.":
        "No hay cambios sin commit en el worktree; no hace falta add ni commit.",
    "There is no data access option to recommend: the component needs a stack with 'data_access' and a decided database service.":
        "No hay opción de acceso a datos que recomendar: el componente necesita un stack con 'data_access' y un servicio database decidido.",
    "There is no {value}: this project has no architecture rule to check.":
        "No hay {value}: este proyecto no tiene regla de arquitectura que verificar.",
    "These changes will be committed on the branch rapid/{run_id} and merged into the source checkout.":
        "Se hará commit de estos cambios en la rama rapid/{run_id} y merge en el checkout de origen.",
    "This is a prototype: the brief is the hypothesis. Ask only what the person wants to test, how they will know it worked and what is left out; a few lines are enough.":
        "Es un prototipo: el brief es la hipótesis. Pregunta solo qué quiere probar la persona, cómo sabrá si funcionó y qué queda fuera; unas pocas líneas bastan.",
    "This option brings no migrations tool: the migrations section says which one the project uses, without taking it for granted.":
        "Esta opción no trae herramienta de migraciones: la sección de migraciones dice cuál usa el proyecto, sin darla por hecha.",
    "This project is in git and the rule '{LINE_ENDINGS_RULE}' is missing from .gitattributes: with core.autocrlf git changes the line endings of the evidence and a clone fails with RAPID1205.":
        "Este proyecto está en git y falta la regla '{LINE_ENDINGS_RULE}' en .gitattributes: con core.autocrlf git cambia los finales de línea de la evidencia y un clon falla con RAPID1205.",
    "Tip: use commas or semicolons for list answers.":
        "Tip: usa comas o punto y coma para respuestas tipo lista.",
    "To create the local Firebase project, run in your terminal: {command}":
        "Para crear el proyecto local de Firebase, ejecuta en tu terminal: {command}",
    "To create the local Supabase project, run in your terminal: {command}":
        "Para crear el proyecto local de Supabase, ejecuta en tu terminal: {command}",
    "To start Supabase locally, run in your terminal: {command}":
        "Para levantar Supabase en local, ejecuta en tu terminal: {command}",
    "To start the Firebase emulators, run in your terminal: {command}":
        "Para levantar los emuladores de Firebase, ejecuta en tu terminal: {command}",
    "To test the provider's access rules, run in your terminal: {command}":
        "Para probar las reglas de acceso del proveedor, ejecuta en tu terminal: {command}",
    "TypeScript API with Fastify: a small core, encapsulated plugins and validation with JSON Schema.":
        "API en TypeScript con Fastify: núcleo pequeño, plugins encapsulados y validación con JSON Schema.",
    "TypeScript API with Hono on Cloudflare Workers: Web Standards, few dependencies and deployment at the edge.":
        "API en TypeScript con Hono sobre Cloudflare Workers: Web Standards, pocas dependencias y despliegue en el edge.",
    "TypeScript API with NestJS: modules, dependency injection and decorators.":
        "API en TypeScript con NestJS: módulos, inyección de dependencias y decoradores.",
    "TypeScript by default in create-next-app (minimum 5.1)":
        "TypeScript por defecto en create-next-app (mínimo 5.1)",
    "TypeScript in the client and in the Edge Functions (TypeScript only); `supabase gen types` generates the types from the schema":
        "TypeScript en el cliente y en las Edge Functions (solo TypeScript); `supabase gen types` genera los tipos desde el esquema",
    "TypeScript required; version 22 requires TypeScript 6.0":
        "TypeScript obligatorio; la versión 22 exige TypeScript 6.0",
    "TypeScript supported with type providers (TypeBox, json-schema-to-ts)":
        "TypeScript soportado con type providers (TypeBox, json-schema-to-ts)",
    "TypeScript with <script lang=\"ts\">":
        "TypeScript con <script lang=\"ts\">",
    "TypeScript with Vite's react-ts template":
        "TypeScript con la plantilla react-ts de Vite",
    "TypeScript with automatically generated types and tsconfig.json":
        "TypeScript con tipos y tsconfig.json generados automáticamente",
    "TypeScript with generated types ($types) and an extended tsconfig":
        "TypeScript con tipos generados ($types) y tsconfig extendido",
    "TypeScript with the base, strict and strictest tsconfig":
        "TypeScript con tsconfig base, strict y strictest",
    "Typed SQL generated from the schema; requires Java 21 or later. The catalog only declares PostgreSQL: the jOOQ site could not be checked and the other editions and engines are left uncited. Spring Boot only auto-configures the dialects of the open source edition. Versioned SQL migrations in `db/migration`, which Spring Boot applies at startup with `spring-boot-starter-flyway`; Liquibase (`liquibase update`) is the alternative.":
        "SQL con tipos generado desde el esquema; requiere Java 21 o posterior. El catálogo solo declara PostgreSQL: el sitio de jOOQ no se pudo consultar y las otras ediciones y motores quedan sin citar. Spring Boot solo autoconfigura los dialectos de la edición open source. Migraciones SQL versionadas en `db/migration`, que Spring Boot aplica al arrancar con `spring-boot-starter-flyway`; Liquibase (`liquibase update`) es la alternativa.",
    "Unconfirmed drafts: {documents}. To confirm one: rapid setup doc <id> --confirm":
        "Borradores sin confirmar: {documents}. Para confirmar uno: rapid setup doc <id> --confirm",
    "Unsafe destination path for a local skill: {exc}":
        "Ruta de destino insegura para skill local: {exc}",
    "Unsafe or invalid local skill name: {exc}":
        "Nombre de skill local inseguro o invalido: {exc}",
    "Unsupported archetype: '{archetype}'. Use 'mvp' or 'corporate'.":
        "Arquetipo no soportado: '{archetype}'. Usa 'mvp' o 'corporate'.",
    "Unsupported archetype: '{archetype}'. Use 'prototype', 'mvp' or 'corporate'.":
        "Arquetipo no soportado: '{archetype}'. Usa 'prototype', 'mvp' o 'corporate'.",
    "Up-to-date documentation of libraries, frameworks and SDKs (needs CONTEXT7_API_KEY)":
        "Documentación actualizada de librerías, frameworks y SDK (necesita CONTEXT7_API_KEY)",
    "Use a Mac with Xcode, or a macOS runner in CI, for 'swift test' and to build the app.":
        "Usa un Mac con Xcode, o un runner de macOS en el CI, para 'swift test' y para compilar la app.",
    "Use a list with {EXTRAS_list} ('rapid extras use <extra>').":
        "Usa una lista con {EXTRAS_list} ('rapid extras use <extra>').",
    "Use this test command? [{cmd_display}] [Y/n]: ":
        "¿Usar este comando de test? [{cmd_display}] [Y/n]: ",
    "V8 isolates with per-request compute and asynchronous I/O; there is no persistent process":
        "isolates de V8 con cómputo por petición y E/S asíncrona; no hay un proceso persistente",
    "Visual reference cancelled.":
        "Referencia visual cancelada.",
    "Vue sites and applications with SEO and server rendering":
        "sitios y aplicaciones Vue con SEO y renderizado en servidor",
    "Vue teams that want interface and API in a single project":
        "equipos Vue que quieren interfaz y API en un solo proyecto",
    "WARNING No test count could be read from the output: it was stored as command_result, without a count. A refactor compares that count with the baseline; use the test command (`rapid check` without a command).":
        "WARNING No se pudo leer un conteo de tests en la salida: se guardó como command_result, sin conteo. Un refactor compara ese conteo con la baseline; usa el comando de test (`rapid check` sin comando).",
    "WARNING RAPID1432 `--kind test` is not enough: the output had no test summary (pytest, unittest, vitest, jest, cargo test, go test -v) and the command is not the project's test_command. It was stored as command_result and does not satisfy gate.tests or gate.baseline. Run the project's test command (`rapid next` gives it).":
        "WARNING RAPID1432 `--kind test` no basta: la salida no tenía un resumen de tests (pytest, unittest, vitest, jest, cargo test, go test -v) y el comando no es el test_command del proyecto. Se guardó como command_result y no satisface gate.tests ni gate.baseline. Ejecuta el comando de test del proyecto (`rapid next` lo da).",
    "WARNING: There may be build/cache artifacts; add them to .gitignore before confirming.":
        "WARNING: Hay posibles artefactos de build/cache; añádelos a .gitignore antes de confirmar.",
    "WSGI by default (PEP 3333); supports ASGI; the CPython GIL limits CPU parallelism within a process":
        "WSGI por defecto (PEP 3333); soporta ASGI; el GIL de CPython limita el paralelismo de CPU dentro de un proceso",
    "Web application in Ruby on Rails: convention over configuration, Active Record and server-rendered views.":
        "Aplicación web en Ruby on Rails: convención sobre configuración, Active Record y vistas de servidor.",
    "Web application or API in PHP with Laravel: Eloquent, queues and server-rendered views.":
        "Aplicación web o API en PHP con Laravel: Eloquent, colas y vistas de servidor.",
    "Web application or API in Python with Django: ORM, migrations and admin included.":
        "Aplicación web o API en Python con Django: ORM, migraciones y administración incluidos.",
    "Web crawling and data extraction from pages (needs FIRECRAWL_API_KEY)":
        "Rastreo web y extracción de datos de páginas (necesita FIRECRAWL_API_KEY)",
    "What constraints does the organization impose (approved languages, cloud, licenses, compliance)?":
        "¿Qué restricciones impone la organización (lenguajes aprobados, nube, licencias, cumplimiento)?",
    "What is the infrastructure budget?":
        "¿Cuál es el presupuesto de infraestructura?",
    "What is the maintenance horizon?":
        "¿Cuál es el horizonte de mantenimiento?",
    "What kind of product is it?":
        "¿Qué tipo de producto es?",
    "What load and latency are expected (concurrent users, requests per second, acceptable response time)?":
        "¿Qué carga y qué latencia se esperan (usuarios simultáneos, peticiones por segundo, tiempo de respuesta aceptable)?",
    "Which languages does the team master?":
        "¿Qué lenguajes domina el equipo?",
    "Will the product use AI models or agents (for example, an assistant that answers on WhatsApp)?":
        "¿El producto usará modelos de IA o agentes (por ejemplo, un asistente que responda por WhatsApp)?",
    "Worktree kept; everything is integrated, so you can remove it with:":
        "Worktree conservado; todo está integrado, así que puedes retirarlo con:",
    "Worktree with uncommitted changes: {workspace}":
        "Worktree con cambios sin commit: {workspace}",
    "Write the test command (or Enter to skip): ":
        "Escribe el comando de test (o Enter para omitir): ",
    "Write {value} (two empty lines to finish):":
        "Escribe {value} (dos líneas vacías para terminar):",
    "You are not in a project: the .rapid-os of this directory is the Rapid OS installation ({RAPID_HOME}). Go to your project's folder to diagnose it.":
        "No estás en un proyecto: el .rapid-os de este directorio es la instalación de Rapid OS ({RAPID_HOME}). Entra en la carpeta de tu proyecto para diagnosticarlo.",
    "You are working in a **Rapid OS** environment. You must STRICTLY follow the rule files in `.rapid-os/standards/`.\n\n":
        "Estás trabajando en un entorno **Rapid OS**. Debes obedecer ESTRICTAMENTE los archivos de normas en `.rapid-os/standards/`.\n\n",
    "You did not write anything.":
        "No escribiste nada.",
    "You have access to specialized tools: {skills_list}. Use them if needed.\n":
        "Tienes acceso a herramientas especializadas: {skills_list}. Úsalas si es necesario.\n",
    "You have {missing_list} installed for your user: 'rapid extras use {missing_list2}' adds their rules to this project's agent files (and 'codegraph init' indexes the code).":
        "Tienes {missing_list} instalado(s) para tu usuario: 'rapid extras use {missing_list2}' añade sus reglas a los archivos del agente de este proyecto (y 'codegraph init' indexa el código).",
    "You have {value} installed for your user: 'rapid extras use {value}' adds its rule to this project's agent files.":
        "Tienes {value} instalado para tu usuario: 'rapid extras use {value}' añade su regla a los archivos del agente de este proyecto.",
    "You need Node.js (npx) to install remote skills.":
        "Necesitas Node.js (npx) para instalar skills remotas.",
    "`standard` is the structure .rapid-os/standards/architecture.md will set when the onboarding finishes (it does not exist yet). Quote its folders, its public entry point (`public_entry`), its layers and its dependency rules as they are; do not invent another public entry point or other layers. The product's own rules are added, they do not replace these.":
        "`standard` es la estructura que fijará .rapid-os/standards/architecture.md al terminar (aún no existe). Cita sus carpetas, su punto público (`public_entry`), sus capas y sus reglas de dependencia tal cual; no inventes otro punto público ni otras capas. Las reglas propias del producto se añaden, no sustituyen.",
    "a JavaScript thread with asynchronous work through promises; the interface is drawn on the native thread":
        "hilo de JavaScript con trabajo asíncrono mediante promesas; la interfaz se dibuja en el hilo nativo",
    "a Mac with macOS Tahoe 26.6 or later and Xcode 27; since April 28, 2026 the App Store requires building with Xcode 26 or later and the iOS 26 SDK":
        "un Mac con macOS Tahoe 26.6 o posterior y Xcode 27; desde el 28 de abril de 2026 la App Store exige compilar con Xcode 26 o posterior y el SDK de iOS 26",
    "a Node.js server only if on-demand rendering is turned on with the Node adapter":
        "servidor Node.js solo si se activa el renderizado bajo demanda con el adaptador de Node",
    "a Node.js server with asynchronous I/O (Nitro)":
        "servidor Node.js con E/S asíncrona (Nitro)",
    "a Node.js server with asynchronous I/O when the Node adapter is used":
        "servidor Node.js con E/S asíncrona cuando se usa el adaptador de Node",
    "a Node.js server with asynchronous I/O; Route Handlers on the Web Request and Response APIs":
        "servidor Node.js con E/S asíncrona; Route Handlers sobre las APIs Web Request y Response",
    "a backend in the same application is wanted":
        "se quiere un backend en la misma aplicación",
    "a backend with complex business logic is wanted":
        "se quiere un backend con lógica de negocio compleja",
    "a backend with long-running logic or its own persistent connections is needed":
        "se necesita un backend con lógica de larga duración o conexiones persistentes propias",
    "a custom backend is required":
        "se requiere un backend propio",
    "a different test command than the baseline's":
        "otro comando de tests que el de la baseline",
    "a documentation site is the goal":
        "un sitio de documentación es el objetivo",
    "a documentation site is the goal (use docs-modern)":
        "un sitio de documentación es el objetivo (usa docs-modern)",
    "a framework with an ORM and an admin included is wanted":
        "se busca un framework con ORM y administración incluidos",
    "a minimal binary without a managed runtime is needed":
        "se necesita un binario mínimo sin runtime administrado",
    "a single codebase for iOS and Android":
        "una sola base de código para iOS y Android",
    "a single codebase for iOS and Android with the same interface on both":
        "una sola base de código para iOS y Android con la misma interfaz en las dos",
    "accepted as they are by {value} ({evidence_id})":
        "aceptados como están por {value} ({evidence_id})",
    "aliases must be an object that maps each prefix to a folder.":
        "aliases debe ser un objeto que asigna a cada prefijo una carpeta.",
    "allows `rapid finish` once every pending human gate is approved":
        "permite `rapid finish` cuando estén aprobados todos los gates humanos pendientes",
    "an Android-only app that uses everything the platform offers":
        "una app solo para Android que aprovecha todo lo que ofrece la plataforma",
    "an iPhone and iPad only app that uses everything the platform offers":
        "una app solo para iPhone y iPad que aprovecha todo lo que ofrece la plataforma",
    "applications served as static files":
        "aplicaciones servidas como archivos estáticos",
    "as with --no-check (UNVERIFIED).":
        "como con --no-check (UNVERIFIED).",
    "async with Tokio, a runtime with a multithreaded work-stealing scheduler":
        "async con Tokio, un runtime con planificador multihilo de robo de trabajo",
    "async/await on the .NET thread pool":
        "async/await sobre el grupo de hilos de .NET",
    "async/await, tasks and actors; the Swift 6 language mode prevents data races at compile time":
        "async/await, tareas y actores; el modo de lenguaje Swift 6 impide las carreras de datos al compilar",
    "asynchronous I/O concurrency is needed as the core of the product":
        "se necesita concurrencia asíncrona de E/S como eje del producto",
    "browser main thread with asynchronous work through promises":
        "hilo principal del navegador con trabajo asíncrono mediante promesas",
    "browser main thread; reactivity with signals and RxJS":
        "hilo principal del navegador; reactividad con signals y RxJS",
    "building and publishing for iOS without a Mac, with EAS Build":
        "compilar y publicar para iOS sin un Mac, con EAS Build",
    "business APIs in Python":
        "APIs de negocio en Python",
    "changes must be published without going through App Store review":
        "hace falta publicar cambios sin pasar por la revisión de la App Store",
    "changes must be published without going through the store":
        "hace falta publicar cambios sin pasar por la tienda",
    "changes must be published without going through the store (Flutter has no over-the-air updates)":
        "hace falta publicar cambios sin pasar por la tienda (Flutter no trae actualizaciones por aire)",
    "code that wants to be able to move to Node.js, Bun or Deno":
        "código que quiere poder moverse a Node.js, Bun o Deno",
    "codegraph (pinned version {version}; CLI: {cli_state}{value})":
        "codegraph (versión fijada {version}; CLI: {cli_state}{value})",
    "content, marketing and blog sites":
        "sitios de contenido, marketing y blogs",
    "dashboards and interactive applications behind a sign-in":
        "paneles y aplicaciones interactivas tras un inicio de sesión",
    "default":
        "por defecto",
    "deployment with adapters (Node, static, Vercel, Cloudflare, Netlify)":
        "despliegue con adaptadores (Node, estático, Vercel, Cloudflare, Netlify)",
    "developer portals":
        "portales para desarrolladores",
    "direct access to Apple's APIs without an intermediate layer":
        "acceso directo a las APIs de Apple sin una capa intermedia",
    "direct access to the Android APIs and Jetpack without an intermediate layer":
        "acceso directo a las APIs de Android y a Jetpack sin una capa intermedia",
    "documentation sites":
        "sitios de documentación",
    "documents and collections in Firestore (not tables); no joins, so the data is modeled around the queries":
        "documentos y colecciones en Firestore (no tablas); sin joins, así que los datos se modelan según las consultas",
    "does not apply to the server, the provider manages it; locally `supabase start` recommends at least 7 GB of RAM for all the services":
        "no aplica al servidor, lo gestiona el proveedor; en local `supabase start` recomienda al menos 7 GB de RAM para todos los servicios",
    "does not apply to the server, the provider manages it; locally the Emulator Suite runs":
        "no aplica al servidor, lo gestiona el proveedor; en local corre el Emulator Suite",
    "domain_forbidden_imports must be a list of library names.":
        "domain_forbidden_imports debe ser una lista de nombres de librería.",
    "dynamic Python with optional annotations; models are declared as class attributes":
        "Python dinámico con anotaciones opcionales; los modelos se declaran como atributos de clase",
    "dynamic Ruby; types are optional (for example with Sorbet)":
        "Ruby dinámico; los tipos son opcionales (por ejemplo con Sorbet)",
    "each layer of layers must map to a list of layer names.":
        "cada capa de layers debe mapear a una lista de nombres de capa.",
    "each platform's exact native look is required":
        "se exige el aspecto nativo exacto de cada plataforma",
    "each platform's native interface is required in detail":
        "se exige la interfaz nativa de cada plataforma al detalle",
    "edge APIs on Cloudflare Workers":
        "APIs en el edge sobre Cloudflare Workers",
    "edited by the person":
        "editado por la persona",
    "edited by the person (or not written by Rapid OS)":
        "editado por la persona (o no lo escribió Rapid OS)",
    "enterprise APIs in organizations with a Microsoft ecosystem":
        "APIs empresariales en organizaciones con ecosistema Microsoft",
    "enterprise systems with large teams":
        "sistemas empresariales con equipos grandes",
    "environment variable {variable}":
        "variable de entorno {variable}",
    "existing repositories without a catalog match":
        "repositorios existentes sin coincidencia en el catálogo",
    "fast: native code and system frameworks":
        "rápido: código nativo y frameworks del sistema",
    "fast: native, and with Baseline Profiles startup avoids interpretation and JIT compilation":
        "rápido: nativo, y con Baseline Profiles el arranque evita la interpretación y la compilación JIT",
    "fine-grained cost control with many reads is needed":
        "se necesita un control fino del costo con muchas lecturas",
    "first-class TypeScript; new projects turn on strict mode":
        "TypeScript de primera clase; los proyectos nuevos activan el modo estricto",
    "first-class TypeScript; the RPC shares the API types with the client":
        "TypeScript de primera clase; el RPC comparte los tipos de la API con el cliente",
    "full: every Android and Jetpack API, without a bridge":
        "total: todas las APIs de Android y de Jetpack, sin puente",
    "full: every Apple API, without a bridge":
        "total: todas las APIs de Apple, sin puente",
    "generated by an earlier version of Rapid OS, not changed by the person":
        "generado por una versión anterior de Rapid OS, sin cambios de la persona",
    "git does not trust this folder (dubious ownership). Run: {value}":
        "git no confía en esta carpeta (dubious ownership). Ejecuta: {value}",
    "git init failed":
        "git init falló",
    "git symbolic-ref HEAD failed":
        "git symbolic-ref HEAD falló",
    "good: the Dart code arrives compiled to machine code, with no interpreter at startup":
        "bueno: el código Dart llega compilado a código máquina, sin intérprete al arrancar",
    "goroutines and channels: communicate to share memory, do not share memory to communicate":
        "goroutines y canales: comunicar para compartir memoria, no compartir memoria para comunicar",
    "high and identical on both platforms: Flutter draws its own widgets instead of using the system's":
        "alta y idéntica en las dos plataformas: Flutter dibuja sus propios widgets en lugar de usar los del sistema",
    "high at steady state: JVM with runtime optimization":
        "alto en estado estable: JVM con optimización en ejecución",
    "high at the base (Postgres); the `@supabase/ssr` package is listed as beta in its documentation":
        "alto en la base (Postgres); el paquete `@supabase/ssr` figura como beta en su documentación",
    "high compared with native binaries: JVM; the GraalVM native image reduces it":
        "alto frente a binarios nativos: JVM; la imagen nativa con GraalVM la reduce",
    "high for business apps: React Native's New Architecture (on by default since SDK 52) and Hermes; demanding animations go with Reanimated on the UI thread":
        "alto para apps de negocio: la Nueva Arquitectura de React Native (activa por defecto desde el SDK 52) y Hermes; las animaciones exigentes van con Reanimated en el hilo de UI",
    "high for content: pages, layouts and components from several frameworks":
        "alto para contenido: páginas, layouts y componentes de varios frameworks",
    "high for content: zero JavaScript by default and pages prerendered at build time":
        "alto en contenido: cero JavaScript por defecto y páginas prerenderizadas en la compilación",
    "high for per-document reads and indexed queries; performance depends on modeling the data around the queries":
        "alto para lecturas por documento y consultas con índice; el rendimiento depende de modelar los datos según las consultas",
    "high for relational data: it is Postgres with indexes and SQL; the Edge Functions are stateless and can have cold starts":
        "alto para datos relacionales: es Postgres con índices y SQL; las Edge Functions son sin estado y pueden tener arranques en frío",
    "high if the app is split with app.route(); with many routes, the RPC types slow down the IDE":
        "alta si la app se divide con app.route(); con muchas rutas, los tipos del RPC ralentizan el IDE",
    "high if the schema and the policies live in supabase/migrations and are tested with `supabase test db`":
        "alta si el esquema y las políticas viven en supabase/migrations y se prueban con `supabase test db`",
    "high in data and AI (Python); FastAPI is younger than Django":
        "alto en datos e IA (Python); FastAPI es más joven que Django",
    "high in network services and cloud tooling; fewer full frameworks than Java or .NET":
        "alto en servicios de red y herramientas de nube; menos frameworks completos que Java o .NET",
    "high in routing: RegExpRouter avoids linear loops; the documentation publishes its router and framework benchmarks":
        "alto en enrutado: RegExpRouter evita los bucles lineales; la documentación publica sus benchmarks de routers y frameworks",
    "high with apps per capability and the framework's conventions":
        "alta con apps por capacidad y convenciones del framework",
    "high with the JVM; the GraalVM native image reduces it":
        "alto con JVM; la imagen nativa con GraalVM lo reduce",
    "high with type annotations and one APIRouter per module":
        "alta con anotaciones de tipos y un APIRouter por módulo",
    "high-performance APIs with little configuration":
        "APIs de alto rendimiento y poca configuración",
    "high: .NET 10 is LTS with three years of support; mature NuGet and EF Core":
        "alto: .NET 10 es LTS con tres años de soporte; NuGet y EF Core maduros",
    "high: Angular is used by 19.8% of professional developers (Stack Overflow 2025)":
        "alto: Angular lo usa el 19,8 % de los desarrolladores profesionales (Stack Overflow 2025)",
    "high: C# is used by 29.9% and ASP.NET Core by 21.3% of professional developers (Stack Overflow 2025)":
        "alto: C# lo usa el 29,9 % y ASP.NET Core el 21,3 % de los desarrolladores profesionales (Stack Overflow 2025)",
    "high: CLI, router, forms, HttpClient and testing included":
        "alto: CLI, router, formularios, HttpClient y pruebas incluidos",
    "high: Django has LTS versions and a published support policy":
        "alto: Django tiene versiones LTS y una política de soporte publicada",
    "high: Eloquent, queues, authentication and testing included":
        "alto: Eloquent, colas, autenticación y pruebas incluidos",
    "high: Expo Router, SDK modules for camera, notifications, secure storage and hot reloading during development":
        "alto: Expo Router, módulos del SDK para cámara, notificaciones, almacenamiento seguro y actualización en caliente durante el desarrollo",
    "high: Java is used by 29.6% and Spring Boot by 15.6% of professional developers (Stack Overflow 2025)":
        "alto: Java lo usa el 29,6 % y Spring Boot el 15,6 % de los desarrolladores profesionales (Stack Overflow 2025)",
    "high: Jetpack Compose for the interface, ViewModel, Hilt or manual injection, and Android Studio":
        "alto: Jetpack Compose para la interfaz, ViewModel, Hilt o inyección manual, y Android Studio",
    "high: Laravel 13 with a published support policy and the Composer ecosystem":
        "alto: Laravel 13 con política de soporte publicada y ecosistema Composer",
    "high: Minimal APIs, dependency injection, EF Core and integrated tooling":
        "alto: Minimal APIs, inyección de dependencias, EF Core y herramientas integradas",
    "high: Next.js is used by 21.5% and React by 46.9% of professional developers (Stack Overflow 2025)":
        "alto: Next.js lo usa el 21,5 % y React el 46,9 % de los desarrolladores profesionales (Stack Overflow 2025)",
    "high: Node.js and npm; official integrations with TypeORM, Drizzle, Mongoose and others":
        "alto: Node.js y npm; integraciones oficiales con TypeORM, Drizzle, Mongoose y otros",
    "high: Nuxt 4 with versioned documentation and official modules":
        "alto: Nuxt 4 con documentación versionada y módulos oficiales",
    "high: ORM, migrations, forms and admin included":
        "alto: ORM, migraciones, formularios y administración incluidos",
    "high: Python is used by 54.8% and Django by 11.7% of professional developers (Stack Overflow 2025)":
        "alto: Python lo usa el 54,8 % de los desarrolladores profesionales y Django el 11,7 % (Stack Overflow 2025)",
    "high: Python is used by 54.8% and FastAPI by 15.1% of professional developers (Stack Overflow 2025)":
        "alto: Python lo usa el 54,8 % de los desarrolladores profesionales y FastAPI el 15,1 % (Stack Overflow 2025)",
    "high: Rails 8.1 with a published maintenance policy and mature gems":
        "alto: Rails 8.1 con política de mantenimiento publicada y gemas maduras",
    "high: React Native draws each platform's native components":
        "alta: React Native dibuja componentes nativos de cada plataforma",
    "high: Spring Modulith verifies that modules only access the API packages of other modules":
        "alta: Spring Modulith verifica que los módulos solo accedan a los paquetes de API de otros módulos",
    "high: Svelte compiles to lean JavaScript and SvelteKit loads only the minimal code needed":
        "alto: Svelte compila a JavaScript ajustado y SvelteKit carga solo el código mínimo necesario",
    "high: Turbopack is the default bundler; server, static or hybrid rendering":
        "alto: Turbopack es el bundler por defecto; renderizado en servidor, estático o híbrido",
    "high: TypeScript, dependency injection, signals or RxJS and the CLI":
        "alta: TypeScript, inyección de dependencias, signals o RxJS y la CLI",
    "high: Vue 3 with official testing and SSR tooling":
        "alto: Vue 3 con herramientas oficiales de pruebas y SSR",
    "high: a broad ecosystem; the team chooses router and data layer (React Router, TanStack Router, TanStack Query, SWR)":
        "alto: ecosistema amplio; el equipo elige router y capa de datos (React Router, TanStack Router, TanStack Query, SWR)",
    "high: a language compiled to native code with an HTTP server in the standard library":
        "alto: lenguaje compilado a código nativo con servidor HTTP en la biblioteca estándar",
    "high: a module encapsulates its providers and only exports its public API":
        "alta: un módulo encapsula sus providers y solo exporta su API pública",
    "high: an official style guide with folders per feature":
        "alta: guía de estilo oficial con carpetas por funcionalidad",
    "high: any React developer covers it; React is used by 46.9% of professional developers (Stack Overflow 2025)":
        "alto: lo cubre cualquier desarrollador de React; React lo usa el 46,9 % de los desarrolladores profesionales (Stack Overflow 2025)",
    "high: auth, database, storage and realtime ready, with versioned migrations from the CLI":
        "alto: auth, base de datos, almacenamiento y realtime listos, con migraciones versionadas desde la CLI",
    "high: built-in CLI, modules, validation pipes and testing":
        "alto: CLI, módulos, pipes de validación y pruebas integrados",
    "high: compiled to native code, without a garbage collector":
        "alto: compilado a código nativo, sin recolector de basura",
    "high: concise syntax with runes and Vitest recommended":
        "alto: sintaxis concisa con runes y Vitest recomendado",
    "high: convention over configuration, generators, Active Record and Minitest included":
        "alto: convención sobre configuración, generadores, Active Record y Minitest incluidos",
    "high: create-vue, single-file components and Vitest recommended":
        "alto: create-vue, componentes de un solo archivo y Vitest recomendado",
    "high: declarative SwiftUI, the Observation framework (@Observable) and local Swift packages to modularize":
        "alto: SwiftUI declarativo, el framework Observation (@Observable) y paquetes locales de Swift para modularizar",
    "high: directory conventions, server routes and modules":
        "alto: convenciones de directorios, rutas de servidor y módulos",
    "high: each feature is a target of a local package and the compiler enforces what is `public`":
        "alta: cada funcionalidad es un target de un paquete local y el compilador impone lo que es `public`",
    "high: each plugin creates its own scope and forms a dependency graph":
        "alta: cada plugin crea su propio ámbito y forma un grafo de dependencias",
    "high: file-based routing, +server for endpoints and adapters":
        "alto: enrutado por archivos, +server para endpoints y adaptadores",
    "high: file-based routing, Route Handlers, linting and bundler built in":
        "alto: enrutado por archivos, Route Handlers, linting y bundler integrados",
    "high: gofmt unifies the formatting and internal/ prevents imports from outside a module":
        "alta: gofmt unifica el formato y internal/ impide importaciones externas a un módulo",
    "high: hot reload during development and a broad catalog of Material and Cupertino widgets":
        "alto: hot reload durante el desarrollo y un catálogo amplio de widgets de Material y Cupertino",
    "high: integrated auth, database, storage and hosting, with local emulators":
        "alto: auth, base de datos, almacenamiento y hosting integrados, con emuladores locales",
    "high: one major release every 12 months, with published active support and LTS":
        "alto: un lanzamiento mayor cada 12 meses, con soporte activo y LTS publicados",
    "high: ownership, borrowing, lifetimes and async":
        "alta: propiedad, préstamos, tiempos de vida y async",
    "high: private visibility by default, pub(crate) and workspaces to separate crates":
        "alta: visibilidad privada por defecto, pub(crate) y workspaces para separar crates",
    "high: release builds are compiled to machine code and the interface is drawn by Impeller, the default engine on iOS and on Android 10 (API 29) or later":
        "alto: las versiones de release se compilan a código máquina y la interfaz la dibuja Impeller, el motor por defecto en iOS y en Android 10 (API 29) o posterior",
    "high: sound types, `flutter analyze` with `flutter_lints` and the Rapid OS features rule for the boundaries":
        "alta: tipos sólidos, `flutter analyze` con `flutter_lints` y la regla de funcionalidades de Rapid OS para los límites",
    "high: stable Flutter 3.50, packages on pub.dev and official plugins from the Flutter team":
        "alto: Flutter 3.50 estable, paquetes en pub.dev y plugins oficiales del equipo de Flutter",
    "high: starters and auto-configuration for data, messaging and security":
        "alto: starters y autoconfiguración para datos, mensajería y seguridad",
    "high: starters and auto-configuration; Kotlin reduces boilerplate":
        "alto: starters y autoconfiguración; Kotlin reduce el código repetitivo",
    "high: static typing, projects per layer and architecture tests with NetArchTest":
        "alta: tipado estático, proyectos por capa y pruebas arquitectónicas con NetArchTest",
    "high: the compiler turns the components into lean JavaScript and reduces the framework code in the browser":
        "alto: el compilador convierte los componentes en JavaScript ajustado y reduce el código del framework en el navegador",
    "high: the documentation describes it as a high-performance framework with the Kestrel server":
        "alto: la documentación lo describe como framework de alto rendimiento con servidor Kestrel",
    "high: the official guide separates interface, domain and data; Android Lint and the Rapid OS features rule provide the boundaries":
        "alta: la guía oficial separa interfaz, dominio y datos; Android Lint y la regla de funcionalidades de Rapid OS aportan los límites",
    "high: validation, serialization and API documentation come from the type annotations":
        "alto: validación, serialización y documentación de la API salen de las anotaciones de tipos",
    "highly polished or animation-heavy interfaces, drawn by Flutter itself":
        "interfaces muy cuidadas o con mucha animación, dibujadas por el propio Flutter",
    "hybrid content (static and dynamic pages)":
        "contenido híbrido (páginas estáticas y dinámicas)",
    "iOS (16.4 or later) and Android (7 or later) from the same code, and web with React Native Web":
        "iOS (16.4 o posterior) y Android (7 o posterior) desde el mismo código, y web con React Native Web",
    "iOS 15 or later and Android 7 (API 24) or later from the same code; also web and desktop":
        "iOS 15 o posterior y Android 7 (API 24) o posterior desde el mismo código; también web y escritorio",
    "iPhone and iPad only (and the other Apple platforms); Xcode 27 supports iOS 15 to 27 as the minimum version":
        "solo iPhone y iPad (y las demás plataformas de Apple); Xcode 27 admite iOS 15 a 27 como versión mínima",
    "intensive compute behind an API":
        "cómputo intensivo detrás de una API",
    "interactive interfaces with a gentle learning curve":
        "interfaces interactivas con una curva de aprendizaje suave",
    "interfaces served as static files":
        "interfaces que se sirven como archivos estáticos",
    "interfaces with complex forms":
        "interfaces con formularios complejos",
    "knowledge bases":
        "bases de conocimiento",
    "language must be one of {values}.":
        "language debe ser uno de {values}.",
    "large APIs with teams that value a structure imposed by the framework":
        "APIs grandes con equipos que valoran una estructura impuesta por el framework",
    "large enterprise applications with many teams":
        "aplicaciones empresariales grandes con muchos equipos",
    "layers must be an object that maps each layer to the list of layers it may import.":
        "layers debe ser un objeto que asigna a cada capa la lista de capas que puede importar.",
    "layers.{layer} allows layers that do not exist: {unknown_list}.":
        "layers.{layer} permite capas que no existen: {unknown_list}.",
    "layout must be one of {values}.":
        "layout debe ser uno de {values}.",
    "leaving the provider or self-hosting is a requirement":
        "salir del proveedor o autoalojar es un requisito",
    "lightweight interfaces that load fast":
        "interfaces ligeras y rápidas de cargar",
    "long-lived persistent connections are needed":
        "se necesitan conexiones persistentes de larga duración",
    "long-lived persistent connections are needed without Octane":
        "se necesitan conexiones persistentes de larga duración sin Octane",
    "low on the server (static files); a small bundle":
        "bajo en el servidor (archivos estáticos); bundle pequeño",
    "low on the server (static files); the initial load depends on the bundle size":
        "bajo en el servidor (archivos estáticos); la carga inicial depende del tamaño del bundle",
    "low to medium: .astro syntax close to HTML":
        "baja a media: sintaxis .astro cercana a HTML",
    "low to medium: CRuby with the GVL; a process never uses more than one CPU core and scales with processes":
        "bajo a medio: CRuby con GVL; un proceso nunca usa más de un núcleo de CPU y se escala con procesos",
    "low to medium: Nuxt.js is used by 4.1% and Vue.js by 18.4% of professional developers (Stack Overflow 2025)":
        "bajo a medio: Nuxt.js lo usa el 4,1 % y Vue.js el 18,4 % de los desarrolladores profesionales (Stack Overflow 2025)",
    "low to medium: Python and type annotations; async/await requires understanding asyncio":
        "baja a media: Python y anotaciones de tipos; async/await exige entender asyncio",
    "low to medium: Rust is used by 14.5% and Axum by 2.7% of professional developers (Stack Overflow 2025)":
        "bajo a medio: Rust lo usa el 14,5 % y Axum el 2,7 % de los desarrolladores profesionales (Stack Overflow 2025)",
    "low to medium: Svelte is used by 6.9% of professional developers (Stack Overflow 2025)":
        "bajo a medio: Svelte lo usa el 6,9 % de los desarrolladores profesionales (Stack Overflow 2025)",
    "low to medium: Svelte is used by 6.9% of professional developers (Stack Overflow 2025); SvelteKit does not appear in the survey":
        "bajo a medio: Svelte lo usa el 6,9 % de los desarrolladores profesionales (Stack Overflow 2025); SvelteKit no aparece en la encuesta",
    "low to medium: a small language; explicit error handling and concurrency take practice":
        "baja a media: lenguaje pequeño; la gestión explícita de errores y la concurrencia requieren práctica",
    "low to medium: clear conventions and extensive documentation":
        "baja a media: convenciones claras y documentación extensa",
    "low to medium: compiled components and a Node.js server if the Node adapter is used":
        "bajo a medio: componentes compilados y servidor Node.js si se usa el adaptador de Node",
    "low to medium: garbage collector and lightweight goroutines":
        "bajo a medio: recolector de basura y goroutines ligeras",
    "low to medium: it builds on Web Standards (Request, Response); the Workers bindings are what is specific to the platform":
        "baja a media: se apoya en Web Standards (Request, Response); los bindings de Workers son lo propio de la plataforma",
    "low to medium: no added engine or runtime, only the app on the Android runtime":
        "bajo a medio: sin motor ni runtime añadido, solo la app sobre el runtime de Android",
    "low to medium: no virtual DOM; the compiler generates direct updates":
        "bajo a medio: sin DOM virtual; el compilador genera actualizaciones directas",
    "low to medium: syntax close to HTML and Svelte 5 runes":
        "baja a media: sintaxis cercana a HTML y runes de Svelte 5",
    "low to medium: templates close to HTML and the Composition API":
        "baja a media: plantillas cercanas a HTML y API de composición",
    "low to medium: the compiler demands more upfront design; fewer ready-made conventions than full frameworks":
        "bajo a medio: el compilador exige más diseño inicial; menos convenciones listas que en frameworks completos",
    "low to medium: the documentation includes guides for Lambda, Cloud Run and Vercel":
        "bajo a medio: la documentación incluye guías para Lambda, Cloud Run y Vercel",
    "low: Astro is used by 4.3% of professional developers (Stack Overflow 2025)":
        "bajo: Astro lo usa el 4,3 % de los desarrolladores profesionales (Stack Overflow 2025)",
    "low: Ruby is used by 6.9% and Ruby on Rails by 6.2% of professional developers (Stack Overflow 2025)":
        "bajo: Ruby lo usa el 6,9 % y Ruby on Rails el 6,2 % de los desarrolladores profesionales (Stack Overflow 2025)",
    "low: V8 isolates, no container per function; a Worker's startup has a 1-second limit":
        "bajo: isolates de V8, sin contenedor por función; el arranque de un Worker tiene un límite de 1 segundo",
    "low: a native binary without an external runtime":
        "bajo: binario nativo sin runtime externo",
    "low: a server is usually a self-contained binary, without an external runtime":
        "bajo: un servidor suele ser un binario autocontenido, sin runtime externo",
    "low: little JavaScript in the browser; the islands hydrate only what is needed":
        "bajo: poco JavaScript en el navegador; las islas hidratan solo lo necesario",
    "low: memory is managed with ownership and there is no garbage collector":
        "bajo: la memoria se gestiona con propiedad (ownership) y no hay recolector de basura",
    "low: static pages by default; on-demand rendering needs an adapter":
        "bajo: páginas estáticas por defecto; el renderizado bajo demanda necesita un adaptador",
    "low: the app uses the system frameworks, without an added runtime":
        "bajo: la app usa los frameworks del sistema, sin runtime añadido",
    "low: the hono/tiny preset weighs under 14 kB, with no dependencies; a Worker has a 128 MB limit":
        "bajo: el preset hono/tiny pesa menos de 14 kB, sin dependencias; un Worker tiene un límite de 128 MB",
    "medium to high in I/O: Node.js (V8) with Express by default or Fastify optionally":
        "medio a alto en E/S: Node.js (V8) con Express por defecto o Fastify opcional",
    "medium to high in I/O: Node.js (V8); the documentation highlights 2-3 times faster serialization with JSON Schema":
        "medio a alto en E/S: Node.js (V8); la documentación destaca una serialización 2-3 veces más rápida con JSON Schema",
    "medium to high: App Router, server components and the caching model":
        "media a alta: App Router, componentes de servidor y modelo de caché",
    "medium to high: Astro 7 with official deployment and testing guides":
        "medio a alto: Astro 7 con guías de despliegue y pruebas oficiales",
    "medium to high: Kotlin is used by 11.5% and Spring Boot by 15.6% of professional developers (Stack Overflow 2025)":
        "medio a alto: Kotlin lo usa el 11,5 % y Spring Boot el 15,6 % de los desarrolladores profesionales (Stack Overflow 2025)",
    "medium to high: Kotlin is used by 11.5% of professional developers (Stack Overflow 2025)":
        "medio a alto: Kotlin lo usa el 11,5 % de los desarrolladores profesionales (Stack Overflow 2025)",
    "medium to high: Vue.js is used by 18.4% of professional developers (Stack Overflow 2025)":
        "medio a alto: Vue.js lo usa el 18,4 % de los desarrolladores profesionales (Stack Overflow 2025)",
    "medium to high: a Node.js server for dynamic rendering; the cache is per instance on ephemeral compute":
        "medio a alto: servidor Node.js para el renderizado dinámico; la caché es por instancia en cómputo efímero",
    "medium to high: a full framework with dependency injection in the browser":
        "medio a alto: framework completo con inyección de dependencias en el navegador",
    "medium to high: a single-page application with Vite; SSR and SSG are optional":
        "medio a alto: aplicación de una sola página con Vite; SSR y SSG son opcionales",
    "medium to high: a single-page application; Vite generates a static bundle and splits the code into chunks":
        "medio a alto: aplicación de una sola página; Vite genera un bundle estático y divide el código en chunks",
    "medium to high: ahead-of-time compilation, signals, deferred views and hydration":
        "medio a alto: compilación anticipada, signals, vistas diferidas e hidratación",
    "medium to high: built-in middleware and helpers; validation is composed with a third-party library":
        "medio a alto: middleware integrado y helpers; la validación se compone con una librería de terceros",
    "medium to high: one SDK per year sets which versions of React Native and of each module go together; the Rapid OS features rule provides the boundaries":
        "media a alta: un SDK por año marca qué versiones de React Native y de cada módulo van juntas; la regla de funcionalidades de Rapid OS aporta los límites",
    "medium to high: several Puma processes; the generated Dockerfile preconfigures jemalloc":
        "medio a alto: varios procesos de Puma; el Dockerfile generado preconfigura jemalloc",
    "medium to high: universal rendering by default, with per-route rules (prerender, SWR, ISR) and edge rendering":
        "medio a alto: renderizado universal por defecto, con reglas por ruta (prerender, SWR, ISR) y renderizado en el borde",
    "medium with JIT; Native AOT reduces the startup time":
        "medio con JIT; Native AOT reduce el tiempo de arranque",
    "medium with PHP-FPM; with Octane the application boots once per worker":
        "medio con PHP-FPM; con Octane la aplicación arranca una vez por worker",
    "medium: Axum is at 0.x versions (0.8.9) and the crate ecosystem grows fast":
        "medio: Axum está en versiones 0.x (0.8.9) y el ecosistema de crates crece rápido",
    "medium: C# and a large framework":
        "media: C# y un framework grande",
    "medium: Dart and the widget model are new to most people; the Flutter architecture guide (MVVM with repositories) shows the way":
        "media: Dart y el modelo de widgets son nuevos para la mayoría; la guía de arquitectura de Flutter (MVVM con repositorios) marca el camino",
    "medium: Dart is used by 6.1% of professional developers (Stack Overflow 2025), against 48.8% for TypeScript":
        "medio: Dart lo usa el 6,1 % de los desarrolladores profesionales (Stack Overflow 2025), frente al 48,8 % de TypeScript",
    "medium: Go is used by 17.4% of professional developers (Stack Overflow 2025)":
        "medio: Go lo usa el 17,4 % de los desarrolladores profesionales (Stack Overflow 2025)",
    "medium: Hermes compiles the JavaScript to bytecode at build time, which shortens startup":
        "medio: Hermes compila el JavaScript a bytecode en la compilación, lo que acorta el arranque",
    "medium: Java and a large Spring ecosystem":
        "media: Java y un ecosistema Spring extenso",
    "medium: Kotlin and a large Spring ecosystem":
        "media: Kotlin y un ecosistema Spring extenso",
    "medium: Kotlin, Compose and the Android lifecycle; the Android architecture guide sets the layers":
        "media: Kotlin, Compose y el ciclo de vida de Android; la guía de arquitectura de Android marca las capas",
    "medium: PHP is used by 19.1% and Laravel by 9.3% of professional developers (Stack Overflow 2025)":
        "medio: PHP lo usa el 19,1 % y Laravel el 9,3 % de los desarrolladores profesionales (Stack Overflow 2025)",
    "medium: PHP-FPM or Octane workers (one worker per core by default)":
        "medio: workers de PHP-FPM u Octane (un worker por núcleo por defecto)",
    "medium: PHP-FPM serves each request; Octane keeps the application in memory between requests":
        "medio: PHP-FPM atiende cada petición; Octane mantiene la aplicación en memoria entre peticiones",
    "medium: React plus the architecture decisions the team has to make":
        "media: React más las decisiones de arquitectura que el equipo debe tomar",
    "medium: React plus the particulars of mobile (navigation, permissions, building and signing)":
        "media: React más las particularidades del móvil (navegación, permisos, compilación y firma)",
    "medium: Svelte 5 with official documentation and testing; a smaller ecosystem than React or Vue":
        "medio: Svelte 5 con documentación y pruebas oficiales; ecosistema menor que React o Vue",
    "medium: Svelte plus the data loading model and the adapters":
        "media: Svelte más el modelo de carga de datos y los adaptadores",
    "medium: Swift is used by 5.7% of professional developers (Stack Overflow 2025)":
        "medio: Swift lo usa el 5,7 % de los desarrolladores profesionales (Stack Overflow 2025)",
    "medium: Swift, SwiftUI and the App Store rules; all the work goes through Xcode on a Mac":
        "media: Swift, SwiftUI y las reglas de la App Store; todo el trabajo pasa por Xcode en un Mac",
    "medium: TypeScript is used by 48.8% and Fastify by 3.1% of professional developers (Stack Overflow 2025)":
        "medio: TypeScript lo usa el 48,8 % de los desarrolladores profesionales y Fastify el 3,1 % (Stack Overflow 2025)",
    "medium: TypeScript is used by 48.8% and NestJS by 7.4% of professional developers (Stack Overflow 2025)":
        "medio: TypeScript lo usa el 48,8 % de los desarrolladores profesionales y NestJS el 7,4 % (Stack Overflow 2025)",
    "medium: TypeScript is used by 48.8% of professional developers; Hono is not among the frameworks listed in Stack Overflow 2025":
        "medio: TypeScript lo usa el 48,8 % de los desarrolladores profesionales; Hono no figura entre los frameworks listados en Stack Overflow 2025",
    "medium: Vue plus universal rendering and Nuxt's conventions":
        "media: Vue más renderizado universal y convenciones de Nuxt",
    "medium: a JavaScript engine (Hermes) in addition to the native components":
        "medio: un motor de JavaScript (Hermes) además de los componentes nativos",
    "medium: a Nitro server; a static site can also be generated or deployed to serverless and the edge":
        "medio: servidor Nitro; también se puede generar un sitio estático o desplegar en serverless y borde",
    "medium: a Node.js process with a small core":
        "medio: proceso Node.js con un núcleo pequeño",
    "medium: a Node.js process with the dependency injection container loaded":
        "medio: proceso Node.js con el contenedor de inyección de dependencias cargado",
    "medium: a Node.js server (Nitro) for dynamic rendering":
        "medio: servidor Node.js (Nitro) para el renderizado dinámico",
    "medium: a Node.js server; the static export needs no server":
        "medio: servidor Node.js; la exportación estática no necesita servidor",
    "medium: a broad standard library and integrated tooling, with more explicit code than frameworks with conventions":
        "medio: biblioteca estándar amplia y herramientas integradas, con más código explícito que en frameworks con convenciones",
    "medium: a larger initial bundle than small libraries; there is server rendering and hydration":
        "medio: bundle inicial mayor que el de bibliotecas pequeñas; hay renderizado en servidor e hidratación",
    "medium: an app/ directory with conventions; the Rapid OS features rule provides the boundaries":
        "media: directorio app/ con convenciones; la regla de features de Rapid OS aporta los límites",
    "medium: complete official documentation; the Svelte 5 SvelteKit is recent":
        "medio: documentación oficial completa; el SvelteKit de Svelte 5 es reciente",
    "medium: decorators, modules and dependency injection":
        "media: decoradores, módulos e inyección de dependencias",
    "medium: framework startup and code loading with Zeitwerk":
        "medio: arranque del framework y carga de código con Zeitwerk",
    "medium: interpreted CPython; ASGI with uvicorn serves concurrent I/O with async/await":
        "medio: CPython interpretado; ASGI con uvicorn atiende E/S concurrente con async/await",
    "medium: interpreted CPython; WSGI by default and ASGI available":
        "medio: CPython interpretado; WSGI por defecto y ASGI disponible",
    "medium: interpreter startup and import of apps and models":
        "medio: arranque del intérprete e importación de apps y modelos",
    "medium: interpreter startup and import of dependencies":
        "medio: arranque del intérprete e importación de dependencias",
    "medium: it barely imposes where classes go; the boundaries between modules are enforced by tools such as Deptrac":
        "media: casi no impone ubicación de clases; los límites entre módulos los imponen herramientas como Deptrac",
    "medium: it depends on the adapter; the static adapter needs no server":
        "medio: depende del adaptador; el adaptador estático no necesita servidor",
    "medium: it does not impose the folder organization; it allows colocation next to the routes":
        "media: no impone la organización de carpetas; permite colocación junto a las rutas",
    "medium: it does not prescribe a folder structure; the Rapid OS features rule provides the boundaries":
        "media: no prescribe estructura de carpetas; la regla de features de Rapid OS aporta los límites",
    "medium: it offers the essentials and the rest is composed with plugins":
        "medio: ofrece lo esencial y el resto se compone con plugins",
    "medium: it requires understanding SQL and RLS policies, because authorization lives in the database":
        "media: exige entender SQL y las políticas RLS, porque la autorización vive en la base de datos",
    "medium: its own and third-party middleware, and the same code runs on several runtimes":
        "medio: middleware propio y de terceros, y el mismo código corre en varios runtimes",
    "medium: many built-in pieces to learn, with extensive documentation":
        "media: muchas piezas incluidas que aprender, con documentación extensa",
    "medium: many implicit conventions to learn":
        "media: muchas convenciones implícitas que aprender",
    "medium: modeling documents for the queries and writing security rules and App Check":
        "media: modelar documentos para las consultas y escribir reglas de seguridad y App Check",
    "medium: official plugins for PostgreSQL, MySQL, Redis and MongoDB; younger than Express":
        "medio: plugins oficiales para PostgreSQL, MySQL, Redis y MongoDB; más joven que Express",
    "medium: one CPython process per worker with the framework loaded":
        "medio: un proceso CPython por worker con el framework cargado",
    "medium: one CPython process per worker with the interpreter and the libraries loaded":
        "medio: un proceso CPython por worker con el intérprete y las librerías cargadas",
    "medium: only src/pages is reserved; the Rapid OS features rule provides the boundaries":
        "media: solo src/pages está reservado; la regla de features de Rapid OS aporta los límites",
    "medium: packwerk lets you enforce boundaries between packages, but constants are loaded by convention":
        "media: packwerk permite imponer límites entre paquetes, pero las constantes se cargan por convención",
    "medium: plugins, encapsulation and JSON Schema":
        "media: plugins, encapsulación y JSON Schema",
    "medium: src/lib and src/routes by convention; the Rapid OS features rule provides the boundaries":
        "media: src/lib y src/routes como convención; la regla de features de Rapid OS aporta los límites",
    "medium: the Flutter engine and its Dart runtime go inside the app":
        "medio: el motor de Flutter y su runtime de Dart van dentro de la app",
    "medium: the JavaScript engine and the included native modules add to the app's code":
        "medio: el motor de JavaScript y los módulos nativos incluidos se suman al código de la app",
    "medium: the component tree and its state live in the browser":
        "medio: el árbol de componentes y su estado viven en el navegador",
    "medium: the documentation advises bundling with webpack and lazy-loading modules in serverless":
        "medio: la documentación aconseja empaquetar con webpack y cargar módulos de forma perezosa en serverless",
    "medium: the engine goes inside the app; the sample app weighs about 6 MB compressed in an arm64 APK":
        "medio: el motor va dentro de la app; la app de ejemplo pesa unos 6 MB comprimida en un APK de arm64",
    "medium: the rules and the indexes live in repository files and are tested in the emulator":
        "media: las reglas y los índices viven en archivos del repositorio y se prueban en el emulador",
    "medium: the whole component tree and its state live in the browser":
        "medio: todo el árbol de componentes y su estado viven en el navegador",
    "medium: there is no official structure for a Vite project; the Rapid OS features rule provides the boundaries":
        "media: no hay estructura oficial para un proyecto Vite; la regla de features de Rapid OS aporta los límites",
    "medium: there is no official structure; the Rapid OS features rule provides the boundaries":
        "media: no hay estructura oficial; la regla de features de Rapid OS aporta los límites",
    "medium; Native AOT can need less memory than running with JIT":
        "medio; Native AOT puede requerir menos memoria que la ejecución con JIT",
    "minimal startup and low memory without a native image are needed":
        "se necesita arranque mínimo y poca memoria sin imagen nativa",
    "mobile and web apps with document-shaped data and real-time sync":
        "apps móviles y web con datos en forma de documentos y sincronización en tiempo real",
    "modular monoliths in TypeScript":
        "monolitos modulares en TypeScript",
    "modular monoliths with Spring Modulith":
        "monolitos modulares con Spring Modulith",
    "monoliths with server-rendered templates (covers frontend and backend)":
        "monolitos con plantillas de servidor (cubre frontend y backend)",
    "monoliths with server-rendered views (covers frontend and backend)":
        "monolitos con vistas de servidor (cubre frontend y backend)",
    "native: Jetpack Compose, the recommended toolkit for the Android interface":
        "nativa: Jetpack Compose, el kit recomendado para la interfaz de Android",
    "native: SwiftUI draws with the system components":
        "nativa: SwiftUI dibuja con los componentes del sistema",
    "network services with many concurrent connections":
        "servicios de red con muchas conexiones concurrentes",
    "no confirmation was received":
        "no se recibió la confirmación",
    "no layer":
        "ninguna",
    "no test summary":
        "sin resumen de tests",
    "no: App Store guideline 2.5.2 forbids downloading code that adds or changes features; each change goes through review":
        "no: la guía 2.5.2 de la App Store prohíbe descargar código que añada o cambie funcionalidades; cada cambio pasa por la revisión",
    "none":
        "ninguno",
    "not checked yet (rapid check --gate gate.tests)":
        "sin comprobar todavía (rapid check --gate gate.tests)",
    "one event loop per isolate with async/await; heavy work goes to another isolate, which shares no memory and communicates through messages":
        "un event loop por isolate con async/await; el trabajo pesado va a otro isolate, que no comparte memoria y se comunica por mensajes",
    "one worker per request with PHP-FPM; Octane (FrankenPHP, Swoole, RoadRunner) keeps workers in memory":
        "un worker por petición con PHP-FPM; Octane (FrankenPHP, Swoole, RoadRunner) mantiene workers en memoria",
    "optional TypeScript that create-vue offers when creating the project":
        "TypeScript opcional que create-vue ofrece al crear el proyecto",
    "pages that must load fast with little JavaScript":
        "páginas que deben cargar rápido con poco JavaScript",
    "pgx is the PostgreSQL driver and sqlc generates typed code from the SQL. Migrations with goose (`GOOSE_DRIVER` and `GOOSE_DBSTRING` give the engine and the connection); golang-migrate is the alternative.":
        "pgx es el driver de PostgreSQL y sqlc genera código con tipos desde el SQL. Migraciones con goose (`GOOSE_DRIVER` y `GOOSE_DBSTRING` dan el motor y la conexión); golang-migrate es la alternativa.",
    "plugins from pub.dev and from the Flutter team; your own native code goes in a plugin or through platform channels in Swift and Kotlin":
        "plugins de pub.dev y del equipo de Flutter; el código nativo propio va en un plugin o por platform channels en Swift y Kotlin",
    "ponytail  (bundled copy, commit {value})":
        "ponytail  (copia incluida, commit {value})",
    "ponytail for {harness_id} was installed by an earlier version of Rapid OS and differs from the current copy (commit {value}).":
        "ponytail para {harness_id} lo instaló una versión anterior de Rapid OS y difiere de la copia actual (commit {value}).",
    "ponytail installed. In each project, 'rapid extras use ponytail' adds the rule to the agent files.":
        "ponytail instalado. En cada proyecto, 'rapid extras use ponytail' añade la regla a los archivos del agente.",
    "products with a relational data model and a lot of CRUD logic":
        "productos con modelo de datos relacional y mucha lógica de CRUD",
    "products with a relational data model and an admin":
        "productos con modelo de datos relacional y administración",
    "products with a relational model, queues and scheduled tasks":
        "productos con modelo relacional, colas y tareas programadas",
    "products with relational data (users, orders, inventory) that need SQL and transactions":
        "productos con datos relacionales (usuarios, pedidos, inventario) que necesitan SQL y transacciones",
    "project: {path}":
        "proyecto: {path}",
    "projects that must keep their current conventions":
        "proyectos que deben mantener sus convenciones actuales",
    "projects that want to be able to move to a standard Postgres or self-host":
        "proyectos que quieren poder salir a un Postgres estándar o autoalojarse",
    "proprietary and not self-hostable: leaving means rewriting the data access and exporting the documents":
        "propietario y sin autoalojamiento: salir implica reescribir el acceso a datos y exportar los documentos",
    "prototype: {skipped_list} are left skipped; the brief is the hypothesis. You can write them whenever you want with rapid setup doc <id> --reopen.":
        "prototype: {skipped_list} quedan omitidos; el brief es la hipótesis. Puedes escribirlos cuando quieras con rapid setup doc <id> --reopen.",
    "prototypes where the schema still changes often":
        "prototipos donde el esquema aún cambia con frecuencia",
    "public_dirs must be a list of folders.":
        "public_dirs debe ser una lista de carpetas.",
    "public_entry must be a non-empty relative path.":
        "public_entry debe ser una ruta relativa no vacía.",
    "public_policy must be one of {values}.":
        "public_policy debe ser uno de {values}.",
    "pure_layer '{pure_layer}' is not a layer of layers.":
        "pure_layer '{pure_layer}' no es una capa de layers.",
    "rapid prototype graduate moves this project to mvp: governed runs with tests and human approval. The architecture stays layered (now checked by gate.architecture), coding-rules.md and security.md are regenerated (copies in .rapid-os/backups/) and the skipped documents are asked for again.":
        "rapid prototype graduate pasa este proyecto a mvp: runs gobernados con tests y aprobación humana. La arquitectura sigue por capas (ahora la comprueba gate.architecture), coding-rules.md y security.md se regeneran (copias en .rapid-os/backups/) y los documentos omitidos se piden de nuevo.",
    "read without AST: syntax newer than the Python of Rapid OS (3.{minor})":
        "leído sin AST: sintaxis más nueva que el Python de Rapid OS (3.{minor})",
    "relational: tables, foreign keys, transactions and SQL on Postgres; the schema evolves through migrations":
        "relacional: tablas, claves foráneas, transacciones y SQL sobre Postgres; el esquema evoluciona por migraciones",
    "reproduction not checked at the baseline ({task_ids_list})":
        "reproducción sin comprobar en el baseline ({task_ids_list})",
    "restricted_imports allows layers that do not exist: {unknown_list}.":
        "restricted_imports permite capas que no existen: {unknown_list}.",
    "restricted_imports must be a list.":
        "restricted_imports debe ser una lista.",
    "roles must be an object that maps each layer to a folder or a list of folders.":
        "roles debe ser un objeto que asigna a cada capa una carpeta o una lista de carpetas.",
    "roles.{role} must name a layer of layers and a folder or list of folders.":
        "roles.{role} debe nombrar una capa de layers y una carpeta o lista de carpetas.",
    "root":
        "raíz",
    "services deployed to Azure or in containers":
        "servicios que se despliegan en Azure o en contenedores",
    "services with strict latency and memory requirements":
        "servicios con requisitos estrictos de latencia y memoria",
    "shared cannot import any layer (here, '{layer}')":
        "shared no puede importar ninguna capa (aquí, '{layer}')",
    "shared cannot import any module (here, '{module}')":
        "shared no puede importar ningún módulo (aquí, '{module}')",
    "single-threaded event loop with asynchronous I/O; worker threads for CPU":
        "bucle de eventos de un hilo con E/S asíncrona; worker threads para CPU",
    "sites with dynamic content and SEO":
        "sitios con contenido dinámico y SEO",
    "skipped    {shortcut}: {code} {reason}":
        "omitido    {shortcut}: {code} {reason}",
    "small teams that prioritize development speed":
        "equipos pequeños que priorizan velocidad de desarrollo",
    "small teams that want interface and API in a single project":
        "equipos pequeños que quieren interfaz y API en un solo proyecto",
    "small: no added engine, and R8 removes and shrinks unused code":
        "pequeño: sin motor añadido, y R8 elimina y acorta el código que no se usa",
    "small: no added engine; the App Store limits the size of apps downloaded over cellular data":
        "pequeño: sin motor añadido; la App Store limita el tamaño de las apps que se descargan por datos móviles",
    "standard Python type annotations; Pydantic validates the data at runtime":
        "anotaciones de tipos estándar de Python; Pydantic valida los datos en ejecución",
    "standards/security.md does not mention OWASP ASVS: the project was initialized before the security baseline.":
        "standards/security.md no menciona OWASP ASVS: el proyecto se inicializó antes de la base de seguridad.",
    "static typing":
        "tipado estático",
    "static typing (C#)":
        "tipado estático (C#)",
    "static typing (Java)":
        "tipado estático (Java)",
    "static typing with null safety (Kotlin)":
        "tipado estático con seguridad frente a nulos (Kotlin)",
    "static typing with ownership and borrowing checked by the compiler":
        "tipado estático con propiedad y préstamos verificados por el compilador",
    "strict TypeScript with Expo's base configuration (expo/tsconfig.base)":
        "TypeScript estricto con la configuración base de Expo (expo/tsconfig.base)",
    "teams coming from Java, Kotlin, C# or TypeScript that accept learning Dart":
        "equipos que vienen de Java, Kotlin, C# o TypeScript y aceptan aprender Dart",
    "teams that already know Kotlin or Java":
        "equipos que ya conocen Kotlin o Java",
    "teams that already know React and TypeScript":
        "equipos que ya conocen React y TypeScript",
    "teams that already know Swift":
        "equipos que ya conocen Swift",
    "teams that already master Python":
        "equipos que ya dominan Python",
    "teams that already master React":
        "equipos que ya dominan React",
    "teams that already use Google Cloud or want integrated auth and hosting without managing servers":
        "equipos que ya usan Google Cloud o quieren auth y hosting integrados sin administrar servidores",
    "teams that mix components from several frameworks":
        "equipos que mezclan componentes de varios frameworks",
    "teams that prefer a minimal core":
        "equipos que prefieren un núcleo mínimo",
    "teams that prefer less boilerplate in the components":
        "equipos que prefieren menos código repetitivo en los componentes",
    "teams that prefer single-file templates":
        "equipos que prefieren plantillas de un solo archivo",
    "teams that value a framework with decisions already made":
        "equipos que valoran un framework con decisiones ya tomadas",
    "teams that value a small language and standard tooling":
        "equipos que valoran un lenguaje pequeño y herramientas estándar",
    "teams that want null safety on top of the Spring ecosystem":
        "equipos que quieren seguridad frente a nulos sobre el ecosistema Spring",
    "teams with Angular experience":
        "equipos con experiencia en Angular",
    "teams with C# experience":
        "equipos con experiencia en C#",
    "teams with Java and Spring experience":
        "equipos con experiencia en Java y Spring",
    "teams with PHP experience":
        "equipos con experiencia en PHP",
    "teams with Rust experience":
        "equipos con experiencia en Rust",
    "tech-stack.md (Tech stack)":
        "tech-stack.md (Stack Tecnológico)",
    "templates/architecture/{name} was not found.":
        "No se encontró templates/architecture/{name}.",
    "templates/architecture/{template_name} was not found: the project is left without an architecture rule.":
        "No se encontró templates/architecture/{template_name}: el proyecto queda sin regla de arquitectura.",
    "templates/{value}/{value2} was not found: the minimal security standard was used.":
        "No se encontró templates/{value}/{value2}: se usó el estándar de seguridad mínimo.",
    "the API needs a persistent process, RabbitMQ or Kafka":
        "la API necesita un proceso persistente, RabbitMQ o Kafka",
    "the Edge Functions can have cold starts; the database and the data API do not depend on them":
        "las Edge Functions pueden tener arranque en frío; la base de datos y la API de datos no dependen de él",
    "the __init__.py of the module '{module}' can only re-export its {public_entry}":
        "el __init__.py del módulo '{module}' solo puede reexportar su {public_entry}",
    "the app depends mostly on native APIs that have no Expo or community module":
        "la app depende sobre todo de APIs nativas que no tienen módulo de Expo ni de la comunidad",
    "the app must also ship on Android with a single team: Expo or Flutter share the code":
        "la app debe salir también en Android con un solo equipo: Expo o Flutter comparten el código",
    "the app must also ship on iOS with a single team: Expo or Flutter share the code":
        "la app debe salir también en iOS con un solo equipo: Expo o Flutter comparten el código",
    "the application is highly interactive with a lot of client-side state":
        "la aplicación es muy interactiva y con mucho estado en el cliente",
    "the commit and merge were not confirmed":
        "no se confirmó el commit y merge",
    "the commit or the merge failed":
        "falló el commit o el merge",
    "the data lives in MongoDB or Redis":
        "los datos viven en MongoDB o Redis",
    "the data model is nested documents without relations and Firestore is preferred":
        "el modelo de datos es de documentos anidados sin relaciones y se prefiere Firestore",
    "the deadline is short and the team does not know Rust":
        "el plazo es corto y el equipo no conoce Rust",
    "the layer '{layer}' of the module '{module}'":
        "la capa '{layer}' del módulo '{module}'",
    "the layer '{source}' cannot import the layer '{target}' (allowed: {allowed})":
        "la capa '{source}' no puede importar la capa '{target}' (permitidas: {allowed})",
    "the merge was not completed":
        "no se completó el merge",
    "the minimal security standard":
        "el estandar de seguridad minimo",
    "the model is highly relational and needs joins, transactions across many tables or ad hoc SQL":
        "el modelo es muy relacional y necesita joins, transacciones entre muchas tablas o SQL ad hoc",
    "the module '{module}' can only import the public entry point {value} of the module '{module2}', not its layer '{value2}'":
        "el módulo '{module}' solo puede importar el punto público {value} del módulo '{module2}', no su capa '{value2}'",
    "the module '{module}' cannot import the module '{module2}': what they share goes in {shared_root}":
        "el módulo '{module}' no puede importar el módulo '{module2}': lo que comparten va en {shared_root}",
    "the product is an interactive application":
        "el producto es una aplicación interactiva",
    "the project has no backend or database":
        "el proyecto no tiene backend ni base de datos",
    "the same as this version's, it only lacks the Rapid OS mark":
        "igual al de esta versión, solo le falta la marca de Rapid OS",
    "the state of the worktree could not be read: ":
        "no se pudo leer el estado del worktree: ",
    "the team already masters Swift and Kotlin and ships on only one platform":
        "el equipo ya domina Swift y Kotlin y solo se publica en una plataforma",
    "the team does not know Go and the deadline is short":
        "el equipo no conoce Go y el plazo es corto",
    "the team does not use C#":
        "el equipo no usa C#",
    "the team does not use Java":
        "el equipo no usa Java",
    "the team does not use Kotlin":
        "el equipo no usa Kotlin",
    "the team does not use PHP":
        "el equipo no usa PHP",
    "the team does not use Python":
        "el equipo no usa Python",
    "the team does not use Ruby":
        "el equipo no usa Ruby",
    "the team does not use TypeScript":
        "el equipo no usa TypeScript",
    "the team does not want to write SQL or row-level security policies":
        "el equipo no quiere escribir SQL ni políticas de seguridad por fila",
    "the team has no Mac: Xcode only runs on macOS":
        "el equipo no tiene un Mac: Xcode solo funciona en macOS",
    "the team only knows React and TypeScript":
        "el equipo solo conoce React y TypeScript",
    "the team only knows React and TypeScript: Expo builds on what it already knows":
        "el equipo solo conoce React y TypeScript: Expo aprovecha lo que ya sabe",
    "the team prefers few abstractions and minimal startup":
        "el equipo prefiere pocas abstracciones y arranque mínimo",
    "the team standardizes on another language for the backend":
        "el equipo estandariza otro lenguaje para el backend",
    "the team wants a framework with an ORM and an admin included":
        "el equipo quiere un framework con ORM y administración incluidos",
    "the team wants a lightweight library and to choose each piece":
        "el equipo quiere una biblioteca ligera y elegir cada pieza",
    "the team wants a structure imposed by the framework":
        "el equipo quiere una estructura impuesta por el framework",
    "the tests show the change ({evidence_id})":
        "los tests demuestran el cambio ({evidence_id})",
    "the way out is standard Postgres; self-hosting with Docker does not include branches, managed backups or PITR and support comes from the community":
        "la salida es Postgres estándar; el autoalojamiento con Docker no incluye ramas, copias gestionadas ni PITR y el soporte es de la comunidad",
    "the {provider} SDK is only imported from the {allowed_layers_list} layer of a feature or from the single client of shared ({files}), not from {where}":
        "el SDK de {provider} solo se importa desde la capa {allowed_layers_list} de una funcionalidad o desde el cliente único de shared ({files}), no desde {where}",
    "there are no official over-the-air updates: each code change ships as a new version in the stores":
        "no hay actualizaciones por aire oficiales: cada cambio de código sale como versión nueva en las tiendas",
    "there are no over-the-air updates: Google Play in-app updates only invite installing the new version from the store":
        "no hay actualizaciones por aire: las actualizaciones in-app de Google Play solo invitan a instalar la versión nueva de la tienda",
    "this file":
        "este archivo",
    "up to date":
        "al día",
    "user configuration: {path}":
        "configuración de usuario: {path}",
    "very high: Expo SDK 58 with React Native 0.88 and React 19.3; React Native recommends starting with a framework such as Expo":
        "muy alto: Expo SDK 58 con React Native 0.88 y React 19.3; React Native recomienda empezar con un framework como Expo",
    "very high: Jetpack (AndroidX) and the Android Gradle Plugin 9.5, maintained by Google":
        "muy alto: Jetpack (AndroidX) y el Android Gradle Plugin 9.5, mantenidos por Google",
    "very high: React 19.3; Create React App is deprecated in favor of frameworks and tools such as Vite":
        "muy alto: React 19.3; Create React App está deprecado a favor de frameworks y herramientas como Vite",
    "very high: React is used by 46.9% of professional developers (Stack Overflow 2025)":
        "muy alto: React lo usa el 46,9 % de los desarrolladores profesionales (Stack Overflow 2025)",
    "very high: Spring Boot 4.2 with published support versions and starters for data and messaging":
        "muy alto: Spring Boot 4.2 con versiones de soporte publicadas y starters para datos y mensajería",
    "very high: Xcode 27 with Swift 6.4, SwiftUI and Apple's frameworks":
        "muy alto: Xcode 27 con Swift 6.4, SwiftUI y los frameworks de Apple",
    "very high: a Google product with SDKs for web, mobile and server; Cloud Functions support Node.js 20 and 22":
        "muy alto: producto de Google con SDK para web, móvil y servidor; las Cloud Functions soportan Node.js 20 y 22",
    "very high: a support policy with active LTS (16.x) and maintenance (15.x)":
        "muy alto: política de soporte con LTS activo (16.x) y de mantenimiento (15.x)",
    "very high: native code compiled by Swift, without an engine or a bridge":
        "muy alto: código nativo compilado por Swift, sin motor ni puente",
    "very high: native code on ART; Baseline Profiles precompile the critical journeys and speed up execution by around 30% from the first launch":
        "muy alto: código nativo sobre ART; los Baseline Profiles precompilan los recorridos críticos y aceleran la ejecución en torno a un 30 % desde el primer arranque",
    "very widespread in mobile and web development; the document model is specific to Firestore":
        "muy extendido en desarrollo móvil y web; el modelo de documentos es específico de Firestore",
    "web SDK in TypeScript; the functions can be written in TypeScript (code in functions/src, compiled output in functions/lib)":
        "SDK web en TypeScript; las funciones pueden escribirse en TypeScript (código en functions/src, salida compilada en functions/lib)",
    "web applications and SaaS with server rendering":
        "aplicaciones web y SaaS con renderizado en servidor",
    "with the 'rapid check' evidence it already has.":
        "con la evidencia de 'rapid check' que ya tiene.",
    "without the Rapid OS mark (a version earlier than 3.2.0rc5, or written by the person)":
        "sin la marca de Rapid OS (versión anterior a 3.2.0rc5, o lo escribió la persona)",
    "written by an earlier version of Rapid OS, not changed by the person":
        "escrito por una versión anterior de Rapid OS, sin cambios de la persona",
    "{ARCHITECTURE_CODE} invalid architecture.json: {message}":
        "{ARCHITECTURE_CODE} architecture.json inválido: {message}",
    "{EXTRA_REQUEST_CODE} An extras subcommand is required (list, install, remove, use).":
        "{EXTRA_REQUEST_CODE} Subcomando de extras requerido (list, install, remove, use).",
    "{EXTRA_REQUEST_CODE} This project is not indexed: run 'codegraph init' at its root so the agent can use codegraph_explore.":
        "{EXTRA_REQUEST_CODE} Este proyecto no está indexado: ejecuta 'codegraph init' en su raíz para que el agente pueda usar codegraph_explore.",
    "{INPUT_ENCODING_CODE} The text from {source} is not valid UTF-8 (byte 0x{value:02x} at position {start}). Save the content as UTF-8 and send it again; Rapid OS does not store altered text.":
        "{INPUT_ENCODING_CODE} El texto de {source} no es UTF-8 válido (byte 0x{value:02x} en la posición {start}). Guarda el contenido como UTF-8 y vuelve a enviarlo; Rapid OS no guarda texto alterado.",
    "{MACOS_CODE} {needs_list} needs macOS with Xcode: its tests (swift test) and its build do not run here. Write the code here and run the tests on a Mac or on a macOS CI runner.":
        "{MACOS_CODE} {needs_list} necesita macOS con Xcode: aquí no corren sus tests (swift test) ni su compilación. Escribe el código aquí y ejecuta los tests en un Mac o en un runner de macOS del CI.",
    "{TEST_COMMAND_MISSING_CODE} test_command ('{value}') cannot run: '{value2}' is not on the PATH, so `rapid task done` and the baseline will fail with \"command not found\".":
        "{TEST_COMMAND_MISSING_CODE} test_command ('{value}') no se puede ejecutar: '{value2}' no se encuentra en el PATH, así que `rapid task done` y la baseline fallarán con «comando no encontrado».",
    "{VERIFY_CODE} The deployment verification failed.":
        "{VERIFY_CODE} La verificación del despliegue falló.",
    "{blocking_count} architecture violation(s) (rule in .rapid-os/standards/architecture.md).":
        "{blocking_count} violación(es) de la arquitectura (regla en .rapid-os/standards/architecture.md).",
    "{code} Invalid context request: {exc}":
        "{code} Solicitud de contexto invalida: {exc}",
    "{code} {file}:{line} imports '{imported}': {message}":
        "{code} {file}:{line} importa '{imported}': {message}",
    "{err_code} Could not read the context source {source_id} ({path}): {message}":
        "{err_code} No se pudo leer la fuente de contexto {source_id} ({path}): {message}",
    "{file} created":
        "{file} creado",
    "{file} does not match the one this version of Rapid OS generates, and it was edited.":
        "{file} no coincide con el que genera esta versión de Rapid OS y fue editado.",
    "{file} does not match the one this version of Rapid OS writes and has no Rapid OS mark (an earlier version than 3.2.0rc5 wrote it, or the person did): the agent does not see the new rules.":
        "{file} no coincide con el que escribe esta versión de Rapid OS y no lleva la marca de Rapid OS (lo escribió una versión anterior a 3.2.0rc5, o la persona): el agente no ve las reglas nuevas.",
    "{file} does not match the one this version of Rapid OS writes, and it was edited.":
        "{file} no coincide con el que escribe esta versión de Rapid OS y fue editado.",
    "{file} is already the one this version of Rapid OS writes; it only lacks the Rapid OS mark.":
        "{file} ya es el que escribe esta versión de Rapid OS; solo le falta la marca de Rapid OS.",
    "{file} was generated by an earlier version of Rapid OS and does not audit what this version audits (dependencies in each component's folder, scanners that do not block one another).":
        "{file} lo generó una versión anterior de Rapid OS y no audita lo que esta versión audita (dependencias en la carpeta de cada componente, escáneres que no se bloquean entre sí).",
    "{file} was written by an earlier version of Rapid OS and this version would write it differently (for example, new supply-chain rules): the agent does not see them.":
        "{file} lo escribió una versión anterior de Rapid OS y esta versión lo escribiría distinto (por ejemplo, reglas de cadena de suministro nuevas): el agente no las ve.",
    "{file}.new is still next to {file}: compare it and rename it, or delete it. Meanwhile the agent reads the old one.":
        "{file}.new sigue al lado de {file}: compáralo y renómbralo, o bórralo. Mientras tanto el agente lee el anterior.",
    "{key} must be a non-empty relative path.":
        "{key} debe ser una ruta relativa no vacía.",
    "{label} hooks: {action} ({value}).":
        "Hooks de {label}: {action} ({value}).",
    "{legacy} is Antigravity's old file and was not touched; Antigravity uses {written_path}. If it has servers you want to keep, copy them to the new one.":
        "{legacy} es el archivo antiguo de Antigravity y no se tocó; Antigravity usa {written_path}. Si tiene servidores que quieras conservar, cópialos al nuevo.",
    "{name} contains \"{sample}\": UTF-8 read as cp1252. Rewrite it with `rapid setup doc <id> --source drafted --replace --file <path>` from a UTF-8 file.":
        "{name} contiene «{sample}»: UTF-8 leído como cp1252. Reescríbelo con `rapid setup doc <id> --source drafted --replace --file <ruta>` desde un archivo UTF-8.",
    "{name} created":
        "{name} creado",
    "{name} exported":
        "{name} exportado",
    "{path}:{line}: it looks like a secret key of {what} in client code":
        "{path}:{line}: parece una clave secreta de {what} en código del cliente",
    "{path}:{line}: {what} is a public variable and its name says it is a secret":
        "{path}:{line}: {what} es una variable pública y su nombre dice que es un secreto",
    "{prefix}{changed} file(s) to write, {value} unchanged.":
        "{prefix}{changed} archivo(s) a escribir, {value} sin cambios.",
    "{prefix}{value} file(s) to remove.":
        "{prefix}{value} archivo(s) a eliminar.",
    "{pure_layer} cannot import '{top_package}' (web framework, ORM or external client); the rule is in domain_forbidden_imports of architecture.json":
        "{pure_layer} no puede importar '{top_package}' (framework web, ORM o cliente externo); la regla está en domain_forbidden_imports de architecture.json",
    "{reason} Try another path.":
        "{reason} Prueba con otra ruta.",
    "{shown} does not exist in the stories of {brief_file}; nothing changed":
        "{shown} no existe en las historias de {brief_file}; no cambió nada",
    "{shown} reopened in {file} (only that line changed)":
        "{shown} reabierta en {file} (solo cambió esa línea)",
    "{shown} was already unchecked in {file}; nothing changed":
        "{shown} ya estaba sin marcar en {file}; no cambió nada",
    "{shown} will be checked when the run passes":
        "{shown} se marcará cuando el run pase",
    "{story_id} checked as done in {brief_file}":
        "{story_id} marcada como hecha en {brief_file}",
    "{story_id} was already checked in {brief_file}; nothing changed":
        "{story_id} ya estaba marcada en {brief_file}; no cambió nada",
    "ℹ️  {file} is already resolved; it is kept.":
        "ℹ️  {file} ya está resuelto; se conserva.",
    "✂️  COPY THIS PROMPT INTO YOUR AGENT (CURSOR/CLAUDE)":
        "✂️  COPIA ESTE PROMPT EN TU AGENTE (CURSOR/CLAUDE)",
    "📂 File path (.md, .txt; 0 to go back): ":
        "📂 Ruta del archivo (.md, .txt; 0 para volver): ",
}
