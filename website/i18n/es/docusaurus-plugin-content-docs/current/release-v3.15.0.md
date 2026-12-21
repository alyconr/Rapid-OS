# Notas de la versión v3.15.0 de Rapid OS

**Versión** `3.15.0`

**Preparada el 21 de diciembre de 2026** · Python 3.10 o posterior

Ya puedes seguir una ejecución en Pi, revisar las evidencias del veredicto y practicar cómo explicar un cambio antes de aprobarlo.

## Seguir una ejecución en Pi

Ejecuta `rapid pi ui install` en la raíz del proyecto. Tras revisar el proyecto y confiar en él, usa `/reload` en Pi y abre `/rapid`. Las ocho vistas muestran resumen, tareas, controles, consumo, calidad, evidencias, acciones y ajustes. La versión de referencia es Pi 1.10.0 y se comprueba la compatibilidad con Pi 1.4.0 en Windows y Linux.

- Compara el consumo total de la sesión con el observado durante una ejecución o exploración. El panel indica si la medición es parcial o faltan precios.
- Abre Evidencias para consultar las verificaciones o el diario de una exploración. Al cerrar una exploración se conservan la conclusión y los datos del espacio de trabajo.
- Consulta el mismo estado del proyecto con `rapid status --json --full`. Otra historia abierta ya no oculta el veredicto anterior. La aprobación humana se realiza en tu propia terminal.

## Explicar un cambio con Comprehend

El duodécimo atajo, `/rapid-comprehend`, funciona en los siete agentes compatibles. Elige un commit, archivo, ejecución o exploración. Prueba `/rapid-comprehend entrevista` para responder preguntas antes de recibir comentarios. Puedes pedir un diagrama de secuencia, una página HTML sin conexión o una guía de estudio en Markdown. El repaso no cuenta como prueba ni aprobación.

## Conservar las reglas del equipo y los archivos del proyecto

- La configuración comprueba las habilidades de Ponytail y los registros MCP de CodeGraph por agente. Si faltan herramientas locales, se conservan las reglas compartidas. Los worktrees enlazados usan el índice de la copia principal.
- `rapid extras remove codegraph --harness pi` elimina el registro local. Conservar la CLI instalada ya no activa las reglas automáticas. Para desactivar CodeGraph en todo el proyecto, usa `rapid extras use codegraph --off`.
- `rapid init` respeta tu respuesta antes de editar un `.gitignore` existente. Rapid conserva el `JOURNAL.md` propio del proyecto y detecta cambios posteriores a la aprobación. Añadir una nota generada no exige volver a aprobar.

## Actualizar

Instala `v3.15.0` y comprueba `rapid --version`. Actualiza los atajos con `rapid shortcuts install`. Añade `--global` para una instalación de usuario. Si utilizas los controles de Pi, ejecuta `rapid shortcuts install --harness pi --hooks`. El panel se instala o actualiza por separado.

El núcleo de gobernanza sigue usando solo la biblioteca estándar de Python. Las integraciones opcionales pueden requerir Node.js, `npx` y acceso a internet.

[Actualización](./installation/upgrade.md) · [Laboratorio de Pi](./tutorials/pi-lab.md) · [Comprehend](./guides/comprehend.md) · [Extras](./guides/extras.md)
