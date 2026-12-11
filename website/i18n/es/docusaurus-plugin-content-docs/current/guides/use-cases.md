---
title: Casos de uso
description: Escenarios prácticos en los que Rapid OS aporta contexto, gobernanza y evidencia.
---

# Casos de uso

Rapid OS es útil cuando el valor no está solo en “generar código”, sino en poder demostrar **qué se pidió, bajo qué restricciones se ejecutó y qué evidencia existe del resultado**.

## 1. Implementar una feature con contexto controlado

Un equipo necesita agregar una funcionalidad sin permitir que el agente improvise arquitectura o reglas de negocio, ni que dé algo por terminado con tests que no prueban nada.

Con shortcuts: `/rapid-feature <objetivo>`; el agente redacta la spec, crea el run, ejecuta tests verificados por fuerza de los tests (`RAPID1467`) y se detiene en los gates humanos. Consulta el [laboratorio de feature](../tutorials/feature-lab.md) y el [laboratorio Atrapa al agente](../tutorials/catch-the-agent-lab.md).

Flujo avanzado (comandos v3):

```bash
rapid scan --write
rapid spec create --title "Nueva feature" --mode feature --status ready
rapid context --spec nueva-feature --harness codex --manifest
rapid run create --spec nueva-feature --harness codex
```

El valor de Rapid OS está en fijar una Spec, compilar contexto con procedencia y crear un contrato de ejecución antes de que el harness cambie código.

## 2. Adoptar en un repositorio existente o refactorizar un sistema legacy

Con shortcuts, ejecuta `rapid scan` (solo lectura) y luego `/rapid-init` para que el onboarding deje el código de negocio sin tocar. Usa `/rapid-bugfix <descripción>` para exigir un test que reproduzca el bug sobre el código anterior, o `/rapid-refactor <alcance>` para bloquear el run si bajan los tests que pasaban. Consulta el [laboratorio de proyecto existente](../tutorials/existing-project-lab.md) y [Un proyecto que ya existe](../getting-started/existing-project.md).

En un sistema heredado, `rapid init` y `rapid scan` ayudan a separar:

- señales detectadas del repositorio;
- reglas confirmadas por el equipo;
- estándares que el agente debe respetar;
- alcance explícito de la refactorización.

Esto reduce el riesgo de que el agente imite patrones obsoletos solo porque existen en el código actual.

## 3. Cambios de alto riesgo

Con shortcuts: `/rapid-hardening <área>`, que trabaja en un worktree aislado (`rapid start --worktree`); para corregir un defecto, `/rapid-bugfix <descripción>`; para investigar sin tests obligatorios, `/rapid-research <pregunta>`.

Una migración de esquema, autenticación, infraestructura o seguridad puede elevar el riesgo a `high` o `critical`.

Rapid OS puede requerir:

- workspace aislado;
- baseline;
- revisión manual;
- pruebas;
- security review;
- migration review;
- verificación final.

El run no puede avanzar ignorando las precondiciones del contrato.

## 4. Equipos con varios agentes distintos

Un equipo puede combinar **Claude Code, Codex, Cursor, VS Code, Antigravity, OpenCode y Pi** en el mismo repositorio y compartir un único flujo, una misma configuración de idioma (`rapid config language`) y los mismos estándares:

- Ejecuta `rapid shortcuts install --harness <id> --hooks` (o `rapid init --shortcuts --hooks`) para generar los mismos shortcuts `/rapid-*` y los hooks de cada harness; consulta [Si combinas harnesses](./shortcuts.md#si-combinas-harnesses) y [El modelo de confianza](../concepts/trust-model.md).
- Ejecuta `rapid mcp --ide all` para configurar los servidores MCP en cada agente elegido que los admite.
- Usa el arquetipo `corporate` y `rapid signing setup` para que cada persona que aprueba firme los gates humanos con su clave SSH contra `.rapid-os/allowed_signers`; consulta [Aprobaciones firmadas](./signed-approvals.md) y la [ruta de adopción](../getting-started/next-steps.md).

Rapid OS modela perfiles incorporados para `claude`, `codex`, `cursor`, `vscode`, `antigravity`, `opencode`, `pi` y harnesses personalizados.

Esto permite responder:

> ¿Este harness declara soporte para todas las capabilities que exige este run?

La resolución puede ser `compatible`, `incompatible` o `unresolved`.

## 5. Prototipos y hackathons que se gradúan a MVP

Cuando necesitas velocidad para validar una hipótesis sin perder el rastro de qué funcionó y qué no, empieza con el arquetipo `prototype`:

- Explora con `/rapid-explore "<hipótesis>" --timebox 2h` y registra decisiones, aprendizajes, callejones sin salida y deuda con `rapid note` (en `JOURNAL.md`).
- Genera `DEMO.md` a partir de los hechos con `rapid prototype summary`.
- Cuando la idea merece seguir adelante, gradúala desde tu propia terminal con `rapid prototype graduate` (`GRADUATION.md`) y pasa a runs gobernados.

Consulta el [laboratorio De prototipo a MVP](../tutorials/prototype-lab.md) y [Prototipos y hackathons](./prototype.md).

## 6. Preparar un despliegue sin que el agente despliegue

Cuando un servicio ya funciona en local y necesita imagen de contenedor, IaC, entornos y plan de reversión, `/rapid-deploy` guía la preparación sin tocar nunca tu nube ni ejecutar `terraform apply`:

- `rapid deploy recommend` ordena plataformas para tu stack y arquetipo (`prototype`, `mvp` o `corporate`).
- `rapid deploy scaffold` genera el `Dockerfile`, el pipeline o los archivos de Terraform con marcadores explícitos.
- `rapid deploy verify` comprueba que no queden marcadores, que las acciones estén fijadas por SHA, que la CI no use claves de larga duración y que producción exija aprobación manual.

Desplegar sigue siendo cosa de tu pipeline tras el merge, o tuya. Consulta el [laboratorio Prepara un despliegue](../tutorials/deploy-lab.md) y [Modo deploy](./modes/deploy.md).

## 7. Aplicaciones móviles

Los equipos que desarrollan apps móviles con React Native (Expo), Flutter, Android (Kotlin) o iOS (Swift) cuentan con catálogo de stacks móviles, línea base de seguridad basada en OWASP MASVS y preparación de entregas a tiendas (`Fastfile`, listas de verificación y comprobaciones) sin que Rapid OS suba builds por ti. Consulta [Aplicaciones móviles](./mobile.md).

## 8. Evidencia para CI o procesos de revisión

Esta es la ruta del modo avanzado: en CI se usan los comandos v3, no los shortcuts. Consulta [Integración CI/CD](./ci-cd-integration.md).

Después de que una herramienta externa ejecuta pruebas o revisiones, sus resultados pueden registrarse como evidencia:

```bash
rapid evidence add --run checkout-r1-run-001 --input test-evidence.json
rapid evidence verify --run checkout-r1-run-001
rapid eval run --run checkout-r1-run-001 --require-pass
```

Rapid OS valida binding, secuencia, digests, tamaños y reglas semánticas antes de emitir un veredicto.

## 9. Context engineering reutilizable

Los flujos heredados continúan siendo útiles para:

- generar reglas de agentes;
- mantener estándares del proyecto;
- preparar MCP para editores;
- instalar skills;
- registrar referencias visuales;
- generar guías de despliegue;
- crear prompts estructurados.

## Cuándo Rapid OS no es necesario

Puede ser excesivo para tareas exploratorias muy pequeñas donde no se necesita trazabilidad, política ni evidencia. Su mayor valor aparece cuando la organización necesita **consistencia, control, repetibilidad y auditoría**.
