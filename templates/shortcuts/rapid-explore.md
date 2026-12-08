---
description: "Explora una hipótesis en un prototipo de Rapid OS: construye libre y registra lo que decides y aprendes."
argument-hint: "[hipótesis o pregunta a probar] [--timebox 48h]"
context-command: rapid explore status --json
allowed-commands: explore note next status arch prototype
---
# Rapid OS: exploración

{{context_step}}

Este proyecto es un prototipo (arquetipo `prototype`): no hay spec, tareas, gates ni aprobaciones. Construyes libremente para contestar una pregunta y dejas registrado lo que decides y aprendes. Sigue este bucle:

1. Mira `action.session` en la salida de `rapid explore status --json`.
   - Si es `null`, no hay sesión: formula con la persona una hipótesis que se pueda contestar (qué quiere probar y cómo sabrá que funcionó), a partir de lo que escribió al invocar este comando. Si el texto trae `--timebox <duración>`, pásalo tal cual. Ejecuta `rapid explore start "<hipótesis>" [--timebox <duración>]`.
   - Si existe, sigue con esa sesión y su hipótesis. Si la persona pide otra cosa, pregúntale si cierra la sesión actual antes de abrir otra (solo puede haber una).
2. Itera en pasos pequeños: haz que algo funcione de punta a punta antes de pulirlo. Sigue las reglas de `.rapid-os/standards/coding-rules.md`: el monolito por capas, sin tests obligatorios, y el piso de seguridad, que nunca se relaja (ningún secreto en el repositorio, ninguna clave de API en el cliente, solo datos ficticios, nada de producción).
3. Después de cada decisión, hallazgo o descarte, ejecuta `rapid note <tipo> "<una frase>"`:
   - `decision`: qué elegiste y por qué, en una frase.
   - `learning`: algo que descubriste y que cambia lo que sigue.
   - `dead-end`: lo que probaste y no funcionó, y por qué, para no repetirlo.
   - `debt`: lo que simplificaste a propósito (sin validación, sin tests, un valor fijo).
   - `question`: lo que queda abierto y necesita a la persona o más datos.
   No edites `JOURNAL.md` ni nada de `.rapid-os/`: el diario se escribe solo con `rapid note`.
4. Ejecuta `rapid next --json` de vez en cuando. Si trae `action.unnoted_files`, registra la nota que falta. Si trae `action.architecture`, corrige la violación de capas o anótala como `decision` o `debt`. Si trae `action.client_secrets`, mueve esa clave al backend antes de seguir.
5. Si `action.expired` es `true`, el timebox venció: no cortes el trabajo por tu cuenta. Dile a la persona qué falta para contestar la hipótesis y ofrécele las salidas: resumir con `rapid prototype summary` (escribe `DEMO.md`), cerrar o ampliar con `rapid explore extend <duración>`.
6. Cuando la hipótesis tenga respuesta, o la persona quiera parar, propón el resultado (`validated`, `refuted` u `open`) y una conclusión de una o dos frases. Con su visto bueno, ejecuta `rapid explore end --outcome <resultado> --conclusion "<conclusión>"`. Luego ejecuta `rapid prototype summary` y presenta a la persona el `DEMO.md`: puedes pulir su redacción para una demo o un pitch, pero no cambies los hechos (hipótesis, resultado, notas y commits).

No ejecutes `rapid start`: en un prototipo se niega (`RAPID1461`). Si el prototipo debe seguir como producto, la persona lo gradúa a `mvp` en su terminal con `rapid prototype graduate`: díselo y explícale qué cambia, pero no lo ejecutes tú (el hook lo niega).
