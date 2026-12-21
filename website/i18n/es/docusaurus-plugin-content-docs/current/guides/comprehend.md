---
title: Repasar código con Comprehend
description: Practica cómo explicar un cambio, sigue un fallo con un diagrama de secuencia y prepara una entrevista con código local.
---

# Repasar código con Comprehend

¿Puedes explicar qué pasa si dos personas piden el mismo horario? Usa `/rapid-comprehend` en tu agente para razonar sobre esa decisión, comparar tu predicción con el código y encontrar la prueba que detectaría una regresión.

## Iniciar un repaso

Actualiza los [atajos](./shortcuts.md) de tu agente con una versión que incluya `rapid-comprehend`. Por ejemplo, para Pi ejecuta `rapid shortcuts install --harness pi` en la terminal del proyecto. Si ya confías en el proyecto, escribe `/reload` en Pi. Puedes usar el atajo sin instalar el [panel de Pi](../integrations/pi.md).

Elige **una** petición en el chat del agente. Sustituye la ruta o el identificador de ejemplo por uno de tu proyecto.

| Objetivo | Petición |
| --- | --- |
| Repasar el trabajo actual o el más reciente | `/rapid-comprehend` |
| Estudiar un archivo de un repositorio existente | `/rapid-comprehend booking.py` |
| Simular una entrevista de Python junior sobre un commit | `/rapid-comprehend entrevista commit 0713357 Python junior` |
| Revisar un prototipo y su propio diario | `/rapid-comprehend exploration E001` |

En una ejecución gobernada, inicia el repaso al llegar a `await_human_approval` o después del cierre. Si queda pendiente implementar, verificar o finalizar, vuelve primero a la ejecución. El repaso no aprueba controles, ejecuta pruebas ni añade evidencias. También puedes estudiar un repositorio sin inicializar Rapid OS. El agente usa los archivos disponibles, el historial local de Git y las decisiones documentadas.

## Elegir la dinámica

**Aprendizaje guiado.** Elige una decisión numerada del mapa. Predice el comportamiento antes de ver la implementación. Prueba un contraejemplo y compara tu propuesta con las líneas citadas. Pide que se distingan los motivos documentados en la especificación, el commit o el diario de los que se han inferido. Para terminar, aplica la idea a otro problema.

**Entrevista.** Responde una pregunta por turno. Explica qué partes escribiste, revisaste o verificaste personalmente. El entrevistador reserva las correcciones, los diagramas y las respuestas mejoradas para el final. Las repreguntas conservan su numeración para distinguir un error inicial de una corrección posterior.

## Seguir un fallo con un diagrama de secuencia

Después de tu intento o durante el repaso final de la entrevista, prueba esta petición en el [laboratorio de reservas](../tutorials/pi-lab.md).

> Dibuja un diagrama de secuencia en Mermaid. Ana reserva las 10:00 y Luis pide el mismo horario con espacios exteriores. Muestra quién recibe el error, si cambia el almacenamiento y qué prueba respalda cada conclusión. Marca los pasos inferidos.

Un diagrama de secuencia (`sequenceDiagram`) sigue las llamadas y respuestas en orden temporal. Para otras preguntas puedes pedir un mapa de dependencias (`flowchart`), relaciones entre entidades (`erDiagram`), transiciones de estado (`stateDiagram-v2`) o una comparación del antes y el después. Cada diagrama debe identificar sus archivos de origen. En la terminal verás un esquema de texto con flechas.

## Guardar o reanudar

- Pide una **guía de repaso en Markdown** e indica la ruta de destino. Puede incluir código Mermaid, una explicación de un minuto, errores, ejercicios y preguntas de repaso.
- Pide una **página HTML sin conexión** para comparar la propuesta y la implementación. Por defecto se guarda en la carpeta temporal del sistema. Lleva los estilos incorporados y funciona sin scripts, CDN ni conexión a internet.
- Si el proveedor falla en Pi, mantente en la misma rama de la conversación y escribe `continúa`. Para recuperar el repaso hacen falta el hook actualizado y la petición original en el contexto. Después de `/new`, vuelve a indicar la modalidad y el objetivo.

El agente exporta archivos solo cuando se lo pides. Revisa si contienen datos del proyecto antes de compartirlos. El progreso en Pi refleja lo que comunica el asistente. Para comprobar los resultados, consulta las pruebas y evidencias de la ejecución.
