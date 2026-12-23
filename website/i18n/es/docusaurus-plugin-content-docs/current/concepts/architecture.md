---
title: Arquitectura de referencia, el monolito modular
description: La regla de arquitectura con la que arranca todo proyecto, los nombres idiomáticos de cada lenguaje, cuándo un módulo es hexagonal y cómo Rapid OS la verifica en cada run.
---

# Arquitectura de referencia, el monolito modular

Todo proyecto con stack de catálogo arranca como **monolito modular**: módulos por capacidad de negocio, capas dentro de cada módulo y puertos y adaptadores (hexagonal) solo en los módulos que lo justifican. La regla llega al agente como un estándar y Rapid OS la verifica en cada run, en el idioma del stack elegido.

Los stacks `generic`, `custom` y `docs-modern` no reciben la regla. Ver [Stacks y componentes](./stacks.md).

## La regla (igual en todos los lenguajes)

Las responsabilidades no cambian; cambian los nombres y el mecanismo.

- El sistema se organiza en **módulos por capacidad de negocio** (citas, pagos, talleres), nunca en capas globales (`controllers/`, `services/`, `models/` en la raíz).
- Cada módulo tiene una **entrada** (HTTP, eventos), una **aplicación** (casos de uso; aquí viven los puertos si el módulo es hexagonal), un **dominio** (entidades, reglas e invariantes, sin framework web ni ORM), una **infraestructura** (persistencia y adaptadores externos) y **un único contrato público**.
- Dirección de dependencias: entrada → aplicación → dominio; infraestructura → aplicación y dominio (implementa los puertos); el dominio no importa nada de las otras capas ni librerías de framework web, ORM o clientes externos.
- Entre módulos solo se usa el contrato público del otro módulo, nunca sus capas.
- Cada módulo es dueño de sus tablas: otro módulo no las lee ni las escribe directamente.
- `shared/` es un núcleo mínimo (configuración, sesión de base de datos, errores base) y no importa ningún módulo.

No se empieza con microservicios: un monolito modular da los mismos límites con un solo despliegue, y un módulo con contrato público y tablas propias se extrae después si hace falta.

## Los nombres de cada lenguaje

| Stack | Módulos en | Entrada | Aplicación | Dominio | Infraestructura | Contrato público |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `python-fastapi` | `app/modules/<m>/` | `api/` | `application/` | `domain/` | `infrastructure/` | `public.py` |
| `python-django` | `apps/<m>/` (una app por módulo) | `api/` (vistas y serializers) | `services/` | `domain/` | `models.py` | `public.py` |
| `node-nestjs` | `src/modules/<m>/` | `controllers/` | `application/` | `domain/` | `infrastructure/` | `<m>.module.ts` (sus `exports`) o `index.ts` |
| `node-fastify` | `src/modules/<m>/` | `routes/` | `application/` | `domain/` | `infrastructure/` | `index.ts` |
| `hono` | `src/modules/<m>/` | `routes/` | `application/` | `domain/` | `infrastructure/` | `index.ts` |
| `go` | `internal/<m>/` | `http/` | `app/` | `domain/` | `store/` o `adapters/` | el paquete raíz del módulo (identificadores exportados) |
| `rust-axum` | `src/modules/<m>/` | `routes.rs` | `application.rs` | `domain.rs` | `infra.rs` | `mod.rs` (`pub use`); el resto `pub(crate)` |
| `ruby-rails` | `packs/<m>/` (packwerk) | `app/controllers` | `app/use_cases` | `app/domain` (POROs) | `app/models` (Active Record) | `app/public/` |
| `dotnet-aspnetcore` | `src/Modules/<M>/` | `<M>.Api` | `<M>.Application` | `<M>.Domain` | `<M>.Infrastructure` | el proyecto `<M>.Contracts` |
| `java-spring-boot`, `kotlin-spring-boot` | `src/main/{java,kotlin}/com/example/app/<m>/` | `web/` | `application/` | `domain/` | `infrastructure/` | los tipos del paquete raíz del módulo (Spring Modulith) |
| `php-laravel` | `app/Modules/<M>/` | `Http/` | `Application/` | `Domain/` | `Infrastructure/` | `Contracts/` y un ServiceProvider por módulo |
| `nextjs`, `nuxt`, `sveltekit` (servidor) | `src/modules/<m>/` (`server/modules/` en Nuxt, `src/lib/server/modules/` en SvelteKit) | `api/` | `application/` | `domain/` | `infrastructure/` | `index.ts` |

`architecture.md` se genera con los nombres del lenguaje elegido, el árbol de ese stack y una tabla final que mapea cada nombre a su responsabilidad canónica.

### El frontend

Los ocho stacks de frontend (`react-vite`, `nextjs`, `angular`, `vue-vite`, `nuxt`, `svelte-vite`, `sveltekit`, `astro`) organizan por **funcionalidad**: `src/features/<f>/` (`src/app/features/` en Angular, `app/features/` en Nuxt, `src/lib/features/` en SvelteKit) con

| Carpeta | Responsabilidad |
| :--- | :--- |
| `ui/` | componentes |
| `state/` | estado de la funcionalidad |
| `data-access/` | llamadas a la API |
| `model/` | tipos y reglas de presentación |
| `index.ts` | contrato público |

`ui` puede importar `state` y `model`; `state`, `data-access` y `model`; `data-access`, `model`; `model` no importa nada de las otras capas ni un framework de interfaz (`react`, `vue`, `svelte`, `@angular/core`...). Una funcionalidad solo importa el `index.ts` de otra.

### Backend y frontend en el mismo proyecto

Cuando el backend y el frontend son stacks distintos viven en `backend/` y `frontend/` y `architecture.json` trae dos reglas. Cuando un solo framework cubre ambos (`nextjs`, `nuxt`, `sveltekit`) las dos reglas están en la raíz, en `src/modules` y `src/features`. Un proyecto con una sola de las dos usa la raíz.

### Sobre un proveedor BaaS

En `fullstack-baas` la regla del frontend y una regla del componente `baas` están en la raíz del proyecto. El SDK del proveedor (`@supabase/supabase-js` y `@supabase/ssr`, o `firebase` y `firebase-admin`) solo se importa desde la carpeta `data-access` de cada funcionalidad y desde un cliente único en `shared`; un import en otro sitio es una violación `RAPID1420`. Las funciones de servidor del proveedor siguen la regla de módulos: `supabase/functions/<módulo>/` o `functions/src/<módulo>/`, y cada una importa otra solo por su punto de entrada público. `rapid arch check` verifica las dos cosas.

## Cuándo un módulo es hexagonal

Usa puertos en la capa de aplicación y adaptadores en la de infraestructura cuando el módulo integra un sistema externo (pagos, mensajería, IA, correo), cuando su dominio tiene reglas complejas que deben probarse sin infraestructura, o cuando se prevé cambiar de proveedor. Un CRUD simple no lo necesita.

## Cómo llega al proyecto

`rapid setup finish` (y `rapid init`) escribe dos archivos en `.rapid-os/standards/`:

| Archivo | Para quién | Qué contiene |
| :--- | :--- | :--- |
| `architecture.md` | El agente | La regla con el árbol y los nombres de cada stack. Entra al contexto y a los archivos de agente como estándar, sin banner de supuesto. |
| `architecture.json` | Rapid OS | La regla en forma de máquina (ver abajo). |

Si ya existen, no se sobrescriben al terminar de nuevo el onboarding (tu edición se respeta). Si cambias a un stack sin la regla, Rapid OS no borra estos archivos: bórralos tú si ya no aplican.

`architecture.json` guarda `language`, `component`, `modules_root`, `shared_root`, `public_entry`, qué capas puede importar cada capa (`layers`) y las librerías prohibidas en la capa pura (`domain_forbidden_imports`), y desde el catálogo por componentes también `roles` (qué carpeta o paquete es cada capa canónica; `{m}` nombra al módulo), `module_pattern`, `public_contract`, `public_policy` (`entry`: solo el punto público; `root`: todo lo que no sea una capa), `public_dirs`, `namespace_root` (Java, Kotlin, C# y PHP), `aliases` (TypeScript), `pure_layer`, `delegate`, `root` y `rules` cuando hay varias. Los archivos anteriores siguen leyéndose igual. En Java y Kotlin cambia `com.example.app` por tu paquete real; en C# y PHP, `namespace_root` por tu espacio de nombres raíz.

El documento `docs/ARCHITECTURE.md` del onboarding exige las secciones **Módulos**, **Reglas de dependencia** y **Servicios de infraestructura**, y parte de este estándar.

## Cómo se verifica

`rapid arch check` lee los imports de los archivos bajo `modules_root` y `shared_root` e informa cada violación con archivo, línea, import y regla (`RAPID1420`). No ejecuta nada ni añade dependencias:

| Lenguaje | Qué lee |
| :--- | :--- |
| Python | `ast`; si el archivo no se puede parsear (sintaxis más nueva que el Python que ejecuta Rapid OS), sus líneas `import` y `from ... import`, también entre paréntesis y en varias líneas |
| TypeScript y JavaScript | `import`, `export ... from`, `import()` y `require`; el bloque `<script>` de `.vue` y `.svelte` y el frontmatter y los `<script>` de `.astro` |
| Go | `import` (se ignoran los `_test.go`) |
| Java y Kotlin | `import` |
| C# | `using` y las referencias de los `.csproj` (`ProjectReference` y `PackageReference`) |
| Rust | `use` (con `crate::`, `super::` y `self::`) |
| PHP | `use` |
| Dart | `import` y `export` (relativos y `package:`; `package:<namespace_root>/...` es `lib/...`) |
| Swift | `import` (también `@testable import` e `import struct M.T`): nombra un módulo entero, así que solo se comprueban los targets, no las capas dentro de uno (`public_policy: none`: ninguna funcionalidad importa otra) |
| Ruby | no hay imports que leer: delega en `bin/packwerk check` |

Las violaciones son:

- una capa que importa una capa que no le toca;
- un módulo que importa de otro algo distinto de su contrato público;
- `shared` que importa un módulo;
- el `__init__.py` de un módulo de Python que importa algo distinto de su propio `public.py`;
- la capa pura (`domain`, o `model` en el frontend) que importa una librería prohibida.

Los imports se escriben desde la raíz del componente. Cuando un componente vive en una subcarpeta (`backend/` y `frontend/` en un fullstack separado, campo `root` de la regla), el verificador antepone esa carpeta a los imports absolutos de Python (`app.modules...`), a los `aliases` (`@/` es `src/` dentro del componente) y a las rutas `src/...`, de modo que `backend/app/modules/talleres/...` que importa `app.modules.pagos.infrastructure...` es una violación `cross_module`, igual que en un proyecto en la raíz.

Un archivo Python que no se puede parsear nunca se trata como código inválido: el proyecto puede usar un Python más nuevo (por ejemplo `except A, B:` de la PEP 758 en 3.14) que el que ejecuta Rapid OS. Se lee por líneas, `rapid arch check` imprime `WARNING <archivo>: leído sin AST: sintaxis más nueva que el Python de Rapid OS (3.x)` (`warnings[]` en `--json`) y sus imports se juzgan como los de cualquier otro.

Solo cuentan como módulos los directorios de `modules_root`. Sale con 1 si hay violaciones, con 0 si no las hay, si todavía no hay módulos o (con un aviso) si el proyecto no tiene `architecture.json`.

### Ruby on Rails

Rails carga el código por convención: no hay imports que leer. `rapid arch check` ejecuta `bin/packwerk check` y lo dice. Si packwerk no está, avisa (`RAPID1420 packwerk no está disponible...`) y termina con 1: el gate no se da por satisfecho. Instálalo con `bundle add packwerk --group development && bundle binstub packwerk`.

### Herramientas idiomáticas como prueba complementaria

Donde existe la herramienta del ecosistema, `architecture.md` la nombra como prueba complementaria que el scaffold puede añadir: Spring Modulith (`ApplicationModules.of(Application.class).verify()`), packwerk, Deptrac (PHP) y NetArchTest (.NET). El gate sigue siendo `rapid arch check`.

### En un run con worktree

El worktree de un run no tiene `.rapid-os/`: el ledger y la regla viven en el proyecto principal. Si no hay `architecture.json` en el directorio actual y hay una sesión activa cuyo contrato incluye `gate.architecture`, `rapid arch check` lee la regla del proyecto principal (la raíz de la sesión) y analiza el código del directorio actual, es decir, del worktree. Si el run exige el gate y no encuentra la regla en ninguno de los dos sitios, termina con `RAPID1420 el run exige gate.architecture y no hay architecture.json` (exit 1): sin regla, el gate no puede parecer satisfecho. Fuera de un run, sin `architecture.json` sigue siendo exit 0 con un aviso.

### El gate `gate.architecture`

En los runs de `feature`, `bugfix` y `refactor`, si existe `architecture.json`, el contrato incluye el gate de máquina `gate.architecture`. `rapid next` lo propone como una verificación más, igual que `gate.tests`:

```bash
rapid check --gate gate.architecture -- rapid arch check --new-only
```

`rapid finish` no da `PASS` mientras ese gate no esté satisfecho. El gate no se puede dispensar (no es waivable). Nunca desactives ni edites `architecture.json` para que un check pase: cambia el código o pide a la persona que cambie la regla.

## Proyectos existentes

La regla aplica al **código nuevo**, y Rapid OS juzga un run por lo que el run añade. `rapid start` toma una foto de las violaciones que el proyecto ya tiene (archivo, regla e import, sin el número de línea, que cambia al editar) junto a la baseline de tests y la guarda en `session.json` (`start_architecture`). Desde entonces:

- `gate.architecture` (`rapid arch check --new-only`) y la recomprobación final de `rapid finish` fallan solo por violaciones que **no** están en la foto. Las previas se informan como deuda (`N violaciones previas; no bloquean este run`) y se propone `/rapid-refactor`.
- `rapid arch check` a secas sigue listando y fallando por todas. `--json` marca cada violación `new` o `previous` y añade `counts`, `new_only` y `baseline`.
- En un run de **refactor**, una violación previa en un archivo que el run tocó cuenta como nueva: no se puede tocar un archivo y dejarlo violando.
- La foto cuenta ocurrencias: un segundo import idéntico en un archivo que ya tenía uno es nuevo. Fuera de refactor, una violación cuyo archivo el run movió o renombró sigue siendo previa (la deuda se movió, no creció); se empareja por regla e import, así que es neta: borrar un archivo que violaba y añadir otro con el mismo import no cambia nada. En un refactor, mover el archivo es tocarlo, así que cuenta.
- Sin run activo, con un run cerrado o con un run anterior a la foto, todas cuentan como previas y nada bloquea.

La regla aplica al **código nuevo**. En un repositorio con capas globales, `rapid arch check` informa violaciones solo dentro de `modules_root`; no exige migrar. La migración a módulos se hace con `/rapid-refactor`, y en un proyecto nuevo la tarea de scaffold pide un módulo de ejemplo con sus capas y su contrato público.

## Configuración asistida y analizadores nativos

Después de elegir el backend, ejecuta los siguientes comandos desde la raíz del proyecto.

```sh
rapid arch suggest --json
rapid arch suggest --level strict --out rules.json
```

Elige el nivel de exigencia con `--level`. Cada nivel incluye el anterior.

| Nivel | Qué comprueba la propuesta |
| --- | --- |
| `basic` | La capa de dominio no importa las librerías de framework y persistencia que indica `architecture.json`. |
| `standard` (predeterminado) | El código de aplicación tampoco importa módulos `infrastructure` ni librerías de persistencia conocidas. |
| `strict` | Además, cada clase de aplicación que no es un puerto tiene como máximo un método público. |

Para reglas propias, edita el archivo generado o parte de `rapid arch rules`. Ningún nivel genera reglas de patrones como Adapter o Strategy, porque nombran clases y casos de pytest concretos. Elígelas en cada funcionalidad.

Rapid OS toma las carpetas de la arquitectura configurada, propone límites para dominio y aplicación y conserva las reglas del proyecto. Al cambiar de nivel solo se sustituyen las reglas que genera algún nivel. La vista previa incluye `coverage` y `violations`. Un resultado con cero archivos en una capa protege archivos futuros. Comprueba la ruta antes de confiar en esa cobertura. Una regla `custom` sin archivos falla.

`--out` guarda solo `design_rules` en un archivo JSON nuevo, fuera de carpetas ocultas. Si encuentra infracciones devuelve 1 y permite revisar la propuesta. Corrige las rutas o el código. Una persona activa las reglas desde su terminal con `rapid setup set design-rules rules.json` antes de iniciar la tarea. Verifica el resultado con `rapid arch check --json`.

| Backend | Valor de `language` en `layer` y `custom` | Requisito |
| --- | --- | --- |
| FastAPI y Django | `python` (predeterminado) | AST de Python |
| Fastify, NestJS y Hono | `typescript` incluye JS. `javascript` limita el análisis a JS | Node.js y el compilador de TypeScript |
| Spring Boot con Java | `java` | JDK 17 o posterior con `java` en PATH |

Ejecuta `rapid arch rules custom --language typescript` o `rapid arch rules layer --language java` y ajusta el ámbito. Para Node.js instala el compilador desde PowerShell, Bash o Zsh con `npm install --prefix "$HOME/.rapid-os/tools" --ignore-scripts typescript@5.6.3`. También puedes indicar en `RAPID_TYPESCRIPT` la ruta absoluta a un archivo de confianza `typescript/lib/typescript.js` fuera del proyecto. Usa `rapid setup ci --design --regenerate` para revisar la actualización del flujo de CI y adoptar el archivo `.new` cuando corresponda.

Los analizadores leen texto sin compilar ni ejecutar el proyecto. Un error de sintaxis o un analizador ausente en un archivo seleccionado bloquea la comprobación con `RAPID1420`. El análisis estático reconoce importaciones literales, nombres de llamadas y métodos declarados en clases de nivel superior. Las llamadas dinámicas, la herencia y la resolución completa de tipos quedan fuera de su alcance. Las reglas de capa comprueban el límite de un método público por clase salvo en los puertos, importaciones desde `infrastructure` y dependencias de persistencia conocidas según las opciones de `enforce`. Las pruebas de interacción de los patrones requieren FastAPI y pytest.

## Reglas de diseño ejecutables para Python y FastAPI

Las reglas de clase requieren el backend `python-fastapi`; las reglas `layer` y `custom` funcionan con
todos los backends de la tabla anterior. Ejecuta `rapid arch rules` para consultar el catálogo o
`rapid arch rules strategy` para ver uno. Elige las reglas que correspondan a tu proyecto.
Cada regla identifica una clase `target` o un ámbito `scope`. Solo las reglas con el campo `test` requieren pytest
en el proyecto. Rapid OS carga el complemento al verificar las tareas y al ejecutar `gate.tests`.

### Reglas de diseño personalizadas

Ejecuta `rapid arch rules custom` para obtener una plantilla. Por ejemplo, exige que cada clase
de pagos declare `execute` y evita el acceso directo a SQLAlchemy y las llamadas a `os.system`.

```json
{
  "design_rules": [{
    "kind": "custom",
    "id": "payments.operations",
    "scope": "app/modules/payments/application",
    "class_pattern": "*Payment",
    "required_methods": ["execute"],
    "forbidden_methods": ["save"],
    "forbidden_imports": ["sqlalchemy"],
    "forbidden_calls": ["os.system", "print"]
  }]
}
```

Adapta las rutas y conserva las demás reglas del proyecto en `rules.json`. Ejecuta
`rapid setup set design-rules rules.json` en tu terminal y después `rapid arch check --json`.
Busca `custom:payments.operations` en las infracciones y el identificador en `design_coverage`.
También puedes añadir reglas a la especificación de una funcionalidad. Cada identificador debe
tener una única definición entre ambas listas.

Elige al menos una de las cuatro restricciones. Las de importaciones y llamadas cubren todo el
ámbito, incluidas las funciones fuera de las clases. Las importaciones incluyen submódulos. Las
llamadas se comparan por nombre exacto y se resuelven los alias importados a nivel de módulo.
Las llamadas dinámicas y las reasignaciones locales requieren revisión aparte. Las restricciones
de métodos comprueban los declarados directamente en cada clase de primer nivel, incluidos los
asíncronos. Solo estas restricciones aceptan `class_pattern`. La verificación falla si no encuentra
archivos o si se exigen métodos y no coincide ninguna clase. Las reglas personalizadas solo aceptan
datos y nunca ejecutan código del proyecto.

### Cubrir archivos nuevos por capa

Ejecuta `rapid arch rules layer` para obtener una plantilla. Adapta el siguiente JSON, guárdalo
en `rules.json` en UTF-8 y ejecuta `rapid setup set design-rules rules.json` en tu terminal.
El comando reemplaza la lista del proyecto para futuras ejecuciones. Incluye las reglas que quieras conservar.

```json
{
  "design_rules": [
    {
      "kind": "layer",
      "scope": "app/modules/*/application/**",
      "enforce": ["single-responsibility", "dependency-inversion", "repository"]
    },
    {
      "scope": "app/modules/*/domain/**",
      "forbidden_imports": ["fastapi", "sqlalchemy", "requests"]
    }
  ]
}
```

La primera entrada comprueba los archivos Python de la capa de aplicación de todos los módulos.
La segunda prohíbe importar los paquetes indicados y sus submódulos en el dominio, incluso dentro
de funciones o en archivos sin clases. Si hay `scope` y se omite `kind`, se usa `layer`.

| Comprobación de capa en `enforce` | Qué rechaza |
| --- | --- |
| `single-responsibility` | Más de un método público distinto declarado en una clase de nivel superior que no es un puerto |
| `dependency-inversion` | Una importación que incluya el segmento `infrastructure` |
| `repository` | Importaciones directas de las bibliotecas de persistencia enumeradas más adelante |

Un puerto es una clase de Python que hereda directamente de `Protocol`, o de `ABC` o `metaclass=ABCMeta` con todos sus métodos públicos marcados con `@abstractmethod`. En Java es una interfaz o una clase abstracta cuyos métodos públicos son todos abstractos, y en TypeScript una clase abstracta cuyos métodos públicos son todos abstractos. Las interfaces de TypeScript no declaran clases, así que la comprobación no las ve.

Son comprobaciones estructurales. Para exigir inyección y delegación en ejecución, aplica
una regla de clase como `injected-port` o `repository` con su puerto y prueba.

Las rutas parten de la raíz del repositorio, distinguen mayúsculas y usan `/`. Una carpeta incluye
sus subcarpetas. `*` y `?` operan dentro de un segmento. Un segmento `**` abarca cero o más niveles.
Incluye `backend/` si corresponde. Se revisan también los archivos de código que aún no se han añadido
a Git. Se omiten directorios ocultos, `__pycache__` y `node_modules`. Los archivos ilegibles,
la sintaxis inválida y los enlaces inseguros del ámbito bloquean la verificación. Las reglas se acumulan.

El contrato conserva los selectores. `rapid arch check --json` y `rapid finish` vuelven a recorrer
el árbol actual. Consulta `design_coverage` en el JSON para ver el número de archivos y, cuando
corresponda, de clases. Una capa vacía es válida antes de crear su estructura. Si esperabas archivos
y ves un cero, revisa la ruta. Las políticas explícitas cubren también archivos previos con `--new-only`.

### Seleccionar clases por categoría

En cualquiera de las reglas de clase siguientes, sustituye `target` por `scope` y, opcionalmente,
añade `class_pattern`. Esta entrada exige que cada clase coincidente exponga exactamente `execute`.

```json
{
  "kind": "single-responsibility",
  "scope": "app/modules/*/application/**",
  "class_pattern": "*UseCase",
  "methods": ["execute"]
}
```

Sin `class_pattern` se seleccionan todas las clases de nivel superior. Un selector de clase sin
coincidencias bloquea la verificación. Las restricciones de importación cubren el ámbito completo.
Si la regla incluye `test`, la misma prueba de pytest debe ejercitar todas las clases seleccionadas.
Los puertos, implementaciones y consumidores mantienen rutas explícitas. Usa reglas separadas
para contratos diferentes.

### Reglas de clase

| Regla | Qué bloquea la aceptación | Qué debe ejecutar pytest |
| --- | --- | --- |
| `single-responsibility` (SRP) | Métodos públicos distintos de `methods` o una importación de `forbidden_imports` en el módulo | Sin requisito adicional |
| `open-closed` (OCP) | Falta de inyección, inspección del proveedor fuera de la operación o referencia en la clase a un adaptador listado | Delegar en otro proveedor |
| `liskov-substitution` (LSP) | Una operación ausente, sin implementar o incompatible con el puerto objetivo | Llamar al método de todas las implementaciones en una misma prueba de contrato |
| `interface-segregation` (ISP) | Un puerto con operaciones adicionales, ausentes o heredadas | Sin requisito adicional |
| `injected-port` (DIP) | Falta de inyección por constructor o delegación, o construcción de un adaptador listado | Delegar en un sustituto |
| `repository` | Falta de inyección, repositorio incompatible, construcción directa o importación de persistencia prohibida | Usar el puerto con un doble del repositorio |
| `adapter` | La operación pública `operation` debe tener otro nombre y delegar en `method` del puerto inyectado | Usar el puerto desde la operación indicada |
| `decorator` | La firma debe coincidir con la del puerto. Se rechaza la delegación directa sin comportamiento adicional | Invocar el objeto envuelto desde el mismo método |
| `strategy` | Falta de inyección, selección por inspección del proveedor o estrategias incompatibles | Ejecutar cada estrategia a través de la clase objetivo |
| `factory` | Producto ausente, anotación de retorno distinta, creación indirecta o construcción directa en el consumidor | Obtener cada producto mediante la fábrica desde el consumidor declarado |
| `unit-of-work` | Falta la inyección o la confirmación, el puerto no declara `rollback`, se llama a `commit` o `rollback` sobre otro objeto o se importa una librería de persistencia prohibida | Confirmar mediante una unidad de trabajo sustituta |
| `cqrs` | Falta la inyección, el puerto de lectura declara una operación de `forbidden_methods`, la consulta llama a una de ellas o no devuelve nada | Leer mediante un puerto de lectura sustituto |
| `value-object` | No es una dataclass congelada ni un modelo de pydantic congelado, tiene un campo de tipo mutable, no valida lanzando un error o un método modifica la instancia | Ninguna |

Para SRP e ISP, `methods` enumera exactamente los métodos públicos definidos en la clase.
Por ejemplo, `["execute"]` detecta un nuevo método `export()`. Determinar si `execute()` hace
demasiadas cosas requiere revisar su contenido. SRP y Repository aceptan prefijos de módulos
en `forbidden_imports`. Repository también revisa `sqlalchemy`, `sqlmodel`, `sqlite3`, `asyncpg`,
`psycopg`, `psycopg2` y `pymongo` en todo el archivo objetivo.

Unit of Work usa `method` para la operación de confirmación, y el puerto también debe declarar `rollback`. Rechaza
las mismas importaciones de persistencia que Repository. Indica las unidades de trabajo concretas en `adapters` para
que la prueba tenga que usar un sustituto. CQRS cubre el lado de las
consultas. `forbidden_methods` indica las operaciones de escritura que el puerto de lectura no puede declarar y la
consulta no puede llamar. Usa `repository` o `unit-of-work` para el lado de los comandos.
Value Object admite `@dataclass(frozen=True)` o un modelo de pydantic con `model_config = ConfigDict(frozen=True)`.
Valida en `__post_init__` o en un `field_validator` o `model_validator` de pydantic que lance un error. Los campos de
tipo `list`, `dict`, `set` o sus variantes de `typing` y `collections` fallan. Con `scope`, una sola regla cubre
todos los objetos de valor de una carpeta como `app/modules/*/domain/value_objects/**`.

Usa `ruta.py:Clase` en `target`, `port`, `consumer` y cada elemento de `implementations`.
LSP y Strategy requieren al menos dos implementaciones distintas. Cada una debe definir
las operaciones públicas del puerto con los mismos nombres de parámetros, forma de llamada,
opcionalidad y modalidad síncrona o asíncrona. La comprobación no infiere la varianza de tipos
ni las poscondiciones de negocio. En Factory, anota el retorno con el puerto del producto
y devuelve cada producto directamente, por ejemplo con `return Card()`.

### Ejemplo con inyección por constructor

Ejecuta `rapid arch rules injected-port`. Guarda este objeto en `rules.json` en UTF-8.
Ajusta las clases, la prueba y las rutas desde la raíz del repositorio. Incluye `backend/` si corresponde.

```json
{
  "design_rules": [{
    "kind": "injected-port",
    "target": "app/modules/payments/application/charge.py:Charge",
    "port": "app/modules/payments/application/ports.py:Gateway",
    "parameter": "gateway",
    "method": "pay",
    "adapters": ["Stripe"],
    "test": "tests/test_payment.py::test_substitution"
  }]
}
```

- **Proyecto.** Desde tu terminal, ejecuta `rapid setup set design-rules rules.json` después de elegir
  el stack. Consulta las reglas con `rapid setup show --json`. Una lista vacía las retira para futuras
  ejecuciones. Se aplican a feature, bugfix y refactor.
- **Feature.** Incluye el mismo campo `design_rules` en el JSON de `rapid start feature --spec-file feature.json`
  o pasa cada objeto mediante `rapid spec create --design-rule-json`. El contrato fija la unión de las reglas
  al inicio. El agente recibe las obligaciones en las notas de `rapid next --json`.

```python
# app/modules/payments/application/ports.py
from typing import Protocol

class Gateway(Protocol):
    def pay(self, amount: int) -> int: ...

# app/modules/payments/application/charge.py
from .ports import Gateway

class Charge:
    def __init__(self, gateway: Gateway):
        self.gateway = gateway

    def execute(self, amount: int) -> int:
        return self.gateway.pay(amount)

# tests/test_payment.py
from app.modules.payments.application.charge import Charge

class FakeGateway:
    def pay(self, amount):
        return amount + 42

def test_substitution():
    assert Charge(FakeGateway()).execute(7) == 49
```

`rapid arch check --json` informa las infracciones con `RAPID1420`. El puerto debe ser un Protocol
o una ABC con un método abstracto, declarados en el nivel superior del archivo. El constructor exige
el parámetro anotado y lo asigna directamente a un atributo de instancia. El caso de uso debe delegar
en ese atributo. La lista opcional `adapters` prohíbe construir esas clases por nombre en el caso de uso.
Un archivo ausente, un error de sintaxis o una regla de diseño incumplida bloquean incluso con `--new-only`.
Las importaciones mantienen su comparación con la deuda inicial. `rapid finish` repite el análisis y
comprueba que la evidencia siga vigente.

### Reglas de diseño al cerrar tareas

`rapid task done T001` comprueba todas las reglas de diseño del contrato en el espacio de trabajo
activo antes de cerrar la tarea. Los selectores quedan fijados al inicio y se buscan archivos
nuevos en cada comprobación. Si falta una clase obligatoria o un selector de clases no encuentra
coincidencias, la primera tarea queda abierta. Usa `layer` para carpetas que recibirán código
en tareas posteriores.

Con `--no-check` siguen siendo obligatorias las comprobaciones estructurales. Para reglas con
`test`, Rapid OS mantiene en la selección de pytest los casos declarados aunque se omitan los
ordinarios. Así, la prueba de reproducción de un bugfix puede seguir en rojo. La tarea de corrección
siempre ejecuta la suite completa. Con reglas exclusivamente estáticas, omitir las pruebas no genera
evidencia de ejecución y la tarea puede quedar sin verificar.

Ante `RAPID1420`, revisa el archivo, la línea y la regla o las interacciones que faltaron en pytest.
Corrige el código y repite `rapid task done T001`. Usa `--json` para ver el estado actual, la revisión,
el diagnóstico y las infracciones estructurales. Si las pruebas introducen una infracción,
el cierre también queda bloqueado. La evidencia de la tarea deja pendientes los controles finales
`gate.tests` y `gate.architecture`.

### Verificación del comportamiento

En cada campo `test` usa el identificador exacto de una prueba de pytest sin parametrizar.
Compruébalo con `pytest --collect-only -q`. Varias reglas pueden compartir una prueba si su cuerpo
ejercita todas las interacciones. Para dependencias inyectadas, construye el caso de uso en la prueba
o en su preparación y usa métodos de instancia de Python que reciban `self`. Por ejemplo, la prueba
de Strategy puede recorrer `(Card(), Wallet())` y verificar `Charge(strategy).execute(9) == 9` para cada una.

Al ejecutar `rapid check --gate gate.tests`, una prueba omitida o marcada como fallo esperado,
la ausencia del complemento, otro perfilador activo o una interacción sin observar bloquean
la verificación incluso si pytest termina con éxito. El complemento observa llamadas de Python
en el hilo de pytest. La evidencia registra los identificadores aprobados en `design_tests`.
Revisa las aserciones y las ramas sin ejecutar. Las importaciones dinámicas, las llamadas indirectas
y el trabajo en otros hilos o procesos quedan fuera del alcance de estas comprobaciones.

### Protección de reglas de diseño en CI

Cuando una ejecución empieza con reglas de diseño, el contrato registra las reglas del proyecto,
el backend, el perfil de arquitectura, la exigencia de las pruebas, el comando de pruebas ya
configurado y el workflow de diseño instalado. Para las reglas por carpeta también registra las
rutas de código y las clases de primer nivel que coinciden, además de las funciones de primer nivel
para `layer` y `custom`. Mover o renombrar uno de esos símbolos rompe el contrato aunque otras clases sigan
cumpliendo el selector. Puedes modificar la implementación y añadir archivos.

Para los casos de pytest declarados, Rapid compara la firma, los decoradores y la secuencia original
de instrucciones mediante el árbol de sintaxis de Python. Puedes añadir comentarios, agregar
comprobaciones al final o crear otras pruebas. Eliminar o sustituir comprobaciones existentes,
cambiar un `conftest.py` protegido o introducir una configuración de pytest incompatible bloquea
la verificación. Las nuevas pruebas deben incluir una comprobación reconocible. Por ejemplo,
`assert True` y `assert valor == valor` son insuficientes. Revisa los traslados intencionales,
las reescrituras de pruebas y los cambios de política por separado con los responsables de la base.
Un hallazgo `design-guard` identifica la entrada protegida. Restáurala y repite la comprobación.
Ni `--no-check` ni `--new-only` permiten omitirla.

Para verificar un cambio sin depender de una ejecución local, usa una instalación revisada de
Rapid OS y una copia de confianza en un directorio separado. Por ejemplo, desde la raíz del
proyecto que quieres evaluar, ejecuta

```bash
git worktree add --detach ../base origin/main
rapid arch ci --base-dir ../base --json
```

La base debe tener en control de versiones `.rapid-os/config.json` con las `design_rules` del
proyecto, `.rapid-os/setup.json` con un backend que admita esas reglas y `.rapid-os/standards/architecture.json`.
CI aplica los selectores de la base al cambio, incluidos los nuevos archivos que coincidan.
Ejecuta los casos de pytest declarados con el intérprete del verificador e ignora el comando
de pruebas del proyecto. Instala las dependencias de las pruebas en ese entorno. Las reglas de TypeScript y JavaScript
necesitan además Node.js y el compilador de TypeScript, y las de Java, JDK 17 o posterior. Las reglas
exclusivas de una funcionalidad quedan en el contrato local. El código de salida 1 indica que
falló la verificación. Consulta `violations` y `error` en el JSON.

Para GitHub Actions, ejecuta `rapid setup ci --design` y revisa `.github/workflows/rapid-design.yml`.
Si hay ediciones locales, se conservan. Con `--regenerate` la propuesta de reemplazo de un archivo
editado se guarda en `rapid-design.yml.new`. Asigna a la variable del repositorio `RAPID_OS_COMMIT`
el SHA completo de 40 caracteres de un commit revisado de Rapid OS que contenga `arch ci`.
Si necesitas más dependencias, incluye en la base de confianza `.rapid-os/design-requirements.txt`
con las versiones exactas y los hashes de pip.
Con los backends Fastify, NestJS y Hono, el workflow instala el compilador de TypeScript y define
`RAPID_TYPESCRIPT`. Las comprobaciones de Java usan el JDK del runner, que debe ser 17 o posterior.

Exige la comprobación de diseño antes de fusionar y la revisión de los responsables para cambios
en el workflow y la política. Cuando esté disponible, exige un workflow obligatorio administrado
fuera del cambio propuesto. El archivo generado por sí solo no impide que un colaborador modifique
el trabajo de CI. Usa un entorno aislado sin secretos. Pytest ejecuta código del proyecto y estas
reglas no pueden garantizar la calidad de todas las aserciones ni aislar código Python arbitrario.

## Límites

- Los imports se resuelven desde la raíz del proyecto; un alias propio fuera de los de `architecture.json` (`aliases`) no se reconoce.
- Go resuelve un import buscando la carpeta de los módulos (`internal`) dentro de la ruta, así que no necesita leer `go.mod`.
- Las reglas fuera de las comprobaciones de importaciones y diseño configuradas, como la propiedad de tablas, requieren verificación adicional.
