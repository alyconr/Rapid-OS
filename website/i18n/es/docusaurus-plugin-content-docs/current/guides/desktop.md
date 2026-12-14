# Aplicaciones de escritorio

En `/rapid-init` describe quién usa la aplicación, qué necesita sin conexión y qué clientes comparten datos. Elige una topología y después el stack del componente `desktop`.

| Topología | Clientes y servicios |
| --- | --- |
| `desktop-only` | Aplicación local en la raíz |
| `desktop-backend` | Escritorio y API propia |
| `desktop-baas` | Cliente en la raíz y proveedor gestionado |
| `web-desktop-backend` | Web y escritorio con API compartida |
| `mobile-desktop-backend` | Móvil y escritorio con API compartida |

Con varios clientes o una API propia el código de escritorio va en `desktop/`. Mantén los contratos independientes de las vistas. La API o las reglas del proveedor autorizan cada operación, incluso si el cliente ya la validó.

## Configuración

Ejemplo de decisiones en la terminal. Sigue `rapid setup next` para las demás preguntas.

```bash
rapid setup set topology desktop-only
rapid setup set stack python-pyside6 --component desktop
rapid setup set archetype mvp
rapid setup set desktop-targets windows,macos,linux
rapid setup set desktop-storage sqlite
rapid setup next
```

`choose_desktop` solicita primero los sistemas y luego `none`, `files` o `sqlite`. `/rapid-init` define la arquitectura. La primera tarea de `/rapid-feature` debe abrir una ventana, conectar un caso de uso y probar su regla. En un prototipo empieza con `/rapid-explore`. Consulta el [laboratorio](../tutorials/desktop-lab.md).

## Arquitectura y pruebas

- `tauri` usa React y TypeScript en `src/features` y Rust en `src-tauri/src/modules`. Expón comandos pequeños con permisos mínimos por ventana. Valida los argumentos en Rust. Ejecuta Vitest y Cargo.
- `electron` separa `src/renderer/features`, `src/preload`, `src/contracts` y `src/main/modules`. Usa aislamiento de contexto y sandbox, desactiva Node en el renderer y valida el remitente y los argumentos de IPC. Prueba ambos procesos con Vitest.
- `python-pyside6` separa presentación, aplicación, dominio e infraestructura en `app/modules`. Usa señales para volver al hilo de la interfaz. Ejecuta pytest y pruebas de widgets.

Elige el comando recomendado. Revisa `rapid arch check` y `rapid check`. El análisis de importaciones no demuestra que los permisos en ejecución sean correctos. Prueba rutas denegadas y mensajes inválidos. Guarda tokens en el almacén seguro del sistema y claves privilegiadas en el servidor. Cubre teclado, foco, escalado y reapertura.

## Datos locales y sincronización

Usa la carpeta de datos por usuario. Valida el formato y reemplaza archivos de manera atómica. En SQLite usa transacciones y migraciones numeradas. Antes de actualizar, genera una copia consistente. Prueba restaurarla en un directorio vacío y verifica versión y recuentos. Simula disco lleno y una migración interrumpida.

Cada aplicación decide su política de conflictos. Un ejemplo conserva la versión base y un identificador único por operación. Dos clientes editan la versión 7 sin conexión. Acepta la primera escritura, detecta la segunda como conflicto y conserva ambas hasta que alguien decida. Prueba también que un reintento no duplique una operación y que borrar en un cliente y editar en otro respete la política elegida.

## Distribución

En ejecutores Ubuntu que restringen los espacios de nombres de usuario, la receta de GitHub Actions activa `RAPID_EPHEMERAL_APPARMOR=1`. Para probar el arranque de Electron usa `sudo -n apparmor_parser` para cargar un perfil temporal para el ejecutable extraído y lo retira al terminar la prueba. Así mantiene activo el aislamiento de Chromium. En ejecutores compartidos deja la opción sin definir y pide al administrador que prepare un [perfil de AppArmor adecuado](https://documentation.ubuntu.com/release-notes/24.04/).

Prepara un plan `deploy` independiente con `rapid deploy --target desktop`. Define `platform` como `desktop`, `iac` como `native` y elige `github-actions`, `gitlab-ci` o `jenkins`. Registra `app_id`, `app_version`, `desktop_targets` y los canales `internal`, `beta` o `production`. Prueba un canal previo antes de producción. No publiques prototipos en producción.

`rapid deploy scaffold` genera `desktop-release.json`, `rapid-desktop-build.py` y la CI. Fija `<<RAPID_REF>>` a un commit revisado de 40 caracteres cuando aparezca. `rapid deploy verify` comprueba la configuración local. La evidencia del paquete proviene de la CI. Usa ejecutores limpios con Python 3.12, Rapid, uv, Node 24, pnpm 12.29.0, compiladores nativos y pantalla o Xvfb en Linux. Prepara los ejecutores de GitLab y Jenkins con antelación.

La receta genera NSIS, DMG o AppImage con Tauri, ZIP con Electron Forge y paquetes de Nuitka con PySide6. El ejecutable debe aceptar `--rapid-smoke`, abrir la ventana, escribir `RAPID_DESKTOP_READY` y terminar con código cero. Conserva los paquetes y SHA-256 de Windows y Linux x86_64 y macOS arm64. Si falla, comprueba la arquitectura, las dependencias nativas y la salida de la ventana. Una persona revisa, firma, notariza cuando corresponde y publica. Calcula las sumas de nuevo tras la firma. Verifica la firma de las actualizaciones y conserva la versión anterior con una copia compatible de los datos.
