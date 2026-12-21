# Integración con Coding Harnesses

Guías completas de integración técnica y operativa entre **Rapid OS** y los siete entornos y asistentes de programación asistida por IA soportados.

---

## 1. Los siete harnesses de un vistazo

Rapid OS genera shortcuts `/rapid-*` y hooks para los siete harnesses. Qué impone cada harness —y qué no— se detalla en [El modelo de confianza](../concepts/trust-model.md).

| Harness (`--harness`) | Carpeta de shortcuts | Prefijo | Hooks | Stop hook | Paso de confianza |
| :--- | :--- | :--- | :--- | :--- | :--- |
| [**Claude Code**](claude-code.md) (`claude`) | `.claude/skills/<nombre>/SKILL.md` | `/` | `.claude/settings.json` (`PreToolUse`) | Sí (`Stop`) | Ninguno adicional |
| [**Codex**](codex.md) (`codex`) | `.agents/skills/<nombre>/SKILL.md` | `$` | `.codex/hooks.json` (`PreToolUse`) | Sí (`Stop`) | Confiar en el proyecto y aprobar cada hook en `/hooks` |
| [**Cursor**](cursor.md) (`cursor`) | `.cursor/skills/<nombre>/SKILL.md` | `/` | `.cursor/hooks.json` (`beforeShellExecution`, `preToolUse`) | Sí (`stop`) | Workspace de confianza |
| [**VS Code**](vscode.md) (`vscode`) | `.github/prompts/<nombre>.prompt.md` | `/` | `.github/hooks/rapid-os.json` (`preToolUse`) | Sí (`agentStop`) | Carpeta de confianza |
| [**Antigravity**](antigravity.md) (`antigravity`) | `.agents/skills/<nombre>/SKILL.md` | `/` | `.agents/hooks.json` (`"rapid-os"`, `PreToolUse`) | Sí (`Stop`) | Ninguno adicional |
| [**OpenCode**](opencode.md) (`opencode`) | `.opencode/commands/<nombre>.md` | `/` | `.opencode/plugins/rapid-os.js` (plugin) | No (sin evento de stop hook) | Ninguno adicional |
| [**Pi**](pi.md) (`pi`) | `.pi/prompts/<nombre>.md` | `/` | `.pi/extensions/rapid-os.ts` (extensión) | Sí (`agent_settled`) | Confiar en el proyecto (`/trust`) |

Consulta [Shortcuts por harness](../guides/shortcuts.md) para ver las carpetas de usuario (`--global`) y cómo combinar harnesses sin solapamientos.

---

## 2. Principio Fundamental: Declaración vs Capacidad Real

En RAPID OS, un perfil de harness (`HarnessProfile`) modela de forma **declarativa y conservadora** las capacidades estándar asociadas a una herramienta. 

> **Regla de oro de Product Truth:**  
> Un perfil incorporado (`builtin:cursor`, `builtin:codex`, etc.) **no** otorga permisos mágicos a un modelo ni garantiza que el entorno local pueda realizar una operación. El coding harness solo puede realizar aquellas acciones para las que el desarrollador le haya otorgado permisos en su terminal, sandbox o configuración local.

---

## 3. Matriz Canónica de Capabilities

RAPID OS evalúa exclusivamente los **11 identificadores canónicos de capacidades**:

| ID Canónico | Descripción de la Capacidad | Estado Típico Built-in |
|---|---|---|
| `context.consume` | Capacidad del harness para leer y consumir el Context Bundle | `supported` |
| `repository.read` | Lectura de archivos y directorios del repositorio | `supported` |
| `workspace.current` | Operación dentro del espacio de trabajo activo | `supported` |
| `repository.write` | Modificación de archivos en disco | `unknown` (requiere permisos locales) |
| `shell.execute` | Ejecución de comandos en la terminal / shell | `unknown` (sujeto a sandbox y aprobación) |
| `tests.execute` | Ejecución de suites de prueba automáticas | `unknown` (depende del test runner local) |
| `git.inspect` | Inspección de ramas, diffs y estados de git | `unknown` |
| `git.modify` | Creación de commits, ramas o modificaciones en git | `unknown` |
| `workspace.isolated` | Operación en ramas aisladas o git worktrees | `unknown` |
| `mcp.invoke` | Invocación de herramientas mediante el protocolo MCP | `unknown` |
| `subagents.delegate` | Delegación de tareas a subagentes secundarios | `unknown` |

---

## 4. Flujo principal: shortcuts

El flujo principal con cualquiera de estos harnesses son los **shortcuts** `/rapid-<modo>` (`$rapid-<modo>` en Codex): `rapid init --shortcuts` o `rapid shortcuts install --harness <id>` los genera para tu herramienta y el agente conduce el run (`rapid next` → `rapid start` → `rapid check` → `rapid finish`) hasta que hace falta una persona. Los comandos v3 (`rapid spec`, `rapid run`, `rapid evidence`, `rapid eval`…) quedan como **Modo avanzado** para CI, depuración y auditoría. Consulta la [guía de shortcuts](../guides/shortcuts.md) para la tabla de carpetas e invocación por harness.

---

## 5. Catálogo de Guías por Harness

El [panel de Pi](./pi.md) permite seguir una ejecución y sus evidencias mientras trabajas. El [atajo Comprehend](../guides/comprehend.md) funciona en los siete agentes, incluso en repositorios sin Rapid OS.

Cada guía abre con el flujo principal (shortcuts) y conserva el modo avanzado. Selecciona la correspondiente a tu herramienta:

1. [**OpenAI Codex / CLI Integration**](codex.md): Flujos de ejecución headless y scripts gobernados.
2. [**Anthropic Claude Code**](claude-code.md): Integración con la CLI interactiva y permisos de terminal.
3. [**Cursor IDE**](cursor.md): Integración mediante Composer, reglas de proyecto `.cursorrules` y context injection.
4. [**Visual Studio Code**](vscode.md): Integración con GitHub Copilot Chat, extensiones y terminales integradas.
5. [**Google Antigravity**](antigravity.md): Orquestación multi-agente, subagentes autónomos y sandboxing avanzado.
6. [**OpenCode**](opencode.md): comandos `/rapid-*`, el `AGENTS.md` compartido y MCP en `opencode.json`.
7. [**Pi**](pi.md): prompt templates `/rapid-*`, el `AGENTS.md` compartido, MCP en `.pi/mcp.json` y la confianza en el proyecto.
