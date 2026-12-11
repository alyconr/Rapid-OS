# Despliegue

Rapid OS genera y verifica los artefactos de despliegue; nunca despliega. El despliegue lo hace tu pipeline de CI/CD después del merge, o una persona. El onboarding ofrece un documento opcional, `docs/DEPLOYMENT.md`, el último de la lista, con las secciones `Destino`, `Configuración y secretos`, `Servicios gestionados` y `Verificación y reversión`. La primera pregunta es la plataforma: `aws`, `azure`, `gcp`, `vercel`, `cloudflare`, `netlify`, `firebase-hosting`, `render`, `railway` o `dokploy`.

Para preparar el despliegue en sí (Terraform, el pipeline de CI/CD para GitHub Actions, GitLab CI o Jenkins, el Dockerfile o `wrangler.toml`), usa el [shortcut `/rapid-deploy`](./modes/deploy.md). Analiza el repositorio (con CodeGraph si el proyecto está indexado), pregunta tu perfil (prototipo, MVP o corporativo), recomienda 2-3 opciones (en capas gratuitas para un prototipo) y después genera y verifica los archivos en un run gobernado:

```bash
rapid deploy recommend --json   # solo lectura: opciones ordenadas para este repositorio
rapid deploy scaffold           # en un run de despliegue: escribe los archivos en su workspace
rapid deploy verify             # los comprueba; sale con 1 si falla una comprobación
```

Una app móvil no se aloja: va a la App Store y a Google Play. `rapid deploy recommend` lista esas opciones aparte, en `mobile_options` (`eas` para Expo, `fastlane` para cualquier stack móvil), con el coste de las cuentas de las tiendas y su fuente. Un proyecto con backend y app ejecuta `/rapid-deploy` dos veces: una para el hosting y otra para las tiendas. Rapid OS nunca construye, firma ni publica la app. Consulta el [modo deploy](./modes/deploy.md#publicación-en-las-tiendas).

Si la persona prefiere decidirlo después, lo omite (`rapid setup doc deployment --skip`) y lo retoma cuando quiera:

```bash
rapid deploy --target railway       # imprime la plantilla de la plataforma (no escribe nada)
rapid setup doc deployment --reopen # reabre el documento del proyecto
```

`rapid deploy` ya no escribe `DEPLOY.md`: imprime la guía de la plataforma en el idioma en vigor y el comando para reabrir el documento. Las guías inglesas están en `templates/deploy/<plataforma>.md`; las españolas, en `templates/deploy/<plataforma>.es.md`. Una plataforma desconocida es `RAPID1413`.

## Plataformas y servicios

Las plantillas citan las páginas oficiales consultadas. Donde la documentación consultada no documenta un servicio gestionado, la plantilla lo dice ("sin servicio gestionado") y el servicio se aloja como contenedor propio.

| Plataforma | Destino | database | cache | queue | stream |
|---|---|---|---|---|---|
| aws | ECS con Fargate (App Runner ya no admite clientes nuevos) | RDS (PostgreSQL, MySQL, MariaDB); DocumentDB es compatible con MongoDB | ElastiCache (Valkey, Redis OSS) | Amazon MQ (RabbitMQ) | MSK (Kafka) |
| gcp | Cloud Run (desde el código en un prototipo; si no, imagen en Artifact Registry) | Cloud SQL (PostgreSQL, MySQL); Firestore | Memorystore | Pub/Sub o Cloud Tasks | fuera de Google Cloud (o Pub/Sub) |
| azure | Container Apps o App Service | PostgreSQL y MySQL flexible server; Cosmos DB for MongoDB | Azure Managed Redis | Service Bus (no es RabbitMQ) | Event Hubs con endpoint Kafka |
| vercel | Frontend y funciones; no una API con conexiones persistentes | Marketplace (Neon, Supabase, MongoDB Atlas...) | Marketplace (Upstash, Redis Cloud) | fuera de Vercel | fuera de Vercel |
| cloudflare | Workers con Static Assets; API en Workers (Hono), FastAPI en Python Workers solo con acceso a datos síncrono | Hyperdrive hacia un PostgreSQL o MySQL externo; D1 para SQLite | KV (no es Redis) | Queues (no es RabbitMQ) | fuera de Cloudflare |
| render | Web service Docker y private services | Render Postgres | Render Key Value (Valkey) | contenedor con disco | contenedor con disco |
| railway | Servicios en un proyecto con red privada | Plantilla de PostgreSQL (un nodo) | contenedor con volumen | contenedor con volumen | contenedor con volumen |
| dokploy | Servidor propio con Docker y Traefik | PostgreSQL, MySQL, MariaDB, MongoDB | Redis | compose | compose |

**Vercel** sirve frontend y funciones con duración máxima por invocación; una API con WebSockets o procesos largos va en otra plataforma. Los secretos viven siempre en el gestor de la plataforma, nunca en el repositorio.

**Cloudflare** recomienda Workers con Static Assets para proyectos nuevos; Pages sigue funcionando. Un Worker se ejecuta por petición, no como un proceso persistente, así que un stack que lo necesita va a otra plataforma o a Cloudflare Containers, con el frontend en Cloudflare. FastAPI corre en Python Workers solo con acceso a datos síncrono: cuando la opción de acceso a datos del backend (la recomendada para el motor si no se eligió ninguna) no encaja en Workers, o un servicio decidido no tiene equivalente allí (RabbitMQ y Kafka pasan a Queues, Redis y Valkey a KV, MongoDB queda fuera de Cloudflare), la acción de `deployment` trae una nota en `platform_notes.cloudflare`, que informa y no bloquea nada. `rapid deploy --target cloudflare` imprime la plantilla, y el escáner reporta `wrangler.toml`, `wrangler.json` y `wrangler.jsonc` como el proveedor `cloudflare`.
