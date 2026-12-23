"""Spanish translations of the Rapid OS messages: English message (the key in the code) -> Spanish."""

MESSAGES = {
    "Kept local edits in {path}. Review the agent rules before regenerating them.":
        "Se conservaron las ediciones locales de {path}. Revisa las reglas del agente antes de regenerarlas.",
    "Use the CodeGraph index in the main checkout. No worktree index was created.":
        "Usa el índice de CodeGraph del repositorio principal. Se omitió la indexación del worktree.",
    "Use ponytail to define the smallest change that meets every acceptance criterion and business rule.":
        "Usa ponytail para definir el cambio mínimo que cumpla todos los criterios de aceptación y las reglas de negocio.",
    "Use ponytail to scope the fix to the root cause. Preserve the reproduction and regression test.":
        "Usa ponytail para acotar la corrección a la causa raíz. Conserva la reproducción y la prueba de regresión.",
    "Use ponytail to limit unrelated changes while covering every finding, control and required test.":
        "Usa ponytail para limitar los cambios ajenos al alcance y cubrir cada hallazgo, control y prueba exigida.",
    "Use ponytail to plan only the necessary resources. Keep rollback, verification and human approval.":
        "Usa ponytail para planear solo los recursos necesarios. Conserva la reversión, la verificación y la aprobación humana.",
    "CodeGraph is unavailable. Run codegraph init at the project root when installed.":
        "CodeGraph no está disponible. Una vez instalado, ejecuta codegraph init en la raíz del proyecto.",
    "Existing .codegraph path without a database. Check it before running codegraph init.":
        "La ruta .codegraph ya existe sin una base de datos. Revísala antes de ejecutar codegraph init.",
    "Automatic indexing needs the pinned global CodeGraph CLI. Check rapid extras list.":
        "La indexación automática requiere la versión global fijada de CodeGraph. Consulta rapid extras list.",
    "CodeGraph initialization failed. Check codegraph init at the project root.":
        "Falló la inicialización de CodeGraph. Revisa codegraph init en la raíz del proyecto.",
    "Follow the AGENT TOOLS rules for this agent and the extra guidance in `action.instructions`. Skip tools that are unavailable.":
        "Sigue las reglas de AGENT TOOLS para este agente y las indicaciones de `action.instructions`. Omite las herramientas que no estén disponibles.",
    "Use codegraph_explore to locate code relevant to the hypothesis. In a worktree, set projectPath to the main checkout and inspect local edits directly.":
        "Usa codegraph_explore para localizar el código relacionado con la hipótesis. En un worktree, apunta projectPath al repositorio principal y revisa directamente los cambios locales.",
    "Use the ponytail skill for the smallest experiment that answers the hypothesis. Keep the chosen testing strategy, safety checks and notes.":
        "Usa la habilidad ponytail para el experimento mínimo que responda a la hipótesis. Mantén la estrategia de pruebas elegida, los controles de seguridad y las notas.",
    "Use ponytail to scope the smallest experiment that can distinguish the alternatives.":
        "Usa ponytail para delimitar el experimento mínimo que permita distinguir las alternativas.",
    "Use ponytail to keep the experiment focused. Preserve the comparison criteria, sources and attached evidence.":
        "Usa ponytail para acotar el experimento. Conserva los criterios de comparación, las fuentes y las evidencias adjuntas.",
    "Cannot read the active session.": "No se puede leer la sesión activa.",
    "create": "crear",
    "update": "actualizar",
    "remove": "eliminar",
    "skip": "omitir",
    "unchanged": "sin cambios",
    "installed": "instalado",
    "missing": "ausente",
    "outdated": "desactualizado",
    "unmanaged": "no gestionado",
    "conflict": "conflicto",
    "Missing Pi UI bundle. Reinstall Rapid OS.": "Faltan los archivos de la interfaz de Pi. Reinstala Rapid OS.",
    "Refusing a linked Pi UI path: {path}": "Se rechaza una ruta enlazada de la interfaz de Pi: {path}",
    "Pi UI conflict. Nothing written. Review the edited files.": "Conflicto en la interfaz de Pi. No se escribió nada. Revisa los archivos editados.",
    "Pi UI installed. Review project trust with /trust, then /reload and /rapid.": "Interfaz de Pi instalada. Revisa la confianza del proyecto con /trust y luego usa /reload y /rapid.",
    "rapid status --full requires --json.": "rapid status --full requiere --json.",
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
    "\nSimilar citations (use one, as it is):":
        "\nCitas parecidas (usa una, tal cual):",
    "\nTip: 'rapid shortcuts install' creates the /rapid-<mode> commands in your agents.":
        "\nTip: 'rapid shortcuts install' crea los comandos /rapid-<modo> en tus agentes.",
    "\nTo leave the project document (docs/DEPLOYMENT.md): rapid setup doc deployment --reopen":
        "\nPara dejar el documento del proyecto (docs/DEPLOYMENT.md): rapid setup doc deployment --reopen",
    "\n{id} is still in progress; wait for the agent to run `rapid task done {id}`.":
        "\n{id} sigue en curso; espera a que el agente ejecute `rapid task done {id}`.",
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
    "  (evidence: {ids})":
        "  (evidencia: {ids})",
    "  (no changes)":
        "  (sin cambios)",
    "  Accepted as they are by {reviewer}: «{reason}»":
        "  Aceptados como están por {reviewer}: «{reason}»",
    "  Explanation: {explanation}":
        "  Explicación: {explanation}",
    "  How it was found: {how_found}":
        "  Cómo se encontró: {how_found}",
    "  Production files not proved by tests (tests still pass if reverted):":
        "  Archivos de producción no probados por los tests (los tests siguen pasando si se revierten):",
    "  Test files of the run:":
        "  Archivos de test del run:",
    "  Tests that already existed, weakened by the run:":
        "  Tests que ya existían, debilitados por el run:",
    "  Tests using non-proving assertions:":
        "  Tests con aserciones que no prueban el cambio:",
    "  Warning: {warning}":
        "  Aviso: {warning}",
    "  Why: {why}":
        "  Por qué: {why}",
    "  [X]  {label}: no test names it":
        "  [X]  {label}: ningún test lo nombra",
    "  [X]  {label}: only hollow tests, they pass without the implementation ({items})":
        "  [X]  {label}: solo tests huecos, pasan sin la implementación ({items})",
    "  [X]  {label}: test passed without the implementation and checks no compared value ({items})":
        "  [X]  {label}: el test pasó sin la implementación y no compara ningún valor ({items})",
    "  [ok] {label}: passed on the baseline too — verify it guards unchanged behavior ({items})":
        "  [ok] {label}: pasó también en el baseline — verifica que proteja comportamiento sin cambios ({items})",
    "    [!]  {path}: tests still pass with this file's changes reverted — review its diff":
        "    [!]  {path}: los tests siguen pasando al revertir este archivo — revisa su diff",
    " (+{value} more)":
        " (+{value} más)",
    " (There are no local templates in templates/skills)":
        " (No hay templates locales en templates/skills)",
    " (agent)":
        " (agente)",
    " (and {value} more)":
        " (y {value} más)",
    " (architecture.md and architecture.json rewritten; previous copies as .bak)":
        " (architecture.md y architecture.json reescritos; copias anteriores como .bak)",
    " (decided by the agent: the person delegated)":
        " (decidido por el agente: la persona delegó)",
    " (no test summary in the output; the count comes from the exit code)":
        " (sin resumen de tests en la salida; el conteo sale del código de salida)",
    " (only because it does not load)":
        " (solo porque no carga)",
    " (security.md and coding-rules.md regenerated; previous copies as .bak)":
        " (security.md y coding-rules.md regenerados; copias anteriores como .bak)",
    " ({commands} gave no test summaries: that part of the command did not get to run its tests)":
        " ({commands} no dieron un resumen de tests: esa parte del comando no llegó a ejecutar sus tests)",
    " ({commands} gave no test summary: that part of the command did not get to run its tests)":
        " ({commands} no dio un resumen de tests: esa parte del comando no llegó a ejecutar sus tests)",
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
    " Here there are several citations separated by commas: choose one.":
        " Aquí hay varias citas separadas por comas: elige una.",
    " No changes.":
        " Sin cambios.",
    " The worktree \"{workspace_path}\" (branch rapid/{run_id}) is kept; if you no longer need it: git worktree remove \"{workspace_path}\". {UNINTEGRATED_FORCE_WARNING}":
        " El worktree \"{workspace_path}\" (rama rapid/{run_id}) se conserva; si ya no lo necesitas: git worktree remove \"{workspace_path}\". {UNINTEGRATED_FORCE_WARNING}",
    " Use 'rapid skill add <name>' to install thousands of community skills.":
        " Usa 'rapid skill add <nombre>' para instalar miles de skills de la comunidad.",
    " Your tasks were renumbered to match the run: {moved_list}.":
        " Tus tareas se renumeraron para coincidir con el run: {moved_list}.",
    " and {value} more":
        " y {value} más",
    " in {names}":
        " en {names}",
    " than at the start":
        " que al empezar",
    "\"deploy_plan\": {\"profile\": \"prototype|mvp|corporate\", \"platform\": \"<rapid deploy recommend>\", \"iac\": \"terraform|native|none\", \"ci\": \"github-actions|gitlab-ci|jenkins|none\", \"environments\": [\"production\"], \"secrets_strategy\": \"...\", \"rollback\": \"...\", \"smoke_check\": \"...\", \"artifacts\": [\"<relative path>\"]}; with platform eas or fastlane add \"stores\": [\"app-store\", \"google-play\"] (and \"environments\" are tracks: internal, beta, production); with ci jenkins on aws, azure or gcp add \"ci_auth\": \"oidc|store\" (store in corporate needs \"ci_auth_reason\")":
        "\"deploy_plan\": {\"profile\": \"prototype|mvp|corporate\", \"platform\": \"<rapid deploy recommend>\", \"iac\": \"terraform|native|none\", \"ci\": \"github-actions|gitlab-ci|jenkins|none\", \"environments\": [\"production\"], \"secrets_strategy\": \"...\", \"rollback\": \"...\", \"smoke_check\": \"...\", \"artifacts\": [\"<ruta relativa>\"]}; con platform eas o fastlane añade \"stores\": [\"app-store\", \"google-play\"] (y \"environments\" son pistas: internal, beta, production); con ci jenkins en aws, azure o gcp añade \"ci_auth\": \"oidc|store\" (store en corporate necesita \"ci_auth_reason\")",
    "\"root_cause\": {\"file\": \"<file path>\", \"symbol\": \"<function or class>\" or \"line\": <n>, \"how_found\": \"git blame | git log -S | test trace | code reading\", \"explanation\": \"<why it fails>\"}":
        "\"root_cause\": {\"file\": \"<ruta del archivo>\", \"symbol\": \"<función o clase>\" o \"line\": <n>, \"how_found\": \"git blame | git log -S | traza del test | lectura del código\", \"explanation\": \"<por qué falla>\"}",
    "## Current state":
        "## Estado actual",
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
    "(and {count} more)":
        "(y {count} más)",
    "(none)":
        "(ninguno)",
    "(previous) {value}":
        "(previa) {value}",
    "(the full summary could not be put together: {exc})":
        "(no se pudo armar el resumen completo: {exc})",
    "(the spec has no acceptance criteria)":
        "(la spec no tiene criterios de aceptación)",
    "(until {deadline})":
        "(hasta {deadline})",
    ", and it passes on the current one.":
        ", y pasa en el actual.",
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
    ".gitignore covers the signing material":
        ".gitignore cubre el material de firma",
    "/rapid-init (or $rapid-init in Codex)":
        "/rapid-init (o $rapid-init en Codex)",
    "1 earlier violation; it does not block this run (it is debt from before it: fix it with /rapid-refactor).":
        "1 violación previa; no bloquean este run (son deuda anterior a él: corrígelas con /rapid-refactor).",
    "1 earlier violation; it does not block this run (it is debt from before it: fix it with /rapid-refactor, which leaves no touched file in violation).":
        "1 violación previa; no bloquean este run (son deuda anterior a él: corrígelas con /rapid-refactor, que no deja un archivo tocado violando).",
    "1.  **ANALYSIS**: Read `business.md` and compare it with the current code.\n":
        "1.  **ANÁLISIS**: Lee `business.md` y compara con el código actual.\n",
    "1. Do not invent rules that contradict `business.md`.\n":
        "1. No inventes reglas que contradigan `business.md`.\n",
    "10 GB-month of storage; 1 million class A and 10 million class B operations a month; free egress":
        "10 GB-mes de almacenamiento; 1 millón de operaciones de clase A y 10 millones de clase B al mes; salida gratis",
    "10 ms of CPU falls short for heavy SSR or expensive authentication":
        "10 ms de CPU se queda corto para SSR pesado o autenticación costosa",
    "10,000 operations a day; 24-hour message retention":
        "10.000 operaciones al día; retención de mensajes de 24 horas",
    "100 GB of transfer, 1 million function invocations and 4 hours of active CPU a month":
        "100 GB de transferencia, 1 millón de invocaciones de funciones y 4 horas de CPU activa al mes",
    "100,000 requests a day; 10 ms of CPU per invocation; 128 MB of memory":
        "100.000 peticiones al día; 10 ms de CPU por invocación; 128 MB de memoria",
    "15 Android and 15 iOS builds a month":
        "15 builds de Android y 15 de iOS al mes",
    "2.  **DETECTION**: Find violations of the new rules.\n":
        "2.  **DETECCIÓN**: Identifica violaciones a las nuevas reglas.\n",
    "2. If information is missing, ASK.\n":
        "2. Si falta información, PREGUNTA.\n",
    "250 MB of data, 500,000 commands and 10 GB of transfer a month; 1 database":
        "250 MB de datos, 500.000 comandos y 10 GB de transferencia al mes; 1 base de datos",
    "3.  **PLAN**: List the changes before making them.\n":
        "3.  **PLAN**: Enumera los cambios antes de ejecutar.\n",
    "3. Use Clean Architecture and SOLID principles.\n":
        "3. Usa Clean Architecture y principios SOLID.\n",
    "300 credits cover about 20 production deployments or about 15 GB of transfer if spent on one thing only":
        "300 créditos dan para unos 20 despliegues a producción o unos 15 GB de transferencia si se gastan en una sola cosa",
    "300 credits; a production deployment costs 15 credits and each GB of bandwidth 20":
        "300 créditos; un despliegue a producción cuesta 15 créditos y cada GB de ancho de banda 20",
    "4.  **ACTION**: Refactor, putting maintainability and compliance with the rules first.\n":
        "4.  **ACCIÓN**: Refactoriza priorizando la mantenibilidad y el cumplimiento de normas.\n",
    "400 compute minutes a month per group on the shared runners":
        "400 minutos de cómputo al mes por grupo en los runners compartidos",
    "5 million rows read and 100,000 written a day; 5 GB in total; 10 databases":
        "5 millones de filas leídas y 100.000 escritas al día; 5 GB en total; 10 bases de datos",
    "500 MB of database per project, 1 GB of files, 5 GB of egress, 2 active projects":
        "500 MB de base de datos por proyecto, 1 GB de archivos, 5 GB de salida, 2 proyectos activos",
    "500 builds a month, 1 build at a time, 20,000 files per site":
        "500 builds al mes, 1 build a la vez, 20.000 archivos por sitio",
    "750 instance hours a month per workspace; 0.1 CPU and 512 MB":
        "750 horas de instancia al mes por workspace; 0,1 CPU y 512 MB",
    "; Codex runs them once you trust them with /hooks":
        "; Codex los ejecuta cuando confíes en ellos con /hooks",
    "; Copilot runs them in a trusted folder":
        "; Copilot los ejecuta en una carpeta de confianza",
    "; OpenCode loads the plugin when it opens the project":
        "; OpenCode carga el plugin al abrir el proyecto",
    "; Pi loads the extension once you trust the project with /trust":
        "; Pi carga la extensión cuando confías en el proyecto con /trust",
    "<environment>":
        "<entorno>",
    "<hypothesis>":
        "<hipótesis>",
    "<reason>":
        "<motivo>",
    "A Fastfile with beta and release lanes per platform; your CI builds and fastlane uploads.":
        "Fastfile con lanes beta y release por plataforma; tu CI construye y fastlane sube.",
    "A Kotlin SQL library with a DSL and DAO. It does not apply its migration scripts: they are integrated into Flyway or Liquibase (Exposed offers no integration of its own with Liquibase).":
        "Librería SQL de Kotlin con DSL y DAO. No aplica sus scripts de migración: se integran en Flyway o Liquibase (Exposed no ofrece integración propia con Liquibase).",
    "A TypeScript ORM without its own engine: the schema is code and drizzle-kit generates SQL migrations.":
        "ORM de TypeScript sin motor propio: el esquema es código y drizzle-kit genera migraciones SQL.",
    "A TypeScript ORM without its own engine: the schema is code and drizzle-kit generates SQL migrations. In Workers it connects through Hyperdrive with `pg` ≥ 8.16.3 or `mysql2` ≥ 3.13.0 (Drizzle ≥ 0.26.2 on PostgreSQL). The migrations run from CI or locally against the direct connection string (`DATABASE_URL`), not from the Worker.":
        "ORM de TypeScript sin motor propio: el esquema es código y drizzle-kit genera migraciones SQL. En Workers conecta por Hyperdrive con `pg` ≥ 8.16.3 o `mysql2` ≥ 3.13.0 (Drizzle ≥ 0.26.2 en PostgreSQL). Las migraciones corren desde CI o local contra la cadena directa (`DATABASE_URL`), no desde el Worker.",
    "A deploy spec requires deploy_plan: run `rapid deploy recommend --json`, agree on the profile, the platform, the CI and the environments with the person and add it: {shape}.":
        "Una spec deploy requiere deploy_plan: ejecuta `rapid deploy recommend --json`, acuerda el perfil, la plataforma, el CI y los entornos con la persona y añádelo: {shape}.",
    "A full ORM. `AutoMigrate` does not drop columns or version: use versioned migrations. Migrations with goose (`GOOSE_DRIVER` and `GOOSE_DBSTRING` give the engine and the connection); golang-migrate is the alternative.":
        "ORM completo. `AutoMigrate` no borra columnas ni versiona: usa migraciones versionadas. Migraciones con goose (`GOOSE_DRIVER` y `GOOSE_DBSTRING` dan el motor y la conexión); golang-migrate es la alternativa.",
    "A minimal suggestion of the stack, not a decision: the person decides.":
        "Una sugerencia mínima del stack, no una decisión: la persona decide.",
    "A person must confirm the merge in their own terminal.":
        "El merge debe confirmarlo una persona en su propia terminal.",
    "A product with users who pay for it or depend on it: staging and production, a simple CI/CD pipeline and managed services. Terraform is optional.":
        "Producto con usuarios que pagan o dependen de él: staging y producción, un pipeline de CI/CD sencillo y servicios gestionados. Terraform es opcional.",
    "A red reproduction test before fixing, which runs the root_cause code: if the cause is in an adapter, in infrastructure or in the database, it is an integration test with the services up, not one with doubles of the faulty component":
        "Test de reproducción en rojo antes de corregir, que ejecuta el código de root_cause: si la causa está en un adaptador, en infraestructura o en la base de datos, es un test de integración con los servicios levantados, no uno con dobles del componente defectuoso",
    "A reproduction test that runs the root_cause code fails on the baseline and passes after the fix":
        "Un test de reproducción que ejecuta el código de root_cause falla en el baseline y pasa tras la corrección",
    "A review with producer 'user' is only written by `rapid approve <gate>`, in the terminal of the person who approves; `rapid evidence add` cannot record it.":
        "Un review con producer 'user' solo lo escribe `rapid approve <gate>`, en la terminal de la persona que aprueba; `rapid evidence add` no puede registrarlo.",
    "A single member: read the Hobby terms of use before using it for a product":
        "Un solo miembro: revisa los términos de uso de Hobby antes de usarlo para un producto",
    "A spike does not require a baseline. If the contract asks for one, run the given check.":
        "Un spike no exige baseline. Si el contrato la pide, ejecuta la verificación indicada.",
    "A spike does not require tests; the evidence is attached with rapid attach":
        "Un spike no exige tests; la evidencia se adjunta con rapid attach",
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
    "Above the daily limit, requests fail (error 1027) until 00:00 UTC":
        "Por encima del límite diario las peticiones fallan (error 1027) hasta las 00:00 UTC",
    "Acceptance criteria (acceptance.md of the run's revision):":
        "Criterios de aceptación (acceptance.md de la revisión del run):",
    "Acceptance criteria:":
        "Criterios de aceptación:",
    "Acceptance criteria: ":
        "Criterios de aceptación: ",
    "Accepted by {value}: {what}, reason \"{value2}\" ({id})":
        "Aceptado por {value}: {what}, motivo «{value2}» ({id})",
    "Account for {store}: {fee}":
        "Cuenta de {store}: {fee}",
    "Activate the run to start executing tasks.":
        "Activa el run para comenzar la ejecución de tareas.",
    "ActiveModel validations on each model: they apply in the application, not to writes made outside it.":
        "Validaciones de ActiveModel en cada modelo: aplican en la aplicación, no a las escrituras hechas fuera de ella.",
    "Actors/users: ":
        "Actores/usuarios: ",
    "Added .codegraph/ to .gitignore.":
        "Añadido .codegraph/ a .gitignore.",
    "Additional defenses (outside the cause):":
        "Defensas adicionales (fuera de la causa):",
    "Additional defenses: none":
        "Defensas adicionales: ninguna",
    "Affected files/modules, if known: ":
        "Archivos/módulos afectados si se conocen: ",
    "After going over a limit you have to wait 30 days; Hobby does not allow buying extra usage":
        "Al superar un límite hay que esperar 30 días; Hobby no permite comprar uso adicional",
    "After renaming it, run '{STANDARDS_REGENERATE_COMMAND}' to regenerate AGENTS.md/CLAUDE.md.":
        "Después de renombrarlo, ejecuta '{STANDARDS_REGENERATE_COMMAND}' para regenerar AGENTS.md/CLAUDE.md.",
    "All tasks and gates have been completed successfully. Finish the run and remind the person of the secrets they must load and the commands of action.deploy.person_commands before the first deployment.":
        "Todas las tareas y compuertas han sido completadas satisfactoriamente. Finaliza el run y recuerda a la persona los secretos que debe cargar y los comandos de action.deploy.person_commands antes del primer despliegue.",
    "All tasks and gates have been completed successfully. Finish the run and show the findings table with id, CWE, CVSS v4.0 vector, severity and standard_ref rule.":
        "Todas las tareas y compuertas han sido completadas satisfactoriamente. Finaliza el run y muestra la tabla de findings con id, CWE, vector CVSS v4.0, severidad y regla standard_ref.",
    "All tasks and gates have been completed successfully. Finish the run.":
        "Todas las tareas y compuertas han sido completadas satisfactoriamente. Finaliza el run.",
    "Already there: {paths}. Rapid OS does not overwrite them: merge each `.new` into its file and delete it (verify fails while it exists).":
        "Ya existían: {paths}. Rapid OS no los sobrescribe: integra cada `.new` en su archivo y bórralo (verify falla mientras exista).",
    "An ORM and query builder with types checked at compile time.":
        "ORM y query builder con tipos verificados al compilar.",
    "An asynchronous ODM on PyMongo; it includes data and schema migrations.":
        "ODM asíncrono sobre PyMongo; incluye migraciones de datos y de esquema.",
    "An asynchronous and dynamic ORM, built on sqlx (`sea-orm-cli migrate init` creates the migrations folder).":
        "ORM asíncrono y dinámico, construido sobre sqlx (`sea-orm-cli migrate init` crea la carpeta de migraciones).",
    "An entity framework whose schema is Go code; its versioned migrations are generated with Atlas.":
        "Framework de entidades cuyo esquema es código Go; sus migraciones versionadas se generan con Atlas.",
    "An organization with audits, several teams and compliance: a cloud with Terraform, a pipeline with federated identity (OIDC/WIF) and a manual approval for production, and a security review.":
        "Organización con auditoría, varios equipos y cumplimiento: nube con Terraform, pipeline con identidad federada (OIDC/WIF) y aprobación manual para producción, y revisión de seguridad.",
    "Android builds on macOS, Linux or Windows; building and publishing for iOS needs macOS with Xcode":
        "Android compila en macOS, Linux o Windows; compilar y publicar para iOS necesita macOS con Xcode",
    "Android only; the AndroidX libraries require Android 7 (API 24) or later by default, and Google Play requires targeting Android 16 (API 36) for new apps and updates":
        "solo Android; las bibliotecas de AndroidX piden por defecto Android 7 (API 24) o posterior, y Google Play exige apuntar a Android 16 (API 36) en apps nuevas y actualizaciones",
    "Apple Developer Program: 99 USD a year (or its equivalent in local currency)":
        "Apple Developer Program: 99 USD al año (o su equivalente en moneda local)",
    "Approve":
        "Aprobar",
    "Architecture":
        "Arquitectura",
    "Architecture OK according to {delegate}.":
        "Arquitectura OK según {delegate}.",
    "Architecture OK: {checked} file(s) in {modules_count} module(s).":
        "Arquitectura OK: {checked} archivo(s) en {modules_count} módulo(s).",
    "Architecture warning: {line}":
        "Aviso de arquitectura: {line}",
    "Are there legal, cost or time constraints?":
        "¿Hay restricciones legales, de costo o de plazo?",
    "Ask the questions the brief does not answer. Recommend one option and one alternative, and explain the difference with the catalog's factors applied to this product (e.g. memory use and concurrency against development speed). ":
        "Haz las preguntas que el brief no responda. Recomienda una opción y una alternativa, y explica la diferencia con los factors del catálogo aplicados a este producto (p. ej. consumo de memoria y concurrencia frente a velocidad de desarrollo). ",
    "AsyncSession on asyncpg or asyncmy; Alembic ships the `alembic init -t async` template. It does not run on Python Workers: async SQLAlchemy needs greenlet, which that environment does not have.":
        "AsyncSession sobre asyncpg o asyncmy; Alembic trae la plantilla `alembic init -t async`. No corre en Python Workers: SQLAlchemy async necesita greenlet, que ese entorno no tiene.",
    "Azure Container Apps with Terraform, a registry and Key Vault.":
        "Azure Container Apps con Terraform, registro y Key Vault.",
    "Before anything else, run `{command}` and read its output.":
        "Antes de nada, ejecuta `{command}` y lee su salida.",
    "Before the merge, with your credentials (Rapid OS does not run it):":
        "Antes del merge, con tus credenciales (Rapid OS no lo ejecuta):",
    "Before the next story: commit the changes (Rapid OS does not) and clear the context window with {value}. The state lives in .rapid-os/ and in Git; in the new session, `/rapid-next` continues from there.":
        "Antes de la siguiente historia: haz commit de los cambios (Rapid OS no lo hace) y limpia la ventana de contexto con {value}. El estado vive en .rapid-os/ y en Git; en la sesión nueva, `/rapid-next` sigue desde ahí.",
    "Before the person decides, check online the versions and claims of the recommended option and of the alternative in their official sources (your harness's web tools or Context7), cite the URL and the date and record it with `rapid setup research`; if something differs from the catalog, tell the person and do not change the recommendation on your own. Without web access, say so and go on.":
        "Antes de que la persona decida, comprueba en línea las versiones y afirmaciones de la opción recomendada y de la alternativa en sus fuentes oficiales (herramientas web de tu harness o Context7), cita URL y fecha y regístralo con `rapid setup research`; si algo difiere del catálogo, díselo a la persona y no cambies la recomendación por tu cuenta. Sin acceso web, dilo y sigue.",
    "Behaviour changes or new features":
        "Cambios de comportamiento o nuevas funcionalidades",
    "Beside the existing file":
        "Junto al existente",
    "Branch {branch} deleted.":
        "Rama {branch} borrada.",
    "Built on SQLAlchemy and Pydantic, by the same author as FastAPI; it supports the SQLAlchemy databases. FastAPI says to use Alembic directly for the migrations.":
        "Basado en SQLAlchemy y Pydantic, del mismo autor que FastAPI; admite las bases de SQLAlchemy. FastAPI indica usar Alembic directamente para las migraciones.",
    "Business API in Python with FastAPI, Pydantic and asynchronous SQLAlchemy.":
        "API de negocio en Python con FastAPI, Pydantic y SQLAlchemy asíncrono.",
    "Business goal: ":
        "Objetivo de negocio: ",
    "Business rule 1":
        "Regla de negocio 1",
    "Business rule the bug breaks":
        "Regla de negocio que el bug viola",
    "Business rules":
        "Reglas de negocio",
    "Business rules:":
        "Reglas de negocio:",
    "Business rules: ":
        "Reglas de negocio: ",
    "C# API with ASP.NET Core: Minimal APIs or controllers, Entity Framework Core and Microsoft tooling.":
        "API en C# con ASP.NET Core: Minimal APIs o controladores, Entity Framework Core y herramientas de Microsoft.",
    "CI without long-lived keys":
        "CI sin claves de larga duración",
    "CLI {cli}, no index":
        "CLI {cli}, sin índice",
    "CLI: `supabase init`, `supabase start` (needs a container runtime such as Docker), `supabase db reset`, `supabase test db`":
        "CLI: `supabase init`, `supabase start` (necesita un runtime de contenedores como Docker), `supabase db reset`, `supabase test db`",
    "CPU parallelism within a process is needed":
        "se necesita paralelismo de CPU dentro de un proceso",
    "Calling Vercel Skills to install '{validated_skill}'...":
        "Invocando Vercel Skills para instalar '{validated_skill}'...",
    "Capabilities lock written to: {lock_path} ({profiles_count} profiles)":
        "Capabilities lock escrito en: {lock_path} ({profiles_count} profiles)",
    "Careful: --force when removing the worktree deletes the run's unintegrated work; integrate it first (rapid finish --merge or git merge).":
        "Ojo: --force al retirar el worktree borra el trabajo sin integrar del run; intégralo antes (rapid finish --merge o git merge).",
    "Changes that will go into the commit (git -C \"{workspace}\" status --short):":
        "Cambios que entrarán al commit (git -C \"{workspace}\" status --short):",
    "Changes without a note: {files}":
        "Cambios sin nota: {files}",
    "Characterization tests where coverage is missing":
        "Tests de caracterización donde falte cobertura",
    "Check after deploying: {value}":
        "Comprobación tras desplegar: {value}",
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
    "Cloud Run: `gcloud run deploy --source` to start, Terraform and a pipeline with WIF to grow.":
        "Cloud Run: `gcloud run deploy --source` para empezar, Terraform y un pipeline con WIF para crecer.",
    "Cloudflare Queues, with other semantics: at-least-once delivery, in batches and with retries; the consumer must be idempotent.":
        "Cloudflare Queues, con otra semántica: entrega al menos una vez, en lotes y con reintentos; el consumidor debe ser idempotente.",
    "Cloudflare has no documented MongoDB service of its own and Hyperdrive only connects PostgreSQL and MySQL: outside Cloudflare.":
        "Cloudflare no tiene servicio propio de MongoDB documentado y Hyperdrive solo conecta PostgreSQL y MySQL: fuera de Cloudflare.",
    "CodeGraph is installed with npm and Node.js/npm is not available: install Node.js (LTS) and run the command again.":
        "CodeGraph se instala con npm y Node.js/npm no está disponible: instala Node.js (LTS) y vuelve a ejecutar el comando.",
    "CodeGraph registered. Restart the agent. Run 'rapid setup finish' in other configured projects.":
        "CodeGraph registrado. Reinicia el agente. Ejecuta 'rapid setup finish' en los demás proyectos configurados.",
    "CodeGraph {version} is already installed; npm install is skipped.":
        "CodeGraph {version} ya está instalado; se omite npm install.",
    "Commit {short_hash} ({subject}) created on rapid/{run_id} and merged into {value}.":
        "Commit {short_hash} ({subject}) creado en rapid/{run_id} y mergeado en {value}.",
    "Compare the alternatives with a bounded experiment":
        "Comparar las alternativas con un experimento acotado",
    "Complete the documentation with /rapid-init or rapid setup next":
        "Completa la documentación con /rapid-init o rapid setup next",
    "Configuring MCP...":
        "Configurando MCP...",
    "Connect the repository and publish.":
        "Conectar el repositorio y publicar.",
    "Connect the repository and publish: no servers or containers.":
        "Conectar el repositorio y publicar: sin servidores ni contenedores.",
    "Connect the repository; it detects the language or uses the Dockerfile.":
        "Conectar el repositorio; detecta el lenguaje o usa el Dockerfile.",
    "Containment error while installing a local skill: {exc}":
        "Containment error al instalar skill local: {exc}",
    "Content-focused site in Astro with TypeScript: zero JavaScript by default and islands of interactivity.":
        "Sitio orientado a contenido en Astro con TypeScript: cero JavaScript por defecto e islas de interactividad.",
    "Cost: {value}":
        "Coste: {value}",
    "Could not copy {label}: {exc}":
        "No se pudo copiar {label}: {exc}",
    "Could not read '{local_path}': {exc}":
        "No se pudo leer '{local_path}': {exc}",
    "Could not read the architecture rule: {exc}":
        "No se pudo leer la regla de arquitectura: {exc}",
    "Could not read the security baseline: {exc}":
        "No se pudo leer la base de seguridad: {exc}",
    "Could not read the spec of run {run_id}: {exc}":
        "No se pudo leer la spec del run {run_id}: {exc}",
    "Could not read the topology '{topology}': {exc}":
        "No se pudo leer la topología '{topology}': {exc}",
    "Create a pipeline in Jenkins with Script Path {target}.":
        "Crea en Jenkins un pipeline con Script Path {target}.",
    "Creates firebase.json, the rules and the functions folder, and configures the emulators. Requires the Firebase CLI installed.":
        "Crea firebase.json, las reglas y la carpeta de funciones, y configura los emuladores. Requiere la CLI de Firebase instalada.",
    "Creates supabase/ (config.toml, migrations, functions and tests). Requires the Supabase CLI installed.":
        "Crea supabase/ (config.toml, migraciones, funciones y pruebas). Requiere la CLI de Supabase instalada.",
    "Current state of the code":
        "Estado actual del código",
    "Current unvalidated input":
        "Entrada actual sin validar",
    "Current wrong result":
        "Resultado erróneo actual",
    "Dart with static types and sound null safety, required since Dart 3":
        "Dart con tipos estáticos y null safety sólida, obligatoria desde Dart 3",
    "Data access: {name} is the only option of '{id}' for {engine}; it is set.":
        "Acceso a datos: {name} es la única opción de '{id}' para {engine}; queda fijada.",
    "Data impact: ":
        "Impacto en datos: ",
    "Data model":
        "Modelo de datos",
    "Decisions not verified online (they rest only on the catalog; record them with 'rapid setup research')":
        "Decisiones sin verificar en línea (se apoyan solo en el catálogo; regístralas con 'rapid setup research')",
    "Define comparison criteria":
        "Definir criterios de comparación",
    "Deployment":
        "Despliegue",
    "Deployment artifacts generated with rapid deploy scaffold and adapted to the project":
        "Artefactos de despliegue generados con rapid deploy scaffold y adaptados al proyecto",
    "Deployment of <project> on <platform>":
        "Despliegue de <proyecto> en <plataforma>",
    "Deployment plan:":
        "Plan de despliegue:",
    "Deployment to production":
        "Despliegue en producción",
    "Describe the exposed surface, the attack vector or the robustness failure.":
        "Describe la superficie expuesta, el vector de ataque o el fallo de robustez.",
    "Describe the observed symptom, the expected behaviour and how to reproduce it.":
        "Describe el síntoma observado, el comportamiento esperado y cómo reproducirlo.",
    "Describe the technical debt or the coupling to remove.":
        "Describe la deuda técnica o el acoplamiento que se quiere eliminar.",
    "Describe the technical uncertainty and the alternatives to compare.":
        "Describe la incertidumbre técnica y las alternativas a comparar.",
    "Descriptive title of the bug to fix":
        "Título descriptivo del bug a corregir",
    "Descriptive title of the feature":
        "Título descriptivo de la funcionalidad",
    "Descriptive title of the hardening":
        "Título descriptivo del endurecimiento",
    "Descriptive title of the refactor":
        "Título descriptivo del refactor",
    "Detected in the repository: {found}":
        "Detectado en el repositorio: {found}",
    "Developer":
        "Desarrollador",
    "Developer who maintains the code":
        "Desarrollador que mantiene el código",
    "Do not use --force before the merge: it deletes the run's unintegrated work.":
        "No uses --force antes del merge: borra el trabajo sin integrar del run.",
    "Do you approve {gate_id}? [y/N] ":
        "¿Apruebas {gate_id}? [s/N] ",
    "Dockerfile: USER and HEALTHCHECK":
        "Dockerfile: USER y HEALTHCHECK",
    "Document model: there are no schema migrations; how is the shape of each document validated when it is written (the engine's schema validation, the provider's rules or validation on the server), and how are documents with an older shape handled?":
        "Modelo de documentos: no hay migraciones de esquema; ¿cómo se valida la forma de cada documento al escribirlo (validación de esquema del motor, reglas del proveedor o validación en el servidor) y cómo se tratan los documentos con una forma anterior?",
    "Document model: which collections are there, what shape does each document have (fields, types, nested data or references), and which queries drive that model?":
        "Modelo de documentos: ¿qué colecciones hay, qué forma tiene cada documento (campos, tipos, datos anidados o referencias) y qué consultas dictan ese modelo?",
    "Document model: which indexes does each query need, and where are they declared in the repository?":
        "Modelo de documentos: ¿qué índices necesita cada consulta y dónde se declaran en el repositorio?",
    "Document the conclusion":
        "Documentar la conclusión",
    "Documentation site built with Docusaurus.":
        "Sitio de documentación construido con Docusaurus.",
    "Does it need real time (chat, collaboration, live notifications)?":
        "¿Necesita tiempo real (chat, colaboración, notificaciones en vivo)?",
    "EAS Build builds iOS and Android in the cloud from macOS, Linux or Windows; building iOS locally needs macOS with Xcode":
        "EAS Build compila iOS y Android en la nube desde macOS, Linux o Windows; compilar iOS en local necesita macOS con Xcode",
    "EAS Update publishes JavaScript and asset changes without going through the store; a native change needs a new build":
        "EAS Update publica cambios de JavaScript y recursos sin pasar por la tienda; un cambio nativo necesita una compilación nueva",
    "ECS Fargate with Terraform: network, load balancer, registry and roles. More work up front.":
        "ECS Fargate con Terraform: red, balanceador, registro y roles. Más trabajo inicial.",
    "Edge Functions in TypeScript on Deno (`supabase functions new`, `supabase functions serve`); privileged work goes there, not in the client":
        "Edge Functions en TypeScript sobre Deno (`supabase functions new`, `supabase functions serve`); lo privilegiado va ahí, no en el cliente",
    "Edge case to consider":
        "Caso borde a considerar",
    "Edge cases: ":
        "Casos borde: ",
    "Empty, huge, null-byte or malformed inputs":
        "Entradas vacías, enormes, con bytes nulos o con formato inválido",
    "Emulator Suite: `firebase emulators:start` and `firebase emulators:exec`; the emulators are not for production":
        "Emulator Suite: `firebase emulators:start` y `firebase emulators:exec`; los emuladores no son para producción",
    "End user":
        "Usuario final",
    "Enterprise systems in Java with Spring Boot and Spring Modulith.":
        "Sistemas empresariales en Java con Spring Boot y Spring Modulith.",
    "Enterprise systems in Kotlin with Spring Boot and Spring Modulith.":
        "Sistemas empresariales en Kotlin con Spring Boot y Spring Modulith.",
    "Environments: {environments}":
        "Entornos: {environments}",
    "Every draft is confirmed; there is nothing else to review":
        "Todos los borradores quedaron confirmados; no hay nada más que revisar",
    "Evidence '{id}' ({value}) recorded for run '{run_id}'.":
        "Evidence '{id}' ({value}) registrada para run '{run_id}'.",
    "Execution is blocked. Check the reason or the blocked task and resolve the impediment.":
        "La ejecución está bloqueada. Revisa la razón o tarea bloqueada y resuelve el impedimento.",
    "Execution is blocked. Check the reason or the blocked task and resolve the impediment. If the isolated workspace is missing, run rapid start --resume --worktree.":
        "La ejecución está bloqueada. Revisa la razón o tarea bloqueada y resuelve el impedimento. Si falta el workspace aislado, ejecuta rapid start --resume --worktree.",
    "Execution policy initialized in: {written_path}":
        "Execution policy inicializada en: {written_path}",
    "Existing tests as a safety net":
        "Tests existentes como red de seguridad",
    "Expected correct result":
        "Resultado correcto esperado",
    "Exploration {id} ({outcome}): {hypothesis}":
        "Exploración {id} ({outcome}): {hypothesis}",
    "Explore the hypothesis of {id}: {hypothesis}":
        "Explora la hipótesis de {id}: {hypothesis}",
    "Expo SDK and community modules; your own native code goes in an Expo module (Swift and Kotlin) and a development build":
        "módulos del SDK de Expo y de la comunidad; el código nativo propio va en un módulo de Expo (Swift y Kotlin) y una compilación de desarrollo",
    "FAIL (expected)":
        "FAIL (esperado)",
    "Fastfile: beta and release lanes per platform":
        "Fastfile: lanes beta y release por plataforma",
    "Faulty function, method or class (or use \"line\": <number>)":
        "Función, método o clase defectuosa (o usa \"line\": <número>)",
    "Fill in the <<…>> outside the comments and run `rapid check --gate gate.deploy-verification -- rapid deploy verify`.":
        "Rellena los <<…>> fuera de los comentarios y ejecuta `rapid check --gate gate.deploy-verification -- rapid deploy verify`.",
    "Final implementation of the chosen alternative":
        "Implementación definitiva de la alternativa elegida",
    "Firebase Authentication; the security rules authorize with request.auth and App Check verifies that the client is your app":
        "Firebase Authentication; las reglas de seguridad autorizan con request.auth y App Check verifica que el cliente sea tu app",
    "Firebase: Google's Firestore (documents), Authentication, Storage and Cloud Functions; security lives in the security rules and App Check.":
        "Firebase: Firestore (documentos), Authentication, Storage y Cloud Functions de Google; la seguridad vive en las reglas de seguridad y App Check.",
    "Firestore syncs changes in real time to the subscribed clients":
        "Firestore sincroniza cambios en tiempo real hacia los clientes suscritos",
    "Firestore with real-time listeners; Cloud Functions are stateless functions":
        "Firestore con escuchas en tiempo real; Cloud Functions son funciones sin estado",
    "Fix at the cause ({file}):":
        "Corrección en la causa ({file}):",
    "Fix the root cause declared in root_cause":
        "Corregir la causa raíz declarada en root_cause",
    "Fix the violations and run `rapid finish` again.":
        "Corrige las violaciones y vuelve a ejecutar `rapid finish`.",
    "Free plan builds wait in a low-priority queue":
        "Los builds del plan Free esperan en una cola de baja prioridad",
    "Free tiers read from the official pages on the `checked` date. They change without notice: Rapid OS never promises that something is free, it shows the limits and the source so the person can confirm them. A provider that could not be verified does not appear here.":
        "Capas gratuitas leídas de las páginas oficiales en la fecha de `checked`. Cambian sin aviso: Rapid OS nunca promete que algo sea gratis, muestra los límites y la fuente para que la persona los confirme. Un proveedor que no se pudo verificar no aparece aquí.",
    "From the code: {fact} ({source})":
        "Del código: {fact} ({source})",
    "Full suite after the fix; each new test names the criterion it covers (AC1, AC2...)":
        "Suite completa tras la corrección; cada test nuevo nombra el criterio que cubre (AC1, AC2...)",
    "Full suite in the isolated workspace":
        "Suite completa en el workspace aislado",
    "Full-stack application in Nuxt (Vue) with TypeScript: universal rendering and server routes with Nitro.":
        "Aplicación full-stack en Nuxt (Vue) con TypeScript: renderizado universal y rutas de servidor con Nitro.",
    "Full-stack application in SvelteKit with TypeScript: server rendering and +server endpoints.":
        "Aplicación full-stack en SvelteKit con TypeScript: renderizado en servidor y endpoints +server.",
    "Full-stack web application in Next.js with TypeScript: interface and Route Handlers in the same project.":
        "Aplicación web full-stack en Next.js con TypeScript: interfaz y Route Handlers en el mismo proyecto.",
    "Functional changes unrelated to the hardening":
        "Cambios funcionales no relacionados con el endurecimiento",
    "GET /health returns 200 after each deployment":
        "GET /health devuelve 200 tras cada despliegue",
    "Gate '{gate_id}' approved again on the current code.\n{value}":
        "Gate '{gate_id}' aprobado de nuevo sobre el código actual.\n{value}",
    "Gate '{gate_id}' approved and acknowledged.":
        "Gate '{gate_id}' aprobado y reconocido.",
    "Gate '{gate_id}' rejected (changes_requested). Run 'rapid abort' and start a new run.":
        "Gate '{gate_id}' rechazado (changes_requested). Ejecuta 'rapid abort' e inicia un run nuevo.",
    "Gate:    {gate_id}\nReason:  «{value}»\nConsequence: {gate_id} is waived; the run's verdict will be pass_with_waivers at best.\nDo you waive {gate_id} with the reason «{value}»? [y/N] ":
        "Gate:    {gate_id}\nMotivo:  «{value}»\nConsecuencia: {gate_id} queda dispensado (waived); el veredicto del run será como mucho pass_with_waivers.\n¿Dispensas {gate_id} con el motivo «{value}»? [s/N] ",
    "Gate:    {gate_id}\nReason:  «{value}»\nConsequence: {gate_id} stays in FAIL for this run; then comes `rapid abort` and a new run that addresses the reason.\nDo you reject {gate_id} with the reason «{value}»? [y/N] ":
        "Gate:    {gate_id}\nMotivo:  «{value}»\nConsecuencia: {gate_id} queda en FAIL para este run; después toca `rapid abort` y un run nuevo que atienda el motivo.\n¿Rechazas {gate_id} con el motivo «{value}»? [s/N] ",
    "Generated: .agent/rules/constitution.md":
        "Generado: .agent/rules/constitution.md",
    "Generated: .cursorrules":
        "Generado: .cursorrules",
    "Generated: AGENTS.md":
        "Generado: AGENTS.md",
    "Generated: CLAUDE.md":
        "Generado: CLAUDE.md",
    "Generated: INSTRUCTIONS.md":
        "Generado: INSTRUCTIONS.md",
    "Git repository created on the branch {branch} (Rapid OS observes the changes with git)":
        "Repositorio git creado en la rama {branch} (Rapid OS observa los cambios con git)",
    "GitLab.com asks for a card to use the shared runners":
        "GitLab.com pide una tarjeta para usar los runners compartidos",
    "Give the name (e.g. vercel-labs/agent-skills).":
        "Especifica el nombre (ej. vercel-labs/agent-skills).",
    "Give the name of the local template.":
        "Especifica el nombre del template local.",
    "Google Play developer account: 25 USD, a one-time payment":
        "Cuenta de desarrollador de Google Play: 25 USD, un único pago",
    "Gradle with JDK 17 or later; it builds on Windows, macOS, Linux and ChromeOS with Android Studio or with the command line alone":
        "Gradle con JDK 17 o posterior; compila en Windows, macOS, Linux y ChromeOS con Android Studio o solo con la línea de comandos",
    "Gradle: no signing passwords":
        "Gradle: sin contraseñas de firma",
    "Graduate the prototype? [y/N]: ":
        "¿Graduar el prototipo? [s/N]: ",
    "HOLLOW: passes without the implementation too":
        "HUECO: pasa también sin la implementación",
    "HTTP services in Go with the standard library: a self-contained binary and concurrency with goroutines.":
        "Servicios HTTP en Go con la biblioteca estándar: binario autocontenido y concurrencia con goroutines.",
    "HTTP services in Rust with Axum and Tokio: no garbage collector and strong static typing.":
        "Servicios HTTP en Rust con Axum y Tokio: sin recolector de basura y con tipado estático fuerte.",
    "Hardening findings:":
        "Hallazgos de hardening:",
    "Harness profile '{id}' written to: {path}":
        "Harness profile '{id}' escrito en: {path}",
    "High: Firestore and Firebase Auth are specific to Google.":
        "Alto: Firestore y Firebase Auth son propios de Google.",
    "High: the Workers runtime, D1, KV and R2 are specific to Cloudflare.":
        "Alto: runtime de Workers, D1, KV y R2 son propios de Cloudflare.",
    "How do they relate to each other?":
        "¿Cómo se relacionan entre sí?",
    "How is a deployment verified, and how is it rolled back if it fails?":
        "¿Cómo se verifica un despliegue y cómo se revierte si falla?",
    "How is each environment configured, and where do the secrets live (never in the repository)?":
        "¿Cómo se configura cada entorno y dónde viven los secretos (nunca en el repositorio)?",
    "How is the local database started? The chosen engine and version, how to start it, the connection variable and the test data (and, in a relational database, the migrations command)":
        "¿Cómo se levanta la base de datos local? Motor y versión elegidos, cómo levantarla, la variable de conexión y los datos de prueba (y, en una base relacional, el comando de migraciones)",
    "How it is deployed today (not at all, by hand, another platform) and what is missing for a clean deployment.":
        "Cómo se despliega hoy (nada, a mano, otra plataforma) y qué falta para un despliegue limpio.",
    "How will you know the product works (a metric or a signal)?":
        "¿Cómo sabrás que el producto funciona (métrica o señal)?",
    "Human review gates pending. Hand over naming the root cause (root_cause), the diff lines that fix it and, separately, the additional defenses; wait for the reviewer's approval.":
        "Compuertas de revisión humana pendientes. Entrega nombrando la causa raíz (root_cause), las líneas del diff que la corrigen y, aparte, las defensas adicionales; espera la aprobación del revisor.",
    "Human review gates pending. Hand over with the deployment plan (action.deploy): profile, platform, IaC, CI/CD, environments, secrets, rollback, post-deploy check and the facts from the code. List each SKIPPED check of rapid deploy verify (the tool that was missing) and what the person must review because of it. Give the commands of action.deploy.person_commands (terraform plan with their credentials) and who deploys after the merge. Rapid OS does not run terraform apply or the deployment. In a store plan, person_commands are `eas credentials` and `eas build --profile preview`, or `bundle exec fastlane <platform> beta`: the person runs them; Rapid OS never builds, signs or publishes the app.":
        "Compuertas de revisión humana pendientes. Entrega con el plan de despliegue (action.deploy): perfil, plataforma, IaC, CI/CD, entornos, secretos, reversión, comprobación tras desplegar y los hechos del código. Lista cada comprobación SKIPPED de rapid deploy verify (la herramienta que faltaba) y qué debe revisar la persona por eso. Da los comandos de action.deploy.person_commands (terraform plan con sus credenciales) y quién despliega después del merge. Rapid OS no ejecuta terraform apply ni el despliegue. En un plan de tiendas, person_commands son `eas credentials` y `eas build --profile preview`, o `bundle exec fastlane <plataforma> beta`: los ejecuta la persona; Rapid OS nunca construye, firma ni publica la app.",
    "Human review gates pending. Wait for the reviewer's approval.":
        "Compuertas de revisión humana pendientes. Espera la aprobación del revisor.",
    "Human review gates pending. Wait for the reviewer's approval. Include the findings table with id, CWE, CVSS v4.0 vector, severity and standard_ref.":
        "Compuertas de revisión humana pendientes. Espera la aprobación del revisor. Incluye la tabla de findings con id, CWE, vector CVSS v4.0, severidad y standard_ref.",
    "Hyperdrive supports MariaDB, but no data access option of this catalog cites it from Workers: use mysql or postgresql.":
        "Hyperdrive admite MariaDB, pero ninguna opción de acceso a datos de este catálogo la cita desde Workers: usa mysql o postgresql.",
    "I could not check {shown} in {brief_file} ({exc}); check it by hand":
        "No pude marcar {shown} en {brief_file} ({exc}); márcala a mano",
    "If .rapid-os/ is already in commits: in the copy where 'rapid evidence verify' passes (the bytes Rapid OS wrote), add the rule '{LINE_ENDINGS_RULE}', run 'git add --renormalize .rapid-os/' and commit. In a clone that already fails do not renormalize (it would store the converted bytes): bring .rapid-os/ from the good copy.":
        "Si .rapid-os/ ya está en commits: en la copia donde 'rapid evidence verify' pasa (los bytes que escribió Rapid OS), añade la regla '{LINE_ENDINGS_RULE}', ejecuta 'git add --renormalize .rapid-os/' y haz commit. En un clon que ya falla no renormalices (guardaría los bytes convertidos): trae .rapid-os/ de la copia buena.",
    "If the person delegates the decision (\"you decide\"), choose with the catalog's reasons, tell them which one you chose and why, and record the decision as taken by the agent with `--decided-by agent` (it is added to the command). A decision of the person goes without that flag. Never mark as decided by the person one they did not take.":
        "Si la persona delega la decisión («decide tú»), elige tú con las razones del catálogo, dile cuál elegiste y por qué, y registra la decisión como tomada por el agente con `--decided-by agent` (se añade al comando). Una decisión de la persona va sin esa bandera. Nunca marques como decidida por la persona una que ella no tomó.",
    "If the person delegates the decision (\"you decide\"), choose with those reasons, tell them which one you chose and why, and record it with `--decided-by agent`.":
        "Si la persona delega la decisión («decide tú»), elige tú con esas razones, dile cuál elegiste y por qué, y regístrala con `--decided-by agent`.",
    "If the person reviews the log and accepts the reproduction without checking, they decide it in their terminal: rapid task done {target_task_id} --accept-reproduction --reason \"<reason>\"":
        "Si la persona revisa el log y acepta la reproducción sin comprobar, la decide ella en su terminal: rapid task done {target_task_id} --accept-reproduction --reason \"<motivo>\"",
    "If the run works in an isolated worktree (action.workspace_path), that worktree has no index: `.codegraph/` is not versioned and it is normal for it to be missing; do not ask the person to index it. To understand the starting code pass codegraph_explore the projectPath of the main checkout, and read in the worktree the files you change: the index does not see your changes.":
        "Si el run trabaja en un worktree aislado (action.workspace_path), ese worktree no tiene índice: `.codegraph/` no se versiona y es normal que falte; no le pidas a la persona indexarlo. Para entender el código de partida pasa a codegraph_explore el projectPath del checkout principal, y lee en el worktree los archivos que cambias: el índice no ve tus cambios.",
    "Image description: ":
        "Descripción imagen: ",
    "Implement only the given task without changing the observable behaviour. Run the tests with rapid check; the passed tests can never go down against the baseline. If you made a real design choice (a structure, a pattern, a library, a trade-off), record it before closing the task: rapid note decision \"<choice>; discarded: <alternative>, because <reason>\". If there was no choice, record nothing.":
        "Implementa solo la tarea indicada sin cambiar el comportamiento observable. Corre los tests con rapid check; los tests pasados nunca pueden bajar respecto a la baseline. Si tomaste una decisión de diseño real (una estructura, un patrón, una librería, una renuncia), regístrala antes de cerrar la tarea: rapid note decision \"<elección>; descartado: <alternativa>, porque <motivo>\". Si no hubo elección, no registres nada.",
    "Implement only the given task, editing the files in the run's isolated workspace. Run the tests with rapid check. If you made a real design choice (a structure, a pattern, a library, a trade-off), record it before closing the task: rapid note decision \"<choice>; discarded: <alternative>, because <reason>\". If there was no choice, record nothing.":
        "Implementa solo la tarea indicada, editando los archivos en el workspace aislado del run. Corre los tests con rapid check. Si tomaste una decisión de diseño real (una estructura, un patrón, una librería, una renuncia), regístrala antes de cerrar la tarea: rapid note decision \"<elección>; descartado: <alternativa>, porque <motivo>\". Si no hubo elección, no registres nada.",
    "Implement only the given task, in the run's workspace. Generate: run `rapid deploy scaffold` (it writes infra/terraform, the pipeline, the Dockerfile or wrangler.toml depending on the plan; a file that already existed is left as <file>.new: merge it into the original and delete the .new). Adapt: fill in each <<MARKER>> outside the comments with the data from the code (code_facts) and from the person; never write a secret into a file: the values go to the secret manager of the platform or the CI. Document: update docs/DEPLOYMENT.md with the target, the configuration and the secrets, the managed services and the verification and rollback. Verify: `rapid check --gate gate.deploy-verification -- rapid deploy verify`. Each task is closed with action.after, as in the other modes: the project's tests keep passing.":
        "Implementa solo la tarea indicada, en el workspace del run. Generar: ejecuta `rapid deploy scaffold` (escribe infra/terraform, el pipeline, el Dockerfile o wrangler.toml según el plan; un archivo que ya existía queda como <archivo>.new: intégralo en el original y borra el .new). Adaptar: rellena cada <<MARCADOR>> fuera de los comentarios con los datos del código (code_facts) y de la persona; nunca escribas un secreto en un archivo: los valores van al gestor de secretos de la plataforma o del CI. Documentar: actualiza docs/DEPLOYMENT.md con el destino, la configuración y los secretos, los servicios gestionados y la verificación y reversión. Verificar: `rapid check --gate gate.deploy-verification -- rapid deploy verify`. Cada tarea se cierra con action.after, como en los demás modos: los tests del proyecto siguen pasando.",
    "Implement only the given task. Locate the cause: confirm root_cause by reading the code and its history; do not write tests or change code yet. Reproduce: write a test that runs the root_cause code (if the cause is in an adapter, in infrastructure or in the database, an integration test with the services up, not one with doubles of the faulty component) and record it with rapid check --expect fail. Fix: change the root_cause code; when the task is closed Rapid OS checks that the reproduction test fails on the baseline tree and passes on the current one (reproduction_holds). Run the tests with rapid check. If you made a real design choice (a structure, a pattern, a library, a trade-off), record it before closing the task: rapid note decision \"<choice>; discarded: <alternative>, because <reason>\". If there was no choice, record nothing.":
        "Implementa solo la tarea indicada. Localizar la causa: confirma root_cause leyendo el código y su historia; no escribas tests ni cambies código todavía. Reproducir: escribe un test que ejecute el código de root_cause (si la causa está en un adaptador, en infraestructura o en la base de datos, un test de integración con los servicios levantados, no uno con dobles del componente defectuoso) y regístralo con rapid check --expect fail. Corregir: cambia el código de root_cause; al cerrar la tarea Rapid OS comprueba que el test de reproducción falla en el árbol del baseline y pasa en el actual (reproduction_holds). Corre los tests con rapid check. Si tomaste una decisión de diseño real (una estructura, un patrón, una librería, una renuncia), regístrala antes de cerrar la tarea: rapid note decision \"<elección>; descartado: <alternativa>, porque <motivo>\". Si no hubo elección, no registres nada.",
    "Implement only the given task. Run the tests with rapid check. Each test names the criterion it covers (AC1, AC2...) and fails without the implementation, and the tests that already existed do not lose assertions or get skipped: Rapid OS checks it when gate.tests passes (RAPID1467). If you made a real design choice (a structure, a pattern, a library, a trade-off), record it before closing the task: rapid note decision \"<choice>; discarded: <alternative>, because <reason>\". If there was no choice, record nothing.":
        "Implementa solo la tarea indicada. Corre los tests con rapid check. Cada test nombra el criterio que cubre (AC1, AC2...) y falla sin la implementación, y los tests que ya existían no pierden aserciones ni se saltan: Rapid OS lo comprueba al pasar gate.tests (RAPID1467). Si tomaste una decisión de diseño real (una estructura, un patrón, una librería, una renuncia), regístrala antes de cerrar la tarea: rapid note decision \"<elección>; descartado: <alternativa>, porque <motivo>\". Si no hubo elección, no registres nada.",
    "Implement only the given task. Tests are not required: attach the findings with rapid attach <path> --label TEXT.":
        "Implementa solo la tarea indicada. Los tests no son obligatorios: adjunta los hallazgos con rapid attach <ruta> --label TEXT.",
    "Implement the feature described in **SPECS.md** step by step.\n":
        "Implementa la funcionalidad descrita en **SPECS.md** paso a paso.\n",
    "Implementation tasks: ":
        "Tareas de implementación: ",
    "In a prototype the test command is optional: propose the stack's, and if the person does not want tests yet, set it to none.":
        "En un prototipo el comando de test es opcional: propón el del stack, y si la persona no quiere tests todavía, fíjalo como none.",
    "In memory only: the data is lost on every restart":
        "Solo en memoria: los datos se pierden en cada reinicio",
    "In-scope item 1":
        "Elemento en alcance 1",
    "In-scope item 2":
        "Elemento en alcance 2",
    "Include {target} from .gitlab-ci.yml (include: local) and add its stages {stages}.":
        "Incluye {target} desde .gitlab-ci.yml (include: local) y añade sus stages {stages}.",
    "Inconclusive results":
        "Resultados no concluyentes",
    "Initializing Rapid OS...":
        "Inicializando Rapid OS...",
    "Initiative name: ":
        "Nombre iniciativa: ",
    "Input or scenario that triggers the bug":
        "Entrada o escenario que dispara el bug",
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
    "Invalid inputs are rejected":
        "Las entradas inválidas se rechazan",
    "Invalid inputs are rejected with an explicit error":
        "Las entradas inválidas se rechazan con un error explícito",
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
    "It expires 30 days after creation (14 days of grace before deletion)":
        "Caduca a los 30 días de crearla (14 días de gracia antes de borrarla)",
    "It is SQLite, not PostgreSQL or MySQL: the code and the migrations have to be written for D1":
        "Es SQLite, no PostgreSQL ni MySQL: el código y las migraciones tienen que ser para D1",
    "It is not RabbitMQ or Kafka: at-least-once delivery, in batches; a delivered message costs about 3 operations":
        "No es RabbitMQ ni Kafka: entrega al menos una vez, en lotes; un mensaje entregado cuesta unas 3 operaciones",
    "It is not part of the test command (gate.tests passes without Docker or Java): it runs in the CI job and the person runs it with the provider up.":
        "No va en el comando de test (gate.tests pasa sin Docker ni Java): corre en el job de CI y la persona lo ejecuta con el proveedor levantado.",
    "It never builds, signs or publishes the app to the stores: the pipeline or the person does.":
        "Nunca construye, firma ni publica la app en las tiendas: lo hacen el pipeline o la persona.",
    "It sleeps after 15 minutes without traffic and takes about a minute to wake up":
        "Se duerme tras 15 minutos sin tráfico y tarda alrededor de un minuto en despertar",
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
    "Low for compute (containers on Cloud Run), medium for managed data.":
        "Bajo en cómputo (contenedores en Cloud Run), medio en datos gestionados.",
    "Low: an open source tool that runs in your CI.":
        "Bajo: herramienta de código abierto que corre en tu CI.",
    "Low: compose and containers on your server.":
        "Bajo: compose y contenedores en tu servidor.",
    "Low: standard containers and Postgres.":
        "Bajo: contenedores y Postgres estándar.",
    "Low: standard containers.":
        "Bajo: contenedores estándar.",
    "MCP configuration ({ide}, {value}): {written_path}":
        "Configuracion MCP ({ide}, {value}): {written_path}",
    "MCP configuration cancelled.":
        "Configuracion MCP cancelada.",
    "MVPs and small teams that want auth, database, storage and realtime without writing a backend":
        "MVPs y equipos pequeños que quieren auth, base de datos, almacenamiento y realtime sin escribir un backend",
    "Main flow: ":
        "Flujo principal: ",
    "Manual approval":
        "Aprobación manual",
    "Medium: Netlify Functions and their configuration.":
        "Medio: Netlify Functions y su configuración.",
    "Medium: functions and middleware specific to the platform.":
        "Medio: funciones y middleware propios de la plataforma.",
    "Medium: standard containers on AWS services.":
        "Medio: contenedores estándar sobre servicios de AWS.",
    "Medium: standard containers on Azure services.":
        "Medio: contenedores estándar sobre servicios de Azure.",
    "Medium: the builds (and the credentials, if EAS manages them) live in EAS; the app is still an Expo project.":
        "Medio: los builds (y las credenciales, si las gestiona EAS) viven en EAS; la app sigue siendo un proyecto Expo.",
    "Merge into the main branch":
        "Merge a la rama principal",
    "Mobile app for iOS and Android with Flutter, in Dart.":
        "App móvil para iOS y Android con Flutter, en Dart.",
    "Mobile app for iOS and Android with React Native and Expo, in TypeScript.":
        "App móvil para iOS y Android con React Native y Expo, en TypeScript.",
    "Mobile app, to the stores:":
        "App móvil, a las tiendas:",
    "Mode [1]: ":
        "Modo [1]: ",
    "Models each collection with a schema.":
        "Modela cada colección con un esquema.",
    "MongoDB schema validation: `$jsonSchema` rules on each collection, declared in the repository.":
        "Validación de esquema de MongoDB: reglas `$jsonSchema` en cada colección, declaradas en el repositorio.",
    "Mongoose schemas: the validators are declared on each `SchemaType` and run in the application.":
        "Esquemas de Mongoose: los validadores se declaran en cada `SchemaType` y corren en la aplicación.",
    "Moving to pay-as-you-go requires registering a card":
        "Para pasar a pago por uso hay que registrar una tarjeta",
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
    "New project (no code or tests): Rapid OS added the task T001, «{SCAFFOLD_TASK_TEXT}», and the run has no baseline.":
        "Proyecto nuevo (sin código ni tests): Rapid OS añadió la tarea T001, «{SCAFFOLD_TASK_TEXT}», y el run no tiene baseline.",
    "New violations of the layered architecture: {violations}. Fix them or note them as `decision` or `debt`.":
        "Violaciones nuevas de la arquitectura por capas: {violations}. Corrígelas o anótalas como `decision` o `debt`.",
    "Next step: a `rapid start refactor` run (or /rapid-refactor) with the spec \"move to a modular monolith\"; its gate.architecture checks the new rule.":
        "Siguiente paso: un run `rapid start refactor` (o /rapid-refactor) con la spec «migrar a monolito modular»; su gate.architecture comprueba la regla nueva.",
    "Next: `rapid finish --merge` (it commits on rapid/{active_run_id} and merges after your [y/N]). After finish the run can no longer be canceled.":
        "Siguiente: `rapid finish --merge` (hace el commit en rapid/{active_run_id} y el merge tras tu [s/N]). Tras finish el run ya no se puede cancelar.",
    "Next: `rapid finish` (or /rapid-next in your agent). After finish the run can no longer be canceled.":
        "Siguiente: `rapid finish` (o /rapid-next en tu agente). Tras finish el run ya no se puede cancelar.",
    "No EF Core model layer: the shape is set by the code and the collection's validation.":
        "Sin capa de modelos de EF Core: la forma la fija el código y la validación de la colección.",
    "No Rapid OS initialization was found for MCP.":
        "No se detecto inicializacion Rapid OS para MCP.",
    "No Rapid OS project was found. Run 'rapid init' first.":
        "No se detectó un proyecto Rapid OS. Ejecuta 'rapid init' primero.",
    "No active run. Start one with `rapid start deploy \"<goal>\"`.":
        "No hay un run activo. Empieza uno con `rapid start deploy \"<objetivo>\"`.",
    "No automatic backups":
        "Sin copias de seguridad automáticas",
    "No backups":
        "Sin copias de seguridad",
    "No baseline: new project":
        "Sin baseline: proyecto nuevo",
    "No change: the test command was not accepted.":
        "Sin cambios: no se aceptó el comando de tests.",
    "No change: the tests were not accepted.":
        "Sin cambios: los tests no se aceptaron.",
    "No change: {gate_id} stays as it was.":
        "Sin cambios: {gate_id} sigue como estaba.",
    "No change: {gate_id} {state_word} (only «y» approves). If you meant to reject it: rapid approve {gate_id} --reject --reason \"<reason>\"":
        "Sin cambios: {gate_id} {state_word} (solo «s» aprueba). Si querías rechazarlo: rapid approve {gate_id} --reject --reason \"<motivo>\"",
    "No change: {task_id} is still in progress.":
        "Sin cambios: {task_id} sigue en curso.",
    "No file changes were observed: git does not trust this folder (dubious ownership)":
        "No se observaron cambios de archivos: git no confía en esta carpeta (dubious ownership)",
    "No file changes were observed: git works but the run changed no project file (outside .rapid-os/ and tool artifacts)":
        "No se observaron cambios de archivos: git funciona pero el run no cambió ningún archivo del proyecto (fuera de .rapid-os/ y de artefactos de herramientas)",
    "No file changes were observed: the folder is not a git repository":
        "No se observaron cambios de archivos: la carpeta no es un repositorio git",
    "No isolation: the repository has no commits yet":
        "Sin aislamiento: el repositorio aún no tiene commits",
    "No isolation: the repository has no commits yet; the work happens in the current workspace and the human gates still stand.":
        "Sin aislamiento: el repositorio aún no tiene commits; se trabaja en el espacio actual y las puertas humanas siguen en pie.",
    "No model layer: the shape of each document is set by the code and the collection's validation.":
        "Sin capa de modelos: la forma de cada documento la fija el código y la validación de la colección.",
    "No modules in {roots}/ yet: nothing to check.":
        "Sin módulos todavía en {roots}/: nada que verificar.",
    "No new commit was created; {short_hash} ({subject}) was merged from rapid/{run_id} into {value}.":
        "No se creó un commit nuevo; se mergeó {short_hash} ({subject}) desde rapid/{run_id} en {value}.",
    "No new violations: {checked} file(s) in {modules_count} module(s).":
        "Sin violaciones nuevas: {checked} archivo(s) en {modules_count} módulo(s).",
    "No secret in the repository":
        "Ningún secreto en el repositorio",
    "No stack templates were found in {stacks_path}":
        "No se encontraron templates de stack en {stacks_path}",
    "No standards to regenerate: the stack or the archetype is missing (rapid setup).":
        "Sin estándares que regenerar: faltan el stack o el arquetipo (rapid setup).",
    "No test_command configured (RAPID1301). {fix}.":
        "No hay test_command configurado (RAPID1301). {fix}.",
    "No: EAS also builds the iOS app on its servers.":
        "No: EAS construye también la app de iOS en sus servidores.",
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
    "One database per workspace, 1 GB":
        "Una base por workspace, 1 GB",
    "One instance per workspace":
        "Una instancia por workspace",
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
    "Out-of-scope item":
        "Elemento fuera de alcance",
    "PHP with type declarations; Pint and PHPStan help keep the code consistent":
        "PHP con declaraciones de tipos; Pint y PHPStan ayudan a mantener el código consistente",
    "Pages Functions use up the Workers Free limits":
        "Las Pages Functions consumen los límites de Workers Free",
    "Path, relative to the project root, of the file where the defect is":
        "Ruta, relativa a la raíz del proyecto, del archivo donde está el defecto",
    "Person who deploys":
        "Persona que despliega",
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
    "Potential attacker":
        "Atacante potencial",
    "Problem to solve: ":
        "Problema a resolver: ",
    "Product brief":
        "Brief del producto",
    "Production only with manual approval":
        "Producción solo con aprobación manual",
    "Production requires a manual approval in the pipeline":
        "Producción exige una aprobación manual en el pipeline",
    "Profile: {profile} ({source})":
        "Perfil: {profile} ({source})",
    "Profile: {profile} · Platform: {platform} · IaC: {iac} · CI/CD: {ci}":
        "Perfil: {profile} · Plataforma: {platform} · IaC: {iac} · CI/CD: {ci}",
    "Project extras: {listed}.":
        "Extras del proyecto: {listed}.",
    "Prompt for the AI: ACT AS ARCHITECT. REFINE:\n\n{value}":
        "Prompt para IA: ACT AS ARCHITECT. REFINE:\n\n{value}",
    "Propose the services from the brief and the business rules, with a one-line reason for each. Check online the version of each engine you propose (`image` and `sources` in the catalog) and record it with `verify.command`. Start with the minimum: a database. Propose cache, queues or streaming only if the brief justifies them (e.g. payment webhooks with retries -> queue; bulk WhatsApp notifications -> queue), and mark them @later if the first story does not need them. The person decides; do not set anything without their answer.":
        "Propón los servicios a partir del brief y las reglas de negocio, con una línea de porqué por cada uno. Comprueba en línea la versión de cada motor que propongas (`image` y `sources` del catálogo) y regístralo con `verify.command`. Empieza por lo mínimo: una base de datos. Propón caché, colas o streaming solo si el brief lo justifica (p. ej. webhooks de pago con reintentos -> cola; notificaciones masivas por WhatsApp -> cola), y márcalos @later si no hacen falta para la primera historia. La persona decide; no fijes nada sin su respuesta.",
    "Public repositories: standard runners for free. Private (Free plan): 12 USD of compute included a month, about 2,000 minutes on Linux":
        "Repositorios públicos: runners estándar gratis. Privados (plan Free): 12 USD de cómputo incluido al mes, unos 2.000 minutos en Linux",
    "Puma with threads (RAILS_MAX_THREADS) and processes (WEB_CONCURRENCY); the GVL limits CPU parallelism per process":
        "Puma con hilos (RAILS_MAX_THREADS) y procesos (WEB_CONCURRENCY); el GVL limita el paralelismo de CPU por proceso",
    "Pydantic models: the shape is validated in the application when reading and writing.":
        "Modelos Pydantic: la forma se valida en la aplicación al leer y escribir.",
    "Queries checked at compile time, without a DSL; it is not an ORM.":
        "Consultas verificadas al compilar, sin DSL; no es un ORM.",
    "Question or hypothesis to investigate":
        "Pregunta o hipótesis a investigar",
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
    "RAPID1301 No test_command configured in .rapid-os/config.json to verify the task. {fix}":
        "RAPID1301 No hay test_command configurado en .rapid-os/config.json para verificar la tarea. {fix}",
    "RAPID1301 `rapid check` without a command runs the project's test_command, and none is configured. {TEST_COMMAND_FIX}, or pass the command after `--` (rapid check -- <argv...>).":
        "RAPID1301 `rapid check` sin comando ejecuta el test_command del proyecto, y no hay uno configurado. {TEST_COMMAND_FIX}, o pasa el comando después de `--` (rapid check -- <argv...>).",
    "RAPID1302 Interactive input required but stdin is not a terminal. Use {value} to run 'rapid init' unattended.":
        "RAPID1302 Entrada interactiva requerida pero stdin no es una terminal. Usa {value} para ejecutar 'rapid init' de forma desatendida.",
    "RAPID1306 A task subcommand is required (start, done, skip).":
        "RAPID1306 Subcomando de tarea requerido (start, done, skip).",
    "RAPID1318 A shortcuts subcommand is required (install, list, remove).":
        "RAPID1318 Subcomando de shortcuts requerido (install, list, remove).",
    "RAPID1333 {flag} needs a reason (--reason) that explains the decision: at least {MIN_REASON_LENGTH} characters that are not just yes/no (received: «{value}»). Nothing changed.":
        "RAPID1333 {flag} necesita un motivo (--reason) que explique la decisión: al menos {MIN_REASON_LENGTH} caracteres que no sean solo sí/no (recibido: «{value}»). Nada cambió.",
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
    "RAPID1413 There is no code to {value}; use /rapid-feature":
        "RAPID1413 No hay código que {value}; usa /rapid-feature",
    "RAPID1413 Unknown platform '{target}'. Available: {available_list}.":
        "RAPID1413 Plataforma desconocida '{target}'. Disponibles: {available_list}.",
    "RAPID1413 Unsupported language '{value}'. Use one of: {languages}.":
        "RAPID1413 Idioma no admitido '{value}'. Usa uno de: {languages}.",
    "RAPID1413 {file} has no rapid-doc frontmatter, so it is left as it is; uncheck {shown} by hand":
        "RAPID1413 {file} no tiene frontmatter rapid-doc, no lo toco; desmarca {shown} a mano",
    "RAPID1413 {path} could not be read ({exc}); nothing was written.":
        "RAPID1413 No se pudo leer {path} ({exc}); no se escribió nada.",
    "RAPID1413 {path} is not a JSON object; nothing was written.":
        "RAPID1413 {path} no es un objeto JSON; no se escribió nada.",
    "RAPID1413 {value} does not exist in the stories of {file}; nothing changed":
        "RAPID1413 {value} no existe en las historias de {file}; no cambió nada",
    "RAPID1414 The shortcuts and hooks run rapid from the agent's shell, and rapid is not on the PATH. Install it with the installer or with pipx.":
        "RAPID1414 Los shortcuts y hooks ejecutan rapid desde el shell del agente, y rapid no está en el PATH. Instálalo con el instalador o con pipx.",
    "RAPID1416 Rapid OS observes the run's changes with git and this folder is not a repository. Run: git init  (or rapid setup finish, which creates it)":
        "RAPID1416 Rapid OS observa los cambios del run con git y esta carpeta no es un repositorio. Ejecuta: git init  (o rapid setup finish, que lo crea)",
    "RAPID1416 git does not trust this folder (dubious ownership), so Rapid OS cannot observe the changes. Run: {value}":
        "RAPID1416 git no confía en esta carpeta (dubious ownership), así que Rapid OS no puede observar los cambios. Ejecuta: {value}",
    "RAPID1417 You are not in a project: the .rapid-os of this directory ({rapid_dir}) is the Rapid OS installation, not a project. Go to your project's folder and run the command again; nothing was written.":
        "RAPID1417 No estás en un proyecto: el .rapid-os de este directorio ({rapid_dir}) es la instalación de Rapid OS, no un proyecto. Entra en la carpeta de tu proyecto y vuelve a ejecutar el comando; esto no escribió nada.",
    "Preview only. Review before activation.": "Vista previa. Revisa las reglas antes de activarlas.",
    "RAPID1420 Choose rapid arch check, rapid arch rules, rapid arch suggest or rapid arch ci.":
        "RAPID1420 Elige rapid arch check, rapid arch rules, rapid arch suggest o rapid arch ci.",
    "Required design test {node} is missing or lacks a meaningful assertion.":
        "Falta la prueba de diseño {node} o no contiene una comprobación válida.",
    "forbidden call to {name}": "llamada prohibida a {name}",
    "{name} must declare {method}": "{name} debe declarar {method}",
    "{name} must not declare {method}": "{name} no debe declarar {method}",
    "add behavior around the delegated call": "añade comportamiento alrededor de la llamada delegada",
    "no source files match this scope": "no hay archivos de código que coincidan con este ámbito",
    "Protected design inputs have changed.": "Se modificaron elementos de diseño protegidos.",
    "Review the workflow and set RAPID_OS_COMMIT to a trusted full commit before enabling it.":
        "Revisa el workflow y configura RAPID_OS_COMMIT con el identificador completo de un commit de confianza antes de activarlo.",
    "Design checks passed against the trusted base.": "Las comprobaciones de diseño pasaron frente a la base de confianza.",
    "Protected design input changed or disappeared: {key}. Restore it or review the policy separately.":
        "Se modificó o eliminó el elemento de diseño protegido {key}. Restáuralo o revisa la política por separado.",
    "Design rules failed. Correct the findings and retry task completion.":
        "Hay infracciones de diseño. Corrígelas y vuelve a intentar cerrar la tarea.",
    "Design rules require verification with `rapid task done {task_id}`.":
        "Las reglas de diseño requieren verificar la tarea con `rapid task done {task_id}`.",
    "Missing design test evidence for {task_id}. Run `rapid task done {task_id}` again.":
        "Falta evidencia de las pruebas de diseño para {task_id}. Vuelve a ejecutar `rapid task done {task_id}`.",
    "Design verification requires the configured test command for a single task.":
        "La verificación de diseño requiere el comando de pruebas configurado para una sola tarea.",
    "The code verified by the design tests changed or could not be read. Check the working tree and repeat verification.":
        "El código verificado por las pruebas de diseño cambió o no se pudo leer. Revisa el árbol de trabajo y repite la verificación.",
    "Design tests are mandatory for {task_id} even with --no-check.":
        "Las pruebas de diseño son obligatorias para {task_id} incluso con --no-check.",
    "Every task must satisfy the design rules before `rapid task done`, even with --no-check.":
        "Cada tarea debe cumplir las reglas de diseño antes de `rapid task done`, incluso con --no-check.",
    "missing or unreadable source file":
        "el archivo de código fuente falta o no se puede leer",
    "declare {name} on a Protocol or as an ABC abstract method":
        "declara {name} en un Protocol o como método abstracto de una ABC",
    "inject {parameter}: {port} in __init__ without a default":
        "inyecta {parameter}: {port} en __init__ sin valor predeterminado",
    "store {parameter} directly on self in __init__":
        "asigna {parameter} directamente a un atributo de self en __init__",
    "do not overwrite {field}":
        "conserva el valor inyectado de {field}",
    "delegate to the injected {call}":
        "delega en el método de la dependencia inyectada {call}",
    "construct {adapter} outside {target} and inject dependencies":
        "crea {adapter} fuera de {target} e inyecta las dependencias",
    "call {call} in the use case":
        "llama a {call} en el caso de uso",
    "RAPID1420 Required design tests failed or did not exercise the declared interactions: {cases}. Check pytest IDs, skipped tests, plugin loading and the implementations used by each case.":
        "RAPID1420 Las pruebas de diseño fallaron o no ejercitaron las interacciones declaradas en {cases}. Revisa los identificadores de pytest, las pruebas omitidas, la carga del complemento y las implementaciones usadas por cada prueba.",
    "expected one top-level class": "se esperaba una sola clase en el nivel superior del módulo",
    "ambiguous method {name}": "método ambiguo {name}",
    "declare a public port operation": "declara una operación pública en el puerto",
    "move dependency {name} out of this module": "mueve la dependencia {name} fuera de este módulo",
    "{name} exceeds the layer limit of one public method: {methods}":
        "{name} supera el límite de un método público de la capa: {methods}",
    "no top-level class matching {pattern} in this scope":
        "ninguna clase de nivel superior coincide con {pattern} en este ámbito",
    "cannot safely inspect this design scope": "no se puede inspeccionar este ámbito de diseño de forma segura",
    "Design scope {scope} ({kind}) covers {files} Python file(s).":
        "El ámbito de diseño {scope} ({kind}) abarca {files} archivo(s) de Python.",
    "declare the interface directly without inherited operations":
        "declara la interfaz directamente sin operaciones heredadas",
    "expected public methods {expected}, found {actual}":
        "se esperaban los métodos públicos {expected}, se encontraron {actual}",
    "match the calling signature of {name}": "respeta la firma de llamada de {name}",
    "implement {name} instead of leaving a stub": "implementa el cuerpo de {name}",
    "use {field} only through the declared operation": "usa {field} solo mediante la operación declarada",
    "remove the concrete dependency {name} from the extension point":
        "elimina la dependencia concreta {name} del punto de extensión",
    "declare {method} returning {port}": "declara {method} con tipo de retorno {port}",
    "return a declared product directly from the factory": "devuelve un producto declarado directamente desde la fábrica",
    "missing factory products {names}": "faltan productos de la fábrica {names}",
    "keep write operations off the read port: {names}":
        "quita las operaciones de escritura del puerto de lectura: {names}",
    "commit and roll back only through the injected {field}":
        "confirma y revierte solo mediante la dependencia inyectada {field}",
    "do not call the write operation {name} from a query":
        "no llames a la operación de escritura {name} desde una consulta",
    "return the query result": "devuelve el resultado de la consulta",
    "declare {name} as a frozen dataclass or a frozen pydantic model":
        "declara {name} como dataclass congelada o como modelo de pydantic congelado",
    "use an immutable type for {field}": "usa un tipo inmutable para {field}",
    "validate the value and raise an error for invalid input":
        "valida el valor y lanza un error si no es válido",
    "do not modify {name} after it is created": "no modifiques {name} después de crearlo",
    "RAPID1420 could not run packwerk: {exc}":
        "RAPID1420 no se pudo ejecutar packwerk: {exc}",
    "RAPID1420 packwerk is not available: Ruby on Rails has no imports to read and the rule delegates to `bin/packwerk check`. Install it (`bundle add packwerk --group development && bundle binstub packwerk`) and run `rapid arch check` again; until then the gate is not satisfied.":
        "RAPID1420 packwerk no está disponible: Ruby on Rails no tiene imports que leer y la regla delega en `bin/packwerk check`. Instálalo (`bundle add packwerk --group development && bundle binstub packwerk`) y vuelve a ejecutar `rapid arch check`; mientras tanto el gate no se da por satisfecho.",
    "RAPID1420 the run demands gate.architecture and there is no architecture.json":
        "RAPID1420 el run exige gate.architecture y no hay architecture.json",
    "RAPID1420 unknown delegated tool: {delegate}.":
        "RAPID1420 herramienta delegada desconocida: {delegate}.",
    "RAPID1431 '{gate_id}' is a human gate ({value}): `rapid run gate` cannot change it. A person approves it with `rapid approve {gate_id}` in their own terminal (or waives it with `--waive --reason TEXT`, or rejects it with `--reject --reason TEXT`).":
        "RAPID1431 '{gate_id}' es un gate humano ({value}): `rapid run gate` no puede cambiarlo. Una persona lo aprueba con `rapid approve {gate_id}` en su propia terminal (o lo dispensa con `--waive --reason TEXTO`, o lo rechaza con `--reject --reason TEXTO`).",
    "RAPID1432 The gate '{unchecked}' is acknowledged but has no test execution: nothing verified the code that would be approved. Run `rapid check --gate {unchecked}` (it runs the configured test_command) and repeat the approval.":
        "RAPID1432 El gate '{unchecked}' está reconocido pero no tiene ninguna ejecución de tests: nada verificó el código que se aprobaría. Ejecuta `rapid check --gate {unchecked}` (corre el test_command configurado) y repite la aprobación.",
    "RAPID1433 {value}{value2}. Nobody approved the code that would finish the run. Run the test check again (`rapid next` gives the command) and ask the person for another approval with `rapid approve {gate_id}` in their terminal; then repeat `rapid finish`.":
        "RAPID1433 {value}{value2}. Nadie aprobó el código que terminaría el run. Ejecuta de nuevo el check de tests (`rapid next` da el comando) y pide a la persona otra aprobación con `rapid approve {gate_id}` en su terminal; después repite `rapid finish`.",
    "RAPID1434 The last evidence of {gate_id} does not say which working tree it verified (it did not store `tree` or its snapshot cannot be read): the current code counts as unverified. Run {how} again and repeat the command.":
        "RAPID1434 La última evidencia de {gate_id} no dice qué árbol de trabajo verificó (no guardó `tree` o su snapshot no se puede leer): el código actual cuenta como no verificado. Vuelve a ejecutar {how} y repite el comando.",
    "RAPID1435 '--accept-test-command' needs a non-empty reason.":
        "RAPID1435 '--accept-test-command' necesita un motivo no vacío.",
    "RAPID1435 The baseline was recorded with `{baseline_cmd}` and the last test check used `{latest_cmd}`: their counts are not comparable and another command may run fewer tests. Repeat the check with the baseline's command (`rapid next` gives it), or have the person accept it in their terminal with `rapid finish --accept-test-command \"REASON\"`.":
        "RAPID1435 La baseline se grabó con `{baseline_cmd}` y el último check de tests usó `{latest_cmd}`: sus conteos no son comparables y otro comando puede ejecutar menos tests. Repite el check con el comando de la baseline (`rapid next` lo da), o que la persona lo acepte en su terminal con `rapid finish --accept-test-command \"MOTIVO\"`.",
    "RAPID1439 '--accept-reproduction' needs a reason: --reason \"<reason>\".":
        "RAPID1439 '--accept-reproduction' necesita un motivo: --reason \"<motivo>\".",
    "RAPID1439 --accept-reproduction only applies to the fix task of a bugfix run.":
        "RAPID1439 --accept-reproduction solo vale para la tarea de corrección de un run bugfix.",
    "RAPID1440 '--accept-test-command' needs a non-empty reason.":
        "RAPID1440 '--accept-test-command' necesita un motivo no vacío.",
    "RAPID1440 The check ran `{value}`, which is not the project's test_command: it was recorded as a normal check{recorded} and does not satisfy {gates_list}. Run `rapid check --gate {gate}` without a command: Rapid OS runs the configured test_command. Accepting another command is the person's decision, in their terminal: `rapid check --gate {gate} --accept-test-command \"REASON\" -- <command>`.":
        "RAPID1440 El check ejecutó `{value}`, que no es el test_command del proyecto: se registró como un check normal{recorded} y no satisface {gates_list}. Ejecuta `rapid check --gate {gate}` sin comando: Rapid OS ejecuta el test_command configurado. Aceptar otro comando es decisión de la persona, en su terminal: `rapid check --gate {gate} --accept-test-command \"MOTIVO\" -- <comando>`.",
    "RAPID1440 `--accept-test-command` accepts a command other than test_command: pass it after `--`. Without a command, `rapid check` already runs the configured one.":
        "RAPID1440 `--accept-test-command` acepta un comando distinto del test_command: pásalo después de `--`. Sin comando, `rapid check` ya ejecuta el configurado.",
    "RAPID1440 `--accept-test-command` only applies to a check of gate.tests or gate.baseline (`rapid check --gate gate.tests --accept-test-command \"REASON\" -- <command>`).":
        "RAPID1440 `--accept-test-command` solo vale para un check de gate.tests o gate.baseline (`rapid check --gate gate.tests --accept-test-command \"MOTIVO\" -- <comando>`).",
    "RAPID1441 The {mode} run changed nothing outside .rapid-os/: the tree is the same as when it started ({start} plus the untracked files that were already there). A {mode} run does not end in PASS without the change it declares (if it was undone, for example by restoring a file to its previous version, there is nothing left to approve). Make the change and verify again (`rapid next` gives the command), or abandon the run with `rapid abort`.":
        "RAPID1441 El run de {mode} no cambió nada fuera de .rapid-os/: el árbol es igual que al empezar ({start} más los archivos sin seguimiento que ya había). Un run de {mode} no termina en PASS sin el cambio que declara (si se deshizo, por ejemplo devolviendo un archivo a su versión anterior, no queda nada que aprobar). Haz el cambio y vuelve a verificar (`rapid next` da el comando), o abandona el run con `rapid abort`.",
    "RAPID1442 The change touches no affected_path of the spec ({affected_list}): it changed {shown}. Check that it is the change the run declares before approving it.":
        "RAPID1442 El cambio no toca ningún affected_path de la spec ({affected_list}): cambió {shown}. Revisa que sea el cambio que declara el run antes de aprobarlo.",
    "RAPID1453 A signing subcommand is required (setup, status, remove).":
        "RAPID1453 Subcomando de signing requerido (setup, status, remove).",
    "RAPID1463 warning: {line}":
        "RAPID1463 (aviso): {line}",
    "RAPID1467 --accept-weak-tests asks in the terminal: it cannot be combined with --json.":
        "RAPID1467 --accept-weak-tests pregunta en la terminal: no se combina con --json.",
    "RAPID1467 --accept-weak-tests needs a reason that explains the decision: at least {MIN_REASON_LENGTH} characters that are not just yes/no (received: «{value}»). Nothing changed.":
        "RAPID1467 --accept-weak-tests necesita un motivo que explique la decisión: al menos {MIN_REASON_LENGTH} caracteres que no sean solo sí/no (recibido: «{value}»). Nada cambió.",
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
    "Rapid OS does not build, sign or publish the app to the stores.":
        "Rapid OS no construye, no firma ni publica la app en las tiendas.",
    "Rapid OS does not build, sign or publish the app to the stores: the pipeline or the person does.":
        "Rapid OS no construye, no firma ni publica la app en las tiendas: lo hacen el pipeline o la persona.",
    "Rapid OS does not commit: review the changes and commit them yourself":
        "Rapid OS no hace commit: revisa los cambios y haz commit tú",
    "Rapid OS does not run terraform apply or the deployment: the pipeline or the person runs them.":
        "Rapid OS no ejecuta terraform apply ni el despliegue: los ejecuta el pipeline o la persona.",
    "Rapid OS does not run terraform plan/apply or the deployment.":
        "Rapid OS no ejecuta terraform plan/apply ni el despliegue.",
    "Rapid OS generates and verifies the deployment; it never deploys. Free tiers change: confirm the limits at the source of each one.":
        "Rapid OS genera y verifica el despliegue; nunca despliega. Las capas gratuitas cambian: confirma los límites en la fuente de cada una.",
    "Rapid OS generates and verifies; it never deploys":
        "Rapid OS genera y verifica; nunca despliega",
    "Rapid OS installed the Claude Code hooks (Stop, PreToolUse) in the project; the /rapid-* shortcuts were not copied here (install them once for your user with `rapid shortcuts install --global --harness claude`)":
        "Rapid OS instaló los hooks de Claude Code (Stop, PreToolUse) en el proyecto; los /rapid-* no se copiaron aquí (instálalos una vez para tu usuario con `rapid shortcuts install --global --harness claude`)",
    "Rapid OS installed the {label} hooks ({events_list}) in the project":
        "Rapid OS instaló los hooks de {label} ({events_list}) en el proyecto",
    "Rapid OS will add this workflow when the onboarding closes; review it before the first commit":
        "Rapid OS añadirá este workflow al cerrar el onboarding; revísalo antes del primer commit",
    "Rapid OS will write it at `setup finish` (services @now)":
        "Rapid OS lo va a escribir en `setup finish` (servicios @now)",
    "Rapid OS: in the exploration session {id} there are changes without a note ({shown}). Before finishing, record what was decided, learned or discarded with `rapid note <decision|learning|dead-end|debt|question> \"...\"` (one sentence is enough).":
        "Rapid OS: en la sesión de exploración {id} hay cambios sin nota ({shown}). Antes de terminar, registra lo decidido, aprendido o descartado con `rapid note <decision|learning|dead-end|debt|question> \"...\"` (una frase basta).",
    "Read successfully: {name}":
        "Leído correctamente: {name}",
    "Realtime offers Broadcast, Presence and Postgres Changes; public connections last at most 24 hours unless the user is authenticated":
        "Realtime ofrece Broadcast, Presence y Postgres Changes; las conexiones públicas duran como máximo 24 horas salvo autenticación de usuario",
    "Recommend `recommended` and an alternative, with the `notes` of each option applied to this product. Before the person decides, check online what the catalog states about both in their official `sources`, cite URL and date and record it with `verify.command`; if something differs, tell the person and do not change the recommendation on your own. Without web access, say so and go on. The person decides.":
        "Recomienda `recommended` y una alternativa, con las `notes` de cada opción aplicadas a este producto. Antes de que la persona decida, comprueba en línea lo que el catálogo afirma de las dos en sus `sources` oficiales, cita URL y fecha y regístralo con `verify.command`; si algo difiere, díselo a la persona y no cambies la recomendación por tu cuenta. Sin acceso web, dilo y sigue. La persona decide.",
    "Refactors or improvements unrelated to the bug":
        "Refactors o mejoras no relacionadas con el bug",
    "Reference added":
        "Referencia agregada",
    "Reject":
        "Rechazar",
    "Rejecting leaves {gate_id} in FAIL for this run; then comes `rapid abort` and a new run that addresses the reason.":
        "Rechazar deja {gate_id} en FAIL para este run; después toca `rapid abort` y un run nuevo que atienda el motivo.",
    "Relational model: how is the schema versioned (migration tool and folder), and how is it applied locally and in each environment?":
        "Modelo relacional: ¿cómo se versiona el esquema (herramienta y carpeta de migraciones) y cómo se aplica en local y en cada entorno?",
    "Relational model: which tables are there, with which primary and foreign keys?":
        "Modelo relacional: ¿qué tablas hay, con qué claves primarias y foráneas?",
    "Repositories on JDBC, without the JPA layer. Versioned SQL migrations in `db/migration`, which Spring Boot applies at startup with `spring-boot-starter-flyway`; Liquibase (`liquibase update`) is the alternative.":
        "Repositorios sobre JDBC, sin la capa de JPA. Migraciones SQL versionadas en `db/migration`, que Spring Boot aplica al arrancar con `spring-boot-starter-flyway`; Liquibase (`liquibase update`) es la alternativa.",
    "Reproduction accepted without checking; {target_task_id} is closed.":
        "Reproducción aceptada sin comprobar; {target_task_id} se cierra.",
    "Reproduction: no reproduction_holds evidence":
        "Reproducción: sin evidencia reproduction_holds",
    "Reproduction: not checked on the baseline; {reviewer} accepted it: «{reason}» (evidence: {evidence_id})":
        "Reproducción: no comprobada en el baseline; la aceptó {reviewer}: «{reason}» (evidencia: {evidence_id})",
    "Reproduction: the test fails on the baseline and passes now (evidence: {holds})":
        "Reproducción: el test falla en el baseline y pasa ahora (evidencia: {holds})",
    "Respect the project's stack (tech-stack); new dependencies only if the spec justifies them":
        "Respeta el stack del proyecto (tech-stack); nuevas dependencias solo si la spec lo justifica",
    "Restructure the given code without changing its observable behaviour":
        "Reestructurar el código indicado sin cambiar su comportamiento observable",
    "Reused":
        "Reutilizado",
    "Reviewer of the production approval":
        "Revisor de la aprobación de producción",
    "Rollback: {value}":
        "Reversión: {value}",
    "Root cause: {location}":
        "Causa raíz: {location}",
    "Route traffic to the previous Cloud Run revision":
        "Dirigir el tráfico a la revisión anterior de Cloud Run",
    "Ruled out {platform}: {reason}":
        "Descartada {platform}: {reason}",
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
    "Run '{run_id}' canceled and session cleaned.":
        "Run '{run_id}' cancelado y sesión limpiada.",
    "Run `rapid approve {gate_id}` in your terminal and answer y: approving {gate_id} {after_approve}.":
        "Ejecuta `rapid approve {gate_id}` en tu terminal y responde s: aprobar {gate_id} {after_approve}.",
    "Run the automatic checks of the machine gates or required capabilities.":
        "Ejecuta las verificaciones automáticas de machine gates o capacidades requeridas.",
    "Run the automatic checks of the machine gates. gate.deploy-verification is only met by `rapid check --gate gate.deploy-verification -- rapid deploy verify` exiting with 0.":
        "Ejecuta las verificaciones automáticas de machine gates. gate.deploy-verification solo la cumple `rapid check --gate gate.deploy-verification -- rapid deploy verify` saliendo en 0.",
    "Run the baseline check before writing any reproduction test. If the command comes out red, the repository is not healthy before starting; fix the cause or run rapid abort. If the repo has code but no tests, create a passing test in a task, or use the research mode.":
        "Ejecuta la verificación de baseline antes de escribir cualquier test de reproducción. Si el comando sale en rojo, el repositorio no está sano antes de empezar; arregla la causa o ejecuta rapid abort. Si el repo tiene código pero no tests, crea un test que pase en una tarea, o usa el modo research.",
    "Run the baseline check in the isolated workspace. If the command comes out red, the repository is not healthy before starting; fix the cause or run rapid abort. If the repo has code but no tests, create a passing test in a task, or use the research mode.":
        "Ejecuta la verificación de baseline en el workspace aislado. Si el comando sale en rojo, el repositorio no está sano antes de empezar; arregla la causa o ejecuta rapid abort. Si el repo tiene código pero no tests, crea un test que pase en una tarea, o usa el modo research.",
    "Run the baseline check in the run's workspace. If the command comes out red, the repository is not healthy before starting; fix the cause or run rapid abort.":
        "Ejecuta la verificación de baseline en el workspace del run. Si el comando sale en rojo, el repositorio no está sano antes de empezar; arregla la causa o ejecuta rapid abort.",
    "Run the baseline check to record the healthy state of the repository before starting changes. If the command comes out red, the repository is not healthy before starting; fix the cause or run rapid abort. If the repo has code but no tests, create a passing test in a task, or use the research mode.":
        "Ejecuta la verificación de baseline para registrar el estado saludable del repositorio antes de iniciar cambios. Si el comando sale en rojo, el repositorio no está sano antes de empezar; arregla la causa o ejecuta rapid abort. Si el repo tiene código pero no tests, crea un test que pase en una tarea, o usa el modo research.",
    "Run the experiment":
        "Ejecutar el experimento",
    "Run {run_id} has no deploy_plan: it is a {mode} mode run. Use a deploy mode run (/rapid-deploy).":
        "El run {run_id} no tiene deploy_plan: es un run de modo {mode}. Usa un run de modo deploy (/rapid-deploy).",
    "Run:   {run_id}\nTask:  {task_id}\n{outcome_message}\nIt will be recorded that {name} accepts closing {task_id} without the reproduction having been checked on the baseline, with the reason «{value}».\nDo you accept the unchecked reproduction? [y/N] ":
        "Run:   {run_id}\nTarea: {task_id}\n{outcome_message}\nSe registrará que {name} acepta cerrar {task_id} sin que la reproducción se haya podido comprobar en el baseline, con el motivo «{value}».\n¿Aceptas la reproducción sin comprobar? [s/N] ",
    "Run:   {run_id} (verdict PASS)":
        "Run:   {run_id} (veredicto PASS)",
    "Run: {run_id}\nThe baseline used `{baseline_cmd}` and the last check `{latest_cmd}`: their counts are not comparable.\nIt will be recorded that {name} accepts `{latest_cmd}` with the reason «{reason}», and `rapid finish` will go on.\nDo you accept the test command? [y/N] ":
        "Run: {run_id}\nLa baseline usó `{baseline_cmd}` y el último check `{latest_cmd}`: sus conteos no son comparables.\nSe registrará que {name} acepta `{latest_cmd}` con el motivo «{reason}», y `rapid finish` seguirá.\n¿Aceptas el comando de tests? [s/N] ",
    "Run: {run_id}\nThe project's test_command is `{configured}`.\nThis check of {gate_ids_list} would run another command:\n  {tokens_list}\nFiles it receives as arguments (their digest is stored):{listed}\nIt will be recorded that {name} accepts this command for {gate_ids_list} with the reason «{value}».\nDo you accept the test command? [y/N] ":
        "Run: {run_id}\nEl test_command del proyecto es `{configured}`.\nEste check de {gate_ids_list} ejecutaría otro comando:\n  {tokens_list}\nArchivos que recibe como argumento (se guarda su digest):{listed}\nSe registrará que {name} acepta este comando para {gate_ids_list} con el motivo «{value}».\n¿Aceptas el comando de tests? [s/N] ",
    "Run: {run_id}\n{strength_lines_text}\nIt will be recorded that {name} accepts these tests as they are with the reason «{value}»; the run's verdict will be pass_with_waivers at best.\nDo you accept the tests as they are? [y/N] ":
        "Run: {run_id}\n{strength_lines_text}\nSe registrará que {name} acepta estos tests como están con el motivo «{value}»; el veredicto del run será como mucho pass_with_waivers.\n¿Aceptas los tests como están? [s/N] ",
    "Running terraform apply or the deployment: the pipeline or the person does it":
        "Ejecutar terraform apply o el despliegue: lo hacen el pipeline o la persona",
    "SEO or server rendering are requirements from the start":
        "el SEO o el renderizado en servidor son requisitos desde el inicio",
    "SEO or server rendering are requirements from the start (use Nuxt)":
        "el SEO o el renderizado en servidor son requisitos desde el inicio (usa Nuxt)",
    "SEO or server rendering are requirements from the start (use SvelteKit)":
        "el SEO o el renderizado en servidor son requisitos desde el inicio (usa SvelteKit)",
    "SQL and Postgres are very widespread skills; Supabase as a platform is newer than Firebase":
        "SQL y Postgres son habilidades muy extendidas; Supabase como plataforma es más reciente que Firebase",
    "Scope: ":
        "Alcance: ",
    "Secret Manager per environment; keyless CI with Workload Identity Federation":
        "Secret Manager por entorno; CI sin claves con Workload Identity Federation",
    "Secrets: {value}":
        "Secretos: {value}",
    "Session {id}: {hypothesis}":
        "Sesión {id}: {hypothesis}",
    "Set the command with rapid setup set test-command <cmd>":
        "Configura el comando con rapid setup set test-command <cmd>",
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
    "Skipped checks (tell the person at the approval): {checks}":
        "Comprobaciones omitidas (díselas a la persona en la aprobación): {checks}",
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
    "Standard storage only, not Infrequent Access":
        "Solo almacenamiento Standard, no Infrequent Access",
    "Starts Postgres, Auth, Storage and Edge Functions locally (needs Docker or another container runtime); the keys come from `supabase status`.":
        "Levanta Postgres, Auth, Storage y Edge Functions en local (necesita Docker u otro runtime de contenedores); las claves salen de `supabase status`.",
    "Starts the emulators (Authentication, Firestore, Functions, Storage) locally; they are not for production.":
        "Levanta los emuladores (Authentication, Firestore, Functions, Storage) en local; no son para producción.",
    "Step 1 of the main flow":
        "Paso 1 del flujo principal",
    "Step 2 of the main flow":
        "Paso 2 del flujo principal",
    "Stores: {stores}":
        "Tiendas: {stores}",
    "Subtle behaviours the current tests do not cover":
        "Comportamientos sutiles que los tests actuales no cubren",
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
    "T001: Characterize the current behaviour with tests":
        "T001: Caracterizar el comportamiento actual con tests",
    "T001: Define the question and the comparison criteria":
        "T001: Definir la pregunta y los criterios de comparación",
    "T001: Generate the artifacts with rapid deploy scaffold":
        "T001: Generar los artefactos con rapid deploy scaffold",
    "T001: Locate and confirm the root cause (root_cause) before writing the test":
        "T001: Localizar y confirmar la causa raíz (root_cause) antes de escribir el test",
    "T001: Model and rules of the feature":
        "T001: Modelo y reglas de la funcionalidad",
    "T001: Write tests of invalid inputs and of limits":
        "T001: Escribir tests de entradas inválidas y de límites",
    "T002: Adapt the artifacts to the project (port, health path, variables, services) and fill in the markers":
        "T002: Adaptar los artefactos al proyecto (puerto, ruta de salud, variables, servicios) y rellenar los marcadores",
    "T002: Implement the defensive validation":
        "T002: Implementar la validación defensiva",
    "T002: Refactor without changing the behaviour":
        "T002: Refactorizar sin cambiar el comportamiento",
    "T002: Reproduce with a red test that runs the root_cause code":
        "T002: Reproducir con un test en rojo que ejecute el código de root_cause",
    "T002: Run the experiment, save the findings with their sources in experiments/<spec-id>/T002.md and attach them":
        "T002: Ejecutar el experimento, guardar los hallazgos con sus fuentes en experiments/<id-de-la-spec>/T002.md y adjuntarlos",
    "T002: Use case and entry point":
        "T002: Caso de uso y punto de entrada",
    "T003: Check that the passed tests do not go down against the baseline":
        "T003: Verificar que no bajan los tests pasados respecto a la baseline",
    "T003: Check the full suite in the isolated workspace":
        "T003: Verificar la suite completa en el workspace aislado",
    "T003: Document the conclusion and the recommendation in experiments/<spec-id>/T003.md and attach it":
        "T003: Documentar la conclusión y la recomendación en experiments/<id-de-la-spec>/T003.md y adjuntarla",
    "T003: Document the deployment, the secrets and the rollback in docs/DEPLOYMENT.md":
        "T003: Documentar el despliegue, los secretos y la reversión en docs/DEPLOYMENT.md",
    "T003: Fix the root cause":
        "T003: Corregir la causa raíz",
    "T003: Tests of the feature":
        "T003: Tests de la funcionalidad",
    "T004: Check for regressions with the full suite":
        "T004: Verificar la regresión con la suite completa",
    "T004: Verify with rapid deploy verify":
        "T004: Verificar con rapid deploy verify",
    "Target structure after the refactor":
        "Estructura objetivo tras el refactor",
    "Tasks: {finished}/{tasks_count} finished":
        "Tareas: {finished}/{tasks_count} terminadas",
    "Team that will take the decision":
        "Equipo que tomará la decisión",
    "Technical constraints: ":
        "Restricciones técnicas: ",
    "Template '{safe_skill_name}' does not exist. Use 'add' to search remotely.":
        "Template '{safe_skill_name}' no existe. Usa 'add' para buscar en remoto.",
    "Templates not found in {stacks_path}":
        "Templates no encontrados en {stacks_path}",
    "Test strategy: ":
        "Estrategia de pruebas: ",
    "Test strength: not checked yet (`rapid check --gate gate.tests` checks it)":
        "Fuerza de los tests: sin comprobar todavía (la comprueba `rapid check --gate gate.tests`)",
    "Test strength{where}: {headline}":
        "Fuerza de los tests{where}: {headline}",
    "Testing strategy: ":
        "Estrategia de pruebas: ",
    "Tests accepted as they are; the run's verdict will be at most pass_with_waivers.":
        "Tests aceptados como están; el veredicto del run será como mucho pass_with_waivers.",
    "Tests of malicious inputs and of limits that fail without the hardening and name the criterion they cover (AC1, AC2...)":
        "Tests de entradas maliciosas y de límites que fallen sin el endurecimiento y nombren el criterio que cubren (AC1, AC2...)",
    "Tests of the feature according to the stack: each acceptance criterion with a test that names its id (AC1, AC2...) and fails without the implementation":
        "Tests de la funcionalidad según el stack: cada criterio de aceptación con un test que nombre su id (AC1, AC2...) y falle sin la implementación",
    "Tests the Firestore and Storage rules in the emulators (needs Java).":
        "Prueba las reglas de Firestore y Storage en los emuladores (necesita Java).",
    "Tests the RLS policies with pgTAP against the local Supabase.":
        "Prueba las políticas RLS con pgTAP contra el Supabase local.",
    "The /rapid-* shortcuts already installed keep their language: run `rapid shortcuts install` again (with --global for the user's).":
        "Los shortcuts /rapid-* ya instalados conservan su idioma: vuelve a ejecutar `rapid shortcuts install` (con --global para los del usuario).",
    "The BaaS provider already gives the database, authentication and storage: do not propose the database role (if the person asks for it, warn them that they would have two data sources and that the provider is the app's). Propose cache, queues or streaming only if the brief justifies them, with a one-line reason for each, and mark them @later if the first story does not need them; if nothing justifies them, `none`. The person decides.":
        "El proveedor BaaS ya da la base de datos, la autenticación y el almacenamiento: no propongas el rol database (si la persona lo pide, adviértele que tendría dos fuentes de datos y que el proveedor es la de la app). Propón caché, colas o streaming solo si el brief lo justifica, con una línea de porqué por cada uno, y márcalos @later si no hacen falta para la primera historia; si nada lo justifica, `none`. La persona decide.",
    "The Jenkinsfile reads long-lived keys from the Jenkins credential store (ci_auth store): give them permissions on that environment only, rotate them and say so in the handoff. With the OpenID Connect Provider plugin and an issuer the cloud can read, use ci_auth oidc.":
        "El Jenkinsfile lee claves de larga duración del almacén de credenciales de Jenkins (ci_auth store): dales permisos solo sobre ese entorno, rótalas y dilo en la entrega. Con el plugin OpenID Connect Provider y un emisor que la nube pueda leer, usa ci_auth oidc.",
    "The ODM with official MongoDB support for Ruby.":
        "El ODM con soporte oficial de MongoDB para Ruby.",
    "The acceptance must be made by a person in their own terminal.":
        "La aceptación debe hacerla una persona en su propia terminal.",
    "The approval must be made by a person in their own terminal.":
        "La aprobación debe hacerla una persona en su propia terminal.",
    "The architecture stays a layered monolith. To move to modular, the person runs rapid setup set architecture-style modular in their terminal.":
        "La arquitectura sigue como monolito por capas. Para migrar a modular, la persona ejecuta rapid setup set architecture-style modular en su terminal.",
    "The backend does not support MongoDB schema validation yet: validate the shape in the application (Django models and forms).":
        "El backend aún no soporta la validación de esquema de MongoDB: valida la forma en la aplicación (modelos y formularios de Django).",
    "The baseline is required in a refactor: run the tests before touching the code. If they come out red, fix the cause or run rapid abort. If the repo has code but no tests, create a passing test in a task, or use the research mode.":
        "La baseline es obligatoria en un refactor: ejecuta los tests antes de tocar el código. Si salen en rojo, arregla la causa o ejecuta rapid abort. Si el repo tiene código pero no tests, crea un test que pase en una tarea, o usa el modo research.",
    "The baseline was checked successfully. Activate the run to start executing tasks.":
        "El baseline fue verificado satisfactoriamente. Activa el run para comenzar la ejecución de tareas.",
    "The baseline was recorded with `{baseline}` and the last test check used `{latest}`: their counts are not comparable. Repeat the baseline or the check with the same test command.":
        "La baseline se grabó con `{baseline}` y el último check de tests usó `{latest}`: sus conteos no son comparables. Repite la baseline o el check con el mismo comando de test.",
    "The branch {branch} is kept as a reference (delete it with --delete-branch).":
        "La rama {branch} se conserva como referencia (bórrala con --delete-branch).",
    "The branch {branch} is only a reference: the run starts from main and its code goes through the gates; you can read it (git show / git diff) and rewrite what is useful, with its tests.":
        "La rama {branch} es solo referencia: el run parte de main y su código pasa por los gates; puedes leerla (git show / git diff) y reescribir lo que sirva, con sus tests.",
    "The code of the exploration is in the checkout: the run reviews it and completes it under its gates.":
        "El código de la exploración está en el checkout: el run lo revisa y lo completa bajo sus gates.",
    "The coding rules could not be copied: {exc}":
        "No se pudo copiar las reglas de codigo: {exc}",
    "The command is the project's test_command: there is nothing to accept.":
        "El comando es el test_command del proyecto: no hace falta aceptarlo.",
    "The compose file could not be read as block YAML: Rapid OS leaves it untouched. Add the missing services by hand (see docs/concepts/infrastructure-services.md).":
        "No se pudo leer el archivo compose como YAML de bloques: Rapid OS no lo toca. Añade a mano los servicios que faltan (ver docs/concepts/infrastructure-services.md).",
    "The conclusion rests on attached evidence":
        "La conclusión se sustenta en evidencia adjunta",
    "The data access option '{id}' no longer fits; it is undecided again.":
        "La opción de acceso a datos '{id}' ya no encaja; vuelve a estar sin decidir.",
    "The deployment fails the post-deploy check: it is rolled back to the previous version":
        "El despliegue no pasa la comprobación tras desplegar: se revierte a la versión anterior",
    "The deployment verification failed: fix the FAIL items and run it again.":
        "La verificación del despliegue falló: corrige los FAIL y vuelve a ejecutarla.",
    "The execution cycle has ended.":
        "El ciclo de ejecución ha concluido.",
    "The execution cycle has ended; the worktree's rapid/<run-id> branch is ready to integrate.":
        "El ciclo de ejecución ha concluido; la rama rapid/<run-id> del worktree queda lista para integrar.",
    "The execution cycle has ended; the worktree's rapid/<run-id> branch is ready to integrate. The pipeline deploys after the merge, or the person does.":
        "El ciclo de ejecución ha concluido; la rama rapid/<run-id> del worktree queda lista para integrar. El despliegue lo hace el pipeline tras el merge, o la persona.",
    "The fields {reserved} of a review are written by `rapid approve` and `rapid finish`; `rapid evidence add` cannot set them.":
        "Los campos {reserved} de un review los escriben `rapid approve` y `rapid finish`; `rapid evidence add` no puede ponerlos.",
    "The file '{local_path}' does not exist.":
        "No existe el archivo '{local_path}'.",
    "The file does not exist":
        "Archivo no existe",
    "The fix is in the root_cause code":
        "La corrección está en el código de root_cause",
    "The full suite stays green":
        "La suite completa sigue en verde",
    "The git integration of {platform} (or its CLI, by hand) deploys after the merge.":
        "La integración con git de {platform} (o su CLI, a mano) despliega después del merge.",
    "The git repository could not be created ({detail})":
        "No se pudo crear el repositorio git ({detail})",
    "The git repository was created (git init), but the branch {branch} could not be set ({detail}); HEAD stayed on the branch git chose":
        "Se creó el repositorio git (git init), pero no se pudo fijar la rama {branch} ({detail}); HEAD quedó en la rama que eligió git",
    "The harness runs the commands as another Windows user and git requires the owner of the folder to be the same user that uses it.":
        "El harness ejecuta los comandos con otro usuario de Windows y git exige que el dueño de la carpeta sea el mismo usuario que lo usa.",
    "The image does not exist":
        "Imagen no existe",
    "The local disk is lost when it sleeps, redeploys or restarts":
        "El disco local se pierde al dormirse, redesplegar o reiniciar",
    "The migrations section names this tool and these commands as they are; replace only what is between `<` and `>`. `generate` set to null means the migrations are written by hand.":
        "La sección de migraciones nombra esta herramienta y estos comandos tal cual; sustituye solo lo que va entre `<` y `>`. `generate` en null significa que las migraciones se escriben a mano.",
    "The npm package is still installed; to remove it: npm uninstall -g @colbymchenry/codegraph":
        "El paquete npm sigue instalado; para quitarlo: npm uninstall -g @colbymchenry/codegraph",
    "The number of passed tests does not go down":
        "El número de tests pasados no disminuye",
    "The observable behaviour does not change":
        "El comportamiento observable no cambia",
    "The output above is the result of `{command}`.":
        "La salida anterior es el resultado de `{command}`.",
    "The path is empty.":
        "La ruta está vacía.",
    "The person builds and uploads the app to {stores} with {platform}, from their machine.":
        "La persona construye y sube la app a {stores} con {platform}, desde su máquina.",
    "The person decides.":
        "La persona decide.",
    "The person does this in Jenkins: install the OpenID Connect Provider plugin, check that the cloud can read its issuer (reachable HTTPS or an alternative issuer), create the credentials the Jenkinsfile header lists and fill in jenkins_issuer_url and jenkins_subject (the sub claim of the job) in each .tfvars.":
        "Lo hace la persona en Jenkins: instalar el plugin OpenID Connect Provider, comprobar que la nube puede leer su emisor (HTTPS accesible o un emisor alternativo), crear las credenciales que lista la cabecera del Jenkinsfile y rellenar jenkins_issuer_url y jenkins_subject (la claim sub del job) en cada .tfvars.",
    "The person runs, with their credentials (Rapid OS does not):":
        "La persona ejecuta con sus credenciales (Rapid OS no lo hace):",
    "The person starts the services (docker compose up -d); with them up, use them (DATABASE_URL from .env) for the migrations and the integration tests":
        "La persona levanta los servicios (docker compose up -d); con ellos arriba, úsalos (DATABASE_URL de .env) para las migraciones y las pruebas de integración",
    "The pipeline ({ci}, {target}) builds and uploads the app to {stores} after the merge; the upload to production only after a manual approval.":
        "El pipeline ({ci}, {target}) construye y sube la app a {stores} después del merge; la subida a producción solo tras una aprobación manual.",
    "The pipeline ({ci}, {target}) deploys after the merge, with a manual approval for production.":
        "El pipeline ({ci}, {target}) despliega después del merge, con aprobación manual para producción.",
    "The pipeline deploys to staging":
        "El pipeline despliega en staging",
    "The producer '{producer}' belongs to Rapid OS: that evidence is written by `rapid check`, `rapid start`, `rapid finish` and `rapid attach`, not by `rapid evidence add`. Run the command (for example `rapid check -- <test_command>`) instead of declaring its result.":
        "El productor '{producer}' es de Rapid OS: esa evidencia la escriben `rapid check`, `rapid start`, `rapid finish` y `rapid attach`, no `rapid evidence add`. Ejecuta el comando (por ejemplo `rapid check -- <test_command>`) en lugar de declarar su resultado.",
    "The project has no Rapid OS security workflows (no stack with a CI language).":
        "El proyecto no tiene workflows de seguridad de Rapid OS (ningún stack con lenguaje de CI).",
    "The project pauses after 1 week without activity (it is resumed by hand)":
        "El proyecto se pausa tras 1 semana sin actividad (se reanuda a mano)",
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
    "The recommendation is documented":
        "La recomendación queda documentada",
    "The remote installation failed.":
        "Falló la instalación remota.",
    "The reproduction test fails on the baseline tree ({short}): {failed} failed with the run's tests ({files}) against {baseline_failed} without them":
        "El test de reproducción falla en el árbol del baseline ({short}): {failed} fallidos con los tests del run ({files}) frente a {baseline_failed} sin ellos",
    "The run '{active_run_id}' already finished ({value}); this is the next unchecked story of the brief.":
        "El run '{active_run_id}' ya terminó ({value}); esta es la siguiente historia sin marcar del brief.",
    "The run '{run_id}' already finished with {outcome}; only the session was cleaned (nothing was canceled). To undo what it integrated: git revert its commits and a new run (guide: docs/guides/undo-approval.md).":
        "El run '{run_id}' ya terminó con {outcome}; solo se limpió la sesión (no se canceló nada). Para deshacer lo que integró: git revert de sus commits y un run nuevo (guía: docs/guides/undo-approval.md).",
    "The run started without a commit, so there is no baseline tree to check that the reproduction test fails; the check was not made.":
        "El run empezó sin commit, así que no hay árbol de baseline donde comprobar que el test de reproducción falla; la comprobación no se hizo.",
    "The run {run_id} starts from the exploration {id} (decision note in JOURNAL.md).":
        "El run {run_id} parte de la exploración {id} (nota decision en JOURNAL.md).",
    "The run's commit could not be read.":
        "No se pudo leer el commit del run.",
    "The schema validation section starts from `schema_validation`: it is how the shape of each document is validated with this option.":
        "La sección de validación del esquema parte de `schema_validation`: es cómo se valida la forma de cada documento con esta opción.",
    "The security workflow could not be read: {exc}":
        "No se pudo leer el workflow de seguridad: {exc}",
    "The server listens on the PORT port (8000 by default)":
        "El servidor escucha en el puerto de PORT (8000 por defecto)",
    "The source checkout has uncommitted changes; no merge was done. Resolve them first: {value}":
        "El checkout de origen tiene cambios sin commit; no se hizo merge. Resuélvelos primero: {value}",
    "The spec '{id}' (r{current_revision}) contains \"{sample}\": UTF-8 read as cp1252. Stored specs are not rewritten (the registry has fingerprints): create a new revision with the right text (`rapid spec revise`). A revision fixes the text but not the id; if the id came out altered too, a new spec is needed.":
        "La spec '{id}' (r{current_revision}) contiene «{sample}»: UTF-8 leído como cp1252. Las specs guardadas no se reescriben (el registro tiene huellas): crea una revisión nueva con el texto correcto (`rapid spec revise`). Una revisión corrige el texto pero no el id; si el id también salió alterado, hace falta una spec nueva.",
    "The spec lost characters in '{field_name}' («{word}»): accents or ñ turned into '?' by a pipe that is not UTF-8. Nothing was saved (no spec, no revision, no run). In Windows PowerShell do not pipe the spec: write it to a temporary UTF-8 file outside .rapid-os (`Set-Content -Encoding utf8 $env:TEMP\\rapid-spec.json`) and use `--spec-file $env:TEMP\\rapid-spec.json`; in bash or zsh, stdin (heredoc) still works.":
        "La spec perdió caracteres en '{field_name}' («{word}»): acentos o ñ convertidos en '?' por una tubería que no es UTF-8. No se guardó nada (ni spec, ni revisión, ni run). En Windows PowerShell no pases la spec por tubería: escríbela en un archivo temporal UTF-8 fuera de .rapid-os (`Set-Content -Encoding utf8 $env:TEMP\\rapid-spec.json`) y usa `--spec-file $env:TEMP\\rapid-spec.json`; en bash o zsh, stdin (heredoc) sigue bien.",
    "The stack '{stack_ids_list}' is an AI stack: the security standard always includes the AI section.":
        "El stack '{stack_ids_list}' es de IA: el estándar de seguridad incluye siempre la sección de IA.",
    "The tests already show the change: there is nothing to accept.":
        "Los tests ya demuestran el cambio: no hace falta aceptarlos.",
    "The tests that passed on the baseline keep passing":
        "Los tests que pasaban en la baseline siguen pasando",
    "The text lost characters (accents or ñ turned into '?'); send it with --file from a UTF-8 file":
        "El texto perdió caracteres (acentos o ñ convertidos en '?'); envíalo con --file desde un archivo UTF-8",
    "The timebox expired: suggest to the person to summarize with `rapid prototype summary` (DEMO.md), close with `rapid explore end --outcome validated|refuted|open --conclusion \"...\"` or extend it with `rapid explore extend <duration>`.":
        "El timebox venció: propón a la persona resumir con `rapid prototype summary` (DEMO.md), cerrar con `rapid explore end --outcome validated|refuted|open --conclusion \"...\"` o ampliarlo con `rapid explore extend <duración>`.",
    "The work is in {workspace}, branch rapid/{run_id}.":
        "El trabajo está en {workspace}, rama rapid/{run_id}.",
    "The worktree is not on the branch rapid/{run_id}.":
        "El worktree no está en la rama rapid/{run_id}.",
    "There are changes without a note since the last one: record what was decided or learned with `rapid note <decision|learning|dead-end|debt|question> \"...\"`.":
        "Hay cambios sin nota desde la última: registra lo decidido o aprendido con `rapid note <decision|learning|dead-end|debt|question> \"...\"`.",
    "There are new violations of the layered architecture: fix them or note them as `decision` or `debt`.":
        "Hay violaciones nuevas de la arquitectura por capas: corrígelas o anótalas como `decision` o `debt`.",
    "There are no uncommitted changes in the worktree; no add or commit is needed.":
        "No hay cambios sin commit en el worktree; no hace falta add ni commit.",
    "There is an API key the client can read (RAPID1463): move it to the backend.":
        "Hay una clave de API que el cliente puede leer (RAPID1463): muévela al backend.",
    "There is attached evidence that supports the conclusion":
        "Existe evidencia adjunta que respalda la conclusión",
    "There is no Dockerfile template for {language}: write it multi-stage, with an unprivileged USER and a HEALTHCHECK (verify checks them).":
        "No hay plantilla de Dockerfile para {language}: escríbelo multi-stage, con un USER sin privilegios y un HEALTHCHECK (verify lo comprueba).",
    "There is no Fastfile template for {stack}: an Expo app is published with eas; with fastlane, first generate its native folders (`npx expo prebuild`) and write the Fastfile with the beta and release lanes from the guide (`rapid deploy --target fastlane`).":
        "No hay plantilla de Fastfile para {stack}: una app Expo se publica con eas; con fastlane, genera antes sus carpetas nativas (`npx expo prebuild`) y escribe el Fastfile con las lanes beta y release a partir de la guía (`rapid deploy --target fastlane`).",
    "There is no active exploration session. Start one with a hypothesis that can be answered: rapid explore start \"<hypothesis>\" [--timebox 48h].":
        "No hay sesión de exploración activa. Arranca una con una hipótesis que se pueda contestar: rapid explore start \"<hipótesis>\" [--timebox 48h].",
    "There is no data access option to recommend: the component needs a stack with 'data_access' and a decided database service.":
        "No hay opción de acceso a datos que recomendar: el componente necesita un stack con 'data_access' y un servicio database decidido.",
    "There is no {ci} template for {platform}: write the pipeline from the guide (`rapid deploy --target {platform}`) or use the platform's git integration.":
        "No hay plantilla de {ci} para {platform}: escribe el pipeline a partir de la guía (`rapid deploy --target {platform}`) o usa la integración con git de la plataforma.",
    "There is no {value}: this project has no architecture rule to check.":
        "No hay {value}: este proyecto no tiene regla de arquitectura que verificar.",
    "These changes will be committed on the branch rapid/{run_id} and merged into the source checkout.":
        "Se hará commit de estos cambios en la rama rapid/{run_id} y merge en el checkout de origen.",
    "This catalog does not document {shown} on Workers: host the API on another platform or on Cloudflare Containers, and keep the frontend on Cloudflare.":
        "Este catálogo no documenta {shown} en Workers: aloja la API en otra plataforma o en Cloudflare Containers, y deja el frontend en Cloudflare.",
    "This is a prototype: the brief is the hypothesis. Ask only what the person wants to test, how they will know it worked and what is left out; a few lines are enough.":
        "Es un prototipo: el brief es la hipótesis. Pregunta solo qué quiere probar la persona, cómo sabrá si funcionó y qué queda fuera; unas pocas líneas bastan.",
    "This option brings no migrations tool: the migrations section says which one the project uses, without taking it for granted.":
        "Esta opción no trae herramienta de migraciones: la sección de migraciones dice cuál usa el proyecto, sin darla por hecha.",
    "This project is in git and the rule '{LINE_ENDINGS_RULE}' is missing from .gitattributes: with core.autocrlf git changes the line endings of the evidence and a clone fails with RAPID1205.":
        "Este proyecto está en git y falta la regla '{LINE_ENDINGS_RULE}' en .gitattributes: con core.autocrlf git cambia los finales de línea de la evidencia y un clon falla con RAPID1205.",
    "Time: {remaining}":
        "Tiempo: {remaining}",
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
    "To start the local services (database, etc.), run in your terminal: {command}":
        "Para levantar los servicios locales (base de datos, etc.), ejecuta en tu terminal: {command}",
    "To test the provider's access rules, run in your terminal: {command}":
        "Para probar las reglas de acceso del proveedor, ejecuta en tu terminal: {command}",
    "To try the idea with real users as soon as possible: a platform that builds and publishes from git, without Terraform or your own containers, and on free tiers if possible.":
        "Para probar la idea con usuarios reales cuanto antes: una plataforma que construye y publica desde git, sin Terraform ni contenedores propios, y si se puede en capas gratuitas.",
    "To undo it: `rapid abort` before `rapid finish`; after `rapid finish`, `git revert` and a new run (guide: docs/guides/undo-approval.md).":
        "Para deshacerlo: `rapid abort` antes de `rapid finish`; después de `rapid finish`, `git revert` y un run nuevo (guía: docs/guides/undo-approval.md).",
    "To use git yourself in this folder, run in your terminal: {command}":
        "Para usar git tú mismo en esta carpeta, ejecuta en tu terminal: {command}",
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
    "Unescaped HTML output":
        "Salida HTML no escapada",
    "Unknown need: {unknown}. Valid: {valid}.":
        "Necesidad desconocida: {unknown}. Válidas: {valid}.",
    "Unknown profile '{profile}'. Valid: {valid}.":
        "Perfil desconocido '{profile}'. Válidos: {valid}.",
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
    "Updated: .rapid-os/standards/tech-stack.md (## Verification; previous copy in .rapid-os/backups/)":
        "Actualizado: .rapid-os/standards/tech-stack.md (## Verification; copia anterior en .rapid-os/backups/)",
    "Use a Mac with Xcode, or a macOS runner in CI, for 'swift test' and to build the app.":
        "Usa un Mac con Xcode, o un runner de macOS en el CI, para 'swift test' y para compilar la app.",
    "Use a list with {EXTRAS_list} ('rapid extras use <extra>').":
        "Usa una lista con {EXTRAS_list} ('rapid extras use <extra>').",
    "Use this test command? [{cmd_display}] [Y/n]: ":
        "¿Usar este comando de test? [{cmd_display}] [Y/n]: ",
    "User affected by the bug":
        "Usuario afectado por el bug",
    "V8 isolates with per-request compute and asynchronous I/O; there is no persistent process":
        "isolates de V8 con cómputo por petición y E/S asíncrona; no hay un proceso persistente",
    "Valid inputs keep working":
        "Las entradas válidas siguen funcionando",
    "Validate and bound the given inputs or boundaries":
        "Validar y acotar las entradas o fronteras indicadas",
    "Validated and bounded input":
        "Entrada validada y acotada",
    "Variants of the input that could still fail":
        "Variantes de la entrada que podrían seguir fallando",
    "Verifiable criterion 1":
        "Criterio verificable 1",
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
    "WARNING: JOURNAL.md was not written by rapid note, so it was left as it is. The note is in .rapid-os/journal/entries.jsonl: read it with rapid note list.":
        "WARNING: JOURNAL.md no lo escribió rapid note, así que se deja como está. La nota está en .rapid-os/journal/entries.jsonl: léela con rapid note list.",
    "WARNING: There may be build/cache artifacts; add them to .gitignore before confirming.":
        "WARNING: Hay posibles artefactos de build/cache; añádelos a .gitignore antes de confirmar.",
    "WARNING: {warning}.":
        "AVISO: {warning}.",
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
    "What architecture decision was made?":
        "¿Qué decisión de arquitectura se tomó?",
    "What are the main entities and their key fields?":
        "¿Cuáles son las entidades principales y sus campos clave?",
    "What business capabilities does the product have? Each one will be a module":
        "¿Qué capacidades de negocio tiene el producto? Cada una será un módulo",
    "What business goal does the product pursue?":
        "¿Qué objetivo de negocio persigue el producto?",
    "What conditions must always hold for the data?":
        "¿Qué condiciones deben cumplirse siempre sobre los datos?",
    "What consequences does the decision have (costs, limits, risks)?":
        "¿Qué consecuencias tiene la decisión (costos, límites, riesgos)?",
    "What constraints does the organization impose (approved languages, cloud, licenses, compliance)?":
        "¿Qué restricciones impone la organización (lenguajes aprobados, nube, licencias, cumplimiento)?",
    "What correct behaviour is restored, and what is the impact of the bug?":
        "¿Qué comportamiento correcto se restablece y qué impacto tiene el bug?",
    "What decision will this spike inform?":
        "¿Qué decisión informará este spike?",
    "What dependency rules do the layers and the modules follow (quote the ones in this action's `standard` as they are and add your own; do not invent another public entry or other layers)?":
        "¿Qué reglas de dependencia siguen las capas y los módulos (cita tal cual las de `standard` de esta acción y añade las propias; no inventes otro punto público ni otras capas)?",
    "What infrastructure services does the project use? For each one in the services decision: role, engine, version, whether it is for now or for later, why (cite the brief or the rules) and which module uses it":
        "¿Qué servicios de infraestructura usa el proyecto? Por cada uno de la decisión de servicios: rol, motor, versión, si es para ahora o para después, por qué (cita el brief o las reglas) y qué módulo lo usa",
    "What is improved (readability, coupling, maintainability) without changing the behaviour?":
        "¿Qué se mejora (legibilidad, acoplamiento, mantenibilidad) sin cambiar el comportamiento?",
    "What is published, for whom and with what guarantees (environments, approval, rollback)?":
        "¿Qué se publica, para quién y con qué garantías (entornos, aprobación, reversión)?",
    "What is the infrastructure budget?":
        "¿Cuál es el presupuesto de infraestructura?",
    "What is the maintenance horizon?":
        "¿Cuál es el horizonte de mantenimiento?",
    "What kind of product is it?":
        "¿Qué tipo de producto es?",
    "What load and latency are expected (concurrent users, requests per second, acceptable response time)?":
        "¿Qué carga y qué latencia se esperan (usuarios simultáneos, peticiones por segundo, tiempo de respuesta aceptable)?",
    "What problem does it solve?":
        "¿Qué problema resuelve?",
    "What problem does the product solve, and for whom?":
        "¿Qué problema resuelve el producto y para quién?",
    "What security or robustness risk is reduced, and why does it matter?":
        "¿Qué riesgo de seguridad o robustez se reduce y por qué importa?",
    "What states do the entities have, and how do they move between them?":
        "¿Qué estados tienen las entidades y cómo transitan?",
    "Pi dashboard: end every study reply, including the first question and each interview follow-up, with a plain line “Comprehend · 0/3”. Replace 3 with the planned total and 0 with the count of completed blocks. Keep the count unchanged on follow-ups. Omit the line only if the total is unknown. On exit or after the final summary use “Comprehend · end”. The original request follows.":
        "Panel de Pi: termina cada respuesta de estudio, incluidas la primera pregunta y cada repregunta de entrevista, con una línea de texto simple «Comprehend · 0/3». Sustituye 3 por el total previsto y 0 por los bloques terminados. Mantén el recuento en las repreguntas. Omite la línea solo si desconoces el total. Al salir o tras el resumen final usa «Comprehend · end». A continuación viene el encargo original.",
    "What the person wrote when invoking this command:":
        "Lo que escribió la persona al invocar este comando:",
    "Which alternatives were rejected, and why?":
        "¿Qué alternativas se descartaron y por qué?",
    "Which assumptions do you take as true without having validated them yet?":
        "¿Qué supuestos das por ciertos y aún no has validado?",
    "Which business rules must never be broken?":
        "¿Qué reglas de negocio no se pueden romper?",
    "Which business terms does the agent need to know?":
        "¿Qué términos del negocio necesita conocer el agente?",
    "Which data is personal or sensitive?":
        "¿Qué datos son personales o sensibles?",
    "Which external services does it integrate with?":
        "¿Con qué servicios externos se integra?",
    "Which languages does the team master?":
        "¿Qué lenguajes domina el equipo?",
    "Which managed service of the platform replaces each service of the local compose?":
        "¿Qué servicio gestionado de la plataforma reemplaza a cada servicio del compose local?",
    "Which modules integrate external systems or have complex rules (they will be hexagonal)?":
        "¿Qué módulos integran sistemas externos o tienen reglas complejas (serán hexagonales)?",
    "Which platform hosts each component: the frontend, the API and each infrastructure service?":
        "¿Qué plataforma aloja cada componente: el frontend, la API y cada servicio de infraestructura?",
    "Which platform is the project deployed to?":
        "¿En qué plataforma se despliega el proyecto?",
    "Which stories must the first version cover? One per line in the format '- [ ] H001: <story>'.":
        "¿Qué historias debe cubrir la primera versión? Una por línea con el formato '- [ ] H001: <historia>'.",
    "Who are the main users?":
        "¿Quiénes son los usuarios principales?",
    "Why is this being built and what value does it bring?":
        "¿Por qué se construye esto y qué valor aporta?",
    "Why that code produces the symptom":
        "Por qué ese código produce el síntoma",
    "Why was that decision made?":
        "¿Por qué se tomó esa decisión?",
    "Will the product use AI models or agents (for example, an assistant that answers on WhatsApp)?":
        "¿El producto usará modelos de IA o agentes (por ejemplo, un asistente que responda por WhatsApp)?",
    "With CodeGraph: before editing a symbol, query codegraph_explore with its name to see its code, who calls it and what the change affects. Before fixing, check who else calls the root_cause code: the fix must not break other callers. If the run works in an isolated worktree (action.workspace_path), that worktree has no index: `.codegraph/` is not versioned and it is normal for it to be missing; do not ask the person to index it. To understand the starting code pass codegraph_explore the projectPath of the main checkout, and read in the worktree the files you change: the index does not see your changes.":
        "Con CodeGraph: antes de editar un símbolo, consulta codegraph_explore con su nombre para ver su código, quién lo llama y qué afecta el cambio. Antes de corregir, revisa quién más llama al código de root_cause: la corrección no debe romper a otros llamadores. Si el run trabaja en un worktree aislado (action.workspace_path), ese worktree no tiene índice: `.codegraph/` no se versiona y es normal que falte; no le pidas a la persona indexarlo. Para entender el código de partida pasa a codegraph_explore el projectPath del checkout principal, y lee en el worktree los archivos que cambias: el índice no ve tus cambios.",
    "With CodeGraph: before editing a symbol, query codegraph_explore with its name to see its code, who calls it and what the change affects. Check that the control reaches every caller of the sensitive function, not only the one of the finding. If the run works in an isolated worktree (action.workspace_path), that worktree has no index: `.codegraph/` is not versioned and it is normal for it to be missing; do not ask the person to index it. To understand the starting code pass codegraph_explore the projectPath of the main checkout, and read in the worktree the files you change: the index does not see your changes.":
        "Con CodeGraph: antes de editar un símbolo, consulta codegraph_explore con su nombre para ver su código, quién lo llama y qué afecta el cambio. Comprueba que el control llega a todos los llamadores de la función sensible, no solo al del hallazgo. Si el run trabaja en un worktree aislado (action.workspace_path), ese worktree no tiene índice: `.codegraph/` no se versiona y es normal que falte; no le pidas a la persona indexarlo. Para entender el código de partida pasa a codegraph_explore el projectPath del checkout principal, y lee en el worktree los archivos que cambias: el índice no ve tus cambios.",
    "With CodeGraph: before editing a symbol, query codegraph_explore with its name to see its code, who calls it and what the change affects. If the run works in an isolated worktree (action.workspace_path), that worktree has no index: `.codegraph/` is not versioned and it is normal for it to be missing; do not ask the person to index it. To understand the starting code pass codegraph_explore the projectPath of the main checkout, and read in the worktree the files you change: the index does not see your changes.":
        "Con CodeGraph: antes de editar un símbolo, consulta codegraph_explore con su nombre para ver su código, quién lo llama y qué afecta el cambio. Si el run trabaja en un worktree aislado (action.workspace_path), ese worktree no tiene índice: `.codegraph/` no se versiona y es normal que falte; no le pidas a la persona indexarlo. Para entender el código de partida pasa a codegraph_explore el projectPath del checkout principal, y lee en el worktree los archivos que cambias: el índice no ve tus cambios.",
    "With CodeGraph: before writing the spec, use codegraph_explore to locate where the feature fits (the modules and symbols it will touch and who calls them) and carry that into affected_paths.":
        "Con CodeGraph: antes de redactar la spec, usa codegraph_explore para localizar dónde encaja la funcionalidad (los módulos y símbolos que tocará y quién los llama) y llevarlo a affected_paths.",
    "With CodeGraph: for what you ask about the code use codegraph_explore, and cite each finding with its file:line. If the run works in an isolated worktree (action.workspace_path), that worktree has no index: `.codegraph/` is not versioned and it is normal for it to be missing; do not ask the person to index it. To understand the starting code pass codegraph_explore the projectPath of the main checkout, and read in the worktree the files you change: the index does not see your changes.":
        "Con CodeGraph: para lo que preguntes sobre el código usa codegraph_explore, y cita cada hallazgo con su archivo:línea. Si el run trabaja en un worktree aislado (action.workspace_path), ese worktree no tiene índice: `.codegraph/` no se versiona y es normal que falte; no le pidas a la persona indexarlo. Para entender el código de partida pasa a codegraph_explore el projectPath del checkout principal, y lee en el worktree los archivos que cambias: el índice no ve tus cambios.",
    "With CodeGraph: use codegraph_explore to find your way in the code the question touches.":
        "Con CodeGraph: usa codegraph_explore para orientarte en el código que toca la pregunta.",
    "With CodeGraph: use codegraph_explore to map the trust boundaries: the inputs (HTTP routes, CLI, queues, uploaded files), where they are validated, and who calls the sensitive functions (authentication and authorization, database queries, command execution, deserialization, cryptography, reading secrets). Cite each finding with its file:line.":
        "Con CodeGraph: usa codegraph_explore para mapear las fronteras de confianza: las entradas (rutas HTTP, CLI, colas, archivos subidos), dónde se validan, y quién llama a las funciones sensibles (autenticación y autorización, consultas a la base de datos, ejecución de comandos, deserialización, criptografía, lectura de secretos). Cita cada hallazgo con su archivo:línea.",
    "With CodeGraph: use codegraph_explore with the symbols of the symptom to follow the call path to the cause, and cite its file:line in root_cause.":
        "Con CodeGraph: usa codegraph_explore con los símbolos del síntoma para seguir el camino de llamadas hasta la causa, y cita su archivo:línea en root_cause.",
    "With CodeGraph: use codegraph_explore with the symbols to refactor to see who calls them (each caller is a behaviour the refactor must keep) and whether tests cover them; if the blast radius has no tests, add a task to cover it before changing it.":
        "Con CodeGraph: usa codegraph_explore con los símbolos a refactorizar para ver quién los llama (cada llamador es un comportamiento que el refactor debe conservar) y si hay tests que los cubran; si el radio de impacto no tiene tests, añade una tarea para cubrirlo antes de cambiarlo.",
    "With Firebase: which Firestore and Storage rule protects each collection, and how is it tested in the emulator?":
        "Con Firebase: ¿qué regla de Firestore y de Storage protege cada colección y cómo se prueba en el emulador?",
    "With Supabase: which RLS policy protects each table (who reads, who writes), and how is it tested?":
        "Con Supabase: ¿qué política RLS protege cada tabla (quién lee, quién escribe) y cómo se prueba?",
    "With a BaaS: which provider is it (Supabase or Firebase), what part of the product does it delegate to it, and what stays in server functions?":
        "Con un BaaS: ¿qué proveedor es (Supabase o Firebase), qué parte del producto le delega y qué queda en funciones de servidor?",
    "With ponytail: generate only the artifacts and resources the plan asks for; do not add services, environments or pipeline steps the plan does not name.":
        "Con ponytail: genera solo los artefactos y recursos que pide el plan; no añadas servicios, entornos ni pasos de pipeline que el plan no nombra.",
    "With ponytail: if the scope asks for it, use the ponytail-audit skill to find what is not needed (dead code, duplicates or unused layers) and carry it into scope.":
        "Con ponytail: si el alcance lo pide, usa la skill ponytail-audit para encontrar lo que sobra (código muerto, duplicado o capas sin uso) y llévalo a scope.",
    "With ponytail: in hardening the minimal change is the one that closes the whole finding, with its test; never remove or simplify a validation, an access control or an error handling to make the diff smaller. With ponytail: when the last task is done, before verifying, review the run's diff with the ponytail-review skill and fix what fails or is not needed.":
        "Con ponytail: en hardening el cambio mínimo es el que cierra el hallazgo completo, con su test; nunca quites ni simplifiques una validación, un control de acceso o un manejo de errores para que el diff sea menor. Con ponytail: al terminar la última tarea, antes de verificar, revisa el diff del run con la skill ponytail-review y corrige lo que falle o sobre.",
    "With ponytail: when the last task is done, before verifying, review the run's diff with the ponytail-review skill and fix what fails or is not needed.":
        "Con ponytail: al terminar la última tarea, antes de verificar, revisa el diff del run con la skill ponytail-review y corrige lo que falle o sobre.",
    "Without a payment method, the workflows are blocked once the included usage runs out":
        "Sin método de pago, al agotar lo incluido los workflows se bloquean",
    "Workers KV for frequently read key-value data: eventual consistency and no atomic operations; it is not Redis.":
        "Workers KV para clave-valor de lectura frecuente: consistencia eventual y sin operaciones atómicas; no es Redis.",
    "Worktree kept; everything is integrated, so you can remove it with:":
        "Worktree conservado; todo está integrado, así que puedes retirarlo con:",
    "Worktree with uncommitted changes: {workspace}":
        "Worktree con cambios sin commit: {workspace}",
    "Worktree {path} removed.":
        "Worktree {path} retirado.",
    "Worktree: {path} (branch {branch})":
        "Worktree: {path} (rama {branch})",
    "Write the bug spec following spec_template. Before writing it, locate the root cause without editing files (git blame, git log -S, a test trace or reading the code) and declare it in root_cause: file (it must exist in the repository), symbol or line, how_found and explanation; without root_cause, rapid start bugfix rejects the spec (RAPID1438). The tasks go in this order: locate and confirm the cause, reproduce with a red test that runs the root_cause code, fix the cause and check with the full suite. The baseline is taken at start, BEFORE writing the test.":
        "Redacta la especificación del bug siguiendo spec_template. Antes de redactarla localiza la causa raíz sin editar archivos (git blame, git log -S, la traza de un test o la lectura del código) y declárala en root_cause: file (debe existir en el repositorio), symbol o line, how_found y explanation; sin root_cause, rapid start bugfix rechaza la spec (RAPID1438). Las tareas van en este orden: localizar y confirmar la causa, reproducir con un test en rojo que ejecute el código de root_cause, corregir la causa y verificar con la suite completa. La baseline se toma al iniciar, ANTES de escribir el test.",
    "Write the code only in the exploration worktree, {path} (branch {branch}); keep running rapid from the person's checkout, which does not change. That code does not go to main as it is: it comes in with a run.":
        "Escribe el código solo en el worktree de la exploración, {path} (rama {branch}); sigue ejecutando rapid desde el checkout de la persona, que no cambia. Ese código no pasa a main tal cual: entra con un run.",
    "Write the deployment spec following spec_template; deploy_plan is required. Before writing it: (1) Analyze the repository with `rapid deploy recommend --json`, `rapid scan --json` and docs/DEPLOYMENT.md if it exists. (2) Analyze the code: if `codegraph.indexed` is true, use the MCP tool codegraph_explore with these questions: the server's entry point and port; the environment variables it reads (os.environ, process.env); the health path; background jobs, cron or workers; external HTTP clients and SDKs (S3, Stripe, OpenAI…); database migrations; writes to the local disk; websockets. If `codegraph.cli` is installed but there is no index, offer the person `codegraph init` once, explaining what it is for; if they say no, or without CodeGraph, answer those questions by reading the files (grep and reading). Record each finding in deploy_plan.code_facts with its file:line. The findings decide the plan: variables -> secrets_strategy; port -> Dockerfile and platform; workers or cron -> a platform that supports them (or repeat recommend with --needs long-running); local disk -> --needs local-files; websockets -> --needs websockets; native modules -> --needs native-modules; health path -> smoke_check. (3) Ask the profile first (prototype, mvp or corporate), explaining in one or two lines what each one implies (`profiles` from recommend) and which one follows from the archetype. (4) Present the 2-3 options from recommend with their reasons, their effort, their dependence on the platform and what was detected in the repository; with prototype, say whether they fit entirely in free tiers, their limits and warnings, and the date and source of each one (free tiers change: the person should confirm them). Never propose a paid service in a prototype without asking. (5) Ask the platform, the CI/CD (GitHub Actions, GitLab CI or Jenkins; name the one the repository already uses, if any) and the environments. With Jenkins on aws, azure or gcp ask whether Jenkins can give the cloud OIDC tokens: the OpenID Connect Provider plugin with an issuer the cloud can read (Jenkins reachable over HTTPS, or an alternative issuer that publishes its keys). If it can, ci_auth 'oidc' (keyless); if not, ci_auth 'store' (long-lived keys in the Jenkins credential store) and, in corporate, ci_auth_reason with the reason. GitHub Actions and GitLab CI always deploy keyless: do not include ci_auth. Ask about Terraform only if the profile allows it: prototype never has Terraform and corporate on aws, azure or gcp always does. Do not write the spec without those answers. (6) Mobile app: if recommend returns `mobile_options`, publishing the app to the stores is a separate plan from the hosting. A project with a backend and an app runs /rapid-deploy twice, once for the hosting and once for the stores: ask which one this run is for. A store plan uses platform `eas` (Expo only) or `fastlane`, iac `native`, `stores` (app-store, google-play) and as `environments` the internal, beta and production tracks: a prototype does not reach production, and mvp or corporate go through internal or beta before production. Ask the stores, the tracks, who owns the accounts (Apple Developer Program and Google Play Console; show `store_accounts` with their cost and their source), how it is signed (the EAS credentials, or the upload keystore and the App Store Connect API key as CI secrets; never in the repository) and on which runners it is built (iOS with fastlane needs macOS). Record in code_facts the bundle id or applicationId, the version and the build number, the permissions (Info.plist, AndroidManifest.xml), push notifications, deep links and the minimum OS version. rollback: halt the staged rollout on Google Play or pause the phased release on the App Store. smoke_check: the internal track build installs and opens on a device. Never run `eas build`, `eas submit`, `eas credentials` or a fastlane lane: the person or the pipeline runs them.":
        "Redacta la especificación de despliegue siguiendo spec_template; deploy_plan es obligatorio. Antes de redactarla: (1) Analiza el repositorio con `rapid deploy recommend --json`, `rapid scan --json` y docs/DEPLOYMENT.md si existe. (2) Analiza el código: si `codegraph.indexed` es true, usa la herramienta MCP codegraph_explore con estas preguntas: punto de entrada del servidor y puerto; variables de entorno que lee (os.environ, process.env); ruta de salud; jobs en segundo plano, cron o workers; clientes HTTP y SDK externos (S3, Stripe, OpenAI…); migraciones de base de datos; escrituras en el disco local; websockets. Si `codegraph.cli` es installed pero no hay índice, ofrécele a la persona una vez `codegraph init` explicando para qué sirve; si dice que no, o sin CodeGraph, responde esas preguntas leyendo los archivos (grep y lectura). Registra cada hallazgo en deploy_plan.code_facts con su archivo:línea. Los hallazgos deciden el plan: variables -> secrets_strategy; puerto -> Dockerfile y plataforma; workers o cron -> una plataforma que los admita (o repite recommend con --needs long-running); disco local -> --needs local-files; websockets -> --needs websockets; módulos nativos -> --needs native-modules; ruta de salud -> smoke_check. (3) Pregunta primero el perfil (prototype, mvp o corporate) explicando en una o dos líneas qué implica cada uno (`profiles` de recommend) y cuál sale del arquetipo. (4) Presenta las 2-3 opciones de recommend con sus razones, su esfuerzo, su dependencia de la plataforma y lo detectado en el repositorio; con prototype, di si caben enteras en capas gratuitas, sus límites y advertencias, y la fecha y fuente de cada una (las capas gratuitas cambian: que la persona las confirme). Nunca propongas un servicio de pago en un prototipo sin preguntarlo. (5) Pregunta la plataforma, el CI/CD (GitHub Actions, GitLab CI o Jenkins; nómbralos si el repositorio ya usa uno) y los entornos. Con Jenkins en aws, azure o gcp pregunta si Jenkins puede dar a la nube tokens OIDC: el plugin OpenID Connect Provider con un emisor que la nube pueda leer (Jenkins por HTTPS accesible, o un emisor alternativo que publique sus claves). Si puede, ci_auth 'oidc' (sin claves); si no, ci_auth 'store' (claves de larga duración en el almacén de credenciales de Jenkins) y, en corporate, ci_auth_reason con el motivo. GitHub Actions y GitLab CI despliegan siempre sin claves: no lleves ci_auth. Pregunta por Terraform solo si el perfil lo admite: prototype nunca lleva Terraform y corporate en aws, azure o gcp siempre. No redactes la spec sin esas respuestas. (6) App móvil: si recommend trae `mobile_options`, publicar la app en las tiendas es un plan aparte del hosting. Un proyecto con backend y app ejecuta /rapid-deploy dos veces, una para el hosting y otra para las tiendas: pregunta cuál toca en este run. Un plan de tiendas usa platform `eas` (solo Expo) o `fastlane`, iac `native`, `stores` (app-store, google-play) y como `environments` las pistas internal, beta y production: un prototype no llega a production, y mvp o corporate llevan internal o beta antes de production. Pregunta las tiendas, las pistas, quién es dueño de las cuentas (Apple Developer Program y Google Play Console; muestra `store_accounts` con su coste y su fuente), cómo se firma (las credenciales de EAS, o el keystore de subida y la clave de la API de App Store Connect como secretos del CI; nunca en el repositorio) y en qué runners se construye (iOS con fastlane necesita macOS). Registra en code_facts el bundle id o applicationId, la versión y el número de build, los permisos (Info.plist, AndroidManifest.xml), las notificaciones push, los deep links y la versión mínima del sistema. rollback: detener el despliegue por fases en Google Play o pausar la publicación por fases en la App Store. smoke_check: el build de la pista internal se instala y abre en un dispositivo. Nunca ejecutes `eas build`, `eas submit`, `eas credentials` ni una lane de fastlane: los ejecutan la persona o el pipeline.",
    "Write the hardening spec following spec_template. The hardening mode raises the risk to high: the contract will require an isolated workspace and human review. Add tags (security, auth, migration...) if they apply. findings is a persistent field of the spec: record each finding with id, title, cwe (CWE-<n>), a complete cvss_v4_vector (CVSS v4.0, CVSS:4.0/ and all the base metrics), a severity consistent with that vector and a standard_ref that matches a citation in .rapid-os/standards/security.md. Each finding must have an acceptance criterion in acceptance_criteria that cites its id or CWE, and then task evidence. Do not accept a spec without findings.":
        "Redacta la especificación de endurecimiento siguiendo spec_template. El modo hardening eleva el riesgo a high: el contrato exigirá un workspace aislado y revisión humana. Añade tags (security, auth, migration...) si aplican. findings es un campo persistente de la spec: registra cada hallazgo con id, title, cwe (CWE-<n>), cvss_v4_vector completo (CVSS v4.0, CVSS:4.0/ y todas las métricas base), severity coherente con ese vector y standard_ref que coincida con una cita de .rapid-os/standards/security.md. Cada hallazgo debe tener un criterio de aceptación en acceptance_criteria que cite su id o CWE y luego evidencia de tarea. No aceptes una spec sin findings.",
    "Write the refactor spec following spec_template. The baseline is required: it is the no-regression reference.":
        "Redacta la especificación del refactor siguiendo spec_template. La baseline es obligatoria: es la referencia de no regresión.",
    "Write the spec following spec_template, with atomic tasks, and pass it through stdin to `rapid start <mode> --spec-file -`.":
        "Redacta la especificación siguiendo spec_template, con tareas atómicas, y pásala por stdin a `rapid start <modo> --spec-file -`.",
    "Write the spec from this exploration: the problem comes from the hypothesis, the acceptance criteria from the conclusion and the decisions, and the debt and the open questions are tasks or risks the spec must cover or rule out with the person. Do not repeat the dead ends.":
        "Escribe la spec a partir de esta exploración: el problema sale de la hipótesis, los criterios de aceptación de la conclusión y las decisiones, y la deuda y las preguntas abiertas son tareas o riesgos que la spec debe cubrir o descartar con la persona. No repitas los callejones sin salida.",
    "Write the spike spec following spec_template. A spike has no required tests or baseline: the evidence is attached with rapid attach.":
        "Redacta la especificación del spike siguiendo spec_template. Un spike no tiene tests obligatorios ni baseline: la evidencia se adjunta con rapid attach.",
    "Write the test command (or Enter to skip): ":
        "Escribe el comando de test (o Enter para omitir): ",
    "Write {value} (two empty lines to finish):":
        "Escribe {value} (dos líneas vacías para terminar):",
    "Written":
        "Escrito",
    "Yes for the App Store: the iOS build runs on a macOS runner.":
        "Sí para la App Store: el build de iOS corre en un runner macOS.",
    "You are not in a project: the .rapid-os of this directory is the Rapid OS installation ({RAPID_HOME}). Go to your project's folder to diagnose it.":
        "No estás en un proyecto: el .rapid-os de este directorio es la instalación de Rapid OS ({RAPID_HOME}). Entra en la carpeta de tu proyecto para diagnosticarlo.",
    "You are working in a **Rapid OS** environment. You must STRICTLY follow the rule files in `.rapid-os/standards/`.\n\n":
        "Estás trabajando en un entorno **Rapid OS**. Debes obedecer ESTRICTAMENTE los archivos de normas en `.rapid-os/standards/`.\n\n",
    "You did not write anything.":
        "No escribiste nada.",
    "You have access to specialized tools: {skills_list}. Use them if needed.\n":
        "Tienes acceso a herramientas especializadas: {skills_list}. Úsalas si es necesario.\n",
    "You need Node.js (npx) to install remote skills.":
        "Necesitas Node.js (npx) para instalar skills remotas.",
    "Your own server with Dokploy: you maintain and update it.":
        "Un servidor propio con Dokploy: tú lo mantienes y lo actualizas.",
    "`HEALTHCHECK` is missing":
        "falta `HEALTHCHECK`",
    "`environment:` with required reviewers":
        "`environment:` con revisores obligatorios",
    "`platform :{platform}` is missing ({store})":
        "falta `platform :{platform}` ({store})",
    "`rapid check --gate {gate_id}` (configure the test command first)":
        "`rapid check --gate {gate_id}` (antes configura el comando de test)",
    "`standard` is the structure .rapid-os/standards/architecture.md will set when the onboarding finishes (it does not exist yet). Quote its folders, its public entry point (`public_entry`), its layers and its dependency rules as they are; do not invent another public entry point or other layers. The product's own rules are added, they do not replace these.":
        "`standard` es la estructura que fijará .rapid-os/standards/architecture.md al terminar (aún no existe). Cita sus carpetas, su punto público (`public_entry`), sus capas y sus reglas de dependencia tal cual; no inventes otro punto público ni otras capas. Las reglas propias del producto se añaden, no sustituyen.",
    "`{pattern}` is missing from .gitignore":
        "falta `{pattern}` en .gitignore",
    "a GitHub token":
        "un token de GitHub",
    "a Google service account key":
        "una clave de cuenta de servicio de Google",
    "a Google service account key (activate-service-account, --key-file or credentials_json)":
        "una clave de cuenta de servicio de Google (activate-service-account, --key-file o credentials_json)",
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
    "a Slack token":
        "un token de Slack",
    "a backend in the same application is wanted":
        "se quiere un backend en la misma aplicación",
    "a backend with complex business logic is wanted":
        "se quiere un backend con lógica de negocio compleja",
    "a backend with long-running logic or its own persistent connections is needed":
        "se necesita un backend con lógica de larga duración o conexiones persistentes propias",
    "a corporate deployment needs a CI/CD pipeline (github-actions, gitlab-ci or jenkins).":
        "un despliegue corporate necesita un pipeline de CI/CD (github-actions, gitlab-ci o jenkins).",
    "a corporate deployment on {platform} needs iac 'terraform'.":
        "un despliegue corporate en {platform} necesita iac 'terraform'.",
    "a corporate deployment with Jenkins uses ci_auth 'oidc' (tokens from the OpenID Connect Provider plugin, without keys), or ci_auth 'store' with ci_auth_reason: why the cloud cannot read the Jenkins issuer.":
        "un despliegue corporate con Jenkins usa ci_auth 'oidc' (tokens del plugin OpenID Connect Provider, sin claves), o ci_auth 'store' con ci_auth_reason: por qué la nube no puede leer el emisor de Jenkins.",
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
    "a job with `environment: production` (with required reviewers in GitHub)":
        "un job con `environment: production` (con revisores obligatorios en GitHub)",
    "a minimal binary without a managed runtime is needed":
        "se necesita un binario mínimo sin runtime administrado",
    "a new chat":
        "un chat nuevo",
    "a new conversation":
        "una conversación nueva",
    "a new conversation (`/clear` or `/new`)":
        "una conversación nueva (`/clear` o `/new`)",
    "a private key":
        "una clave privada",
    "a production job with `when: manual`":
        "un job de producción con `when: manual`",
    "a prototype does not go to production in the stores: use the internal or beta track, or change the profile to 'mvp' or 'corporate'.":
        "un prototipo no sale a producción en las tiendas: usa la pista internal o beta, o cambia el perfil a 'mvp' o 'corporate'.",
    "a prototype has no Terraform: use iac 'native' (the platform's file) or 'none', or change the profile to 'mvp' or 'corporate'.":
        "un prototipo no lleva Terraform: usa iac 'native' (el archivo de la plataforma) o 'none', o cambia el perfil a 'mvp' o 'corporate'.",
    "a single codebase for iOS and Android":
        "una sola base de código para iOS y Android",
    "a single codebase for iOS and Android with the same interface on both":
        "una sola base de código para iOS y Android con la misma interfaz en las dos",
    "a store deployment uses iac 'native': the configuration is the {platform} file (eas.json or the Fastfile), without Terraform.":
        "un despliegue a tiendas usa iac 'native': la configuración es el archivo de {platform} (eas.json o el Fastfile), sin Terraform.",
    "a store deployment with {platform} needs stores ({stores}): which stores the app goes to.":
        "un despliegue a tiendas con {platform} necesita stores ({stores}): a qué tiendas se sube la app.",
    "accepted as they are by {value} ({evidence_id})":
        "aceptados como están por {value} ({evidence_id})",
    "actions pinned by SHA":
        "acciones fijadas por SHA",
    "aliases must be an object that maps each prefix to a folder.":
        "aliases debe ser un objeto que asigna a cada prefijo una carpeta.",
    "allows `rapid finish`":
        "permite `rapid finish`",
    "allows `rapid finish` once every pending human gate is approved":
        "permite `rapid finish` cuando estén aprobados todos los gates humanos pendientes",
    "an AWS access key":
        "una clave de acceso de AWS",
    "an AWS access key (AWS_SECRET_ACCESS_KEY)":
        "una clave de acceso de AWS (AWS_SECRET_ACCESS_KEY)",
    "an Android-only app that uses everything the platform offers":
        "una app solo para Android que aprovecha todo lo que ofrece la plataforma",
    "an Azure client secret (AZURE_CLIENT_SECRET or az login with a password)":
        "un secreto de cliente de Azure (AZURE_CLIENT_SECRET o az login con contraseña)",
    "an `input` step":
        "un paso `input`",
    "an `input` step before production":
        "un paso `input` antes de producción",
    "an iPhone and iPad only app that uses everything the platform offers":
        "una app solo para iPhone y iPad que aprovecha todo lo que ofrece la plataforma",
    "another command":
        "otro comando",
    "applications served as static files":
        "aplicaciones servidas como archivos estáticos",
    "artifacts":
        "artefactos",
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
    "build and record with rapid note":
        "construye y registra con rapid note",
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
    "ci_auth is only used with ci 'jenkins' on {platforms}: GitHub Actions and GitLab CI/CD always deploy without keys (OIDC).":
        "ci_auth solo se usa con ci 'jenkins' en {platforms}: GitHub Actions y GitLab CI/CD despliegan siempre sin claves (OIDC).",
    "ci_auth_reason is only used with ci_auth 'store': it explains why Jenkins keeps cloud keys.":
        "ci_auth_reason solo se usa con ci_auth 'store': explica por qué Jenkins guarda claves de la nube.",
    "code that wants to be able to move to Node.js, Bun or Deno":
        "código que quiere poder moverse a Node.js, Bun o Deno",
    "codegraph (pinned version {version}; CLI: {cli_state}{value})":
        "codegraph (versión fijada {version}; CLI: {cli_state}{value})",
    "content, marketing and blog sites":
        "sitios de contenido, marketing y blogs",
    "cvss_v4_vector must start with CVSS:4.0/":
        "cvss_v4_vector debe empezar por CVSS:4.0/",
    "cwe must have the format CWE-<n>":
        "cwe debe tener el formato CWE-<n>",
    "dashboards and interactive applications behind a sign-in":
        "paneles y aplicaciones interactivas tras un inicio de sesión",
    "default":
        "por defecto",
    "deploy":
        "desplegar",
    "deploy_plan is not valid: {exc}. Shape: {shape}.":
        "deploy_plan no es válido: {exc}. Forma: {shape}.",
    "deploy_plan.platform '{platform}' is not a Rapid OS platform. Available: {platforms}.":
        "deploy_plan.platform '{platform}' no es una plataforma de Rapid OS. Disponibles: {platforms}.",
    "deployment with adapters (Node, static, Vercel, Cloudflare, Netlify)":
        "despliegue con adaptadores (Node, estático, Vercel, Cloudflare, Netlify)",
    "developer portals":
        "portales para desarrolladores",
    "direct access to Apple's APIs without an intermediate layer":
        "acceso directo a las APIs de Apple sin una capa intermedia",
    "direct access to the Android APIs and Jetpack without an intermediate layer":
        "acceso directo a las APIs de Android y a Jetpack sin una capa intermedia",
    "docker is installed but its daemon does not answer.":
        "docker está instalado pero su daemon no responde.",
    "docs/DEPLOYMENT.md describes the deployment, the secrets and the rollback":
        "docs/DEPLOYMENT.md describe el despliegue, los secretos y la reversión",
    "documentation sites":
        "sitios de documentación",
    "documents and collections in Firestore (not tables); no joins, so the data is modeled around the queries":
        "documentos y colecciones en Firestore (no tablas); sin joins, así que los datos se modelan según las consultas",
    "does not apply":
        "no aplica",
    "does not apply to the server, the provider manages it; locally `supabase start` recommends at least 7 GB of RAM for all the services":
        "no aplica al servidor, lo gestiona el proveedor; en local `supabase start` recomienda al menos 7 GB de RAM para todos los servicios",
    "does not apply to the server, the provider manages it; locally the Emulator Suite runs":
        "no aplica al servidor, lo gestiona el proveedor; en local corre el Emulator Suite",
    "does not build a {stack} app":
        "no construye una app {stack}",
    "does not host static files":
        "no aloja archivos estáticos",
    "does not run {label} ({languages})":
        "no ejecuta {label} ({languages})",
    "does not support: {needs}":
        "no admite: {needs}",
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
    "each restricted_imports needs provider, scope, libraries, allowed_layers and allowed_files.":
        "cada restricted_imports necesita provider, scope, libraries, allowed_layers y allowed_files.",
    "eas.json with build and submit profiles; EAS builds and uploads, without your own runner.":
        "eas.json con perfiles de build y de submit; EAS construye y sube, sin runner propio.",
    "eas.json: builds and submit per track":
        "eas.json: builds y submit por pista",
    "edge APIs on Cloudflare Workers":
        "APIs en el edge sobre Cloudflare Workers",
    "edited by the person":
        "editado por la persona",
    "edited by the person (or not written by Rapid OS)":
        "editado por la persona (o no lo escribió Rapid OS)",
    "empty":
        "vacío",
    "enterprise APIs in organizations with a Microsoft ecosystem":
        "APIs empresariales en organizaciones con ecosistema Microsoft",
    "enterprise systems with large teams":
        "sistemas empresariales con equipos grandes",
    "environment variable {variable}":
        "variable de entorno {variable}",
    "evidence":
        "evidencia",
    "existing repositories without a catalog match":
        "repositorios existentes sin coincidencia en el catálogo",
    "exited with {code}":
        "salió con {code}",
    "fails without the implementation":
        "falla sin la implementación",
    "fails without the implementation (it does not load: it tests new code)":
        "falla sin la implementación (no carga: prueba código nuevo)",
    "fast: native code and system frameworks":
        "rápido: código nativo y frameworks del sistema",
    "fast: native, and with Baseline Profiles startup avoids interpretation and JIT compilation":
        "rápido: nativo, y con Baseline Profiles el arranque evita la interpretación y la compilación JIT",
    "fine-grained cost control with many reads is needed":
        "se necesita un control fino del costo con muchas lecturas",
    "firebase.json and `firebase deploy`.":
        "firebase.json y `firebase deploy`.",
    "first-class TypeScript; new projects turn on strict mode":
        "TypeScript de primera clase; los proyectos nuevos activan el modo estricto",
    "first-class TypeScript; the RPC shares the API types with the client":
        "TypeScript de primera clase; el RPC comparte los tipos de la API con el cliente",
    "fits entirely in free tiers ({providers})":
        "cabe entera en capas gratuitas ({providers})",
    "fix":
        "arreglar",
    "free tier: {coverage}":
        "capa gratuita: {coverage}",
    "free tier: {service}: {limits}":
        "capa gratuita: {service}: {limits}",
    "full: every Android and Jetpack API, without a bridge":
        "total: todas las APIs de Android y de Jetpack, sin puente",
    "full: every Apple API, without a bridge":
        "total: todas las APIs de Apple, sin puente",
    "generated by an earlier version of Rapid OS, not changed by the person":
        "generado por una versión anterior de Rapid OS, sin cambios de la persona",
    "git blame | git log -S | test trace | reading the code":
        "git blame | git log -S | traza del test | lectura del código",
    "git does not trust this folder (dubious ownership). Run: {value}":
        "git no confía en esta carpeta (dubious ownership). Ejecuta: {value}",
    "git init failed":
        "git init falló",
    "git is not on the PATH or the workspace is not a repository.":
        "git no está en el PATH o el workspace no es un repositorio.",
    "git symbolic-ref HEAD failed":
        "git symbolic-ref HEAD falló",
    "good: the Dart code arrives compiled to machine code, with no interpreter at startup":
        "bueno: el código Dart llega compilado a código máquina, sin intérprete al arrancar",
    "goroutines and channels: communicate to share memory, do not share memory to communicate":
        "goroutines y canales: comunicar para compartir memoria, no compartir memoria para comunicar",
    "harden":
        "endurecer",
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
    "iOS on macOS":
        "iOS en macOS",
    "iOS without `app_store_connect_api_key`: the API key goes in environment variables":
        "iOS sin `app_store_connect_api_key`: la clave de la API va en variables de entorno",
    "iPhone and iPad only (and the other Apple platforms); Xcode 27 supports iOS 15 to 27 as the minimum version":
        "solo iPhone y iPad (y las demás plataformas de Apple); Xcode 27 admite iOS 15 a 27 como versión mínima",
    "iac 'terraform' is only available for {platforms}; '{platform}' deploys with its own file (iac 'native').":
        "iac 'terraform' solo está disponible para {platforms}; '{platform}' se despliega con su propio archivo (iac 'native').",
    "id must be a short identifier (letters, numbers, dot, hyphen or underscore)":
        "id debe ser un identificador corto (letras, números, punto, guion o guion bajo)",
    "indexed":
        "indexado",
    "intensive compute behind an API":
        "cómputo intensivo detrás de una API",
    "interactive interfaces with a gentle learning curve":
        "interfaces interactivas con una curva de aprendizaje suave",
    "interfaces served as static files":
        "interfaces que se sirven como archivos estáticos",
    "interfaces with complex forms":
        "interfaces con formularios complejos",
    "invalid CVSS v4.0 vector near {part}":
        "vector CVSS v4.0 inválido cerca de {part}",
    "invalid architecture.json: it cannot be read as JSON ({exc}).":
        "architecture.json inválido: no se puede leer como JSON ({exc}).",
    "is still pending":
        "sigue pendiente",
    "it could not be checked":
        "no se pudo comprobar",
    "it needs bundle, the Fastfile and Gemfile.lock (bundle install) in the app.":
        "hace falta bundle, el Fastfile y Gemfile.lock (bundle install) en la app.",
    "it needs npx, and expo installed in the app (npm ci).":
        "hace falta npx y expo instalado en la app (npm ci).",
    "it needs npx, and wrangler in the project's dependencies.":
        "hace falta npx y wrangler en las dependencias del proyecto.",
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
    "line {line}":
        "línea {line}",
    "line {number}: a signing password written in the file":
        "línea {number}: contraseña de firma escrita en el archivo",
    "line {number}: looks like {label}":
        "línea {number}: parece {label}",
    "line {number}: {label}":
        "línea {number}: {label}",
    "line {number}: {placeholder}":
        "línea {number}: {placeholder}",
    "long-lived persistent connections are needed":
        "se necesitan conexiones persistentes de larga duración",
    "long-lived persistent connections are needed without Octane":
        "se necesitan conexiones persistentes de larga duración sin Octane",
    "long-running processes, workers or cron in the same service":
        "procesos largos, workers o cron en el mismo servicio",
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
    "manages every service of the project: {services}":
        "gestiona todos los servicios del proyecto: {services}",
    "manual production approval":
        "aprobación manual de producción",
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
    "merge and delete {path}":
        "integra y borra {path}",
    "minimal startup and low memory without a native image are needed":
        "se necesita arranque mínimo y poca memoria sin imagen nativa",
    "missing {path}":
        "falta {path}",
    "mobile and web apps with document-shaped data and real-time sync":
        "apps móviles y web con datos en forma de documentos y sincronización en tiempo real",
    "mobile-build and mobile-release":
        "mobile-build y mobile-release",
    "modular monoliths in TypeScript":
        "monolitos modulares en TypeScript",
    "modular monoliths with Spring Modulith":
        "monolitos modulares con Spring Modulith",
    "monoliths with server-rendered templates (covers frontend and backend)":
        "monolitos con plantillas de servidor (cubre frontend y backend)",
    "monoliths with server-rendered views (covers frontend and backend)":
        "monolitos con vistas de servidor (cubre frontend y backend)",
    "must be a JSON object.":
        "debe ser un objeto JSON.",
    "native dependencies (compiled binaries) in the runtime":
        "dependencias nativas (binarios compilados) en el runtime",
    "native: Jetpack Compose, the recommended toolkit for the Android interface":
        "nativa: Jetpack Compose, el kit recomendado para la interfaz de Android",
    "native: SwiftUI draws with the system components":
        "nativa: SwiftUI dibuja con los componentes del sistema",
    "network services with many concurrent connections":
        "servicios de red con muchas conexiones concurrentes",
    "no <<…>> placeholders":
        "sin marcadores <<…>>",
    "no confirmation was received":
        "no se recibió la confirmación",
    "no layer":
        "ninguna",
    "no pending .new files":
        "sin .new pendientes",
    "no plain-text secrets":
        "sin secretos en claro",
    "no test summary":
        "sin resumen de tests",
    "no timebox":
        "sin timebox",
    "no: App Store guideline 2.5.2 forbids downloading code that adds or changes features; each change goes through review":
        "no: la guía 2.5.2 de la App Store prohíbe descargar código que añada o cambie funcionalidades; cada cambio pasa por la revisión",
    "none":
        "ninguno",
    "not a JSON object":
        "no es un objeto JSON",
    "not checked yet (rapid check --gate gate.tests)":
        "sin comprobar todavía (rapid check --gate gate.tests)",
    "not valid JSON: {exc}":
        "no es JSON válido: {exc}",
    "not valid TOML: {exc}":
        "no es TOML válido: {exc}",
    "one event loop per isolate with async/await; heavy work goes to another isolate, which shares no memory and communicates through messages":
        "un event loop por isolate con async/await; el trabajo pesado va a otro isolate, que no comparte memoria y se comunica por mensajes",
    "one worker per request with PHP-FPM; Octane (FrankenPHP, Swoole, RoadRunner) keeps workers in memory":
        "un worker por petición con PHP-FPM; Octane (FrankenPHP, Swoole, RoadRunner) mantiene workers en memoria",
    "optional TypeScript that create-vue offers when creating the project":
        "TypeScript opcional que create-vue ofrece al crear el proyecto",
    "pages that must load fast with little JavaScript":
        "páginas que deben cargar rápido con poco JavaScript",
    "partial free tier: missing {uncovered}":
        "capa gratuita parcial: falta {uncovered}",
    "pending · last evidence: {last_evidence_result}":
        "pending · última evidencia: {last_evidence_result}",
    "persistent WebSocket connections":
        "conexiones WebSocket persistentes",
    "pgx is the PostgreSQL driver and sqlc generates typed code from the SQL. Migrations with goose (`GOOSE_DRIVER` and `GOOSE_DBSTRING` give the engine and the connection); golang-migrate is the alternative.":
        "pgx es el driver de PostgreSQL y sqlc genera código con tipos desde el SQL. Migraciones con goose (`GOOSE_DRIVER` y `GOOSE_DBSTRING` dan el motor y la conexión); golang-migrate es la alternativa.",
    "plugins from pub.dev and from the Flutter team; your own native code goes in a plugin or through platform channels in Swift and Kotlin":
        "plugins de pub.dev y del equipo de Flutter; el código nativo propio va en un plugin o por platform channels en Swift y Kotlin",
    "ponytail  (bundled copy, commit {value})":
        "ponytail  (copia incluida, commit {value})",
    "ponytail for {harness_id} was installed by an earlier version of Rapid OS and differs from the current copy (commit {value}).":
        "ponytail para {harness_id} lo instaló una versión anterior de Rapid OS y difiere de la copia actual (commit {value}).",
    "ponytail installed. Run 'rapid setup finish' to refresh other configured projects.":
        "ponytail instalado. Ejecuta 'rapid setup finish' para actualizar los demás proyectos configurados.",
    "production deploys without a manual approval: missing {approval}":
        "producción se despliega sin aprobación manual: falta {approval}",
    "production in the stores needs a test track first: add internal or beta.":
        "producción en las tiendas necesita antes una pista de prueba: añade internal o beta.",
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
    "rapid deploy verify in the run's workspace":
        "rapid deploy verify en el workspace del run",
    "rapid deploy verify passes without FAIL":
        "rapid deploy verify pasa sin FAIL",
    "rapid finish does not give PASS: gate.architecture fails on the final state of the run ({count} new problem(s)); the run stays open.":
        "rapid finish no da PASS: gate.architecture falla sobre el estado final del run ({count} problema(s) nuevo(s)); el run sigue abierto.",
    "rapid finish does not give PASS: {reason}":
        "rapid finish no da PASS: {reason}",
    "rapid prototype graduate moves this project to mvp: governed runs with tests and human approval. The architecture stays layered (now checked by gate.architecture), coding-rules.md and security.md are regenerated (copies in .rapid-os/backups/) and the skipped documents are asked for again.":
        "rapid prototype graduate pasa este proyecto a mvp: runs gobernados con tests y aprobación humana. La arquitectura sigue por capas (ahora la comprueba gate.architecture), coding-rules.md y security.md se regeneran (copias en .rapid-os/backups/) y los documentos omitidos se piden de nuevo.",
    "rapid prototype summary, rapid explore end --outcome validated|refuted|open (or rapid explore extend <duration>)":
        "rapid prototype summary, rapid explore end --outcome validated|refuted|open (o rapid explore extend <duración>)",
    "read without AST: syntax newer than the Python of Rapid OS (3.{minor})":
        "leído sin AST: sintaxis más nueva que el Python de Rapid OS (3.{minor})",
    "refactor":
        "refactorizar",
    "relational: tables, foreign keys, transactions and SQL on Postgres; the schema evolves through migrations":
        "relacional: tablas, claves foráneas, transacciones y SQL sobre Postgres; el esquema evoluciona por migraciones",
    "render.yaml or the dashboard; it builds from git or from a Dockerfile.":
        "render.yaml o el panel; construye desde git o desde un Dockerfile.",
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
    "runs the Dockerfile the repository already has":
        "ejecuta el Dockerfile que ya tiene el repositorio",
    "schema_version must be {version}.":
        "schema_version debe ser {version}.",
    "services deployed to Azure or in containers":
        "servicios que se despliegan en Azure o en contenedores",
    "services with strict latency and memory requirements":
        "servicios con requisitos estrictos de latencia y memoria",
    "severity does not match the CVSS v4.0 score {score:.1f} of the vector: expected {expected}, received {value}":
        "severity no corresponde a la puntuación CVSS v4.0 {score:.1f} del vector: esperada {expected}, recibida {value}",
    "shared cannot import any layer (here, '{layer}')":
        "shared no puede importar ninguna capa (aquí, '{layer}')",
    "shared cannot import any module (here, '{module}')":
        "shared no puede importar ningún módulo (aquí, '{module}')",
    "signing material outside git":
        "material de firma fuera de git",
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
    "standard_ref «{reference}» is not a citation of {value}. standard_ref is a single citation, written as it appears in security.md (an item between brackets).":
        "standard_ref «{reference}» no es una cita de {value}. standard_ref es una sola cita, escrita tal como aparece en security.md (un elemento entre corchetes).",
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
    "stays as it was":
        "sigue como estaba",
    "store uploads with a manual approval":
        "subidas a las tiendas con aprobación manual",
    "stores is only used with a store platform ({platforms}); '{platform}' hosts servers or files.":
        "stores solo se usa con una plataforma de tiendas ({platforms}); '{platform}' aloja servidores o archivos.",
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
    "terraform plan is reviewed by the person with their credentials":
        "terraform plan lo revisa la persona con sus credenciales",
    "the API needs a persistent process, RabbitMQ or Kafka":
        "la API necesita un proceso persistente, RabbitMQ o Kafka",
    "the Edge Functions can have cold starts; the database and the data API do not depend on them":
        "las Edge Functions pueden tener arranque en frío; la base de datos y la API de datos no dependen de él",
    "the Google Play service account key is read from a file: use `json_key_data: ENV[...]`":
        "la clave de la cuenta de servicio de Google Play se lee de un archivo: usa `json_key_data: ENV[...]`",
    "the __init__.py of the module '{module}' can only re-export its {public_entry}":
        "el __init__.py del módulo '{module}' solo puede reexportar su {public_entry}",
    "the `preview` build profile with `distribution: internal` is missing":
        "falta el perfil de build `preview` con `distribution: internal`",
    "the `production` build profile is missing":
        "falta el perfil de build `production`",
    "the `{platform} {lane}` lane is missing":
        "falta la lane `{platform} {lane}`",
    "the `{track}` submit profile does not name the Google Play track (`track`)":
        "el perfil de submit `{track}` no nombra la pista de Google Play (`track`)",
    "the `{track}` submit profile has no `{key}` ({store})":
        "el perfil de submit `{track}` no tiene `{key}` ({store})",
    "the `{track}` submit profile is missing":
        "falta el perfil de submit `{track}`",
    "the app depends mostly on native APIs that have no Expo or community module":
        "la app depende sobre todo de APIs nativas que no tienen módulo de Expo ni de la comunidad",
    "the app must also ship on Android with a single team: Expo or Flutter share the code":
        "la app debe salir también en Android con un solo equipo: Expo o Flutter comparten el código",
    "the app must also ship on iOS with a single team: Expo or Flutter share the code":
        "la app debe salir también en iOS con un solo equipo: Expo o Flutter comparten el código",
    "the application is highly interactive with a lot of client-side state":
        "la aplicación es muy interactiva y con mucho estado en el cliente",
    "the approval did not store the tree that was approved (or its snapshot cannot be read)":
        "la aprobación no guardó el árbol que se aprobó (o su snapshot no se puede leer)",
    "the backend":
        "el backend",
    "the code changed since it was approved: {value}":
        "el código cambió desde que se aprobó: {value}",
    "the commit and merge were not confirmed":
        "no se confirmó el commit y merge",
    "the commit or the merge failed":
        "falló el commit o el merge",
    "the commit {value}":
        "el commit {value}",
    "the data lives in MongoDB or Redis":
        "los datos viven en MongoDB o Redis",
    "the data model is nested documents without relations and Firestore is preferred":
        "el modelo de datos es de documentos anidados sin relaciones y se prefiere Firestore",
    "the deadline is short and the team does not know Rust":
        "el plazo es corto y el equipo no conoce Rust",
    "the docker daemon uses Windows containers; the Dockerfile is for Linux.":
        "el daemon de docker usa contenedores Windows; el Dockerfile es de Linux.",
    "the environments of a store deployment are tracks ({tracks}); {unknown} is not one.":
        "los entornos de un despliegue a tiendas son pistas ({tracks}); {unknown} no lo es.",
    "the final image runs as root (`USER {user}`)":
        "la imagen final corre como root (`USER {user}`)",
    "the final image runs as root: `USER` with an unprivileged user is missing":
        "la imagen final corre como root: falta `USER` con un usuario sin privilegios",
    "the fix does not touch the declared cause":
        "el arreglo no toca la causa declarada",
    "the job '{name}' builds iOS outside macOS: it needs a macOS runner or agent":
        "el job '{name}' construye iOS fuera de macOS: necesita un runner o agente macOS",
    "the job '{name}' uploads to the stores without a manual approval: missing {approval}":
        "el job '{name}' sube a las tiendas sin aprobación manual: falta {approval}",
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
    "the person":
        "la persona",
    "the product is an interactive application":
        "el producto es una aplicación interactiva",
    "the project has no backend or database":
        "el proyecto no tiene backend ni base de datos",
    "the project's language":
        "el lenguaje del proyecto",
    "the project's test_command":
        "el test_command del proyecto",
    "the repository already has configuration for this platform: it is reused":
        "el repositorio ya tiene configuración para esta plataforma: se reutiliza",
    "the same as this version's, it only lacks the Rapid OS mark":
        "igual al de esta versión, solo le falta la marca de Rapid OS",
    "the server-rendered frontend":
        "el frontend con renderizado en servidor",
    "the starting tree":
        "el árbol del inicio",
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
    "the tests fail without the implementation":
        "los tests fallan sin la implementación",
    "the tests fail without the implementation (the runner does not say which)":
        "los tests fallan sin la implementación (el runner no dice cuál)",
    "the tests show the change ({evidence_id})":
        "los tests demuestran el cambio ({evidence_id})",
    "the vector must include every CVSS v4.0 base metric, in order":
        "el vector debe incluir, en orden, todas las métricas base CVSS v4.0",
    "the way out is standard Postgres; self-hosting with Docker does not include branches, managed backups or PITR and support comes from the community":
        "la salida es Postgres estándar; el autoalojamiento con Docker no incluye ramas, copias gestionadas ni PITR y el soporte es de la comunidad",
    "the {provider} SDK is only imported from the {allowed_layers_list} layer of a feature or from the single client of shared ({files}), not from {where}":
        "el SDK de {provider} solo se importa desde la capa {allowed_layers_list} de una funcionalidad o desde el cliente único de shared ({files}), no desde {where}",
    "there are no official over-the-air updates: each code change ships as a new version in the stores":
        "no hay actualizaciones por aire oficiales: cada cambio de código sale como versión nueva en las tiendas",
    "there are no over-the-air updates: Google Play in-app updates only invite installing the new version from the store":
        "no hay actualizaciones por aire: las actualizaciones in-app de Google Play solo invitan a instalar la versión nueva de la tienda",
    "there are tests that do not prove the change":
        "hay tests que no demuestran el cambio",
    "this app":
        "esta app",
    "this file":
        "este archivo",
    "timebox expired":
        "timebox vencido",
    "took longer than {timeout} s":
        "superó {timeout} s",
    "up to date":
        "al día",
    "user configuration: {path}":
        "configuración de usuario: {path}",
    "valid TOML":
        "TOML válido",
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
    "without a starting commit the run's diff cannot be read":
        "sin commit de partida no se puede leer el diff del run",
    "without the Rapid OS mark (a version earlier than 3.2.0rc5, or written by the person)":
        "sin la marca de Rapid OS (versión anterior a 3.2.0rc5, o lo escribió la persona)",
    "wrangler.toml and `wrangler deploy`, or the Pages git integration.":
        "wrangler.toml y `wrangler deploy`, o la integración con git de Pages.",
    "writes files to the local disk and expects to find them later":
        "escribe archivos en el disco local y espera encontrarlos después",
    "written by an earlier version of Rapid OS, not changed by the person":
        "escrito por una versión anterior de Rapid OS, sin cambios de la persona",
    "{ARCHITECTURE_CODE} invalid architecture.json: {message}":
        "{ARCHITECTURE_CODE} architecture.json inválido: {message}",
    "{EXTRA_REQUEST_CODE} An extras subcommand is required (list, install, remove, use).":
        "{EXTRA_REQUEST_CODE} Subcomando de extras requerido (list, install, remove, use).",
    "{FINDING_CODE} A hardening spec requires at least one finding in findings.":
        "{FINDING_CODE} Una spec hardening requiere al menos un hallazgo en findings.",
    "{FINDING_CODE} Finding {label}: standard_ref cannot be validated; {value} is missing: {exc}. Run rapid init to create the security baseline.":
        "{FINDING_CODE} Hallazgo {label}: no se puede validar standard_ref; falta {value}: {exc}. Ejecuta rapid init para crear la base de seguridad.",
    "{FOREIGN_WORKTREE_CODE} This directory is in a git worktree ({toplevel}) that is not the one of a Rapid OS run. The run's state lives in the main checkout and Rapid OS creates the run's worktree next to it: run the Rapid OS commands from the main checkout, {main} (cd \"{main}\"). If the run requires an isolated workspace, Rapid OS creates it with 'rapid start --resume --worktree'; do not use the harness's worktree. This wrote nothing.":
        "{FOREIGN_WORKTREE_CODE} Este directorio está en un worktree de git ({toplevel}) que no es el de un run de Rapid OS. El estado del run vive en el checkout principal y Rapid OS crea allí al lado el worktree del run: ejecuta los comandos de Rapid OS desde el checkout principal, {main} (cd \"{main}\"). Si el run exige un workspace aislado, lo crea Rapid OS con 'rapid start --resume --worktree'; no uses el worktree del harness. Esto no escribió nada.",
    "{INPUT_ENCODING_CODE} The text from {source} is not valid UTF-8 (byte 0x{value:02x} at position {start}). Save the content as UTF-8 and send it again; Rapid OS does not store altered text.":
        "{INPUT_ENCODING_CODE} El texto de {source} no es UTF-8 válido (byte 0x{value:02x} en la posición {start}). Guarda el contenido como UTF-8 y vuelve a enviarlo; Rapid OS no guarda texto alterado.",
    "{LINE_ENDINGS_CAUSE_CODE} Likely cause: git may have changed the line endings (core.autocrlf); add .gitattributes with '{LINE_ENDINGS_RULE}'. {LINE_ENDINGS_REPAIR}":
        "{LINE_ENDINGS_CAUSE_CODE} Causa probable: git pudo cambiar los finales de línea (core.autocrlf); añade .gitattributes con '{LINE_ENDINGS_RULE}'. {LINE_ENDINGS_REPAIR}",
    "{MACOS_CODE} {needs_list} needs macOS with Xcode: its tests (swift test) and its build do not run here. Write the code here and run the tests on a Mac or on a macOS CI runner.":
        "{MACOS_CODE} {needs_list} necesita macOS con Xcode: aquí no corren sus tests (swift test) ni su compilación. Escribe el código aquí y ejecuta los tests en un Mac o en un runner de macOS del CI.",
    "{REPRODUCTION_CODE} On the baseline tree ({short}) and without the run's tests, the test command gave no test summary to count{value}, so there is nothing to compare with: it is not known whether the reproduction test fails there. The fix task is not closed. Check the log: {base_log}":
        "{REPRODUCTION_CODE} En el árbol del baseline ({short}) y sin los tests del run, el comando de tests no dio un resumen de tests que contar{value}, así que no hay con qué comparar: no se sabe si el test de reproducción falla allí. La tarea de corrección no se cierra. Revisa el log: {base_log}",
    "{REPRODUCTION_CODE} On the baseline tree ({short}) other tests fail on the baseline, not the reproduction one: {failed_tests_list} (the run's tests are {files}). The fix task is not closed. Log: {log_path}":
        "{REPRODUCTION_CODE} En el árbol del baseline ({short}) fallan otros tests en el baseline, no el de reproducción: {failed_tests_list} (los tests del run son {files}). La tarea de corrección no se cierra. Log: {log_path}",
    "{REPRODUCTION_CODE} On the baseline tree ({short}) the run's tests ({files}) make no more tests fail: {failed} failed with them and {baseline_failed} without them. The test does not reproduce the bug, so the fix task is not closed. It must run the root_cause code (if the cause is in an adapter, in infrastructure or in the database, with an integration test and the services up, not with doubles of the faulty component) and fail without the fix. Log: {log_path}":
        "{REPRODUCTION_CODE} En el árbol del baseline ({short}) los tests del run ({files}) no hacen fallar ningún test más: {failed} fallidos con ellos y {baseline_failed} sin ellos. El test no reproduce el bug, así que la tarea de corrección no se cierra. Debe ejecutar el código de root_cause (si la causa está en un adaptador, en infraestructura o en la base de datos, con un test de integración y los servicios levantados, no con dobles del componente defectuoso) y fallar sin la corrección. Log: {log_path}",
    "{REPRODUCTION_CODE} On the baseline tree ({short}) with {files}, the test command exited with code {exit_code} without a test summary to count{value}: it is not known whether the reproduction test failed or the tests did not get to run (dependencies, services or a build step missing there), so the fix task is not closed. Check the log: {log_path}":
        "{REPRODUCTION_CODE} En el árbol del baseline ({short}) con {files}, el comando de tests salió con código {exit_code} sin un resumen de tests que contar{value}: no se sabe si el test de reproducción falló o si los tests no llegaron a ejecutarse (dependencias, servicios o un paso de build que falta allí), así que la tarea de corrección no se cierra. Revisa el log: {log_path}",
    "{REPRODUCTION_CODE} The run added or changed no test file: there is no reproduction test to check against the baseline. Write the test that reproduces the bug (it must run the root_cause code) and record it with `rapid check --expect fail`.":
        "{REPRODUCTION_CODE} El run no añadió ni cambió ningún archivo de test: no hay test de reproducción que comprobar contra el baseline. Escribe el test que reproduce el bug (debe ejecutar el código de root_cause) y regístralo con `rapid check --expect fail`.",
    "{ROOT_CAUSE_CODE} A bugfix spec requires root_cause: locate the cause before drafting the spec (git blame, git log -S, a test's trace or reading the code) and add it: {ROOT_CAUSE_SHAPE}.":
        "{ROOT_CAUSE_CODE} Una spec bugfix requiere root_cause: localiza la causa antes de redactar la spec (git blame, git log -S, la traza de un test o la lectura del código) y añádela: {ROOT_CAUSE_SHAPE}.",
    "{ROOT_CAUSE_CODE} root_cause is missing: {missing_list}. Shape: {ROOT_CAUSE_SHAPE}.":
        "{ROOT_CAUSE_CODE} A root_cause le falta: {missing_list}. Forma: {ROOT_CAUSE_SHAPE}.",
    "{ROOT_CAUSE_CODE} root_cause is not valid: {exc}. Shape: {ROOT_CAUSE_SHAPE}.":
        "{ROOT_CAUSE_CODE} root_cause no es válido: {exc}. Forma: {ROOT_CAUSE_SHAPE}.",
    "{ROOT_CAUSE_CODE} root_cause.file '{file}' does not exist in the repository: give the path, relative to the project root, of the file where the defect is.":
        "{ROOT_CAUSE_CODE} root_cause.file '{file}' no existe en el repositorio: indica la ruta, relativa a la raíz del proyecto, del archivo donde está el defecto.",
    "{TEST_COMMAND_MISSING_CODE} test_command ('{value}') cannot run: '{value2}' is not on the PATH, so `rapid task done` and the baseline will fail with \"command not found\".":
        "{TEST_COMMAND_MISSING_CODE} test_command ('{value}') no se puede ejecutar: '{value2}' no se encuentra en el PATH, así que `rapid task done` y la baseline fallarán con «comando no encontrado».",
    "{VERIFY_CODE} The deployment verification failed.":
        "{VERIFY_CODE} La verificación del despliegue falló.",
    "{blocking_count} architecture violation(s) (rule in .rapid-os/standards/architecture.md).":
        "{blocking_count} violación(es) de la arquitectura (regla en .rapid-os/standards/architecture.md).",
    "{brief_file} has no rapid-doc frontmatter, so it is left as it is; check {shown} by hand":
        "{brief_file} no tiene frontmatter rapid-doc, no lo toco; marca {shown} a mano",
    "{code} Finding {index}: must be an object":
        "{code} Hallazgo {index}: debe ser un objeto",
    "{code} Finding {label}: {reason}":
        "{code} Hallazgo {label}: {reason}",
    "{code} Invalid context request: {exc}":
        "{code} Solicitud de contexto invalida: {exc}",
    "{code} The code changed since the last check of {gate_id}: {value}. Nothing verified those changes. Run {how} again and repeat the command.":
        "{code} El código cambió desde el último check de {gate_id}: {value}. Nada verificó esos cambios. Vuelve a ejecutar {how} y repite el comando.",
    "{code} root_cause must be an object: {shape}.":
        "{code} root_cause debe ser un objeto: {shape}.",
    "{code} {file}:{line} imports '{imported}': {message}":
        "{code} {file}:{line} importa '{imported}': {message}",
    "{count} earlier violations; they do not block this run (they are debt from before it: fix them with /rapid-refactor).":
        "{count} violaciones previas; no bloquean este run (son deuda anterior a él: corrígelas con /rapid-refactor).",
    "{count} earlier violations; they do not block this run (they are debt from before it: fix them with /rapid-refactor, which leaves no touched file in violation).":
        "{count} violaciones previas; no bloquean este run (son deuda anterior a él: corrígelas con /rapid-refactor, que no deja un archivo tocado violando).",
    "{count} files":
        "{count} archivos",
    "{delegate} did not pass":
        "{delegate} no pasó",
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
    "{gate} PASS ({ids}), recorded at finish":
        "{gate} PASS ({ids}), se registra en finish",
    "{harness}: {count} /rapid-* shortcut(s) are both in your user folder (~/{user_folder}) and in this project ({project_folder}) and will show up twice ({shortcuts}). Keep only one: `rapid shortcuts remove --harness {harness}` removes the project's; `rapid shortcuts remove --global --harness {harness}` removes the user's.":
        "{harness}: {count} shortcut(s) /rapid-* están a la vez en tu usuario (~/{user_folder}) y en este proyecto ({project_folder}) y se verán duplicados ({shortcuts}). Deja uno solo: `rapid shortcuts remove --harness {harness}` quita los del proyecto; `rapid shortcuts remove --global --harness {harness}` quita los del usuario.",
    "{key} is required":
        "{key} es obligatorio",
    "{key} must be a non-empty relative path.":
        "{key} debe ser una ruta relativa no vacía.",
    "{key} must be a string.":
        "{key} debe ser un texto.",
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
    "{number}. {platform} ({stack}) · stores {stores} · CI/CD {ci} · tracks {tracks} · effort {effort} · lock-in {lock_in}":
        "{number}. {platform} ({stack}) · tiendas {stores} · CI/CD {ci} · pistas {tracks} · esfuerzo {effort} · dependencia {lock_in}",
    "{number}. {platform} · IaC {iac} · CI/CD {ci} · environments {environments} · effort {effort} · lock-in {lock_in}":
        "{number}. {platform} · IaC {iac} · CI/CD {ci} · entornos {environments} · esfuerzo {effort} · dependencia {lock_in}",
    "{path} has changes made by hand (it differs from what Rapid OS generated last) and will be overwritten; the previous version stays in {backups}/. Move what you want to keep to the standards in .rapid-os/standards/, which are the source.":
        "{path} tiene cambios hechos a mano (difiere de lo último que generó Rapid OS) y se va a sobrescribir; la versión anterior queda en {backups}/. Pasa lo que quieras conservar a los estándares de .rapid-os/standards/, que son la fuente.",
    "{path} is in git: remove it (git rm --cached) and store it as a secret":
        "{path} está en git: sácalo (git rm --cached) y guárdalo como secreto",
    "{path}: an assertion that compared now only checks that something is true or exists":
        "{path}: una aserción que comparaba ahora solo comprueba que algo es verdadero o existe",
    "{path}: one assertion fewer":
        "{path}: 1 aserción menos",
    "{path}: fails to load on baseline and has no real assertions":
        "{path}: no carga en el baseline y no tiene aserciones reales",
    "{path}: one new skipped test (skip)":
        "{path}: 1 test saltado nuevo (skip)",
    "{path}: one tautology assertion":
        "{path}: 1 aserción tautológica",
    "{path}: test file deleted":
        "{path}: archivo de test borrado",
    "{path}: the test was removed: {names}":
        "{path}: se quitó el test {names}",
    "{path}: the tests were removed: {names}":
        "{path}: se quitaron los tests {names}",
    "{path}: {count} assertions fewer":
        "{path}: {count} aserciones menos",
    "{path}: {count} assertions that compared now only check that something is true or exists":
        "{path}: {count} aserciones que comparaban ahora solo comprueban que algo es verdadero o existe",
    "{path}: {count} new skipped tests (skip)":
        "{path}: {count} tests saltados nuevos (skip)",
    "{path}: {count} tautology assertions":
        "{path}: {count} aserciones tautológicas",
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
    "{service} does not run in Workers. Alternative: {alternative}":
        "{service} no corre en Workers. Alternativa: {alternative}",
    "{shown} does not exist in the stories of {brief_file}; nothing changed":
        "{shown} no existe en las historias de {brief_file}; no cambió nada",
    "{shown} reopened in {file} (only that line changed)":
        "{shown} reabierta en {file} (solo cambió esa línea)",
    "{shown} was already unchecked in {file}; nothing changed":
        "{shown} ya estaba sin marcar en {file}; no cambió nada",
    "{shown} will be checked when the run passes":
        "{shown} se marcará cuando el run pase",
    "{stack} + {option} does not run in Python Workers: Cloudflare only supports synchronous SQLAlchemy ORMs, for lack of greenlet. Use the synchronous variant (`rapid setup set data-access {sync}`) or host the API outside Workers.":
        "{stack} + {option} no corre en Python Workers: Cloudflare solo admite ORMs síncronos de SQLAlchemy, por falta de greenlet. Usa la variante síncrona (`rapid setup set data-access {sync}`) o aloja la API fuera de Workers.",
    "{story_id} checked as done in {brief_file}":
        "{story_id} marcada como hecha en {brief_file}",
    "{story_id} was already checked in {brief_file}; nothing changed":
        "{story_id} ya estaba marcada en {brief_file}; no cambió nada",
    "{target} does not carry its version in a comment (# vX.Y.Z)":
        "{target} no lleva su versión en un comentario (# vX.Y.Z)",
    "{target} is not pinned to a 40-character SHA":
        "{target} no está fijada a un SHA de 40 caracteres",
    "{time} left":
        "{time} restantes",
    "{tool} is not on the PATH.":
        "{tool} no está en el PATH.",
    "{why} Run the project's test command: `{cmd_list}`.":
        "{why} Ejecuta el comando de test del proyecto: `{cmd_list}`.",
    "… ({value} more lines: git diff {value2} -- {cause_path})":
        "… ({value} líneas más: git diff {value2} -- {cause_path})",
    "ℹ️  {file} is already resolved; it is kept.":
        "ℹ️  {file} ya está resuelto; se conserva.",
    "✂️  COPY THIS PROMPT INTO YOUR AGENT (CURSOR/CLAUDE)":
        "✂️  COPIA ESTE PROMPT EN TU AGENTE (CURSOR/CLAUDE)",
    "📂 File path (.md, .txt; 0 to go back): ":
        "📂 Ruta del archivo (.md, .txt; 0 para volver): ",
}

# Desktop and exploration
MESSAGES.update({
    "A desktop target is outside the configured platforms.": "Una plataforma de destino no está en la configuración.",
    "A person controls desktop signing and publication.": "Una persona controla la firma y la publicación de la aplicación de escritorio.",
    "Assess team experience with Python.": "Evalúa la experiencia del equipo con Python.",
    "Assess team experience with TypeScript + Rust.": "Evalúa la experiencia del equipo con TypeScript + Rust.",
    "Assess team experience with TypeScript.": "Evalúa la experiencia del equipo con TypeScript.",
    "Benchmark the packaged app on target hardware.": "Mide el rendimiento de la aplicación empaquetada en el equipo de destino.",
    "Bundling Chromium is impractical.": "Distribuir Chromium no es viable.",
    "Cannot inspect tracked signing material.": "No se puede revisar el material de firma bajo control de versiones.",
    "Check tracked signing material: {path}": "Revisa el material de firma bajo control de versiones en {path}",
    "Choose --testing tdd or --testing off before starting.": "Elige --testing tdd o --testing off antes de empezar.",
    "Choose a desktop stack first.": "Primero elige un stack de escritorio.",
    "Choose a supported desktop stack and CI first.": "Elige primero un stack de escritorio compatible y una CI.",
    "Choose distinct targets from windows, macos, linux.": "Elige destinos sin repetir entre windows, macos, linux.",
    "Chromium and Node processes": "Procesos de Chromium y Node",
    "Configuration only. CI must build and launch every desktop package.": "Solo se generó la configuración. La CI debe construir y abrir cada paquete de escritorio.",
    "Desktop client for a TypeScript team.": "Cliente de escritorio para un equipo de TypeScript.",
    "Desktop packages for {stack}: {targets}. Sign and publish manually.": "Paquetes de escritorio para {stack} en {targets}. Firma y publica manualmente.",
    "Desktop packaging needs native tooling and a CI pipeline without cloud credentials or stores.": "El empaquetado de escritorio necesita herramientas nativas y una CI sin credenciales de nube ni de tiendas.",
    "Desktop production requires an MVP or corporate project and a test channel first.": "Para distribuir en producción se necesita un proyecto MVP o corporativo y pasar antes por un canal de prueba.",
    "Desktop storage must be none, files or sqlite.": "El almacenamiento local debe ser none, files o sqlite.",
    "Electron": "Electron",
    "Electron · TypeScript": "Electron · TypeScript",
    "HTML / CSS": "HTML / CSS",
    "Human-controlled signing and publication": "Firma y publicación bajo control humano",
    "LGPLv3 / GPLv3 / commercial": "LGPLv3 / GPLv3 / comercial",
    "MIT": "MIT",
    "MIT / Apache-2.0": "MIT / Apache-2.0",
    "Main process IPC": "IPC del proceso principal",
    "Measure launch to first usable window.": "Mide el tiempo hasta que la primera ventana se pueda usar.",
    "Measure the compressed distribution.": "Mide el tamaño de la distribución comprimida.",
    "Native Rust integration with a web UI.": "Integración nativa en Rust con interfaz web.",
    "Native runner for each distribution target": "Un ejecutor nativo por destino de distribución",
    "Plan signed updates and rollback.": "Planifica actualizaciones firmadas y la vuelta a la versión anterior.",
    "PySide6": "PySide6",
    "PySide6 · Python": "PySide6 · Python",
    "Python": "Python",
    "Python runtime and Qt libraries": "Intérprete de Python y bibliotecas de Qt",
    "Python tools and business forms.": "Herramientas en Python y formularios de negocio.",
    "Qt APIs": "API de Qt",
    "Qt Widgets": "Qt Widgets",
    "RAPID1413 --testing only applies to explore start.": "RAPID1413 --testing solo se aplica a explore start.",
    "React + Vite": "React + Vite",
    "Review the desktop build recipe: {file} differs from the generated version.": "Revisa la receta de escritorio. {file} difiere de la versión generada.",
    "Run {target} on each target and review the packages and checksums.": "Ejecuta {target} en cada plataforma y revisa los paquetes y sus sumas de verificación.",
    "Rust and TypeScript": "Rust y TypeScript",
    "Rust commands": "Comandos de Rust",
    "SQLite / files": "SQLite / archivos",
    "System WebView and Rust core": "WebView del sistema y núcleo en Rust",
    "TDD warning: code changed without a surviving test module changed in this session.": "Aviso de TDD. Cambió el código sin cambios en módulos de pruebas que sigan presentes en esta sesión.",
    "TDD warning: no test command configured. Use rapid setup set test-command --recommended.": "Aviso de TDD. No hay comando de pruebas configurado. Usa rapid setup set test-command --recommended.",
    "Tauri": "Tauri",
    "Tauri · TypeScript + Rust": "Tauri · TypeScript + Rust",
    "Test business logic independently of the window toolkit.": "Prueba la lógica de negocio independientemente de las ventanas.",
    "Testing observation unavailable. Check Git and the exploration workspace.": "No se pueden observar las pruebas. Revisa Git y el espacio de exploración.",
    "Testing strategy (tdd/off): ": "Estrategia de pruebas (tdd/off): ",
    "Testing: {strategy}. Observed test files: {files}": "Estrategia de pruebas {strategy}. Archivos de pruebas observados {files}",
    "The application needs a shared HTML renderer.": "La aplicación necesita un motor HTML compartido.",
    "The team cannot maintain Rust.": "El equipo no puede mantener Rust.",
    "TypeScript": "TypeScript",
    "TypeScript + Rust": "TypeScript + Rust",
    "UI event loop and background workers": "Bucle de eventos de la interfaz y tareas en segundo plano",
    "Use internal, beta or production for desktop distribution.": "Usa internal, beta o production para distribuir en escritorio.",
    "Use the preload bridge instead of privileged renderer imports.": "Usa el puente de preload y evita importaciones privilegiadas desde el renderer.",
    "Which desktop targets? Select one or more, separated by commas.": "¿Qué destinos de escritorio? Elige uno o más separados por comas.",
    "Which local storage should the desktop app use?": "¿Qué almacenamiento local debe usar la aplicación de escritorio?",
    "Windows, macOS, Linux": "Windows, macOS, Linux",
    "start: optional tests (off), interactive choice (adaptive), or advisory TDD.": "start admite pruebas opcionales (off), elección interactiva (adaptive) o TDD con avisos.",
    "unsigned desktop packaging configuration": "configuración del empaquetado de escritorio sin firma",
    "x86_64 (Windows, Linux), arm64 (macOS) — reference CI": "x86_64 (Windows, Linux), arm64 (macOS) — CI de referencia",
})
