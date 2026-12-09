---
title: Fuerza de los tests
description: Cómo comprueba Rapid OS que los tests que escribió el agente demuestran el cambio, ejecutándolos sobre el código sin la implementación, para que no tengas que leer cada test antes de aprobar.
---

# Fuerza de los tests

La evidencia de un run demuestra que los tests se ejecutaron y pasaron, y que nadie cambió el resultado después. No demuestra que los tests comprueben algo. Un test que afirma `True`, o uno que nunca llama al código nuevo, también pasa.

Desde el ruleset 5 (todo run nuevo de `feature`, `bugfix` o `hardening` con `gate.tests`), Rapid OS te responde dos preguntas antes de aprobar:

1. **¿Fallan los tests del run sin la implementación?** Un test que pasa con el cambio y sin él no prueba el cambio.
2. **¿Cada criterio de aceptación tiene un test así?**

Las responde ejecutando los tests, no con un modelo que los lea. El resultado queda como evidencia en la misma cadena que el resto del run.

## Cómo funciona

Cuando `rapid check --gate gate.tests` pasa, Rapid OS además:

1. crea un worktree temporal de git con el commit en el que empezó el run (`start_head`): el código **sin** la implementación;
2. copia allí los archivos de test que el run añadió o cambió;
3. ejecuta allí el `test_command` del proyecto y lee qué archivos de test fallan.

Cada archivo de test del run recibe un resultado:

| Resultado | Qué significa |
| :--- | :--- |
| falla sin la implementación | Alguno de sus tests falla con el código anterior: demuestra algo que el cambio hizo cierto. |
| falla sin la implementación (solo porque no carga) | Importa código que creó el run, así que no carga con el código anterior. Cuenta, pero es una señal más débil: mira los avisos. |
| el runner no dice cuál | El runner cuenta fallos pero no nombra el archivo (`go test`, `cargo test`). Los tests del run fallan allí en conjunto. |
| **hueco** | Todos sus tests pasan también con el código anterior. No prueba el cambio. |

Los archivos de apoyo de una carpeta de tests (`conftest.py`, `__init__.py`, fixtures, helpers) se copian pero no se juzgan.

## Los criterios de aceptación y sus tests

Los criterios de aceptación de la spec se numeran por su posición: `AC1`, `AC2`... Un test dice qué criterio cubre nombrando su id, en el nombre del test (`test_ac1_incluye_el_nombre`, `shouldRejectOverlapAC2`) o en un comentario o docstring. Cada criterio queda:

- **demostrado**: un archivo de test que lo nombra falla sin la implementación;
- **hueco**: solo lo nombran archivos de test huecos;
- **sin test**: ningún archivo de test del run lo nombra.

Los atajos le piden al agente que escriba los tests así. Nombrar un id es una declaración; fallar sin la implementación es lo que la demuestra.

## Qué ves

`rapid check --gate gate.tests` y `rapid next` (cuando pide tu aprobación) imprimen un bloque como este, y `rapid approve` lo muestra antes de preguntar `[s/N]`:

```text
Fuerza de los tests (E012): hay tests que no demuestran el cambio
  [ok] AC1 el saludo incluye el nombre: falla sin la implementación (tests/test_greet.py)
  [X]  AC2 un nombre vacío saluda sin nombre: solo tests huecos, pasan sin la implementación (tests/test_empty.py)
  Archivos de test del run:
    [ok] tests/test_greet.py: falla sin la implementación
    [X]  tests/test_empty.py: HUECO: pasa también sin la implementación
  Aviso: tests/test_api.py: 2 aserciones menos que al empezar
```

Lee el diff solo donde ves `[X]` o un aviso. `rapid next --json` trae los mismos datos en `action.test_strength`, y `rapid status` muestra el último resultado en una línea (`run.test_strength` con `--json`).

**Los avisos** nunca deciden el gate. Son señales baratas de tests débiles, sacadas del diff de los archivos de test del run:

- menos aserciones que al empezar el run;
- skips nuevos (`@skip`, `it.skip`, `t.Skip`, `@Disabled`...);
- archivos de test que el run borró;
- casos de test nuevos sin ninguna aserción.

## Cuando los tests no demuestran el cambio

Un archivo de test hueco, un criterio sin un test que falle, o un run que no cambió ningún archivo de test bloquean el run: `rapid next` devuelve `blocked` con `RAPID1467` y dice qué archivos y criterios. El agente reescribe esos tests y vuelve a ejecutar `rapid check --gate gate.tests`. `rapid check` sigue saliendo con 0 (los tests pasaron) e imprime la razón como aviso.

Cuando Rapid OS no puede saberlo (con el código anterior el comando de tests no imprimió un resumen que pueda contar, por ejemplo porque allí falta un paso de build o un servicio), `rapid next` también se bloquea y el mensaje da el log.

En los dos casos puedes decidir aceptar los tests como están, en tu propia terminal (un agente no puede: `RAPID1310`):

```bash
rapid check --gate gate.tests --accept-weak-tests "el saludo se revisó a mano con producto"
```

Vuelve a ejecutar el check, muestra el bloque y pregunta `¿Aceptas los tests como están? [s/N]`. El motivo necesita al menos 10 caracteres que no sean solo sí/no (`RAPID1467`). Con `s` se registra una evidencia `review` (`via: rapid:check`, `accepts: test_strength`) después del check, y el run puede terminar como mucho en `PASS_WITH_WAIVERS`. Un check posterior de `gate.tests` necesita una decisión nueva.

## Cuándo no aplica

- Runs de `refactor`: sus tests deben pasar con el código anterior; su propia regla (el conteo de la baseline) evita que pierda tests.
- Runs de `research` y `deploy`.
- Un run que empezó sin commit: no hay código anterior donde ejecutar los tests. La comprobación queda como `not_applicable`.
- Los runs creados antes del ruleset 5 conservan las reglas con las que empezaron.
- Un proyecto puede desactivarla para los runs nuevos con `"test_strength": false` en `.rapid-os/config.json`. El contrato de cada run registra si juzga la fuerza de los tests (`test_strength_criteria`, el número de criterios), así que cambiar la config no cambia un run que ya empezó.

## Límites

- La comprobación es por archivo de test, no por test. Un archivo con un test que falla con el código anterior y otro hueco cuenta como que demuestra. Todos los criterios que nombra ese archivo cuentan como demostrados.
- Un test que solo falla al cargar con el código anterior (importa un módulo que creó el run) demuestra menos que uno que falla una aserción. Mira los avisos de «tests sin aserciones» de esos archivos.
- Los errores de carga se distinguen para pytest y unittest. Los demás runners los cuentan como fallos.
- No mide lo a fondo que un test comprueba el código (casos borde, límites). Eso lo haría el testing de mutación; no forma parte de Rapid OS.
