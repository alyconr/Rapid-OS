# Tu primera ventana de escritorio

1. Sigue la [configuración de escritorio](../guides/desktop.md) en un proyecto nuevo. Elige `desktop-only` y `python-pyside6` para una vista previa local de inventario.
2. Pide a `/rapid-feature` una ventana con doce unidades y un campo de reserva. La primera tarea conecta un botón al caso de uso y prueba que al reservar tres quedan nueve. En un prototipo prueba [TDD selectivo](adaptive-tdd-lab.md).
3. Compara con [examples/desktop](https://github.com/alyconr/Rapid-OS/tree/main/examples/desktop) en el código fuente. Dentro de `python-pyside6` ejecuta `uv sync --frozen`, `uv run pytest` y `uv run python main.py`. Para Electron o Tauri sigue el README de los ejemplos. Comprueba la misma regla sin API.
4. Practica la persistencia. Guarda en una carpeta temporal, migra una copia y restaura el original. Prueba una escritura desactualizada al reconectar. Verifica que la aplicación respeta la política de conflictos.
5. Revisa cada paquete y SHA-256 de la CI. La verificación local de la configuración deja pendiente la ejecución del paquete hasta que corra la CI.
