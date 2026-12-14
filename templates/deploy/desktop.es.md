# Distribución de escritorio

Usa una ejecución de `deploy` independiente con `platform: desktop`, `iac: native`, un sistema de CI, `app_id` (DNS inverso), `app_version` (x.y.z) y `desktop_targets` (windows, macos, linux). Empieza por internal o beta antes de producción.

Mantén las credenciales de firma fuera de la compilación. Fija las herramientas, prueba la aplicación empaquetada con `--rapid-smoke` y revisa las sumas SHA-256. Una persona firma, notariza cuando corresponda y publica. Vuelve a calcular los hashes al firmar. Conserva la versión anterior firmada y una copia compatible de los datos para poder restaurarlas.
