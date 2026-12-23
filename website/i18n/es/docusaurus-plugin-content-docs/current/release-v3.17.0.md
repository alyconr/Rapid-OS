# Rapid OS v3.17.0

**Versión**: `3.17.0`

23 de diciembre de 2026 · Python 3.10+

## Reglas de diseño adaptadas al proyecto

- Define reglas `custom` para prohibir importaciones, llamadas o métodos y exigir operaciones en clases seleccionadas.
- Verifica reglas `layer` y `custom` en Python, TypeScript, JavaScript y Java. Los analizadores inspeccionan la sintaxis del código seleccionado.
- En FastAPI, comprueba Adapter y Decorator mediante la estructura del código y las llamadas observadas en pytest.
- Ejecuta `rapid arch suggest --out rules.json` para previsualizar la cobertura. Revisa el archivo y activa las reglas en tu terminal con `rapid setup set design-rules rules.json`.

El núcleo de gobernanza sigue usando la biblioteca estándar de Python. Para TypeScript y JavaScript necesitas Node.js y un compilador de TypeScript de confianza. Para Java necesitas JDK 17 o posterior. Instalar herramientas opcionales con npm o npx puede requerir acceso a la red.

Consulta [los requisitos y los límites del análisis](./concepts/architecture.md) y la [guía de actualización](./installation/upgrade.md). Los proyectos conservan sus reglas. La actualización por sí sola no activa reglas nuevas.
