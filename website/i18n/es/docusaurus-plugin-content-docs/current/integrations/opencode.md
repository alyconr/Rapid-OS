# Integración con OpenCode

Cómo trabajar con **Rapid OS** desde [OpenCode](https://opencode.ai/docs): los comandos `/rapid-*`, el contexto del proyecto y MCP.

---

## Qué genera Rapid OS

| Qué | Dónde | Documentación de OpenCode |
| :--- | :--- | :--- |
| Contexto del proyecto | `AGENTS.md` (el mismo archivo que Codex, con el mismo encabezado: con ambos se escribe una sola vez) | [Rules](https://opencode.ai/docs/rules) |
| Los 10 shortcuts | `.opencode/commands/rapid-*.md`, o `~/.config/opencode/commands/` con `--global` | [Commands](https://opencode.ai/docs/commands) |
| Servidores MCP | `opencode.json` (proyecto) o `~/.config/opencode/opencode.json` (global), bajo `mcp.servers` | [MCP servers](https://opencode.ai/docs/mcp-servers) |

Elige OpenCode en el onboarding (`rapid setup set agents opencode`, o la opción 6 de `rapid init`), o instala los shortcuts en un proyecto que ya existe:

```bash
rapid shortcuts install --harness opencode            # en el proyecto
rapid shortcuts install --global --harness opencode   # para tu usuario, en todos los proyectos
```

## Flujo principal: shortcuts

Los shortcuts son *comandos* de OpenCode: escribe `/rapid-init` para conducir el onboarding y `/rapid-feature <objetivo>` (u otro modo) para trabajar dentro de un run gobernado. El bucle que siguen, la aprobación humana y los errores comunes están en la [guía de shortcuts](../guides/shortcuts.md).

OpenCode ejecuta la línea `` !`rapid next --json` `` del comando antes de enviar el prompt, como Claude Code, así que el agente empieza con el estado del run. `rapid` debe estar en el `PATH` de la terminal donde abres OpenCode (`rapid --version`).

OpenCode también le lista al modelo los skills de `.claude/skills` y `.agents/skills`. Si el proyecto tiene además los skills `/rapid-*` de Claude Code o de Codex, `rapid shortcuts install` avisa con `RAPID1321`: no se rompe nada, invoca el comando.

### Aprobación humana

`/rapid-approve` **no aprueba**: muestra los gates pendientes y su evidencia y te da el comando para tu terminal. `rapid approve` exige una terminal interactiva tuya y falla con `RAPID1310` cuando corre bajo OpenCode: Rapid OS reconoce el proceso `opencode` entre los procesos padre (también instalado con `npm install -g @opencode/cli` o en `~/.opencode/bin`), y lo usa además para registrar `opencode` como el harness de un run.

## MCP

```bash
rapid mcp --ide opencode --scope project   # opencode.json
rapid mcp --ide opencode --scope global    # ~/.config/opencode/opencode.json
```

Cada servidor se escribe como `{"type": "local", "command": [...], "environment": {...}}` bajo `mcp.servers`, fusionado servidor por servidor: las demás claves del archivo y tus propios servidores se conservan. OpenCode también lee `opencode.jsonc`; Rapid OS no reescribe un archivo JSONC, porque se perderían sus comentarios: si solo existe `opencode.jsonc`, `rapid mcp` lo informa con `RAPID1413`, imprime el bloque para pegarlo y no escribe nada.

## Límites

- **Todavía no hay hooks de Rapid OS.** Nada impide que el agente escriba en `.rapid-os/` o que se detenga a mitad de un run; consulta [qué garantiza cada harness](https://github.com/alyconr/Rapid-OS#harness-guarantees).
- **Extras.** `rapid extras install ponytail --harness opencode` escribe los skills en `~/.config/opencode/skills/`, y `rapid extras install codegraph --harness opencode` ejecuta `codegraph install --target=opencode`, que registra el servidor MCP en `~/.config/opencode/opencode.jsonc` bajo `mcp.servers` ([guía de extras](../guides/extras.md)). Si después ejecutas `rapid mcp --ide opencode --scope global` y no hay un `opencode.json`, Rapid OS deja ese `opencode.jsonc` como está e imprime el bloque para pegarlo.
- El perfil de capacidades `opencode` incluido es conservador, como los demás: `rapid harness show opencode`.

## Modo avanzado (comandos v3)

Los comandos v3 (`rapid spec`, `rapid run`, `rapid evidence`, `rapid eval run`…) siguen disponibles para CI, depuración y auditoría; no los necesitas en el día a día. El flujo manual es el mismo en todos los harnesses: consulta la [guía de OpenAI Codex](codex.md#modo-avanzado-comandos-v3) y la [referencia del CLI](../cli.md).
