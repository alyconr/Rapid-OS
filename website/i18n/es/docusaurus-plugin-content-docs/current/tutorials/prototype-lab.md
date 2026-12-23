---
title: De prototipo a MVP
description: Explora una hipótesis en un prototipo, lleva un diario de decisiones y callejones sin salida, escribe la demo y gradúa el proyecto a MVP con runs gobernados. Solo tú decides cuándo se gradúa.
---

# De prototipo a MVP

Un hackathon o una prueba de concepto necesita velocidad, no gates. Aun así tiene que dejar algo detrás: qué se probó, qué funcionó y qué no. En este laboratorio exploras una hipótesis en un prototipo, llevas un diario mientras el agente construye, escribes la demo y gradúas el proyecto a MVP.

## El dolor que muestra este laboratorio

Los prototipos se tiran o, peor, llegan a producción tal cual. Nadie recuerda por qué se tomó una decisión ni qué ideas fallaron. Cuando el prototipo se convierte en producto, su deuda va con él, sin escribir. Aquí cada paso deja una nota, la demo se escribe sola a partir de los hechos, y la graduación lista la deuda antes del primer run gobernado.

## Con shortcuts

### 1. Prepara el proyecto de ejemplo

```bash
cp -r ~/.rapid-os/examples/prototype-lab/starter faq-prototype && cd faq-prototype
git init -b main && git add . && git commit -m "starter"
```

En Windows PowerShell, la copia es `Copy-Item -Recurse $HOME\.rapid-os\examples\prototype-lab\starter faq-prototype`. Si instalaste Rapid OS con `pip`, el ejemplo está en [`examples/prototype-lab`](https://github.com/alyconr/Rapid-OS/tree/main/examples/prototype-lab).

Incluido desde la 3.13.0. Si `~/.rapid-os/examples/prototype-lab` aún no existe (instalación anterior), actualiza a `v3.16.0` o copia `examples/prototype-lab/starter` del repositorio.

### 2. Configura un prototipo

Abre tu agente en la carpeta y escribe `/rapid-init` (en Codex, `$rapid-init`). Cuando pregunte por el arquetipo, elige **`prototype`**. El onboarding se acorta: el único documento es el brief, escrito como la hipótesis. Acepta el comando de tests que propone, o responde `none`.

**Punto de control 1.** Un prototipo no tiene runs gobernados. En tu terminal:

```bash
rapid start feature
```

```text
RAPID1461 This project is a prototype: it has no governed runs. Explore with `rapid explore start "<hypothesis>"` (or /rapid-explore) and record with `rapid note`.
```

### 3. Explora la hipótesis

```text
/rapid-explore ¿Bastan las palabras en común para responder al menos 8 de las 10 preguntas de data/questions.txt con data/faq.md, sin un modelo de lenguaje? --timebox 2h
```

El agente abre la sesión `E001` y escribe `match` en `faq.py` en pasos pequeños. Registra cada decisión o hallazgo con `rapid note`.

**Punto de control 2.** Mientras trabaja:

```bash
rapid explore status
```

```text
Sesión E001: ¿Bastan las palabras en común para responder al menos 8 de las 10 preguntas ...
Tiempo: 2h 0m restantes (hasta ...)
Cambios sin nota: faq.py
```

`Cambios sin nota` lista los archivos que cambiaron desde la última nota. No bloquea nada: es un recordatorio.

### 4. Escribe tú también en el diario

Tú también puedes añadir notas, desde tu terminal:

```bash
rapid note dead-end "Comparar solo con los títulos de las preguntas no encontraba 'stop my subscription'"
rapid note list
```

Cada nota guarda la hora, el commit, quién la escribió y los archivos que cambiaron desde la nota anterior. `JOURNAL.md`, en la raíz del proyecto, las reúne por tipo. Los tipos son `decision`, `learning`, `dead-end`, `debt` y `question`.

### 5. Cierra la sesión con una respuesta

Cuando `python faq.py` responde suficientes preguntas, el agente propone cerrar. La respuesta es `validated`, `refuted` u `open`:

```bash
rapid explore end --outcome validated --conclusion "Las palabras en común responden 10 de 10 preguntas"
```

```text
✅ E001 ended (validated); recorded as N002 in JOURNAL.md
```

### 6. Escribe la demo

```bash
rapid prototype summary
```

**Punto de control 3.** `DEMO.md` se escribe solo a partir de los hechos:
- la hipótesis y su resultado;
- los commits y los archivos;
- las decisiones, los aprendizajes, los callejones sin salida y la deuda;
- los siguientes pasos.

Puedes volver a ejecutarlo cuando quieras, y pedirle al agente que pula la redacción para un pitch.

### 7. Gradúa a MVP

Pídele a tu agente que gradúe el proyecto. **Punto de control 4.** No puede: lo detiene el hook, o Rapid OS lo rechaza con `RAPID1310`. Graduar es tu decisión, en tu terminal:

```bash
rapid prototype graduate
```

Responde `s` a `¿Graduar el prototipo? [s/N]`.

```text
✅ The project is an mvp now. Read GRADUATION.md (recorded as N003 in JOURNAL.md).
```

**Resultado:** el proyecto es un `mvp`. `GRADUATION.md` lista:
- la deuda y las preguntas abiertas del prototipo;
- lo que todavía necesita un MVP, por ejemplo tests de lo que el prototipo validó y `rapid setup ci --regenerate`;
- las decisiones que hay que conservar y los callejones sin salida que no hay que repetir.

Desde ahora `/rapid-feature` empieza runs gobernados con tests y tu aprobación. `/rapid-init` redacta los documentos que el prototipo omitió, a partir de `JOURNAL.md` y `GRADUATION.md`.

¿No tienes los shortcuts? Una sola vez: `rapid shortcuts install --global --harness claude`, o dentro de la carpeta `rapid init --shortcuts`. Cambia `claude` por tu agente. Detalle en la [guía de shortcuts](../guides/shortcuts.md).

---

## Detalles del laboratorio

### Estado inicial

```text
faq-prototype/
├── data/
│   ├── faq.md
│   └── questions.txt
├── faq.py
└── tests/
    ├── __init__.py
    └── test_data.py
```

`faq.py` carga las preguntas frecuentes y las preguntas de ejemplo, y `match` todavía no devuelve nada. `data/questions.txt` empareja cada pregunta de ejemplo con la entrada que debería responderla. La última no debería obtener respuesta. Los datos del ejemplo están en inglés.

### Requisitos

1. `match(question, faq)` devuelve la pregunta frecuente que responde a `question`, o `None`.
2. Al menos 8 de las 10 preguntas de ejemplo obtienen la respuesta esperada.
3. La pregunta que las preguntas frecuentes no cubren no obtiene respuesta.

### Puntos de control

| Paso | Qué haces | Qué muestra Rapid OS |
| :--- | :--- | :--- |
| 2 | `rapid start feature` en un prototipo | `RAPID1461` |
| 3 | `/rapid-explore` | la sesión `E001`, el tiempo que queda, los cambios sin nota |
| 5 | Cierras con `validated` | el resultado registrado en `JOURNAL.md` |
| 6 | `rapid prototype summary` | `DEMO.md` construido a partir de las notas y los commits |
| 7 | El agente intenta graduar, y después lo haces tú | `RAPID1310` para el agente; `GRADUATION.md` y un proyecto `mvp` para ti |

### Para seguir

La [guía de prototipos](../guides/prototype.md) cubre:
- el piso de seguridad que un prototipo nunca relaja;
- sellar el diario con tu clave SSH (`rapid note seal`);
- explorar dentro de un proyecto `mvp`, en un worktree aparte;
- pasar de capas a módulos.

---

## Modo avanzado

No lo necesitas para hacer el laboratorio. Un prototipo no tiene runs. Cuando se gradúa, el ciclo gobernado escrito a mano está en el [recorrido manual (Bajo el capó)](first-governed-project.md).

[TDD selectivo](../tutorials/adaptive-tdd-lab.md) · [Aplicaciones de escritorio](../tutorials/desktop-lab.md)
