---
title: Prototipos y hackathons
description: El arquetipo prototype para pruebas de concepto, prototipos de fin de semana y hackathons. Trae un onboarding corto, un monolito por capas, un piso de seguridad que no se relaja y un CI que solo bloquea por secretos.
---

# Prototipos y hackathons

El arquetipo `prototype` es para el trabajo cuyo objetivo es aprender: una prueba de concepto, un prototipo de fin de semana, un hackathon. Pide menos, te deja descubrir la implementación sobre la marcha y mantiene un piso de seguridad que no se relaja.

Elígelo durante el onboarding (`/rapid-init`) o con:

```bash
rapid setup set archetype prototype
```

## Qué cambia respecto de `mvp`

| | `prototype` | `mvp` |
| :--- | :--- | :--- |
| Documentos del onboarding | Solo el brief, escrito como la hipótesis. Los demás se omiten. | Brief, reglas de negocio, modelo de datos, arquitectura y despliegue |
| Comando de test | Opcional (`none` vale) | Se pide |
| Arquitectura | Monolito por capas: las capas del stack una sola vez, sin módulos | Monolito modular: módulos por capacidad de negocio |
| Chequeo de arquitectura | `rapid arch check` avisa | `gate.architecture` bloquea un run |
| Seguridad | La base como práctica, más un piso que no se relaja | OWASP ASVS 5.0.0 L1 |
| CI | Bloquea por secretos (gitleaks); la auditoría de dependencias solo avisa | Secretos, análisis estático y dependencias |
| Perfil de deploy | `prototype` (plataformas de demo, sin producción) | `mvp` |

## El onboarding corto

Con `prototype`, `rapid setup set archetype prototype` marca como omitidos todos los documentos salvo el brief. Puedes escribir cualquiera más tarde con `rapid setup doc <id> --reopen`. El brief pasa a ser la hipótesis:
- qué quieres probar;
- cómo sabrás si funcionó;
- qué queda fuera.

El comando de test se sigue proponiendo a partir del stack; responde `none` si todavía no quieres tests.

## El monolito por capas

Un prototipo arranca con las capas de su stack una sola vez, en la raíz del código, sin módulos. Por ejemplo:
- FastAPI: `app/api`, `app/application`, `app/domain`, `app/infrastructure`;
- React: `src/ui`, `src/state`, `src/data-access`, `src/model`.

`architecture.json` lleva `"layout": "layered"`, y `architecture.md` describe las capas con los nombres del stack. `rapid arch check` sigue comprobando dos cosas:
- la dirección entre capas, por ejemplo que el dominio no importe la infraestructura;
- que la capa pura (el dominio, o el modelo en un cliente) no importe ningún framework.

No hay módulos que cruzar. En un prototipo el chequeo solo avisa.

Seis stacks mantienen su regla modular, porque sus módulos no se pueden leer como capas:
- Django (una app por módulo);
- Rails (packwerk);
- .NET (un proyecto por capa y módulo);
- la app de Swift (un target por funcionalidad);
- las funciones de Supabase y Firebase.

## Explorar

Un prototipo no tiene runs: `rapid start` se niega con `RAPID1461`. Pídele al agente `/rapid-explore` con lo que quieres probar:

```text
/rapid-explore ¿Podemos contestar los correos de soporte usando solo la documentación? --timebox 48h
```

El agente abre una sesión con `rapid explore start "<hipótesis>" --timebox 48h --testing off`, construye en pasos pequeños y registra cada paso en el diario. `rapid next` y `rapid explore status` muestran:
- el tiempo restante;
- los archivos cuyo contenido cambió desde la última nota (o desde que empezó la sesión);
- una violación nueva de las capas;
- una clave de API en el cliente.

Nada de eso bloquea. Con los hooks instalados, el hook de stop le recuerda al agente una vez por turno que anote lo que cambió. Cuando vence el timebox no se corta nada: el agente propone cerrar o ampliar (`rapid explore extend 4h`), y `rapid doctor` lo menciona (`RAPID1464`). La sesión termina con una respuesta:

```bash
rapid explore end --outcome validated --conclusion "Funciona para el 80% de los correos; el resto necesita a una persona"
```

El resultado es `validated`, `refuted` u `open`, y queda en el diario como nota `learning`. Hay una sesión activa a la vez; abre otra para la siguiente hipótesis.

### Explorar en un proyecto `mvp` o `corporate`

No hace falta un proyecto aparte para probar una idea. En un proyecto `mvp` o `corporate`, `/rapid-explore` funciona igual, con una diferencia: el código de la exploración no está gobernado, así que nunca va en tu checkout.

- `rapid explore start` crea un worktree junto al checkout, `../<repo>-explore-E001`, en la rama `rapid/explore-E001`. El agente escribe y hace commits ahí; tu checkout no cambia.
- Las notas van al mismo diario, con el commit y los archivos del worktree.
- Mientras la sesión está activa, no se puede iniciar un run (`RAPID1460`).
- Al cerrarla, el worktree y su rama quedan como referencia. El código entra al producto con un run normal (`/rapid-feature`), con sus tests y tu aprobación, como es habitual con un *spike*.
- Pide ese run a partir de la exploración (`/rapid-feature desde E001`): el agente ejecuta `rapid start feature --from-exploration E001` y redacta la spec con la hipótesis, la conclusión y las notas, sin repetir los callejones sin salida. El run parte de tu checkout, no de la rama de la exploración, y el diario registra que viene de `E001`.
- En un proyecto `corporate`, lee `JOURNAL.md` y séllalo antes (`rapid note seal`, ver [el diario](#el-diario)): un run no parte de una exploración cuyas notas nadie avaló (`RAPID1466`).
- Cuando ya no lo necesites, retira el worktree en tu terminal con `rapid explore clean E001`. La rama se conserva salvo que añadas `--delete-branch`.

## El diario

Un prototipo deja una conclusión, no solo código. Mientras construye, el agente registra cada paso con `rapid note`, en una frase:

```bash
rapid note decision "SQLite en vez de Postgres: un archivo, basta para la demo"
rapid note learning "La API del proveedor responde en 2 s; hace falta una caché"
rapid note dead-end "WebSockets por el proxy del plan gratuito: las conexiones se cortan"
rapid note debt "Sin validación de entrada en /upload"
rapid note question "¿Aguanta el plan gratuito del proveedor 50 usuarios?"
```

Cada nota guarda la hora, el commit, quién la escribió y los archivos cambiados desde la nota anterior. `JOURNAL.md`, en la raíz del proyecto, las reúne por tipo; súbelo con el código. Las notas están encadenadas: si una se cambia, se quita o se inserta a mano, `rapid doctor` y `rapid validate` lo reportan con `RAPID1459`. `rapid note list` las muestra, y `rapid note` funciona también en `mvp` y `corporate`.

Para responder por lo que dice el diario, séllalo en tu terminal después de leerlo:

```bash
rapid note seal
```

El sello es tu firma SSH (la clave de las [aprobaciones firmadas](./signed-approvals.md)) sobre la última nota, y la cadena hace que cubra todas las anteriores. Se guarda en `.rapid-os/journal/seals.jsonl`; súbelo con el diario. Una nota cambiada después del sello, o una clave sustituida en `allowed_signers`, lo rompe: `rapid doctor` y `rapid validate` lo reportan con `RAPID1465`. El agente no puede sellar (`RAPID1310`).

## El piso de seguridad

El `security.md` de un prototipo no verifica un nivel de ASVS. Mantiene la base como buena práctica y empieza con un piso obligatorio:
- **Ningún secreto en el repositorio.** Las claves van en `.env`, ignorado por git, o en el gestor de secretos de la plataforma. El CI ejecuta gitleaks en cada cambio. `rapid doctor` avisa con `RAPID1458` cuando git versiona un `.env` o no lo ignoraría.
- **Ninguna clave de API en el cliente.** Ninguna clave de modelos de IA, pagos o nube va en el código del frontend o del móvil, ni en una variable pública (`NEXT_PUBLIC_*`, `VITE_*`, `EXPO_PUBLIC_*`, `NUXT_PUBLIC_*`, `PUBLIC_*`, `REACT_APP_*`). `rapid doctor` avisa con `RAPID1463`, en todos los arquetipos. Quedan fuera las claves públicas por diseño: la publicable o anon de Supabase, la configuración web de Firebase, la publicable de Stripe.
- **Solo datos ficticios.** Nada de datos personales reales ni de clientes, ni copias de bases de producción.
- **Nada de producción.** El perfil de deploy es `prototype`: plataformas de demo, nunca cuentas, bases ni tiendas de producción.
- **Dependencias fijadas.** Mantén un lockfile versionado. El CI lo audita y avisa de las vulnerabilidades conocidas sin fallar.

## Después del prototipo

### La demo

`rapid prototype summary` escribe `DEMO.md`, que cuenta:
- la hipótesis y su resultado;
- los commits y archivos del prototipo;
- cada tipo de nota;
- los próximos pasos.

Sale solo de los hechos, así que puedes repetirlo cuando quieras. Pídele al agente que pula la redacción para una demo o un pitch.

### Graduar a `mvp`

Cuando el prototipo pasa a ser un producto, ejecuta esto en tu propia terminal (el agente no puede):

```bash
rapid prototype graduate
```

Después de tu `s`:
- El proyecto pasa a `mvp`: runs gobernados con tests y tu aprobación.
- La arquitectura sigue como monolito por capas, y desde ahora `gate.architecture` la comprueba en cada run.
- `coding-rules.md` y `security.md` se regeneran, con copias en `.rapid-os/backups/`.
- Los documentos que el prototipo omitió se piden de nuevo: `/rapid-init` los redacta a partir de `JOURNAL.md` y `GRADUATION.md`, y tú los confirmas.
- `GRADUATION.md` lista:
  - las violaciones de capas abiertas;
  - la deuda y las preguntas;
  - lo que le falta a un mvp (un comando de test, `rapid setup ci --regenerate`);
  - las decisiones del prototipo.

El diario se conserva. Si tienes la firma configurada en tu máquina, graduar también lo sella con tu clave.

Una vez que el prototipo tuvo una sesión de exploración, graduarlo es la única forma de salir de `prototype`: `rapid setup set archetype mvp` se niega con `RAPID1461`. Antes de cualquier sesión todavía puedes corregir el arquetipo elegido en el onboarding. En sentido contrario, convertir un proyecto `mvp` o `corporate` en prototipo quita las aprobaciones humanas, así que solo puedes hacerlo tú, en tu propia terminal.

### De capas a módulos

Cuando el producto crezca, agrupa el código por capacidad de negocio. En tu terminal:

```bash
rapid setup set architecture-style modular
```

Reescribe `architecture.json` y `architecture.md` con la regla modular del stack y deja copias `.bak`. Después un run `/rapid-refactor` mueve el código; su `gate.architecture` comprueba la regla nueva. Seguir por capas también es válido: `rapid doctor` solo lo menciona (`RAPID1462`).

## TDD selectivo

En la CLI directa, sin opción se usa `off`. `adaptive` pregunta por `tdd` u `off` en una terminal interactiva. En scripts y con `--json` indica la opción final. `/rapid-explore` propone una estrategia y espera confirmación si no se indicó una elección final. `action.observed_test_files` enumera los archivos detectados y `action.testing_warnings` contiene avisos sin bloqueo.

Si la hipótesis incluye reglas o cálculos, empieza con una prueba que falle por la razón esperada. Prueba la lógica por separado de la interfaz. En una exploración visual las pruebas son opcionales. `DEMO.md` y `GRADUATION.md` separan la estrategia de los archivos observados. Registrar archivos no demuestra ejecución ni orden rojo → verde. La graduación también revisa los archivos de pruebas que siguen en el proyecto. Revisa los borradores antes de establecer la línea base del primer `/rapid-feature`. [Practica el flujo](../tutorials/adaptive-tdd-lab.md).
