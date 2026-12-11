---
title: Ruta de adopción
description: Qué hacer después de tu primer trabajo con Rapid OS. Un primer día con los laboratorios, una primera semana en tu propio repositorio, la adopción en un equipo y rutas especiales para prototipos y despliegues. Cada paso dice qué deberías ver.
---

# Ruta de adopción

Ya conoces lo esencial: `/rapid-init` una vez por proyecto, `/rapid-<modo>` para cada trabajo y `rapid approve` cuando el agente te lo pida. Esta página ordena lo que viene después. Cada paso dice qué deberías ver cuando ha salido bien.

## Día 1: tú solo, unos 30 minutos

| Paso | Haz | Deberías ver |
| :--- | :--- | :--- |
| 1 | [Instala Rapid OS](../installation/index.md) y sus shortcuts para tu agente | `rapid doctor` sin errores; `/rapid-init` en tu agente |
| 2 | [Laboratorio de feature](../tutorials/feature-lab.md) | Un run que se detiene para tu aprobación y termina con veredicto `pass` |
| 3 | [Laboratorio Atrapa al agente](../tutorials/catch-the-agent-lab.md) | Un test hueco y un test debilitado bloqueados con `RAPID1467`; la aprobación del propio agente rechazada con `RAPID1310` |

Después del día 1 conoces el ciclo, y sabes que el "hecho" de un agente se comprueba: no se da por bueno.

## Semana 1: tu propio repositorio

| Paso | Haz | Deberías ver |
| :--- | :--- | :--- |
| 4 | [Laboratorio de proyecto existente](../tutorials/existing-project-lab.md), y después los mismos pasos en tu repositorio ([guía](existing-project.md)) | `rapid scan` lee sin escribir; tras `/rapid-init` solo cambian archivos de Rapid OS |
| 5 | Un bug real con `/rapid-bugfix` ([laboratorio](../tutorials/bugfix-lab.md)) | La tarea de corrección solo se cierra cuando un test falla en el código anterior y pasa ahora |
| 6 | Un cambio real con `/rapid-feature` o `/rapid-refactor` ([laboratorio](../tutorials/refactor-lab.md)) | El bloque de fuerza de los tests (`[ok]` por criterio) antes de aprobar |
| 7 | Lee [Cuando el agente se detiene](when-the-agent-stops.md) | Sabes aprobar, rechazar, eximir y abortar |

Elige el modo según el trabajo:

| Si vas a… | Usa | Qué exige Rapid OS |
| :--- | :--- | :--- |
| Construir algo nuevo | `/rapid-feature` | Tests que fallan sin el cambio, y tu aprobación final |
| Corregir un bug | `/rapid-bugfix` | La causa raíz, y un test que reproduce el bug antes de la corrección |
| Reorganizar código sin cambiar lo que hace | `/rapid-refactor` | Que los tests que pasaban no retrocedan |
| Mejorar la seguridad | `/rapid-hardening` | Una copia aislada y una revisión humana |
| Investigar o comparar opciones | `/rapid-research` | Hallazgos registrados; no exige tests |
| Preparar un despliegue | `/rapid-deploy` | Un plan acordado y artefactos verificados; nunca despliega |

Cada modo tiene su guía en [Modos de ingeniería](../guides/modes/index.md).

## Adopción en un equipo

| Paso | Haz | Por qué |
| :--- | :--- | :--- |
| 8 | Elige el arquetipo `corporate` para los productos gobernados (`/rapid-init`, o `rapid setup set archetype corporate`) | Las aprobaciones tienen que ir firmadas: `rapid approve` se niega hasta que ejecutas `rapid signing setup` (`RAPID1453`) |
| 9 | Versiona los shortcuts con el repositorio: `rapid init --shortcuts` en la raíz del proyecto | Todos usan el mismo flujo, sea cual sea su agente |
| 10 | Instala los hooks de cada agente que use el equipo: `rapid shortcuts install --harness claude --hooks` (uno por agente) | Al agente se le detiene antes de ejecutar un comando reservado a una persona. Lo que aplica cada agente está en [el modelo de confianza](../concepts/trust-model.md) |
| 11 | Cada persona que aprueba ejecuta `rapid signing setup` una vez y hace commit de su línea de `.rapid-os/allowed_signers` | Las aprobaciones se firman con claves SSH y `rapid finish` las comprueba: [Aprobaciones firmadas](../guides/signed-approvals.md) |
| 12 | `rapid setup ci`, y después [Integración CI/CD](../guides/ci-cd-integration.md) | Los workflows de seguridad corren en cada cambio, y la CI comprueba los runs sin agente |
| 13 | Cada persona elige el idioma de los mensajes y los shortcuts: `rapid config language es` (o `en`) | Personas que hablan español e inglés comparten un mismo proyecto |
| 14 | Opcional: `rapid mcp --ide all` | Escribe la configuración de servidores MCP para cada agente del proyecto que la admite ([referencia del CLI](../cli.md)) |

Después de actualizar Rapid OS, repite el comando con el que instalaste los shortcuts para refrescar los que cambiaron.

## Rutas especiales

- **Hackathons y pruebas de concepto:** el [laboratorio De prototipo a MVP](../tutorials/prototype-lab.md), y después la [guía de prototipos](../guides/prototype.md). Deberías ver un diario de decisiones y callejones sin salida, un `DEMO.md` y un proyecto que solo tú puedes graduar.
- **Llevarlo a producción:** el [laboratorio Prepara un despliegue](../tutorials/deploy-lab.md), y después el [modo deploy](../guides/modes/deploy.md). Deberías ver un `Dockerfile` y un pipeline verificados, una aprobación antes de producción, y nada desplegado por Rapid OS.
- **Apps móviles:** [Móvil](../guides/mobile.md) cubre los stacks, la línea base MASVS y las publicaciones en las tiendas.

## Si algo falla

Los mensajes de Rapid OS llevan un código `RAPIDxxxx`. Búscalo en el [catálogo de diagnósticos](../troubleshooting/diagnostics.md); los casos más comunes con shortcuts están en [problemas frecuentes](../troubleshooting/tutorials.md).

---

## Modo avanzado

No lo necesitas para trabajar con shortcuts. Si quieres entender qué registra Rapid OS en cada paso (contratos, evidencia, evaluación), este es el ciclo completo con los comandos v3.

<details>
<summary>Ver el ciclo de gobernanza por dentro</summary>

## El ciclo completo de 8 fases

1. `rapid scan`: qué contiene el repositorio.
2. `rapid spec`: el contrato del trabajo.
3. `rapid context`: el contexto que recibe el agente.
4. `rapid policy` y `rapid run`: las reglas y el run.
5. `rapid harness resolve`: si el agente puede hacer lo que el run necesita.
6. El agente trabaja, fuera de Rapid OS.
7. `rapid evidence add`: lo que se ejecutó, registrado.
8. `rapid eval run` y `rapid validate`: el veredicto.

---

## Las etapas avanzadas de gobernanza

### 1. Políticas de ejecución (`rapid policy`)
Fija las reglas corporativas y de riesgo del equipo en `.rapid-os/policy.json`: qué niveles de riesgo (`low`, `medium`, `high`, `critical`) exigen espacios de trabajo aislados y qué quality gates son indispensables.

### 2. Contratos y ciclo de vida del Run (`rapid run`)
Crea un run con `rapid run create --spec <spec-id> --harness <harness-id>`. Esto genera un `ExecutionContract` inmutable y abre el registro de estado (`RunState`) para seguir el avance de las tareas (`T001`...) y el estado de los gates (`gate.tests`...).

### 3. Resolución de capacidades (`rapid harness`)
Usa `rapid harness resolve` para comprobar si el perfil del agente elegido declara soporte para las operaciones que exige el contrato. Si el contrato exige modificar archivos y el harness no declara `repository.write`, el proceso señala la incompatibilidad antes de empezar.

### 4. Ingesta de evidencia física (`rapid evidence`)
Cuando termina el trabajo del agente, recoge los resultados de la ejecución (logs de comandos, reportes de tests, diffs de Git) con `rapid evidence add`. Los archivos se copian a `.rapid-os/evidence/<run-id>/artifacts/` con su tamaño y su hash SHA-256 inmutable. La plomería sola nunca satisface un gate de tests ni un gate humano: solo lo hacen los comandos de uso diario.

### 5. Evaluaciones deterministas de comportamiento (`rapid eval`)
Ejecuta `rapid eval run --run <run-id>`. El motor de evaluación analiza la evidencia recogida y emite un veredicto (`PASS`, `PASS_WITH_WAIVERS`, `UNVERIFIED` o `FAIL`), de modo que ninguna tarea cuenta como completa sin prueba.

---

## Recursos recomendados

- **[Cómo funciona Rapid OS](../concepts/how-it-works.md):** las capas, un run paso a paso y la cadena de confianza.
- **[Ciclo de gobernanza v3 en detalle](../governance-loop.md):** transiciones de estado, hashes cruzados y reglas lógicas.
- **[Capacidades y permisos de los harnesses](../guides/permissions-capabilities.md):** catálogo canónico de capacidades y perfiles de las herramientas de IA.
- **[Estructura de archivos y límites](../guides/project-layout.md):** qué directorios crea Rapid OS y cuáles son inmutables.
- **[Referencia completa del CLI](../cli.md):** todos los comandos, argumentos, opciones y códigos de salida del ejecutable `rapid`.

</details>
