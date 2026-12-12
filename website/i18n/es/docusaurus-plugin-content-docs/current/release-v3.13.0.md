# Notas de la release Rapid OS v3.13.0

**Versión de release**: `3.13.0`
**Fecha de release:** 12 de diciembre de 2026

**Python:** 3.10 o posterior

Rapid OS v3.13.0 endurece de forma nativa la fuerza de los tests antes de la aprobación humana mediante el **Ruleset 7 (`rule.gate.test_strength.v3`)**—cerrando evasiones estáticas y dinámicas sin añadir dependencias binarias externas—, incorpora cuatro nuevos laboratorios prácticos centrados en dolores reales junto con un portal de documentación reestructurado (EN/ES), y establece la gobernanza comunitaria, un roadmap público, un proceso ligero de RFCs y GitHub Discussions.

El núcleo de gobernanza usa únicamente la biblioteca estándar de Python. Las integraciones opcionales pueden usar Node.js y `npx`, y pueden requerir acceso a la red según la funcionalidad seleccionada.

## Actualización desde 3.12.x

- Vuelve a instalar con el instalador oficial del tag `v3.13.0` (o actualiza con `pip`) y comprueba que `rapid --version` imprime `Rapid OS 3.13.0`.
- Los runs creados antes de 3.13.0 conservan su `ruleset_version` registrado (1–6) y siguen validándose y reproduciéndose igual; no requiere migración bajo `.rapid-os/`.
- Los runs nuevos de `feature`, `bugfix` y `hardening` registran `ruleset_version: 7`: las aserciones comentadas, los `return` tempranos incondicionales, las tautologías, los archivos `fails_to_load` sin aserciones y los criterios huecos por caso bloquean con `RAPID1467`. Los runs que modifican entre 2 y 8 archivos de producción también muestran avisos no bloqueantes `[!]` para archivos sin cobertura en `rapid check`, `rapid next` y `rapid approve`.

## Cambios incluidos

- **Fuerza de tests endurecida (`ruleset_version: 7`, `rule.gate.test_strength.v3`):**
  - Análisis estático sin comentarios (`#`, `//`, `/* ... */`, preservando literales de cadena, `#[test]`/`#[ignore]` en Rust y `#expect`/`#require` en Swift) y truncado de código muerto tras un `return` incondicional al nivel base.
  - Reglas bloqueantes (`RAPID1467`) para aserciones tautológicas (`tautology_assertions`) y archivos de test `fails_to_load` sin aserciones reales (`no_assertions_on_load`), manteniendo el replay exacto para los rulesets 5 y 6.
  - Parsing de fallos por caso de test (`pytest`, `unittest`, `vitest`, `jest`, `go test -v`, `cargo test`) y atribución por caso de criterios de aceptación diferenciando tests huecos de aserciones de guarda (`baseline_passed`).
  - Reversión selectiva por archivo de producción que marca con `[!]` los archivos modificados no probados (`uncovered_files`) en `rapid check`, `rapid next` y `rapid approve`.
  - Visualización de `business_rules` junto a los criterios de aceptación tanto en `rapid next` (texto y `action.business_rules` en `--json`) como en `rapid approve` (EN y ES).
  - Aislamiento frente a drivers externos de diff (`--no-ext-diff` en las llamadas `git diff` de `rapid_os/orchestration/git.py`).
- **Posicionamiento, arquitectura conceptual y cuatro nuevos laboratorios de adopción (EN y ES):**
  - Nuevas páginas conceptuales (`Qué hace Rapid OS 3.13`, `Cómo funciona Rapid OS`, `El modelo de confianza`), navegación reorganizada, README y ruta de adopción reescritos, y comparativa de los 7 harnesses.
  - Cuatro nuevos laboratorios en Python solo con biblioteca estándar bajo `examples/`: `catch-the-agent-lab`, `existing-project-lab`, `prototype-lab` y `deploy-lab`.
- **Distribución y gobernanza comunitaria:**
  - Añadidos `GOVERNANCE.md`, `MAINTAINERS.md`, `ROADMAP.md` y el proceso ligero de RFCs (`rfcs/README.md`, `rfcs/0000-template.md`, `.github/ISSUE_TEMPLATE/rfc.yml`).
  - Activado GitHub Discussions en `alyconr/Rapid-OS` y actualizadas las plantillas de issues para los 7 harnesses y todos los modos de ingeniería.
