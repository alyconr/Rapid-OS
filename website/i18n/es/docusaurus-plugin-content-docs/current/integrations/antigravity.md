# Integración con Google Antigravity

Guía técnica para gobernar entornos de agentes autónomos y multi-agente en **Google Antigravity** con **RAPID OS v3**.

---

## 1. Qué es Google Antigravity y cómo encaja con RAPID OS

Google Antigravity es un entorno de desarrollo asistido por IA diseñado para pair programming avanzado y ejecución de subagentes especializados con acceso a herramientas de shell, edición de archivos y protocolos MCP.

**Encaje con RAPID OS:**
Antigravity es un harness altamente capaz que puede leer, escribir, ejecutar comandos y delegar en subagentes concurrentes. RAPID OS aporta la estructura determinista de gobernanza: contratos inmutables, gates de riesgo y verificación criptográfica de evidencias generadas por los agentes.

---

## 2. Configuración en RAPID OS

RAPID OS incluye el perfil integrado `antigravity`:

```bash
rapid harness show antigravity
```

Capacidades declaradas:
- `context.consume`: `supported`
- `repository.read`: `supported`
- `workspace.current`: `supported`
- `subagents.delegate`: disponible como capacidad canónica de gobernanza.

---

## 3. Configuración en Antigravity

1. Configura tu espacio de trabajo y MCP servers necesarios en Antigravity.
2. Utiliza reglas de proyecto para instruir al agente principal a verificar siempre el estado de los contratos de RAPID OS antes de declarar una tarea completada.
3. Permite al agente ejecutar pruebas en terminales controladas.

---

## Flujo principal: shortcuts

La forma recomendada de trabajar con Antigravity es con los shortcuts `/rapid-<modo>`. Los 11 shortcuts, el bucle que siguen, la aprobación humana y los errores frecuentes están en la [guía de shortcuts](../guides/shortcuts.md).

### Instalación

```bash
rapid init --shortcuts                                # al inicializar el proyecto
rapid shortcuts install --harness antigravity         # en un proyecto ya inicializado
```

Genera `.agents/skills/rapid-*/SKILL.md` (los 11 shortcuts; [documentación de skills de Antigravity](https://antigravity.google/docs/skills)). Es la misma carpeta que usa Codex: si seleccionas ambos, se escribe una sola vez. Tras actualizar Rapid OS, vuelve a ejecutar `rapid shortcuts install`.

### Primer paso: `/rapid-init` (onboarding)

El punto de entrada de un proyecto es `/rapid-init`: conduce el onboarding (`rapid setup next`), te pregunta el stack de cada componente, la arquitectura, los servicios y los documentos, y revisa contigo los borradores antes de cerrar. Después usas `/rapid-feature` y los demás modos. Ver [Primer proyecto](../getting-started/first-project.md).

Para tener `/rapid-init` y los demás shortcuts en todos tus proyectos sin instalarlos en cada uno, instálalos en tu carpeta de usuario (`~/.gemini/config/skills/`); el instalador de Rapid OS te lo pregunta al terminar:

```bash
rapid shortcuts install --global --harness antigravity
```

Los shortcuts y los hooks ejecutan `rapid` desde el shell del agente: si no está en el `PATH`, `rapid init` y `rapid doctor` avisan con `RAPID1414` (aviso, no error). Ver la [guía de shortcuts](../guides/shortcuts.md).

### Invocación

Se invocan con `/` en el chat:

```text
/rapid-feature añadir exportación CSV al informe mensual
```

`/rapid-approve` **no aprueba**: muestra los gates pendientes y la evidencia, y te da el comando para tu terminal. Si Antigravity delega en subagentes, el shortcut sigue siendo el mismo: el bucle `rapid next` → `rapid check` → `rapid finish` y la aprobación humana en tu terminal.

---

## Hooks (refuerzo del run)

`rapid setup finish` (con `antigravity` entre los agentes) o `rapid shortcuts install --harness antigravity --hooks` añade el hook `rapid-os` a `.agents/hooks.json`. Tus otros hooks con nombre de ese archivo se conservan.

- `PreToolUse` (`run_command`, `write_file`, `edit_file`) ejecuta `rapid hook pre-tool --harness antigravity`. Responde `{"decision": "deny", "reason": ...}` para `rapid approve`, `rapid abort`, `rapid run gate`, `rapid evidence add`, `rapid spec status` y cualquier escritura dentro de `.rapid-os/`, y `{"decision": "allow"}` en otro caso.
- `Stop` ejecuta `rapid hook stop --harness antigravity`. Cuando el modelo se detiene con trabajo pendiente en el run, responde `{"decision": "continue", "reason": ...}`. Nunca continúa un turno que cancelaste o que falló. Rapid OS se detiene tras `hooks.max_stop_blocks` bloqueos para la misma acción (3 por defecto).
- La App, la CLI y el IDE leen el mismo `.agents/hooks.json`. Si `rapid` no arranca, la acción pasa y `rapid doctor` avisa (`RAPID1339`).
- **Una ventana limpia para cada historia.** Después de `rapid finish`, haz commit y limpia la ventana de contexto con una conversación nueva antes de la siguiente historia: el estado está en `.rapid-os/` y en Git. El hook pre-tool rechaza `rapid start` en la sesión que terminó el run (`RAPID1468`); en la sesión nueva, `/rapid-next` sigue. Ver [shortcuts, sección 4](../guides/shortcuts.md#una-ventana-de-contexto-limpia-para-cada-historia).

## Extras de terceros (opcional)

`rapid extras install ponytail codegraph --harness antigravity` instala, solo cuando lo ejecutas (el instalador de Rapid OS lo ofrece con `[s/N]`), las seis skills de ponytail en `~/.gemini/config/skills`, y CodeGraph registrado con su destino `antigravity` en `~/.gemini/config/mcp_config.json`. En cada proyecto, `rapid extras use ponytail codegraph` añade al archivo del agente de Antigravity las reglas que le dicen a Antigravity cuándo usarlos, y `codegraph init` construye el índice. Si después de instalarlo `rapid extras list` muestra CodeGraph como `missing` para `antigravity`, probablemente tu `mcp_config.json` es un enlace que CodeGraph borró: los límites de la guía explican cómo añadir la entrada a mano. Consulta [Extras de terceros](../guides/extras.md).

`rapid mcp --ide antigravity --scope global` escribe los servidores MCP del proyecto en `~/.gemini/config/mcp_config.json`, el archivo que comparten Antigravity 2.0, su IDE y su CLI, fusionados con los servidores que ya tenga. Antes de la 3.4 escribía en el antiguo `~/.gemini/antigravity/mcp_config.json`: si ese archivo sigue ahí, `rapid mcp` lo avisa y no lo toca; copia al nuevo los servidores que quieras conservar.

## Modo avanzado (comandos v3)

Los comandos v3 (`rapid spec`, `rapid run`, `rapid evidence`, `rapid eval`…) siguen disponibles para CI, depuración y auditoría, y tampoco hace falta usarlos a mano en el día a día. La sección 4 conservan el flujo manual completo.

## 4. Gobernanza de Tareas Complejas con Subagentes

En tareas de gran envergadura (como refactorizaciones o hardening), Antigravity puede invocar subagentes:

1. **Crear Run:**
```bash
rapid run create --spec spec-complex-refactor --harness antigravity
```

2. **Verificar Baseline:**
Ejecuta las pruebas iniciales guardando el log auténtico como artefacto (`base.log`), registra la evidencia de baseline (conforme a [`evidence_baseline.json`](../tutorials/first-governed-project.md#1-registrar-evidencia-de-baseline-y-acreditar-gatebaseline)) y reconoce `gate.baseline` antes de activar el run:
```bash
python -m unittest discover -s tests -t . > base.log 2>&1
rapid evidence add --run <run-id> --input evidence_baseline.json
rapid run gate <run-id> gate.baseline acknowledged
rapid run status <run-id> active
rapid run task <run-id> T001 in_progress
```

3. **Evidencia de Delegación:**
Si Antigravity delega una subtarea en un subagente especializado, se puede registrar una evidencia canónica de tipo `delegation`:

```json
{
  "kind": "delegation",
  "producer": "antigravity-orchestrator",
  "summary": "Delegación de análisis de dependencias al subagente de arquitectura",
  "task_ids": ["T001"],
  "gate_ids": [],
  "capability_ids": ["subagents.delegate"],
  "payload": {
    "target": "subagent-architect",
    "outcome": "success"
  }
}
```

4. **Evidencia de Pruebas Unitarias:**
El agente ejecuta las pruebas en un entorno temporal y captura la salida con `test_result`.

5. **Evaluación de Cumplimiento:**
```bash
rapid eval run --run <run-id> --write --require-pass
```

El evaluador verificará deterministamente que todas las compuertas, tareas y capacidades requeridas hayan sido satisfechas.
