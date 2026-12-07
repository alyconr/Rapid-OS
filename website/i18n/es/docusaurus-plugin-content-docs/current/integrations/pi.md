# Integración con Pi

Cómo trabajar con **Rapid OS** desde [Pi](https://github.com/earendil-works/pi) (el agente de código `pi`, paquete npm `@earendil-works/pi-coding-agent`): los prompt templates `/rapid-*`, el contexto del proyecto, MCP y la confianza en el proyecto.

---

## Qué genera Rapid OS

| Qué | Dónde | Documentación de Pi |
| :--- | :--- | :--- |
| Contexto del proyecto | `AGENTS.md` (el mismo archivo que Codex y OpenCode, con el mismo encabezado: con varios se escribe una sola vez) | [README](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/README.md) |
| Los 10 shortcuts | `.pi/prompts/rapid-*.md`, o `~/.pi/agent/prompts/` con `--global` | [Prompt templates](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/prompt-templates.md) |
| Servidores MCP | `.pi/mcp.json` (proyecto) o `~/.pi/agent/mcp.json` (global), bajo `mcpServers` | [MCP](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/mcp.md) |

Elige Pi en el onboarding (`rapid setup set agents pi`, o la opción 7 de `rapid init`), o instala los shortcuts en un proyecto que ya existe:

```bash
rapid shortcuts install --harness pi            # en el proyecto
rapid shortcuts install --global --harness pi   # para tu usuario, en todos los proyectos
```

## Flujo principal: shortcuts

Los shortcuts son *prompt templates* de Pi: escribe `/rapid-init` para conducir el onboarding y `/rapid-feature <objetivo>` (u otro modo) para trabajar dentro de un run gobernado. El bucle que siguen, la aprobación humana y los errores comunes están en la [guía de shortcuts](../guides/shortcuts.md).

Pi no ejecuta comandos dentro de un template, así que el texto le pide al agente que ejecute primero `rapid next --json`, como en Codex. Lo que escribes después del comando le llega al agente con `$ARGUMENTS`, al final del template. `rapid` debe estar en el `PATH` de la terminal donde abres Pi (`rapid --version`).

### Confía en el proyecto

Pi carga `.pi/prompts`, `.pi/mcp.json` y `.pi/extensions` del proyecto solo cuando confías en el proyecto ([seguridad](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/security.md)). Hasta entonces los templates `/rapid-*` del proyecto no aparecen. Abre Pi en el proyecto y ejecuta `/trust`; la decisión se guarda en `~/.pi/agent/trust.json`. `rapid doctor` te lo recuerda (`RAPID1456`, INFO). `AGENTS.md` se carga sin confianza. Los templates instalados con `--global` no la necesitan.

Pi también le lista al modelo los skills de `.agents/skills` (Codex y Antigravity). Si el proyecto tiene además esos skills `/rapid-*`, `rapid shortcuts install` avisa con `RAPID1321`: no se rompe nada, invoca el template.

### Aprobación humana

`/rapid-approve` **no aprueba**: muestra los gates pendientes y su evidencia y te da el comando para tu terminal. `rapid approve` exige una terminal interactiva tuya y falla con `RAPID1310` cuando corre bajo Pi: Rapid OS reconoce el proceso `pi`, o Node ejecutando el paquete `pi-coding-agent`, entre los procesos padre, y lo usa además para registrar `pi` como el harness de un run.

## MCP

```bash
rapid mcp --ide pi --scope project   # .pi/mcp.json
rapid mcp --ide pi --scope global    # ~/.pi/agent/mcp.json
```

Cada servidor se escribe como `{"command": ..., "args": [...], "env": {...}}` bajo `mcpServers`, fusionado servidor por servidor: las demás claves del archivo y tus propios servidores se conservan. Pi lee el archivo del proyecto cuando confías en el proyecto.

## Límites

- **Todavía no hay hooks de Rapid OS.** Nada impide que el agente escriba en `.rapid-os/` o que se detenga a mitad de un run; consulta [qué garantiza cada harness](https://github.com/alyconr/Rapid-OS#harness-guarantees).
- **Extras.** `rapid extras install ponytail --harness pi` escribe los skills en `~/.pi/agent/skills/`, y `rapid extras install codegraph --harness pi` ejecuta `codegraph install --target=pi`, que registra el servidor MCP en `~/.pi/agent/mcp.json` ([guía de extras](../guides/extras.md)).
- El perfil de capacidades `pi` incluido es conservador, como los demás: `rapid harness show pi`.

## Modo avanzado (comandos v3)

Los comandos v3 (`rapid spec`, `rapid run`, `rapid evidence`, `rapid eval run`…) siguen disponibles para CI, depuración y auditoría; no los necesitas en el día a día. El flujo manual es el mismo en todos los harnesses: consulta la [guía de OpenAI Codex](codex.md#modo-avanzado-comandos-v3) y la [referencia del CLI](../cli.md).
