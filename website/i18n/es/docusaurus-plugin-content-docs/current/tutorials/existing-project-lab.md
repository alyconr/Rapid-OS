---
title: Adopta Rapid OS en un proyecto existente
description: Lleva Rapid OS a un repositorio que ya tiene código, tests y un bug reportado. Mira antes de que se escriba nada, comprueba que el código de negocio no se toca y corrige un issue real con un bugfix gobernado.
---

# Adopta Rapid OS en un proyecto existente

La mayoría de los equipos no empieza desde una carpeta vacía. En este laboratorio adoptas Rapid OS en una pequeña app de inventario que ya tiene código, tests y un issue abierto. Compruebas qué escribe Rapid OS y qué deja en paz, y después corriges el issue con un bugfix gobernado.

## El dolor que muestra este laboratorio

Adoptar una herramienta nueva en un repositorio real es un riesgo: puede reescribir archivos, reformatear código o pedir una migración. Y una corrección que "funciona" muchas veces no trae ningún test que hubiera detectado el bug. Aquí ves que el onboarding no toca código de negocio, y que la corrección solo se cierra cuando un test reproduce el bug en el código anterior.

## Con shortcuts

### 1. Prepara el proyecto de ejemplo

```bash
cp -r ~/.rapid-os/examples/existing-project-lab/starter inventory-app && cd inventory-app
git init -b main && git add . && git commit -m "inventory app"
```

En Windows PowerShell, la copia es `Copy-Item -Recurse $HOME\.rapid-os\examples\existing-project-lab\starter inventory-app`. Si instalaste Rapid OS con `pip`, el ejemplo está en [`examples/existing-project-lab`](https://github.com/alyconr/Rapid-OS/tree/main/examples/existing-project-lab).

Este laboratorio llegó después de 3.12.0. Si `~/.rapid-os/examples/existing-project-lab` no existe, tómalo del repositorio: `git clone --depth 1 https://github.com/alyconr/Rapid-OS.git rapid-os-main`, y copia `rapid-os-main/examples/existing-project-lab/starter`.

### 2. Mira antes de que se escriba nada

```bash
rapid scan
rapid doctor
```

**Punto de control 1.** `rapid scan` solo lee. Informa de lo que encontró:

```text
Languages
  python                 low      (language.python)
Testing
  tests-directory        medium   (testing.tests-directory)
```

`rapid doctor` termina con `RAPID907 No Rapid OS project detected in the current directory.` Todavía no se escribió nada: `git status` está limpio.

### 3. Configura Rapid OS

Abre tu agente en la carpeta y escribe `/rapid-init` (en Codex, `$rapid-init`). Propone un stack y el comando de tests a partir de lo que encontró (`python -m unittest discover`). Acéptalos. Los documentos del proyecto puedes omitirlos por ahora, o dejar que el agente los redacte a partir del código.

**Punto de control 2.** Mira qué cambió:

```bash
git status
git diff -- inventory.py reports.py tests
```

El segundo comando no imprime nada: tu código de negocio y tus tests no se tocaron. `git status` solo lista archivos de Rapid OS:
- `.rapid-os/`, la configuración y los estándares del proyecto;
- las instrucciones de tu agente, por ejemplo `CLAUDE.md`;
- la configuración de tu agente con los hooks, por ejemplo `.claude/settings.json`;
- `.gitattributes`;
- `docs/`, solo si dejaste que el agente redactara los documentos del proyecto.

Si un archivo que escribe Rapid OS ya existía, antes guarda una copia `.bak`. Haz commit del onboarding:

```bash
git add . && git commit -m "adopt rapid os"
rapid doctor
```

**Punto de control 3.** `rapid doctor` informa ahora del stack (`RAPID400`), del comando de tests (`RAPID909`) y de `0 error` en su resumen.

### 4. Corrige el issue

`ISSUE.md` reporta que un pedido mayor que el stock lo deja en negativo. Los tests pasan porque ninguno cubre ese caso. Pídele a tu agente:

```text
/rapid-bugfix corrige el bug que reporta ISSUE.md
```

El agente encuentra la causa (`Inventory.remove`) y la declara en la spec. Escribe un test que reproduce el issue y lo registra en rojo con `rapid check --expect fail`. Después corrige el código.

**Punto de control 4.** Cuando el agente cierra la tarea de corrección, Rapid OS ejecuta el test nuevo sobre el código sin la corrección:

```text
El test de reproducción falla en el árbol del baseline (...): 2 fallidos con los tests del run (tests/test_issue_42_negative_stock.py) frente a 0 sin ellos (...), y pasa en el actual.
```

Si el test no fallara en el código anterior, la tarea de corrección no se cerraría (`RAPID1439`). Una spec de bugfix sin causa raíz se rechaza antes de que empiece el run (`RAPID1438`).

### 5. Aprueba en tu terminal

El agente se detiene. `rapid next` en tu terminal muestra lo que vas a aprobar:

```text
Causa raíz: inventory.py · Inventory.remove
Reproducción: el test falla en el baseline y pasa ahora (evidencia: E007)
```

```bash
rapid approve gate.final-verification
```

Responde `s`, vuelve al agente y escribe `/rapid-next`.

**Resultado:** el run termina con veredicto `pass`. Rapid OS no hace commit: revisa el cambio y haz commit tú.

¿No tienes los shortcuts? Una sola vez: `rapid shortcuts install --global --harness claude`, o dentro de la carpeta `rapid init --shortcuts`. Cambia `claude` por tu agente. Detalle en la [guía de shortcuts](../guides/shortcuts.md).

---

## Detalles del laboratorio

### Estado inicial

```text
inventory-app/
├── ISSUE.md
├── inventory.py
├── reports.py
└── tests/
    ├── __init__.py
    ├── test_inventory.py
    └── test_reports.py
```

`Inventory.remove(sku, quantity)` resta sin comparar la cantidad con el stock. `reports.low_stock` lista los SKU por debajo de un umbral. No hay archivos de Rapid OS.

### Requisitos

1. Un pedido mayor que el stock se rechaza con un error, y el stock se queda como estaba.
2. Un pedido por todo el stock se sigue aceptando.
3. Los tests que ya existían siguen pasando.

### Puntos de control

| Paso | Qué haces | Qué muestra Rapid OS |
| :--- | :--- | :--- |
| 2 | `rapid scan`, `rapid doctor` | los hechos que encontró; `RAPID907`; nada escrito |
| 3 | `/rapid-init` | solo cambian archivos de Rapid OS; `rapid doctor` informa del stack y del comando de tests |
| 4 | `/rapid-bugfix` | la tarea de corrección solo se cierra cuando el test falla en el código anterior y pasa ahora |
| 5 | Apruebas en tu terminal | la causa raíz y la reproducción, y después veredicto `pass` |

### Tu propio repositorio

Los mismos pasos sirven para tu código. [Un proyecto que ya existe](../getting-started/existing-project.md) explica qué lee el escáner, qué no lee nunca (`.env`, claves) y cómo trata `rapid init` los archivos que ya tienes.

---

## Modo avanzado

No lo necesitas para hacer el laboratorio. Los pasos con comandos v3 (`rapid scan --write`, `rapid validate`) están en [Un proyecto que ya existe](../getting-started/existing-project.md). El ciclo completo escrito a mano está en el [recorrido manual (Bajo el capó)](first-governed-project.md).
