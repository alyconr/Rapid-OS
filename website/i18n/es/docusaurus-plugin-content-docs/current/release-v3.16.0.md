# Notas de Rapid OS v3.16.0

22 de diciembre de 2026 · Python 3.10+

## Comprueba el diseño antes de cerrar una tarea

En proyectos Python/FastAPI, ejecuta `rapid arch rules` para consultar las comprobaciones disponibles. Por ejemplo, puedes impedir que la capa de aplicación importe bibliotecas de base de datos o exigir que un caso de uso reciba una dependencia por el constructor y le delegue una llamada.

- Configura una política revisada con `rapid setup set design-rules rules.json` o añade reglas a la especificación de una funcionalidad. La activación es opcional.
- Consulta las infracciones y la cobertura por carpeta con `rapid arch check --json`. Una tarea con infracciones queda abierta incluso con `--no-check`. La verificación final vuelve a revisar el código.
- Para comprobar el comportamiento, indica un caso exacto de pytest. Rapid verifica que pase y observa las interacciones declaradas. Revisa por separado las aserciones y las ramas sin probar.

## Verifica un cambio en CI

Ejecuta `rapid arch ci --base-dir ../base` con una copia separada de confianza. Las reglas del proyecto se leen desde esa base. Eliminar una clase protegida, debilitar una prueba obligatoria existente o editar una configuración protegida bloquea la verificación. Rapid revisa automáticamente los archivos nuevos dentro del ámbito configurado.

Instala el workflow opcional con `rapid setup ci --design`. En cada repositorio que lo use, configura `RAPID_OS_COMMIT` con el SHA completo del commit revisado para esta versión. Protege el workflow y exige la comprobación antes de fusionar. Ejecuta las pruebas del proyecto en entornos aislados sin secretos.

## Actualización

Instala `v3.16.0`, comprueba `rapid --version` y actualiza los atajos con `rapid shortcuts install`. El laboratorio de Pi ya muestra comandos específicos para Bash, Zsh y PowerShell.

El núcleo de gobernanza sigue usando solo la biblioteca estándar de Python. Las reglas de comportamiento requieren pytest en el entorno de pruebas. Algunas integraciones opcionales necesitan Node.js, `npx` y acceso a la red.

[Reglas de diseño y CI](./concepts/architecture.md) · [Guía de actualización](./installation/upgrade.md)
