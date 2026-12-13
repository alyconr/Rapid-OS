---
description: "Explora una hipótesis con Rapid OS: construye libre y registra lo que decides y aprendes."
argument-hint: "[hipótesis o pregunta a probar] [--timebox 48h] [--testing off|adaptive|tdd]"
context-command: rapid explore status --json
allowed-commands: explore note next status arch prototype
---
# Rapid OS: exploración

{{context_step}}

Una sesión de exploración no tiene spec, tareas, gates ni aprobaciones: construyes libremente para contestar una pregunta y dejas registrado lo que decides y aprendes.

- En un prototipo (arquetipo `prototype`), trabajas en el checkout del proyecto.
- En un proyecto `mvp` o `corporate`, `rapid explore start` crea el worktree de la sesión junto al checkout (`action.workspace_path`, rama `rapid/explore-<id>`). Escribe el código solo ahí, nunca en el checkout de la persona, y sigue ejecutando `rapid` desde el checkout. Ese código no pasa a `main` tal cual: cuando la hipótesis tenga respuesta, entra con un run normal.

Sigue este bucle:

1. Mira `action.session` en la salida de `rapid explore status --json`.
   - Si es `null`, no hay sesión: formula con la persona una hipótesis que se pueda contestar (qué quiere probar y cómo sabrá que funcionó), a partir de lo que escribió al invocar este comando. Si el texto trae `--timebox <duración>`, pásalo tal cual. Respeta `--testing tdd` o `--testing off` explícitos. Si falta la opción o se pide `adaptive`, explica la hipótesis en una línea y propone `tdd` para reglas, cálculos o algoritmos y `off` para exploración visual. Si hay ambos, aplica TDD a la lógica. Espera a que la persona confirme o cambie la propuesta antes de ejecutar `rapid explore start "<hipótesis>" [--timebox <duración>] --testing <tdd|off>`.
   - Si existe, sigue con esa sesión y su hipótesis. Si la persona pide otra cosa, pregúntale si cierra la sesión actual antes de abrir otra (solo puede haber una).
2. Itera en pasos pequeños: haz que algo funcione de punta a punta antes de pulirlo. Sigue las reglas de `.rapid-os/standards/coding-rules.md` y el piso de seguridad, que nunca se relaja (ningún secreto en el repositorio, ninguna clave de API en el cliente, solo datos ficticios, nada de producción). Conserva `action.session.testing`. Con `tdd`, deriva un ejemplo de la hipótesis, comprueba que falla por la razón esperada, implementa lo mínimo, vuelve a ejecutarlo y refactoriza en verde. Con `off`, las pruebas son opcionales. En escritorio abre una ventana y conecta un caso de uso. Mantén las credenciales fuera del binario. En el worktree de un `mvp` o `corporate` puedes hacer commits en la rama de la sesión.
3. Después de cada decisión, hallazgo o descarte, ejecuta `rapid note <tipo> "<una frase>"`:
   - `decision`: qué elegiste y por qué, en una frase.
   - `learning`: algo que descubriste y que cambia lo que sigue.
   - `dead-end`: lo que probaste y no funcionó, y por qué, para no repetirlo.
   - `debt`: lo que simplificaste a propósito (sin validación, sin tests, un valor fijo).
   - `question`: lo que queda abierto y necesita a la persona o más datos.
   No edites `JOURNAL.md` ni nada de `.rapid-os/`: el diario se escribe solo con `rapid note`.
4. Ejecuta `rapid next --json` de vez en cuando. Si trae `action.unnoted_files`, registra la nota que falta. Si trae `action.architecture`, corrige la violación de capas o anótala como `decision` o `debt`. Si trae `action.client_secrets`, mueve esa clave al backend antes de seguir.
   Explica `action.testing_warnings` y registra deuda si se omite una prueba. Los cambios en archivos no demuestran ejecución ni el orden rojo → verde.
5. Si `action.expired` es `true`, el timebox venció: no cortes el trabajo por tu cuenta. Dile a la persona qué falta para contestar la hipótesis y ofrécele las salidas: resumir con `rapid prototype summary` (escribe `DEMO.md`), cerrar o ampliar con `rapid explore extend <duración>`.
6. Cuando la hipótesis tenga respuesta, o la persona quiera parar, propón el resultado (`validated`, `refuted` u `open`) y una conclusión de una o dos frases. Con su visto bueno, ejecuta `rapid explore end --outcome <resultado> --conclusion "<conclusión>"`. Luego ejecuta `rapid prototype summary` y presenta a la persona el `DEMO.md`: puedes pulir su redacción para una demo o un pitch, pero no cambies los hechos (hipótesis, resultado, notas y commits).

No ejecutes `rapid start` durante la sesión: se niega mientras está activa (`RAPID1460`), y en un prototipo siempre (`RAPID1461`).

- **Prototipo:** si debe seguir como producto, la persona lo gradúa a `mvp` en su terminal con `rapid prototype graduate`. Díselo y explícale qué cambia, pero no lo ejecutes tú (el hook lo niega).
- **`mvp` o `corporate`:** al cerrar la sesión, el worktree y su rama quedan como referencia. El código entra al producto con un run normal que parte de la exploración: `/rapid-feature` con `rapid start feature --from-exploration <id>`, que trae a la spec la hipótesis, la conclusión y las notas, y pasa por los gates. En `corporate`, antes la persona sella el diario en su terminal con `rapid note seal`; no lo ejecutes tú. Cuando ya no haga falta, la persona retira el worktree con `rapid explore clean <id>`.
