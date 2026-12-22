# Rapid OS y Pi desde cero

Elige el recorrido para tu terminal.

- **Linux (Bash) y macOS (Zsh)**. Sigue el [laboratorio en español](https://alyconr.github.io/Rapid-OS/es/tutorials/pi-lab) o [en inglés](../../docs/tutorials/pi-lab.md). Incluye la preparación del entorno, los casos de reservas y precios, la aprobación y la lectura de evidencias. El preparador imprime `cd`. En la copia de v3.15.0, si ves `Set-Location`, usa `cd "$lab"`.
- **Windows (PowerShell)**. Sigue los pasos detallados de esta página con Git Bash disponible para Pi.

## Laboratorio en Windows

Vas a crear una aplicación de reservas en Python. Ana reserva las 10:00 y el programa deja que Luis reserve la misma hora. Verás el fallo, pedirás a Pi que lo corrija y revisarás las pruebas antes de aprobar la historia.

**Rapid OS no instala Pi.** Necesitas ambos para esta prueba. Basta con instalar Rapid en una carpeta de tu equipo. Si ya tienes el entorno de desarrollo de este repositorio, puedes reutilizarlo.

| Qué necesitas | Quién lo instala y dónde |
| --- | --- |
| Python, Git y Node.js con npm | Tú, una vez en Windows. |
| Pi | Tú, una vez para tu usuario si aún no lo tienes. El acceso a un modelo se configura dentro de Pi. |
| Rapid OS con el panel | Tú, en `.venv` dentro de la copia del código de Rapid OS. No hace falta instalarlo globalmente. |
| Ponytail y CodeGraph | Los instala `rapid extras install` para Pi cuando lo pides. Son opcionales para Rapid. Este laboratorio comprueba ambos. |
| Atajos y hooks | `rapid init --shortcuts --hooks` los escribe en el proyecto de reservas. |
| Panel de terminal | `rapid pi ui install` lo agrega por separado a ese proyecto. |

Usa **PowerShell en Windows**. Los bloques marcados como PowerShell se ejecutan en la terminal. Los comandos que empiezan por `/` se escriben dentro de Pi. Necesitas conexión para descargar los componentes que falten. La aplicación usa solo la biblioteca estándar de Python. Las consultas a tu proveedor pueden generar costes.

- **Equipo nuevo**. Sigue los pasos 1 a 11 en orden. Son el laboratorio Feature completo.
- **Más recorridos**. Los pasos 12 a 14 prueban Bugfix, Explore, la sincronización y el consumo con dos modelos.
- **Ya tienes Rapid y Pi**. Verifica las versiones y las rutas de los pasos 1 a 4. Omite las instalaciones que ya pasen esas comprobaciones.
- **Ya tienes la carpeta de reservas preparada**. Si contiene `booking.py` y `.pi/extensions/rapid-os-ui`, conserva su ruta y sigue desde el paso 6.

## 1. Comprobar los requisitos de Windows

Abre PowerShell y ejecuta cada línea. Si ya tienes la carpeta de Rapid con `.venv`, también puedes comprobar Python con `& 'G:\VIBE-CODING\RAPID-OS\.venv\Scripts\python.exe' --version`.

```powershell
python --version
git --version
node --version
npm.cmd --version
```

Si una línea falla o abre Microsoft Store, instala solo el componente que falte. Cierra y vuelve a abrir PowerShell después de instalar y repite las cuatro comprobaciones.

| Herramienta | Qué instalar si falta |
| --- | --- |
| Python | [Python para Windows](https://www.python.org/downloads/windows/) 3.10 o superior. El laboratorio se probó con 3.12. Si el instalador ofrece **Add python.exe to PATH**, márcalo. |
| Git | [Git para Windows](https://git-scm.com/download/win) con Git Bash. Pi usa Git Bash para ejecutar comandos en [Windows](https://docs.pi.dev/latest/windows). |
| Node.js y npm | [Node.js](https://nodejs.org/en/download) con el instalador de Windows y npm. Para Pi 1.10.0 usa Node 22.19 o posterior. Se probó con Node 24. |

## 2. Verificar o instalar Pi

Si elegiste `pi` en el instalador de Rapid, esa selección sirve para añadir atajos y ofrecer los extras. Comprueba por separado que el ejecutable de Pi esté disponible.

```powershell
Get-Command pi.cmd -All -ErrorAction SilentlyContinue | Select-Object Source
```

Si aparece una ruta, ejecuta `pi.cmd --version`. Con una instalación que funciona puedes continuar. La versión de referencia del laboratorio es **1.10.0**. No necesitas reemplazar una versión distinta solo para comprobarla.

**Solo si falta Pi**, usa este comando de [instalación con npm](https://docs.pi.dev/latest/quickstart) fijando la versión de la prueba. Se usa `.cmd` para evitar bloqueos de los archivos `.ps1` de npm.

```powershell
npm.cmd install -g --ignore-scripts @earendil-works/pi-coding-agent@1.10.0
```

Abre otra ventana de PowerShell y verifica el resultado.

```powershell
(Get-Command pi.cmd).Source
pi.cmd --version
```

Si npm terminó bien y Windows no encuentra `pi.cmd`, consulta `npm.cmd prefix -g`. Comprueba que esa carpeta contenga `pi.cmd` y que esté en el `Path` de tu usuario. Para probarlo solo en la ventana actual puedes ejecutar `$env:Path = "$(npm.cmd prefix -g);$env:Path"`.

Puedes seguir sin iniciar sesión. En el paso 7 conectarás Pi con tu proveedor antes de enviar consultas.

## 3. Preparar la copia correcta de Rapid OS

### 3.1 Localizar los archivos

Vas a usar **dos carpetas diferentes**. `$repo` contiene las herramientas y el ejemplo inicial. `$lab` contendrá tu aplicación de reservas. Ejecutarás `rapid init` únicamente en `$lab`.

El panel y este laboratorio forman parte de Rapid OS desde `v3.15.0`. Una copia o instalación anterior, como `v3.14.0`, no los incluye.

- Si estás en el equipo de desarrollo, usa la ruta del primer bloque.
- Si recibiste `Rapid-OS-Pi-laboratorio-local.zip`, usa **Extraer todo** en el Explorador de archivos y elige una carpeta nueva. Por ejemplo, si lo extraes en `C:\Pruebas`, usa `$repo = 'C:\Pruebas\RAPID-OS'`. La carpeta correcta contiene `pyproject.toml`. No copies un entorno `.venv` de otro equipo.

```powershell
$repo = 'G:\VIBE-CODING\RAPID-OS'
$env:PYTHONUTF8 = '1'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding
foreach ($archivo in 'pyproject.toml','rapid_os\orchestration\ui_state.py','pi-ui\src\index.ts','examples\pi-lab\preparar.py','examples\feature-lab\starter\booking.py') {
    if (-not (Test-Path -LiteralPath "$repo\$archivo")) { throw "Falta $archivo en $repo" }
}
$pythonRapid = "$repo\.venv\Scripts\python.exe"
Test-Path -LiteralPath "$repo\.venv\Scripts\rapid.exe"
```

Si falta un archivo del primer bloque, comprueba la ruta y la copia que recibiste. Si la última línea muestra `True`, pasa a 3.3. Si muestra `False`, sigue con 3.2. Usa esta misma ventana hasta terminar el paso 5 para conservar las variables.

### 3.2 Instalar Rapid en un entorno nuevo

En una copia nueva, crea el [entorno virtual de Python](https://docs.python.org/3/library/venv.html) y haz una [instalación editable](https://pip.pypa.io/en/stable/topics/local-project-installs/) del código de `$repo`. Ejecuta este bloque solo si estás preparando un entorno nuevo. Si ya existe `.venv` con otro uso, conserva esa carpeta y usa una copia limpia del proyecto.

```powershell
python -m venv "$repo\.venv"
if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear el entorno de Python.' }
& $pythonRapid -m pip install -e "$repo"
if ($LASTEXITCODE -ne 0) { throw 'Falló la instalación local de Rapid OS.' }
```

El entorno nuevo necesita acceso a las dependencias de compilación de Python. Si ya tienes un entorno creado con `uv` y Rapid funciona, puedes usarlo aunque no contenga `pip`.

### 3.3 Verificar el ejecutable y las funciones del panel

```powershell
$env:Path = "$repo\.venv\Scripts;$env:Path"
(Get-Command python).Source
(Get-Command rapid).Source
python --version
rapid --version
rapid status --help | Select-String -SimpleMatch '--full'
rapid pi ui install --help
```

Las rutas de Python y Rapid deben apuntar a `$repo\.venv\Scripts`. Busca `--full` y la ayuda de `rapid pi ui install`. Si falta cualquiera, detente y revisa `Get-Command rapid -All`. El cambio de `Path` dura solo en esta ventana y se hereda al abrir Pi desde ella. No hace falta modificar la instalación global, ejecutar `Activate.ps1` ni compilar el panel con npm.

## 4. Comprobar e instalar los extras de Pi

Antes de preparar el proyecto, ejecuta en la misma terminal, fuera de cualquier otro proyecto gobernado por Rapid.

```powershell
Set-Location -LiteralPath $repo
rapid extras list --harness pi --json
```

Comprueba que en `entries` aparezca `ponytail` con `installed` y `codegraph` con `registered`. El campo `codegraph.cli` también debe indicar `installed`. Si se cumplen las tres condiciones, omite las instalaciones.

Si falta alguno, ejecuta **solo la línea correspondiente**. Estos comandos modifican el perfil de tu usuario. Puedes añadir `--dry-run` para ver los cambios previstos.

```powershell
rapid extras install ponytail --harness pi
rapid extras install codegraph --harness pi
```

Ponytail queda en `$HOME\.pi\agent\skills`. Rapid usa npm si hace falta instalar la versión de CodeGraph que requiere y registra su servidor MCP en `$HOME\.pi\agent\mcp.json`. El índice del código se prepara al inicializar el proyecto. Comprueba el resultado antes de continuar.

```powershell
rapid extras list --harness pi --json
codegraph.cmd --version
Test-Path "$HOME\.pi\agent\skills\ponytail\SKILL.md"
Test-Path "$HOME\.pi\agent\skills\ponytail-review\SKILL.md"
```

Espera una versión de CodeGraph y dos valores `True`. Si Windows muestra `EPERM` al actualizar CodeGraph, cierra los agentes que estén usando su servidor y repite la instalación pendiente. Consulta la [guía de extras](../../docs/guides/extras.md) si persiste.

## 5. Crear el proyecto de reservas

Elige **5A o 5B**. Ambas rutas producen un proyecto independiente con el fallo original. Para aprender qué comando hace cada cosa, sigue 5A. Para repetir el ejercicio rápidamente, usa 5B.

### 5A. Preparación manual desde una carpeta vacía

**Crear la carpeta y el repositorio Git.** Puedes cambiar el nombre del último directorio. El bloque se detiene si la ruta ya existe para proteger tu trabajo.

```powershell
$lab = Join-Path $HOME 'Proyectos\reservas-pi'
if (Test-Path -LiteralPath $lab) { throw "Usa una carpeta nueva. Ya existe $lab" }
New-Item -ItemType Directory -Path $lab -ErrorAction Stop
Set-Location -LiteralPath $lab
git init -b main
if ($LASTEXITCODE -ne 0) { throw 'No se pudo iniciar Git.' }
'__pycache__/','*.pyc','.codegraph/','.rapid-os/*.bak' | Set-Content .gitignore -Encoding ascii
```

**Copiar la aplicación inicial y ejecutar las pruebas originales.** Solo se copian los tres archivos del ejemplo inicial. La solución queda fuera del proyecto.

```powershell
$inicio = Join-Path $repo 'examples\feature-lab\starter'
New-Item -ItemType Directory -Path tests
Copy-Item -LiteralPath "$inicio\booking.py" -Destination .
Copy-Item -LiteralPath "$inicio\tests\__init__.py","$inicio\tests\test_booking.py" -Destination tests
python -B -m unittest discover -s tests -t .
if ($LASTEXITCODE -ne 0) { throw 'Revisa las pruebas iniciales antes de seguir.' }
python -B "$repo\examples\pi-lab\comprobar.py" antes
```

Espera `Ran 2 tests` y `OK`. La simulación te muestra dos casos de doble reserva. Las dos pruebas iniciales aún no comprueban ese problema.

**Inicializar Rapid para Pi.** Rapid usa **inglés por defecto**. Deja `$idioma` vacío para conservar el idioma que ya tengas, o escribe `'es'` para usar español solo en este proyecto. Se usa el arquetipo `mvp` y se omiten los documentos opcionales de negocio para este ejemplo.

```powershell
$idioma = ''   # 'es' para español en este proyecto
$env:PYTHONUTF8 = '1'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding
$env:CODEGRAPH_TELEMETRY = '0'
if ($idioma) { $env:RAPID_LANG = $idioma }
rapid init --yes --agents pi --archetype mvp --skip-docs --shortcuts --hooks --test-command "python -m unittest discover -s tests -t ."
$salida = $LASTEXITCODE
$env:RAPID_LANG = $null
if ($salida -ne 0) { throw 'Revisa la salida de rapid init.' }
if ($idioma) { rapid config language $idioma --project }
```

**Instalar el panel opcional y comprobar los extras.** Los hooks ya están en `.pi/extensions/rapid-os.ts`. Este comando agrega el panel en su propia carpeta.

```powershell
rapid pi ui install
if ($LASTEXITCODE -ne 0) { throw 'No se instaló el panel de Pi.' }
(rapid pi ui status --json | ConvertFrom-Json).files | Group-Object state
(rapid next --json | ConvertFrom-Json).action.kind
Get-Content AGENTS.md -Encoding UTF8 | Select-String 'ponytail|codegraph'
Test-Path .codegraph
codegraph.cmd explore "create_booking"
```

Debes ver todos los archivos del panel en `installed`, la acción `author_spec`, los dos extras en las reglas, `True` y una referencia a `booking.py`. Si faltan los extras, completa el paso 4 y ejecuta `rapid setup finish` desde `$lab`. Vuelve a comprobar el resultado antes de continuar.

**Comprobar los siete modos.** El bloque consulta las instrucciones de Pi sin entregar ninguna especificación. No abre historias. La selección de Pi se limita a estas consultas y luego se restaura el valor anterior. Espera siete líneas `OK`.

```powershell
$agenteAnterior = $env:RAPID_HARNESS
try {
    $env:RAPID_HARNESS = 'pi'
    foreach ($modo in 'feature','bugfix','refactor','hardening','research','deploy','explore') {
        $respuesta = if ($modo -eq 'explore') { rapid explore status --json } else { rapid start $modo --json }
        $accion = ($respuesta | ConvertFrom-Json).action
        if ($accion.kind -notin 'author_spec','explore' -or
            $accion.instructions -notmatch 'codegraph' -or $accion.instructions -notmatch 'ponytail') {
            throw "Revisa las instrucciones de $modo"
        }
        "OK  /rapid-$modo"
    }
    if ((rapid status --json --full | ConvertFrom-Json).run) { throw 'Hay una historia activa.' }
} finally {
    $env:RAPID_HARNESS = $agenteAnterior
}
```

**Guardar el punto de partida.** Ejecuta este bloque únicamente dentro de la carpeta nueva. Revisa la lista antes del commit. La identidad de ejemplo se usa solo para ese commit.

```powershell
git status --short
git add -- .gitignore .gitattributes .pi .rapid-os AGENTS.md booking.py tests
git diff --cached --stat
```

```powershell
git -c user.name="Rapid Pi Lab" -c user.email="lab@example.invalid" -c commit.gpgsign=false commit -m "Estado inicial del laboratorio de reservas"
git status --short
$lab
```

El último `git status` debe quedar vacío. Copia la ruta de `$lab` y **continúa en el paso 6**.

### 5B. Preparación automática en una carpeta temporal

El [preparador](preparar.py) automatiza el paso 5A con los requisitos de los pasos 1 a 4. Elige **una** línea.

```powershell
# Carpeta tuya, en inglés
python -B "$repo\examples\pi-lab\preparar.py" --carpeta "$HOME\Proyectos\reservas-pi"
# La misma, en español
python -B "$repo\examples\pi-lab\preparar.py" --carpeta "$HOME\Proyectos\reservas-pi" --idioma es
# Carpeta temporal nueva en cada intento
python -B "$repo\examples\pi-lab\preparar.py"
```

La carpeta debe ser nueva y estar fuera de otro repositorio Git. Si ya existe, el preparador se detiene sin tocarla.

Busca siete líneas `OK  /rapid-…` y `Git limpio y sin ejecución activa`. También se comprueba que las instrucciones de `feature`, `bugfix`, `refactor`, `hardening`, `research`, `deploy` y `explore` mencionen ambos extras. El preparador no envía consultas al modelo ni abre historias. Guarda la última línea `Set-Location` para el paso 6.

## 6. Abrir dos terminales en la misma carpeta

Abre **dos ventanas de PowerShell independientes**. A será para Pi y B para tus verificaciones y tu decisión. Ejecuta el bloque en ambas. Ajusta `$repo` a la ruta del paso 3 y `$lab` a la carpeta que acabas de crear. Si elegiste 5B, sustituye la línea `Set-Location` por la que imprimió el preparador.

```powershell
$repo = 'G:\VIBE-CODING\RAPID-OS'
$lab = Join-Path $HOME 'Proyectos\reservas-pi'
$env:Path = "$repo\.venv\Scripts;$env:Path"
$env:PYTHONUTF8 = '1'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding
$env:CODEGRAPH_TELEMETRY = '0'
Set-Location -LiteralPath $lab -ErrorAction Stop
Get-Location
(Get-Command rapid).Source
```

En **B**, reproduce el fallo y revisa qué se instaló.

```powershell
python -B "$repo\examples\pi-lab\comprobar.py" antes
git status --short
(rapid next --json | ConvertFrom-Json).action.kind
(rapid pi ui status --json | ConvertFrom-Json).files | Group-Object state
Get-ChildItem .pi\extensions -Name
Get-Content AGENTS.md -Encoding UTF8 | Select-String 'ponytail|codegraph'
codegraph.cmd explore "create_booking"
```

**La carpeta importa.** Pi y Rapid leen la carpeta desde la que los abres. Comprueba en ambas terminales que `Get-Location` muestre la raíz del proyecto, la que contiene `.rapid-os`. Si abres Pi en una carpeta interior como `tests`, el panel te indica la ruta correcta.

**Resultado esperado**

- Aparecen dos casos en que Ana y Luis obtienen las 10:00. El segundo incluye espacios. Cada caso arranca con una agenda vacía.
- Git no muestra cambios. Rapid pide `author_spec`. Todos los archivos del panel están en `installed`.
- `rapid-os.ts` contiene los hooks y `rapid-os-ui` contiene el panel. El archivo `AGENTS.md` menciona ambos extras y CodeGraph encuentra `booking.py`.
- Revisa las extensiones antes de confiar en la carpeta. Puedes abrirlas con `Get-Content .pi\extensions\rapid-os.ts` y `Get-Content .pi\extensions\rapid-os-ui\index.ts`.

## 7. Activar Pi y reconocer el panel

En **A**, arranca Pi con las plantillas del proyecto. Así evitas que un atajo global antiguo se adelante al del laboratorio. Esto solo afecta a esta ejecución y mantiene disponibles las skills de usuario.

```powershell
pi.cmd --no-prompt-templates --prompt-template .pi/prompts
```

Si Pi te solicita confianza, revisa la ruta y elige **Trust (this session only)** para esta carpeta. Evita dar confianza a todo el directorio temporal. Si no aparece el panel, usa `/trust` y después `/reload` dentro de Pi. Cuando termine de cargar deberías ver **RAPID OS** y **No active run** sobre el editor (**Sin ejecución activa** si elegiste español).

**Conectar un modelo por primera vez**

1. Escribe `/login` en Pi, elige tu proveedor y sigue sus indicaciones de acceso. Si ya tienes acceso configurado, puedes pasar al punto siguiente.
2. Escribe `/model` y elige uno de los modelos disponibles. Comprueba el modelo en `/rapid usage`. El desglose por proveedor aparece después de la primera respuesta con consumo.
3. Si aparece `No model` o `Sin modelo`, resuelve el acceso antes del paso 8. Mientras tanto puedes recorrer el panel. Guarda las credenciales solo donde lo indique el proveedor, fuera del proyecto de reservas.

En Pi, escribe **un comando por vez**. Cierra cada vista con `Esc`. Dentro del panel, las teclas `1` a `8`, `Tab` y las flechas laterales cambian de vista.

| Comando de Pi | Qué comprobar |
| --- | --- |
| `/rapid` | Resumen en modo compacto. Aún no hay trabajo activo y la siguiente acción es elegir un modo. |
| `/rapid actions` | Los siete modos de ingeniería. Elegir uno solo lo escribe en el editor. Bórralo sin enviarlo. |
| `/rapid settings` | Interfaz, alertas, idioma, versiones y estado de CodeGraph y Ponytail. |
| `/rapid ui full` | Tras confirmar, cambian el encabezado y el pie. Comprueba modelo y rama. |
| `/rapid ui compact` | Se recuperan el encabezado y el pie de Pi. |
| `/rapid ui off` y luego `/rapid ui compact` | Puedes ocultar y recuperar la interfaz sin desinstalar los hooks. |

Cambia el ancho de la ventana con `/rapid` abierto. A partir de 110 columnas aparecen dos columnas y por debajo una sola, sin líneas cortadas. Si los símbolos se ven mal, cierra Pi, ejecuta `$env:RAPID_PI_ASCII = '1'` y vuelve a abrirlo.

**Idioma.** Ejecuta `rapid config language es --project` en B. El panel cambia solo en uno o dos segundos. Vuelve al inglés con `rapid config language en --project` y revisa `git status --short` en B. Estos cambios afectan al panel. Los atajos ya generados conservan el idioma de instalación. Si definiste `RAPID_LANG` en la terminal, tiene prioridad sobre el proyecto.

## 8. Verificar los extras y el consumo con una consulta real

En **A** configura temporalmente avisos bajos.

```text
/rapid context 1
/rapid budget 100
```

Envíale a Pi este mensaje como una consulta normal.

```text
Solo diagnóstico. Ejecuta rapid next --json. Sin iniciar una historia ni editar archivos, usa primero codegraph_explore para ubicar BookingSystem.create_booking y sus pruebas. Si no hay MCP usa codegraph.cmd explore "create_booking" e indica que usaste la CLI. Lee la skill ponytail instalada para Pi. Explica en tres líneas por qué Luis puede reservar la hora de Ana, qué archivo tocarías y qué cambio evitarías. Muestra qué herramientas usaste.
```

Expande las llamadas de herramientas. Busca una consulta real de CodeGraph y la lectura de `ponytail/SKILL.md`. Si se usó la CLI, queda probado el índice local y queda pendiente verificar el transporte MCP. Una frase del modelo diciendo que usó un extra no demuestra que lo ejecutó.

1. Compara `/rapid usage` con `/session` en la misma sesión. Los totales deben coincidir. Revisa proveedor, modelo efectivo, tokens e importe estimado si hay precio disponible. Puede aparecer una fila separada de herramientas y resúmenes.
2. En **Tools** (Herramientas) CodeGraph debe figurar con una llamada correcta y Ponytail como skill cargada. Cargada significa que el agente leyó la skill, no que la siguió.
3. El presupuesto de 100 tokens es acumulado y avisa al 80 % y al 100 %, con el exceso. Si la primera respuesta supera ambos límites, puedes ver solo el aviso del 100 %. El aviso de contexto usa el porcentaje de la ventana del modelo activo. Si aún está por debajo del 1 %, mantén el umbral bajo hasta que avance la historia. Un aviso no detiene la tarea.
4. Cuando termines de comprobar los avisos, restablece `/rapid context 50` y `/rapid budget off`. Si compactas el contexto, el porcentaje puede quedar sin dato hasta la próxima respuesta.

## 9. Pedir la funcionalidad a Pi

En **A**, pega la línea completa como un solo mensaje. El guion en `/rapid-feature` identifica al atajo de ingeniería. El espacio en `/rapid usage` abre una vista del panel.

```text
/rapid-feature Impide reservas dobles en BookingSystem.create_booking. Trabaja en una sola tarea T001 y solo cambia booking.py y tests/test_booking.py. AC1: si Ana reservó "10:00", el intento de Luis para "10:00" lanza SlotAlreadyBookedError, subtipo de RuntimeError, conserva la lista y permite reservar "11:00" con id 2. AC2: si Luis pide " 10:00 " con espacios exteriores, también se rechaza con ese error y la lista queda intacta. Conserva las dos pruebas originales y agrega test_ac1_conflict y test_ac2_spaces con unittest. Demuestra el fallo antes de corregirlo y usa rapid check con el comando configurado. Consulta CodeGraph antes de leer el código, aplica ponytail y revisa el diff con ponytail-review. Sigue rapid next --json, sin dependencias nuevas ni commits. Detente cuando Rapid solicite aprobación humana.
```

Si Pi necesita una aclaración, la regla es comparar horas como texto tras quitar espacios exteriores. No hay fechas, concurrencia ni persistencia. Si el agente se detiene con una tarea automática pendiente, usa `/rapid-next`. Deja que un solo agente conduzca la historia.

La línea de **A** muestra la fase, la tarea activa, el progreso y los controles. Abre `/rapid` mientras trabaja para ver los criterios AC1 y AC2 pendientes.

También puedes observar en **B** con este bloque. Repítelo cuando quieras actualizar los datos.

```powershell
$s = rapid status --json --full | ConvertFrom-Json
$s.run | Select-Object id,mode,harness,status
$s.next_action.kind
$s.run.tasks | Format-Table id,status
$s.run.gates | Format-Table id,status,last_evidence_result,last_evidence_id
$s.run.test_strength.criteria | Format-Table id,status
$s.diagnostics
```

Busca `mode = feature`, **`harness = pi`** y la tarea `T001`. La línea base puede completarse durante el arranque. Después verás `implement_task`, `verify` y finalmente `await_human_approval`. Algunas etapas duran pocos segundos.

## 10. Revisar antes de aprobar

Cuando Pi se detenga, en **A** abre estas vistas y cierra cada una con `Esc`.

| Vista | Evidencia que debes buscar |
| --- | --- |
| `/rapid` | La fase pide tu aprobación con el símbolo ◈ y muestra el comando para B. |
| `/rapid tasks` | T001 terminada, con su descripción completa al pulsar Enter. |
| `/rapid gates` | Las pruebas pasaron y su control sigue pendiente de formalizar. La revisión humana te espera a ti. |
| `/rapid quality` | AC1 y AC2 demostrados por pruebas que fallan sin el arreglo. |
| `/rapid evidence` | Resultados de pruebas, revisiones y cambios agrupados, con sus identificadores. |
| `/rapid actions` | `/rapid-approve` explica la decisión. Abrir esta vista no concede aprobación. |

En **B** revisa los cambios antes de ejecutar el código de Pi.

```powershell
git status --short
git diff HEAD -- booking.py tests/test_booking.py
$s = rapid status --json --full | ConvertFrom-Json
$s.run.test_strength | Select-Object verdict,reason
$s.run.test_strength.criteria | Format-Table id,status
$s.evidence | Format-Table id,kind,result,summary -Wrap
$paso = (rapid next --json | ConvertFrom-Json).action
$paso.kind
$paso.gate_ids
$paso.commands | Format-Table id,display -Wrap
```

Rapid también puede generar registros de la historia en `.rapid-os/`. Comprueba que las dos pruebas originales sigan íntegras. Busca **4 pruebas correctas**, `verdict = pass` y los dos criterios en `proved`. Es normal que `gate.tests` aún muestre `pending` con `last_evidence_result = PASS` antes del cierre.

Ejecuta la comprobación externa en **B**.

```powershell
python -B "$repo\examples\pi-lab\comprobar.py" despues
$LASTEXITCODE
```

[El comprobador](comprobar.py) reproduce los dos intentos en agendas independientes. En cada caso Luis recibe `SlotAlreadyBookedError`, Ana conserva su reserva y Luis consigue las 11:00 con id 2. Debes ver cuatro líneas `OK` y código de salida `0`. Si algo falla, conserva la salida y pide a Pi que revise el fallo siguiendo el estado de Rapid. No apruebes un resultado incompleto.

## 11. Tomar la decisión y cerrar la historia

Esta parte te corresponde a ti. Solo si estás conforme, `$paso.kind` es `await_human_approval` y el comando ofrecido corresponde a `gate.final-verification`, ejecútalo en **B**, fuera de Pi. Lee la confirmación y responde de forma interactiva.

```powershell
rapid approve gate.final-verification
rapid next --json
```

Si Rapid pide otra compuerta, revisa la que realmente indicó. En Pi, `/rapid-approve` solo explica la decisión pendiente. Nunca edites `.rapid-os/` para cambiar su estado.

Mira **A** sin tocar nada. El panel debe pasar de ◈ a listo para finalizar en uno o dos segundos. Si no cambia, ejecuta `/rapid refresh` y anótalo como fallo. Si Rapid pide `finish`, envía `/rapid-next` para que Pi cierre la historia. Si ya dice `done`, pasa directamente a la comprobación final en **B**.

```powershell
$fin = rapid status --json --full | ConvertFrom-Json
$fin.last_run | Select-Object run_id,status
$fin.next_action.kind
$fin.outcome
if ($fin.run -or $fin.last_run.status -ne 'finished' -or
    $fin.next_action.kind -ne 'done' -or $fin.outcome -ne 'pass' -or $fin.diagnostics.Count) {
    throw 'La historia no tiene un cierre verificado. Revisa rapid next --json.'
}
python -B "$repo\examples\pi-lab\comprobar.py" despues
if ($LASTEXITCODE -ne 0) { throw 'Falló la simulación de los clientes.' }
'OK  Historia terminada y reservas verificadas'
```

Abre `/rapid` en **A**. Debes ver el cierre con el veredicto `PASS`, los resultados al 100 %, la lista de calidad con sus evidencias, el consumo y los próximos pasos. `/rapid quality` debe conservar los criterios demostrados.

**Criterio de éxito.** La ejecución quedó registrada con Pi, los dos extras tienen evidencia de uso, el panel reflejó la tarea y el consumo, la simulación funciona y Rapid terminó en `done` con resultado `pass`. `UNVERIFIED` o una aprobación pendiente dejan la prueba abierta.

Si vas a conservar el proyecto, revisa `git status --short` y guarda los cambios que hayas revisado en un commit local. Para otra historia usa `/new` en Pi después del cierre. Para repetir exactamente este ejercicio vuelve al paso 5 y elige una carpeta nueva.

## 12. Laboratorio Bugfix

Una tienda cobra **-900** al aplicar un 10 % de descuento sobre 100. Este recorrido comprueba que el panel muestra la causa raíz, la reproducción y la regresión. Prepara otro proyecto desde una ventana nueva con las variables del paso 6.

```powershell
python -B "$repo\examples\pi-lab\preparar.py" --caso precios --carpeta "$HOME\Proyectos\precios-pi"
Set-Location -LiteralPath "$HOME\Proyectos\precios-pi"
python -B "$repo\examples\pi-lab\comprobar.py" antes
pi.cmd --no-prompt-templates --prompt-template .pi/prompts
```

Dentro de Pi, confía en la carpeta y envía esta línea.

```text
/rapid-bugfix OrderPricer.calculate_total cobra -900 al aplicar un 10 % de descuento sobre 100 y debe cobrar 90. AC1: un descuento del 10 % sobre 100 cobra 90 y uno del 25 % cobra 75. Localiza la causa raíz con CodeGraph antes de tocar código. Conserva la prueba original y agrega test_ac1_descuento con unittest, que debe fallar antes del arreglo. Cambia solo pricer.py y tests/test_pricer.py con la corrección mínima según ponytail. Sigue rapid next --json, sin dependencias nuevas ni commits. Detente cuando Rapid solicite aprobación humana.
```

| Cuándo | Qué debe mostrar `/rapid` |
| --- | --- |
| Al empezar | **Root cause** (Causa raíz) con `pricer.py` y el símbolo. Reproducción y regresión pendientes. |
| Tras la prueba que falla | La reproducción marcada con su evidencia. El fallo esperado no aparece como error del run. |
| Tras el arreglo | La regresión aprobada con su evidencia. |
| Al detenerse | Tu aprobación pendiente, igual que en el paso 10. |

Revisa el diff, ejecuta `comprobar.py despues` en otra terminal y decide como en los pasos 10 y 11. Usa `test_ac1_descuento` para asociar la prueba con el criterio `AC1`. Rapid también reconoce otras formas de indicar el criterio, como un comentario `# AC1` justo encima de la prueba. Comprueba que la prueba falle sin el arreglo.

## 13. Laboratorio Explore

Explorar sirve para aprender antes de comprometerte con una historia. No tiene controles ni aprobación. Usa el proyecto de reservas después de cerrar el paso 11 y guardar sus cambios en un commit. En Pi, empieza con `/new` y envía esta línea.

```text
/rapid-explore Una lista de espera por hora basta para avisar a Luis cuando Ana cancela. Prototipo de 45 minutos con estrategia tdd. Registra lo que aprendas con rapid note y detente para que yo decida el resultado.
```

Con el arquetipo `mvp` Rapid crea una carpeta hermana, `reservas-pi-explore-E001`, para que el prototipo no toque tu proyecto.

| Dónde | Qué comprobar |
| --- | --- |
| Línea sobre el editor | `EXPLORE` con la hipótesis y el tiempo restante. |
| `/rapid` | Hipótesis, cambios sin nota, estrategia `TDD` y sus avisos. |
| `/rapid gates` y `/rapid tasks` | Muestran los resultados posibles y el progreso sin inventar controles ni tareas formales. |
| `/rapid actions` | Prepara notas sin enviarlas. |
| `/rapid evidence` | Comprueba el diario con `rapid note list --session E001 --json` y pulsa Enter para desplegarlo. |
| `/rapid quality` | Distingue los archivos detectados de la ejecución de pruebas. |
| `/rapid usage` | Separa el consumo de la exploración del de la sesión. |

Cierra tú la exploración en **B** con el resultado que corresponda: `validated`, `refuted` u `open`.

```powershell
rapid explore end --outcome validated --conclusion "Escribe aquí lo que aprendiste"
$panel = rapid status --json --full | ConvertFrom-Json
$panel.last_activity
$panel.last_exploration.outcome
$panel.exploration_journal
git worktree list
```

El panel debe conservar el cierre de Explore con su resultado y el consumo observado. Comprueba que `last_activity` sea `exploration` y que el diario cuente la conclusión una sola vez. `rapid next` puede seguir mostrando la historia anterior. La conclusión queda en `JOURNAL.md`. Revisa los cambios del prototipo antes de decidir si quieres limpiar su espacio con `rapid explore clean E001`.

## 14. Sincronización, dos modelos y recuperación

Haz estas pruebas durante cualquiera de los recorridos. Anota lo que veas aunque coincida.

| Prueba | Pasos | Resultado esperado |
| --- | --- | --- |
| Dos modelos | Cambia con `/model` a mitad de una historia y envía otra consulta. Abre `/rapid usage`. | Dos filas de modelo. Su suma coincide con el total y con `/session`. La ventana de contexto pasa a ser la del modelo nuevo. |
| Presupuesto | `/rapid budget 100` y una consulta corta. | Un aviso del 100 % con el exceso. La siguiente respuesta no lo repite y Pi sigue trabajando. |
| Decisión desde B | Aprueba en B con `/rapid gates` abierto en A. | El control cambia solo. |
| Recarga | Con un run activo ejecuta `/reload` en Pi. | El panel recupera tarea y controles. El consumo del run queda como **parcial** y el de la sesión no cambia. |
| Sesión nueva | Tras cerrar la historia ejecuta `/new` y abre `/rapid usage`. | La sesión empieza en cero. El run anterior figura como no disponible, nunca con el consumo de la sesión nueva. |
| Lectura fallida | Cierra Pi. En A ejecuta `$env:Path = ($env:Path -split ';' \| Where-Object { $_ -notlike '*\.venv\Scripts*' }) -join ';'` y vuelve a abrirlo. | El panel dice que no encuentra `rapid`, o que le falta `status --full` si tienes otra versión instalada, y no ofrece acciones. Abre una terminal nueva con el bloque del paso 6 para recuperarlo. |

## 15. Comprehend en Pi

Con el panel y los atajos actualizados, ejecuta `/reload`. Anota `git status --short` y `rapid next --json` antes de empezar y compáralos al terminar. Usa `/new` entre casos.

1. En reservas, abre Acciones y elige el borrador de aprendizaje. Para revisar un commit concreto, sustituye el objetivo del borrador por `commit` seguido del identificador de la funcionalidad que figura en `git log --oneline`. Empieza por la parte 2, equivócate en un caso límite y comprueba que te deja corregirte sin renumerar las partes. Busca los bloques indicados en Resumen.
2. En precios, envía `/rapid-comprehend entrevista pricer.py`. Cambia de modelo tras una pregunta y responde `continúa`. Si falla el proveedor al inicio, cambia de modelo y reintenta en la misma rama. Debe conservar la entrevista. Espera una pregunta por turno y comprueba que el repaso final incluye las repreguntas y la autoría.
3. En reservas, tras cerrar Explore, usa `/rapid-comprehend exploración E001` con el identificador real. Contrasta la conclusión con `rapid note list --session E001 --json`. Las notas del prototipo deben distinguirse de las pruebas del run anterior.
4. En un repositorio sin Rapid OS, con el atajo global cargado, pide un mapa de una ruta. Verifica que no inicializa el proyecto ni ejecuta su código.
5. Solicita HTML y Markdown en archivos nuevos fuera del repositorio. Abre el HTML sin conexión y prueba los tres tamaños y una ventana estrecha. Revisa el índice de la guía y contrasta las referencias con el código. Verifica que la explicación oral tiene entre 110 y 140 palabras.

## Si algo no coincide

| Síntoma | Siguiente comprobación |
| --- | --- |
| Faltan `--full` o `rapid pi ui` | Comprueba `(Get-Command rapid).Source` en ambas terminales. Reinicia Pi desde A con la ruta corregida. |
| El panel dice que no hay proyecto | Pi se abrió fuera de la raíz. Ciérralo, vuelve a la carpeta que contiene `.rapid-os` y ábrelo de nuevo. |
| El panel dice `Outdated` o `Desactualizado` | El motivo aparece al lado. Comprueba `rapid status --json --full` en la misma terminal y pulsa **R**. |
| `Duplicated between folders` en `/rapid settings` | Un atajo o una skill está en tu usuario y en el proyecto. Conserva la copia que quieras. Nada se borra solo. |
| No aparecen `/rapid` o los atajos | Confirma el directorio, revisa `rapid pi ui status --json` y `rapid doctor`. Si aparece `RAPID1456`, revisa la confianza de esta carpeta y recarga Pi. |
| `RAPID1321` en `rapid doctor` | Hay atajos globales y locales. El arranque del paso 7 limita esta sesión a las plantillas del proyecto. Puedes conservar ambos juegos. |
| `RAPID203` para `business.md` | El laboratorio omite ese documento opcional. Las reglas de la reserva están en la historia del paso 9. |
| CodeGraph figura registrado y no aparece en Pi | Revisa `rapid extras list --harness pi --json` y el índice con `codegraph.cmd explore "create_booking"`. Verifica la carga del servidor MCP por separado. |
| Pi no encuentra Ponytail | En B comprueba `Test-Path "$HOME\.pi\agent\skills\ponytail\SKILL.md"` y repite con `ponytail-review`. Recarga Pi. |
| El panel indica otro agente | Comprueba que la historia la inició Pi desde el proyecto nuevo. Revisa si una variable `RAPID_HARNESS` está forzando la detección. |
| `RAPID1467` | Revisa qué criterio carece de una prueba efectiva y si se debilitó una prueba original. Sigue `rapid next --json`. |
| `RAPID1310` | La aprobación requiere una terminal humana independiente. Abre PowerShell directamente y repite el paso 6 en esa ventana. |

Para más detalles consulta la [guía de integración de Pi](../../docs/integrations/pi.md).
