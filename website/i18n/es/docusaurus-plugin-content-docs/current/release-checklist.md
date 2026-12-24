# Lista de verificación de la release Rapid OS v3.18.0

Ejecuta esta lista después de integrar en `main` el PR de preparación. No crees el tag ni publiques hasta que pasen todos los gates previos al tag.

## 1. Gates previos al tag en main

- [ ] `main` está actualizado y el árbol de trabajo limpio.
- [ ] `python rapid.py --version` muestra Rapid OS 3.18.0.
- [ ] Pasa la suite completa: `python scripts/test.py --all`.
- [ ] Pasa el build del sitio: `cd website && npm run build`.
- [ ] `python -m build` crea `dist/rapid_os-3.18.0-py3-none-any.whl` y `dist/rapid_os-3.18.0.tar.gz`.
- [ ] La instalación limpia del wheel funciona fuera del checkout; comprueba `rapid --version`, `rapid --help` y `rapid deploy --target cloudflare`.
- [ ] Desde una instalación limpia, comprueba `rapid explore start --help`, `rapid deploy --target desktop` en ambos idiomas y la presencia de los tres stacks de escritorio y sus plantillas de CI.
- [ ] Desde el wheel instalado, la guía de despliegue sale en inglés por defecto y en español con `RAPID_LANG=es`; ambas variantes están dentro del wheel.
- [ ] El workflow Tests está verde: las versiones de Python declaradas (`3.10`, `3.11`, `3.12`, `3.13`) están verdes en CI, incluida la instalación del wheel y del sdist.
- [ ] El instalador estable resuelve exactamente el tag `v3.18.0` (`install.sh` e `install.ps1`) y la documentación estable no apunta a `main`.
- [ ] README, páginas de instalación y guía de actualización apuntan a v3.18.0.
- [ ] `SECURITY.md` indica la rama soportada 3.18.x.
- [ ] Comprueba los trabajos de Pi en Windows y Linux con Pi 1.10.0 y 1.4.0. Revisa la instalación y desinstalación del panel desde ambas distribuciones de Python.
- [ ] Comprueba los 12 atajos, incluido `/rapid-comprehend`, y las guías de Pi y Comprehend en ambos idiomas.
- [ ] Se revisaron las fuentes de las guías de despliegue y las versiones fijadas de acciones, proveedores e imágenes.
- [ ] Comprueba que la matriz de [ejemplos de escritorio](https://github.com/alyconr/Rapid-OS/actions/workflows/desktop.yml) pasó para las tres tecnologías y los tres sistemas operativos. Revisa los nueve paquetes y sus sumas SHA-256.

### Comandos de verificación

Ejecuta desde un checkout limpio de `main`:

    git checkout main
    git pull --ff-only origin main
    git status --short --branch
    python rapid.py --version
    python scripts/test.py --all
    cd website
    npm run build
    cd ..
    python -m build

Para probar el idioma de la guía desde el wheel, usa un directorio temporal fuera del checkout:

    RAPID_LANG=en rapid deploy --target cloudflare
    RAPID_LANG=es rapid deploy --target cloudflare

Confirma que la primera salida contiene `## Target` y la segunda `## Destino`. Verifica también que ambas variantes de idioma están incluidas en el wheel.

Ejecuta estas comprobaciones de la CLI instalada desde un proyecto Git temporal:

    rapid init --yes --test-command "python -m unittest discover"
    rapid shortcuts install --harness claude --dry-run --json
    rapid start feature --spec-file - --json

La salida de shortcuts no debe incluir `RAPID1315` en `warnings`. El último comando recibe un spec JSON por stdin y debe terminar con código 0.

## 2. Crear el tag v3.18.0

Después de que todos los gates previos al tag pasen en `main`:

    git checkout main
    git pull --ff-only origin main
    git tag -a v3.18.0 -m "Rapid OS v3.18.0"
    git push origin v3.18.0

## 3. Publicar la release en GitHub

    gh release create v3.18.0 --title "Rapid OS v3.18.0" --notes-file docs/release-v3.18.0.md

## 4. Confirmar el despliegue de la documentación

El portal se publica automáticamente al publicar en GitHub la release (que no sea prerelease): `.github/workflows/docs-deploy.yml` se ejecuta sobre `main`. Un merge a `main` o subir solo el tag no publica el portal. Confirma que el workflow termina con `build`, `deploy` y `smoke-test` en verde y que el portal muestra la documentación 3.18.0.
