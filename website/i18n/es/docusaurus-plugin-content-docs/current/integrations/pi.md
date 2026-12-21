# Integración con Pi

Cómo trabajar con **Rapid OS** desde [Pi](https://github.com/earendil-works/pi) (el agente de código `pi`, paquete npm `@earendil-works/pi-coding-agent`): los prompt templates `/rapid-*`, el contexto del proyecto, MCP y la confianza en el proyecto.

---

## Qué genera Rapid OS

| Qué | Dónde | Documentación de Pi |
| :--- | :--- | :--- |
| Contexto del proyecto | `AGENTS.md` (el mismo archivo que Codex y OpenCode, con el mismo encabezado: con varios se escribe una sola vez) | [README](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/README.md) |
| Los 12 shortcuts | `.pi/prompts/rapid-*.md`, o `~/.pi/agent/prompts/` con `--global` | [Prompt templates](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/prompt-templates.md) |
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

## Panel opcional de terminal

Sigue el [laboratorio de Pi](../tutorials/pi-lab.md) para completar una ejecución. Para explicar el resultado o preparar una entrevista, consulta la [guía de Comprehend](../guides/comprehend.md).

Abre una terminal en la raíz del proyecto. Usa una versión de Rapid OS que muestre `--full` en `rapid status --help`. La extensión está diseñada para Pi 1.10.0 y también se prueba con Pi 1.4.0. Pi aporta las herramientas de ejecución y puedes instalar el panel sin ejecutar npm.

```sh
rapid pi ui install --dry-run
rapid pi ui install
rapid pi ui status --json
```

Revisa el código antes de confiar en el proyecto con `/trust`. Ejecuta `/reload` dentro de Pi y abre `/rapid`. El instalador solo gestiona `.pi/extensions/rapid-os-ui/`. Los hooks y los atajos se instalan por separado. El panel ofrece las plantillas de Rapid que haya cargado Pi, incluidas las globales. Al seleccionar una, queda preparada en el editor. Revísala y pulsa Enter para enviarla.

### Trabajo en Pi

El modo compacto es el predeterminado. Muestra una línea de progreso sobre el editor y conserva el pie nativo de Pi. `/rapid` abre el panel, que usa dos columnas a partir de 110 columnas de terminal y una por debajo.

| Vista | Comando | Qué responde |
| :--- | :--- | :--- |
| Resumen | `/rapid` | Dónde está el run, cuánto consumió y la siguiente acción. Después de `rapid finish`, el veredicto, los resultados y los próximos pasos. |
| Tareas | `/rapid tasks` | Progreso, tarea activa, descripciones completas y sus evidencias. |
| Controles | `/rapid gates` | Estado, última evidencia y qué decisiones te corresponden. |
| Consumo | `/rapid usage` | Tokens y coste de la sesión y del run por modelo, además de la ventana de contexto. |
| Calidad | `/rapid quality` | Criterios de aceptación demostrados con pruebas, reglas de negocio y veredicto. Se conserva al terminar. |
| Evidencias | `/rapid evidence` | Registros agrupados por tipo, con sus identificadores. |
| Acciones | `/rapid actions` | Qué puedes hacer en el estado actual. |
| Ajustes | `/rapid settings` | Interfaz, alertas, idioma y diagnóstico de la integración. |

Las teclas **1** a **8**, Tab y las flechas laterales cambian de vista. Las verticales desplazan, Enter expande o elige, **R** actualiza y Escape vuelve al chat.

| Estado | Símbolo | Texto simple |
| :--- | :--- | :--- |
| Aprobado | ✓ verde | `[ok]` |
| En curso | ● violeta | `[*]` |
| Pendiente | ○ amarillo | `[ ]` |
| Requiere tu aprobación | ◈ ámbar | `[!]` |
| Bloqueado o fallido | ✗ rojo | `[x]` |
| Actualizando | ↻ azul | `[~]` |

El color siempre va acompañado de una palabra. Define `RAPID_PI_ASCII=1` antes de abrir Pi para usar la versión de texto simple.

- **Una comprobación aprobada no cierra el control.** Sigue pendiente hasta que Rapid OS evalúa el run, y el panel lo indica junto a la última evidencia.
- **El panel nunca aprueba.** Acciones deja un atajo en el editor para que tú lo envíes. Aprueba o rechaza en una terminal propia.
- **Cada modo muestra sus datos**: criterios y reglas en feature, causa raíz y reproducción en bugfix, pruebas antes y después en refactor, hallazgos con CWE y CVSS en hardening, la pregunta en research, el plan en deploy, y la hipótesis, el tiempo restante y la estrategia de pruebas en explore.
- `/rapid ui full` sustituye la cabecera y el pie cuando lo confirmas. `/rapid ui compact` o `/rapid ui off` restaura los de Pi. Usa el modo compacto si tienes otra extensión de pie.
- El panel usa el idioma de Rapid OS. El predeterminado es inglés. Ejecuta `rapid config language es` para usar español o añade `--project` para limitarlo a este proyecto. Tus textos, la interfaz de Pi y las plantillas ya instaladas no se traducen.

### Repasar con Comprehend

En un proyecto de confianza, actualiza los atajos y los hooks con `rapid shortcuts install --harness pi --hooks` y el panel con `rapid pi ui install`. Ejecuta `/reload` en Pi. Si Pi carga otra copia del atajo, revisa los duplicados en Ajustes.

Acciones prepara `/rapid-comprehend` o `/rapid-comprehend entrevista` cuando Pi ha cargado el atajo y se puede repasar, por ejemplo antes de aprobar o al cerrar una exploración. Revisa el borrador antes de enviarlo. En Resumen y Acciones, `Comprehend · 2/4` indica dos bloques terminados según el asistente. Las rutas de exportación dependen de escrituras que Pi haya confirmado. El panel no crea ejecuciones, notas ni evidencias de estudio.

Si falla el proveedor, cambia de modelo en la misma rama de Pi y escribe `continúa`. El hook actualizado recupera el encargo si conserva la invocación. Tras `/new` o si falta ese contexto, vuelve a indicar el modo y el objetivo. Pi controla la visualización del razonamiento del modelo.

### Explore en Pi

Durante una exploración, Tareas muestra el progreso y Controles explica los tres resultados posibles. Calidad distingue entre detectar archivos de pruebas y comprobar que se ejecutaron. Evidencias muestra el diario de la exploración, los recuentos completos y las 50 entradas más recientes. Pulsa **Enter** para ver texto, autor, fecha y archivos. Acciones permite preparar una nota. Tú decides el resultado con `rapid explore end` en tu terminal.

Tras el cierre se mantienen el resultado, la conclusión y los datos del espacio de trabajo hasta que haya otra actividad más reciente. La conclusión cuenta una vez. Consumo mide la exploración por separado, con las mismas reglas de sesión y medición parcial. La limpieza del espacio se decide aparte.

### Actualización automática

El panel vigila la carpeta `.rapid-os/` del proyecto. Una aprobación, una comprobación o una exploración hecha en otra terminal aparece sin pulsar nada. Los cambios que llegan juntos provocan una sola lectura. Si una lectura falla, el último estado válido sigue en pantalla marcado como **Desactualizado** con el motivo, y Acciones queda vacía hasta que los datos sean actuales. Pulsa **R** o ejecuta `/rapid refresh` para volver a leer cuando quieras.

### Consumo y alertas

**Sesión** contabiliza todo el árbol de la sesión de Pi, incluidas las ramas anteriores, igual que `/session`. Agrupa las respuestas según el modelo que respondió y separa las herramientas y los resúmenes. La entrada incluye lecturas y escrituras de caché. El coste estimado en USD suma los precios informados, que pueden faltar o diferir de la facturación de una suscripción.

**Run actual** cuenta solo lo que el panel observó entre el inicio y el cierre del run en esta sesión. Para lograrlo guarda marcas en la sesión de Pi con el identificador de la sesión, el del run, si este empezaba o terminaba y si la medición es parcial. Nunca contienen conversaciones, código, argumentos de herramientas ni credenciales. La medición es **parcial** si el panel se abrió tarde, se pausó o se recargó durante el run. **No está disponible** para runs de otra sesión.

- `/rapid context 50` fija el aviso de ocupación de la ventana del modelo activo (50 % por defecto). Admite un entero de 1 a 100 u `off`. El aviso se refuerza al 75 % y al 90 %, una vez alcanzado tu umbral. Puedes usar `/compact` manualmente. Después de compactar, Pi puede indicar uso desconocido hasta la siguiente respuesta. Este aviso es independiente del presupuesto de caracteres de Rapid OS para el contexto compilado.
- `/rapid budget 100000` activa avisos de consumo acumulado al 80 % y 100 %, con el exceso. Desactívalos con `/rapid budget off`.
- Cada cruce avisa una vez. Las alertas nunca interrumpen al agente, compactan el chat ni cambian los controles. Los límites y el modo visual duran hasta recargar o cambiar de sesión.

**Herramientas** distingue el índice local de CodeGraph del servidor MCP que detecta Pi. Puedes revisar por separado los resultados de las llamadas por MCP y por CLI. Para Ponytail, el panel distingue las skills instaladas, las que Pi detectó y las que leyó el agente. La lectura por sí sola no acredita que el agente siguiera la skill.

El panel se limita a la terminal interactiva y queda inactivo en RPC, JSON y print.

### Diagnóstico y desinstalación

| Qué ves | Qué hacer |
| :--- | :--- |
| No se encontró `rapid` | Abre Pi desde una terminal donde funcione `rapid --version`. |
| Esta versión de Rapid OS no incluye `status --full` | Consulta las rutas en **Ajustes** y `Get-Command rapid -All`. Pon primero en PATH la CLI compatible y reinicia Pi. Verifica que `rapid status --help` incluya `--full`. |
| Proyecto sin inicializar en una carpeta interior del proyecto | Abre Pi en la raíz del proyecto. El panel muestra su ruta. |
| `RAPID1450` | Estás en el worktree de otro run. Vuelve a la raíz del proyecto. |
| Duplicados entre carpetas en Ajustes | El mismo atajo o skill está instalado para tu usuario y para el proyecto. Conserva la copia que prefieras. No se elimina nada por ti. |

El consumo sigue disponible aunque falte la CLI o esté desactualizada. Para actualizar el panel, repite `rapid pi ui install` y luego `/reload`. Si hay conflictos, revisa y aparta los archivos editados antes de reintentar. Para desinstalar, ejecuta `rapid pi ui remove` y luego `/reload`. Se conservan los archivos modificados.

## Extras en los siete modos

Selecciona Pi en `rapid init --agents pi` o en la configuración del proyecto. Con los extras instalados, `rapid setup finish` y `rapid pi ui install` sincronizan las reglas de `AGENTS.md` y preparan el índice local de CodeGraph. Verifica las instalaciones con `rapid extras list --harness pi`. Los siete atajos siguen las instrucciones del modo y omiten las herramientas ausentes. Para desactivar un extra en el proyecto, usa `rapid extras use ponytail --off` o `rapid extras use codegraph --off`.

## MCP

```bash
rapid mcp --ide pi --scope project   # .pi/mcp.json
rapid mcp --ide pi --scope global    # ~/.pi/agent/mcp.json
```

Cada servidor se escribe como `{"command": ..., "args": [...], "env": {...}}` bajo `mcpServers`, fusionado servidor por servidor: las demás claves del archivo y tus propios servidores se conservan. Pi lee el archivo del proyecto cuando confías en el proyecto.

## Hooks (refuerzo del run)

Pi no ejecuta comandos como hooks: carga extensiones. `rapid setup finish` (con `pi` entre los agentes) o `rapid shortcuts install --harness pi --hooks` escribe la extensión `.pi/extensions/rapid-os.ts`. Pi la carga cuando confías en el proyecto (`/trust`).

- `tool_call` ejecuta `rapid hook pre-tool --harness pi` y bloquea lo que Rapid OS deniega: `rapid approve`, `rapid abort`, `rapid run gate`, `rapid evidence add`, `rapid spec status` y cualquier escritura dentro de `.rapid-os/`.
- `agent_settled` ejecuta `rapid hook stop --harness pi`. Mientras el run aún tiene trabajo para el agente, la extensión le envía el siguiente paso como mensaje. Nunca lo hace después de que detengas al agente. Rapid OS se detiene tras `hooks.max_stop_blocks` bloqueos para la misma acción (3 por defecto).
- Si `rapid` no arranca, la extensión deja pasar la herramienta y `rapid doctor` avisa (`RAPID1339`). El archivo lleva la marca `generated by rapid hooks`: Rapid OS nunca sobrescribe ni borra una extensión con ese nombre escrita por ti.
- **Una ventana limpia para cada historia.** Después de `rapid finish`, haz commit y limpia la ventana de contexto con `/new` antes de la siguiente historia: el estado está en `.rapid-os/` y en Git. El hook pre-tool rechaza `rapid start` en la sesión que terminó el run (`RAPID1468`); en la sesión nueva, `/rapid-next` sigue. Ver [shortcuts, sección 4](../guides/shortcuts.md#una-ventana-de-contexto-limpia-para-cada-historia).

## Límites

- **Los hooks necesitan confianza.** Hasta que confíes en el proyecto, Pi no carga `.pi/extensions/rapid-os.ts`, y nada impide que el agente escriba en `.rapid-os/`; consulta [qué garantiza cada harness](https://github.com/alyconr/Rapid-OS#harness-guarantees).
- **Extras.** `rapid extras install ponytail --harness pi` escribe los skills en `~/.pi/agent/skills/`, y `rapid extras install codegraph --harness pi` ejecuta `codegraph install --target=pi`, que registra el servidor MCP en `~/.pi/agent/mcp.json` ([guía de extras](../guides/extras.md)).
- El perfil de capacidades `pi` incluido es conservador, como los demás: `rapid harness show pi`.

## Modo avanzado (comandos v3)

Los comandos v3 (`rapid spec`, `rapid run`, `rapid evidence`, `rapid eval run`…) siguen disponibles para CI, depuración y auditoría; no los necesitas en el día a día. El flujo manual es el mismo en todos los harnesses: consulta la [guía de OpenAI Codex](codex.md#modo-avanzado-comandos-v3) y la [referencia del CLI](../cli.md).
