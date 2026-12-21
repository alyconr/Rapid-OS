---
title: Extras de terceros (ponytail y CodeGraph)
description: Instala con Rapid OS la skill ponytail y el MCP de CodeGraph para tus agentes, por harness, y añade las reglas que le dicen al agente cuándo usarlos.
---

# Extras de terceros: ponytail y CodeGraph

Rapid OS puede instalar dos herramientas de terceros para tus agentes. Lo hace **solo cuando las aceptas**, nunca por defecto:

| Extra | Qué es | Cómo lo instala Rapid OS | Licencia |
| :--- | :--- | :--- | :--- |
| **ponytail** | Seis skills que hacen que el agente escriba el cambio más pequeño que resuelve la tarea completa (`/ponytail`, `/ponytail-review`, `/ponytail-audit`, `/ponytail-debt`, `/ponytail-gain`, `/ponytail-help`). Nunca recorta validación, manejo de errores, seguridad ni accesibilidad. | Una copia incluida en Rapid OS, fijada a un commit del repositorio original. No necesita red ni Node. | MIT, [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) |
| **CodeGraph** | Un grafo local de tu código (SQLite en `.codegraph/`) que el agente consulta con la herramienta MCP `codegraph_explore` en lugar de buscar archivo por archivo. | `npm install -g @colbymchenry/codegraph` en una versión fijada y después el propio `codegraph install` de CodeGraph, que registra el servidor MCP en cada harness. Necesita Node.js. | MIT, [colbymchenry/codegraph](https://github.com/colbymchenry/codegraph) |

La instalación se hace una vez por usuario. Rapid detecta las herramientas disponibles al configurar los agentes del proyecto.

1. **Instalarlos en tu usuario** (una vez por máquina): `rapid extras install`. El instalador de Rapid OS lo ofrece al final.
2. **Activarlos en el proyecto**. Selecciona los agentes en `rapid init` o ejecuta `rapid setup finish`. Puedes personalizar la selección con `rapid extras use`.

## 1. Instalarlos en tu usuario

El instalador (`install.ps1` o `install.sh`) pregunta primero qué agentes reciben los shortcuts `/rapid-*`. Si indicas alguno, después pregunta por cada extra:

```text
¿Instalar la skill ponytail para claude? [s/N]
¿Instalar CodeGraph (MCP; npm @colbymchenry/codegraph en versión fijada, necesita Node.js) para claude? [s/N]
```

Solo `s` instala. Sin terminal, el instalador no instala nada e imprime los comandos. Puedes ejecutarlos tú cuando quieras:

```bash
rapid extras install ponytail --harness claude
rapid extras install codegraph --harness claude
rapid extras list
```

Repite `--harness` para varios agentes (`--harness claude --harness codex`), y añade `--dry-run` para ver qué se escribiría y ejecutaría sin hacerlo.

### Qué queda dónde, por harness

| Harness (`--harness`) | ponytail (carpeta de skills de usuario) | CodeGraph (destino de `codegraph install`) |
| :--- | :--- | :--- |
| Claude Code (`claude`) | `~/.claude/skills/ponytail*/SKILL.md` | `claude`: MCP en `~/.claude.json`, autoaprobación de `mcp__codegraph__*` y un hook de prompt en `~/.claude/settings.json`, y un bloque de CodeGraph en `~/.claude/CLAUDE.md` |
| Codex (`codex`) | `~/.agents/skills/ponytail*/SKILL.md` | `codex`: `[mcp_servers.codegraph]` en `~/.codex/config.toml`, un hook de prompt en `~/.codex/hooks.json` y un bloque en `~/.codex/AGENTS.md` |
| Cursor (`cursor`) | `~/.cursor/skills/ponytail*/SKILL.md` | `cursor`: MCP en `~/.cursor/mcp.json` |
| Antigravity (`antigravity`) | `~/.gemini/config/skills/ponytail*/SKILL.md` | `antigravity`: MCP en `~/.gemini/config/mcp_config.json` (borra el antiguo `~/.gemini/antigravity/mcp_config.json`) |
| VS Code / Copilot (`vscode`) | No admitido: VS Code no tiene carpeta de skills de usuario, así que se omite con `RAPID1325` | `copilot-vscode` |
| OpenCode (`opencode`) | `~/.config/opencode/skills/ponytail*/SKILL.md` | `opencode`: MCP en `~/.config/opencode/opencode.jsonc` bajo `mcp.servers` |
| Pi (`pi`) | `~/.pi/agent/skills/ponytail*/SKILL.md` | `pi`: MCP en `~/.pi/agent/mcp.json` bajo `mcpServers` |

CodeGraph escribe su propia configuración y es quien conoce los archivos exactos, así que Rapid OS no los toca. `codegraph install --print-config <destino>` muestra lo que escribe para un destino, y `codegraph uninstall` lo quita.

### Seguridad

- **ponytail**: Rapid OS comprueba la copia incluida contra el SHA-256 de `UPSTREAM.json` antes de escribirla (`RAPID1325` si no coincide). Cada archivo termina con el marcador `<!-- installed by rapid extras: ponytail <commit> -->`. Si ya hay un archivo, Rapid OS guarda un `.bak` antes de reemplazarlo (`RAPID1316` cuando no tenía el marcador, por ejemplo uno del plugin oficial de ponytail). `rapid extras remove ponytail` borra solo los archivos con marcador.
- **CodeGraph**: la versión está fijada en `templates/extras/codegraph/codegraph.json`, y npm se ejecuta con `--ignore-scripts` (el paquete no tiene scripts de instalación, así que para él no cambia nada y evita que una dependencia comprometida ejecute código). Rapid OS ejecuta `npm` y `codegraph` sin shell. Si `codegraph --version` ya da la versión fijada, se omite npm y solo se ejecuta `codegraph install` (eso funciona también sin npm). Un paso que falla es `RAPID1326`; sin npm es `RAPID906`. En Windows npm no puede reemplazar los archivos de CodeGraph mientras un agente abierto ejecuta su servidor MCP (salida `-4082` o `-4048`): cierra Claude Code, Codex, Cursor, Antigravity, OpenCode y Pi y vuelve a ejecutar el comando. Estos son los comandos exactos (`rapid extras install codegraph --dry-run` los imprime para tu selección):

  ```bash
  npm install -g --ignore-scripts @colbymchenry/codegraph@1.6.7
  codegraph install --target=claude,codex --location=global --yes
  ```

### Qué más configura CodeGraph

`codegraph install` hace más que registrar el MCP. Tenlo en cuenta antes de aceptarlo:

- **Hooks de prompt.** En Claude Code y Codex añade un hook que ejecuta `codegraph` con cada prompt que envías. Codex no ejecuta un hook nuevo hasta que confías en él: abre Codex, ejecuta `/hooks` y aprueba el hook de CodeGraph.
- **Telemetría.** CodeGraph envía datos de uso anónimos por defecto y lo avisa al instalarse. Para desactivarla, ejecuta `codegraph telemetry off` o define `CODEGRAPH_TELEMETRY=0` en tu entorno.
- **Actualizar con agentes abiertos.** Un agente en marcha mantiene abierto el servidor MCP de CodeGraph. En Windows, npm no puede reemplazar sus archivos entonces y deja avisos `EPERM` y carpetas sobrantes en el `node_modules` global. Cierra Claude Code, Codex, Cursor y Antigravity antes de volver a ejecutar `rapid extras install codegraph`, y ejecútalo otra vez si ves `EPERM`.

## 2. Usarlos en un proyecto

En un proyecto nuevo, selecciona los agentes explícitamente, por ejemplo con `rapid init --agents pi,claude`. En uno configurado, vuelve a ejecutar `rapid setup finish`. Estos comandos detectan las herramientas instaladas sin descargar software. Para verificar y actualizar un proyecto que ya utiliza Pi, ejecuta lo siguiente.

```bash
rapid extras list --harness pi
rapid setup finish
```

Rapid comprueba las seis habilidades de ponytail y el registro MCP de CodeGraph para cada agente. Tener la CLI en el PATH por sí solo no activa CodeGraph. Si solo usas la CLI, ejecuta `rapid extras use codegraph`. `rapid pi ui install`, la instalación de atajos del proyecto y la instalación de extras también actualizan las reglas si el agente está configurado en ese proyecto. Pi, Codex y OpenCode comparten un solo `AGENTS.md`. Los nombres entre corchetes limitan una regla a los agentes que disponen de ella.

La sincronización conserva las reglas del proyecto si faltan herramientas locales o falla el índice. Al desinstalar un extra solo cambias tu instalación. Para las reglas automáticas, la siguiente acción comprueba la disponibilidad local. Los worktrees enlazados usan el índice del checkout principal.

Si hay cambios manuales en un archivo de reglas, la sincronización automática lo conserva y muestra `RAPID1427`. Revisa el archivo antes de regenerarlo. En instalaciones sin interacción, indica el agente con `--agents pi`.

```markdown
### 🧰 AGENT TOOLS
- **ponytail** (skill `ponytail`): on every coding task apply the `ponytail` skill: the smallest change that fully solves the task. Never cut validation at trust boundaries ..., nor the specs, gates, tests and evidence Rapid OS requires: when they clash, Rapid OS's rules win.
- **CodeGraph** (MCP `codegraph`): ... use the MCP tool `codegraph_explore` first ...
```

Para declarar una herramienta para todo el equipo, usa `rapid extras use ponytail codegraph`. Para desactivar una, usa `rapid extras use codegraph --off`. La exclusión se mantiene al repetir la configuración. Vuelve a habilitarla con `rapid extras use codegraph`. Las reglas de Rapid OS conservan prioridad.

Para crear el índice local una sola vez, Rapid ejecuta `codegraph init --yes --local-only` con la versión global fijada. Durante `rapid init`, Rapid añade `.codegraph/` al `.gitignore` existente solo si aceptas o usas `--yes`. Si falta la CLI compatible, falla la indexación o existe un directorio incompleto, revisa `RAPID1326` y `rapid extras list`. La configuración continúa con los demás extras. Las consultas `rapid next`, `rapid status --json --full` y las simulaciones no crean índices.

### En los modos de ingeniería

Los siete modos consultan las reglas y reciben indicaciones para las herramientas disponibles en `action.instructions`. Explore las recibe mediante `rapid explore status --json`.

| Modo | CodeGraph (`codegraph_explore`) | ponytail |
| :--- | :--- | :--- |
| `/rapid-feature` | Dónde encaja la funcionalidad (módulos, símbolos, llamadores) para `affected_paths`; el código y los llamadores de un símbolo antes de editarlo. | Revisar el diff del run con `ponytail-review` antes de verificar. |
| `/rapid-bugfix` | El camino de llamadas del síntoma a la causa, citado en `root_cause`; los demás llamadores que la corrección no debe romper. | La misma revisión con `ponytail-review`. |
| `/rapid-refactor` | Quién llama a lo que refactorizas y si hay tests que lo cubran; si no los hay, una tarea para cubrirlo antes. | `ponytail-audit` para encontrar lo que sobra, y después la revisión con `ponytail-review`. |
| `/rapid-hardening` | Las fronteras de confianza: las entradas, dónde se validan y quién llama a las funciones sensibles (autenticación, consultas, comandos, deserialización, criptografía, secretos); el control debe llegar a todos los llamadores. | El cambio mínimo es el que cierra el hallazgo completo, con su test. Nunca quita ni simplifica una validación, un control de acceso o un manejo de errores para que el diff sea menor. Después, la revisión con `ponytail-review`. |
| `/rapid-research` | Cita las respuestas sobre el código con `archivo:línea`. | Acota el experimento y conserva las fuentes y las evidencias. |
| `/rapid-explore` | Localiza el código de la hipótesis en el repositorio principal. | Prueba la hipótesis con el cambio mínimo y conserva las notas y la estrategia de pruebas. |
| `/rapid-deploy` | Los hechos del código del plan (ya usaba CodeGraph sin `extras`). | Solo los artefactos y recursos que pide el plan. |

Los runs con workspace aislado trabajan en un worktree junto al proyecto (`<proyecto>-<run-id>`). `.codegraph/` no se versiona, así que el worktree no tiene índice, y es lo esperado. El agente consulta el índice del checkout principal (`projectPath`) para entender el código de partida y lee en el worktree los archivos que cambia, porque el índice no ve esos cambios.

## Actualizar y quitar

- Una versión nueva de Rapid OS puede traer una copia más reciente de ponytail o una versión más reciente de CodeGraph. `rapid doctor` informa un ponytail desactualizado con `RAPID1324`, y `rapid extras list` muestra la CLI de CodeGraph como `outdated`. Vuelve a ejecutar `rapid extras install <extra> --harness <id>`.
- `rapid extras remove ponytail --harness <id>` borra los archivos con marcador. `rapid extras remove codegraph --harness <id>` ejecuta `codegraph uninstall ... --keep-cli`. El paquete npm se queda: `npm uninstall -g @colbymchenry/codegraph`.
- `rapid doctor` informa `RAPID1323` cuando el proyecto usa un extra que falta en tu usuario, o usa CodeGraph sin `.codegraph/`.

## Límites

- Solo se incluyen las skills de ponytail, no sus hooks (necesitan Node). Si los quieres, instala en su lugar el plugin oficial de ponytail siguiendo [sus instrucciones](https://github.com/DietrichGebert/ponytail/blob/main/INSTALL.md), y no lo instales también con `rapid extras`, o el agente verá cada skill dos veces.
- Si eliges a la vez `cursor` y `codex`, Cursor puede mostrar las skills de ponytail dos veces, porque a nivel de usuario lee `~/.agents/skills` (la carpeta de Codex) además de `~/.cursor/skills`. Para Cursor junto con Codex, basta con instalar para `codex`.
- En Antigravity, si `~/.gemini/antigravity/mcp_config.json` es un enlace a `~/.gemini/config/mcp_config.json`, CodeGraph 1.6.7 escribe su entrada y después borra la ruta antigua, y la entrada puede perderse con ella. `rapid extras list` comprueba los dos archivos y muestra `missing` para `antigravity` cuando pasa. Ejecuta `codegraph install --print-config antigravity` y añade a mano la entrada `codegraph` que imprime dentro de `mcpServers` en `~/.gemini/config/mcp_config.json`.

Consulta la [referencia de `rapid extras`](../cli.md) y los [límites del producto](../concepts/product-boundaries.md).
