---
title: "Comprehend: entender y explicar el código"
sidebar_label: Comprehend (/rapid-comprehend)
description: Instala /rapid-comprehend en tu agente, elige qué repasar, practica una entrevista, dibuja diagramas y guarda materiales de estudio sin conexión.
---

# Comprehend: entender y explicar el código

`/rapid-comprehend` es el duodécimo atajo de Rapid OS. Te ayuda a entender código que no escribiste hasta que puedas explicarlo en el trabajo o en una entrevista. Te pregunta cómo construirías cada parte, compara tu diseño con el código real y dibuja diagramas. Funciona sobre una ejecución de Rapid OS, un commit, un archivo, una exploración o un repositorio entero, también uno que no usa Rapid OS.

Solo lee. Nunca aprueba un control, ejecuta pruebas, añade evidencias ni te pone nota. Escribe un archivo solo cuando se lo pides.

## Instalación

Comprehend llegó en Rapid OS 3.15.0. Compruébalo con `rapid --version`. El atajo se instala con los demás atajos, así que actualízalos después de actualizar Rapid OS.

```bash
rapid shortcuts install                                          # los agentes de este proyecto
rapid shortcuts install --harness pi --only rapid-comprehend     # solo este atajo, para un agente
rapid shortcuts install --global --harness claude                # para tu usuario, en cualquier repositorio
rapid shortcuts list                                             # qué está instalado y dónde
```

`--global` no está disponible para VS Code. Para estudiar un repositorio que no usa Rapid OS, instala los atajos con `--global` y abre tu agente en ese repositorio. Después recarga el agente para que vea el atajo nuevo.

| Agente | Cómo se invoca | Después de instalar |
| :--- | :--- | :--- |
| Claude Code | `/rapid-comprehend` | |
| Codex CLI y extensión del IDE | `$rapid-comprehend`, o elígelo en `/skills` | En Codex CLI, `/` no lista las skills. |
| Cursor | `/rapid-comprehend` en el chat del Agent | Cursor 2.4 o posterior. |
| VS Code (Copilot) | `/rapid-comprehend` en el chat | Solo instalación en el proyecto. |
| Antigravity | `/rapid-comprehend` | |
| OpenCode | `/rapid-comprehend` | |
| Pi | `/rapid-comprehend` | Confía en el proyecto con `/trust` y ejecuta `/reload`. Consulta [Pi](../integrations/pi.md). |

Las carpetas que lee cada agente están en la [guía de atajos](./shortcuts.md#2-harnesses-qué-carpeta-se-genera-y-cómo-se-invoca).

## Iniciar un repaso

¿Puedes explicar qué pasa si dos personas piden el mismo horario? Usa `/rapid-comprehend` para razonar sobre esa decisión, comparar tu predicción con el código y encontrar la prueba que detectaría una regresión.

Elige **una** petición en el chat del agente. Sustituye la ruta o el identificador de ejemplo por uno de tu proyecto.

| Objetivo | Petición |
| --- | --- |
| Repasar el trabajo actual o el más reciente | `/rapid-comprehend` |
| Estudiar un archivo de un repositorio existente | `/rapid-comprehend booking.py` |
| Estudiar una carpeta | `/rapid-comprehend src/billing` |
| Simular una entrevista de Python junior sobre un commit | `/rapid-comprehend entrevista commit 0713357 Python junior` |
| Revisar un prototipo y su propio diario | `/rapid-comprehend exploration E001` |

En una ejecución gobernada, inicia el repaso al llegar a `await_human_approval` o después del cierre. Si queda pendiente implementar, verificar o finalizar, el agente te pide volver primero a la ejecución. También puedes estudiar un repositorio sin inicializar Rapid OS. El agente usa los archivos disponibles, el historial local de Git y las decisiones documentadas.

## Qué puedes pedir

| Parte de la petición | Valores aceptados | Qué ocurre |
| :--- | :--- | :--- |
| Objetivo | Nada, una ruta, `commit <id>`, el id de una ejecución, `exploration <id>` o el repositorio entero | Sin objetivo, el agente usa la ejecución activa o la última. Si lo último fue una exploración y no hay ejecución activa, usa el diario y el prototipo de esa exploración. Un objetivo explícito siempre manda. |
| Modalidad | Nada, o `entrevista` (también vale `interview`) | Sin modalidad tienes aprendizaje guiado. En la entrevista hay una pregunta por turno y todas las correcciones al final. |
| Nivel e idioma | Texto libre, por ejemplo `Python junior` | Adapta el vocabulario y la dificultad de las preguntas. |
| Diagrama | Pídelo con tus palabras | Arquitectura (`flowchart`), secuencia (`sequenceDiagram`), entidades (`erDiagram`), estados (`stateDiagram-v2`) o antes y después. En la terminal verás un esquema de texto. |
| Archivos | "una página HTML", "una guía de repaso en Markdown", con una ruta | Solo si los pides, nunca en `.rapid-os/`. La página HTML va por defecto a la carpeta temporal del sistema. |

## Elegir la dinámica

**Aprendizaje guiado.** Elige una decisión numerada del mapa. Predice el comportamiento antes de ver la implementación. Prueba un contraejemplo y compara tu propuesta con las líneas citadas. Pide que se distingan los motivos documentados en la especificación, el commit o el diario de los que se han inferido. Para terminar, aplica la idea a otro problema.

**Entrevista.** Responde una pregunta por turno. Explica qué partes escribiste, revisaste o verificaste personalmente. El entrevistador reserva las correcciones, los diagramas y las respuestas mejoradas para el final. Las repreguntas conservan su numeración para distinguir un error inicial de una corrección posterior.

Las dos terminan igual: explicas el cambio en 60 segundos y el agente te da una versión oral de 110 a 140 palabras. Marca cada concepto como resuelto por tu cuenta, con ayuda, autocorregido, por practicar o sin comprobar.

## Seguir un fallo con un diagrama de secuencia

Después de tu intento o durante el repaso final de la entrevista, prueba esta petición en el [laboratorio de reservas](../tutorials/pi-lab.md).

> Dibuja un diagrama de secuencia en Mermaid. Ana reserva las 10:00 y Luis pide el mismo horario con espacios exteriores. Muestra quién recibe el error, si cambia el almacenamiento y qué prueba respalda cada conclusión. Marca los pasos inferidos.

Un diagrama de secuencia (`sequenceDiagram`) sigue las llamadas y respuestas en orden temporal. Para otras preguntas puedes pedir un mapa de dependencias (`flowchart`), relaciones entre entidades (`erDiagram`), transiciones de estado (`stateDiagram-v2`) o una comparación del antes y el después. Cada diagrama debe identificar sus archivos de origen. En la terminal verás un esquema de texto con flechas.

## Guardar o reanudar

- Pide una **guía de repaso en Markdown** e indica la ruta de destino. Puede incluir código Mermaid, una explicación de un minuto, errores, ejercicios y preguntas de repaso.
- Pide una **página HTML sin conexión** para comparar la propuesta y la implementación. Por defecto se guarda en la carpeta temporal del sistema. Lleva los estilos incorporados y funciona sin scripts, CDN ni conexión a internet.
- Si el proveedor falla en Pi, mantente en la misma rama de la conversación y escribe `continúa`. Para recuperar el repaso hacen falta el hook actualizado y la petición original en el contexto. Después de `/new`, vuelve a indicar la modalidad y el objetivo.

El agente exporta archivos solo cuando se lo pides. Revisa si contienen datos del proyecto antes de compartirlos.

## Repositorios sin Rapid OS

Instala el atajo para tu usuario con `rapid shortcuts install --global --harness <id>` y abre tu agente en el repositorio. El agente empieza con un mapa de puntos de entrada y dependencias, y tú eliges una zona. Busca los motivos en el historial de Git, los ADR, los comentarios, el changelog y las pruebas. Un clon superficial tiene poco historial, así que más motivos quedan marcados como inferidos. Nunca descarga historial, instala dependencias ni ejecuta el código, las pruebas o los scripts del repositorio.

## En el panel de Pi

Con el [panel de Pi](../integrations/pi.md#repasar-con-comprehend) instalado, **Acciones** prepara `/rapid-comprehend` o `/rapid-comprehend entrevista` cuando se puede repasar, por ejemplo antes de aprobar o al cerrar una exploración. Revisa el borrador antes de enviarlo. `Comprehend · 2/4` en el resumen significa que el asistente comunicó dos bloques terminados. Ese progreso refleja lo que comunica el asistente: para comprobar los resultados, consulta las pruebas y evidencias de la ejecución.

## Problemas frecuentes

| Qué ves | Qué hacer |
| :--- | :--- |
| No aparece `/rapid-comprehend` | Vuelve a ejecutar `rapid shortcuts install` con Rapid OS 3.15.0 o posterior en el PATH y recarga el agente. En Pi, comprueba que confías en el proyecto. |
| En Codex CLI no pasa nada al escribir `/` | Escribe `$rapid-comprehend`. |
| El agente dice que la ejecución tiene trabajo pendiente | Falta una verificación, una implementación o `rapid finish`. Sigue la ejecución con `/rapid-next` y repasa al llegar a la aprobación o después del cierre. |
| El agente repasa otro cambio | Indica el objetivo: una ruta, `commit <id>` o `exploration <id>`. |
| `RAPID1321` | El mismo atajo está instalado para tu usuario y en el proyecto. Conserva una copia. Las dos funcionan. |
| Una entrevista perdió el hilo tras cambiar de modelo | En Pi, escribe `continúa` en la misma rama. Después de `/new`, vuelve a indicar la modalidad y el objetivo. |
