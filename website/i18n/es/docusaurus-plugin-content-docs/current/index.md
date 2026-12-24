---
id: index
slug: /
title: Rapid OS
description: Tu agente dice "hecho". Rapid OS lo comprueba. Evidencia que ejecuta él mismo y tu aprobación, antes de que un cambio escrito por IA cuente como terminado.
---

import Link from '@docusaurus/Link';

# Rapid OS

<div className="hero--rapid">

## Tu agente dice "hecho". Rapid OS lo comprueba.

Rapid OS trabaja junto al agente de código que ya usas: Claude Code, Codex, Cursor, VS Code, Antigravity, OpenCode o Pi. El agente sigue escribiendo el código. Rapid OS le da como contexto las decisiones del proyecto, ejecuta los tests él mismo, registra lo que pasó y pregunta a una persona antes de que el trabajo cuente como terminado.

Es una CLI local sin dependencias obligatorias aparte de Python. Nunca invoca un LLM, nunca hace commits por su cuenta y nunca despliega.

</div>

## Qué resuelve

<div className="rapid-grid">
  <div className="rapid-card">
    <h3>"Hecho" sin pruebas</h3>
    <p>Rapid OS ejecuta él mismo el comando de tests, y cada test nuevo debe fallar sin el cambio. Los tests debilitados bloquean el run (<code>RAPID1467</code>).</p>
  </div>
  <div className="rapid-card">
    <h3>El agente se aprueba a sí mismo</h3>
    <p>Los gates humanos solo se aprueban en tu terminal (<code>RAPID1310</code>), con hooks en siete harnesses y aprobaciones firmadas con tu clave SSH.</p>
  </div>
  <div className="rapid-card">
    <h3>Registros que se pueden reescribir</h3>
    <p>Cada registro de evidencia está encadenado al anterior (<code>RAPID1452</code>), y una aprobación firmada deja de coincidir si la evidencia cambia.</p>
  </div>
  <div className="rapid-card">
    <h3>Amnesia de contexto</h3>
    <p>El stack, las reglas y los documentos que confirmas llegan al agente con su procedencia, en un presupuesto por run, y cada historia empieza en una sesión limpia.</p>
  </div>
  <div className="rapid-card">
    <h3>Deriva de alcance y de arquitectura</h3>
    <p>Cada modo tiene sus reglas: un bugfix reproduce antes el bug, un refactor conserva los tests y <code>gate.architecture</code> comprueba los imports.</p>
  </div>
  <div className="rapid-card">
    <h3>Prototipos y despliegues</h3>
    <p>Explora con una hipótesis y un diario, gradúa a propósito y obtén artefactos de despliegue verificados que nunca se despliegan por ti.</p>
  </div>
</div>

Cada problema, explicado con lo que ves cuando Rapid OS actúa: [Por qué Rapid OS](./concepts/why-rapid-os.md). Cada capacidad, con la versión en que llegó: [Qué hace Rapid OS 3.18](./concepts/capabilities.md). Quién hace qué, y por qué se puede confiar en un veredicto: [Cómo funciona Rapid OS](./concepts/how-it-works.md) y [El modelo de confianza](./concepts/trust-model.md).

## Empieza en 3 pasos

No necesitas aprender comandos: trabajas con **shortcuts** (`/rapid-…`) dentro de tu agente de código, y en tu terminal solo instalas y apruebas.

**1. Instala Rapid OS** ([Instalación](./installation/index.md)). Al final, el instalador pregunta para qué agentes instalar los shortcuts: escribe el tuyo (por ejemplo `claude`). Si te lo saltaste, una sola vez:

```bash
rapid shortcuts install --global --harness claude
```

**2. Describe tu proyecto en el agente.** Te propone el stack, el comando de tests y los documentos; tú decides:

```text
/rapid-init una API en Python para validar nombres de usuario
```

**3. Pide el trabajo:**

```text
/rapid-feature añadir exportación CSV al informe mensual
```

Cuando termina, el agente se detiene y te da el comando para aprobar en **tu** terminal (por ejemplo `rapid approve gate.final-verification`). Después escribe `/rapid-next` para cerrar.

| Quieres… | Escribe en tu agente |
| :--- | :--- |
| Configurar el proyecto | `/rapid-init <descripción>` |
| Una funcionalidad nueva | `/rapid-feature <objetivo>` |
| Corregir un bug | `/rapid-bugfix <qué falla>` |
| Refactorizar sin romper tests | `/rapid-refactor <alcance>` |
| Endurecer seguridad | `/rapid-hardening <área>` |
| Investigar una opción | `/rapid-research <pregunta>` |
| Explorar la idea de un prototipo | `/rapid-explore <hipótesis>` |
| Preparar un despliegue | `/rapid-deploy <plataforma o entorno>` |
| Ver en qué va o seguir | `/rapid-status` · `/rapid-next` |
| Entender el código y saber explicarlo | `/rapid-comprehend` |

En Codex se escriben con `$` (`$rapid-init`). En VS Code, y si prefieres versionar los shortcuts con el repositorio, instálalos en el proyecto con `rapid init --shortcuts`. Detalle por agente en la [guía de shortcuts](./guides/shortcuts.md).

## Elige tu camino

[Sigue una ejecución en Pi](./tutorials/pi-lab.md) o [explica un cambio con Comprehend](./guides/comprehend.md). Consulta la [guía de actualización y compatibilidad](./installation/upgrade.md) antes de probar los comandos nuevos.

<div className="rapid-grid">
  <div className="rapid-card">
    <h3>Uso un agente por mi cuenta</h3>
    <p>Prueba el ciclo gobernado con un ejemplo pequeño en unos 15 minutos.</p>
    <p><Link to="/tutorials/feature-lab">Laboratorio de feature →</Link></p>
  </div>
  <div className="rapid-card">
    <h3>No me fío del "hecho" de mi agente</h3>
    <p>Haz de agente perezoso a propósito: tests huecos, tests debilitados, autoaprobación. Mira cómo se rechaza cada uno.</p>
    <p><Link to="/tutorials/catch-the-agent-lab">Laboratorio Atrapa al agente →</Link></p>
  </div>
  <div className="rapid-card">
    <h3>Tengo un repositorio existente</h3>
    <p>Configura Rapid OS sin tocar tu código de negocio y haz tu primer cambio gobernado.</p>
    <p><Link to="/tutorials/existing-project-lab">Laboratorio de proyecto existente →</Link></p>
  </div>
  <div className="rapid-card">
    <h3>Dirijo un equipo</h3>
    <p>Hooks para cada agente, aprobaciones firmadas, CI y el arquetipo <code>corporate</code>.</p>
    <p><Link to="/getting-started/next-steps">Ruta de adopción →</Link></p>
  </div>
  <div className="rapid-card">
    <h3>Estoy prototipando</h3>
    <p>Un onboarding corto, una hipótesis, un diario y una demo; después, la graduación a <code>mvp</code>.</p>
    <p><Link to="/tutorials/prototype-lab">Laboratorio De prototipo a MVP →</Link></p>
  </div>
  <div className="rapid-card">
    <h3>Necesito desplegar</h3>
    <p>Plataforma, IaC y CI/CD acordadas contigo, generadas y verificadas. Despliegas tú o el pipeline.</p>
    <p><Link to="/tutorials/deploy-lab">Laboratorio Prepara un despliegue →</Link></p>
  </div>
</div>

## Novedades de la 3.18

Elige cuánto exigen las [reglas de diseño](./concepts/architecture.md): `rapid arch suggest --level basic|standard|strict` las propone y tú las activas en tu terminal. En FastAPI ahora también puedes exigir Unit of Work, CQRS y Value Object, además de Adapter y Decorator. Las reglas comprueban código Python, TypeScript, JavaScript y Java.

Consulta las [notas de la versión 3.18.0](./release-v3.18.0.md). Prueba también el [panel de Pi](./integrations/pi.md) y [Comprehend](./guides/comprehend.md).

## Modo avanzado

Por debajo de los shortcuts, los comandos v3 (`rapid scan`, `rapid spec`, `rapid run`, `rapid evidence`, `rapid eval`…) siguen disponibles para CI, depuración y auditoría. Rapid OS **no ejecuta de forma autónoma un LLM**, no aprueba gates humanos, solo crea un worktree con `rapid start --worktree`, ejecuta el `test_command` configurado, el argv de `rapid check` o los casos de pytest seleccionados en `rapid arch ci` (el plumbing no ejecuta nada) y no usa un LLM como juez. Consulta el [ciclo de gobernanza v3](./governance-loop.md), el [recorrido manual](./tutorials/first-governed-project.md) y la [referencia de la CLI](./cli.md).
