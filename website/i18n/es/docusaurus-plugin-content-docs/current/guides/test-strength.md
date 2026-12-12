---
title: Fuerza de los tests
description: Cómo comprueba Rapid OS que los tests que escribió el agente demuestran el cambio, ejecutándolos sobre el código sin la implementación, para que no tengas que leer cada test antes de aprobar.
---

# Fuerza de los tests

La evidencia de un run demuestra que los tests se ejecutaron y pasaron, y que nadie cambió el resultado después. No demuestra que los tests comprueben algo. Un test que afirma `True`, o uno que nunca llama al código nuevo, también pasa.

Desde el ruleset 5 (todo run de `feature`, `bugfix` o `hardening` con `gate.tests` desde 3.8), Rapid OS te responde cuatro preguntas antes de aprobar:

1. **¿Fallan los tests del run sin la implementación?** Un test que pasa con el cambio y sin él no prueba el cambio.
2. **¿Cada criterio de aceptación tiene un test así?**
3. **¿Los tests que ya existían siguen igual de fuertes?** Un agente no debe hacer pasar un test viejo quitándole aserciones, comentándolas, retornando antes, sustituyéndolas por tautologías, saltándolo o borrándolo.
4. **¿Algún archivo de producción modificado quedó sin cobertura de tests?** Cuando un run modifica entre 2 y 8 archivos de producción, Rapid OS comprueba si revertir cada archivo de producción por separado deja los tests pasando y marca los archivos sin cobertura con `[!]` para tu revisión.

Las responde ejecutando los tests, no con un modelo que los lea. El resultado queda como evidencia en la misma cadena que el resto del run.

## Cómo funciona

Cuando `rapid check --gate gate.tests` pasa, Rapid OS además:

1. crea un worktree temporal de git con el commit en el que empezó el run (`start_head`): el código **sin** la implementación;
2. copia allí los archivos de test que el run añadió o cambió;
3. ejecuta allí el `test_command` del proyecto y lee qué archivos y casos de test individuales fallan (`pytest`, `unittest`, `vitest`, `jest`, `go test -v`, `cargo test`);
4. cuando el run modificó entre 2 y 8 archivos de código de producción (omitiendo diffs solo de comentarios), la ejecución en la línea base terminó en 15 segundos o menos y los tests fallaron allí, revierte selectivamente cada archivo de producción de uno en uno dentro del mismo worktree temporal (conservando el resto de los cambios y los tests, con un presupuesto total de 60 segundos) y vuelve a ejecutar `test_command`. Cualquier archivo de producción cuyos cambios puedan revertirse mientras todos los tests siguen pasando aparece como **archivo de producción no demostrado por los tests** (`[!]`).

Cada archivo de test del run recibe un resultado:

| Resultado | Qué significa |
| :--- | :--- |
| falla sin la implementación | Alguno de sus tests falla con el código anterior: demuestra algo que el cambio hizo cierto. |
| falla sin la implementación (solo porque no carga) | Importa código que creó el run, así que no carga con el código anterior. Desde el ruleset 7 debe contener al menos una aserción real (y cada caso de test que nombra un criterio debe tener una aserción real), o bloquea (`RAPID1467`). |
| el runner no dice cuál | El runner cuenta fallos pero no nombra el archivo (`go test`, `cargo test`). Los tests del run fallan allí en conjunto. |
| **hueco** | Todos sus tests pasan también con el código anterior. No prueba el cambio. |

Los archivos de apoyo de una carpeta de tests (`conftest.py`, `__init__.py`, fixtures, helpers) se copian pero no se juzgan.

## Los criterios de aceptación y sus tests

Los criterios de aceptación de la spec se numeran por su posición: `AC1`, `AC2`... Un test dice qué criterio cubre nombrando su id, en el nombre del test (`test_ac1_incluye_el_nombre`, `shouldRejectOverlapAC2`) o en un comentario o docstring. Cuando el runner informa los fallos por caso (`pytest`, `unittest`, `vitest`, `jest`, `go test -v`, `cargo test`), Rapid OS comprueba **por caso de test** dentro de cada archivo que falla, de modo que un test que falla no oculta un test hueco para otro criterio en el mismo archivo. Cada criterio queda:

- **demostrado**: un caso de test que lo nombra falla sin la implementación (o, cuando el runner solo informa nombres de archivo o el id aparece solo a nivel de módulo, un archivo que falla lo nombra); si el criterio solo lo nombran casos que pasaron en la línea base **y** al menos uno tiene una aserción real que compara valores (un test de guarda para comportamiento existente), sigue demostrado y se marca con `pasó también en el baseline — verifica que proteja comportamiento sin cambios`;
- **hueco**: solo lo nombran archivos de test huecos o (con atribución por caso) todos los casos que lo nombran pasaron en la línea base sin una aserción real que compare valores;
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
  Tests que ya existían, debilitados por el run:
    [X]  tests/test_api.py: 2 aserciones menos en test_rechaza_solape
  Tests con aserciones que no prueban el cambio:
    [X]  tests/test_new.py: 1 aserción tautológica en test_ac2_smoke
  Archivos de producción no probados por los tests (los tests siguen pasando si se revierten):
    [!]  app/audit.py: los tests siguen pasando al revertir este archivo — revisa su diff
  Aviso: tests/test_greet.py: test sin aserciones: test_ac2_registra
```

Lee el diff donde ves `[X]`, `[!]` o un aviso. `rapid next --json` trae los mismos datos en `action.test_strength`, y `rapid status` muestra el último resultado en una línea (`run.test_strength` con `--json`). Cuando la spec define `business_rules`, `rapid next` y `rapid approve` también las muestran junto a los criterios de aceptación para que las revises junto con la prueba de los tests.

## Los tests que ya existían

Cada archivo de test que el run cambió o borró se compara con su versión en el commit en el que empezó el run, **test por test** (por nombre: `def test_x`, `it("...")`, `func TestX`). El run los debilitó cuando:

- un test que ya existía tiene menos aserciones que al empezar (`assert`, `expect(`, `assertEqual`, `t.Error`, `XCTAssert`...);
- un test que ya existía tiene menos aserciones que comparan un valor: una aserción que comparaba (`assertEqual`, `==`, `toBe(`, `assert_eq!`...) ahora solo comprueba que algo es verdadero o existe (`assertTrue`, `toBeTruthy()`, `assert x`);
- un test que ya existía desapareció;
- el archivo tiene más skips que al empezar (`@skip`, `it.skip`, `t.Skip`, `@Disabled`...);
- se borró un archivo de test.

Un test que ya no está con su nombre, o un archivo de test borrado, no cuenta como debilitado cuando todas sus líneas de aserción siguen en ese archivo o en otro archivo de test del run: se renombró o se movió. Comparar test por test hace que los tests nuevos del mismo archivo no tapen una aserción quitada a uno viejo. Un archivo en el que algún test no tiene un nombre que las reglas puedan leer (`@Test` en Java, `#[test]` en Rust) se compara por su total de aserciones. Las líneas de aserción se comparan sin espacios y con todas las comillas como iguales, así que reformatear un test que mueves no cuenta como perder sus aserciones.

Desde el ruleset 6 (runs creados desde 3.9) un test debilitado bloquea el run igual que uno hueco (`RAPID1467`). Un run del ruleset 5 (creado por 3.8.0) conserva sus reglas: allí los tests debilitados se muestran como avisos.

Desde el ruleset 7, el análisis estático se endurece frente a evasiones comunes:

- **Se eliminan los comentarios** (`#`, `//`, `/* ... */`, preservando literales de cadena, `#[test]`/`#[ignore]` en Rust y `#expect`/`#require` en Swift), de modo que comentar una aserción cuenta como quitarla.
- **Un `return` incondicional al nivel base** del cuerpo de un test descarta las aserciones inalcanzables posteriores (los `if ...: return` con mayor indentación se conservan).
- **Las aserciones tautológicas** (`assert True`, `assert 1 == 1`, `assertEqual(1, 1)`, `expect(true).toBe(true)`, `assert_eq!(1, 1)`, `XCTAssertTrue(true)`…) no cuentan como aserciones reales y bloquean el run (`tautology_assertions`, `RAPID1467`). En archivos de test nuevos se revisa el archivo completo; en archivos existentes modificados solo se revisan las líneas añadidas.
- **Los archivos `fails_to_load` deben contener aserciones reales**: un archivo de test que falla en la línea base solo porque importa código nuevo bloquea (`no_assertions_on_load`, `RAPID1467`) si no tiene aserciones reales o si algún caso de test que nombra un criterio tiene cero aserciones reales.

Si el cambio es correcto (el comportamiento que comprobaba ya no existe, dos aserciones pasaron a ser una, el test se movió a otro archivo), dilo: la persona acepta los tests como están (más abajo).

**Los avisos** nunca deciden el gate: casos de test nuevos sin ninguna aserción en archivos que fallaron dinámicamente, y los archivos de producción marcados con `[!]` por la reversión selectiva por archivo. Si los tests prueban el cambio lo dice ejecutarlos con el código anterior.

## Cuando los tests no demuestran el cambio

Un archivo de test hueco, un criterio sin un test que falle, un test que ya existía debilitado, o un run que no cambió ningún archivo de test bloquean el run: `rapid next` devuelve `blocked` con `RAPID1467` y dice qué archivos y criterios. El agente reescribe esos tests y vuelve a ejecutar `rapid check --gate gate.tests`. `rapid check` sigue saliendo con 0 (los tests pasaron) e imprime la razón como aviso.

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
- Los runs creados antes del ruleset 5 conservan las reglas con las que empezaron. Los runs del ruleset 5 juzgan los tests nuevos, pero solo avisan de los que ya existían y se debilitaron.
- Un proyecto puede desactivarla para los runs nuevos con `"test_strength": false` en `.rapid-os/config.json`. El contrato de cada run registra si juzga la fuerza de los tests (`test_strength_criteria`, el número de criterios), así que cambiar la config no cambia un run que ya empezó.

## Límites

- La atribución por caso funciona cuando el runner nombra los casos de test fallidos individuales (`pytest`, `unittest`, `vitest`, `jest`, `go test -v`, `cargo test`) y el id del criterio de aceptación aparece dentro de un caso nombrado. Para otros runners, o criterios mencionados solo a nivel de módulo, la atribución vuelve al nivel de archivo de test.
- Los tests debilitados se detectan por nombre y por sus líneas de aserción. Un test renombrado a la vez que pierde una aserción aparece como un test quitado, y una aserción reescrita (no solo reformateada) al mover un test cuenta como perdida: acepta los tests si el cambio es correcto. Una aserción cambiada por otra más débil se ve cuando una que comparaba pasa a comprobar solo que algo es verdadero o existe, o se convierte en una tautología; una comparación con un valor más laxo (`== 3` por `> 0`) no.
- Un test que solo falla al cargar con el código anterior (importa un módulo que creó el run) demuestra menos que uno que falla una aserción. Desde el ruleset 7 debe contener aserciones reales (`no_assertions_on_load`), pero igualmente no puede verificar comportamiento en tiempo de ejecución frente a la línea base.
- Los errores de carga se distinguen para pytest y unittest. Los demás runners los cuentan como fallos.
- La reversión selectiva por archivo se ejecuta para entre 2 y 8 archivos de producción modificados (excluyendo cambios solo de comentarios) cuando la línea base tarda como máximo 15 segundos (presupuesto total de 60 segundos), y es un aviso informativo `[!]`, no un bloqueo. Comprueba cobertura a nivel de archivo, no testing de mutación línea a línea: los casos borde y límites siguen requiriendo revisión humana.
