---
title: El modelo de confianza
description: Qué impone Rapid OS en cada uno de los siete harnesses, las tres capas de protección, lo que cada una no protege y lo que debe configurar un equipo.
---

# El modelo de confianza

Rapid OS se ejecuta en la misma máquina, y con el mismo usuario, que el agente que gobierna. No es un sandbox. La amenaza que aborda es un agente que ignora sus instrucciones: aprueba su propio trabajo, registra evidencia que no produjo o cambia los registros después.

Esta página da la protección en tres partes:

- lo que se **impone** en cada harness;
- las **tres capas** de protección;
- lo que un equipo debe **configurar** para tenerlo todo.

El mismo modelo de amenazas, con cómo informar de una vulnerabilidad, está en [SECURITY.md](https://github.com/alyconr/Rapid-OS/blob/main/SECURITY.md).

## Qué impone cada harness

En todos los harnesses, los shortcuts le dicen al agente que no apruebe su propio trabajo, que no pase el gate de tests con plumbing y que no escriba en `.rapid-os/`. La tabla recoge lo que se **impone** cuando el agente lo ignora.

| Harness | Aprobar un gate humano desde el agente | Pasar el gate de tests con plumbing | Escribir directamente en `.rapid-os/` |
| :-- | :-- | :-- | :-- |
| **Claude Code** (con hooks) | **Rechazado**: `rapid approve` detecta `CLAUDE_CODE_CHILD_SESSION=1`, un proceso antecesor de Claude Code y la falta de TTY (`RAPID1310`), y el hook `PreToolUse` niega el comando. Best-effort, no una atestación. | **Rechazado** (ver abajo). | **Negado por el hook `PreToolUse`** en las herramientas de archivos y en los comandos de shell. El análisis de la shell es best-effort: un comando construido en tiempo de ejecución puede pasar. |
| **Codex** (con hooks) | **Rechazado por el hook `PreToolUse`**, una vez que confías en él en `/hooks`. Sin hooks, solo la comprobación de TTY: Rapid OS no reconoce los procesos de este harness, así que un agente con una terminal real o un envoltorio pty puede pasarla. | **Rechazado** (ver abajo). | **Negado por el hook `PreToolUse`** en `apply_patch` y en los comandos de shell. El análisis de la shell es best-effort. Sin hooks, no se impide. |
| **Cursor** (con hooks) | **Rechazado por el hook `beforeShellExecution`.** Sin hooks, solo la comprobación de TTY, con el mismo límite que Codex. | **Rechazado** (ver abajo). | **Negado por los hooks** en `Write`, `Edit` y `Delete` y en los comandos de shell. El análisis de la shell es best-effort. Sin hooks, no se impide. |
| **VS Code** (con hooks, sesiones de Copilot) | **Rechazado por el hook `preToolUse`.** Sin hooks, solo la comprobación de TTY, con el mismo límite que Codex. | **Rechazado** (ver abajo). | **Negado por el hook `preToolUse`** en las herramientas de edición y en los comandos de shell. El análisis de la shell es best-effort. Sin hooks, no se impide. |
| **Antigravity** (con hooks) | **Rechazado por el hook `PreToolUse`.** Sin hooks, solo la comprobación de TTY, con el mismo límite que Codex. | **Rechazado** (ver abajo). | **Negado por el hook `PreToolUse`** en `write_file`, `edit_file` y `run_command`. El análisis de la shell es best-effort. Sin hooks, no se impide. |
| **OpenCode** | **Rechazado** cuando se lanza desde OpenCode: `rapid approve` reconoce un proceso antecesor `opencode` y exige una TTY (`RAPID1310`). | **Rechazado** (ver abajo). | **Negado por el plugin de Rapid OS** (`.opencode/plugins/rapid-os.js`) en las herramientas de edición y en los comandos de shell. No hay hook de stop. Sin el plugin, no se impide. |
| **Pi** | **Rechazado** cuando se lanza desde Pi: `rapid approve` reconoce un proceso antecesor `pi` (o Node ejecutando `pi-coding-agent`) y exige una TTY (`RAPID1310`). | **Rechazado** (ver abajo). | **Negado por la extensión de Rapid OS** (`.pi/extensions/rapid-os.ts`), una vez que confías en el proyecto. Sin ella, no se impide. |

- **Las reglas del plumbing son las mismas en los siete.** En los runs con ruleset 3 o posterior:
  - los gates de tests solo cuentan la evidencia que produjo `rapid check` a partir de un resumen de tests contado o del `test_command` exacto;
  - `rapid evidence add` rechaza los productores reservados (`rapid:*`), una `review` de `user` y los campos de revisión que solo escribe Rapid OS (`RAPID1430`);
  - `rapid run gate` rechaza los gates humanos (`RAPID1431`);
  - un comando de tests distinto del de la línea base bloquea `rapid finish` hasta que lo aceptes en tu terminal (`RAPID1435`).
- **Los hooks.** Cada harness tiene dos:
  - uno niega los comandos reservados y las escrituras en `.rapid-os/`;
  - otro mantiene al agente trabajando hasta que el run necesita a una persona. OpenCode no tiene evento para este.

  En OpenCode y Pi son un plugin y una extensión que escribe Rapid OS. `rapid setup finish` los añade para cada agente elegido; si no, usa `rapid init --hooks` o `rapid shortcuts install --hooks`. Si `rapid` no está en el `PATH`, los hooks no pueden arrancar, y `rapid doctor` avisa (`RAPID1339`).
- **Una sesión limpia por historia.** Después de `rapid finish`, el hook pre-tool también rechaza `rapid start` en la sesión del agente que terminó el run (`RAPID1468`).

## Las tres capas

Cada capa detecta o impide algo distinto. Ninguna cubre lo que hacen las otras.

### 1. Integridad de la evidencia

**Qué protege:** los registros de un run, tal como se escribieron.

- Los registros son append-only y direccionados por contenido, y sus artefactos están ligados por SHA-256.
- Desde la 3.5, cada registro lleva el digest del anterior. Un registro cambiado, eliminado o escrito a mano rompe la cadena, y el run se detiene (`RAPID1452`). `rapid evidence verify`, `rapid validate` y `rapid doctor` nombran el primer registro que no encadena.
- El contrato de cada run liga por digest la revisión de su spec, su contexto compilado y su política.

**Qué no protege:** la cadena hace visible un cambio, pero no es una firma. Quien puede escribir en `.rapid-os/` puede reescribir todos los registros posteriores al que cambió, y la cadena vuelve a verificar. La capa 2 es la que liga los registros a una persona.

### 2. Firmas de las aprobaciones

**Qué protege:** que cada aprobación humana la hizo una persona listada en `.rapid-os/allowed_signers`, y que nada de lo que avaló cambió después.

- `rapid approve` firma cada aprobación con la clave SSH de la persona. La declaración firmada cubre:
  - el run y su contrato;
  - el gate, la decisión y su motivo;
  - el árbol de trabajo aprobado;
  - el digest de cada registro de evidencia anterior a la aprobación.
- `rapid finish` verifica cada firma. Si la revisión, un registro anterior o la clave cambiaron, el run queda abierto sin veredicto (`RAPID1454`).
- La firma es obligatoria en proyectos `corporate` (`RAPID1453`) y opcional en los `mvp`. La misma clave sella el diario de exploración (`rapid note seal`).

**Qué no protege:**

- Una clave sin passphrase, o ya desbloqueada en un ssh-agent, la puede usar cualquier programa que se ejecute como tú, incluido el agente. Una passphrase o una clave FIDO (`ed25519-sk`) añaden el paso humano.
- Quien puede hacer commit en el repositorio puede añadir una clave a `allowed_signers`. Revisa sus cambios como revisarías código que despliega.
- Los proyectos que no firman: ahí, reescribir la cadena entera pasa inadvertido.

### 3. Controles de ejecución

**Qué protegen:** las decisiones reservadas a una persona, y el ledger, mientras el agente trabaja.

- **Aprobaciones solo desde la terminal de una persona.** `rapid approve` se niega sin TTY o bajo una sesión de agente reconocida (`RAPID1310`).
- **Hooks en todos los harnesses**, como en la tabla de arriba.
- **Nada de plumbing para pasar los gates**, como se enumera arriba.
- **Tests que demuestran el cambio.** En los runs de `feature`, `bugfix` y `hardening`, los tests deben fallar sin la implementación, nombrar cada criterio de aceptación (comprobado por caso de test cuando el runner nombra los casos fallidos), evitar aserciones tautológicas o archivos de test que fallan al cargar sin aserciones, y no debilitar los tests que ya existían (`RAPID1467`). Cuando cambian entre 2 y 8 archivos de producción, la reversión selectiva por archivo también marca con `[!]` los archivos de producción sin cobertura para tu revisión. Solo la persona puede aceptarlos de otro modo. Consulta [Fuerza de los tests](../guides/test-strength.md).

**Qué no protegen:**

- El análisis de los comandos de shell de los hooks es best-effort: un comando construido en tiempo de ejecución puede pasar.
- Sin hooks, el agente puede escribir directamente en `.rapid-os/`. Lo mismo pasa cuando el harness no ejecuta los hooks: no son de confianza, o `rapid` no está en el `PATH`.
- La detección de sesiones de agente es best-effort, no una atestación.
- La fuerza de los tests comprueba por caso de test solo cuando el runner informa los nombres de casos fallidos (`pytest`, `unittest`, `vitest`, `jest`, `go test -v`, `cargo test`), no realiza testing de mutación línea a línea y no ve una comparación que se relajó a un valor más laxo (`== 3` cambiado por `> 0`). Eso lo detecta tu revisión.

## Qué debe configurar un equipo

| Para tener… | Haz esto |
| :--- | :--- |
| Los hooks en cada agente | `rapid setup finish` con tus agentes elegidos, o `rapid shortcuts install --hooks --harness <id>` |
| Hooks que de verdad se ejecuten | Confía en ellos en Codex (`/hooks`), confía en el proyecto en Pi (`/trust`), confía en la carpeta en VS Code y mantén `rapid` en el `PATH` (`rapid doctor`) |
| Aprobaciones firmadas | El arquetipo `corporate`, o `rapid signing setup` para cada aprobador en su propia terminal. Usa una clave con passphrase o una clave FIDO, y haz commit de `.rapid-os/allowed_signers` |
| Finales de línea que no rompan los digests | `.rapid-os/** -text` en `.gitattributes` (`rapid setup finish` lo añade; `rapid doctor` avisa con `RAPID1436`) |
| Una revisión que detecte lo que las reglas no pueden | Lee el resumen de aprobación. Marca cada criterio de aceptación y los tests que no lo demuestran |

Consulta [Aprobaciones firmadas](../guides/signed-approvals.md), [Shortcuts por harness](../guides/shortcuts.md) y [Límites y fronteras del producto](product-boundaries.md).
