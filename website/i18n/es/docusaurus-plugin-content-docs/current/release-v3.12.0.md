# Notas de la release Rapid OS v3.12.0

**Versión de release**: `3.12.0`
**Fecha de release:** 10 de diciembre de 2026

**Python:** 3.10 o posterior

Rapid OS muestra los mensajes de la CLI en inglés por defecto. Se puede seleccionar español para los mensajes, los shortcuts y las guías de despliegue con rapid config language es, RAPID_LANG=es o la configuración del proyecto. Los archivos nuevos que genera para el proyecto se escriben en inglés, mientras que las preguntas del onboarding siguen el idioma seleccionado. El texto nuevo bajo .rapid-os queda en inglés y los registros existentes siguen siendo legibles. Las claves JSON, los códigos de error, los comandos y los nombres de archivo mantienen su estabilidad.

El núcleo de gobernanza usa únicamente la biblioteca estándar de Python. Las integraciones opcionales pueden usar Node.js y `npx`, y pueden requerir acceso a la red según la funcionalidad seleccionada.

## Actualización desde 3.11.x

- Ejecuta rapid config language es para conservar la experiencia anterior de la CLI en español. La variable de entorno y la configuración del proyecto tienen mayor prioridad.
- Vuelve a ejecutar rapid shortcuts install después de cambiar el idioma. Doctor avisa si los shortcuts instalados usan otro idioma.
- Los archivos existentes del proyecto no se reescriben automáticamente. Usa `rapid setup set archetype <id> --refresh` y `rapid setup ci --regenerate` para regenerar los archivos aplicables; Rapid OS conserva copias de seguridad.

## Cambios incluidos

- rapid config language guarda el idioma para el usuario o el proyecto; RAPID_LANG lo sobreescribe.
- La salida de la CLI, las guías de despliegue y los shortcuts /rapid-* usan inglés por defecto y español cuando se selecciona.
- Los estándares, documentos de setup, artefactos de despliegue y archivos de agentes nuevos se generan en inglés; las preguntas del onboarding siguen el idioma seleccionado.
- Los archivos escritos en .rapid-os usan texto inglés estable, independientemente del idioma de quien ejecuta el comando.
