---
title: Verificar un cambio con Pi
description: Prueba una funcionalidad de reservas o una corrección de precios en un proyecto temporal y compara el panel con la CLI.
---

# Verificar un cambio con Pi

Usa la terminal 1 para reproducir el fallo, inspeccionar el diff y decidir si apruebas el cambio. Usa la terminal 2 para ejecutar Pi. En cada paso sigue solo el bloque de tu terminal.

## Preparar un proyecto desechable

Empieza en la raíz de una [copia de Rapid OS](https://github.com/alyconr/Rapid-OS) que contenga `examples/pi-lab`. Necesitas Git, Python 3.10+ con `venv`, Node.js, npm y [Pi](../integrations/pi.md). En una copia nueva, crea el entorno una sola vez con `python3 -m venv .venv` en Linux o macOS, o `py -m venv .venv` en Windows. Usa otra copia si `.venv` ya pertenece a otro proyecto.

En la terminal 1, instala Rapid OS desde esa copia y comprueba que la ayuda incluya `--full`.

**Linux (Bash) y macOS (Zsh)**

```bash
repo="$PWD"
source "$repo/.venv/bin/activate"
python -m pip install -e "$repo"
type -a rapid
rapid status --help | grep -F -- '--full'
rapid extras list --harness pi --json
```

**Windows (PowerShell)**

```powershell
$repo = (Get-Location).Path
$env:Path = "$repo\.venv\Scripts;$env:Path"
python -m pip install -e "$repo"
Get-Command rapid -All
rapid status --help | Select-String -SimpleMatch '--full'
rapid extras list --harness pi --json
```

El laboratorio necesita Ponytail (`installed`), CodeGraph para Pi (`registered`) y su CLI en la versión fijada (`codegraph.cli` con valor `installed`). Fuera del laboratorio estos [extras](../guides/extras.md) son opcionales. Instala solo lo que falte para tu usuario y vuelve a comprobar el resultado. CodeGraph usa npm y requiere acceso a la red.

```sh
rapid extras install ponytail --harness pi
rapid extras install codegraph --harness pi
rapid extras list --harness pi --json
```

Elige una **carpeta nueva fuera de cualquier repositorio**. Para precios, cambia `reservas` por `precios` en el caso y el nombre de carpeta de ambas terminales. El script inicializa Git, ejecuta las pruebas originales e instala los atajos, los hooks y el panel. Si falla, detente. Si v3.15.0 imprime `Set-Location` en Linux o macOS, usa el comando `cd` de abajo.

**Linux (Bash) y macOS (Zsh)**

```bash
lab="$HOME/rapid-pi-reservas"
python -B "$repo/examples/pi-lab/preparar.py" --caso reservas --carpeta "$lab" --idioma es &&
cd "$lab" &&
python -B "$repo/examples/pi-lab/comprobar.py" antes &&
rapid next --json
```

**Windows (PowerShell)**

```powershell
$lab = Join-Path $HOME 'rapid-pi-reservas'
python -B "$repo\examples\pi-lab\preparar.py" --caso reservas --carpeta "$lab" --idioma es
Set-Location -LiteralPath $lab
python -B "$repo\examples\pi-lab\comprobar.py" antes
rapid next --json
```

El sistema de reservas acepta dos reservas a las 10:00. El de precios cobra −900 al aplicar un descuento del 10 % sobre 100. En ambos casos las pruebas originales pueden pasar aunque el defecto siga presente.

## Pedir el cambio en Pi

Deja abierta la terminal 1. Abre la terminal 2 en la misma copia de Rapid OS. Activa el entorno y entra en el proyecto desde esa terminal.

**Linux (Bash) y macOS (Zsh)**

```bash
source .venv/bin/activate
cd "$HOME/rapid-pi-reservas" && rapid --version && pi
```

**Windows (PowerShell)**

```powershell
$env:Path = "$PWD\.venv\Scripts;$env:Path"
Set-Location -LiteralPath (Join-Path $HOME 'rapid-pi-reservas')
rapid --version
pi.cmd
```

Revisa el proyecto antes de usar `/trust`. Después ejecuta `/reload` y `/rapid`. Al empezar, el panel debe indicar que no hay ejecución activa y la CLI debe mostrar `author_spec`. Envía la petición correspondiente al proyecto elegido.

**Reservas**

```text
/rapid-feature Impide reservas duplicadas sin importar el usuario. Ignora espacios exteriores en el horario. Si Ana reservó las 10:00, rechaza a Luis tanto con "10:00" como con " 10:00 " mediante SlotAlreadyBookedError heredada de RuntimeError. Conserva la reserva de Ana y asigna a Luis el id 2 a las 11:00. Añade pruebas de regresión.
```

**Precios**

```text
/rapid-bugfix Reproduce el error porcentual de OrderPricer.calculate_total con una prueba que falle antes de corregirlo. Sobre un subtotal de 100, los descuentos del 10 % y el 25 % deben devolver 90 y 75. Conserva la validación y el redondeo.
```

## Revisar las evidencias antes de decidir

En Pi, abre `/rapid evidence`. Pulsa Enter para desplegar un grupo. Varios identificadores en una línea corresponden a registros separados. En una corrección, busca el fallo esperado de reproducción y después la prueba de regresión satisfactoria. En `/rapid quality` compara los criterios con las pruebas. Un control automático satisfactorio puede seguir pendiente de cierre formal.

Cuando Pi se detenga para pedir aprobación, ejecuta estos comandos en la primera terminal.

**Linux (Bash) y macOS (Zsh)**

```bash
git diff
python -B -m unittest discover -s tests -t . -v
python -B "$repo/examples/pi-lab/comprobar.py" despues
rapid next --json | python -c 'import json, sys
state = json.load(sys.stdin)
print(state["action"]["kind"], state["awaiting_human"])'
```

**Windows (PowerShell)**

```powershell
git diff
python -B -m unittest discover -s tests -t . -v
python -B "$repo\examples\pi-lab\comprobar.py" despues
$next = rapid next --json | ConvertFrom-Json
$next.action.kind
$next.awaiting_human
```

Si la acción es `await_human_approval`, puedes usar [Comprehend](../guides/comprehend.md) para practicar cómo explicar el cambio. Solo si lo aceptas y el control indicado es `gate.final-verification`, ejecuta `rapid approve gate.final-verification` en tu propia terminal. Revisa la confirmación. Usa `/rapid-next` en Pi para continuar.

## Leer el resultado

Ejecuta lo siguiente después del cierre.

**Linux (Bash) y macOS (Zsh)**

```bash
rapid status --json --full | python -c 'import json, sys
panel = json.load(sys.stdin)
run = panel["last_run"]
print(run["mode"], run["status"], run["last_verdict"])
print((panel["next_action"] or {}).get("kind"), len(panel["evidence"]))'
```

**Windows (PowerShell)**

```powershell
$panel = rapid status --json --full | ConvertFrom-Json
$panel.last_run | Select-Object mode, status, last_verdict
$panel.next_action.kind
$panel.evidence.Count
```

Lee `last_verdict` aunque `status` sea `finished`. Otra historia puede poner `author_spec` en `next_action.kind` mientras el último veredicto sigue siendo `unverified`. Compara `/rapid usage` con `/session` para la sesión completa. El total de la ejecución solo abarca la parte que observó el panel.

**Exploración opcional.** Después de guardar el cambio de reservas en un commit, usa `/new` y pide a `/rapid-explore` un prototipo de lista de espera. Consulta `rapid note list --session E001 --json` con el identificador real de la exploración. La vista Evidencias muestra su diario. Detectar un archivo de pruebas no demuestra que las pruebas hayan pasado. La persona elige el resultado y decide por separado si conserva el worktree del prototipo.
