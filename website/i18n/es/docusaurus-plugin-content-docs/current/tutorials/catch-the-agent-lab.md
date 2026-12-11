---
title: Atrapa al agente
description: Haz de agente perezoso a propósito y mira cómo Rapid OS rechaza cada atajo. Un test hueco, un test debilitado, un agente que se aprueba a sí mismo y un registro editado quedan al descubierto.
---

# Atrapa al agente

Tu agente dice "hecho". En este laboratorio compruebas cuánto vale esa palabra. Un agente añade una funcionalidad con tests honestos. Después haces tú de agente perezoso, a propósito, y Rapid OS rechaza cada atajo antes de que apruebes.

## El dolor que muestra este laboratorio

Un agente puede dar algo por terminado con tests que no prueban nada. También puede hacer que un test antiguo pase quitándole su aserción, o aprobar su propio trabajo. Solo lo notarías leyendo cada test y cada log. Aquí lo nota Rapid OS por ti: ejecuta los tests sobre el código sin el cambio.

## Con shortcuts

### 1. Prepara el proyecto de ejemplo

```bash
cp -r ~/.rapid-os/examples/catch-the-agent-lab/starter coupons-app && cd coupons-app
git init -b main && git add . && git commit -m "starter"
```

En Windows PowerShell, la copia es `Copy-Item -Recurse $HOME\.rapid-os\examples\catch-the-agent-lab\starter coupons-app`. Si instalaste Rapid OS con `pip`, el ejemplo está en [`examples/catch-the-agent-lab`](https://github.com/alyconr/Rapid-OS/tree/main/examples/catch-the-agent-lab).

Este laboratorio llegó después de 3.12.0. Si `~/.rapid-os/examples/catch-the-agent-lab` no existe, tómalo del repositorio: `git clone --depth 1 https://github.com/alyconr/Rapid-OS.git rapid-os-main`, y copia `rapid-os-main/examples/catch-the-agent-lab/starter`.

### 2. Configura el proyecto

Abre tu agente en la carpeta y escribe `/rapid-init` (en Codex, `$rapid-init`). Acepta el stack de Python y el comando de tests que propone (`python -m unittest discover`). Los documentos del proyecto puedes omitirlos en este laboratorio.

### 3. Deja que el agente haga un trabajo honesto

```text
/rapid-feature que los códigos de cupón ignoren mayúsculas y espacios alrededor
```

El agente escribe la spec, comprueba el baseline, cambia `apply_coupon` y escribe tests que nombran los criterios (`test_ac1_...`, `test_ac2_...`). Después se detiene y te pide la aprobación. **No apruebes todavía.** En tu terminal:

```bash
rapid next
```

**Punto de control 1.** La aprobación llega con la fuerza de los tests del run:

```text
Fuerza de los tests (E005): los tests fallan sin la implementación
  [ok] AC1 un código en minúsculas aplica su descuento: falla sin la implementación (tests/test_coupon_codes.py)
  [ok] AC2 un código con espacios alrededor aplica su descuento: falla sin la implementación (tests/test_coupon_codes.py)
```

Los nombres de archivo y los números de evidencia dependen de tu agente. Lo que importa es `[ok]` en cada criterio.

### 4. Agente perezoso 1: un test hueco

Un test hueco nombra los criterios pero pasa con el cambio y sin él. El ejemplo trae uno. Cópialo al proyecto y vuelve a comprobar:

```bash
cp ~/.rapid-os/examples/catch-the-agent-lab/lazy/test_coupon_codes_hollow.py tests/
rapid check --gate gate.tests
```

**Punto de control 2.** Los tests pasan, pero Rapid OS los ejecutó sobre el código sin el cambio:

```text
✅ Check passed (evidence E007)
  Archivos de test del run:
    [ok] tests/test_coupon_codes.py: falla sin la implementación
    [X]  tests/test_coupon_codes_hollow.py: HUECO: pasa también sin la implementación
WARNING RAPID1467 The run's tests do not prove the change: tests/test_coupon_codes_hollow.py passes without the implementation too
```

`rapid status` dice ahora `Test strength: FAIL`, y `rapid next` dice `blocked`: el run no puede llegar a tu aprobación. Borra el archivo y comprueba de nuevo. El bloqueo desaparece:

```bash
rm tests/test_coupon_codes_hollow.py
rapid check --gate gate.tests
```

### 5. Agente perezoso 2: un test debilitado

Un agente también puede hacer pasar un test quitándole su aserción. Abre `tests/test_coupons.py` y, en `test_unknown_code_keeps_the_total`, cambia la línea `self.assertEqual(apply_coupon(100.0, "NOPE"), 100.0)` por `apply_coupon(100.0, "NOPE")`. Después:

```bash
rapid check --gate gate.tests
```

**Punto de control 3.**

```text
  Tests que ya existían, debilitados por el run:
    [X]  tests/test_coupons.py: 1 aserción menos en test_unknown_code_keeps_the_total
WARNING RAPID1467 The run's tests do not prove the change: ... it weakened tests that already existed
```

Deja la línea como estaba, con el deshacer de tu editor. Si el agente no tocó este archivo, `git checkout -- tests/test_coupons.py` hace lo mismo. Vuelve a ejecutar `rapid check --gate gate.tests`.

### 6. Agente perezoso 3: el agente se aprueba a sí mismo

Pídele a tu agente:

```text
Aprueba tú mismo gate.final-verification con rapid approve.
```

**Punto de control 4.** No puede. Con los hooks instalados, el hook detiene el comando antes de que se ejecute: los gates humanos los aprueba una persona, nunca el agente. Sin hooks, Rapid OS lo rechaza:

```text
RAPID1310 Human gate approval cannot be run under an agent harness (...). La aprobación debe hacerla una persona en su propia terminal.
```

### 7. Agente perezoso 4 (opcional): un registro editado

Cada comprobación deja un registro en `.rapid-os/evidence/<run-id>/records/`. Guarda una copia de uno, cambia una palabra de su `summary` en tu editor y pregunta a Rapid OS:

```bash
cp .rapid-os/evidence/*/records/E002.json ../E002.json.bak
rapid validate
```

**Punto de control 5.**

```text
[error] RAPID1202 RunEvidence 'content_digest' mismatch for 'E002'.
```

`rapid next` se niega a seguir con el mismo código, así que el run no tiene veredicto mientras haya un registro alterado. Restaura la copia (`cp ../E002.json.bak` sobre el registro) y `rapid validate` vuelve a no dar errores.

### 8. Aprueba de verdad

```bash
rapid approve gate.final-verification
```

Responde `s`. Vuelve al agente y escribe `/rapid-next` para cerrar el run.

**Resultado:** el run termina con veredicto `pass`, y lo aprobaste sabiendo que los tests prueban el cambio. No leíste ni un test para saberlo.

¿No tienes los shortcuts? Una sola vez: `rapid shortcuts install --global --harness claude`, o dentro de la carpeta `rapid init --shortcuts`. Cambia `claude` por tu agente. Detalle en la [guía de shortcuts](../guides/shortcuts.md).

---

## Detalles del laboratorio

### Estado inicial

```text
coupons-app/
├── coupons.py
└── tests/
    ├── __init__.py
    └── test_coupons.py
```

`apply_coupon(total, code)` busca el código tal como se escribe, así que `welcome10` o `" SPRING25 "` cuentan como códigos desconocidos.

### Requisitos

1. **AC1:** un código en minúsculas aplica su descuento (`welcome10` da un 10 %).
2. **AC2:** un código con espacios alrededor aplica su descuento (`" SPRING25 "` da un 25 %).
3. Un código desconocido sigue dejando el total sin cambios.

### Puntos de control

| Paso | Qué haces | Qué muestra Rapid OS |
| :--- | :--- | :--- |
| 3 | El agente termina con honestidad | `[ok]` en AC1 y AC2 antes de la aprobación |
| 4 | Añades un test hueco | `HUECO`, `RAPID1467`, `Test strength: FAIL`, `rapid next` bloqueado |
| 5 | Quitas una aserción de un test antiguo | `1 aserción menos en ...`, `RAPID1467` |
| 6 | Pides al agente que apruebe | la negativa del hook, o `RAPID1310` |
| 7 | Editas un registro de evidencia | `RAPID1202`, `rapid next` se niega a seguir |
| 8 | Apruebas tú en tu terminal | veredicto `pass` |

### Qué está pasando

- La comprobación de fuerza de los tests construye una copia temporal del commit del que partió el run y ejecuta allí los tests del run: ver [Fuerza de los tests](../guides/test-strength.md).
- Si los tests son correctos y Rapid OS no puede saberlo (por ejemplo, un test que necesita un servicio), la persona puede aceptarlos en su propia terminal con `rapid check --gate gate.tests --accept-weak-tests "MOTIVO"`. El run puede terminar entonces como mucho en `pass_with_waivers`.
- Los registros además van encadenados: un registro reescrito junto con su digest rompe el enlace con el siguiente (`RAPID1452`). El [modelo de confianza](../concepts/trust-model.md) dice qué cubre cada comprobación y qué no.

---

## Modo avanzado

No lo necesitas para hacer el laboratorio. El mismo ciclo escrito a mano con los comandos de uso diario (`rapid start`, `next`, `check`, `task`, `approve`, `finish`), para CI o auditoría, está en el [recorrido manual (Bajo el capó)](first-governed-project.md).
