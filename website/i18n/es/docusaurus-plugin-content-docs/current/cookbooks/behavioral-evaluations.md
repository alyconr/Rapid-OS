---
title: Evaluaciones de Comportamiento (Behavioral Evals)
description: Cookbook de evaluación determinista de contratos, compuertas y evidencias en RAPID OS.
---

# Evaluaciones de Comportamiento (Behavioral Evals)

El motor de **Evaluación de Comportamiento** (`BehavioralEvaluator`) de RAPID OS realiza auditorías offline y deterministas sobre la ejecución de un run. Evalúa el contrato (`ExecutionContract`), el estado del ciclo (`RunState`) y el conjunto de evidencias inmutables (`RunEvidence[]`) contra un conjunto de reglas canónicas (`BehavioralRuleset`).

---

## Product Truth: La naturaleza de la Evaluación

> **Principio de Verdad del Producto**:
> 1. RAPID OS **no** invoca modelos LLM para evaluar código ("LLM-as-a-judge"). La evaluación es **100% matemática, lógica y reproducible**.
> 2. Una declaración de estado (ej. `GateDisposition.ACKNOWLEDGED`) es una aserción del usuario; si no cuenta con evidencia observable respaldándola, el evaluador la marca como `UNVERIFIED`.
> 3. El veredicto `PASS` certifica que las reglas y compuertas exigidas por la política se satisfacen con las evidencias registradas. **No garantiza matemáticamente que el software esté libre de defectos**.

---

## 1. Los cuatro veredictos de Evaluación (`EvaluationVerdict`)

| Veredicto | Significado | Exigencia en CI (`--require-pass`) |
| :--- | :--- | :--- |
| **`pass`** | Todas las compuertas obligatorias y requerimientos cuentan con evidencias válidas que las satisfacen al 100%. | **Pasa** (Exit code `0`) |
| **`pass_with_waivers`** | Todas las compuertas se satisfacen, pero una o más compuertas permitidas fueron formalmente exentas con un waiver justificado. | **Pasa** (Exit code `0`) |
| **`unverified`** | Existen compuertas reconocidas en el estado que carecen del registro de evidencia observable correspondiente. | **Falla** (Exit code `1`, diagnóstico `RAPID1225`) |
| **`fail`** | Al menos una compuerta obligatoria fue rechazada, omitida, o una prueba falló según la evidencia registrada. | **Falla** (Exit code `1`, diagnóstico `RAPID1226`) |

---

## 2. Ejecución de la Evaluación (`rapid eval run`)

Por defecto, la evaluación se ejecuta en modo de solo lectura para inspeccionar el resultado en terminal:

```bash
# Evaluación en memoria (Read-only)
rapid eval run --run my-run-001

# Evaluación con formato JSON
rapid eval run --run my-run-001 --json
```

### Persistir el reporte de evaluación (`--write`)
Para registrar el reporte inmutable en `.rapid-os/evals/<run-id>/reports/eval_report_0001.json`:

```bash
rapid eval run --run my-run-001 --write
```

### Modo estricto para integración continua (`--require-pass`)
En flujos de CI/CD o hooks pre-merge, puedes exigir que el comando falle si el veredicto no es `pass` o `pass_with_waivers`:

```bash
rapid eval run --run my-run-001 --require-pass
```

---

## 3. Inspección y Repetición Semántica (Replay)

RAPID OS permite consultar el histórico de reportes de evaluación generados para un run:

```bash
# Listar reportes generados
rapid eval list --run my-run-001

# Inspeccionar el detalle de una revisión de reporte
rapid eval show --run my-run-001 --revision 1
```

### Protección contra manipulación manual
Cada vez que se carga un reporte (`rapid eval show` o `rapid validate`), RAPID OS ejecuta una **repetición semántica obligatoria** (*semantic replay*): vuelve a computar las aserciones sobre el contrato, el estado y las evidencias reales en disco. Si alguien alteró manualmente el archivo de reporte para cambiar un `FAIL` por `PASS`, el sistema detecta la discrepancia y emite el diagnóstico `RAPID1223`.

---

## 4. Estructura de un Reporte de Evaluación (`EvaluationReport`)

Un reporte generado contiene los siguientes bloques fundamentales:

```json
{
  "schema_version": 1,
  "run_id": "my-run-001",
  "revision": 1,
  "verdict": "pass",
  "ruleset_version": 1,
  "ruleset_digest": "3a4b5c6d...",
  "contract_digest": "e1f2a3b4...",
  "state_digest": "9f8e7d6c...",
  "evidence_set_digest": "4c3b2a1f...",
  "summary": {
    "total_assertions": 8,
    "satisfied": 8,
    "waived": 0,
    "unverified": 0,
    "failed": 0
  },
  "assertions": [
    {
      "id": "A001_contract_integrity",
      "category": "contract",
      "status": "satisfied",
      "target": "ExecutionContract",
      "reason": "Digest coincide y spec está en estado ready"
    },
    {
      "id": "A002_gate_implementation_tests",
      "category": "gate",
      "status": "satisfied",
      "target": "implementation_tests",
      "reason": "Evidencia E001 (test_result) acredita 42 tests exitosos"
    }
  ]
}
```

---

## 5. Versiones de Ruleset: Comparativa v1 vs v2

A partir de Rapid OS v3.2, el motor de evaluación soporta múltiples versiones de reglas (`BehavioralRuleset`):

| Característica | Ruleset v1 | Ruleset v2 |
| :--- | :--- | :--- |
| **Versión por defecto** | Compatible con runs históricos | Regla activa por defecto en `rapid eval run` |
| **Compuertas Humanas (`GateKind`)** | Aceptaba revisiones emitidas por cualquier productor (incluyendo `harness:*`) | **Rechaza** productores `harness:*` para compuertas de revisión humana (`peer_review`, `security_review`, `migration_review`, `manual_approval`, `final_verification`). Quedan `UNVERIFIED` si las firma un harness |
| **Compuertas Automáticas / Machine** | Acepta `harness:*` y herramientas | Acepta `harness:*` y herramientas |
| **Fallas Esperadas (`expectation: "fail"`)** | Evaluadas como fallas regulares | Soportadas para verificación de reproducción de defectos (TDD/Bugfix); el evaluador produce aserciones `reproduction.<task-id>` |
| **CLI `--ruleset`** | `--ruleset 1` | `--ruleset 2` (por defecto en los runs creados antes del ruleset 3) |

### Ruleset v3

Todo run creado con Rapid OS 3.2 registra `ruleset_version: 3` en su contrato y se evalúa con él; un run cuyo contrato no tiene `ruleset_version` se creó con una versión anterior y conserva el ruleset 2. El ruleset 3 cambia tres reglas:

| Regla | Ruleset v2 | Ruleset v3 |
| :--- | :--- | :--- |
| **Gates de tests** (`gate.tests`, `gate.baseline`) | Un `test_result` que pasa (y, para la baseline, un `command_result`) con un log como artefacto, de cualquier productor | Solo evidencia producida por `rapid:check`, con `counted: true` (la salida tenía un resumen de tests) o `test_command: true` (el argv era exactamente `test_command`), al menos un test ejecutado cuando hay conteo y un `tree` registrado. Cualquier otra cosa es `UNVERIFIED` (`RAPID1432`), nunca `PASS`; la evidencia que falla sigue siendo `FAIL` |
| **Gates humanos** | Un `review` aprobado de `user`, `ci:*` o `external:*` | Solo un `review` aprobado escrito por `rapid approve` (producer `user`, `via: rapid:approve`); `rapid evidence add` no puede escribirlo (`RAPID1430`) y `rapid run gate` no puede reconocer un gate humano (`RAPID1431`) |
| **Fallar cerrado** | Una evidencia de tests sin `tree` no se juzga | `rapid next`, `rapid approve` y `rapid finish` la tratan como código no verificado (`RAPID1434`); `rapid finish` además rechaza el código que cambió después de la aprobación (`RAPID1433`) y un comando de tests distinto al de la baseline salvo que la persona lo acepte (`RAPID1435`) |

`rapid eval run --ruleset 3` evalúa cualquier run con él.

### Rulesets v4 a v7 (v7 por defecto en los runs nuevos)

Cada run creado por Rapid OS 3.5 a 3.7 registra `ruleset_version: 4`. Sus reglas de comportamiento son las del ruleset 3, así que lo que esta documentación dice del ruleset 3 vale también para el 4. Añade la cadena de evidencia: cada registro lleva el `content_digest` del anterior, y un registro que no encadena detiene el run (`RAPID1452`, ver [Evidencia](evidence-engine.md)). Los runs creados antes conservan su ruleset y no tienen cadena.

Cada run creado por Rapid OS 3.8 registra `ruleset_version: 5`: las reglas del ruleset 4 más `rule.gate.test_strength.v1`. Un run de `feature`, `bugfix` o `hardening` con un gate de tests obligatorio registra además `test_strength_criteria` en su contrato (el número de criterios de aceptación), salvo que `.rapid-os/config.json` tenga `"test_strength": false`. Su informe tiene entonces una aserción `gate.<gate de tests>.strength`: `pass` cuando cada archivo de test nuevo o cambiado falla sobre el commit en el que empezó el run y cada criterio lo nombra un archivo así, `fail` si no (`RAPID1467`), `unverified` cuando la comprobación no pudo saberlo o no se hizo sobre el último check de tests, `not_applicable` para un run sin commit de partida, y `waived` cuando la persona aceptó los tests (`rapid check --accept-weak-tests`) o se dispensó el gate de tests. Ver [Fuerza de los tests](../guides/test-strength.md).

Cada run creado por Rapid OS 3.9 a 3.12 registra `ruleset_version: 6`: las reglas del ruleset 5 con `rule.gate.test_strength.v2` en lugar de la v1. La aserción `gate.<gate de tests>.strength` también es `fail` cuando el run debilitó los tests que ya existían (las entradas `weakened` del check `tests_strength`: menos aserciones en un test que ya existía, una aserción que comparaba y ahora solo comprueba que algo es verdadero, un test o un archivo de test que desapareció, skips nuevos), aunque por lo demás la comprobación no pudiera saberlo. Con el ruleset 5 esas entradas son solo avisos, así que `rapid eval run --ruleset 5` sobre un run nuevo muestra cómo lo habría juzgado 3.8.0.

Los runs nuevos registran `ruleset_version: 7`: las reglas del ruleset 6 con `rule.gate.test_strength.v3` en lugar de la v2. Además de los debilitamientos clásicos, `gate.<gate de tests>.strength` también falla (`RAPID1467`) ante `tautology_assertions` (aserciones tautológicas como `assert True` o `assertEqual(1, 1)`) y `no_assertions_on_load` (un archivo de test `fails_to_load` sin aserciones reales, o con un caso que nombra un criterio con cero aserciones reales), mientras el análisis estático elimina comentarios, ignora código muerto tras un `return` incondicional al nivel base y la atribución por caso detecta criterios huecos dentro de archivos con múltiples tests. En los rulesets 5 y 6 esas entradas endurecidas no bloquean, preservando el replay semántico inmutable de runs históricos (`rapid eval run --ruleset 6` reproduce con las reglas v2). Los archivos de producción sin cobertura (`uncovered_files`) detectados por la reversión selectiva por archivo son avisos informativos y nunca cambian el veredicto.

> [!IMPORTANT]
> Los reportes guardados con `--write` registran su `ruleset_version`. Al ejecutar `rapid eval show` o `rapid validate`, el replay semántico utiliza exactamente la versión declarada en el reporte para garantizar reproducibilidad histórica inmutable.

