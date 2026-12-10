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
    "A person must confirm the merge in their own terminal.":
        "El merge debe confirmarlo una persona en su propia terminal.",
    "AGENTS.md / CLAUDE.md regenerated with the new standards.":
        "AGENTS.md / CLAUDE.md regenerados con los estándares nuevos.",
    "Acceptance criteria (acceptance.md of the run's revision):":
        "Criterios de aceptación (acceptance.md de la revisión del run):",
    "Acceptance criteria:":
        "Criterios de aceptación:",
    "Acceptance criteria: ":
        "Criterios de aceptación: ",
    "Accepted by {value}: {what}, reason \"{value2}\" ({id})":
        "Aceptado por {value}: {what}, motivo «{value2}» ({id})",
    "Added .codegraph/ to .gitignore.":
        "Añadido .codegraph/ a .gitignore.",
    "Affected files/modules, if known: ":
        "Archivos/módulos afectados si se conocen: ",
    "After renaming it, run '{STANDARDS_REGENERATE_COMMAND}' to regenerate AGENTS.md/CLAUDE.md.":
        "Después de renombrarlo, ejecuta '{STANDARDS_REGENERATE_COMMAND}' para regenerar AGENTS.md/CLAUDE.md.",
    "Architecture OK according to {delegate}.":
        "Arquitectura OK según {delegate}.",
    "Architecture OK: {checked} file(s) in {modules_count} module(s).":
        "Arquitectura OK: {checked} archivo(s) en {modules_count} módulo(s).",
    "Business goal: ":
        "Objetivo de negocio: ",
    "Business rules: ":
        "Reglas de negocio: ",
    "Calling Vercel Skills to install '{validated_skill}'...":
        "Invocando Vercel Skills para instalar '{validated_skill}'...",
    "Capabilities lock written to: {lock_path} ({profiles_count} profiles)":
        "Capabilities lock escrito en: {lock_path} ({profiles_count} profiles)",
    "Changes that will go into the commit (git -C \"{workspace}\" status --short):":
        "Cambios que entrarán al commit (git -C \"{workspace}\" status --short):",
    "Check {shown} as done in {brief_file}":
        "Marca {shown} como hecha en {brief_file}",
    "Checking that the run's tests fail without the implementation...":
        "Comprobando que los tests del run fallan sin la implementación...",
    "Choose the MCP scope for {value}":
        "Selecciona scope MCP para {value}",
    "Closing the worktree by hand:":
        "Cierre manual del worktree:",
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
    "Could not read '{local_path}': {exc}":
        "No se pudo leer '{local_path}': {exc}",
    "Data impact: ":
        "Impacto en datos: ",
    "Edge cases: ":
        "Casos borde: ",
    "Evidence '{id}' ({value}) recorded for run '{run_id}'.":
        "Evidence '{id}' ({value}) registrada para run '{run_id}'.",
    "Execution policy initialized in: {written_path}":
        "Execution policy inicializada en: {written_path}",
    "Exploration {id} ({outcome}): {hypothesis}":
        "Exploración {id} ({outcome}): {hypothesis}",
    "Give the name (e.g. vercel-labs/agent-skills).":
        "Especifica el nombre (ej. vercel-labs/agent-skills).",
    "Give the name of the local template.":
        "Especifica el nombre del template local.",
    "Graduate the prototype? [y/N]: ":
        "¿Graduar el prototipo? [s/N]: ",
    "Hardening findings:":
        "Hallazgos de hardening:",
    "Harness profile '{id}' written to: {path}":
        "Harness profile '{id}' escrito en: {path}",
    "I could not check {shown} in {brief_file} ({exc}); check it by hand":
        "No pude marcar {shown} en {brief_file} ({exc}); márcala a mano",
    "If the person reviews the log and accepts the reproduction without checking, they decide it in their terminal: rapid task done {target_task_id} --accept-reproduction --reason \"<reason>\"":
        "Si la persona revisa el log y acepta la reproducción sin comprobar, la decide ella en su terminal: rapid task done {target_task_id} --accept-reproduction --reason \"<motivo>\"",
    "Image description: ":
        "Descripción imagen: ",
    "Implement the feature described in **SPECS.md** step by step.\n":
        "Implementa la funcionalidad descrita en **SPECS.md** paso a paso.\n",
    "Implementation tasks: ":
        "Tareas de implementación: ",
    "Initializing Rapid OS...":
        "Inicializando Rapid OS...",
    "Initiative name: ":
        "Nombre iniciativa: ",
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
    "Isolation:     {NO_ISOLATION_LINE}":
        "Aislamiento:   {NO_ISOLATION_LINE}",
    "It does not apply here: {source} takes precedence.":
        "Aquí no se aplica: manda {source}.",
    "Language saved in {path}.":
        "Idioma guardado en {path}.",
    "Language: {language} ({source})":
        "Idioma: {language} ({source})",
    "Lay out the initial project following `tech-stack.md`.\n":
        "Estructura el proyecto inicial siguiendo el `tech-stack.md`.\n",
    "Local services added by Rapid OS: review them before starting them":
        "Servicios locales añadidos por Rapid OS: revísalos antes de levantarlos",
    "Local skill enabled.":
        "Skill local activada.",
    "MCP configuration ({ide}, {value}): {written_path}":
        "Configuracion MCP ({ide}, {value}): {written_path}",
    "MCP configuration cancelled.":
        "Configuracion MCP cancelada.",
    "Main flow: ":
        "Flujo principal: ",
    "Mode [1]: ":
        "Modo [1]: ",
    "Name of the local template: ":
        "Nombre del template local: ",
    "Next step: a `rapid start refactor` run (or /rapid-refactor) with the spec \"move to a modular monolith\"; its gate.architecture checks the new rule.":
        "Siguiente paso: un run `rapid start refactor` (o /rapid-refactor) con la spec «migrar a monolito modular»; su gate.architecture comprueba la regla nueva.",
    "No Rapid OS initialization was found for MCP.":
        "No se detecto inicializacion Rapid OS para MCP.",
    "No Rapid OS project was found. Run 'rapid init' first.":
        "No se detectó un proyecto Rapid OS. Ejecuta 'rapid init' primero.",
    "No baseline: new project":
        "Sin baseline: proyecto nuevo",
    "No isolation: the repository has no commits yet":
        "Sin aislamiento: el repositorio aún no tiene commits",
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
    "Out of scope: ":
        "Fuera de alcance: ",
    "Problem to solve: ":
        "Problema a resolver: ",
    "Project extras: {listed}.":
        "Extras del proyecto: {listed}.",
    "Prompt for the AI: ACT AS ARCHITECT. REFINE:\n\n{value}":
        "Prompt para IA: ACT AS ARCHITECT. REFINE:\n\n{value}",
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
    "Rapid OS does not commit: review the changes and commit them yourself":
        "Rapid OS no hace commit: revisa los cambios y haz commit tú",
    "Rapid OS installed the Claude Code hooks (Stop, PreToolUse) in the project; the /rapid-* shortcuts were not copied here (install them once for your user with `rapid shortcuts install --global --harness claude`)":
        "Rapid OS instaló los hooks de Claude Code (Stop, PreToolUse) en el proyecto; los /rapid-* no se copiaron aquí (instálalos una vez para tu usuario con `rapid shortcuts install --global --harness claude`)",
    "Rapid OS installed the {label} hooks ({events_list}) in the project":
        "Rapid OS instaló los hooks de {label} ({events_list}) en el proyecto",
    "Read successfully: {name}":
        "Leído correctamente: {name}",
    "Reference added":
        "Referencia agregada",
    "Rejecting leaves {gate_id} in FAIL for this run; then comes `rapid abort` and a new run that addresses the reason.":
        "Rechazar deja {gate_id} en FAIL para este run; después toca `rapid abort` y un run nuevo que atienda el motivo.",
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
    "Shortcuts installed: {written_count} file(s) written.":
        "Shortcuts instalados: {written_count} archivo(s) escritos.",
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
    "The command is the project's test_command: there is nothing to accept.":
        "El comando es el test_command del proyecto: no hace falta aceptarlo.",
    "The file '{local_path}' does not exist.":
        "No existe el archivo '{local_path}'.",
    "The file does not exist":
        "Archivo no existe",
    "The image does not exist":
        "Imagen no existe",
    "The npm package is still installed; to remove it: npm uninstall -g @colbymchenry/codegraph":
        "El paquete npm sigue instalado; para quitarlo: npm uninstall -g @colbymchenry/codegraph",
    "The path is empty.":
        "La ruta está vacía.",
    "The project has no Rapid OS security workflows (no stack with a CI language).":
        "El proyecto no tiene workflows de seguridad de Rapid OS (ningún stack con lenguaje de CI).",
    "The project uses CodeGraph but 'codegraph' is not on the PATH.":
        "El proyecto usa CodeGraph pero 'codegraph' no está en el PATH.",
    "The project uses CodeGraph but is not indexed (.codegraph/ is missing).":
        "El proyecto usa CodeGraph pero no está indexado (falta .codegraph/).",
    "The project uses ponytail (its rules are in the agent files) but the skill is not installed for your user.":
        "El proyecto usa ponytail (sus reglas están en los archivos del agente) pero la skill no está instalada en tu usuario.",
    "The remote installation failed.":
        "Falló la instalación remota.",
    "The run {run_id} starts from the exploration {id} (decision note in JOURNAL.md).":
        "El run {run_id} parte de la exploración {id} (nota decision en JOURNAL.md).",
    "The run's commit could not be read.":
        "No se pudo leer el commit del run.",
    "The source checkout has uncommitted changes; no merge was done. Resolve them first: {value}":
        "El checkout de origen tiene cambios sin commit; no se hizo merge. Resuélvelos primero: {value}",
    "The spec '{id}' (r{current_revision}) contains \"{sample}\": UTF-8 read as cp1252. Stored specs are not rewritten (the registry has fingerprints): create a new revision with the right text (`rapid spec revise`). A revision fixes the text but not the id; if the id came out altered too, a new spec is needed.":
        "La spec '{id}' (r{current_revision}) contiene «{sample}»: UTF-8 leído como cp1252. Las specs guardadas no se reescriben (el registro tiene huellas): crea una revisión nueva con el texto correcto (`rapid spec revise`). Una revisión corrige el texto pero no el id; si el id también salió alterado, hace falta una spec nueva.",
    "The tests already show the change: there is nothing to accept.":
        "Los tests ya demuestran el cambio: no hace falta aceptarlos.",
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
    "This project is in git and the rule '{LINE_ENDINGS_RULE}' is missing from .gitattributes: with core.autocrlf git changes the line endings of the evidence and a clone fails with RAPID1205.":
        "Este proyecto está en git y falta la regla '{LINE_ENDINGS_RULE}' en .gitattributes: con core.autocrlf git cambia los finales de línea de la evidencia y un clon falla con RAPID1205.",
    "Tip: use commas or semicolons for list answers.":
        "Tip: usa comas o punto y coma para respuestas tipo lista.",
    "Unconfirmed drafts: {documents}. To confirm one: rapid setup doc <id> --confirm":
        "Borradores sin confirmar: {documents}. Para confirmar uno: rapid setup doc <id> --confirm",
    "Unsafe destination path for a local skill: {exc}":
        "Ruta de destino insegura para skill local: {exc}",
    "Unsafe or invalid local skill name: {exc}":
        "Nombre de skill local inseguro o invalido: {exc}",
    "Unsupported archetype: '{archetype}'. Use 'prototype', 'mvp' or 'corporate'.":
        "Arquetipo no soportado: '{archetype}'. Usa 'prototype', 'mvp' o 'corporate'.",
    "Use a Mac with Xcode, or a macOS runner in CI, for 'swift test' and to build the app.":
        "Usa un Mac con Xcode, o un runner de macOS en el CI, para 'swift test' y para compilar la app.",
    "Use a list with {EXTRAS_list} ('rapid extras use <extra>').":
        "Usa una lista con {EXTRAS_list} ('rapid extras use <extra>').",
    "Use this test command? [{cmd_display}] [Y/n]: ":
        "¿Usar este comando de test? [{cmd_display}] [Y/n]: ",
    "Visual reference cancelled.":
        "Referencia visual cancelada.",
    "WARNING No test count could be read from the output: it was stored as command_result, without a count. A refactor compares that count with the baseline; use the test command (`rapid check` without a command).":
        "WARNING No se pudo leer un conteo de tests en la salida: se guardó como command_result, sin conteo. Un refactor compara ese conteo con la baseline; usa el comando de test (`rapid check` sin comando).",
    "WARNING RAPID1432 `--kind test` is not enough: the output had no test summary (pytest, unittest, vitest, jest, cargo test, go test -v) and the command is not the project's test_command. It was stored as command_result and does not satisfy gate.tests or gate.baseline. Run the project's test command (`rapid next` gives it).":
        "WARNING RAPID1432 `--kind test` no basta: la salida no tenía un resumen de tests (pytest, unittest, vitest, jest, cargo test, go test -v) y el comando no es el test_command del proyecto. Se guardó como command_result y no satisface gate.tests ni gate.baseline. Ejecuta el comando de test del proyecto (`rapid next` lo da).",
    "WARNING: There may be build/cache artifacts; add them to .gitignore before confirming.":
        "WARNING: Hay posibles artefactos de build/cache; añádelos a .gitignore antes de confirmar.",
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
    "a different test command than the baseline's":
        "otro comando de tests que el de la baseline",
    "accepted as they are by {value} ({evidence_id})":
        "aceptados como están por {value} ({evidence_id})",
    "allows `rapid finish` once every pending human gate is approved":
        "permite `rapid finish` cuando estén aprobados todos los gates humanos pendientes",
    "as with --no-check (UNVERIFIED).":
        "como con --no-check (UNVERIFIED).",
    "codegraph (pinned version {version}; CLI: {cli_state}{value})":
        "codegraph (versión fijada {version}; CLI: {cli_state}{value})",
    "default":
        "por defecto",
    "edited by the person":
        "editado por la persona",
    "edited by the person (or not written by Rapid OS)":
        "editado por la persona (o no lo escribió Rapid OS)",
    "environment variable {variable}":
        "variable de entorno {variable}",
    "generated by an earlier version of Rapid OS, not changed by the person":
        "generado por una versión anterior de Rapid OS, sin cambios de la persona",
    "no confirmation was received":
        "no se recibió la confirmación",
    "no test summary":
        "sin resumen de tests",
    "none":
        "ninguno",
    "not checked yet (rapid check --gate gate.tests)":
        "sin comprobar todavía (rapid check --gate gate.tests)",
    "ponytail  (bundled copy, commit {value})":
        "ponytail  (copia incluida, commit {value})",
    "ponytail for {harness_id} was installed by an earlier version of Rapid OS and differs from the current copy (commit {value}).":
        "ponytail para {harness_id} lo instaló una versión anterior de Rapid OS y difiere de la copia actual (commit {value}).",
    "ponytail installed. In each project, 'rapid extras use ponytail' adds the rule to the agent files.":
        "ponytail instalado. En cada proyecto, 'rapid extras use ponytail' añade la regla a los archivos del agente.",
    "project: {path}":
        "proyecto: {path}",
    "rapid prototype graduate moves this project to mvp: governed runs with tests and human approval. The architecture stays layered (now checked by gate.architecture), coding-rules.md and security.md are regenerated (copies in .rapid-os/backups/) and the skipped documents are asked for again.":
        "rapid prototype graduate pasa este proyecto a mvp: runs gobernados con tests y aprobación humana. La arquitectura sigue por capas (ahora la comprueba gate.architecture), coding-rules.md y security.md se regeneran (copias en .rapid-os/backups/) y los documentos omitidos se piden de nuevo.",
    "reproduction not checked at the baseline ({task_ids_list})":
        "reproducción sin comprobar en el baseline ({task_ids_list})",
    "skipped    {shortcut}: {code} {reason}":
        "omitido    {shortcut}: {code} {reason}",
    "standards/security.md does not mention OWASP ASVS: the project was initialized before the security baseline.":
        "standards/security.md no menciona OWASP ASVS: el proyecto se inicializó antes de la base de seguridad.",
    "tech-stack.md (Tech stack)":
        "tech-stack.md (Stack Tecnológico)",
    "the commit and merge were not confirmed":
        "no se confirmó el commit y merge",
    "the commit or the merge failed":
        "falló el commit o el merge",
    "the merge was not completed":
        "no se completó el merge",
    "the same as this version's, it only lacks the Rapid OS mark":
        "igual al de esta versión, solo le falta la marca de Rapid OS",
    "the state of the worktree could not be read: ":
        "no se pudo leer el estado del worktree: ",
    "the tests show the change ({evidence_id})":
        "los tests demuestran el cambio ({evidence_id})",
    "up to date":
        "al día",
    "user configuration: {path}":
        "configuración de usuario: {path}",
    "with the 'rapid check' evidence it already has.":
        "con la evidencia de 'rapid check' que ya tiene.",
    "without the Rapid OS mark (a version earlier than 3.2.0rc5, or written by the person)":
        "sin la marca de Rapid OS (versión anterior a 3.2.0rc5, o lo escribió la persona)",
    "written by an earlier version of Rapid OS, not changed by the person":
        "escrito por una versión anterior de Rapid OS, sin cambios de la persona",
    "{EXTRA_REQUEST_CODE} An extras subcommand is required (list, install, remove, use).":
        "{EXTRA_REQUEST_CODE} Subcomando de extras requerido (list, install, remove, use).",
    "{EXTRA_REQUEST_CODE} This project is not indexed: run 'codegraph init' at its root so the agent can use codegraph_explore.":
        "{EXTRA_REQUEST_CODE} Este proyecto no está indexado: ejecuta 'codegraph init' en su raíz para que el agente pueda usar codegraph_explore.",
    "{INPUT_ENCODING_CODE} The text from {source} is not valid UTF-8 (byte 0x{value:02x} at position {start}). Save the content as UTF-8 and send it again; Rapid OS does not store altered text.":
        "{INPUT_ENCODING_CODE} El texto de {source} no es UTF-8 válido (byte 0x{value:02x} en la posición {start}). Guarda el contenido como UTF-8 y vuelve a enviarlo; Rapid OS no guarda texto alterado.",
    "{TEST_COMMAND_MISSING_CODE} test_command ('{value}') cannot run: '{value2}' is not on the PATH, so `rapid task done` and the baseline will fail with \"command not found\".":
        "{TEST_COMMAND_MISSING_CODE} test_command ('{value}') no se puede ejecutar: '{value2}' no se encuentra en el PATH, así que `rapid task done` y la baseline fallarán con «comando no encontrado».",
    "{VERIFY_CODE} The deployment verification failed.":
        "{VERIFY_CODE} La verificación del despliegue falló.",
    "{blocking_count} architecture violation(s) (rule in .rapid-os/standards/architecture.md).":
        "{blocking_count} violación(es) de la arquitectura (regla en .rapid-os/standards/architecture.md).",
    "{code} Invalid context request: {exc}":
        "{code} Solicitud de contexto invalida: {exc}",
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
    "{prefix}{changed} file(s) to write, {value} unchanged.":
        "{prefix}{changed} archivo(s) a escribir, {value} sin cambios.",
    "{prefix}{value} file(s) to remove.":
        "{prefix}{value} archivo(s) a eliminar.",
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
