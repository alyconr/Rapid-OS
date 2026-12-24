# Rapid OS v3.18.0

**Versión**: `3.18.0`

23 de diciembre de 2026 · Python 3.10+

## Reglas de diseño por nivel

- `rapid arch suggest --level basic|standard|strict` propone reglas de diseño según el nivel de exigencia. `basic` mantiene el dominio libre de bibliotecas de framework y de persistencia. `standard`, el nivel por defecto, comprueba también las importaciones de la capa de aplicación. `strict` limita además a un método público cada clase de aplicación que no sea un puerto.
- Cambiar de nivel reemplaza solo las reglas generadas. `/rapid-init` ofrece los niveles antes de `rapid setup finish`, y sigues activando las reglas en tu terminal con `rapid setup set design-rules rules.json`.

## Más patrones en FastAPI

- `unit-of-work` exige commit y rollback a través de la unidad de trabajo inyectada, rechaza importaciones de persistencia y necesita un caso de pytest que haga commit con un sustituto.
- `cqrs` comprueba el lado de consulta: un puerto de lectura sin operaciones de escritura, ninguna llamada de escritura y un resultado devuelto, ejercitado con un sustituto.
- `value-object` exige una dataclass congelada o un modelo pydantic congelado con campos inmutables, una validación que lance un error y ningún método que modifique la instancia. Con `scope`, una regla cubre una carpeta entera.

## Correcciones

- La comprobación de capa `single-responsibility` ya no marca los puertos, así que un puerto con varias operaciones puede vivir en una capa de aplicación con `strict`. Son puertos las clases de Python que heredan directamente de `Protocol`, las ABC de Python cuyos métodos públicos son todos abstractos, las interfaces de Java y las clases abstractas de Java o TypeScript cuyos métodos públicos son todos abstractos.

## Documentación

- La guía de diseño en CI cubre todos los backends que admiten reglas de diseño y los analizadores que necesitan. El catálogo de diagnósticos explica los hallazgos de diseño de `RAPID1420`, y la referencia del CLI documenta `rapid setup set design-rules`.

El núcleo de gobernanza sigue usando la biblioteca estándar de Python. Para TypeScript y JavaScript necesitas Node.js y un compilador de TypeScript de confianza. Para Java necesitas JDK 17 o posterior. Instalar herramientas opcionales con npm o npx puede requerir acceso a la red.

Consulta la [guía de reglas de diseño](./concepts/architecture.md) y la [guía de actualización](./installation/upgrade.md#22-de-317-a-318). Los proyectos conservan sus reglas. Las reglas y los niveles nuevos son opcionales.
