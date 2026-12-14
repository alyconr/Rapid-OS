# Notas de la versión 3.14.0 de Rapid OS

**Versión 3.14.0** · Preparada el 13 de diciembre de 2026 · Python 3.10 o posterior

Rapid OS incorpora aplicaciones de escritorio y permite elegir cuándo usar desarrollo guiado por pruebas durante una exploración.

## Crea tu primera aplicación de escritorio

Empieza con `/rapid-init` y elige Tauri, Electron o Python con PySide6. Las cinco topologías cubren una aplicación local, una con API propia, una con backend gestionado y dos con una API compartida con un cliente web o móvil. Selecciona Windows, macOS o Linux y elige si guardarás los datos en archivos, en SQLite o sin persistencia local.

La configuración registra la arquitectura. La primera tarea abre una ventana, conecta un caso de uso y prueba una regla de dominio. Compara los tres stacks con los [ejemplos de inventario](https://github.com/alyconr/Rapid-OS/tree/v3.14.0/examples/desktop). El ejemplo en Python también prueba copias de seguridad, migraciones y ediciones en conflicto al trabajar sin conexión. Cada aplicación define cómo resolver esos conflictos.

El plan de distribución genera tareas de empaquetado nativo para GitHub Actions, GitLab CI o Jenkins. La verificación local revisa la configuración. La CI ejecuta la aplicación empaquetada y guarda el paquete con su suma SHA-256. Una persona controla la firma, la notarización y la publicación.

## Elige cómo probar una hipótesis

`/rapid-explore` propone `tdd` para reglas de negocio o algoritmos y `off` para exploraciones visuales. Confirma la propuesta o elige otra estrategia. En la terminal, `rapid explore start` conserva `off` por defecto. Usa `--testing adaptive` para elegir de forma interactiva o `--testing tdd` en tus scripts.

En modo TDD, `rapid next` y `rapid explore status` avisan si cambia el código sin cambios en archivos de pruebas o si falta un comando de pruebas. Los avisos no bloquean la exploración. `DEMO.md` y `GRADUATION.md` distinguen los cambios de archivos de la ejecución de pruebas. Al graduar el prototipo, revisa las pruebas heredadas antes de establecer la línea base de la primera funcionalidad gobernada.

## Actualización

Los proyectos y las sesiones existentes no necesitan migración. Tras actualizar, comprueba `rapid --version` y ejecuta `rapid shortcuts install` en los proyectos existentes. Usa `--global` para los shortcuts globales.

El núcleo de gobernanza sigue usando solo la biblioteca estándar de Python. Las integraciones opcionales pueden requerir Node.js, `npx` y acceso a la red. Cada ejemplo de escritorio requiere las herramientas y dependencias nativas de su stack.

[Guía de actualización](./installation/upgrade.md) · [Guía de escritorio](./guides/desktop.md) · [Laboratorio de TDD selectivo](./tutorials/adaptive-tdd-lab.md)
