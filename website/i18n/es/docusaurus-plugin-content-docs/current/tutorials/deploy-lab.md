---
title: Prepara un despliegue
description: Lleva un pequeño servicio HTTP de no tener despliegue a un Dockerfile verificado y un pipeline sin claves con aprobación antes de producción. Rapid OS genera y verifica los archivos; nunca despliega.
---

# Prepara un despliegue

Un servicio que funciona en tu máquina todavía necesita una imagen, un pipeline, entornos y una forma de volver atrás. En este laboratorio Rapid OS recomienda dónde desplegar un pequeño servicio HTTP. El agente acuerda el plan contigo, genera los archivos y los verifica. No se despliega nada: **Rapid OS genera y verifica artefactos de despliegue; nunca despliega.**

## El dolor que muestra este laboratorio

A un agente al que se le pide "despliega esto" puede escribir un pipeline con una clave de nube de larga duración, una imagen que corre como root o acciones fijadas a una etiqueta que se mueve. Peor aún, puede desplegar en el acto con tus credenciales. Aquí el plan se acuerda primero y los archivos se comprueban contra esos errores. Desplegar sigue siendo cosa del pipeline después del merge, o tuya.

## Con shortcuts

### 1. Prepara el proyecto de ejemplo

```bash
cp -r ~/.rapid-os/examples/deploy-lab/starter greeting-service && cd greeting-service
git init -b main && git add . && git commit -m "starter"
```

En Windows PowerShell, la copia es `Copy-Item -Recurse $HOME\.rapid-os\examples\deploy-lab\starter greeting-service`. Si instalaste Rapid OS con `pip`, el ejemplo está en [`examples/deploy-lab`](https://github.com/alyconr/Rapid-OS/tree/main/examples/deploy-lab).

Este laboratorio llegó después de 3.12.0. Si `~/.rapid-os/examples/deploy-lab` no existe, tómalo del repositorio: `git clone --depth 1 https://github.com/alyconr/Rapid-OS.git rapid-os-main`, y copia `rapid-os-main/examples/deploy-lab/starter`.

### 2. Configura el proyecto

Abre tu agente en la carpeta y escribe `/rapid-init` (en Codex, `$rapid-init`). Acepta el stack de Python, el comando de tests (`python -m unittest discover`) y el arquetipo `mvp`. Haz commit de lo que escribió (`git add . && git commit -m "rapid os"`).

### 3. Mira primero las opciones

```bash
rapid deploy recommend
```

**Punto de control 1.** Lee el repositorio y no escribe nada:

```text
Perfil: mvp (archetype)
1. render · IaC native · CI/CD github-actions · entornos staging, production · ...
2. railway · IaC native · CI/CD github-actions · entornos staging, production · ...
3. gcp · IaC native · CI/CD github-actions · entornos staging, production · ...
Descartada vercel: no ejecuta el backend (Python)
...
Rapid OS genera y verifica el despliegue; nunca despliega.
```

### 4. Acuerda el plan con el agente

```text
/rapid-deploy gcp con staging y producción
```

El agente lee en el código lo que necesita un despliegue: el puerto (`PORT`, 8000 por defecto), la ruta de salud (`/health`) y el comando de arranque. Te pregunta el perfil (elige **`mvp`**) y confirma el plan contigo: Cloud Run en `gcp`, IaC `native`, CI/CD `github-actions`, entornos `staging` y `production`. Después empieza el run.

Un despliegue `mvp` es de riesgo alto, así que el run trabaja en un worktree aislado junto a tu checkout (`../greeting-service-<run-id>`). Tu checkout no cambia hasta que hagas el merge.

### 5. Genera y verifica

El agente ejecuta `rapid deploy scaffold`. Escribe un `Dockerfile` y `.github/workflows/rapid-deploy.yml` en el worktree del run, con marcadores como `<<PORT>>` o `<<HEALTH_PATH>>` que el agente debe rellenar.

**Punto de control 2.** Ejecuta `rapid deploy verify` en tu terminal mientras los marcadores siguen ahí, y falla:

```text
  FAIL    sin marcadores <<…>> — .github/workflows/rapid-deploy.yml línea 29: <<APP_NAME>>; ... Dockerfile línea 11: <<PORT>>; ...
  PASS    Dockerfile: USER y HEALTHCHECK
  PASS    acciones fijadas por SHA
  PASS    aprobación manual de producción
  PASS    CI sin claves de larga duración
RAPID1446 La verificación del despliegue falló: corrige los FAIL y vuelve a ejecutarla.
```

El agente rellena los marcadores a partir del código, escribe `docs/DEPLOYMENT.md` y vuelve a verificar. **Punto de control 3.** Pasan todas las comprobaciones. Una comprobación cuya herramienta falta en tu máquina (`docker build`, `actionlint`) queda `SKIPPED` con `RAPID1448`, y el agente te la nombra.

### 6. Revisa la entrega

El agente se detiene para dos aprobaciones: `gate.review` y `gate.final-verification`. En tu terminal:

```bash
rapid next
```

**Punto de control 4.**

```text
Plan de despliegue:
  Perfil: mvp · Plataforma: gcp · IaC: native · CI/CD: github-actions
  Entornos: staging, production
  Reversión: Llevar el tráfico a la revisión anterior de Cloud Run
  Del código: El servidor escucha en PORT (8000 por defecto) (app.py:34)
El pipeline (github-actions, .github/workflows/rapid-deploy.yml) despliega después del merge, con aprobación manual para producción.
Rapid OS no ejecuta terraform apply ni el despliegue: los ejecuta el pipeline o la persona.
```

### 7. Aprueba y haz el merge

```bash
rapid approve gate.final-verification
rapid approve gate.review
rapid finish --merge
```

Responde `s` cada vez. `rapid finish --merge` lista los archivos que entran en el commit, hace el commit en la rama `rapid/<run-id>` del run y el merge en tu checkout tras tu `s`. Conserva el worktree e imprime los dos comandos que lo retiran.

**Resultado:** el run termina con veredicto `pass`. Tu repositorio tiene un `Dockerfile` verificado, un pipeline sin claves con aprobación antes de producción, y `docs/DEPLOYMENT.md`. No se desplegó nada: el pipeline despliega cuando hagas push a un repositorio con los entornos de GitHub configurados.

¿No tienes los shortcuts? Una sola vez: `rapid shortcuts install --global --harness claude`, o dentro de la carpeta `rapid init --shortcuts`. Cambia `claude` por tu agente. Detalle en la [guía de shortcuts](../guides/shortcuts.md).

---

## Detalles del laboratorio

### Estado inicial

```text
greeting-service/
├── app.py
├── requirements.txt
└── tests/
    ├── __init__.py
    └── test_app.py
```

`app.py` usa solo la biblioteca estándar (`http.server`). Responde a `GET /hello?name=` y a `GET /health`, y lee `PORT` del entorno. `requirements.txt` no lista dependencias; el `Dockerfile` generado instala desde él.

### Requisitos

1. `rapid deploy verify` pasa sin `FAIL`.
2. Producción exige una aprobación manual en el pipeline.
3. El pipeline llega a la nube sin una clave de larga duración.
4. `docs/DEPLOYMENT.md` describe el despliegue, los secretos y la reversión.

### Puntos de control

| Paso | Qué haces | Qué muestra Rapid OS |
| :--- | :--- | :--- |
| 3 | `rapid deploy recommend` | opciones para el perfil `mvp`, y las plataformas descartadas con su motivo |
| 5 | `rapid deploy verify` con marcadores pendientes | `FAIL` en los marcadores, `RAPID1446` |
| 5 | El agente rellena los marcadores | todas las comprobaciones `PASS`; una herramienta que falta queda `SKIPPED` (`RAPID1448`) |
| 6 | `rapid next` | el plan, quién despliega, y que Rapid OS no lo hace |
| 7 | Apruebas y haces el merge | veredicto `pass` |

### Otros planes

El mismo run sirve para otros perfiles y plataformas: un `prototype` en una capa gratuita, o un plan `corporate` con Terraform. La [guía del modo deploy](../guides/modes/deploy.md) describe cada perfil, qué escribe `scaffold` y qué comprueba `verify`.

---

## Modo avanzado

No lo necesitas para hacer el laboratorio. El mismo ciclo con comandos (`rapid deploy recommend --json`, `rapid start deploy --spec-file spec.json --worktree`, `rapid deploy scaffold`, `rapid check --gate gate.deploy-verification -- rapid deploy verify`) está en la [guía del modo deploy](../guides/modes/deploy.md#modo-avanzado). El ciclo gobernado escrito a mano está en el [recorrido manual (Bajo el capó)](first-governed-project.md).
