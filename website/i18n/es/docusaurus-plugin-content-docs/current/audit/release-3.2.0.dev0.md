---
title: Auditoría técnica de Rapid OS 3.2.0.dev0
description: Hallazgos y evaluación de la preparación de la revisión de desarrollo auditada para su publicación.
---

# Auditoría técnica de Rapid OS 3.2.0.dev0

## Alcance y veredicto

La revisión auditada fue `570382dd` de `main` (`docs: sync the documentation with 3.2.0.dev0`). La CLI indicó `Rapid OS 3.2.0.dev0`. La auditoría no encontró una etiqueta de publicación local correspondiente. El informe evalúa esa copia de desarrollo. No certifica ningún artefacto publicado.

La revisión ya incorporaba el paso hacia una ingeniería con gobernanza. Sin embargo, la auditoría desaconsejó presentarla como prueba fiable de que se había verificado el código entregado. Detectó diferencias entre la validez de las evidencias del registro y su correspondencia con el código actual. El equipo examinó la implementación, comparó la documentación, revisó pruebas existentes y reprodujo casos en directorios temporales. La revisión no cubrió todas las tecnologías, despliegues ni entornos de agentes. Las prioridades reflejan la gravedad técnica y no equivalen a puntuaciones CVSS.

## Hallazgos

| ID | Prioridad | Hallazgo | Validación registrada |
| --- | --- | --- | --- |
| A1 | Alta | Cualquier comando exitoso podía aportar evidencia favorable de arquitectura. | Ejecución real y registro de evidencia |
| A2 | Alta | La evidencia favorable seguía vigente tras cambios de código y comprobaciones fallidas posteriores. | Reproducción en el registro y revisión de `finish` |
| A3 | Alta | Un árbol de trabajo podía sustituir la regla de arquitectura aplicable. | Prueba existente y revisión de la resolución de reglas |
| A4 | Media | Se atribuían a la ejecución cambios previos en archivos bajo seguimiento. | Reproducción con Git |
| A5 | Media | Los casos omitidos de `unittest` podían contarse como aprobados. | Reproducción con el analizador de resultados |

### A1. El control de arquitectura carecía de identidad del verificador

El evaluador aceptaba cualquier `COMMAND_RESULT` exitoso con un artefacto para `ARCHITECTURE_CHECK`. `run_check` podía asociar ese control con un comando arbitrario. La auditoría lo reprodujo con un comando que no hacía nada. Recomendó exigir evidencia específica que identificara al verificador, la versión o huella de la regla, las fuentes analizadas y el resultado estructurado, y excluir los comandos genéricos de ese control.

### A2. La evidencia no estaba vinculada al estado exacto del código

La evidencia estaba ligada al estado de gobernanza, sin una instantánea completa del código. `finish` registraba las rutas modificadas sin repetir las comprobaciones ni comparar el árbol entregado con el verificado. Los fallos ordinarios no dejaban evidencia en el registro, por lo que un éxito anterior podía seguir contando como válido. La auditoría recomendó vincular las comprobaciones y revisiones a una huella del árbol, invalidarlas ante cambios, registrar los intentos fallidos y definir cómo un resultado posterior sustituye al anterior tras una corrección.

### A3. La política del árbol de trabajo podía prevalecer sobre la regla aplicable

El mecanismo de resolución daba preferencia al archivo `architecture.json` local del árbol de trabajo. Una regla más permisiva podía sustituir la del proyecto principal. La auditoría citó una prueba existente que mostraba este comportamiento de forma intencional. Recomendó fijar la huella de la regla en el contrato de ejecución o exigir una revisión explícita de la política.

### A4. Se podían atribuir cambios previos a la ejecución

La instantánea inicial registraba HEAD y los nombres de los archivos sin seguimiento. Omitía el contenido completo del árbol de trabajo y del índice. Una comparación posterior con HEAD incluía ediciones previas de archivos bajo seguimiento y podía excluir cambios de contenido en archivos que ya estaban sin seguimiento. La auditoría recomendó capturar y comparar un manifiesto de contenido y estado o exigir un árbol limpio cuando se requiriera atribución estricta.

### A5. Las pruebas omitidas podían inflar el recuento de éxitos

El analizador reconocía las omisiones en resúmenes con fallos, pero interpretaba `OK (skipped=N)` como un éxito de todos los casos. La auditoría recomendó analizar también los resúmenes exitosos de `unittest`, distinguir entre casos aprobados y omitidos y definir el tratamiento de los fallos esperados.

## Fortalezas registradas

La auditoría destacó la separación entre dominio, adaptadores y orquestación, la evaluación determinista sin un LLM y la distinción entre declaraciones, capacidades, evidencias y veredictos. También valoró las huellas de los artefactos, las comprobaciones de reproducción histórica, la documentación de los límites de la aprobación humana, la ejecución de comandos mediante argumentos sin intérprete de shell y las reglas de arquitectura que extendían la gobernanza más allá de las instrucciones al agente.

## Pruebas y límites registrados

La ejecución completa de `python -m unittest discover -s tests` agotó el límite de 200 segundos y quedó sin certificar. Una selección de pruebas registró 101 casos aprobados. Una prueba de prioridad del árbol de trabajo pasó y confirmó A3. Un script reprodujo A1, A2, A4 y A5. El comando `python -m rapid_os --version` informó la versión 3.2.0.dev0. Quedaron fuera las compilaciones limpias de wheel y sdist, los escáneres externos, los despliegues, la totalidad de los ejecutores de pruebas y una matriz completa de sistemas operativos.

## Prioridades para la publicación

Antes de promover la revisión a estable, la auditoría recomendó resolver A1–A3 y hacer que cada control automático identificara qué verificador aplicó qué regla a qué estado del código. Después propuso resolver A4–A5, añadir casos adversariales de extremo a extremo, integrar Windows en CI y ejecutar la suite y el empaquetado completos. Como pasos posteriores recomendó alinear documentación y versiones, reforzar la cadena de suministro del repositorio e incorporar adaptadores de evidencia estructurada para los ejecutores de pruebas.

El informe consideró útil Rapid OS como capa local de gobernanza para agentes cooperativos. Advirtió que esa revisión no debía presentarse como barrera de seguridad frente a agentes adversariales ni como garantía de que el árbol entregado coincidiera exactamente con el verificado. La secuencia propuesta fue política → verificador → estado del código → evidencia → aprobación.
