---
title: Verificar un cambio con Pi
description: Prueba una funcionalidad de reservas o una corrección de precios en un proyecto temporal y compara el panel con la CLI.
---

# Verificar un cambio con Pi

Usa dos terminales. En Pi pides el cambio. En PowerShell reproduces el problema, inspeccionas el diff y decides si lo apruebas. Elige reservas para añadir una funcionalidad o precios para corregir un fallo.

## Preparar un proyecto desechable

Usa una copia del repositorio que incluya `examples/pi-lab` y el [panel de Pi](../integrations/pi.md). Estos comandos presuponen Windows PowerShell, Git, Pi (versión de referencia 1.10.0) y un entorno virtual de Python con esa copia instalada. Ejecútalos desde el repositorio de Rapid OS con el entorno activo.

```powershell
$repo = (Get-Location).Path
Get-Command rapid -All
rapid status --help | Select-String -SimpleMatch '--full'
rapid extras list --harness pi --json
```

El asistente del laboratorio exige la instalación completa de Ponytail, el servidor MCP de CodeGraph registrado para Pi y la versión fijada de su CLI en el PATH. Fuera del laboratorio, estos [extras](../guides/extras.md) son opcionales. Si falta alguno, revisa las instrucciones de instalación. Si aparecen varias copias de Rapid, pon primero el entorno virtual en el PATH de ambas terminales.

Elige una **carpeta nueva fuera de cualquier repositorio**. Para practicar con precios, sustituye `reservas` por `precios` y usa otra carpeta.

```powershell
$lab = Join-Path $HOME 'rapid-pi-reservas'
python -B "$repo\examples\pi-lab\preparar.py" --caso reservas --carpeta "$lab" --idioma es
```

Espera a que termine la preparación sin errores. El script inicializa Git, ejecuta las pruebas originales e instala en el proyecto los atajos, los hooks y el panel. Conserva esta terminal para las comprobaciones independientes.

```powershell
Set-Location -LiteralPath $lab
python -B "$repo\examples\pi-lab\comprobar.py" antes
rapid next --json
```

El sistema de reservas acepta dos reservas a las 10:00. El de precios cobra −900 al aplicar un descuento del 10 % sobre 100. En ambos casos las pruebas originales pueden pasar aunque el defecto siga presente.

## Pedir el cambio en Pi

Abre el proyecto nuevo en la segunda terminal e inicia `pi`. Revisa el proyecto antes de usar `/trust`. Después ejecuta `/reload` y `/rapid`. Al empezar, el panel debe indicar que no hay ejecución activa y la CLI debe mostrar `author_spec`. Envía la petición correspondiente al proyecto elegido.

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

```powershell
$panel = rapid status --json --full | ConvertFrom-Json
$panel.last_run | Select-Object mode, status, last_verdict
$panel.next_action.kind
$panel.evidence.Count
```

Lee `last_verdict` aunque `status` sea `finished`. Otra historia puede poner `author_spec` en `next_action.kind` mientras el último veredicto sigue siendo `unverified`. Compara `/rapid usage` con `/session` para la sesión completa. El total de la ejecución solo abarca la parte que observó el panel.

**Exploración opcional.** Después de guardar el cambio de reservas en un commit, usa `/new` y pide a `/rapid-explore` un prototipo de lista de espera. Consulta `rapid note list --session E001 --json` con el identificador real de la exploración. La vista Evidencias muestra su diario. Detectar un archivo de pruebas no demuestra que las pruebas hayan pasado. La persona elige el resultado y decide por separado si conserva el worktree del prototipo.
