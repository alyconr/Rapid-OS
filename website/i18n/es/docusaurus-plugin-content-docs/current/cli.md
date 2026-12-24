# Rapid OS CLI Reference

Rapid OS provides a deterministic, standard-library-only command-line interface (`rapid` or `python rapid.py`) for project intelligence, task-aware context compilation, spec authoring, execution policy & runs, harness capability resolution, immutable run evidence ingestion, and deterministic behavioral evaluations.

All commands operate on the **current working directory** as the target project root.

## Global Options

- `--version`: Print `Rapid OS 3.18.0` and exit (`0`).
- `-h`, `--help`: Show command help and exit (`0`).

```bash
rapid --version
rapid --help
```

### Idioma

Rapid OS escribe sus mensajes en inglés por defecto. Para tenerlos en español, guarda el idioma una vez con `rapid config language es` (ver [`rapid config`](#rapid-config)). El idioma que rige sale de lo primero que haya:

1. la variable de entorno `RAPID_LANG` (`en` o `es`; `es_ES.UTF-8` y similares cuentan como `es`);
2. `"language"` en `.rapid-os/config.json` del proyecto (`rapid config language es --project`, para todo el proyecto);
3. `"language"` en tu configuración de usuario (`rapid config language es`: `~/.config/rapid-os/config.json`, o `%APPDATA%\rapid-os\config.json` en Windows; `RAPID_CONFIG_HOME` cambia la carpeta);
4. inglés.

Un valor desconocido se ignora. El idioma cambia los mensajes, los errores, las preguntas interactivas y las notas de la salida `--json` pensadas para una persona o un agente; no cambia las claves JSON, los códigos de error, los comandos ni los nombres de archivo, ni el texto de `--help`, que está en inglés. Lo que Rapid OS escribe en `.rapid-os/` no depende del idioma.

Las preguntas de los comandos que responde la persona en su terminal (`rapid approve`, `rapid finish --merge`, `--accept-test-command`, `--accept-weak-tests`, `--accept-reproduction`) preguntan `[y/N]` en inglés y `[s/N]` en español, y aceptan `y`, `yes`, `s`, `si` o `sí` en ambos. Las instrucciones y la plantilla de spec que `rapid next --json` le da al agente en cada modo (`templates/modes/`) también siguen el idioma, igual que la recomendación de despliegue (los perfiles y las capas gratuitas de `templates/deploy/`), las guías que imprime `rapid deploy --target` y las comprobaciones de `rapid deploy verify`; en su salida `--json` cada comprobación conserva su nombre en inglés (`no <<…>> placeholders`, `actions pinned by SHA`...). Los shortcuts `/rapid-*` se instalan en el idioma en vigor y lo conservan hasta que los vuelvas a instalar (`rapid doctor` avisa con `RAPID1344`; ver [la guía de shortcuts](guides/shortcuts.md#idioma)). Los archivos que Rapid OS genera para las personas a partir del diario y de las exploraciones (`JOURNAL.md`, `DEMO.md`, `GRADUATION.md`) están en inglés sea cual sea el idioma.

También lo están los archivos que Rapid OS escribe en el proyecto: los estándares (`security.md`, `architecture.md`, `tech-stack.md` y su sección `## Verification`), los comentarios de `compose.yaml` y `.env.example`, los workflows de seguridad `rapid-security-<lenguaje>.yml` y los artefactos de despliegue de `rapid deploy scaffold`. Las preguntas de los documentos del onboarding siguen el idioma; los títulos de sección que proponen están en inglés y los españoles se siguen aceptando. Un proyecto inicializado con una versión anterior conserva sus archivos en español y Rapid OS los sigue leyendo como suyos; `rapid doctor` los marca como escritos por una versión anterior, y `rapid setup set archetype <id> --refresh` y `rapid setup ci --regenerate` escriben los de inglés (con copia de seguridad).

---

## Global Contracts

### JSON Output Contract (`--json`)
For every command supporting `--json`:
- `stdout` emits **exactly one** valid UTF-8 JSON document (no banners, emojis, or decorative text).
- `stderr` receives any human-readable error or diagnostic messages when a command fails.
- Process exit code reflects the command outcome (`0` on success, non-zero on error or gate failure).

### Exit Code Matrix

| Scenario | Exit Code |
| :--- | :--- |
| Successful informational or state-writing command | `0` |
| `rapid validate` / `rapid doctor` with warnings only (without `--strict`) | `0` |
| `rapid validate --strict` when any warning or error is present | `1` |
| `rapid harness resolve` without `--require-compatible` (`compatible`, `incompatible`, or `unresolved`) | `0` |
| `rapid harness resolve --require-compatible` when status is `incompatible` or `unresolved` (`RAPID1110`) | `1` |
| `rapid eval run` without `--require-pass` (`pass`, `pass_with_waivers`, `unverified`, or `fail`) | `0` |
| `rapid eval run --require-pass` when verdict is `unverified` (`RAPID1225`) or `fail` (`RAPID1226`) | `1` |
| Domain validation error (`RAPIDxxx`) or missing required resource | `1` |
| Invalid CLI flag / argument (`argparse` usage error) | `2` |

---

## Core Project & Legacy Workflow Commands

### `rapid init`
Initialize `.rapid-os/` standards, `.rapid-os/config.json`, and AI harness rule files (`.cursorrules`, `CLAUDE.md`, `.agent/rules/constitution.md`, `INSTRUCTIONS.md`, `AGENTS.md`). Writes project configuration and context files with `.bak` backup protection.

```bash
rapid init
rapid init --stack nextjs
rapid init --archetype corporate
rapid init --archetype mvp
rapid init --no-scan
```

Options:
- `--stack <name>`: Select the stack directly (`templates/stacks/<component>/<name>.md`; `generic` and `docs-modern` live in `templates/stacks/`). A stack that covers several components fills all of them; a stack id of before the component catalog (`python-api`, `python-ai`, `nodejs-ai`, `web-modern`, `frontend-creative`) is accepted and maps to the stack that replaced it. `init` takes one stack: a component of the topology that it does not cover is chosen afterwards with `rapid setup next`.
- `--archetype {prototype,mvp,corporate}`: Select archetype directly without interactive prompt. The interactive prompt offers `prototype` as option 3.
- `--topology <id>`: Select topology template directly (`templates/topologies/<id>.md`). With `--yes` and no `--topology`, the topology is chosen to match the stack (`doc-site` only with `docs-modern`; `fullstack-separated` for the backend stacks and the frameworks that cover both components; `front-end-only` for the frontend stacks).
- `rapid init` also creates `.rapid-os/standards/security.md` (from the `corporate` archetype or, if there is none, a minimal template) when it does not exist; `rapid start hardening` requires it.
- `--agents <lista>`: Comma-separated list of agent IDs or numbers (e.g. `cursor,claude`).
- `-y`, `--yes`: Non-interactive mode accepting defaults. It asks nothing about the project documents: they stay `pending` (not skipped) and `init` ends with `Completa la documentación con /rapid-init o rapid setup next`. Con `--yes --no-scan` no se propone `test_command` y hay que pasar `--test-command`.
- `--business-file <ruta>`: Import that file as `docs/BUSINESS_RULES.md`, provided by a person (`source: provided`, `status: confirmed`) and stored as is, without checking sections or size. A path that is empty, a directory or unreadable is `RAPID1413` (exit 1, nothing written). The other documents follow the usual rules (asked, or `pending` with `--yes`).
- `--skip-docs`: Mark the four project documents (`brief`, `business`, `data-model`, `architecture`) as `skipped` without asking. Combined with `--business-file`, the business document is still imported.
- `--test-command <cmd>`: Explicit test command string to store in `.rapid-os/config.json`.
- `--no-scan`: Skip automatic project intelligence scan suggestions during initialization.
- `--shortcuts`: Install the `/rapid-<mode>` shortcuts for the selected agents at the end of `init` without asking (see `rapid shortcuts`). Without it, `init` only offers them on an interactive terminal. It does not install hooks.
- `--hooks`: Also install the Rapid OS hooks (see `rapid hook` and `rapid shortcuts install --hooks`) of the selected agents. Independent of `--shortcuts`.

`init` shares the state and the writes of `rapid setup`: it builds the same `.rapid-os/setup.json`, copies the same standards and saves the same config. The interactive terminal offers, for each of the four documents (`docs/PRODUCT_BRIEF.md`, `docs/BUSINESS_RULES.md`, `docs/DATA_MODEL.md`, `docs/ARCHITECTURE.md`): 1) import a file (`.md`, `.txt`; an empty path or a directory asks again, `0` goes back), 2) write it there (it ends with two empty lines or EOF), 3) leave it for your agent (`/rapid-init`, the default) or 4) skip it. A document that is already resolved (`provided`, `drafted` or `skipped`) is kept when `init` runs again. `init` no longer offers the `TODO` scaffold of `docs/` (`SPECS.md` and the other templates) nor saves business templates; it does not write `.rapid-os/standards/business.md` any more (an existing one keeps working, see `rapid setup doc business --from-legacy`).
- When documents are left `pending`, `init` ends suggesting `/rapid-init` (`$rapid-init` in Codex) or `rapid setup next`; `rapid shortcuts install --only rapid-init` creates the shortcut.
- When `init` installs shortcuts or hooks and `rapid` is not on the `PATH`, it prints the warning `RAPID1414` and still exits 0: the shortcuts and the hooks run `rapid` from the agent's shell. `rapid doctor` reports the same.

### `rapid guide`
Display the Rapid OS v3 8-step governance workflow and command reference (`Read-only` vs `Writes`). Read-only.

```bash
rapid guide
```

### `rapid scan`
Scan the repository and emit normalized `ProjectFact` records (`ProjectModel`, `schema_version = 1`). Read-only unless `--write` is passed.

```bash
rapid scan
rapid scan --verbose
rapid scan --json
rapid scan --write
rapid scan --json --write
```

Options:
- `--verbose`: Show per-fact `Evidence` provenance (`path`, `reason`, `source_type`).
- `--json`: Emit pure `ProjectModel` JSON to `stdout`.
- `--write`: Persist `.rapid-os/project.json` snapshot (`schema_version = 1`) with backup protection.

### `rapid validate`
Validate templates, `.rapid-os/` configuration, standards, project intelligence snapshot (`RAPID600–RAPID604`), context compilation (`RAPID700–RAPID705`), spec registry (`RAPID800–RAPID809`), execution policy & run registry (`RAPID1000–RAPID1014`), harness capability registry & lock (`RAPID1100–RAPID1112`), evidence registry (`RAPID1200–RAPID1211`, and `RAPID1452` for a broken chain), and behavioral evaluation registry (`RAPID1220–RAPID1229`). Read-only.

```bash
rapid validate
rapid validate --strict
rapid validate --json
rapid validate --strict --json
```

### `rapid doctor`
Inspect local Rapid OS installation paths, bundled/repo template availability, optional `node`/`npx` availability, and current project health. Read-only.

```bash
rapid doctor
rapid doctor --json
```

`validate` informa la sección que falta en un documento confirmado con un conjunto anterior de secciones obligatorias como `RAPID1403` de nivel INFO, con la indicación `rapid setup doc <id> --reopen`, así que `--strict` no falla tras actualizar. `setup.json` guarda ese conjunto como `confirmed_bank` en cada confirmación; un documento sin él cuenta como anterior.

`doctor` avisa con `RAPID1321` solo sobre los agentes elegidos en el proyecto (`tools` en `.rapid-os/config.json`, para los que setup genera shortcuts): un proyecto solo con `codex` no recibe el aviso, uno con `cursor` y `codex` sí (Cursor lee las dos carpetas), y sin un proyecto configurado no hay nada que avisar.

`doctor` also warns with `RAPID1421` when `standards/security.md` exists and does not mention OWASP ASVS (the project was initialized before the security baseline), with the hint `rapid setup set archetype <current> --refresh`.

`doctor` también informa `RAPID1443` por cada `.github/workflows/rapid-security-<lenguaje>.yml` que no coincide con lo que escribe la versión actual para los stacks y la topología del proyecto: aviso cuando lo escribió una versión anterior y nadie lo editó, información cuando la persona lo editó. La sugerencia es `rapid setup ci --regenerate`; ver [la base de seguridad](concepts/security-baseline.md#poner-al-día-los-workflows-de-un-proyecto-existente).

`doctor` también informa `RAPID1444` por `.rapid-os/standards/security.md` y `coding-rules.md` cuando no coinciden con lo que escribe la versión actual para el arquetipo y los stacks del proyecto (H-79): aviso cuando los escribió una versión anterior y nadie los editó, o cuando no llevan la marca de Rapid OS (proyectos con onboarding anterior a 3.2.0rc5); información cuando la persona editó uno con marca. La pista es `rapid setup standards --regenerate`; ver [la base de seguridad](concepts/security-baseline.md#poner-al-día-los-estándares-de-un-proyecto-existente).

`rapid setup finish` y `rapid init` escriben `.rapid-os/** -text` en `.gitattributes`, en un bloque gestionado entre `RAPID-OS:BEGIN` y `RAPID-OS:END`, para que git no cambie los bytes de la evidencia. `doctor` avisa con `RAPID1436` cuando el proyecto está en git sin esa regla; consulta [Windows: finales de línea](installation/windows.md#line-endings-in-git).

When the folder is a git repository that git refuses for the person's own terminal ("dubious ownership") but accepts for Rapid OS, `doctor` adds the optional `person_actions` list (see `rapid setup`): `[{"id": "git-safe-directory", "why": ..., "command": ...}]` in `--json`, and the text `Para usar git tú mismo en esta carpeta, ejecuta en tu terminal: <comando>` plus its reason otherwise. Nothing is added for a repository the person owns.

### `rapid config`
Muestra o guarda el idioma de la salida (ver [Idioma](#idioma)).

```bash
rapid config language              # el idioma que rige y de dónde sale
rapid config language es           # lo guarda en tu configuración de usuario
rapid config language en --project # lo guarda en .rapid-os/config.json, para todo el proyecto
rapid config language --json
```

- `rapid config language [en|es]`: sin valor, muestra el idioma que rige y de dónde sale (`env`, `project`, `user` o `default`). Con un valor, lo guarda; avisa si `RAPID_LANG` o el ajuste del proyecto siguen mandando. Un valor no admitido falla con `RAPID1413` y no escribe nada.
- `--project`: guarda el idioma en `.rapid-os/config.json` del proyecto y conserva el resto del archivo. Necesita un valor y un proyecto Rapid OS (si no, `RAPID1413`).
- `--json`: `{"schema_version": 1, "language", "source", "user_config", "project_config"}`.

`rapid doctor` muestra el idioma que rige (`RAPID910`).

### `rapid inspect-context`
Assemble and preview the legacy v2 composed project context without writing agent files. Read-only.

```bash
rapid inspect-context
rapid inspect-context --summary
rapid inspect-context --json
```

### `rapid scope`
Interactive Spec-Driven Development wizard that generates root `SPECS.md`, `TASKS.md`, and `ACCEPTANCE.md` (with optional registration in `.rapid-os/specs/`). Writes files.

```bash
rapid scope
rapid scope --register
rapid scope --register --spec-id checkout-flow --status ready
```

### `rapid skill`
Manage agent skills from local templates or remote packages (`npx skills add`).

```bash
rapid skill
rapid skill list
rapid skill install <template-name>
rapid skill add <package-ref>
```

### `rapid mcp`
Genera la configuración de servidores MCP (Model Context Protocol) para los editores soportados (`cursor`, `claude`, `vscode`, `antigravity`, `codex`, `opencode`, `pi`) con alcance `project` o `global`. Escribe archivos. Un archivo JSON que ya existe se fusiona servidor por servidor: los servidores que genera Rapid OS reemplazan a los del mismo id y el resto del archivo se conserva (una entrada `codegraph`, tus propios servidores, otras claves). Un servidor que Rapid OS generó antes y ya no genera no se borra. Un archivo que no es un objeto JSON, o cuya lista de servidores no es un objeto, no se toca: el comando lo informa. El archivo anterior queda como `.bak`. Para `codex`, Rapid OS escribe solo su bloque gestionado en `config.toml`. Para `opencode` escribe `opencode.json` (o `~/.config/opencode/opencode.json`) con los servidores bajo `mcp.servers`; si solo existe un `opencode.jsonc` no lo reescribe (se perderían sus comentarios): lo informa con `RAPID1413`, imprime el bloque para pegarlo y no escribe nada. Para `pi` escribe `.pi/mcp.json` (o `~/.pi/agent/mcp.json`) bajo `mcpServers`; Pi lee el del proyecto cuando confías en él.

`--ide` acepta un editor, una lista separada por comas (`--ide claude,cursor`) o `all`: los agentes del proyecto en `tools` de `.rapid-os/config.json` que admiten servidores MCP. Con varios editores no pregunta nada: cada uno usa `--scope`, o sin él su archivo de proyecto (Antigravity, el global). Un editor que no se puede escribir (un alcance que no tiene, un archivo que no se puede fusionar) se informa con su nombre y los demás se escriben igual; el comando termina entonces con código 1. Un editor desconocido, o `all` en un proyecto sin agentes que admitan MCP, es `RAPID1413` y no escribe nada.

El archivo que recibe cada editor:

| `--ide` | `--scope project` | `--scope global` | Clave |
| :-- | :-- | :-- | :-- |
| `codex` | `.codex/config.toml` | `~/.codex/config.toml` | bloques `mcp_servers` |
| `claude` | `.mcp.json` | `~/.claude.json` | `mcpServers` |
| `cursor` | `.cursor/mcp.json` | `~/.cursor/mcp.json` | `mcpServers` |
| `vscode` | `.vscode/mcp.json` | — | `servers` |
| `antigravity` | — | `~/.gemini/config/mcp_config.json` | `mcpServers` |
| `opencode` | `opencode.json` | `~/.config/opencode/opencode.json` | `mcp.servers` |
| `pi` | `.pi/mcp.json` | `~/.pi/agent/mcp.json` | `mcpServers` |

Los servidores: `filesystem` siempre; `postgres`, `supabase` o `firebase` cuando `.rapid-os/standards/topology.md` los nombra; `context7` y `firecrawl` cuando están en `tools`, elegidos con `rapid setup set research-tools`. Las credenciales quedan como marcadores (`YOUR_API_KEY_HERE`, `[PASSWORD]`) que completas a mano: cada una se avisa (`MCP009`, `MCP010`, `MCP011`).

```bash
rapid mcp
rapid mcp --ide all
rapid mcp --ide claude,cursor,codex
rapid mcp --ide claude --scope project
rapid mcp --ide codex --scope project
rapid mcp --ide cursor --scope project
rapid mcp --ide vscode --scope project
rapid mcp --ide antigravity --scope global
rapid mcp --ide opencode --scope project
rapid mcp --ide pi --scope project
```

### `rapid vision`
Copy a UI reference image into `references/`, record its description in `references/VISION_CONTEXT.md`, and regenerate active agent context files. Writes files.

```bash
rapid vision
rapid vision path/to/mockup.png
```

### `rapid deploy`
Rapid OS genera y verifica los artefactos de despliegue; nunca despliega.

`rapid deploy <plataforma>` (o `--target <plataforma>`) imprime la plantilla de despliegue de una plataforma (`aws`, `azure`, `gcp`, `vercel`, `cloudflare`, `netlify`, `firebase-hosting`, `render`, `railway` o `dokploy`, de `templates/deploy/<plataforma>.md`) y el comando que reabre el documento del proyecto, `rapid setup doc deployment --reopen`. Solo lectura: el documento del proyecto es `docs/DEPLOYMENT.md`, el último documento opcional del onboarding. Una plataforma desconocida es `RAPID1413`. Ver la [guía de despliegue](guides/deployment.md).

Las palabras `recommend`, `scaffold` y `verify` son subcomandos del [modo deploy](guides/modes/deploy.md):

- `rapid deploy recommend [--profile prototype|mvp|corporate] [--needs <lista>] [--json]`: solo lectura. Ordena 2-3 opciones de despliegue para el repositorio a partir del perfil (por defecto, el del arquetipo del setup), los stacks y servicios del setup, los hechos del scanner (`vercel.json`, `wrangler.toml`, `Jenkinsfile`, `.gitlab-ci.yml`, `*.tf`… que ya existan) y `templates/deploy/profiles.json`. `--needs` recibe las necesidades del código separadas por comas (`long-running`, `websockets`, `local-files`, `native-modules`) y descarta las plataformas que no las cumplen. Con `prototype`, cada opción dice si cabe entera en capas gratuitas (`free_tier`, de `templates/deploy/free-tiers.json`, con la fuente de cada entrada y la fecha en que se comprobó). El JSON trae también `codegraph` (`cli`, `indexed`, `in_project_rules`). Un perfil o una necesidad desconocidos son `RAPID1449`.
- `rapid deploy scaffold [--json]`: escribe los archivos del `deploy_plan` del run de despliegue activo en su workspace (el worktree, o el proyecto): `infra/terraform/*.tf` y un `<entorno>.tfvars` por entorno, el pipeline (`.github/workflows/rapid-deploy.yml`, `.gitlab-ci.yml` o `Jenkinsfile`, para `aws`, `azure`, `gcp` y `cloudflare`), el `Dockerfile` y `wrangler.toml`. Nunca sobrescribe: un archivo que existe recibe `<archivo>.new` a su lado, y un `Dockerfile` o `wrangler.*` que el proyecto ya tiene se reutiliza. Sin un run activo con `deploy_plan` es `RAPID1447`.
- `rapid deploy verify [--json]`: comprueba esos archivos (todos presentes, ningún `.new` pendiente, ningún `<<MARCADOR>>` fuera de comentarios, ningún secreto en claro, Dockerfile con `USER` sin privilegios y `HEALTHCHECK`, acciones del workflow fijadas por SHA, aprobación manual antes de `production`, TOML válido) y, si están en el `PATH`, ejecuta `terraform fmt -check`, `terraform init -backend=false`, `terraform validate`, `docker build`, `actionlint` y `npx wrangler deploy --dry-run`. Una herramienta que falta queda `SKIPPED` con el aviso `RAPID1448`, y también `docker build` cuando el daemon no responde o usa contenedores Windows; cualquier `FAIL` sale con 1 y `RAPID1446`. Nunca ejecuta `terraform plan` ni `apply`: imprime el comando del plan para la persona. `gate.deploy-verification` solo cuenta `rapid check --gate gate.deploy-verification -- rapid deploy verify`.

```bash
rapid deploy --target railway
rapid deploy recommend --profile prototype --json
rapid deploy scaffold
rapid check --gate gate.deploy-verification -- rapid deploy verify
```

### `rapid refine` & `rapid prompt`
Generate structured prompts for refining rule files (`rapid refine <file>`) or assembling a quick context prompt (`rapid prompt`, legacy alias). Read-only output to terminal.

```bash
rapid refine .rapid-os/standards/business.md
rapid prompt
```

---

## Context Compiler (`rapid context`)

Compile task-relevant, budgeted context (`CompiledContext`, `schema_version = 1`) in read-only mode. Both `rapid context` and `rapid context compile` are supported.

```bash
rapid context
rapid context compile --mode feature --harness codex --objective "Implement billing webhook"
rapid context --spec billing-webhook --harness my-company-agent
rapid context --mode hardening --manifest
rapid context --mode general --json
```

Options:
- `[compile]`: Optional positional action alias.
- `--mode {feature,bugfix,refactor,hardening,research,general}`
- `--harness <harness-id>`: Any valid harness ID (`^[a-z0-9][a-z0-9-]{0,62}$`, e.g. `codex`, `claude`, `cursor`, `vscode`, `antigravity`, `opencode`, `pi`, or custom IDs).
- `--objective <text>`
- `--spec <spec-id>` / `--spec-revision <n>`: Load a `ready` spec from `.rapid-os/specs/<spec-id>/` (suppresses root `SPECS.md`/`TASKS.md`/`ACCEPTANCE.md`).
- `--path <relative-path>` (repeatable)
- `--tag <tag>` (repeatable)
- `--constraint <constraint>` (repeatable)
- `--max-chars <n>`: a fixed budget. Without it, `--spec` gets the budget of a run: what the essential sources take (constraints, spec, acceptance criteria, tasks, tech stack, security rules) times 1.2, between 2,000 and 400,000 characters; the manifest records `essential_chars` and `budget_margin`. Otherwise, 24,000.
- `--manifest`: Render human-readable selection/skip/conflict manifest.
- `--json`: Emit pure `CompiledContext` JSON (`schema_version = 1`) on `stdout`.

---

## Spec Registry (`rapid spec`)

Manage immutable, multi-spec revisions in `.rapid-os/specs/<spec-id>/`.

- **Read-only subcommands**: `list`, `show`
- **State-writing subcommands**: `create`, `revise`, `status`, `export-legacy`

```bash
rapid spec create --title "Checkout Flow" --mode feature --objective "Enable Stripe checkout" --scope "API" --acceptance "Webhook verified" --task "Add endpoint" --status ready [--json]
rapid spec list [--status {draft,ready,archived}] [--json]
rapid spec show <spec-id> [--revision <n>] [--json]
rapid spec revise <spec-id> --task "Add idempotency key" [--json]
rapid spec status <spec-id> {draft,ready,archived} [--json]
rapid spec export-legacy <spec-id> [--revision <n>]
```

Authoring flags of `create` and `revise` (list fields can be repeated): `--title`, `--mode`, `--objective` (`--business-objective`), `--problem` (`--problem-statement`), `--scope`, `--out-of-scope`, `--actor` (`--actors-users`), `--main-flow` (`--flow`), `--edge-case`, `--business-rule` (`--rule`), `--technical-constraint` (`--constraint`), `--affected-path`, `--data-impact`, `--acceptance` (`--acceptance-criteria`), `--testing` (`--testing-strategy`), `--task` (`--implementation-task`) and `--tag`, and `--root-cause-json '<JSON object>'` (the `root_cause` of a bugfix spec) and `--deploy-plan-json '<JSON object>'` (the `deploy_plan` of a deploy spec). `create` also takes `--id`, `--status` and `--export-legacy`.

Para una funcionalidad, pasa `--design-rule-json` una vez por cada regla en JSON a `rapid spec create` o `rapid spec revise`. Consulta ejemplos con `rapid arch rules`.

---

## Execution Policy & Run Registry (`rapid policy` & `rapid run`)

Evaluate execution contracts (`ExecutionContract`, `schema_version = 1`) and track append-only run states in `.rapid-os/runs/<run-id>/`.

### `rapid policy`
- `rapid policy show [--json]`: Display active execution policy (`default` or `.rapid-os/policy.json`). Read-only.
- `rapid policy init [--json]`: Write default `.rapid-os/policy.json` (fails with `RAPID1005` if it already exists). Writes files.

### `rapid run`
- **Read-only subcommands**: `list`, `show`
- **State-writing subcommands**: `create`, `status`, `task`, `gate`

```bash
rapid run create --spec <spec-id> [--spec-revision <n>] [--id <run-id>] [--harness <harness-id>] [--classification {spike,bounded,architectural}] [--risk {low,medium,high,critical}] [--json]
rapid run list [--status {prepared,active,blocked,finished,failed,cancelled}] [--json]
rapid run show <run-id> [--state-revision <n>] [--json]
rapid run status <run-id> {active,blocked,finished,failed,cancelled} [--reason "..."] [--json]
rapid run task <run-id> <task-id> {in_progress,done,blocked,skipped} [--reason "..."] [--json]
rapid run gate <run-id> <gate-id> {acknowledged,waived,acknowledge,waive} [--reason "..."] [--json]
```

> **CLI Flag Conventions (`run_id` vs `--run`)**: Within `rapid run`, `<run-id>` is a positional argument (`rapid run show <run-id>`) because `Run` is the primary resource of that command group. In cross-domain commands that evaluate or attach records to a run (`rapid harness resolve --run <run-id>`, `rapid evidence ... --run <run-id>`, `rapid eval ... --run <run-id>`), `--run <run-id>` is passed as a named flag.

---

## Harness Capability Registry (`rapid harness`)

Inspect declarative harness capability profiles (`HarnessProfile`, `schema_version = 1`), initialize project profile overrides in `.rapid-os/harnesses/<id>.json`, lock active profiles in `.rapid-os/capabilities.lock`, and resolve run contracts against harness capabilities (`CapabilityResolution`, `schema_version = 1`).

- **Read-only subcommands**: `list`, `show`, `resolve`
- **State-writing subcommands**: `init`, `lock`

> **Product Truth**: A capability declaration states what a harness is expected to support; it does not execute the harness or prove that the capability was exercised at runtime.

```bash
rapid harness list [--json]
rapid harness show <harness-id> [--json]
rapid harness init <harness-id> [--json]
rapid harness lock [--json]
rapid harness resolve --run <run-id> [--locked] [--require <capability-id>] [--require-compatible] [--json]
```

Options for `rapid harness resolve`:
- `--run <run-id>`: Required run identifier whose `ExecutionContract` is evaluated (`profile.id == contract.harness`).
- `--locked`: Resolve against `.rapid-os/capabilities.lock` instead of live profiles (`RAPID1111` if missing or invalid).
- `--require <capability-id>`: Repeatable extra canonical capability requirement (`source="cli.require"`, additive only).
- `--require-compatible`: Gate mode — exits `0` only when `status == "compatible"`, and exits `1` with `RAPID1110` when `status` is `incompatible` or `unresolved`.
- `--json`: Emit pure `CapabilityResolution` JSON (`schema_version = 1`) on `stdout`.

---

## Evidence Engine (`rapid evidence`)

Ingest, inspect, and verify append-only, immutable execution evidence (`RunEvidence`, `schema_version = 1`: `id`, `run_id`, `contract_digest`, `state_revision`, `state_digest`, `kind`, `producer`, `summary`, `task_ids`, `gate_ids`, `capability_ids`, `payload`, `artifacts`, `content_digest` — contains no wall-clock timestamps) and copied SHA-256-verified artifacts (`EvidenceArtifact`: `path`, `sha256`, `size_bytes`) under `.rapid-os/evidence/<run-id>/`.

Sin `--run`, `eval show`, `evidence list` y `evidence verify` usan el run activo o, si no hay, el último cerrado, y la salida de texto empieza con `Run: <id>` (la salida JSON ya trae `run_id`). Sin runs fallan con `RAPID1221` (`eval show`) o `RAPID1202` (`evidence`). En los demás subcomandos `--run` sigue siendo obligatorio.

- **Read-only subcommands**: `list`, `show`, `verify`
- **State-writing subcommand**: `add`

> **Product Truth**: Evidence authenticity is local integrity verification (`content_digest`, artifact `sha256` and `size_bytes`, sequence continuity `E001..E00N`, and Run/Contract/`RunState` binding), not cryptographic external attestation. Adding evidence never mutates `.rapid-os/runs/<run-id>/`.

```bash
rapid evidence list [--run <run-id>] [--json]
rapid evidence show --run <run-id> <evidence-id> [--json]
rapid evidence add --run <run-id> --input <file> [--json]
rapid evidence verify [--run <run-id>] [--json]
```

`rapid evidence add` registra evidencia producida fuera de Rapid OS (`harness:<id>`, `ci:<nombre>`, `external:<nombre>`). Rechaza con `RAPID1430` los productores reservados a Rapid OS (`rapid:check`, `rapid:start`, `rapid:finish`, `rapid:attach`, cualquier `rapid:*`), un `review` con producer `user` (solo lo escribe `rapid approve`) y los campos de review `via`, `tree` y `accepts`. Al leer el registro se siguen aceptando todos. En el ruleset 3, la evidencia añadida así nunca satisface un gate de tests (`gate.tests`, `gate.baseline`) ni un gate humano.

---

## Behavioral Evals (`rapid eval`)

Run deterministic, offline behavioral evaluations (`BehavioralEvaluator` → `EvaluationReport`, `schema_version = 1`, `EvaluationVerdict`: `pass`, `pass_with_waivers`, `fail`, `unverified`) over an `ExecutionContract`, `RunState`, `RunEvidence[]`, `BehavioralRuleset` (versiones 1 a 7), and `extra_capability_ids`, and inspect append-only evaluation reports under `.rapid-os/evals/<run-id>/reports/`.

- **Read-only by default**: `list`, `show`, and `run` (unless `--write` is passed)
- **State-writing**: `run --write`

> **Product Truth**: `GateDisposition.ACKNOWLEDGED` is a declaration, not proof (`UNVERIFIED` without qualifying evidence). `EvaluationVerdict.PASS` means the configured Phase 6 evidence rules are satisfied by the exact recorded evidence set; it does not mathematically prove the software has zero bugs or that requirements are complete. Every persisted `EvaluationReport` undergoes mandatory semantic replay via `BehavioralEvaluator` when loaded or validated (`RAPID1223` on any discrepancy).

```bash
rapid eval run --run <run-id> [--ruleset {1,2,3,4,5,6,7}] [--require <capability-id>] [--write] [--require-pass] [--json]
rapid eval list --run <run-id> [--json]
rapid eval show [--run <run-id>] [--revision <n>] [--json]
```

Options for `run`:
- `--ruleset {1,2,3,4,5,6,7}`: versión del ruleset con la que evaluar (por defecto, la del run: `7` para los runs creados con esta versión, `6` para los de 3.9 a 3.12, `5` para los de 3.8, `4` para los de 3.5 a 3.7, `3` para los de 3.2 a 3.4, `2` para los anteriores). Un informe guardado se reproduce siempre con el ruleset que declara.
- `--require <capability-id>`: Extra additive canonical capability ID to evaluate (repeatable).
- `--write`: Persist append-only EvaluationReport snapshot.
- `--require-pass`: Exit non-zero unless verdict is `pass` or `pass_with_waivers`.
- `--json`: Emit pure EvaluationReport JSON.

---

## Check & Verification (`rapid check`)

Execute direct argv commands without shell, capture combined output into `.rapid-os/scratch/checks/<run-id>/<n>.log`, parse test outcomes (unittest/pytest), and register append-only `RunEvidence` on success (`exit_code == 0` for `expect=pass`, or failing exit/counts for `expect=fail`).

```bash
rapid check [--task <task-id>] [--gate <gate-id>] [--kind {test,command}] [--expect {pass,fail}] [--json] [-- <argv...>]
rapid check --gate {gate.tests,gate.baseline} --accept-test-command <motivo> [--reviewer <nombre>] -- <argv...>
rapid check --gate gate.tests --accept-weak-tests <motivo> [--reviewer <nombre>]
```

**Cómo se verifica un gate de tests.** El comando de test lo ejecuta Rapid OS. Sin `-- <argv...>`, `rapid check` ejecuta el `test_command` de `.rapid-os/config.json` (el argv que guardó `rapid setup set test-command`, sin shell), así que `rapid check --gate gate.tests` no necesita citar nada en la terminal del agente, tampoco en PowerShell. `rapid next` propone exactamente eso en `verify` y `run_baseline` (`rapid check --gate gate.tests`, `rapid check --gate gate.baseline`, `rapid check --task T00N`, `rapid check --expect fail --task T001`), y los shortcuts le dicen al agente que corra los tests con `rapid check` sin comando. Sin `test_command`, `rapid check` sin argv falla con `RAPID1301`.

Solo el comando configurado satisface `gate.tests` o `gate.baseline`. Un check ligado a uno de ellos (con `--gate`, o por la asociación por defecto cuando todas las tareas terminaron) cuyo argv no es exactamente `test_command` se registra como un check normal, sin ese gate, y `rapid check` lo dice con `RAPID1440` y el comando que hay que ejecutar (`rapid check --gate gate.tests`). Sale con 1 cuando el gate se pidió con `--gate` y con 0 con la asociación por defecto. Un resumen impreso (`python -c "print('31 passed')"`) o un script fuera del proyecto ya no satisfacen el gate. Un check ligado solo a una tarea puede usar otro comando (una ejecución acotada); nunca satisface un gate de tests.

Aceptar otro comando es decisión de la persona. `--accept-test-command <motivo>` funciona como `rapid finish --accept-test-command`: exige una terminal interactiva fuera de cualquier agente (`RAPID1310`), muestra el comando configurado, el que se ejecutaría y los archivos que recibe como argumento, y pregunta `¿Aceptas el comando de tests? [s/N]` antes de ejecutar nada. Con `s`, la evidencia queda ligada al gate y guarda `accepted` (`reviewer`, de `--reviewer` o `git config user.name`, el motivo y `via: rapid:check`), `argv` (cada argumento que es un archivo se escribe como ruta relativa al proyecto, o `<external>/<nombre>` fuera de él) y `argv_files` (el SHA-256 de cada uno de esos archivos al empezar el check). La salida tiene que traer igualmente un resumen de tests que Rapid OS pueda contar (si no, `RAPID1432`). En un refactor, un check de tests con otro comando que la baseline sigue necesitando `rapid finish --accept-test-command` (`RAPID1435`).

**Fuerza de los tests (ruleset 5; los tests debilitados bloquean desde el ruleset 6; evasiones estáticas, tautologías, fallos de carga sin aserciones, atribución por caso de criterios y avisos por reversión selectiva de archivos desde el ruleset 7).** En un run de `feature`, `bugfix` o `hardening`, cuando pasa el check del gate de tests, Rapid OS además ejecuta los archivos de test nuevos o cambiados del run sobre el commit en el que empezó (un worktree temporal de git, que siempre se borra) y registra una evidencia `tests_strength` (`command_result`, con el log como artefacto): cada archivo de test falla allí o es hueco, los tests que ya existían se comparan test por test con el inicio (aserciones perdidas, comentadas, `return` temprano, tautologías, tests quitados, skips nuevos, archivos borrados), cada criterio de aceptación (`AC1`, `AC2`... por posición) se comprueba por caso de test cuando el runner nombra casos, y en runs que modifican entre 2 y 8 archivos de producción una reversión selectiva por archivo marca con `[!]` los archivos de producción sin cobertura (aviso no bloqueante). `rapid check` imprime el resultado y sigue saliendo con 0; cuando los tests no demuestran el cambio, imprime `RAPID1467` como aviso y `rapid next` queda bloqueado hasta que lo demuestren. `--accept-weak-tests <motivo>` permite a la persona aceptarlos como están: una terminal interactiva fuera de cualquier agente (`RAPID1310`), un motivo de al menos 10 caracteres, el bloque a la vista y `¿Aceptas los tests como están? [s/N]`; con `s`, una evidencia `review` (`via: rapid:check`, `accepts: test_strength`). `rapid status` muestra el último resultado (`run.test_strength` con `--json`). Ver [Fuerza de los tests](guides/test-strength.md).

Options:
- `--task <task-id>`: Bind recorded evidence to a task (e.g. `T001`).
- `--gate <gate-id>`: Bind recorded evidence to a gate (e.g. `gate.baseline`, `gate.tests`).
- `--kind {test,command}`: Explicitly choose `test_result` or `command_result` evidence kind (inferred from argv if omitted). `--kind test` no basta para que un comando cuente como ejecución de tests: si la salida no tiene resumen de tests y el argv no es exactamente `test_command`, se registra como `command_result` y `rapid check` lo dice (`RAPID1432`).
- `--expect {pass,fail}`: Expected outcome of the check (defaults to `pass`). If `fail`, evidence with `expectation="fail"` is registered only when the check fails (e.g. reproducing a defect before a fix).
- Un check ligado a una tarea de un modo que necesita tests (todos menos `research`), o a un gate de tests con el comando configurado o uno aceptado, se registra como `test_result` con su conteo cuando la salida tiene un resumen de pytest, unittest, vitest, jest, `cargo test` o `go test -v`, aunque su argv no sea exactamente `test_command` (`pytest -q` lanzado con `uv run` sigue siendo `pytest`). `--kind command` keeps it a plain `command_result`. `rapid check` always prints `Tests: N passed, M failed, K skipped` for a test run, and when a check that should be a test run has no readable summary it says so (`No se pudo leer un conteo de tests...`): its evidence has no count. `go test` without `-v` prints no per-test counts.
- Comandos de test con varios ejecutores (H-66). Cuando `test_command` es el comando combinado que Rapid OS construye para un backend y un frontend (`rapid setup set test-command --recommended` con dos componentes), `rapid check` ejecuta cada componente por separado, en orden y todos (código 1 si alguno falla), suma sus conteos y guarda el desglose en la evidencia como `components` (`command`, `exit_code`, `passed`, `failed`, `skipped` y `counted` de cada uno); el log tiene una sección por componente y la salida muestra una línea por componente bajo `Tests:`. Con cualquier otro comando, el parser suma un resumen por cada ejecutor que reconoce (pytest, unittest, vitest, jest, karma/jasmine, `go test -v`, `cargo test`) y los guarda en `components` (`runner`, `passed`, `failed`, `skipped`) cuando hay más de uno. Con un solo ejecutor cuenta igual que antes. Así un refactor compara la suite completa con su baseline, no solo el último resumen de la salida.
- Cada ejecución de tests guarda `counted` (su salida tenía un resumen de tests que se contó), `test_command` (su argv era exactamente `test_command`) y `argv_digest` (el SHA-256 de su argv exacto, que `rapid finish` compara entre la baseline y el último check de tests para `RAPID1435`, también cuando el comando es demasiado largo para guardarse como `command`). En el ruleset 3, un gate de tests (`gate.tests`, `gate.baseline`) solo lo satisface evidencia producida por `rapid:check` con `counted` o `test_command` en true, al menos un test ejecutado (`passed + failed > 0` cuando hay conteo) y `tree`; si no, su aserción queda `unverified` y `rapid next` devuelve `verify` con el motivo (`RAPID1432`) y el comando correcto en lugar de pedir la aprobación. En un run de ruleset 3, una última evidencia de tests sin árbol legible cuenta como código no verificado (`RAPID1434`).
- Each test run keeps its `command` in the evidence payload (optional), and every check keeps `tree`: the digest of the working tree when it ended (the files that differ from `HEAD`, tracked or not, with their hashes; `.rapid-os/` and tool artifacts left out; the map is in `.rapid-os/scratch/trees/`). `rapid next` before asking for approval, `rapid approve` and `rapid finish` compare the tree with the one the last `gate.tests` check saw: if it changed (a test deleted, a file edited), `rapid next` returns `verify` with the new check, `approve` and `finish` refuse with `RAPID1423`, and all of them name the changed files. Rejecting a gate does not need a new check. A check that predates the fingerprint, no `gate.tests` check, or a folder git cannot read are not judged.
- `--json`: Output execution and recorded evidence details as JSON.
- The executable of the argv is resolved with the `PATH` and `PATHEXT` before it runs (`pnpm`, `npm`, `yarn` are `.cmd` shims on Windows and `subprocess` does not find them without a shell); the argv compared with `test_command` and recorded in the evidence is the one that was typed.
- `-- <argv...>`: Vector of command arguments to run directly without shell.
- The output of the command is read as UTF-8 whatever the console code page is (a byte that is not UTF-8 becomes `�`), so the `✓`, `⎯` and `❯` of Vitest reach the log and the test summary is counted on Windows without `PYTHONUTF8=1`. The same goes for the output of git and of `packwerk check` that Rapid OS reads.

---

## Task Lifecycle Management (`rapid task`)

Manage and transition tasks for the active run session (`.rapid-os/session.json`).

```bash
rapid task start [<task-id>] [--reason <text>] [--json]
rapid task done [<task-id>] [--reason <text>] [--no-check] [--accept-reproduction] [--json]
rapid task skip <task-id> --reason <text> [--json]
```

Subcommands:
- `start`: Mark a task as `in_progress`. If `<task-id>` is omitted, transitions the first `pending` task.
- `done`: Mark a task as `done`. Runs verification tests (`test_command`) and records evidence unless `--no-check` is provided. En un run `research` nunca los ejecuta: sin la bandera se comporta como con `--no-check` y lo dice en una línea, y la evidencia de `rapid check` de la tarea cuenta como siempre. If `<task-id>` is omitted, resolves the current `in_progress` task (`RAPID1306` if none or ambiguous). In a `bugfix` run, closing the fix task (the one right after the reproduction task) always runs the tests (`--no-check` does not skip them) and then runs `test_command` (as `rapid check --gate gate.tests` does: same argv, no shell, a combined command one component at a time) in a temporary git worktree with the tree of the run's baseline plus the test files the run added or changed (dependency folders `node_modules`, `.venv`, `venv` linked, `.env` copied; the worktree is always removed). It holds only when the run's tests make more tests fail there than the run's own baseline evidence counted (or, without a count, a run of that tree without them), adding one summary per runner, and, when the runner names the failed tests, one of them is in the run's test files; the exit code alone never proves it. Then `reproduction_holds` evidence (`command_result`) is linked to the task. Otherwise the task stays open with `RAPID1439` and the log. When the output has no test summary to count, or one component of a combined command gave none (inconclusive), only the person can close it: `--accept-reproduction` with `--reason`, in their own terminal (TTY, `[s/N]`, refused from an agent session or ancestor with `RAPID1310`), recorded as `review` evidence (`accepts: reproduction_inconclusive`) shown by the hand-over and `rapid eval show`. A run started without a commit has no baseline tree: a warning, and the task closes.
- `skip`: Skip a task with a mandatory `--reason` (`RAPID1306` if reason omitted).

**Reglas de diseño obligatorias.** Si el contrato contiene `design_rules`, cada `rapid task done`
verifica las reglas fijadas al iniciar el trabajo sobre el árbol de la ejecución. Una infracción
deja la tarea abierta. Usa `rapid task done T001 --json` para obtener los diagnósticos estructurados.
El comando de bajo nivel `rapid run task … done` no permite cerrar una tarea protegida.
`--no-check` conserva las comprobaciones estructurales y las pruebas de pytest obligatorias.
La tarea de corrección de un bugfix sigue ejecutando la suite completa.
Consulta [las reglas de diseño al cerrar tareas](./concepts/architecture.md#reglas-de-diseño-al-cerrar-tareas).

---

## Intent & Workflow Layer (`rapid start`, `rapid next`, `rapid finish`, `rapid approve`, `rapid attach`, `rapid hook`, `rapid status`, `rapid abort`)

Manage end-to-end intent porcelain sessions (`.rapid-os/session.json`).

### `rapid start`
Initialize or resume a governed intent workflow session. Mode is mandatory when creating a new run, and optional when `--resume` is passed (loaded from `.rapid-os/session.json`).

```bash
rapid start [{feature,bugfix,refactor,hardening,research,deploy}] [<objective>] [--spec-file <path>|-] [--spec <id>] [--harness <harness-id>] [--resume] [--worktree] [--from-exploration <id>] [--json]
```

A new run needs a git repository, because Rapid OS observes the run's changes with git: in a folder that is not a work tree (or without git installed) `rapid start` fails first with `RAPID1416` (before the empty-repository refusal) and writes nothing to `.rapid-os/runs` or `session.json`. `rapid setup finish` and `rapid init` create the repository, so this only happens in a folder where it was removed.

Each mode has its own playbook in `templates/modes/` (`spec_template` and per-action instructions):

| Mode | Behavior |
| :--- | :--- |
| `feature` | Default loop: baseline, tasks, verification, human gate. |
| `bugfix` | The spec requires `root_cause` (`file` that exists in the repository, `symbol` or `line`, `how_found`, `explanation`); without it, or with a missing file, `rapid start bugfix` fails with `RAPID1438` naming what is missing. The baseline is taken at `start`, before the reproduction test exists. The template's tasks: locate the cause, reproduce it with a red test that runs that code, fix it, verify. While the reproduction task (the one whose description says it reproduces; `T001` in older specs) is `in_progress` without a passing `reproduction.<task>` assertion, `rapid next` proposes `rapid check --expect fail --task <task>` (it runs `test_command`); once the failure is recorded it proposes `rapid task done <task> --no-check` (the suite is red by design). Closing the next task (the fix) also checks the reproduction on the baseline tree (see `rapid task done`). In `await_human_approval`, `rapid next` shows the cause, the diff lines at its file and, apart, the additional defenses (`action.bugfix` in JSON), and warns `el arreglo no toca la causa declarada` when the diff does not touch the `root_cause` file. |
| `refactor` | The baseline is mandatory. Once all tasks are terminal, if the latest `test_result` has fewer passed tests than the baseline, `rapid next` returns `blocked` with the difference (a Conductor rule, not an evaluator rule). |
| `hardening` | Risk is `high`, so the contract requires an isolated workspace (see `--worktree`) and a `gate.review`. |
| `research` | Spike: low risk, no baseline and no mandatory tests. Findings are recorded with `rapid attach`. |
| `deploy` | The spec requires `deploy_plan` (profile, platform, IaC, CI, environments, secrets, rollback, smoke check); an invalid plan is `RAPID1445`. `mvp` and `corporate` are risk `high` with an isolated workspace, `prototype` is `medium`; `corporate` adds `gate.security-review`. Every deploy run has `gate.deploy-verification` (not waivable), satisfied only by `rapid deploy verify`. In `await_human_approval`, `rapid next` shows the plan, the commands the person runs (`terraform plan`) and who deploys after the merge (`action.deploy` in JSON). See the [deploy mode](guides/modes/deploy.md). |

A **brand-new repository** (no source code outside `docs/` and hidden folders, and no tests: `pyproject.toml` or `package.json` alone are configuration, not code) changes `rapid start`:

- With no commit in the repository (so no worktree can be created), a run that the policy would isolate (`RAPID1334`) goes in the current workspace instead: the contract records `isolation_waived: "no_commits"` (omitted from every other contract), the human gates (`gate.migration-review`, `gate.security-review`...) stay, `rapid start` notes it and `rapid status --json` shows it. A repository with commits is never waived.
- `feature` adds the scaffold as the first task, `T001: Scaffold mínimo con un test que pase` (the tasks you wrote move down one number so the text keeps matching the contract ids); when the project has no `test_command` the task ends with `Configura el comando con rapid setup set test-command <cmd> antes de cerrarla`, and the contract has **no `gate.baseline`**: there is nothing to take a baseline of. The run starts `active` and `rapid start` reports what changed in the optional top-level `notes[]` of its output (`Nota: ...` in text mode), including the renumbering (`T001→T002, T002→T003`); `rapid next` always gives the run's ids. The scaffold task is closed with a green `rapid check`, and the contract records the reason in the optional field `baseline_waived: "empty_repository"` (also in `rapid status --json` under `run`). The field is omitted from every other contract, so contracts of projects with code or tests are unchanged. `rapid status` and `rapid finish` print `Sin baseline: proyecto nuevo` (on stderr with `finish --json`). With `--spec <id>` the waiver only applies when that spec already starts with the scaffold task.
- `bugfix`, `refactor` and `hardening` fail with `RAPID1413` and write nothing: `No hay código que <arreglar|refactorizar|endurecer>; usa /rapid-feature`. `research` is not affected.
- A repository with code but no tests keeps `gate.baseline`; the `run_baseline` instruction suggests creating a passing test in a task, or using the `research` mode.

Options:
- `--worktree`: When the contract requires `isolated_required`, create a git worktree at `../<repo>-<run-id>` on branch `rapid/<run-id>` from `HEAD`. The ledger (`.rapid-os/`, `session.json`) stays in the main repository; `session.json` stores `workspace_path`, `rapid check`/`rapid task done` run the commands in that directory, `rapid finish` collects the changes from it, and the run records `workspace` evidence with `mode: isolated` (which acknowledges `gate.workspace-isolation`). Without the flag the run stops at `blocked` and `rapid next` proposes `rapid start --resume --worktree`. The flag has no effect when the contract does not require isolation. Uncommitted changes of the main checkout are not part of the worktree (it starts from `HEAD`). `rapid abort` keeps the worktree on disk.
- `--spec-file`: if a spec with the same identity (`id` or title) and the same content already exists (a previous `rapid start` created it and then failed, e.g. `RAPID1004`), it is reused; if the content differs, `rapid start` exits with `RAPID1322` and suggests `rapid start <mode> --spec <id>`.
  - **Input encoding.** Text handed over as data is read as bytes and decoded as UTF-8 (a BOM is accepted), whatever the console code page is: `rapid start <mode> --spec-file -`, `--spec-file <path>`, and `--file -` / `--file <path>` of `rapid setup doc` and `rapid setup stack --custom`. On Windows `sys.stdin` would otherwise read with cp1252 and store `Ã³` for `ó`. Text that is not valid UTF-8 is refused with `RAPID1424` and nothing is stored. A spec whose text already lost characters before Rapid OS read it (a `?` between two letters or opening a word, `creaci?n`, `?xito`: what the Windows PowerShell 5.1 pipe to a native program leaves of accents and `ñ`) is refused with `RAPID1415` by `rapid start <mode> --spec-file`, `rapid spec create` and `rapid spec revise`, whatever field it is in (title, objective, problem, scope, criteria, tasks, findings...); no spec, revision or run is written. In Windows PowerShell write the spec to a temporary UTF-8 file outside `.rapid-os` (`Set-Content -Encoding utf8 $env:TEMP\rapid-spec.json`; the BOM it writes is accepted) and pass `--spec-file <path>`. See [Windows: sending specs and documents](installation/windows.md#text-from-powershell). `rapid doctor` warns with `RAPID1425` when a saved spec or onboarding document already holds UTF-8 read as cp1252 (`Ã¡`, `Ã©`, `Ã³`, `Ã±`...); saved specs are never rewritten (the registry has digests): create a new revision with `rapid spec revise`. `rapid start` (and `rapid doctor`) warn with `RAPID1426` when `test_command` cannot be run — its first element is not on the `PATH` (Windows tries `.cmd` and `.exe` too) nor a file of the project — and propose the stack catalog's command, listing the command of each component and offering `rapid setup set test-command --recommended` (with the onboarding finished it already writes `config.json`).
- `--from-exploration <id>`: start the run from a closed exploration session (`E001`) of an `mvp` or `corporate` project. Without a spec, the `author_spec` action carries `exploration`: the hypothesis, the outcome and the conclusion, the commits of the session's branch, its notes grouped as `decisions`, `learnings`, `dead_ends`, `debt` and `questions`, and a `guidance` for the agent (the branch is a reference, the spec is written from the notes, the dead ends are not repeated). With a spec, the run is created as usual, from `HEAD` of the checkout, and the journal gets a `decision` note that links the run to the exploration. An unknown session, or one still active, is `RAPID1460`; with `--resume` it is `RAPID1413`. In a `corporate` project the person must have sealed the session's notes first (`rapid note seal`): otherwise it is `RAPID1466` and nothing is created.
- **Desde dónde se ejecuta.** `rapid start` se ejecuta desde el checkout de la persona (el checkout principal del repositorio) o desde el worktree del propio run. En cualquier otro worktree enlazado de git (uno cuyo directorio de git no es el común del repositorio), como el que crea un harness para aislar su tarea, sale con 1 y `RAPID1450`, no escribe nada y nombra el checkout principal (primera línea de `git worktree list`) desde el que hay que ejecutarlo. El worktree del run se reconoce como el `workspace_path` del run activo, o como `../<repo>-<run-id>` en la rama `rapid/<run-id>` (por ejemplo, después de `rapid abort`). La comprobación no se hace fuera de git, en los worktrees de un repositorio bare ni cuando git no puede responder.
- `session.json` también registra `start_untracked`: los archivos sin seguimiento que existían antes de `rapid start`, que `rapid finish` no atribuye al run. Y `start_modified`: los archivos con seguimiento que ya estaban modificados antes de `rapid start`, con la huella de su contenido; uno de ellos es cambio del run solo si su contenido cambió desde entonces.

### `rapid next`
Query the deterministic next workflow action without mutating state. When a human review was rejected (`rapid approve --reject`) it returns `blocked` with the command `rapid abort`: the gate stays `FAIL` for that run and a new run is needed. Agents must not run `rapid abort` on their own in that case. That action carries `rejection`: `{gate_ids[], reviewer, reason}`, the text the person wrote with `--reason` (`reviewer` and `reason` are `null` for a review recorded before the reason was kept), and the same text is in `instructions`. `/rapid-next` and the mode shortcuts tell the agent to use it when it opens the new run.

Como `rapid start`, `rapid next` se niega con `RAPID1450` en un worktree enlazado de git que no es el del propio run, y nombra el checkout principal desde el que hay que ejecutarlo.

`rapid finish` cierra la sesión: cuando el run tiene su veredicto borra `.rapid-os/session.json` y las fotos del árbol del run (`.rapid-os/scratch/trees/<run-id>/`), como hace `rapid abort`. El run, su evidencia y su veredicto quedan en el ledger, y `rapid status` lo muestra como último run. Sin sesión, `rapid finish` y `rapid next` responden sobre el último run cuando lo terminó `rapid finish`: un segundo `rapid finish` devuelve el veredicto guardado, y `rapid check` dice que el run ya terminó (`RAPID1342`). Un run abortado no cuenta. Después de `rapid finish`, `rapid next` no se queda en `done` mientras el brief tenga historias abiertas: devuelve `author_spec` con el `seed` de la siguiente historia sin marcar (y una línea en `notes[]` que dice que el run anterior terminó). Devuelve `done` cuando no hay brief o no quedan historias abiertas.

```bash
rapid next [--json]
```

In `await_human_approval` (the story is ready to be handed over), `rapid next` also brings what the person needs to decide:

- `action.acceptance`: the acceptance criteria of the run's spec revision (what its `acceptance.md` lists), `[]` when the spec has none.
- `action.business_rules` (opcional): cuando la revisión de la spec define `business_rules`, se incluyen aquí y se imprimen junto a los criterios de aceptación tanto en `rapid next` como en `rapid approve`.
- `notes[]` (`Nota: ...` en modo texto): avisos para la persona antes de aprobar, como `RAPID1441` (el run no cambió nada, así que `rapid finish` no dará `PASS`) y `RAPID1442` (el cambio no toca ningún `affected_path` de la spec).
- `action.commands[]`: for each pending human gate, `{id, gate_id, command, display, consequence}` with `id` `approve` (`rapid approve <gate>`: approving allows `rapid finish`, once every pending human gate is approved) and `reject` (`rapid approve <gate> --reject --reason "<motivo>"`: the gate stays `FAIL` for this run, and then `rapid abort` and a new run that addresses the reason).

The text output keeps the line `Next: await_human_approval -> rapid approve <gate>` and adds the criteria and both commands with their consequence:

```text
Next: await_human_approval -> rapid approve gate.final-verification
Criterios de aceptación (acceptance.md de la revisión del run):
  - La reserva queda guardada
  - Una fecha pasada se rechaza con un error claro
Aprobar: rapid approve gate.final-verification
  -> Ejecuta `rapid approve gate.final-verification` en tu terminal y responde s: aprobar gate.final-verification permite `rapid finish`.
Rechazar: rapid approve gate.final-verification --reject --reason "<motivo>"
  -> Rechazar deja gate.final-verification en FAIL para este run; después toca `rapid abort` y un run nuevo que atienda el motivo.
```

The work shortcuts review each criterion with its evidence before handing the story over; see [how a story is handed over](./guides/modes/index.md#handing-over-for-approval).

With no active run, `rapid next` (and `rapid start feature` without a spec) returns `author_spec`. When the project has a product brief written by `rapid setup doc brief` (`docs/PRODUCT_BRIEF.md`, with `rapid-doc` frontmatter) that still has open stories, the `feature` action carries an optional `seed` object, omitted otherwise, so the output without a brief is exactly the same as before:

- `seed.source`: the brief (`docs/PRODUCT_BRIEF.md`).
- `seed.confirmed`: `false` while the brief is an unconfirmed draft (an assumption), `true` when a person provided or confirmed it.
- `action.unconfirmed_docs[]` (`rapid next` y `rapid start`, en cualquier acción): `{id, file}` de cada documento del onboarding redactado por el agente que ninguna persona ha confirmado; no aparece si no hay ninguno. La salida de texto lo dice en una línea con `rapid setup doc <id> --confirm`. Los shortcuts de trabajo lo mencionan una vez al empezar el run y preguntan antes de implementar algo que dependa de esos supuestos.
- `seed.stories[]`: `{id, text}` for every unchecked story (`- [ ] H001: ...`) of the stories section, in order. They are all listed, not only the first, so the agent can pick the one that makes sense to start with (for dependencies).
- `seed.business_doc`, `seed.data_model_doc`: `docs/BUSINESS_RULES.md` and `docs/DATA_MODEL.md` when those documents exist, otherwise `null`.

### `rapid finish`
Collect repository changes, evaluate machine gates, and close the run.

```bash
rapid finish [--json] [--no-tick] [--accept-test-command <motivo>] [--reviewer <nombre>]
```

En un run de `feature`, `bugfix`, `refactor` o `hardening` (cualquier ruleset), `rapid finish` no da `PASS` cuando el árbol fuera de `.rapid-os/` no difiere del punto de partida del run (`start_head` más `start_untracked`, y los archivos con seguimiento que ya estaban modificados entonces, `start_modified`, si su contenido no cambió desde entonces). Un run que nunca cambió nada no registra `file_change` y termina `UNVERIFIED`, como antes. Un cambio deshecho después de que un `rapid finish` anterior registrara `file_change` (un archivo refactorizado devuelto a su versión anterior) ya no pasa con esa evidencia: `rapid finish` imprime `RAPID1441`, sale con 1 y deja el run abierto sin veredicto, para que se vuelva a hacer el cambio (o se ejecute `rapid abort`). `rapid next` añade el mismo texto como nota en `await_human_approval`, antes de pedir la aprobación a la persona. Si el run sí cambió archivos pero ninguno está bajo un `affected_path` de su spec (una ruta, un directorio o un glob), `rapid next` (nota) y `rapid finish` (`WARNING RAPID1442` en stderr) avisan; no bloquea. Los runs de `research` no se juzgan, ni un run sin punto de partida en git.

The `file_change` evidence it records (capability `repository.write`) lists the files the run changed in the project: tracked changes since the run started plus new untracked files, without `.rapid-os/` and without tool artifacts (`__pycache__`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `.tox`, `.nox`, `node_modules`, `.venv`, `venv`, `*.pyc`, `*.pyo`, `.coverage*`), even in a project with no `.gitignore`; with no real change no `file_change` is recorded and the verdict is not `pass`.

`rapid finish` ends with `Rapid OS no hace commit: revisa los cambios y haz commit tú` (to stderr with `--json`): Rapid OS never commits, and neither do the shortcuts.

In text mode it prints the report revision and the verdict (`Evaluation report 0001 for run '<run-id>': verdict PASS`). When the verdict is `unverified` and `capability.repository.write.observed` did not pass, it adds one line with the cause, `No se observaron cambios de archivos: la carpeta no es un repositorio git` or `... git funciona pero el run no cambió ningún archivo del proyecto (fuera de .rapid-os/ y de artefactos de herramientas)`; with `--json` the same text is the optional field `unverified_reason` of the report (and goes to stderr). When the run's spec cites a story with the tag `story:<ID>` (for example `story:H002`; the `/rapid-feature` shortcut asks the agent to add it), `finish` also deals with the story in `docs/PRODUCT_BRIEF.md`:

- Verdict `pass`: it ticks the story. Inside the `## Historias` section (or its alias) only the line `- [ ] H002:` becomes `- [x] H002:`; the previous file is copied to `.rapid-os/backups/`, the frontmatter `sha256` follows the new body, `source` and `status` stay (a draft stays a draft) and the agent files are regenerated. It prints `H002 marcada como hecha en docs/PRODUCT_BRIEF.md`. A story that is already ticked or does not exist changes nothing and says so; a brief without `rapid-doc` frontmatter is not touched (`Marca H002 ...` is suggested instead).
- Any other verdict: the brief is not touched and `finish` prints `H002 se marcará cuando el run pase`. `pass_with_waivers` only suggests `Marca H002 como hecha en docs/PRODUCT_BRIEF.md`.
- `--no-tick`: the previous behavior, it only suggests `Marca H002 como hecha en docs/PRODUCT_BRIEF.md` on a passing verdict.

These lines go to stderr with `--json`, so stdout stays the report. Finishing a run that already ended is idempotent and records no new evidence or report: it prints the stored verdict (the latest report) and exits 0 only if that verdict is `pass` or `pass_with_waivers`, otherwise 1; a run that ended without a report (for example `cancelled` or `failed`) prints `already ended (<outcome>)` on stderr and exits 1.

### `rapid approve`
Review a human gate. Without arguments it lists the pending human gates of the active run (read-only; no TTY needed). With a gate id it approves it, or with `--waive` / `--reject` waives or rejects it. Changing a gate requires an interactive terminal (TTY) and cannot be executed inside agent child sessions (`CLAUDE_CODE_CHILD_SESSION == 1`) nor under an agent harness: if any ancestor process is Claude Code (`claude`/`claude.exe`) or Codex (`codex`/`codex.exe`, H-82), it fails with `RAPID1310` even with a TTY and without the session variables (unreadable ancestry never rejects; `rapid doctor` reports it with `RAPID1319`). Without a TTY every case fails with `RAPID1310` (a stdin closed during the confirmation, EOF, is reported the same way).

```bash
rapid approve [--reviewer <name>]
rapid approve <gate-id> [--reviewer <name>]
rapid approve <gate-id> --waive --reason <text> [--reviewer <name>]
rapid approve <gate-id> --reject --reason <text> [--reviewer <name>]
```

Deciding (H-59): before asking, `rapid approve` prints what is being approved: the run, the gate, the acceptance criteria (y las `business_rules`, si las hay) of the run's spec revision, the tasks with their state and evidence, el bloque de fuerza de los tests (incluyendo cualquier archivo de producción sin cobertura `[!]`), and the result of `gate.tests` and `gate.architecture` with their evidence ids. These machine gates are acknowledged by `rapid finish`, so before it a passing one reads `gate.tests PASS (E013), se registra en finish` (approving already requires that check to be on the current code). Then it asks `¿Apruebas <gate-id>? [s/N]`:

- `s`, `si`, `sí`, `y` or `yes` approves.
- Any other answer (`n`, an empty Enter, anything else) changes nothing and exits 1 with `Sin cambios: <gate-id> sigue pendiente (solo «s» aprueba). Si querías rechazarlo: rapid approve <gate-id> --reject --reason "<motivo>"`. `rapid approve` without `--reject` only approves or does nothing: it no longer asks for a reason (H-81: an empty answer followed by a stray `S` once became a rejection with the reason `S`).
- Without a gate id and with exactly one pending human gate (one that was not rejected), that gate is the one decided. With several, or when the caller is not a person at a terminal (an agent, no TTY), it lists them, read-only, as before.

No phrase is typed any more: it did not stop an agent with a pty. The barriers stay: the TTY (`RAPID1310`), the agent ancestry check, the Claude Code hooks, and the reviewer recorded in the review evidence. `rapid finish --merge` and `rapid finish --accept-test-command` ask `[s/N]` in the same way, after saying what will be done, with the same refusals (`RAPID1310` from an agent session or under an agent ancestor; `--merge` without a TTY is `RAPID1341`); Enter or any other answer cancels with exit 1.

Options:
- `--reviewer <name>`: Reviewer recorded in the evidence. Defaults to `git config user.name`; if it is not set, the name is asked on the terminal (`RAPID1331` if left empty).
- `--waive`: Waive a gate instead of approving it. Only gates that the contract marks as waivable (for example `gate.review`) can be waived, and `--reason` is mandatory. It shows the gate, the reason and the consequence (the run's verdict is at best `pass_with_waivers`) and asks `¿Dispensas <gate-id> con el motivo «…»? [s/N]`.
- `--reject`: Record a `review` evidence with outcome `changes_requested`. This leaves the gate in `FAIL` for the rest of that run: `rapid next` returns `blocked` with the command `rapid abort`, and a new run is needed. `--reason` is mandatory. It shows the gate, the reason and the consequence (`FAIL`, `rapid abort` and a new run) and asks `¿Rechazas <gate-id> con el motivo «…»? [s/N]`; any answer but yes changes nothing.
- `--reason <text>`: Reason for `--waive` or `--reject`. `RAPID1333` if it is missing or explains nothing: it needs at least 10 characters that are not only yes/no answers (`S`, `si si si si si`), and nothing changes. Both checks come after the TTY and agent barriers, so an agent always gets `RAPID1310`, with or without a reason. A rejection keeps it in the evidence (`payload.reason`) and `rapid next` hands it to the agent (see `action.rejection`).

Aprobaciones firmadas: en un proyecto `corporate`, y en cualquier proyecto donde la persona ejecutó `rapid signing setup`, el review lleva además `signature` y `signer`. La firma cubre el run, el contrato, el gate, la decisión, el revisor, el motivo, el árbol aprobado y el `evidence_set_digest` de la evidencia anterior. `rapid approve` en un proyecto `corporate` sin la firma configurada falla con `RAPID1453` antes de preguntar nada. `rapid finish` verifica cada firma contra `.rapid-os/allowed_signers` y rechaza con `RAPID1454` la que no verifica (en `corporate`, también una aprobación sin firma). `--waive` no se firma. Ver [Aprobaciones firmadas](./guides/signed-approvals.md).

La aprobación queda como evidencia `review` con producer `user`, `via: rapid:approve` (un campo que `rapid evidence add` no puede poner) y `tree`, la huella del árbol de trabajo aprobado. En el ruleset 3 solo un review así satisface un gate humano, y `rapid finish` se niega a terminar un run cuyo código cambió después (`RAPID1433`); entonces `rapid approve <gate>` vuelve a aprobar el gate reconocido sobre el código actual. `rapid finish` también se niega cuando el último check de tests usó otro comando que la baseline (`RAPID1435`), salvo que la persona lo acepte en su terminal con `--accept-test-command <motivo>`, respondiendo `s` a `¿Aceptas el comando de tests? [s/N]` (las mismas comprobaciones que `rapid approve`, `RAPID1310`); la aceptación queda como evidencia con el motivo. `rapid run gate` no acepta gates humanos (`RAPID1431`).

After the last pending human gate is approved, `rapid approve` prints `Siguiente: rapid finish (o /rapid-next en tu agente). Tras finish el run ya no se puede cancelar.` When the run has a worktree it prints `Siguiente: rapid finish --merge (hace el commit en rapid/<run-id> y el merge tras tu [s/N])` instead, because a plain `rapid finish` leaves the change uncommitted in the worktree (H-88); `/rapid-next` and `/rapid-approve` give the person the same step. Approving, waiving or rejecting a gate that is already decided is `RAPID1332`, and the message says how to take it back: `rapid abort` before `rapid finish`; after `rapid finish`, `git revert` and a new run. The full procedure is in [Undo an approval](./guides/undo-approval.md).

### `rapid attach`
Record a file of the project (or of the run workspace) as `artifact` evidence with producer `rapid:attach`. The evidence is linked to `--task` or, if omitted, to the only `in_progress` task, so it backs the task assertion; research spikes use it instead of tests. Files under `.rapid-os/` cannot be attached.

```bash
rapid attach <path> --label <text> [--task <task-id>]
```

### `rapid hook`
Entry points for the agent hooks. They read the hook JSON that the harness writes on stdin and answer in its format. They are meant to be wired by `rapid shortcuts install --hooks` (or `rapid setup finish`), not typed by hand. They never fail the agent: invalid stdin, a missing project or a corrupt `.rapid-os/` exit 0 with no decision, and the cause is appended to `.rapid-os/scratch/hooks.log`.

```bash
rapid hook stop [--harness <id>]
rapid hook pre-tool [--harness <id>]
```

- `--harness` (default `claude`): the dialect of the input and of the answer.
  - `claude`: `session_id`, `cwd`, `tool_name`, `tool_input` and `stop_hook_active` from `.claude/settings.json`.
  - `cursor`: `beforeShellExecution` (`command`, `cwd`), `preToolUse` (`Shell`, `Write`, `Edit`, `Delete`) and `stop` (`status`, `loop_count`, `conversation_id`, `workspace_roots`) from `.cursor/hooks.json`. A denial is `{"permission": "deny", "agent_message": ...}`; when there is nothing to deny it prints `{"permission": "allow"}`, because Cursor blocks a permission hook whose output is not valid JSON. A stop block is `{"followup_message": ...}`, and only a `completed` turn is continued.
  - `vscode`: the Copilot hooks of `.github/hooks/rapid-os.json`: `preToolUse` (`toolName`, `toolArgs`) denies with a top-level `permissionDecision: "deny"`, and `agentStop` (`stop_hook_active`) blocks with `{"decision": "block", "reason": ...}`. With nothing to decide it prints `{}`.
  - `antigravity`: the `rapid-os` hook of `.agents/hooks.json`: `PreToolUse` (`toolCall.name`, `toolCall.args`: `CommandLine`, `Path`) answers `{"decision": "deny"|"allow", ...}`, and `Stop` (`terminationReason`, `continuationActive`) answers `{"decision": "continue", "reason": ...}` only for a turn that ended with `NO_TOOL_CALL`.
  - `opencode`, `pi`: the payload of the Rapid OS OpenCode plugin and Pi extension, `{"session_id", "cwd", "tool", "args"}` (`stop_hook_active` for `stop`); the answer is `{"deny": true, "reason": ...}`, `{"continue": true, "reason": ...}` or `{}`.
  - `codex`: the Claude Code format, from `.codex/hooks.json`. `apply_patch` is checked through the paths of its `*** Add File:`, `*** Update File:`, `*** Delete File:` and `*** Move to:` lines. When the agent may stop, `stop` prints `{}`, because Codex expects JSON from `Stop`.

- `stop`: blocks the stop (`{"decision": "block", "reason": ...}`) only while `rapid next` proposes `run_baseline`, `activate`, `implement_task`, `verify` or `finish`; the reason is the instructions plus the exact command. It never blocks on `author_spec`, `await_human_approval`, `blocked` (including the `rapid abort` proposed after a rejected review), `done` or when there is no session. After `hooks.max_stop_blocks` consecutive blocks for the same action (default `3`, set in `.rapid-os/config.json` as `{"hooks": {"max_stop_blocks": 3}}`; `0` disables blocking) the agent is allowed to stop; the count lives per session (`session_id`, or Cursor's `conversation_id`) in `.rapid-os/scratch/hooks.json` and restarts when the action (`kind` + `task_id` + `gate_ids`) changes.
- `pre-tool`: denies (`permissionDecision: "deny"`) shell commands (`Bash`, `PowerShell`) that run `rapid approve`, `rapid run gate`, `rapid run status`, `rapid evidence add`, `rapid spec status` or `rapid abort` (also through `python -m rapid_os`, `python rapid.py`, absolute paths, environment prefixes, `;`, `&&`, `||`, `|`, `$(...)`, backticks, shells with `-c`, `script -c`/`su -c` and `find -exec`; `rapid approve --help` is allowed), any command that removes or redefines `CLAUDE_CODE_CHILD_SESSION` or `CLAUDECODE` (`env -u`, `env -i`, `unset`, `VAR=`/`VAR=0` prefixes or `export`, `Remove-Item Env:`), which would lift the guard that makes `rapid approve` refuse to run inside an agent session, and any write inside `.rapid-os/` (`Write`, `Edit`, `MultiEdit`, `NotebookEdit`, or a shell command using `>`, `>>`, `tee`, `cp`, `mv`, `rm`, `sed -i`, ...). `rapid status`, `next`, `check`, `task`, `attach`, `finish` and `start` stay allowed. The detection of shell commands is best-effort: it cannot stop an agent determined to hide a command.
- After `rapid finish`, `pre-tool` also denies `rapid start` in the agent session that worked on the finished run (`RAPID1468`), until a new session (`/clear`, `/new`, a new chat) starts the next run. The session of each run is recorded in `.rapid-os/scratch/session-runs.json`, the mark in `.rapid-os/scratch/fresh-session.json`; `"hooks": {"fresh_session": false}` turns it off.
- Project resolution: from `cwd` upward to the first `.rapid-os/`; inside a worktree created by `rapid start --worktree` the ledger of the main repository is used.

### `rapid pi ui`

Gestiona el [panel de Pi](integrations/pi.md) del proyecto con `rapid pi ui install`, `rapid pi ui status` y `rapid pi ui remove`. Admiten `--json` y `--dry-run`. La instalación también actualiza los archivos gestionados. Un conflicto impide la instalación (código 1). La eliminación conserva los archivos editados. Los hooks y atajos se mantienen intactos.

### `rapid status`

`rapid status --json --full` devuelve una vista de solo lectura para el panel. El esquema 1 incluye versión, idioma, proyecto, sesión, run activo o anterior, revisión de la spec, resúmenes de evidencias, siguiente acción, acciones humanas y diagnósticos. `project.branch` es la rama actual de Git. `run` y `last_run` incluyen modo, agente, riesgo y fuerza de las pruebas, y los resultados de pruebas sus recuentos `passed`, `failed` y `skipped`. Un run terminado conserva su veredicto y su spec, y uno cancelado o fallido los conserva sin veredicto. Consulta `next_action.kind` (incluido `explore`) antes de usar datos de cada modo. Un directorio sin inicializar devuelve `project.initialized=false`. Una lectura fallida o un worktree ajeno (`RAPID1450`) devuelve diagnósticos sin sugerir acciones. La salida anterior sigue disponible sin `--full`.

Consulta `last_run.last_verdict` para conocer el veredicto de la última ejecución cerrada. La acción siguiente ya puede ser `author_spec` para otra historia. El estado `finished` por sí solo no garantiza un resultado satisfactorio. Consulta el [laboratorio de Pi](tutorials/pi-lab.md).

Usa `last_activity` (`run`, `exploration` o null) para elegir la vista. `exploration` identifica la sesión activa y `last_exploration` la última cerrada. Para la exploración mostrada, `exploration_workspace` indica la rama y su disponibilidad. `exploration_journal` incluye `session_id`, `total`, `counts`, `conclusion_id` y las últimas 50 entradas verificadas. Los totales cuentan la conclusión una sola vez. La ejecución anterior puede seguir en `last_run`. `rapid next` mantiene su comportamiento.

Display active session, run state, tasks, gates, and last evaluation verdict.

```bash
rapid status [--json]
```

The task list is the progress of the story: one line per task with its state and the evidence ids that back it, then the gates with theirs. The checkboxes of the spec's `tasks.md` are the plan, not the progress (a revision is immutable), so they stay `[ ]`; new revisions say so under the title (`El estado de cada tarea vive en el run: rapid status`), and revisions stored before keep their `tasks.md` and digests.

```text
Session Run:   reservas-r1-run-001 (active, s7)
Mode/Harness:  feature / codex
Tasks:         2/4 terminal
  T001 [done] Crear el modelo de reserva  (evidencia: E003)
  T002 [skipped] Documentar la API
  T003 [in_progress] Validar que la fecha de la reserva no esté en el pasado y que el taller…
  T004 [pending · última evidencia: FAIL (esperado)] Publicar el endpoint  (evidencia: E005)
Gates:
  gate.baseline [pass]  (evidencia: E002)
  gate.tests [pending · última evidencia: PASS]  (evidencia: E004)
  gate.final-verification [pending]
```

- A title longer than 72 characters is cut with `…`; the `T002:` prefix is not repeated.
- A gate's state is `pending` until it is acknowledged, then what the evaluator says (`pass`, `fail`, `unverified`, `waived`); a human gate rejected with `rapid approve <gate> --reject` is `fail`. A pending task or gate that already has evidence also shows the result of its last one (`pending · última evidencia: PASS`, `FAIL` or `FAIL (esperado)`), so `pending` is not read as "not done"; in `--json`, `last_evidence_result` (`PASS`, `FAIL`, `FAIL (expected)` or `null`) and `last_evidence_id` on each pending task and gate.
- `--json`: each entry of `run.tasks` keeps `id`, `description`, `status` and `reason`, and adds `title` and `evidence_ids`; each entry of `run.gates` adds `status` and `evidence_ids` to its `disposition`.
- With no active run, the last run (the one whose state was written last) is listed under `Last Run:`; in `--json`, `run` stays `null` and the same list goes in `last_run` (`run_id`, `status`, `tasks`, `gates`).
- Evidence that cannot be read does not stop the list: the tasks and gates are shown and a `WARNING` (`evidence_error` in JSON) says why.

### `rapid abort`
Cancel the active run and remove the session file.

El worktree de un run se queda en disco: el mensaje da `git worktree remove "<worktree>"` y avisa de que `--force` borra el trabajo del run que no está integrado (H-83).

Sobre un run que ya terminó (`rapid finish` le dio un veredicto) no queda sesión que abortar desde la 3.3.2, y `rapid abort` responde `RAPID1307`. Con una sesión que dejó una versión anterior, `rapid abort` no cancela nada: solo limpia la sesión y dice `El run '<run-id>' ya terminó con <veredicto>; solo se limpió la sesión (no se canceló nada)`, con el camino para deshacerlo: `git revert` de sus commits y un run nuevo; ver [Deshacer una aprobación](./guides/undo-approval.md) (H-85).

```bash
rapid abort [--reason <text>]
```

---

## Journal (`rapid note`)

Record what you decide and learn while you build, in any archetype. The agent runs it (the hooks do not deny it); nobody writes the journal by hand. See [Prototypes and hackathons](./guides/prototype.md).

```bash
rapid note <decision|learning|dead-end|debt|question> "<text>" [--file <path>]... [--json]
rapid note list [--kind <kind>] [--session <id>] [--json]
rapid note seal [--json]
```

- Una nota registra una línea de hasta 2000 caracteres, hora UTC, `HEAD`, autor (`RAPID_HARNESS`, agente detectado o `person`) y archivos modificados desde la nota anterior. Incluye archivos sin seguimiento y excluye los registros de Rapid. Usa `--file` para añadir una ruta.
- `.rapid-os/journal/entries.jsonl` guarda las entradas numeradas (`N001`, `N002`…) con `content_digest` y `previous_digest`. Rapid las agrupa por sesión y tipo en `JOURNAL.md`. Incluye las entradas y el archivo generado en el mismo commit.
- Durante una ejecución, `session_id` la identifica. El commit y los archivos proceden de su worktree si lo hay. Consulta `rapid note list --session <run-id>`. Añadir una nota por sí solo no exige repetir la verificación ni la aprobación y permite `rapid finish --merge`.
- Si el proyecto tiene su propio `JOURNAL.md` o editaste el contenido generado, Rapid conserva el archivo y te avisa. La nota queda en el registro de entradas. Cambiar el diario del proyecto después de aprobar bloquea `rapid finish` hasta volver a verificar los cambios.
- `RAPID1413` for an unknown kind or an empty text. `RAPID1459` when an entry was changed, removed or inserted: `rapid note` refuses to extend a broken journal, and `rapid validate` and `rapid doctor` report it as an error. `RAPID907` outside a Rapid OS project.
- `list` prints the notes, filtered by kind or session; `--json` gives `{"schema_version": 1, "entries": [...]}`.
- `seal` is for the person, in their own terminal (`RAPID1310` from an agent or without a TTY; the hooks deny it). It signs the `content_digest` of the last note with the SSH key of `rapid signing setup` (`ssh-keygen -Y sign`, namespace `rapid-os-journal`), so it vouches for every note up to it, and appends the seal to `.rapid-os/journal/seals.jsonl`; the notes do not change. Commit it with the journal. Without signing set up, or without ssh-keygen, it is `RAPID1453`; a journal without notes, or already sealed up to its last note, `RAPID1413`. `rapid prototype graduate` seals the journal on its own when signing is set up.
- `rapid validate` and `rapid doctor` check every seal against the journal and the keys of `.rapid-os/allowed_signers`: a seal whose note was changed or removed, or whose signature does not verify, is `RAPID1465` (ERROR). In a `corporate` project, a closed exploration whose notes no seal covers is `RAPID1466` (WARNING).

## Prototype (`rapid prototype`)

What a prototype leaves behind. See [Prototypes and hackathons](./guides/prototype.md).

```bash
rapid prototype summary [--out DEMO.md] [--session E001] [--json]
rapid prototype graduate
```

- `summary` writes `DEMO.md` (or `--out`, a path inside the project; a previous copy is kept as `.bak`). The file is deterministic, built from the exploration sessions, the journal and `git log` since the first session:
  - hypotheses and outcomes;
  - what was built (commits and files);
  - decisions, learnings, dead ends, debt and open questions;
  - next steps.

  The agent may polish its wording for a demo, never its facts. `--session` limits it to one session (`RAPID1460` for an unknown one). The agent may run it.
- `graduate` moves a prototype to `mvp`. Only the person runs it, in their own terminal: from an agent session or without a TTY it fails with `RAPID1310`, and the hooks deny it to the agent. It asks `[s/N]`, and with no exploration session active (`RAPID1460`) and a sound journal (`RAPID1459`) it:
  - keeps the layered architecture (`architecture_style: layered` in `setup.json`), now checked by `gate.architecture` in every run;
  - regenerates `coding-rules.md` and `security.md` (OWASP ASVS 5.0.0 L1), with copies in `.rapid-os/backups/`;
  - asks again for the documents the prototype skipped: `/rapid-init` drafts them from `JOURNAL.md` and `GRADUATION.md`, and they stay drafts until the person confirms them;
  - writes `GRADUATION.md`: open layer violations, debt, questions, what an mvp still needs, the decisions and the recommended migration to a modular monolith;
  - records the graduation as a `decision` note.

  Outside a prototype it fails with `RAPID1461`.

---

## Exploration (`rapid explore`)

A free session: one hypothesis, an optional timebox and the journal, without spec, tasks, gates or approvals. The agent runs it from `/rapid-explore`. In a prototype it is the way to work; in an `mvp` or `corporate` project it is a proof of concept whose code lives in a worktree of its own. See [Prototypes and hackathons](./guides/prototype.md).

```bash
rapid explore start "<hypothesis>" [--timebox 90m|48h|2d|<ISO time>] [--testing off|adaptive|tdd] [--json]
rapid explore status [--json]
rapid explore extend <duration|ISO time> [--json]
rapid explore end --outcome validated|refuted|open [--conclusion "<text>"] [--json]
rapid explore clean <id> [--force] [--delete-branch] [--json]
```

En la CLI directa, sin opción se usa `off`. `adaptive` pregunta por `tdd` u `off` en una terminal interactiva. En scripts y con `--json` indica la opción final. `/rapid-explore` propone una estrategia y espera confirmación si no se indicó una elección final. `action.observed_test_files` enumera los archivos detectados y `action.testing_warnings` contiene avisos sin bloqueo.

- `start` saves `.rapid-os/explore/E001.json` (then `E002`…) with the hypothesis, the time, the commit and the deadline. There is one active session at a time (`RAPID1460`, also while a run is active). A timebox is at most 30 days ahead.
- In an `mvp` or `corporate` project the exploration's code is not governed, so it never goes in the person's checkout. `start` creates the worktree `../<repo>-explore-<id>` on branch `rapid/explore-<id>` (`workspace_path` in the session and in `rapid next --json`), as a run's worktree, and copies the ignored `.env` files. The agent writes and commits there and keeps running `rapid` from the checkout; `rapid note` takes the commit and the files from the worktree. A repository without commits cannot create it (`RAPID1334`, nothing is written). `rapid prototype summary` lists the commits of the session's branch. In a prototype nothing changes: it explores in the checkout.
- While a session is active, `rapid note` records the notes in it (`session_id`).
- `status`, and `rapid next` in a prototype without a run, show:
  - the hypothesis and the time left;
  - the files whose content changed since the session last accounted for it: its start or its last note. The session keeps a sha256 of each changed file (`noted` in `.rapid-os/explore/<id>.json`), so a change in the same second as a note is seen and a file touched without a content change is not. What was already changed when the session started is not one of its changes. A session started before 3.6.1 keeps the modification-time check;
  - the new violations of the layered rule, which a later note answers;
  - the API keys a client can read (`RAPID1463`).
  They only warn. Once the timebox has passed, they propose to `end` or `extend`, and `rapid doctor` mentions it with `RAPID1464` (INFO).
- `extend` adds a duration to the deadline (or to now, once it passed), or sets a new time.
- `end` closes the session and records the outcome and the conclusion as a `learning` note. The worktree and its branch stay as a reference: the code enters the product through a normal run, which goes through the gates. `rapid start <mode> --from-exploration <id>` hands the session's notes to the spec and links the run in the journal.
- `clean <id>` removes the worktree of a closed session (`RAPID1460` while it is active, or for a session without a worktree). With uncommitted changes it refuses unless `--force`. The branch stays unless `--delete-branch`. It is for the person: the hooks deny it to the agent.
- While a session is active, `rapid start <mode>` fails with `RAPID1460`, and `rapid next` proposes to explore. In a prototype `rapid start` always fails with `RAPID1461`. With hooks installed, the stop hook reminds the agent, once per turn, to note the changes of an active session. `hooks.max_stop_blocks: 0` turns it off.

---

## Approval signing (`rapid signing`)

Sign your approvals with your SSH key (`ssh-keygen -Y sign`, namespace `rapid-os-approval`). `setup` and `remove` are for the person who approves, in their own terminal: from an agent session or without a TTY they fail with `RAPID1310`. See [Signed approvals](./guides/signed-approvals.md).

```bash
rapid signing setup [--key <path.pub>] [--principal <email>]
rapid signing status [--json]
rapid signing remove
```

- `setup` adds the line `<principal> namespaces="rapid-os-approval" <type> <key>` to `.rapid-os/allowed_signers` (commit it), and keeps the path of the private key in your own `~/.rapid-os/signing.json`, never in the project. `RAPID1453` without `ssh-keygen`, without a key, or without a principal.
- `--key <path.pub>`: the public key to use. By default the first of `~/.ssh/id_ed25519`, `id_ecdsa`, `id_ed25519_sk`, `id_ecdsa_sk` with both halves.
- `--principal <email>`: who signs, as written in `allowed_signers`. Defaults to `git config user.email`.
- `status` says whether `ssh-keygen` is there, which key and principal this machine uses, who is in `allowed_signers`, and whether this machine can sign. `--json` gives the same as an object.
- `remove` deletes `~/.rapid-os/signing.json`: this machine stops signing. Your line stays in `allowed_signers`, so the approvals you signed still verify; remove it there (and commit) to stop trusting the key.

---

## Architecture (`rapid arch`)

Verifica la arquitectura del monolito modular y las reglas de diseño ejecutables del proyecto.

```bash
rapid arch check [--json] [--new-only]
rapid arch rules [<kind>] [--language python|typescript|javascript|java]
rapid arch suggest [--level basic|standard|strict] [--json] [--out rules.json]
rapid arch ci --base-dir <directorio-de-confianza> [--json]
```

`rapid arch ci` verifica las reglas del proyecto con una [base de confianza separada](./concepts/architecture.md#protección-de-reglas-de-diseño-en-ci).
Ejecuta las pruebas declaradas sin una sesión local. Usa `rapid setup ci --design` para instalar el workflow de GitHub Actions.

`rapid arch suggest --json` muestra la cobertura y los problemas de la propuesta. `--level` elige el [nivel de exigencia](./concepts/architecture.md#configuración-asistida-y-analizadores-nativos); el predeterminado es `standard`. Usa `--out rules.json` para guardar las reglas sin activarlas. El archivo debe ser nuevo. Si hay infracciones, el comando devuelve 1.
Ejecuta `rapid arch rules custom --language java` para ver un ejemplo para Spring Boot.

`rapid arch rules` muestra el [catálogo de reglas de diseño](./concepts/architecture.md#reglas-de-diseño-ejecutables-para-python-y-fastapi).
Usa `rapid arch rules layer` para cubrir archivos nuevos por carpeta o `rapid arch rules strategy` para una clase.
Usa `rapid arch rules custom` para combinar [restricciones personalizadas](./concepts/architecture.md#reglas-de-diseño-personalizadas) sobre importaciones, llamadas y métodos.
Revisa `design_coverage` con `rapid arch check --json`. Solo las entradas con el campo `test` requieren pytest.
Usa `rapid setup set design-rules rules.json` para el proyecto o añade `design_rules` a la spec de una feature.
Una infracción de diseño explícita bloquea incluso con `--new-only`.

- `check`: reads `.rapid-os/standards/architecture.json` and the imports of the files under its `modules_root` and `shared_root` (Python with `ast`; TypeScript/JavaScript, including the script of `.vue`, `.svelte` and `.astro` files, Go, Java, Kotlin, C#, Rust, PHP, Dart and Swift with regular expressions; no code is executed; Ruby on Rails delegates to `bin/packwerk check`) and reports one `RAPID1420` per violation, with file, line, import and rule: a layer importing a layer it may not (`layer`), a module importing anything but another module's public entry (`cross_module`), `shared` importing a module (`shared`), the `__init__.py` at the root of a Python module importing anything but the module's own `public.py` (`init_reexport`, which closes the back door of `from app.modules.pagos import Repo` reaching an inner layer through the package), or `domain` importing a forbidden library (`domain_forbidden_import`). Relative imports are resolved, and imports written from the component's root (`app.modules...`, `@/...`, `src/...`) are resolved inside its `root` when the component lives in a subfolder (`backend/`, `frontend/`). A Python file that does not parse (syntax newer than the Python running Rapid OS, for example `except A, B:` on 3.14) is read line by line, with a `WARNING <file>: leído sin AST: sintaxis más nueva que el Python de Rapid OS (3.x)`, and is never skipped as invalid. Only directories under `modules_root` count as modules: a file directly in it (its `__init__.py`) is not one. Exit `1` with violations (also an unreadable `architecture.json`, reported as `RAPID1420`); exit `0` without violations, without modules yet, or, with a warning, when there is no `architecture.json`.
- `--new-only`: fail only for the violations the active run added. `rapid start` photographs the violations the project already has (file, rule and import; stored as `start_architecture` in `session.json`), and with `--new-only` those are listed as `(previa)` debt, counted in `N violaciones previas; no bloquean este run` and left out of the exit code, so a run does not fail for code it did not write. `rapid next` proposes the gate with this flag and `rapid finish` re-checks the same way. In a `refactor` run a previous violation in a file the run touched counts as new. The photo counts occurrences (a second identical import in a file that had one is new), and outside refactor a violation whose file was moved stays previous (matched by rule and import). With no active run, a closed run or a run without a photo every violation is previous. Without the flag, `check` lists and fails on all of them.
- When the entry layer (`api/`, `web/`, `Http/`, `ui/`...) imports `infrastructure/` (or `data-access/`), the `layer` message ends with where the stack puts the composition (`composition` in `architecture.json`; for `python-fastapi`: `app/main.py` or the module's `public.py`). A rule written before the field still loads.
- `--json`: `{schema_version, ok, language, modules[], checked_files, violations[{code, rule, file, line, import, message, status}], new_only, counts{new, previous}, baseline, skipped[], warnings[]}` (`status` is `new` or `previous`, see `--new-only`; `baseline` is the active run's id or `null`); without `architecture.json` it carries a `warning` instead.
- In a run's worktree (which has no `.rapid-os/`), when the current directory has no `architecture.json` and there is an active session whose contract includes `gate.architecture`, the rule is read from the session's main project and the code judged is the current directory's. If the run demands the gate and no rule is found, it exits `1` with `RAPID1420 el run exige gate.architecture y no hay architecture.json` (`error` in `--json`); outside a run a missing rule stays a warning with exit `0`.
- An existing project with global layers is only judged inside `modules_root`: the rule applies to new code, and the migration is done with `/rapid-refactor`.
- `rapid setup finish` (and `rapid init`) write `architecture.md` (the rule, for the agent, with the names of each stack's language and a table that maps them to the canonical responsibilities) and `architecture.json` (the rule, for Rapid OS) to `.rapid-os/standards/` for every backend and frontend stack of the catalog; `generic`, `custom` and `docs-modern` get neither. A project with a separate frontend and backend gets two rules (`backend/` and `frontend/`, key `rules`). An existing file is not overwritten. See `docs/concepts/architecture.md`.
- **Gate:** when `architecture.json` exists, the contract of a `feature`, `bugfix` or `refactor` run includes the machine gate `gate.architecture` (kind `architecture_check`, post-execution, required, not waivable). `rapid next` proposes it like `gate.tests`: `rapid check --gate gate.architecture -- rapid arch check --new-only`, and `rapid finish` is not `PASS` until it is satisfied by a passing `command_result`. `rapid finish` also runs the check again on the final state of the code before the verdict: if it fails (a violation added after the gate passed), it prints `RAPID1422` with every violation, exits `1` and leaves the run open with no verdict, so the code can be fixed and `rapid finish` run again. (`rapid check` runs a leading `rapid` as the Rapid OS that is running, not as whichever is on `PATH`.)

---

## Harness Shortcuts (`rapid shortcuts`)

Generate the `/rapid-<mode>` commands of each coding harness from a single source (`templates/shortcuts/`). The shortcuts teach the agent only the loop (`rapid next --json` → `rapid start <mode> --spec-file -` → `rapid check -- <cmd>` → `rapid approve` by a person); they do not list plumbing commands, and they never run `rapid approve`, `rapid run gate` or `rapid evidence add`.

```bash
rapid shortcuts install [--harness <id> ...] [--only <shortcut> ...] [--global] [--dry-run] [--json]
rapid shortcuts list    [--harness <id> ...] [--only <shortcut> ...] [--global] [--json]
rapid shortcuts remove  [--harness <id> ...] [--only <shortcut> ...] [--global] [--dry-run] [--json]
```

Options:
- `--harness <id>`: Harness to target (`claude`, `codex`, `antigravity`, `cursor`, `vscode`, `opencode`, `pi`). Repeatable. Without it, the supported entries of `tools` in `.rapid-os/config.json` are used; a project without that file must pass `--harness` (`RAPID1312`).
- `--only <shortcut>`: Restrict the command to this shortcut (repeatable), e.g. `--only rapid-init`. An unknown name is `RAPID1413`.
- `--global`: Use the user-level skills folder of each harness, under your home directory, instead of the project. It needs `--harness` (no project config is read) and cannot be combined with `--hooks`. Only harnesses whose official documentation names a user-level folder support it: `claude` (`~/.claude/skills`), `codex` (`~/.agents/skills`), `cursor` (`~/.cursor/skills`), `antigravity` (`~/.gemini/config/skills`, the App and IDE folder) `opencode` (`~/.config/opencode/commands`) and `pi` (`~/.pi/agent/prompts`). `vscode` has no documented folder: `--global` for it is `RAPID1413` and nothing is written. With `--json`, `install` adds `"scope": "global"`.
- `--dry-run`: Show what would be written or deleted without touching the filesystem (`install`, `remove`).
- `--hooks`: With `install`, also write the Rapid OS hooks of each selected harness to the project: `claude` into `.claude/settings.json` (`Stop` and `PreToolUse`, command `rapid` with arguments `hook stop` / `hook pre-tool`), `cursor` into `.cursor/hooks.json`, `codex` into `.codex/hooks.json`, `vscode` into `.github/hooks/rapid-os.json`, `antigravity` as the `rapid-os` hook of `.agents/hooks.json`, `opencode` as the plugin `.opencode/plugins/rapid-os.js` and `pi` as the extension `.pi/extensions/rapid-os.ts` (all of them run `rapid hook <event> --harness <id>`). With `remove`, also remove them. Other keys and hooks of each file are left untouched, an existing file is backed up as `.bak`, installing twice writes nothing, and `remove` only deletes the handlers it owns (and the file itself when nothing else is left in it); the plugin and the extension are only replaced or removed when they carry the `generated by rapid hooks` marker. An unreadable file, or a plugin of the same name without the marker, is reported with `RAPID1338` and never overwritten. `rapid` must be on the `PATH` of the machine running the agent; `rapid doctor` warns (`RAPID1339`) when hooks are installed and `rapid` is not found. Codex runs new or changed hooks only once you trust them in `/hooks` (`RAPID1457`, a note on stderr). With `--json`, `hooks` is a list of `{harness, path, action, events}`, one per file.
- `--json`: Emit `schema_version`, `command`, `harnesses`, `files[]` (`path`, `shortcut`, `harnesses`, `action`) and, for `install` and `list`, `skipped[]`.
- `warnings` (`install` and `list`): always a list of objects `{code, message, ...}` (`RAPID1315` and `RAPID1316` carry `shortcut`/`mode` or `path`; `RAPID1321` is described below). In `install` it is always present (empty when there is nothing to warn about); in `list` it is optional and omitted when empty. When the selection leaves the same `/rapid-*` in two folders that one tool reads (`cursor` or `vscode` together with `claude`, `codex` or `antigravity`), each overlap prints `WARNING RAPID1321` on stderr (also in `rapid init --shortcuts`) and, with `--json`, adds an object `{code, message, reader, harnesses, folders}` to `warnings`. In `install` the object is appended to the `warnings` list that already holds the text warnings; in `list` the field is optional and omitted when empty. It never changes the exit code or what is written. See [Si combinas harnesses](guides/shortcuts.md#si-combinas-harnesses).

Generated files:

| Harness | Path | Invocation | Official documentation |
| :--- | :--- | :--- | :--- |
| Claude Code | `.claude/skills/<name>/SKILL.md` | `/<name>` | https://code.claude.com/docs/en/skills |
| Codex | `.agents/skills/<name>/SKILL.md` | `$<name>` or `/skills` | https://developers.openai.com/codex/skills |
| Antigravity | `.agents/skills/<name>/SKILL.md` | `/<name>` | https://antigravity.google/docs/skills |
| Cursor | `.cursor/skills/<name>/SKILL.md` | `/<name>` | https://cursor.com/docs/context/skills |
| VS Code / Copilot | `.github/prompts/<name>.prompt.md` | `/<name>` | https://code.visualstudio.com/docs/copilot/customization/prompt-files |
| OpenCode | `.opencode/commands/<name>.md` | `/<name>` | https://opencode.ai/docs/commands |
| Pi | `.pi/prompts/<name>.md` | `/<name>` | https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/prompt-templates.md |

Behavior:
- Shortcuts: `rapid-init`, `rapid-feature`, `rapid-bugfix`, `rapid-refactor`, `rapid-hardening`, `rapid-research`, `rapid-explore`, `rapid-deploy`, `rapid-next`, `rapid-status`, `rapid-comprehend`, `rapid-approve`. `rapid-approve` sets `disable-model-invocation` where the harness supports it (Claude Code, Cursor); it shows pending human gates and the exact `rapid approve <gate>` command for the person's own terminal.
- Only Claude Code and OpenCode run the `` !`rapid next --json` `` line before the prompt is sent (in Claude Code, a failing command aborts the skill); the other harnesses get the instruction "ejecuta `rapid next --json`" as plain text.
- Mode shortcuts are generated only for modes with a playbook in `templates/modes/`. `list` and `install` report the omitted ones with `RAPID1315`; running `rapid shortcuts install` again after a playbook is added creates the missing ones.
- Codex and Antigravity share `.agents/skills`; when both are selected each file is written once.
- Every file carries the marker `<!-- generated by rapid shortcuts -->` right after the frontmatter. `install` is idempotent: identical content is not rewritten; different content is first backed up as `.bak`. `remove` deletes only files that carry the marker (`RAPID1317` for those left untouched) and the then-empty `<name>/` folder. Because `.agents/skills` is shared, removing for one of Codex/Antigravity removes the files for both.
- `rapid init` offers to install the shortcuts at the end (interactive terminals only, default no). `rapid init --shortcuts` installs them for the selected agents without asking.

## Extras de terceros (`rapid extras`)

Instala, para tu usuario y solo cuando lo pides, dos herramientas de terceros para tus agentes, y elige cuáles mencionan los archivos del agente de un proyecto. Consulta la [guía de extras](guides/extras.md).

```bash
rapid extras list    [--harness <id> ...] [--json]
rapid extras install <extra>... --harness <id> [--harness <id> ...] [--dry-run] [--json]
rapid extras remove  <extra>... --harness <id> [--harness <id> ...] [--dry-run] [--json]
rapid extras use     <extra>... [--off] [--json]
```

`<extra>` es `ponytail`, `codegraph` o los dos (`RAPID1325` con cualquier otro nombre).

- **ponytail** (MIT, [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail)): seis skills (`ponytail`, `ponytail-audit`, `ponytail-debt`, `ponytail-gain`, `ponytail-help`, `ponytail-review`) copiadas de un commit del repositorio original en `templates/extras/ponytail/` (`UPSTREAM.json` guarda el commit y el SHA-256 de cada archivo; una copia que no coincide es `RAPID1325`). `install` las escribe en la carpeta de skills de usuario de cada harness, las mismas que `rapid shortcuts install --global`: `~/.claude/skills`, `~/.agents/skills` (Codex), `~/.cursor/skills` y `~/.gemini/config/skills` (Antigravity). `vscode` no tiene carpeta de usuario: se omite con un aviso `RAPID1325`. Cada archivo termina con el marcador `<!-- installed by rapid extras: ponytail <commit> -->`; un contenido idéntico no se reescribe, uno distinto se respalda antes como `.bak` (`RAPID1316` si no tenía marcador), y `remove` borra solo los archivos con marcador (`RAPID1317` para los demás).
- **codegraph** (MIT, [colbymchenry/codegraph](https://github.com/colbymchenry/codegraph)): `install` instala globalmente el paquete npm `@colbymchenry/codegraph` en la versión fijada, sin scripts de instalación, y después ejecuta el propio `codegraph install` de CodeGraph para tu usuario y los destinos elegidos (los comandos exactos están en la [guía de extras](guides/extras.md)). Eso añade a la configuración de usuario de cada harness el servidor MCP `codegraph`, el permiso de autoaprobación de Claude Code, un bloque corto de instrucciones y, en Claude Code y Codex, un hook de prompt (CodeGraph además envía telemetría anónima por defecto: la guía explica cómo desactivarla). Destinos: `claude`, `codex`, `cursor`, `antigravity`, y `copilot-vscode` para `vscode`. Si la versión fijada ya está instalada, se omite npm. Sin npm (y sin esa versión) es `RAPID906` y no se ejecuta nada; un paso que falla es `RAPID1326`. `remove` ejecuta `codegraph uninstall` para esos destinos y conserva la CLI (el paquete npm se queda: `npm uninstall -g @colbymchenry/codegraph`). En proyectos configurados la instalación también sincroniza las reglas y puede inicializar el índice local.

Opciones:
- `--harness <id>`: Harness para el que se instala (repetible). Obligatorio en `install` y `remove` (`RAPID1312`): los extras son de tu usuario, no se leen de un proyecto. En `list` filtra; por defecto, todos los harnesses.
- `--dry-run`: Muestra los archivos y los comandos sin escribir ni ejecutar nada.
- `--off` (`use`): Quita del proyecto los extras indicados en lugar de añadirlos.
- `--json`: `list` emite `ponytail.commit`, `codegraph` (`version`, `installed_version`, `cli`) y `entries[]` (`extra`, `harness`, `state`); `install` y `remove` emiten `files[]`, `commands[]` y `warnings[]`; `use` emite `extras`, `changed` y `notes`.

Estados de `list`: ponytail es `installed`, `outdated`, `missing`, `unmanaged` (un archivo sin marcador, por ejemplo del plugin oficial de ponytail) o `unsupported`; codegraph es `registered` o `missing` según la configuración de usuario de Claude Code, Codex, Cursor y Antigravity (`~/.gemini/config/mcp_config.json` o el antiguo `~/.gemini/antigravity/mcp_config.json`), y `unchecked` en VS Code. La CLI de CodeGraph es `installed`, `outdated` o `missing` frente a la versión fijada.

`use` escribe `"extras": [...]` en `.rapid-os/config.json` y regenera los archivos del agente (`CLAUDE.md`, `AGENTS.md`, `.cursorrules`, y los de Antigravity y VS Code) con una sección `### 🧰 AGENT TOOLS` que le dice al agente cuándo usar cada uno (`templates/extras/<extra>/rules.md`). Sin `extras`, los archivos del agente no cambian. Necesita un proyecto (`RAPID1325`). Con `codegraph` añade `.codegraph/` al `.gitignore` del proyecto cuando ese archivo existe, e inicializa el índice local si falta con `codegraph init`. `rapid setup finish` detecta los extras instalados para los agentes seleccionados. `--off` conserva la exclusión al repetir la configuración. `rapid doctor` informa `RAPID1323` (un extra que usa el proyecto y falta en tu usuario, o CodeGraph sin índice) y `RAPID1324` (una copia de ponytail que instaló una versión anterior de Rapid OS).

## Onboarding (`rapid setup`)

Completes the onboarding with commands only, the way `rapid start`/`rapid next` drive a run: every command returns the next decision, so a harness can loop on `rapid setup next --json` until it gets `done`. `next` and `show` are **read-only**: they never write, not even `.rapid-os/setup.json`. `set`, `stack`, `doc`, `review`, `research` and `finish` write.

```bash
rapid setup next [--json]
rapid setup show [--json]
rapid setup set stack|topology|archetype|ai|services|data-access|agents|test-command <value> [--refresh] [--json]
rapid setup set architecture-style layered|modular [--json]
rapid setup set data-access <id>|--recommended [--component backend] [--decided-by person|agent] [--json]
rapid setup set test-command --recommended [--json]
rapid setup set research-tools context7,firecrawl|none [--json]
rapid setup set design-rules <file.json> [--json]
rapid setup stack --custom --file <path|-> [--json]
rapid setup doc <id> --source provided|drafted --file <path|-> [--replace] [--json]
rapid setup doc <id> --skip | --confirm | --reopen | --from-legacy [--replace] [--json]
rapid setup review --done [--json]
rapid setup research <id> --source <https-url> --date YYYY-MM-DD --result matches|differs [--note <texto>] [--subject stack|service|data_access] [--component <c>] [--json]
rapid setup story <ID> --reopen [--json]
rapid setup finish [--json]
rapid setup ci [--regenerate] [--json]
rapid setup ci --design [--regenerate] [--json]
rapid setup standards [--regenerate] [--json]
```

- `story <ID> --reopen`: untick one story of the product brief (`- [x] H002: ...` becomes `- [ ] H002: ...`), the inverse of the tick `rapid finish` does. Only that line changes (the id is matched without regard to case, the frontmatter `sha256` follows the body, `source` and `status` stay, the previous file goes to `.rapid-os/backups/`). Use it after a `git revert` of the story's code so `rapid next` offers it again. Already open: success, nothing changes. Unknown story, a brief without `rapid-doc` frontmatter or no `--reopen`: `RAPID1413`. See [Undo an approval](./guides/undo-approval.md).
- `set research-tools context7,firecrawl|none`: los servidores MCP de investigación (Context7, documentación actualizada de librerías; Firecrawl, rastreo web). Opcional: nunca bloquea `finish`. Mientras no se responde, `choose_agents` y `finish` traen `research_tools` (`options`, `command`, `note`) para que el agente lo pregunte junto con los agentes. La respuesta sustituye las herramientas de investigación en `tools` de `.rapid-os/config.json` (tras el onboarding, en el acto); después `rapid mcp` escribe esos servidores. `RAPID1413` con otro valor.
- `set design-rules <file.json>`: sustituye las `design_rules` del proyecto en `.rapid-os/config.json` por las reglas de un archivo JSON en UTF-8, ya sea `{"design_rules": [...]}` o una lista; una lista vacía las quita. Se aplican a los runs que empiecen después. Solo la persona lo ejecuta, en su propia terminal (`RAPID1310` en otro caso; los hooks se lo deniegan al agente). Una regla inválida, o que el backend no admite (los patrones con nombre requieren `python-fastapi`), da `RAPID1413` y no se escribe nada. `rapid arch suggest --out rules.json` propone un archivo; consulta [Configuración asistida y analizadores nativos](./concepts/architecture.md#configuración-asistida-y-analizadores-nativos).
- `set test-command --recommended`: apply the command the stack catalog proposes for the decided stacks (the one `set_test_command` shows as `recommended`), without typing it; with two components it is the combined command. `RAPID1413` if the catalog has none, or if a value or another key is given.
- `next`: the next decision, in this order: `choose_stack` (once per component of the topology, in the topology's order; with no topology yet the first one can be of any component), `choose_topology`, `choose_archetype`, `choose_ai`, `choose_agents`, `set_test_command`, `resolve_doc` (`brief`, `business`), `choose_services`, `choose_data_access`, `resolve_doc` (`data-model`, `architecture`, `deployment`), `review_drafts`, `finish`, `done`. `--json` emits one object with `schema_version`, `kind` and the fields of that decision:
  - `choose_stack`: `facts[]` from the scanner, `component` (`frontend`, `backend`, `docs`...; absent while the topology is undecided), `components[]` and `decided` (the stacks already chosen), `options[]` (`id`, `source`, `summary`, `language`, `score`, `fits[]`, `avoid_if[]`, `compatible_topologies[]` and, for a stack of the catalog, `component`, `covers[]`, `monolith`, `factors`, `factor_sources`, `package_manager`, `default_test_command[]` and `supported_services[]`) sorted by a deterministic score (language and framework match), `recommended` (what the scanner detected for that component, or `null`), `questions[]` from `templates/setup/stack-questions.json` (always: the brief may not answer them), `instruction` (how the agent recommends: ask what the brief does not answer, recommend one option and an alternative with the `factors`, check the versions and claims of the recommended option and the alternative online in their official sources before the person decides, cite URL and date, record it with `rapid setup research`, tell the person about any difference without changing the recommendation, and let the person decide), `verify` (H-37: `instruction` y `command`, la invocación de `rapid setup research` con `--component`; cada opción del catálogo trae también `checked`, cuándo se revisó el catálogo, y `claims[]`, las líneas Runtime, Language, Framework y Testing de su Markdown) and `command` (`rapid setup set stack <id> --component <component>`). `alt_command` is the invocation for a stack outside the catalog (`rapid setup stack --custom --file -`). A topology's `baas` component asks for no stack. A finished onboarding is not reopened because its topology asks for a component it never had to decide.
  - `choose_desktop` solicita `rapid setup set desktop-targets windows,macos,linux` (elige uno o varios) y `rapid setup set desktop-storage none|files|sqlite`. Consulta [escritorio y distribución](guides/desktop.md).
  - `choose_topology`: only the topologies compatible with every stack already chosen, plus `recommended`.
  - `choose_agents`: `recommended` is the harness detected from `RAPID_HARNESS`, the Claude Code marker, `default_harness` or a single supported harness in `tools` of the config, or `null` (the `cursor` fallback is not a detection). `set_test_command`: `recommended` is `["npm", "test"]` when `package.json` has `scripts.test`, pytest when detected, or the unittest discovery command for a Python project with a tests directory; otherwise `null`. En un repositorio vacío es el comando de los stacks decididos según el catálogo (`test_commands` de cada stack: `root` y `subdir` con `{root}` para la carpeta del componente, o solo `cwd: "{root}"` para un comando que debe ejecutarse dentro de su carpeta, como `flutter test`). Ese comando va en el argv combinado aunque sea el único, porque un argv no lleva carpeta de trabajo; `rapid check` ejecuta cada comando en su carpeta y cuenta su resumen.
  - `choose_services`: `roles[]`, `catalog[]` (`id`, `role`, `image`, `ports[]`, `connection_env`, `sources[]`), `suggested_services[]` (the stack's minimum, not a decision), `when_values` (`now`, `later`), `instruction`, `verify` (with `--subject service`) and `command` (`rapid setup set services <role>:<engine>[@now|@later],...`; `none` is valid). `rapid setup set services` rejects an unknown role or engine, or a pair that does not fit, with `RAPID1413`, and an engine the stack does not support with `RAPID1402`. For `data-model`, `architecture` and `deployment`, `resolve_doc` also carries `services[]` (only the decided ones) and, when the document has them, `conditional_sections[]` (required while their condition holds: `Base de datos local` in `data-model` with a database service). `setup finish` writes `compose.yaml`, `.env.example` and `.env` in `.gitignore` for the `@now` services of an empty repository (or adds the missing ones to an existing compose file, never modifying what is there; an unreadable YAML is left untouched with a warning) and announces them in `added_files`/`planned_files`. While `compose.yaml` exists with a `@now` service, `rapid setup finish`, `rapid status` and `rapid validate` list the person action `local-services` (`docker compose up -d`). See [Infrastructure services](concepts/infrastructure-services.md).
  - `choose_data_access`: después de los servicios, cuando el stack del backend ofrece más de una opción para el motor de la base de datos: `component`, `stack`, `engine`, `model`, `options[]` (solo las compatibles: `id`, `name`, `kind`, `models[]`, `engines[]`, `runtimes[]`, `migrations`, `schema_validation`, `notes`, `sources[]`), `recommended`, `instruction`, `delegation`, `verify` (con `--subject data_access`), `command` y `alt_command`. `set data-access` rechaza un id desconocido con `RAPID1413` y uno que no encaja con el motor con `RAPID1402`. En `data-model`, `resolve_doc` trae `data_access` (`migrations` o `schema_validation` de la elección); en `deployment`, `platform_notes` (por ahora `cloudflare`: `note`, `lines[]` y `sources[]`, una línea cuando la opción de acceso a datos del backend no encaja en Workers (sin elección, la recomendada para el motor) y una por cada servicio decidido, `@now` o `@later`, sin equivalente en Workers, con la alternativa de la plataforma; informa y no bloquea nada).
  - `review_drafts`: only when some document is an unconfirmed draft and the review is not closed (it is skipped when every document is `provided`, confirmed or skipped, and it never reopens a finished setup). `drafts[]` (`doc`, `file`, `title`), `consequences` (`confirm` and `keep_draft`: what each decision means, the texts the shortcut reads to the person), `commands` (`confirm`: `rapid setup doc <id> --confirm`, `done`: `rapid setup review --done`) and `command` (the `done` one).
  - `resolve_doc`: `doc`, `target` (`docs/<FILE>.md`), `choices` (`provided`, `drafted`, `skip`), `questions[]`, `required_sections[]` (`id`, `titles[]`), `max_chars` and `command` (the invocation that writes the document), all read from `templates/setup/docs/<id>.json`. For `business` it also carries `legacy_source` (`.rapid-os/standards/business.md`) when that file has content and `docs/BUSINESS_RULES.md` does not exist.
  - `finish` también trae `design_catalog` mientras el onboarding sigue abierto, si el backend admite reglas de diseño y el arquetipo no es `prototype`: `options[]` (los tipos de regla que admite el backend), `runner` (`pytest` si algún tipo necesita un caso de pytest, `static` si no), `requires_pytest[]`, `levels[]` (`id` y `summary` de `basic`, `standard` y `strict`), `suggest` (`rapid arch suggest --level <level> --out rules.json`), `examples` y `layer_example` (los comandos `rapid arch rules` del lenguaje del backend), `layer_checks[]` y `person_command` (`rapid setup set design-rules <file.json>`). `/rapid-init` ofrece los niveles con estos datos; las reglas son opcionales y nunca bloquean `finish`.
  - Every action except `done` carries `command`, the argv that resolves it; `finish` and `done` list `unconfirmed_docs[]`: drafted documents nobody has confirmed.
- `set` after `finish`: when the onboarding is already finished and no decision is left open, `rapid setup set <key> <value>` applies the change right away (`config.json` or the standards, like `finish` would) and leaves `finished: true`; it does not reopen the onboarding. `rapid setup set test-command <cmd>` is how a project that accepted `none` gets its test command: `rapid task done` needs it (`RAPID1301` suggests this command), and the scaffold task of an empty repository says so when there is none.
- `doc <id> --source drafted` rejects a body where a `?` sits between two letters or opens a word (`vac?os`, `Decisi?n`, `?xito`), which is what a pipe that is not UTF-8 leaves of the accents (`RAPID1415`; code blocks, inline code and URLs are ignored). Send the text with `--file <path>` from a UTF-8 file; in Windows PowerShell 5.1 do not pipe the text, write it with `Set-Content -Encoding utf8 $env:TEMP\rapid-<id>.md` first. With `--source provided` the same pattern is only a `WARNING RAPID1415`: what a person pastes is stored as is.
- `person_actions`: when the next action is `done` (so after `finish`, and in `next --json`), the payload carries `person_actions[]` (`id`, `why`, `command`) only if the person needs something that Rapid OS cannot do for them: today `git-safe-directory`, the per-user command that lets their own git read this folder (the harness runs commands as another Windows user and git requires the same owner). It is omitted otherwise. The shortcuts show it as is and ask the person to run it in their own terminal. Rapid OS runs every git command with `safe.directory` set to the project root only, and with the fsmonitor off.
- `show`: the state and its `origin`: `setup.json`, `derived` or `empty`. `--json` emits `{origin, state}`.

State resolution: `.rapid-os/setup.json` when it exists (invalid: `RAPID1406`, exit 1); otherwise, if `.rapid-os/` exists (a project initialized before the setup flow), the state is derived from disk (`tech-stack.md`, `topology.md`, `coding-rules.md`, `config.json`, and the documents that carry `rapid-doc` frontmatter), without writing anything; without `.rapid-os/` the state is empty and `next` returns `choose_stack`. A broken catalog sidecar or question bank is `RAPID1401`; an invalid `rapid setup` subcommand, key or value (including a missing subcommand) is `RAPID1413`.

### Commands that write

They create `.rapid-os/` and `setup.json` when they do not exist, write atomically, and print the next action: with `--json` stdout carries the action object alone (progress goes to stderr); without it, a summary line and the same lines as `next`. An expected failure prints a `RAPIDxxxx` code on stderr and exits 1 without a traceback and without writing.

- `set <key> <value>`: records one decision in `setup.json`; the standards are written by `finish`.
  - `stack <id> [--component frontend|backend|mobile|baas|docs] [--decided-by person|agent]`: `--decided-by agent` records that the person delegated the decision (default `person`; other keys refuse the flag with `RAPID1413`); each stack of `setup.json` carries `decided_by`, `rapid setup show` marks the agent's with `(agente)` and `tech-stack.md` says it is not a confirmed decision. A stack of the catalog or a template without sidecar. A stack that covers several components (`nextjs`, `nuxt`, `sveltekit`, `ruby-rails`, `python-django`, `php-laravel`) fills all the ones the topology asks for; `--component` limits it to one (`RAPID1413` when the stack cannot fill it). The ids of before the component catalog are accepted (`python-api` fills `backend` with `python-fastapi`; `python-ai` and `nodejs-ai` also set `ai` to `yes`; `web-modern` fills `frontend` and `backend` with `nextjs`; `frontend-creative` fills `frontend` with `react-vite` and its creative profile) and the output says so in `notes[]`. Unknown or `custom` is `RAPID1413`. If the topology already chosen does not fit the new stack, it is left undecided again and `next` asks for it; the note `Topology '<id>' does not fit stack '<id>'; it is undecided again.` goes to stderr and, with `--json`, to an optional `notes[]` field of the output (omitted when there are no notes).
  - `topology <id>`: `RAPID1413` when unknown; `RAPID1402` when it is incompatible with the stack already chosen.
  - `ai <yes|no>`: does the product use models or agents? The action `choose_ai` (after the archetype) carries `question` (*¿El producto usará modelos de IA o agentes (por ejemplo, un asistente que responda por WhatsApp)?*), `options` and `command`. With `yes`, `standards/security.md` includes the AI section. The ids `python-ai` and `nodejs-ai`, of before the component catalog, set it to `yes` themselves (a `no` after them only prints a note). A `setup.json` without the field is undecided until the setup is finished, and `no` once it is; once the setup is finished, `set ai` applies at once and keeps a `.bak` of `security.md`. Anything else than yes/no is `RAPID1413`.
  - `archetype <prototype|mvp|corporate>` (`prototype` marks every pending document except the brief as skipped, and the brief becomes the hypothesis; see [Prototypes and hackathons](guides/prototype.md)), `agents <id,id>` (ids of `rapid shortcuts`: `cursor`, `claude`, `antigravity`, `vscode`, `codex`) and `test-command '<cmd>'` (`none` records that the project has no test command). Any other key or value is `RAPID1413`.
- `stack --custom --file <path|->`: for a stack outside the catalog, the agent writes the `tech-stack.md` and sends it here. It must have a `Runtime`, a `Framework` and a `Testing` section (a `## ` heading or a `- **Name:**` line; `RAPID1409` otherwise). It is written to `.rapid-os/standards/tech-stack.md` (previous file kept as `.bak`) and records `custom` for every component under `stacks`; `finish` does not overwrite it.
- `doc <id> --source provided|drafted --file <path|->`: the harness sends only the **body** (read as UTF-8, `RAPID1424` if it is not); Rapid OS writes `docs/<FILE>.md` with the frontmatter (`rapid-doc`, `source`, `status`, `sha256` of the body) and keeps a `.bak` of the previous file. `provided` (the person wrote or pasted it) is stored as is, with `status: confirmed`, without checking sections or size. `drafted` (the agent wrote it) must carry every required section and fit `max_chars` (`RAPID1403`/`RAPID1404` are a rejection here: exit 1, nothing written) and is saved with `status: draft` until a person confirms it. A draft over a document a person provided, or over a file written by hand, needs `--replace` (`RAPID1405`). The body is stored with `\n` newlines and a final newline; nothing else changes.
- `review --done`: records `drafts_reviewed` in `.rapid-os/setup.json` (an optional field, omitted while false; an older file without it reads as false) and returns the next action, `finish`. It confirms nothing: what the person did not confirm with `doc <id> --confirm` stays a draft and reaches the agent as an assumption. `--confirm` of a document does not close the review, so several can be confirmed first. When no draft is left unconfirmed (the person confirmed them all, or there never was one) it succeeds, changes nothing and prints `Todos los borradores quedaron confirmados; no hay nada más que revisar` followed by the next action. `RAPID1413` only for `review` without `--done`. A new draft (`doc --source drafted`) or a `--reopen` that returns a document to draft makes the review pending again. `rapid setup finish` with the review pending is `RAPID1407`, like any open decision.
- `research <id> --source <url> --date YYYY-MM-DD --result matches|differs` (H-37): registra lo que el agente comprobó en línea sobre una opción del catálogo antes de que la persona decidiera: un stack (`--subject stack`, el valor por defecto), un motor de servicio (`--subject service`, por ejemplo `postgresql`) o una opción de acceso a datos (`--subject data_access`, por ejemplo `sqlalchemy-async`). `--source` es la fuente oficial (solo https), `--date` el día en que se comprobó (una fecha real, no futura) y `--result` si el catálogo coincide con ella; `differs` necesita `--note` con lo que dice la fuente. `--component` indica para qué componente se comprobó; un registro sin él cubre la opción allí donde se decidió. Cualquier otra cosa (un id que el catálogo no tiene, una URL `http`...) es `RAPID1413`. Solo registra: ninguna decisión cambia ni se reabre, y con `differs` la nota va a `notes[]` para que el agente se lo diga a la persona. Un segundo registro de la misma opción (sujeto, id y componente) sustituye al primero. Los registros se guardan en el campo opcional `research[]` de `setup.json` (`subject`, `id`, `component`, `source`, `checked`, `result`, `note`), omitido mientras está vacío, así que un `setup.json` de una versión anterior se carga como antes. `tech-stack.md` termina con una sección `## Verification`: una línea por cada stack, servicio y opción de acceso a datos decididos, con su fuente y su fecha, o `not verified` y la fecha en que se revisó el catálogo. Con el onboarding terminado, `research` reescribe solo esa sección (el resto del archivo se conserva, con una copia en `.rapid-os/backups/`); un archivo que escribió la persona no se toca mientras no se haya comprobado nada. Un `tech-stack.md` escrito antes de que los archivos estuvieran en inglés tiene la sección como `## Verificación`: `research` la sustituye por la inglesa.
- `doc <id> --skip | --confirm | --reopen`: `--skip` records that the document is not needed (`RAPID1413` if the file is already written: Rapid OS never deletes it). `--confirm` is the person's confirmation of a draft: it changes only `status` in the frontmatter, never the body. `--reopen` returns a skipped document to `pending`, or a confirmed draft to `draft`.
- `doc business --from-legacy`: imports `.rapid-os/standards/business.md` as `docs/BUSINESS_RULES.md` with `source: provided` (backup of any existing file; the original is not deleted). `--replace` allows importing over an existing file.
- The frontmatter of the document is the source of truth for `status`/`confirmed`; `setup.json` is updated in the same operation and never contradicts it. Every `doc` write (`provided`, `drafted`, `--confirm`, `--skip`, `--reopen`, `--from-legacy`) regenerates the agent files (`CLAUDE.md`, `.cursorrules`, ...) when the project already has standards and agents in its config; otherwise `finish` does it.
- `finish` also gives the project a git repository when it is not inside one (a parent repository counts: it never nests): `git init` plus `git symbolic-ref HEAD refs/heads/<branch>` before the first commit, where `<branch>` is always `main` (any `init.defaultBranch` of the machine, such as Git for Windows' `master`, is ignored). It makes no commit and prints `Repositorio git creado en la rama main (Rapid OS observa los cambios con git)`. Without git installed it only warns (`Instala git: ...`) and the onboarding finishes. When git refuses the folder (`detected dubious ownership`) it does not run `git init`: it warns with the `git config` command that adds the folder to git's `safe.directory` list (the exact command is in `docs/troubleshooting/diagnostics.md`), using the path git prints; `rapid start` fails with `RAPID1416` and the same command, and `rapid finish` names the cause in `unverified_reason`. `rapid init` does the same, before updating `.gitignore`. The check runs on every `rapid setup finish`, not only the first one, so it is also the repair for a project whose `.git` was removed afterwards (`RAPID1416` suggests it). Decisions worth knowing: a `init.defaultBranch` that is not a valid branch name falls back to `main`; the creation note goes to stdout (stderr with `--json`) and is printed once, because later runs find the repository already there; and `rapid start --resume` does not repeat the git check, since the run already exists and `rapid finish` explains an UNVERIFIED caused by missing git.
- `set architecture-style layered|modular`: how the code is organized. Only the person changes it, in their own terminal (`RAPID1310` otherwise; the hooks deny it to the agent). It rewrites `architecture.json` and `architecture.md` in that style (previous copies as `.bak`), records a `decision` note and does not reopen the onboarding. A prototype stays `layered` (`RAPID1461`). After `modular`, a `refactor` run moves the code; its `gate.architecture` checks the new rule. Leaving `prototype` (with `rapid prototype graduate` or `set archetype`) keeps `layered`; `rapid doctor` notes it with `RAPID1462` (INFO).
- `set archetype <id>` and the governance: once a prototype had an exploration session (open or closed), it leaves `prototype` only with `rapid prototype graduate` (`RAPID1461` for `set archetype mvp|corporate`), so `GRADUATION.md` is written and the skipped documents are asked for again; before any session the archetype can still be corrected. Turning an `mvp` or `corporate` project whose onboarding already finished into a `prototype` drops the human approvals, so only the person does it, in their own terminal (`RAPID1310` otherwise). The first onboarding may choose `prototype` freely, and moving between `mvp` and `corporate` is unchanged. `rapid init` over an existing project follows the same rules.
- `set archetype <id> --refresh`: regenerates `standards/security.md` (the security baseline at the archetype's level: MVP is OWASP ASVS 5.0.0 L1, Corporate is L2 plus SLSA Build L2, Prototype is the baseline as practice plus a floor with no ASVS level, and `RAPID1421` does not apply to it) and `standards/coding-rules.md` from the current templates, keeps the previous copies as `.bak` in `.rapid-os/backups/` (the 5 most recent per file) and rebuilds the agent files. It is how a project initialized before the baseline gets it (`rapid doctor` suggests it with `RAPID1421`). `--refresh` goes only with `archetype` (`RAPID1413` otherwise). Without `--refresh`, a `security.md` that Rapid OS did not write is never rewritten.
- `ci [--regenerate]`: lista los workflows de seguridad del proyecto (`.github/workflows/rapid-security-<lenguaje>.yml`, uno por lenguaje de sus stacks) con su estado: `current` (al día), `outdated` (lo escribió una versión anterior y no se editó: su sello `# rapid-os-ci:` coincide, o es uno de los workflows que escribían 3.2.0rc1 a rc3), `edited` (editado) o `missing` (no existe). Solo lee. `--regenerate` escribe lo que genera esta versión: reemplaza un workflow anterior (la copia va a `.rapid-os/backups/`), escribe el que falta y nunca pisa uno editado: el nuevo queda al lado como `<archivo>.new`. `--json` da `workflows[]` (`file`, `language`, `status` y, con `--regenerate`, `action`: `unchanged`, `replaced`, `written` o `new`, y `written`). Los jobs que leen un manifiesto o un lockfile corren en la carpeta de cada componente (`backend/` y `frontend/` con `fullstack-separated`; la raíz en los demás casos). Ver [la base de seguridad](concepts/security-baseline.md#qué-audita-el-job-de-dependencias-por-componente).
- `standards [--regenerate]` (H-79): lista los estándares que Rapid OS escribe desde plantillas (`.rapid-os/standards/security.md` y `coding-rules.md`) con su estado: `current` (al día), `outdated` (lo escribió una versión anterior y no se editó: su última línea, `<!-- rapid-os-standard: <nombre> sha256=<digest> -->`, sigue coincidiendo con el cuerpo), `edited` (con marca, cambiado por la persona), `unstamped` (sin marca, pero ya con el cuerpo que escribe esta versión: `--regenerate` solo añade la marca, acción `stamped`), `unmarked` (sin marca y con otro cuerpo: escrito antes de 3.2.0rc5, o por la persona) o `missing` (no existe). Solo lee. `--regenerate` escribe lo que genera esta versión: reemplaza un estándar anterior (la copia va a `.rapid-os/backups/`), escribe el que falta y nunca pisa uno editado o sin marca: el nuevo queda al lado como `<archivo>.new`; después de renombrarlo, vuelve a ejecutar el comando para que lo tomen los archivos del agente (`rapid doctor` informa de un `.new` que queda junto a un estándar, información `RAPID1444`). Después regenera los archivos del agente (`AGENTS.md`, `CLAUDE.md`...) como `setup finish`. `--json` da `standards[]` (`file`, `status` y, con `--regenerate`, `action`: `unchanged`, `replaced`, `written`, `stamped` o `new`, y `written`). La marca es un comentario HTML que los archivos del agente omiten. Ver [la base de seguridad](concepts/security-baseline.md#poner-al-día-los-estándares-de-un-proyecto-existente).
- `finish` also writes one workflow per language, `.github/workflows/rapid-security-<language>.yml` named `rapid-security-<language>` (its jobs that read a manifest or a lockfile run in the folder of each component) (from `templates/ci/<python|typescript>-security.yml`: gitleaks, semgrep with the OWASP Top 10 rules, bandit or `pip-audit`/`npm audit`, and for Corporate the SBOM and the signed provenance; every action pinned by full SHA) when the repository is empty and has no such workflow; it never overwrites one. It prints `Rapid OS añadió este workflow; revísalo antes del primer commit: <path>`; with `--json` the payload carries `added_files[]` (`file`, `note`), and the `review_drafts` action carries `planned_files[]` beforehand. See `docs/concepts/security-baseline.md`.
- `finish`: `RAPID1407` while a decision is still open. Otherwise it copies the stack, topology, archetype and security standards to `.rapid-os/standards/` (a standard that already expresses the decision on disk is left untouched), saves `.rapid-os/config.json` (`tools` and `test_command`, other keys kept), rebuilds the agent files, adds the missing lines (`.rapid-os/session.json`, `.rapid-os/scratch/`, `.rapid-os/backups/`, `__pycache__/`, `*.pyc`, `.pytest_cache/`) to an existing `.gitignore` (it never creates one), marks `finished` and returns `done`. Unconfirmed drafts do not block it; they are listed in `unconfirmed_docs[]`. Las decisiones que nadie comprobó en línea con `rapid setup research` tampoco lo bloquean: `--json` las lista en el campo opcional `unverified[]` (`subject`, `id`, `component`), omitido cuando no hay ninguna, y la salida de texto lo dice en una `NOTE`. Running it again changes nothing. A later `set` reopens it.

`rapid validate` keeps reporting the documents: `RAPID1403`/`RAPID1404` stay warnings there (a document edited by hand) and each unconfirmed draft gives one `RAPID1408`.

---

## Complete Diagnostic Code Reference (`RAPIDxxx`)

| Code Range | Domain | Summary |
| :--- | :--- | :--- |
| `TEMPLATE001–003`, `CONFIG001–004`, `STD001–004`, `TOOL001–002`, `ARCH001`, `CTX001–002`, `ENV001`, `MCP001–013` | Legacy / Core Project & MCP | Templates, `.rapid-os/config.json`, `.rapid-os/standards/`, stack/topology consistency, optional `npx` check, and MCP server configuration warnings/errors. |
| `RAPID600–RAPID604` | Phase 1 — Project Intelligence | `.rapid-os/project.json` snapshot validity (`RAPID600` INFO, `RAPID601` invalid JSON, `RAPID602` unreadable, `RAPID603` schema version, `RAPID604` corrupt fact/evidence). |
| `RAPID700–RAPID705` | Phase 2 — Context Compiler | Context compilation (`RAPID700` INFO, `RAPID701` missing required source, `RAPID702` budget exceeded by required sources, `RAPID703` conflict warning, `RAPID704` invalid source/snapshot, `RAPID705` invalid request). |
| `RAPID800–RAPID809` | Phase 3 — Spec Registry | `.rapid-os/specs/` integrity (`RAPID800` INFO, `RAPID801` invalid `spec.json`, `RAPID802` missing revision history, `RAPID803` invalid `revision.json`, `RAPID804` markdown artifact drift, `RAPID805` lifecycle error, `RAPID806` identity error, `RAPID807` not found, `RAPID808` unsafe path, `RAPID809` unreferenced revision warning). |
| `RAPID1000–RAPID1014` | Phase 4 — Execution Policy & Runs | `.rapid-os/policy.json` and `.rapid-os/runs/` (`RAPID1000` INFO, `RAPID1001` invalid `run.json`, `RAPID1002` invalid `contract.json`, `RAPID1003` spec binding mismatch, `RAPID1004` context snapshot mismatch, `RAPID1005` invalid policy, `RAPID1006` policy violation/downgrade, `RAPID1007` run identity/not found, `RAPID1008` unsafe path, `RAPID1009` invalid run transition, `RAPID1010` invalid task transition, `RAPID1011` state history gap/warning, `RAPID1012` invalid `RunState` or transition history, `RAPID1013` invalid gate transition/waiver, `RAPID1014` phase boundary precondition failure). |
| `RAPID1100–RAPID1112` | Phase 5 — Harness Capability Registry | `.rapid-os/harnesses/` and `.rapid-os/capabilities.lock` (`RAPID1100` INFO, `RAPID1101` invalid capability ID, `RAPID1102` invalid `HarnessProfile`, `RAPID1103` profile not found, `RAPID1104` invalid harness ID, `RAPID1105` unsafe path, `RAPID1106` invalid capability support, `RAPID1107` invalid requirement, `RAPID1108` invalid resolution, `RAPID1109` resolution digest mismatch, `RAPID1110` incompatible/unresolved harness under `--require-compatible`, `RAPID1111` invalid/missing lock, `RAPID1112` stale lock warning). |
| `RAPID1200–RAPID1211` | Phase 6 — Evidence Engine | `.rapid-os/evidence/` (`RAPID1200` INFO, `RAPID1201` invalid evidence ID, `RAPID1202` invalid `RunEvidence` schema/digest, `RAPID1203` Run/Contract/State/producer binding mismatch, `RAPID1204` unsafe path, `RAPID1205` copied artifact missing/SHA-256/size mismatch, `RAPID1206` invalid payload, `RAPID1207` invalid task/gate/capability reference, `RAPID1208` sequence gap/duplicate, `RAPID1209` trailing crash-orphan artifact directory warning, `RAPID1210` evidence not found, `RAPID1211` append-only overwrite or unresolved crash-orphan block; in runs of ruleset 4, `RAPID1452` when a record does not chain to the one before it). |
| `RAPID1220–RAPID1229` | Phase 6 — Behavioral Evals | `.rapid-os/evals/` (`RAPID1220` INFO, `RAPID1221` invalid `EvaluationReport` schema, `RAPID1222` report digest mismatch, `RAPID1223` binding or semantic replay mismatch, `RAPID1224` unsafe path, `RAPID1225` `UNVERIFIED` under `--require-pass`, `RAPID1226` `FAIL` under `--require-pass`, `RAPID1227` stale report warning, `RAPID1228` report not found, `RAPID1229` append-only overwrite violation). |
| `RAPID1300–RAPID1339` | Intent layer (porcelain), shortcuts and hooks | Session and run (`RAPID1300` harness fallback, `RAPID1301` missing `test_command`, `RAPID1302` interactive input required, `RAPID1303` playbook, `RAPID1304`–`RAPID1309` session, tasks and project state), approval guard (`RAPID1310`, `RAPID1330`–`RAPID1336`), shortcuts (`RAPID1311`–`RAPID1319`, `RAPID1321`), `rapid check --expect fail` (`RAPID1320`) and Claude Code hooks (`RAPID1337`–`RAPID1339`). See the [diagnostics catalog](troubleshooting/diagnostics.md) for every code. |
| `RAPID1400–RAPID1429` | Catalog, onboarding and architecture | Stack/topology sidecars and setup state (`RAPID1400` informational "valid setup" of `rapid validate`, `RAPID1401` invalid catalog sidecar or question bank, `RAPID1402` stack and topology incompatible, `RAPID1403`/`RAPID1404` drafted document missing a section or over its size (a warning in `validate`, a rejection in `rapid setup doc`), `RAPID1405` a draft over a document a person provided, `RAPID1406` invalid `.rapid-os/setup.json`, `RAPID1407` `rapid setup finish` with decisions left, `RAPID1408` unconfirmed draft, `RAPID1409` custom stack without Runtime/Framework/Testing, `RAPID1410` `standards/business.md` differs from `docs/BUSINESS_RULES.md`, `RAPID1412` template without a sidecar, `RAPID1413` invalid `rapid setup` subcommand, key or value (also `rapid shortcuts` with an unsupported `--global` or an unknown `--only`), `RAPID1414` `rapid` not on the `PATH` while shortcuts or hooks are installed, `RAPID1415` text that lost its accents or `ñ` (`?` between letters) in `rapid setup doc`, `rapid start <mode> --spec-file`, `rapid spec create` or `rapid spec revise`, `RAPID1416` `rapid start` in a folder that is not a git repository). See `docs/troubleshooting/diagnostics.md`., `RAPID1420` a violation of the architecture rule found by `rapid arch check` (or an unreadable `architecture.json`)), `RAPID1421` `security.md` without OWASP ASVS (warning of `rapid doctor`), `RAPID1417` a command that writes state run from the home folder, where `.rapid-os` is the Rapid OS installation and not a project (nothing is written; `rapid doctor` says "No estás en un proyecto" instead), `RAPID1424` text from `--file`/`--spec-file`/stdin that is not valid UTF-8 (nothing is stored), `RAPID1425` a saved spec or onboarding document with UTF-8 read as cp1252 (warning of `rapid doctor`), `RAPID1426` `test_command` that cannot be run (warning of `rapid doctor` and `rapid start`), `RAPID1427` an agent file edited by hand that `rapid setup` regenerates (warning; the copy goes to `.rapid-os/backups/`), `RAPID1423` the code changed after the last `gate.tests` check (`rapid approve` / `rapid finish` refuse, `rapid next` asks for a new check), `RAPID1422` `rapid finish` found, on the final state of the code, a violation of the architecture rule that `gate.architecture` had not seen (no `PASS`, exit 1, the run stays open)) |
