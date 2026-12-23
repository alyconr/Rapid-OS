---
title: Instalación en Windows
description: Guía paso a paso para instalar y configurar Rapid OS en Windows 10 y 11 con PowerShell.
---

# Instalación en Windows

Esta guía detalla la instalación de Rapid OS en entornos Windows 10 y Windows 11 utilizando PowerShell.

---

## 1. Prerrequisitos en Windows

Asegúrate de contar con Python y Git instalados y registrados en las variables de entorno del sistema (`PATH`):

1. **Python 3.10+:** Descárgalo desde [python.org](https://www.python.org/downloads/windows/). Durante la instalación, marca la casilla **"Add python.exe to PATH"**.
2. **Git for Windows:** Descárgalo desde [git-scm.com](https://git-scm.com/download/win).
3. **PowerShell:** Abre Windows PowerShell o PowerShell 7.

Verifica en tu consola:

```powershell
python --version
git --version
```

---

## 2. Método A: Instalador automático de PowerShell (Recomendado)

El instalador oficial descarga el repositorio en `$HOME\.rapid-os`, fija la versión estable `v3.16.0` e instala un ejecutable `rapid.exe` en tu PATH de usuario:

```powershell
irm https://raw.githubusercontent.com/alyconr/Rapid-OS/v3.16.0/install.ps1 | iex
```

### ¿Qué hace este script?
1. Comprueba que `git` y `python` (3.10+) estén disponibles.
2. Clona el repositorio oficial en `$HOME\.rapid-os`.
3. Hace checkout de la versión estable `v3.16.0`.
4. Crea un entorno de Python propio en `$HOME\.rapid-os\.venv` e instala Rapid OS en él.
5. Copia `rapid.exe` a `$HOME\.rapid-os\bin` y añade esa carpeta a tu PATH de usuario. Solo `rapid.exe` queda en el PATH: el `python.exe` del entorno no reemplaza al tuyo.
6. Si un instalador anterior dejó una función `rapid` en tu `$PROFILE`, la quita (con copia `.rapid-os.bak`).
7. Abre una ventana nueva de PowerShell para que tome el PATH.

:::note Shortcuts globales (desde 3.2.0)
Al terminar, el instalador pregunta para qué agentes instalar los shortcuts en tu carpeta de usuario: escribe el tuyo (por ejemplo `claude`) y `/rapid-init`, `/rapid-feature` y el resto quedan disponibles en todos tus proyectos. Equivale a `rapid shortcuts install --global --harness <id>`, que puedes ejecutar después si te lo saltaste. Solo lo pregunta si el `rapid` instalado tiene `--global` y hay una terminal interactiva, y nunca instala nada sin tu respuesta. Las versiones anteriores a 3.2.0 no tienen `--global`, así que no lo preguntan; en ellas instala los shortcuts en cada proyecto con `rapid init --shortcuts`.
:::

:::note Extras de terceros (desde 3.2.0)
Si indicaste agentes para los shortcuts, el instalador pregunta después, una a una y con `[s/N]`, si instala para ellos la skill **ponytail** y el MCP de **CodeGraph**. Solo `s` instala; sin terminal no se instala nada. CodeGraph necesita Node.js y se instala con npm en una versión fijada. En un proyecto configurado, `rapid setup finish` detecta los extras instalados, actualiza las reglas de los agentes y prepara el índice local de CodeGraph. Consulta [Extras de terceros](../guides/extras.md).
:::

:::warning Shortcuts y hooks necesitan `rapid` en el PATH
Claude Code ejecuta los comandos de los shortcuts y los hooks en Git Bash, no en PowerShell. Por eso `rapid` tiene que ser un ejecutable en el PATH: una función de PowerShell o un `rapid` dentro de un `venv` activado solo en tu terminal no le llegan al agente. El instalador (Método A) y `pipx` lo resuelven; compruébalo dentro de Claude Code con `! which rapid`.
:::

:::tip Política de ejecución de PowerShell
Si PowerShell muestra el error `Running scripts is disabled on this system`, ajusta la política de ejecución del usuario actual:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```
:::

---

## 3. Método B: Instalación en un Entorno Virtual de Python (`venv`)

Si prefieres aislar Rapid OS dentro de un entorno virtual de desarrollo. Ten en cuenta que así `rapid` solo existe donde el `venv` está activado: para usar shortcuts y hooks con tu agente, usa el Método A o `pipx install git+https://github.com/alyconr/Rapid-OS.git@v3.16.0`.

```powershell
# 1. Crear el entorno virtual
python -m venv rapid-env

# 2. Activar el entorno virtual
.\rapid-env\Scripts\Activate.ps1

# 3. Instalar la versión estable desde GitHub
python -m pip install git+https://github.com/alyconr/Rapid-OS.git@v3.16.0

# 4. Verificar
rapid --version
```

---

## 4. Método C: Instalación desde el código fuente (Desarrollo)

Para trabajar sobre la rama `main` de desarrollo o contribuir a Rapid OS:

```powershell
git clone https://github.com/alyconr/Rapid-OS.git
cd Rapid-OS
python -m pip install -e .
python rapid.py guide
```

---

## 5. Verificación

Comprueba que el comando responda:

```powershell
rapid --version
rapid doctor
```

Continúa a la sección de [Verificación detallada](./verification.md).

---

## 6. Finales de línea en git {#line-endings-in-git}

Rapid OS verifica la evidencia byte a byte. Git para Windows trae `core.autocrlf=true`, que cambia los finales de línea en los dos sentidos: `git add` guarda como LF un archivo con algún CRLF, y un checkout convierte LF en CRLF. Sin protección, `rapid evidence verify`, `rapid eval show` y `rapid validate` fallan en un clon con `RAPID1205` y `RAPID1223`.

`rapid setup finish` y `rapid init` añaden esta regla a `.gitattributes`, en un bloque gestionado que no toca el resto del archivo. Súbelo junto con `.rapid-os/`:

```text
# RAPID-OS:BEGIN
.rapid-os/** -text
# RAPID-OS:END
```

`rapid doctor` avisa con `RAPID1436` cuando falta la regla. Ejecuta `rapid setup finish` para añadirla; una línea `.rapid-os/** -text` que escribiste tú fuera del bloque también vale, y Rapid OS no añade el bloque otra vez. Si `.rapid-os/` ya está en commits:

- **En la copia donde `rapid evidence verify` pasa** (tiene los bytes que escribió Rapid OS): añade la regla, ejecuta `git add --renormalize .rapid-os/` y haz commit.
- **En un clon que ya falla:** no renormalices, porque guardaría los bytes convertidos. Trae `.rapid-os/` de la copia buena.

La verificación sigue siendo estricta: no acepta un archivo convertido. Con finales mezclados el original no se puede reconstruir a partir del convertido, así que `RAPID1437` indica la causa probable sin intentar demostrarla.

## 7. Enviar specs y documentos desde PowerShell {#text-from-powershell}

Windows PowerShell 5.1 convierte a ASCII lo que pasa por tubería a un programa nativo como `rapid`: las tildes y la `ñ` llegan como `?` (`creación` queda `creaci?n`, y el id de la spec `reserva-p-blica` en vez de `reserva-publica`). Rapid OS no puede recuperar el texto, así que lo rechaza con `RAPID1415` y no escribe nada: `rapid start <modo> --spec-file -`, `rapid spec create`, `rapid spec revise` y `rapid setup doc --source drafted`.

Envía specs y documentos por un archivo temporal UTF-8 fuera de `.rapid-os`:

```powershell
$spec | Set-Content -Encoding utf8 $env:TEMP\rapid-spec.json
rapid start feature --spec-file $env:TEMP\rapid-spec.json

$doc | Set-Content -Encoding utf8 $env:TEMP\rapid-business.md
rapid setup doc business --source drafted --file $env:TEMP\rapid-business.md
```

`Set-Content -Encoding utf8` escribe un BOM en 5.1; Rapid OS lo acepta. En bash o zsh (Git Bash, WSL, macOS, Linux) stdin con un heredoc sigue bien. Los shortcuts `/rapid-<modo>` y `/rapid-init` le dan al agente la misma regla, y si un comando responde `RAPID1415` el agente reescribe el texto en un archivo en vez de mandarlo otra vez por tubería.

## 8. Empieza a usar los shortcuts

Si respondiste con tu agente a la pregunta final del instalador, ya está: abre tu agente en la carpeta de tu proyecto y escribe:

```text
/rapid-init
```

Si te la saltaste, una sola vez: `rapid shortcuts install --global --harness claude` (cambia `claude` por tu agente). En VS Code, en una versión anterior a 3.2.0, o si prefieres versionar los shortcuts con el repositorio, instálalos en la raíz del proyecto:

```powershell
rapid init --shortcuts
```

Después, en tu agente: `/rapid-feature <objetivo>`. Detalle en la [guía de shortcuts](../guides/shortcuts.md) y en [Primeros pasos](../getting-started.md).
