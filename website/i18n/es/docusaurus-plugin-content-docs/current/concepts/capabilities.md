---
title: Qué hace Rapid OS 3.18
description: Cada capacidad de Rapid OS 3.18, agrupada por el problema que resuelve, con el comando, la versión en que llegó y el código de diagnóstico que verás.
---

# Qué hace Rapid OS 3.18

Cada sección empieza por un problema con el que se encuentran los equipos cuando un agente de IA escribe su código. Debajo están las partes de Rapid OS que se ocupan de ese problema. Cada fila da el comando o shortcut, la versión en que llegó y el código `RAPIDxxxx` que verás cuando la regla detenga algo. Los códigos están en el [catálogo de diagnósticos](../troubleshooting/diagnostics.md).

No necesitas aprender estos comandos para aprovecharlos. Escribes `/rapid-<modo>` en tu agente; el agente ejecuta los comandos; tú apruebas en tu terminal. Consulta [Primeros pasos](../getting-started.md).

## Reglas de diseño en 3.18

Propón [reglas de diseño](architecture.md) con `rapid arch suggest --level basic|standard|strict` y actívalas en tu terminal. Las reglas comprueban importaciones, llamadas y métodos en Python, TypeScript, JavaScript o Java. En FastAPI también puedes exigir Adapter, Decorator, Unit of Work, CQRS y Value Object. `rapid arch rules` muestra todas las reglas, que se comprueban al cerrar tareas. Usa `rapid arch ci` para contrastar un cambio con las reglas de la rama base. Los incumplimientos generan `RAPID1420`.

## Revisar el trabajo en la 3.15

- [Pi](../integrations/pi.md) consulta `rapid status --json --full` para mostrar las evidencias, el veredicto, la acción siguiente y el diario de exploración. El panel opcional también mide el consumo observado en la sesión actual.
- [Comprehend](../guides/comprehend.md) te ayuda a explicar un commit, una ejecución o un prototipo. Distingue las decisiones documentadas de las inferencias y guarda material de repaso cuando lo pides.
- Los [extras](../guides/extras.md) conservan las reglas compartidas aunque falte una instalación local. La activación automática de CodeGraph comprueba el registro MCP del agente.

## "Hecho" sin pruebas

El agente dice que los tests pasan. Rapid OS lo comprueba.

| Capacidad | Cómo | Desde | Código |
| :--- | :--- | :--- | :--- |
| El gate de tests solo cuenta los tests que ejecutó Rapid OS | `rapid check --gate gate.tests` ejecuta el `test_command` del proyecto; la evidencia escrita a mano (`rapid evidence add`) no lo satisface | 3.2 | `RAPID1430`, `RAPID1431` |
| Sin cambio no hay PASS | Un run cuyo árbol no difiere del de partida no pasa | 3.2 | `RAPID1441` |
| Un bugfix corrige la causa | La spec nombra la `root_cause`; los tests del run deben reproducir el bug en el commit de partida | 3.2 | `RAPID1438`, `RAPID1439` |
| Los tests deben demostrar el cambio | Cada archivo de tests nuevo o cambiado debe fallar en el commit de partida, y cada criterio de aceptación (`AC1`, `AC2`…) debe estar nombrado en uno de esos archivos | 3.8 | `RAPID1467` |
| Los tests existentes no se pueden debilitar | Un test que perdió aserciones (incluidas las comentadas o tras un `return` incondicional), cuya comparación pasó a comprobar solo que algo es verdadero, o que se eliminó o se saltó, bloquea el run | 3.9 (endurecido en 3.13) | `RAPID1467` |
| Evasiones estáticas, criterios huecos en archivos con varios tests y archivos de producción sin cobertura | Las aserciones tautológicas y los archivos `fails_to_load` sin aserciones bloquean (`RAPID1467`); la atribución por caso revisa cada criterio dentro de archivos que fallan; la reversión selectiva por archivo avisa con `[!]` sobre archivos de producción no cubiertos | 3.13 (ruleset 7) | `RAPID1467` |
| El resumen de aprobación da el resultado por criterio y las reglas de negocio | Lees el diff donde está marcado (`[X]`, `[!]`), junto a las `business_rules` de la spec si las hay | 3.8 (ampliado en 3.13) | — |

Detalle: [Fuerza de los tests](../guides/test-strength.md).

## El agente aprueba su propio trabajo

Cada gate humano lo decide una persona en su propia terminal.

| Capacidad | Cómo | Desde | Código |
| :--- | :--- | :--- | :--- |
| Gates humanos solo desde la terminal de una persona | `rapid approve` exige una TTY y se niega cuando un proceso antecesor es un harness de agente | 3.1, ampliado en 3.2 y 3.5 | `RAPID1310` |
| Hooks en los siete harnesses | Claude Code, Codex, Cursor, VS Code, Antigravity, OpenCode y Pi le niegan al agente los comandos reservados y las escrituras en `.rapid-os/` | Claude Code 3.1, los demás 3.5 | — |
| Aprobaciones firmadas con la clave SSH de la persona | `rapid signing setup` una vez; `rapid approve` firma; `rapid finish` verifica. Obligatorias en proyectos `corporate` | 3.5 | `RAPID1453`–`RAPID1455` |
| Un comando de tests distinto del de la línea base necesita a la persona | `rapid finish` se detiene hasta que lo aceptes en tu terminal | 3.2 | `RAPID1435` |

Detalle: [Aprobaciones firmadas](../guides/signed-approvals.md) y [El modelo de confianza](trust-model.md).

## Registros que se pueden reescribir

Lo que registró el run no puede cambiar en silencio después.

| Capacidad | Cómo | Desde | Código |
| :--- | :--- | :--- | :--- |
| Evidencia encadenada | Cada registro de evidencia lleva el digest del anterior | 3.5 (ruleset 4) | `RAPID1452` |
| Una aprobación ligada a la evidencia que vio | La firma cubre el digest del conjunto de evidencia; si la evidencia cambia después, no verifica | 3.5 | `RAPID1454` |
| Un diario de decisiones, encadenado y sellado | `rapid note` encadena cada entrada; `rapid note seal` lo firma | 3.6, sellos 3.7 | `RAPID1459`, `RAPID1465` |

## Amnesia de contexto y deriva

El agente trabaja con lo que el proyecto decidió, no con lo que supone.

| Capacidad | Cómo | Desde | Código |
| :--- | :--- | :--- | :--- |
| Onboarding conversacional | `/rapid-init` propone el stack por componente, el comando de tests y los documentos del proyecto, una decisión cada vez | 3.2 | — |
| Procedencia visible | Lo que redactó el agente queda como borrador, y llega al contexto marcado como supuesto, hasta que lo confirmes | 3.2 | — |
| Opciones verificadas en línea antes de decidir | El agente comprueba el stack recomendado y la alternativa en sus fuentes oficiales y lo registra | 3.4 | — |
| Un presupuesto de contexto a la medida del run | Las fuentes esenciales (spec, criterios, tareas, stack, reglas de seguridad) entran siempre, más un 20 % | 3.10 | — |
| Una ventana de contexto limpia por historia | El estado vive en `.rapid-os/` y en Git; la sesión que terminó un run no puede empezar el siguiente | 3.10 | `RAPID1468` |

Detalle: [Documentos del proyecto y su procedencia](project-docs.md) y [Qué sabe el agente de tu proyecto](../getting-started/first-context.md).

## Deriva de arquitectura y de seguridad

Las reglas que eligió el proyecto se comprueban en cada run.

| Capacidad | Cómo | Desde | Código |
| :--- | :--- | :--- | :--- |
| Una regla de arquitectura por stack | Un monolito modular por defecto; `gate.architecture` lee los imports en cada run | 3.2 | — |
| Una línea base de seguridad | `security.md` sigue OWASP ASVS 5.0.0, el OWASP Top 10, NIST SSDF y SLSA; MASVS 2.1.0 cuando hay una app móvil | 3.2, MASVS 3.3 | `RAPID1444` |
| Workflows de seguridad por lenguaje | Un `rapid-security-<lenguaje>.yml` por lenguaje de componente; Rapid OS los escribe, la CI los ejecuta | 3.2 | `RAPID1443` |
| Claves filtradas | Avisos por un `.env` versionado y por una clave de API que un cliente puede leer | 3.6 | `RAPID1458`, `RAPID1463` |
| Trabajo arriesgado aislado | `hardening` se ejecuta en un worktree que crea Rapid OS; `rapid finish --merge` fusiona tras tu sí | 3.2 | `RAPID1450` |
| Reglas de diseño ejecutables | Capas, dependencias inyectadas, patrones y casos de pytest con nombre se comprueban en `rapid task done`, `gate.tests` y `rapid finish` | 3.16 | `RAPID1420` |
| Reglas de diseño protegidas en CI | `rapid arch ci` comprueba un cambio contra una copia de confianza de las reglas; `rapid setup ci --design` añade el workflow de GitHub Actions | 3.16 | `RAPID1420` |
| Reglas del proyecto en varios lenguajes | Reglas `custom` y `layer` en Python, TypeScript, JavaScript y Java; Adapter y Decorator en FastAPI | 3.17 | `RAPID1420` |
| Una propuesta antes de exigir | `rapid arch suggest` muestra la cobertura y los hallazgos; la persona activa las reglas con `rapid setup set design-rules` | 3.17 | — |
| Niveles de exigencia | `rapid arch suggest --level` propone reglas `basic`, `standard` o `strict`; `/rapid-init` ofrece los niveles; con `strict` un puerto puede tener varias operaciones | 3.18 | — |
| Unit of Work, CQRS y Value Object | Reglas de FastAPI que comprueban estos patrones en el código; Unit of Work y CQRS necesitan además un caso de pytest con un sustituto | 3.18 | `RAPID1420` |

Detalle: [Arquitectura de referencia](architecture.md) y [Base de seguridad](security-baseline.md).

## Prototipos que nunca llegan a producto

Explora con libertad, conserva lo que aprendiste y gradúa a propósito.

| Capacidad | Cómo | Desde | Código |
| :--- | :--- | :--- | :--- |
| Un arquetipo `prototype` | Un onboarding corto, un monolito por capas y un mínimo de seguridad que nunca se relaja | 3.6 | — |
| Sesiones de exploración | `rapid explore start "<hipótesis>" --timebox 48h`; en proyectos `mvp` y `corporate` el código vive en su propio worktree | 3.6, worktree 3.7 | `RAPID1460` |
| [TDD selectivo](../tutorials/adaptive-tdd-lab.md) | `/rapid-explore` propone la estrategia. Los avisos se basan en cambios observados y no bloquean la sesión. | 3.14 | — |
| De la exploración a un run gobernado | `rapid start <modo> --from-exploration <id>` le pasa al agente la hipótesis, las notas y los commits | 3.7 | `RAPID1466` |
| Una demo y una graduación | `rapid prototype summary` escribe `DEMO.md`; `rapid prototype graduate` (la persona) lo pasa a `mvp` con un `GRADUATION.md` | 3.6 | `RAPID1461` |

Detalle: [Prototipos y hackathons](../guides/prototype.md).

## Desplegar

Rapid OS genera y verifica los artefactos de despliegue; nunca despliega.

| Capacidad | Cómo | Desde | Código |
| :--- | :--- | :--- | :--- |
| Un modo de despliegue | `/rapid-deploy` acuerda contigo la plataforma (AWS, Azure, GCP, Cloudflare y PaaS), la IaC y la CI/CD; después `rapid deploy scaffold` y `rapid deploy verify` | 3.2 | `RAPID1447` |
| CI sin claves | GitHub Actions, GitLab y Jenkins despliegan en AWS, Azure y GCP con tokens OIDC de corta duración | GitHub 3.2, GitLab y Jenkins 3.4 | `RAPID1445` |
| Apps móviles | Stacks Expo, Flutter, Android e iOS; publicaciones en App Store y Google Play con EAS o fastlane, cada subida tras una aprobación | 3.3 | `RAPID1451` |
| [Aplicaciones de escritorio](../guides/desktop.md) | Tauri, Electron y PySide6 con pruebas del paquete en Windows, macOS y Linux. La persona firma y publica. | 3.14 | — |

Detalle: [Modo deploy](../guides/modes/deploy.md) y [Apps móviles](../guides/mobile.md).

## Equipos con distintos agentes e idiomas

| Capacidad | Cómo | Desde |
| :--- | :--- | :--- |
| Siete harnesses | Claude Code, Codex, Cursor, VS Code, Antigravity, OpenCode y Pi, cada uno con sus shortcuts y sus hooks | OpenCode y Pi 3.5 |
| Un comando para el MCP de cada editor | `rapid mcp --ide all` | 3.11 |
| Extras de terceros, solo si los aceptas | El skill ponytail y el MCP CodeGraph (`rapid extras`), nunca instalados por defecto | 3.2 |
| Inglés o español | `rapid config language es` para la CLI, los shortcuts y las guías de despliegue; los archivos generados siguen en inglés | 3.12 |

Detalle: [Shortcuts por harness](../guides/shortcuts.md), [Integraciones](../integrations/index.md) e [Idioma](../cli.md#idioma).

## Lo que Rapid OS no hace

Rapid OS no invoca agentes ni LLMs, no juzga con un LLM, nunca hace commits por su cuenta, nunca despliega y nunca aprueba gates humanos. La lista completa está en [Límites y fronteras del producto](product-boundaries.md).
