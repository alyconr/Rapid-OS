# Integración con Visual Studio Code

Guía técnica para gobernar entornos de desarrollo en **Visual Studio Code** y GitHub Copilot con **RAPID OS v3**.

---

## 1. Qué es y cómo encaja con RAPID OS

Visual Studio Code es el editor de código estándar ampliamente extendido que ofrece terminales integradas, paneles de depuración y extensiones de IA como GitHub Copilot Chat.

**Encaje con RAPID OS:**
El desarrollador trabaja en VS Code utilizando su terminal integrada para ejecutar comandos de `rapid` y Copilot Chat para asistir la escritura de código. RAPID OS garantiza que cada cambio tenga un contrato trazable y evidencia de pruebas verificable.

---

## 2. Configuración en RAPID OS

RAPID OS incluye el perfil integrado `vscode`:

```bash
rapid harness show vscode
```

Salida canónica:
- `context.consume`: `supported`
- `repository.read`: `supported`
- `workspace.current`: `supported`
- Capacidades de ejecución y escritura: configurables según las extensiones locales instaladas.

---

## 3. Configuración en VS Code

1. Abre el repositorio en VS Code.
2. Abre la terminal integrada (`Ctrl+\`` o `Cmd+\``).
3. Asegura que el entorno virtual de Python esté seleccionado en la barra de estado.

---

## Flujo principal: shortcuts

La forma recomendada de trabajar con VS Code y Copilot es con los shortcuts `/rapid-<modo>`. Los 11 shortcuts, el bucle que siguen, la aprobación humana y los errores frecuentes están en la [guía de shortcuts](../guides/shortcuts.md).

### Instalación

```bash
rapid init --shortcuts                                # al inicializar el proyecto
rapid shortcuts install --harness vscode              # en un proyecto ya inicializado
```

Genera `.github/prompts/rapid-*.prompt.md` (los 11 shortcuts como *prompt files*; [documentación](https://code.visualstudio.com/docs/copilot/customization/prompt-files)). Tras actualizar Rapid OS, vuelve a ejecutar `rapid shortcuts install`.

### Primer paso: `/rapid-init` (onboarding)

El punto de entrada de un proyecto es `/rapid-init`: conduce el onboarding (`rapid setup next`), te pregunta el stack de cada componente, la arquitectura, los servicios y los documentos, y revisa contigo los borradores antes de cerrar. Después usas `/rapid-feature` y los demás modos. Ver [Primer proyecto](../getting-started/first-project.md).

`--global` no existe para VS Code: no hay una carpeta de usuario documentada para los *prompt files* de este uso, así que `rapid shortcuts install --global --harness vscode` falla con `RAPID1413` y no escribe nada. Instala `/rapid-init` en cada proyecto con `rapid shortcuts install --harness vscode`.

Los shortcuts y los hooks ejecutan `rapid` desde el shell del agente: si no está en el `PATH`, `rapid init` y `rapid doctor` avisan con `RAPID1414` (aviso, no error). Ver la [guía de shortcuts](../guides/shortcuts.md).

### Invocación

En la vista de Chat escribe `/` seguido del nombre (o usa el comando **Chat: Run Prompt**):

```text
/rapid-feature añadir exportación CSV al informe mensual
```

- `/rapid-approve` **no aprueba**: te da el comando para ejecutar en la terminal integrada. `rapid approve` exige una terminal interactiva tuya y falla con `RAPID1310` si lo lanza un agente.
- VS Code lee además skills de `.claude/skills/` y `.agents/skills/`. Si usas VS Code junto con Claude Code, Codex o Antigravity, consulta [cómo combinar harnesses](../guides/shortcuts.md#si-combinas-harnesses) antes de añadir `vscode` a la instalación.

---

## Hooks (refuerzo del run)

`rapid setup finish` (con `vscode` entre los agentes) o `rapid shortcuts install --harness vscode --hooks` escribe `.github/hooks/rapid-os.json`, un archivo propio. VS Code lo ejecuta en las sesiones **Copilot** (VS Code, la app de Copilot y Copilot CLI comparten este runtime de hooks).

- `preToolUse` (`bash`, `powershell`, `create`, `edit`, `str_replace_editor`, `apply_patch`) ejecuta `rapid hook pre-tool --harness vscode`. Le deniega al agente `rapid approve`, `rapid abort`, `rapid run gate`, `rapid evidence add` y `rapid spec status`, y cualquier escritura dentro de `.rapid-os/`.
- `agentStop` ejecuta `rapid hook stop --harness vscode`. Mientras el run aún tiene trabajo para el agente, responde `{"decision": "block", "reason": ...}` y Copilot empieza otro turno con ese motivo. Rapid OS se detiene tras `hooks.max_stop_blocks` bloqueos para la misma acción (3 por defecto).
- Los hooks del repositorio necesitan una carpeta de confianza. `chat.useHooks: false` en tu configuración de usuario los desactiva.
- **Sin `rapid` en el `PATH`, Copilot deniega la herramienta**: un hook `preToolUse` que falla deniega la llamada. Instala Rapid OS donde VS Code lo vea; `rapid doctor` avisa (`RAPID1339`).
- Copilot también lee el `.claude/settings.json` del repositorio. Con `claude` entre los agentes, una llamada puede revisarse con los dos archivos; la respuesta es la misma.
- **Una ventana limpia para cada historia.** Después de `rapid finish`, haz commit y limpia la ventana de contexto con un chat nuevo antes de la siguiente historia: el estado está en `.rapid-os/` y en Git. El hook pre-tool rechaza `rapid start` en la sesión que terminó el run (`RAPID1468`); en la sesión nueva, `/rapid-next` sigue. Ver [shortcuts, sección 4](../guides/shortcuts.md#una-ventana-de-contexto-limpia-para-cada-historia).

## Extras de terceros (opcional)

`rapid extras install codegraph --harness vscode` instala, solo cuando lo ejecutas (el instalador de Rapid OS lo ofrece con `[s/N]`), CodeGraph registrado con su destino `copilot-vscode`. ponytail no está disponible: VS Code no tiene carpeta de skills de usuario (`RAPID1325`). En cada proyecto, `rapid extras use codegraph` añade al archivo de instrucciones de Copilot las reglas que le dicen a VS Code / Copilot cuándo usarlo, y `codegraph init` construye el índice. Consulta [Extras de terceros](../guides/extras.md).

## Modo avanzado (comandos v3)

Los comandos v3 (`rapid spec`, `rapid run`, `rapid evidence`, `rapid eval`…) siguen disponibles para CI, depuración y auditoría, y tampoco hace falta usarlos a mano en el día a día. La sección 4 conservan el flujo manual completo.

## 4. Flujo de Trabajo en VS Code

1. **Creación del Run:**
En la terminal integrada:
```bash
rapid run create --spec <spec-id> --harness vscode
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

3. **Asistencia con Copilot Chat:**
En Copilot Chat, usa `#file:.rapid-os/runs/<run-id>/contract.json` para enfocar al modelo en los objetivos y restricciones de la tarea.

4. **Ejecución de Pruebas:**
Ejecuta la suite de pruebas desde la terminal o mediante el panel de testing de VS Code.

5. **Registro de Evidencias:**
Usa el CLI de RAPID OS en la terminal para registrar el progreso (ver detalles y esquemas en el [laboratorio Bajo el capó](../tutorials/first-governed-project.md#7-evidence-collection)):
- [`evidence_files.json`](../tutorials/first-governed-project.md#3-registrar-evidencia-de-cambios-en-el-código-file_change): modificación de archivos (`file_change`).
- [`evidence_test_result.json`](../tutorials/first-governed-project.md#4-registrar-evidencia-de-pruebas-aprobadas-test_result): resultado de pruebas con artefacto de log (`test_result`).
- [`evidence_workspace.json`](../tutorials/first-governed-project.md#5-registrar-evidencia-de-espacio-de-trabajo-workspace): espacio de trabajo actual (`workspace.current`).
- [`evidence_review.json`](../tutorials/first-governed-project.md#6-registrar-evidencia-de-revisión-final-review): revisión final contractual aprobada (`review`).

```bash
rapid evidence add --run <run-id> --input evidence_files.json
rapid evidence add --run <run-id> --input evidence_test_result.json
rapid evidence add --run <run-id> --input evidence_workspace.json
rapid evidence add --run <run-id> --input evidence_review.json
rapid run gate <run-id> gate.tests acknowledged
rapid run gate <run-id> gate.final-verification acknowledged
rapid run task <run-id> T001 done
rapid run status <run-id> finished
```

6. **Evaluación Final:**
```bash
rapid eval run --run <run-id> --write --require-pass
```
