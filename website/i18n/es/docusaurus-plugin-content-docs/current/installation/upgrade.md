---
title: Actualización de Rapid OS
description: Cómo actualizar tu instalación de Rapid OS a nuevas versiones estables.
---

# Actualización de Rapid OS

Mantener actualizada tu instalación de Rapid OS te permite acceder a nuevas reglas de escaneo, mejoras de rendimiento y diagnósticos actualizados.

---

## 1. Actualización con el instalador oficial

Si instalaste Rapid OS mediante el script oficial en `$HOME/.rapid-os`:

### En Windows (PowerShell)
Vuelve a ejecutar el instalador oficial. El script detectará la carpeta existente y actualizará las etiquetas de Git:
```powershell
irm https://raw.githubusercontent.com/alyconr/Rapid-OS/v3.18.0/install.ps1 | iex
```

O de forma manual desde el directorio de instalación:
```powershell
git -C "$HOME\.rapid-os" fetch --tags --force origin
git -C "$HOME\.rapid-os" checkout --detach v3.18.0
```

### En Linux y macOS (Bash/Zsh)
```bash
curl -sL https://raw.githubusercontent.com/alyconr/Rapid-OS/v3.18.0/install.sh | bash
```

O de forma manual:
```bash
git -C "$HOME/.rapid-os" fetch --tags --force origin
git -C "$HOME/.rapid-os" checkout --detach v3.18.0
```

---

## 2. Actualización mediante `pip`

Si instalaste Rapid OS dentro de un entorno virtual:

```bash
# Activar entorno virtual
source .venv/bin/activate  # O en Windows: .venv\Scripts\Activate.ps1

# Actualizar el paquete desde el tag deseado
python -m pip install --upgrade git+https://github.com/alyconr/Rapid-OS.git@v3.18.0
```

---

## 3. Actualización de instalación de desarrollo

Si utilizas un clon local en modo editable (`pip install -e .`):

```bash
cd Rapid-OS
git pull origin main
rapid doctor
```

---

## 4. Verificación post-actualización

Tras actualizar, comprueba que la versión sea la esperada y que el diagnóstico no reporte anomalías:

```bash
rapid --version
rapid doctor
```

---

### Documentos confirmados antes de que una sección fuera obligatoria

Una versión nueva puede exigir secciones que no existían cuando una persona confirmó un documento (por ejemplo, `Tables` y `Migrations` en el modelo de datos). `rapid validate` lo informa como `RAPID1403` de nivel INFO, así que `--strict` sigue pasando, e indica `rapid setup doc <id> --reopen` para actualizar el documento. Rapid OS guarda las secciones obligatorias en cada confirmación; un documento sin ese dato cuenta como confirmado antes. Un documento confirmado con las secciones actuales al que le falta una sigue dando el aviso `RAPID1403`.

## 5. De 3.0 a 3.1

Rapid OS 3.1 añade la capa de intención (`rapid start|next|check|…`), los shortcuts `/rapid-<modo>` y los hooks de Claude Code. Los comandos y flags de v3.0 no cambian y **no hay nada que migrar** en specs, runs, evidencia ni evaluaciones: los reportes de evaluación existentes (ruleset 1) siguen siendo válidos; el ruleset 2 es el predeterminado para evaluaciones nuevas y `--ruleset 1` sigue disponible.

1. Actualiza el paquete y comprueba la versión:
   ```bash
   python -m pip install --upgrade git+https://github.com/alyconr/Rapid-OS.git@v3.1.1
   rapid --version   # Rapid OS 3.1.1
   ```
2. Reinstala los shortcuts en cada proyecto (idempotente; los archivos modificados a mano se respaldan como `.bak`):
   ```bash
   rapid init --shortcuts          # proyecto nuevo o sin inicializar
   rapid shortcuts install         # proyecto ya inicializado
   ```
3. Opcional, solo Claude Code: añade los hooks con `--hooks` (`rapid shortcuts install --hooks` o `rapid init --hooks`).
4. Añade a `.gitignore` el estado local de la sesión:
   ```gitignore
   .rapid-os/session.json
   .rapid-os/scratch/
   ```
5. Define `test_command` en `.rapid-os/config.json` (por ejemplo `"python -m unittest discover"`); `rapid check` lo usa cuando no se le pasa un comando.
6. Verifica con `rapid doctor`.

Detalles y límites conocidos en las [notas de la release v3.1.1](../release-v3.1.1.md).

## 6. De 3.1 a 3.2

1. Reinstala con el instalador oficial desde el tag `v3.18.0` (sección 1) y comprueba que `rapid --version` dice `Rapid OS 3.18.0`.
2. En cada proyecto, ejecuta `rapid doctor` y sigue lo que informe. Un proyecto inicializado con 3.1 no tiene arquetipo registrado: empieza por `rapid setup set archetype <mvp|corporate> --refresh`, que pone al día `security.md` y `coding-rules.md` (`RAPID1421`).
3. Después:
   ```bash
   rapid setup standards --regenerate
   rapid setup ci --regenerate
   rapid shortcuts install
   ```
4. Añade `.rapid-os/** -text` a `.gitattributes` si `rapid doctor` informa `RAPID1436`.
5. Los gates humanos se deciden en tu propia terminal con `[s/N]`: `rapid approve <gate>` solo aprueba con `s`, y rechazar es `rapid approve <gate> --reject --reason "<motivo>"`.
6. Opcional: el instalador ofrece la skill ponytail y el MCP de CodeGraph (`[s/N]`). Ejecuta `rapid setup finish` en cada proyecto configurado para actualizar las reglas. Consulta [Extras de terceros](../guides/extras.md).

La entrada 3.2.0 del [CHANGELOG](https://github.com/alyconr/Rapid-OS/blob/main/CHANGELOG.md) cuenta qué trae 3.2, todos los pasos de actualización («Upgrading from 3.1.x») y los problemas conocidos.

## 7. De 3.2 a 3.3

1. Reinstala con el instalador oficial desde el tag `v3.18.0` (sección 1) y comprueba que `rapid --version` dice `Rapid OS 3.18.0`.
2. Ejecuta de nuevo `rapid shortcuts install` (con `--global` si los instalaste así): `/rapid-deploy` ahora prepara publicaciones en las tiendas y dice que nunca publica en ellas.
3. Los proyectos sin app móvil no necesitan nada más.
4. Un proyecto móvil que usaba el stack `generic` ya puede elegir una topología y un stack móviles: ejecuta de nuevo `/rapid-init`, o `rapid setup set topology <mobile-only|mobile-backend|mobile-baas|web-mobile-backend|web-mobile-baas>` y `rapid setup set stack <expo|flutter|android-kotlin|ios-swift> --component mobile`, y responde lo que `rapid setup` pregunte después hasta `rapid setup finish`. Luego ejecuta `rapid setup ci --regenerate` para obtener el workflow de seguridad de Dart o de Swift. Con una app y más código, cada componente va en su propia carpeta (`mobile/`, `backend/`, `frontend/` o `web/`); ver [Apps móviles](../guides/mobile.md).

La entrada 3.3.0 del [CHANGELOG](https://github.com/alyconr/Rapid-OS/blob/main/CHANGELOG.md) cuenta qué trae 3.3 y los problemas conocidos, la entrada 3.3.1 añade la topología `web-mobile-baas`, y la entrada 3.3.2 lista los arreglos que cierran cinco de los problemas conocidos de 3.2 y 3.3.

## 8. De 3.3 a 3.4

1. Reinstala con el instalador oficial desde el tag `v3.18.0` (sección 1) y comprueba que `rapid --version` dice `Rapid OS 3.18.0`.
2. Ejecuta de nuevo `rapid shortcuts install` (con `--global` si los instalaste así): `/rapid-init` ahora comprueba en línea la opción recomendada y la alternativa antes de que decidas, y lo registra con `rapid setup research`.
3. El onboarding no necesita nada más: un `setup.json` escrito por 3.3 se carga tal cual.
4. Un proyecto con app Swift: ejecuta `rapid setup ci --regenerate` para tener la auditoría de dependencias (OSV-Scanner sobre `Package.resolved`).
5. Un proyecto que despliega con GitLab CI/CD en AWS, Azure o GCP: ejecuta `rapid deploy scaffold` en un run de deploy. Un pipeline existente no se sobrescribe; el nuevo, sin claves, queda al lado como `.new`. Rellena `gitlab_project_path` en los tfvars, ejecuta `terraform apply` para crear la confianza OIDC, define las variables de CI/CD que lista la cabecera del pipeline y borra de GitLab las claves de larga duración de la nube. Jenkins sigue con su almacén de credenciales hasta que el plan diga `ci_auth: oidc`; ver [Modo deploy](../guides/modes/deploy.md).
6. Si usaste `rapid mcp --ide antigravity`, ejecútalo de nuevo: ahora escribe `~/.gemini/config/mcp_config.json`.

La entrada 3.4.0 del [CHANGELOG](https://github.com/alyconr/Rapid-OS/blob/main/CHANGELOG.md) cuenta qué trae 3.4 y los problemas conocidos.

## 9. De 3.4 a 3.5

1. Reinstala con el instalador oficial desde el tag `v3.18.0` (sección 1) y comprueba que `rapid --version` dice `Rapid OS 3.18.0`.
2. En cada proyecto, ejecuta `rapid shortcuts install --harness <id> --hooks` para cada agente que uses: ahora todos los harness tienen hooks de Rapid OS (ver [Shortcuts por harness](../guides/shortcuts.md)). Ejecuta de nuevo `rapid shortcuts install --global` si instalaste los atajos así.
3. Codex ejecuta los hooks nuevos solo después de que confíes en ellos en `/hooks`; VS Code necesita un workspace de confianza; Pi carga la extensión cuando confías en el proyecto (`/trust`).
4. Un proyecto `corporate`: cada persona que aprueba ejecuta `rapid signing setup` una vez, en su propia terminal, y hace commit de `.rapid-os/allowed_signers`. Hasta entonces `rapid approve` falla con `RAPID1453`. Ver [Aprobaciones firmadas](../guides/signed-approvals.md).
5. Los runs empezados antes conservan su ruleset y se leen como antes. Los runs nuevos usan el ruleset 4, con evidencia encadenada.

La entrada 3.5.0 del [CHANGELOG](https://github.com/alyconr/Rapid-OS/blob/main/CHANGELOG.md) cuenta qué trae 3.5 y los problemas conocidos.

## 10. De 3.5 a 3.6

1. Reinstala con el instalador oficial desde el tag `v3.18.0` (sección 1) y comprueba que `rapid --version` dice `Rapid OS 3.18.0`.
2. Ejecuta de nuevo `rapid shortcuts install` (con `--global` si los instalaste así). Así se añade `/rapid-explore` y se actualizan `/rapid-next` y `/rapid-init`.
3. No hace falta nada más: los proyectos `mvp` y `corporate` no cambian, y un `setup.json` escrito por 3.5 se carga tal cual.
4. `rapid doctor` ahora avisa, en todos los arquetipos, cuando git versiona un `.env` o no ignoraría uno (`RAPID1458`), y cuando un cliente puede leer una clave de API (`RAPID1463`). Sigue su pista: mueve la clave al backend y rótala.
5. Para probar una idea, usa el nuevo arquetipo `prototype` en un proyecto nuevo; ver [Prototipos y hackathons](../guides/prototype.md).

La entrada 3.6.0 del [CHANGELOG](https://github.com/alyconr/Rapid-OS/blob/main/CHANGELOG.md) cuenta qué trae 3.6 y los problemas conocidos, y la entrada 3.6.1 lista las correcciones que cierran tres de ellos.

**De 3.6.0 a 3.6.1** no hace falta nada más que reinstalar desde el tag `v3.6.1`. Dos cambios que puedes notar:
- Cuando un prototipo ya tuvo una sesión de exploración, solo `rapid prototype graduate` lo saca de `prototype` (`RAPID1461`), y convertir un proyecto `mvp` o `corporate` en prototipo lo hace la persona, en su propia terminal (`RAPID1310`).
- Una sesión de exploración abierta con 3.6.0 mantiene la comprobación anterior de cambios sin nota hasta que termine; una sesión nueva los detecta por contenido.

## 11. De 3.6 a 3.7

1. Reinstala con el instalador oficial desde el tag `v3.18.0` (sección 1) y comprueba que `rapid --version` dice `Rapid OS 3.18.0`.
2. Ejecuta de nuevo `rapid shortcuts install` (con `--global` si los instalaste así). Así se actualizan `/rapid-explore` y `/rapid-feature`.
3. No hace falta nada más: el formato del diario no cambia, y los prototipos siguen explorando en su checkout.
4. Un proyecto `mvp` o `corporate` ya puede explorar una idea sin un prototipo aparte. `rapid explore start` crea el worktree `../<repo>-explore-<id>`; al cerrar la sesión, el código entra con `rapid start <modo> --from-exploration <id>`, y retiras el worktree con `rapid explore clean <id>`. Ver [Prototipos y hackathons](../guides/prototype.md#explorar-en-un-proyecto-mvp-o-corporate).
5. Para avalar el diario, configura las [aprobaciones firmadas](../guides/signed-approvals.md) y ejecuta `rapid note seal` en tu terminal. En un proyecto `corporate`, `rapid doctor` ahora avisa de cada exploración cerrada sin sello (`RAPID1466`), y `--from-exploration` la rechaza hasta que la selles.

La entrada 3.7.0 del [CHANGELOG](https://github.com/alyconr/Rapid-OS/blob/main/CHANGELOG.md) cuenta qué trae 3.7 y los problemas conocidos.

## 12. De 3.7 a 3.8

1. Reinstala con el instalador oficial desde el tag `v3.18.0` (sección 1) y comprueba que `rapid --version` dice `Rapid OS 3.18.0`.
2. Ejecuta de nuevo `rapid shortcuts install` (con `--global` si los instalaste así). Así se actualizan `/rapid-feature`, `/rapid-bugfix`, `/rapid-hardening` y `/rapid-next`: el agente nombra el criterio que cubre cada test (`AC1`, `AC2`...) y escribe tests que fallan sin la implementación.
3. No hace falta nada más. Un run empezado antes conserva su ruleset y se evalúa como antes.
4. Los runs nuevos de `feature`, `bugfix` y `hardening` comprueban la fuerza de sus tests (`RAPID1467`). Para desactivarla en un proyecto, pon `"test_strength": false` en `.rapid-os/config.json`. Ver [Fuerza de los tests](../guides/test-strength.md).

La entrada 3.8.0 del [CHANGELOG](https://github.com/alyconr/Rapid-OS/blob/main/CHANGELOG.md) cuenta qué trae 3.8 y los problemas conocidos.

## 13. De 3.8 a 3.9

1. Reinstala con el instalador oficial desde el tag `v3.18.0` (sección 1) y comprueba que `rapid --version` dice `Rapid OS 3.18.0`.
2. Ejecuta de nuevo `rapid shortcuts install` (con `--global` si los instalaste así). Los atajos ya le piden al agente no debilitar los tests que ya existían; reinstalarlos los mantiene al día con el CLI.
3. No hace falta nada más. Un run empezado con 3.8.0 conserva el ruleset 5: allí los tests debilitados siguen siendo avisos.
4. Los runs nuevos de `feature`, `bugfix` y `hardening` registran el ruleset 6: un test que ya existía y perdió aserciones, tuvo una aserción que comparaba convertida en una que solo comprueba que algo es verdadero, desapareció o quedó saltado, o un archivo de test borrado, bloquea el run (`RAPID1467`) hasta que el agente devuelva a los tests lo que les quitó o tú los aceptes en tu terminal (`rapid check --gate gate.tests --accept-weak-tests "<motivo>"`). Ver [Fuerza de los tests](../guides/test-strength.md#los-tests-que-ya-existían).

La entrada 3.9.0 del [CHANGELOG](https://github.com/alyconr/Rapid-OS/blob/main/CHANGELOG.md) cuenta qué trae 3.9 y los problemas conocidos.

## 14. De 3.9 a 3.10

1. Reinstala con el instalador oficial desde el tag `v3.18.0` (sección 1) y comprueba que `rapid --version` dice `Rapid OS 3.18.0`.
2. Ejecuta de nuevo `rapid shortcuts install` (con `--global` si los instalaste así). Los atajos ahora le piden al agente que no empiece la siguiente historia en la conversación de la que terminó.
3. No hace falta nada más. Los hooks que instalaste ya llaman a `rapid hook`, así que reciben la comprobación nueva sin reinstalarlos. Los runs creados antes conservan su contexto.
4. Después de `rapid finish`, haz commit y limpia la ventana de contexto antes de la siguiente historia (`/clear` en Claude Code, `/new` en Codex, OpenCode y Pi, un chat nuevo en Cursor, VS Code y Antigravity); con los hooks instalados, la sesión que terminó el run no puede empezar el siguiente (`RAPID1468`). Para desactivarlo, pon `"hooks": {"fresh_session": false}` en `.rapid-os/config.json`. Ver [Shortcuts](../guides/shortcuts.md#una-ventana-de-contexto-limpia-para-cada-historia).
5. Los runs nuevos compilan un contexto con el presupuesto de sus fuentes esenciales (spec, criterios, tareas, stack técnico, reglas de seguridad) más un 20%, en lugar de 24.000 caracteres: pueden entrar menos documentos opcionales. El `context-manifest.json` del run lista lo que quedó fuera.

La entrada 3.10.0 del [CHANGELOG](https://github.com/alyconr/Rapid-OS/blob/main/CHANGELOG.md) cuenta qué trae 3.10 y los problemas conocidos.

## 15. De 3.10 a 3.11

1. Reinstala con el instalador oficial desde el tag `v3.18.0` (sección 1) y comprueba que `rapid --version` dice `Rapid OS 3.18.0`.
2. Ejecuta de nuevo `rapid shortcuts install` (con `--global` si los instalaste así). `/rapid-init` ahora pregunta si el proyecto usa Context7 o Firecrawl.
3. No hace falta nada más. Un `setup.json` escrito por 3.10 se carga tal cual, y un proyecto que nunca respondió conserva las herramientas de su `.rapid-os/config.json`.
4. Para añadir los servidores de investigación a un onboarding terminado, ejecuta `rapid setup set research-tools context7,firecrawl` (o `none`). Después `rapid mcp --ide all` los escribe, junto con los de la base de datos, para cada agente del proyecto que admite servidores MCP; completa las claves de API que deja como marcadores. Ver la [referencia de la CLI](../cli.md).

La entrada 3.11.0 del [CHANGELOG](https://github.com/alyconr/Rapid-OS/blob/main/CHANGELOG.md) cuenta qué trae 3.11 y los problemas conocidos.

## 16. De 3.11 a 3.12

1. Reinstala con el instalador oficial desde `v3.18.0` (sección 1) y comprueba que `rapid --version` dice `Rapid OS 3.18.0`.
2. Ejecuta `rapid config language es` para conservar la salida anterior de la CLI en español. La configuración del proyecto (`--project`) y `RAPID_LANG` pueden sobreescribir la configuración de usuario.
3. Ejecuta de nuevo `rapid shortcuts install` después de cambiar el idioma (añade `--global` si instalaste los shortcuts globalmente). `rapid doctor` informa si están instalados en otro idioma (`RAPID1344`).
4. Los archivos existentes del proyecto no se reescriben automáticamente. Ejecuta `rapid setup set archetype <id> --refresh` o `rapid setup ci --regenerate` para actualizar los archivos aplicables; Rapid OS conserva una copia de seguridad. Los archivos de `.rapid-os/` no necesitan migración.

Consulta la sección 3.12.0 del [CHANGELOG](https://github.com/alyconr/Rapid-OS/blob/main/CHANGELOG.md).

## 17. De 3.12 a 3.13

1. Reinstala con el instalador oficial desde `v3.18.0` (sección 1) y comprueba que `rapid --version` dice `Rapid OS 3.18.0`.
2. No hace falta nada más. Los runs creados antes de 3.13.0 conservan su `ruleset_version` registrado (1–6) y siguen validándose y reproduciéndose igual; no requiere migración en `.rapid-os/`.
3. Los runs nuevos de `feature`, `bugfix` y `hardening` registran `ruleset_version: 7` (`rule.gate.test_strength.v3`): las aserciones comentadas, los `return` tempranos incondicionales, las tautologías, los archivos `fails_to_load` sin aserciones y los criterios huecos por caso bloquean con `RAPID1467`; los runs que modifican entre 2 y 8 archivos de producción también muestran avisos `[!]` para archivos sin cobertura en `rapid check`, `rapid next` y `rapid approve`.

Consulta las [notas de la release v3.13.0](../release-v3.13.0.md) y el [CHANGELOG](https://github.com/alyconr/Rapid-OS/blob/main/CHANGELOG.md).

## 18. De 3.13 a 3.14

1. Instala `v3.18.0` con uno de los métodos anteriores y comprueba que `rapid --version` muestra `Rapid OS 3.18.0`.
2. Ejecuta `rapid shortcuts install` en cada proyecto existente. Añade `--global` si instalaste los shortcuts globalmente. Así se actualizan las instrucciones de `/rapid-init`, `/rapid-explore` y `/rapid-deploy`.
3. Los proyectos y las sesiones anteriores no necesitan migración. Las sesiones antiguas sin estrategia registrada conservan su historial. Los scripts que llaman a `rapid explore start` mantienen `off` por defecto. Para activar los avisos, añade `--testing tdd`.
4. Para una aplicación de escritorio nueva, elige la topología en `/rapid-init`, selecciona el stack de `desktop` y define los sistemas de destino y el almacenamiento local.

Consulta las [notas de la versión 3.18.0](../release-v3.18.0.md) y la [guía de escritorio](../guides/desktop.md).

## 19. De 3.14 a 3.15

Instala `v3.15.0` y comprueba que `rapid --version` muestre `Rapid OS 3.15.0` y que `rapid status --help` incluya `--full`. En Windows, `Get-Command rapid -All` muestra las copias que encuentra PowerShell. En macOS o Linux usa `command -v rapid`. Inicia Pi desde la terminal donde el ejecutable que deseas usar esté primero en el PATH.

En un proyecto de confianza, actualiza solo los componentes que uses. Ejecuta `rapid shortcuts install --harness pi` para los atajos. Añade `--hooks` si usas los controles de ejecución. Instala el panel opcional con `rapid pi ui install`. En Pi usa `/reload` y revisa `/rapid settings` para detectar atajos o habilidades duplicados antes de quitar copias.

Prueba el [laboratorio de Pi](../tutorials/pi-lab.md) o [repasa un commit](../guides/comprehend.md). En [extras](../guides/extras.md) se explica la diferencia entre quitar un registro local y desactivar una regla del proyecto.

## 20. De 3.15 a 3.16

Instala `v3.16.0` y comprueba `rapid --version` y `rapid arch rules layer`. Las reglas de diseño son opcionales. Para activarlas en un proyecto Python/FastAPI, revisa los selectores y ejecuta `rapid setup set design-rules rules.json` en tu terminal antes de iniciar la próxima ejecución. Consulta la [guía de diseño y CI](../concepts/architecture.md#protección-de-reglas-de-diseño-en-ci) antes de instalar el workflow.

## 21. De 3.16 a 3.17

Instala `v3.17.0`, comprueba `rapid --version` y ejecuta `rapid arch suggest --json`. Las reglas existentes siguen activas. Antes de usar otros lenguajes, sigue la [guía de analizadores](../concepts/architecture.md). Revisa la propuesta de `rapid setup ci --design --regenerate` y fija `RAPID_OS_COMMIT` al SHA completo de la versión revisada.

## 22. De 3.17 a 3.18

Instala `v3.18.0` y comprueba `rapid --version`. Las reglas existentes siguen activas y no necesitan migración. Ejecuta de nuevo `rapid shortcuts install` (con `--global` si instalaste así los shortcuts) para que `/rapid-init` ofrezca los niveles de exigencia. Para probar un nivel, ejecuta `rapid arch suggest --level strict --out rules.json`, revisa el archivo y actívalo en tu terminal con `rapid setup set design-rules rules.json`. Si usas el workflow de diseño, fija `RAPID_OS_COMMIT` al SHA completo de la versión revisada.
