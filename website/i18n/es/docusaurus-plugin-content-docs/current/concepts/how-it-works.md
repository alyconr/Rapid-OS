---
title: Cómo funciona Rapid OS
description: La arquitectura conceptual de Rapid OS 3.12. Quién hace qué, las tres capas, un run paso a paso, la cadena que hace creíble un veredicto y dónde vive el estado.
---

# Cómo funciona Rapid OS

Esta página es la imagen que conviene tener en la cabeza. Muestra quién hace qué, las tres capas, qué pasa durante un run y por qué se puede confiar en su veredicto. El detalle está en las páginas que enlaza.

## Quién hace qué

Tres actores se reparten el trabajo, y cada uno hace solo su parte:

```text
   TÚ                           TU AGENTE                        RAPID OS (CLI local)
   ──                           ─────────                        ────────────────────
   pides el trabajo      ──►    redacta la spec          ──►     registra la spec y el contrato
   (/rapid-feature …)           escribe el código                ejecuta él mismo el comando de tests
                                ejecuta rapid start/check/finish registra la evidencia, encadenada
                                se detiene si hace falta         comprueba que los tests demuestran
                                una persona                      el cambio
   apruebas o rechazas   ◄──    te da el comando exacto          le niega esa decisión al agente
   en TU terminal                                                calcula el veredicto (sin LLM)
   revisas y haces commit
```

- **Tú** decides: qué construir, si aceptas el resultado y qué entra en el commit.
- **Tu agente** (Claude Code, Codex, Cursor, VS Code, Antigravity, OpenCode o Pi) hace el trabajo de ingeniería. Conduce el run con los shortcuts.
- **Rapid OS** fija las reglas del run, observa y registra lo que pasa y devuelve un veredicto. Nunca escribe tu código, nunca aprueba por ti y nunca llama a un modelo.

## Tres capas

```text
  Shortcuts y hooks          /rapid-feature, /rapid-bugfix, …      lo que escribes en el agente;
  (un juego por harness)     hooks pre-tool y stop                 los hooks mantienen al agente dentro de las reglas
          │
          ▼
  Porcelain                  rapid start · next · check · task     conduce un run: pregunta qué falta,
  (los verbos diarios)       attach · finish · approve · status    ejecuta el comando de tests, registra evidencia
          │
          ▼
  Plumbing                   rapid spec · run · evidence · eval    registros inmutables y reglas deterministas:
  (el motor de gobernanza)   policy · harness · context · scan     specs, contratos, evidencia, veredictos
          │
          ▼
  .rapid-os/ + Git           specs/ runs/ evidence/ evals/         el ledger append-only, versionado con el código
```

- Los **shortcuts** son archivos que le enseñan el ciclo a tu agente: preguntar a `rapid next` qué hacer, hacerlo, comprobarlo, repetir. Los **hooks** le niegan al agente los comandos reservados a una persona y cualquier escritura dentro de `.rapid-os/`.
- **El porcelain** es lo que ejecutan los shortcuts. En su centro está el Conductor, una función pura que le pregunta al evaluador qué falta todavía y responde con la siguiente acción. `rapid next` nunca cambia nada, así que el agente puede preguntar tantas veces como necesite.
- **El plumbing** es el motor v3. Guarda specs y contratos inmutables, un historial append-only de cada run, evidencia ligada por SHA-256 y un evaluador de comportamiento que aplica reglas fijas. Solo lo usas directamente en el modo avanzado: CI, depuración, auditoría.

Detalle: [Arquitectura de orquestación](../architecture/orchestration.md) y [arquitectura v3](../architecture/rapid-os-v3.md).

## Un run, paso a paso

Un run es un trabajo gobernado: una spec, en un modo, desde el inicio hasta el veredicto.

```text
 1  /rapid-feature <objetivo>           tú, en el agente
 2  rapid next  → author_spec           el agente redacta la spec: objetivo, AC1…ACn, tareas
 3  rapid start feature                 Rapid OS registra la revisión de la spec, el contrato y el
                                        commit de partida; la línea base ejecuta el comando de tests
 4  implement_task  (T001, T002, …)     el agente escribe código y tests;
    rapid check / rapid task done       Rapid OS ejecuta el comando de tests y registra la evidencia
 5  verify  → rapid check --gate gate.tests
                                        el gate de tests; después, la fuerza de los tests: los tests
                                        nuevos deben fallar en el commit de partida y nombrar cada AC
                                        (RAPID1467)
 6  await_human_approval                el agente SE DETIENE y te muestra el comando
 7  rapid approve gate.final-verification
                                        tú, en tu terminal: un resumen, [s/N], firmado con tu clave
                                        SSH cuando el proyecto firma (corporate, siempre)
 8  /rapid-next  → rapid finish         registra los archivos cambiados, evalúa e imprime el veredicto:
                                        pass · pass_with_waivers · fail · unverified
 9  revisas y haces commit; la siguiente historia empieza en una sesión limpia (/clear, /new,
    un chat nuevo)
```

Cada modo cambia algunos pasos:

- `bugfix` reproduce primero el bug con un test que falla (`rapid check --expect fail`).
- `refactor` no puede perder tests que pasaban.
- `hardening` trabaja en un worktree aislado y termina con `rapid finish --merge`.
- `research` adjunta sus hallazgos con `rapid attach`.
- `deploy` genera y verifica los artefactos de despliegue.

Consulta [Modos de ingeniería](../guides/modes/index.md) y [Cuando el agente se detiene](../getting-started/when-the-agent-stops.md).

## Por qué se puede confiar en el veredicto

Un `pass` vale lo que tiene detrás. Cada eslabón cierra una forma de llegar a "hecho" sin hacer el trabajo:

```text
  el comando de tests se ejecutó  solo rapid check, ejecutando el test_command del proyecto,
                                  satisface gate.tests (la evidencia añadida a mano no)
          │
  los tests demuestran el cambio  cada archivo de tests nuevo falla en el commit de partida;
                                  cada criterio de aceptación está nombrado en uno   RAPID1467
          │
  ningún test se debilitó         los tests existentes conservan sus aserciones, no se
                                  saltan ni se eliminan                              RAPID1467
          │
  algo cambió de verdad           no hay PASS para un árbol igual al de partida      RAPID1441
          │
  nada se reescribió              cada registro de evidencia se encadena al anterior RAPID1452
          │
  una persona aprobó              solo desde una terminal, nunca desde el agente     RAPID1310
                                  firmado sobre la evidencia que vio (corporate)     RAPID1454
          │
  el veredicto                    reglas deterministas sobre esa evidencia; ningún LLM juzga
```

Estas comprobaciones son sólidas, pero cada una tiene un límite: el análisis de comandos de shell de los hooks es best-effort, y una clave sin passphrase la puede usar un agente que se ejecuta como tú. [El modelo de confianza](trust-model.md) enumera, harness por harness, qué se impone y qué no.

## Dónde vive el estado

El estado del trabajo no está en el chat:

| Qué | Dónde |
| :--- | :--- |
| Las decisiones del proyecto (stack, comando de tests, regla de arquitectura, base de seguridad) | `.rapid-os/config.json`, `.rapid-os/setup.json`, `.rapid-os/standards/` |
| Los documentos del proyecto (brief, reglas de negocio, modelo de datos, arquitectura) | `docs/`, con su procedencia: aportado, redactado u omitido |
| Cada spec y sus revisiones inmutables | `.rapid-os/specs/<id>/` |
| Cada run: contrato, contexto compilado, historial de estados | `.rapid-os/runs/<run-id>/` |
| La evidencia y los veredictos | `.rapid-os/evidence/<run-id>/`, `.rapid-os/evals/<run-id>/` |
| El run activo | `.rapid-os/session.json` (desechable, no versionado) |
| El código | tu árbol de trabajo y Git |

El estado vive en archivos, así que cualquier sesión puede retomar un run con `/rapid-next`. Por eso también cada historia debería empezar en una ventana de contexto limpia: el agente no pierde nada que necesite y deja de arrastrar los supuestos de la historia anterior. Con los hooks instalados, la sesión que terminó un run no puede empezar el siguiente (`RAPID1468`).

La estructura completa: [Estructura de archivos](../guides/project-layout.md).

## Qué se ejecuta y dónde

Los límites, tal como los enuncia [Límites y fronteras del producto](product-boundaries.md):

- **No usa un LLM como juez.** Las evaluaciones son deterministas, Python de la librería estándar.
- **El plumbing no ejecuta nada del repositorio; el porcelain ejecuta solo lo que se le pide.** Es decir: el `test_command`, el argv de `rapid check`, los comandos git que registran los cambios de un run y, en el modo deploy, las comprobaciones de solo lectura de `rapid deploy verify`.
- **Nunca aprueba gates humanos.** Una persona ejecuta `rapid approve` en su terminal.
- **Los hooks le niegan herramientas al agente, pero Rapid OS no invoca agentes.**
- **Rapid OS genera y verifica artefactos de despliegue; nunca despliega.**

## Siguiente

- [El modelo de confianza: qué impone cada harness](trust-model.md)
- [Qué hace Rapid OS 3.12](capabilities.md)
- [Primeros pasos](../getting-started.md)
- [Conceptos fundamentales (los modelos de datos)](core-concepts.md)
