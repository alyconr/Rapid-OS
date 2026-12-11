---
title: Por qué Rapid OS
description: Los seis problemas de construir software con agentes de IA, qué hace Rapid OS con cada uno y qué ves cuando funciona.
---

# Por qué Rapid OS

Los agentes de código con IA (Claude Code, Codex, Cursor, VS Code con Copilot, Antigravity, OpenCode, Pi) escriben código rápido. En un equipo real, la velocidad sin pruebas se convierte en riesgo: el agente dice "hecho" y nadie sabe qué se comprobó de verdad.

Rapid OS trabaja junto a tu agente. El agente sigue escribiendo el código. Rapid OS le da como contexto las decisiones del proyecto, fija las reglas de cada trabajo, ejecuta los tests él mismo, registra lo que pasó y pregunta a una persona antes de que algo cuente como terminado.

**Tu agente dice "hecho". Rapid OS lo comprueba.**

---

## Seis problemas y qué hace Rapid OS con ellos

### 1. "Hecho" sin pruebas

**Lo que pasa hoy.** El agente escribe *"Lo implementé y todos los tests pasan"*. A veces los tests no se ejecutaron. A veces el test nuevo pasa con el cambio y sin él, así que no demuestra nada. A veces un test antiguo perdió una aserción para que la suite saliera en verde.

**Lo que hace Rapid OS.**

- El gate de tests solo cuenta los tests que Rapid OS ejecutó él mismo con el `test_command` del proyecto.
- Cada archivo de tests nuevo o cambiado debe fallar en el commit del que partió el run, y cada criterio de aceptación debe estar nombrado en uno.
- Un test existente que perdió aserciones, se saltó o se eliminó bloquea el run.
- Un run que no cambió nada no pasa.

**Lo que ves.** `rapid next` se detiene con `RAPID1467` y nombra el archivo de tests o el criterio que no está demostrado. Un run sin cambio recibe `RAPID1441`. Consulta [Fuerza de los tests](../guides/test-strength.md).

### 2. El agente aprueba su propio trabajo

**Lo que pasa hoy.** El agente tiene una shell. Nada le impide ejecutar el comando que da la revisión por hecha.

**Lo que hace Rapid OS.**

- Los gates humanos solo se aprueban con `rapid approve` en la propia terminal de una persona.
- Los hooks de cada harness le niegan al agente los comandos reservados y las escrituras en `.rapid-os/`.
- En proyectos `corporate`, cada aprobación se firma con la clave SSH de la persona.

**Lo que ves.** Desde el agente, `rapid approve` falla con `RAPID1310`. El agente se detiene y te da el comando exacto que tienes que ejecutar. Consulta [Cuando el agente se detiene](../getting-started/when-the-agent-stops.md) y [Aprobaciones firmadas](../guides/signed-approvals.md).

### 3. Pérdida de contexto y deriva

**Lo que pasa hoy.** El agente olvida las reglas de arquitectura, usa una versión de una librería que el proyecto no usa o rellena los huecos con suposiciones. Una conversación larga lo empeora.

**Lo que hace Rapid OS.**

- El onboarding (`/rapid-init`) registra el stack, el comando de tests, la regla de arquitectura y los documentos del proyecto.
- Lo que redactó el agente llega al contexto marcado como supuesto hasta que lo confirmes.
- Cada run recibe un contexto construido para su spec, dentro de un presupuesto.
- Después de un run, la siguiente historia empieza en una sesión limpia: el estado vive en `.rapid-os/` y en Git, no en el chat.

**Lo que ves.** Las instrucciones del agente nombran sus fuentes y dicen cuáles son borradores. Empezar una historia nueva en la sesión anterior se rechaza con `RAPID1468`. Consulta [Qué sabe el agente de tu proyecto](../getting-started/first-context.md).

### 4. Prompts volátiles en lugar de especificaciones

**Lo que pasa hoy.** Un mensaje de chat no tiene versión, ni criterios de aceptación, ni un alcance declarado. Dos semanas después nadie sabe qué se pidió.

**Lo que hace Rapid OS.** Cada run parte de una spec con un objetivo, criterios de aceptación (`AC1`, `AC2`…) y tareas, guardada como una revisión inmutable. El agente la redacta a partir de tu petición; el run queda ligado a esa revisión exacta.

**Lo que ves.** `rapid status` muestra la spec, sus tareas y su estado. Consulta [Escribir la spec](../getting-started/first-spec.md).

### 5. Desbordamiento del alcance

**Lo que pasa hoy.** Le pides corregir un bug del formulario de login y el agente además refactoriza dos componentes y cambia una dependencia.

**Lo que hace Rapid OS.**

- Cada modo de ingeniería (`feature`, `bugfix`, `refactor`, `hardening`, `research`, `deploy`) tiene sus reglas y sus gates.
- Un bugfix debe nombrar su causa raíz y reproducir antes el bug.
- Un refactor debe conservar los tests que pasaban.
- `hardening` se ejecuta en un worktree aislado.
- `gate.architecture` comprueba los imports contra la regla de arquitectura del proyecto.

**Lo que ves.** Un aviso cuando ninguno de los archivos que cambió el run está bajo las rutas que nombra su spec (`RAPID1442`), y un gate que falla cuando una capa importa lo que no debe. Consulta [Modos de ingeniería](../guides/modes/index.md).

### 6. Ningún registro de lo que pasó

**Lo que pasa hoy.** Después del merge, el único rastro es el diff y un registro de chat.

**Lo que hace Rapid OS.**

- Cada comprobación se registra como evidencia, con el comando, su resultado y un digest SHA-256 de cada artefacto.
- Cada registro lleva el digest del anterior.
- El veredicto se deriva de la evidencia con reglas deterministas, nunca con un LLM.

**Lo que ves.** `rapid finish` imprime un veredicto (`pass`, `pass_with_waivers`, `fail`, `unverified`). Un registro reescrito a mano se informa como `RAPID1452`. Consulta el [Evidence Engine](../cookbooks/evidence-engine.md).

---

## Sin Rapid OS y con Rapid OS

| | Sin Rapid OS | Con Rapid OS 3.12 |
| :--- | :--- | :--- |
| **Tests** | El agente dice que pasan. | Rapid OS los ejecuta y comprueba que fallan sin el cambio. |
| **Aprobación** | Quien tenga la shell. | Una persona, en su terminal, con firma de su clave SSH si el proyecto la exige. |
| **Contexto** | Lo que quepa en el chat. | Las decisiones del proyecto, con su procedencia, en un presupuesto por run. |
| **Especificación** | Un mensaje de chat. | Una revisión inmutable de la spec con criterios de aceptación. |
| **Alcance** | Lo que decida el agente. | Un modo con sus reglas, sus gates y la comprobación de arquitectura. |
| **Registro** | Un diff y un registro de chat. | Evidencia encadenada y un veredicto determinista. |

La lista completa, con la versión en que llegó cada capacidad, está en [Qué hace Rapid OS 3.12](capabilities.md).

## Para quién es

- **Desarrolladores** que usan un agente de IA a diario y quieren fiarse de su "hecho" sin volver a comprobarlo todo a mano.
- **Tech leads y arquitectos** que quieren que las reglas de arquitectura y de seguridad del proyecto se mantengan, use cada persona el agente que use.
- **Equipos** que necesitan trazabilidad desde la petición hasta la spec, los tests y la aprobación.
- **QA y cumplimiento**, que necesitan un registro que no cambie en silencio y un veredicto que no produjo ningún modelo.
- **Equipos de hackathon y de prototipos** que quieren ir rápido, llevar un diario y graduar el prototipo a propósito.

## Cuándo no lo necesitas

- Scripts puntuales o experimentos desechables en los que nadie va a confiar en el resultado.
- Trabajo sin tests y sin intención de añadirlos: la mayoría de las garantías se apoyan en un comando de tests.
- Cambios que revisas línea a línea de todos modos, en una base de código tan pequeña que la deriva no importa.

## Siguiente

- [Qué hace Rapid OS 3.12](capabilities.md)
- [Instalar Rapid OS](../installation/index.md)
- [Primeros pasos](../getting-started.md)
- [Laboratorios prácticos](../tutorials/index.md)
