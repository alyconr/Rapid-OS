# Deployment on Cloudflare

Starting point for docs/DEPLOYMENT.md. Rapid OS does not deploy; you do.

## Target
- **Static or SSR frontend**: Workers with Static Assets, Cloudflare's recommended path for new projects. Pages remains available and is suitable for an existing project already there; Cloudflare recommends Workers for new projects.
- **API on Workers**: Hono is a natural fit (stack hono). A Worker is not a persistent process: it runs per request in a V8 isolate, with a 128 MB memory limit and per-request CPU limits (10 ms on Free; up to 5 minutes on Paid).
- **FastAPI on Python Workers**: use asgi.entrypoint and pywrangler, and synchronous data access only: Cloudflare does not support async SQLAlchemy because greenlet is unavailable. Hyperdrive requires compatibility_date 2026-09-08 or later.
- **Stacks that need a persistent process**: run the API on another platform (aws, azure, render, railway, or dokploy) and the frontend on Cloudflare. Cloudflare Containers are another option: they run container images controlled by a Worker on the Workers Paid plan.

## Configuration and secrets
- Cloudflare recommends wrangler.jsonc for new projects: vars, bindings, environments (env.<name>), compatibility_date, and compatibility_flags. vars and bindings are not inherited; declare them in each environment.
- Starting with compatibility_date 2026-08-04, Node.js compatibility is enabled without a flag. Earlier dates need nodejs_compat, which database drivers require.
- Add secrets with wrangler secret put <NAME>; never put them in wrangler.jsonc or code.
- Locally, use either .dev.vars or .env alongside the Wrangler configuration. Add .dev.vars* and .env* to .gitignore; never commit them.

## Managed services
| Role | Option |
|---|---|
| database (postgresql, mysql) | Hyperdrive to an external database (Supabase, Neon, etc.) with pooled connections. From JS/TS: pg >= 8.16.3 (recommended) or postgres >= 3.4.5; mysql2 >= 3.13.0 |
| database (mariadb) | Hyperdrive supports MariaDB, but no data-access option in this catalog documents it from Workers: use MySQL or PostgreSQL |
| database (sqlite) | D1, with SQLite semantics and its own migrations (wrangler d1 migrations) |
| queue (rabbitmq), stream (kafka) | Cloudflare Queues, with different semantics: at-least-once delivery, batches, and retries; consumers must be idempotent |
| object-storage | R2 |
| cache (redis, valkey), key-value | Workers KV for frequently read key-value data: eventual consistency and no atomic operations; it is not Redis (a change can take 60 seconds or more to reach other locations) |
| realtime, WebSockets | Durable Objects with the WebSocket hibernation API |
| database (mongodb) | Cloudflare has no documented MongoDB service, and Hyperdrive connects only to PostgreSQL and MySQL: host it outside Cloudflare |

## With Supabase
- Create the Hyperdrive configuration with Supabase's **Direct connection** string, not a pooler string: Hyperdrive manages the pool. Connect from the Worker with pg or Postgres.js, not the Supabase JavaScript client.
- Use Realtime from the client with the Supabase SDK in the browser.
- Do not deploy migrations or Edge Functions with Wrangler. From CI, use the Supabase CLI (supabase link --project-ref <id>, supabase db push, supabase functions deploy), with SUPABASE_ACCESS_TOKEN and SUPABASE_DB_PASSWORD stored as CI secrets.

## Verification and rollback
- For a gradual deployment, wrangler versions upload uploads a version without deploying it, then wrangler versions deploy distributes traffic by percentages between two versions. wrangler deploy sends the new version to 100%.
- Rollback: wrangler rollback (or the dashboard) returns 100% of traffic to an earlier version. It does not change connected resources; if the data schema changed between versions, the earlier code may fail.

## Official sources
- https://developers.cloudflare.com/workers/best-practices/workers-best-practices/
- https://developers.cloudflare.com/workers/static-assets/
- https://developers.cloudflare.com/pages/
- https://developers.cloudflare.com/workers/reference/how-workers-works/
- https://developers.cloudflare.com/workers/platform/limits/
- https://hono.dev/docs/getting-started/cloudflare-workers
- https://developers.cloudflare.com/workers/languages/python/packages/fastapi/
- https://developers.cloudflare.com/hyperdrive/examples/python-workers/
- https://developers.cloudflare.com/containers/
- https://developers.cloudflare.com/workers/wrangler/configuration/
- https://developers.cloudflare.com/workers/configuration/environment-variables/
- https://developers.cloudflare.com/workers/runtime-apis/nodejs/
- https://developers.cloudflare.com/workers/configuration/secrets/
- https://developers.cloudflare.com/hyperdrive/
- https://developers.cloudflare.com/hyperdrive/reference/supported-databases-and-features/
- https://developers.cloudflare.com/hyperdrive/examples/connect-to-postgres/
- https://developers.cloudflare.com/hyperdrive/examples/connect-to-mysql/
- https://developers.cloudflare.com/d1/
- https://developers.cloudflare.com/d1/reference/migrations/
- https://developers.cloudflare.com/queues/
- https://developers.cloudflare.com/queues/reference/delivery-guarantees/
- https://developers.cloudflare.com/r2/
- https://developers.cloudflare.com/kv/concepts/how-kv-works/
- https://developers.cloudflare.com/durable-objects/best-practices/websockets/
- https://developers.cloudflare.com/hyperdrive/examples/connect-to-postgres/postgres-database-providers/supabase/
- https://supabase.com/docs/guides/realtime
- https://supabase.com/docs/guides/functions/deploy
- https://supabase.com/docs/guides/deployment/managing-environments
- https://developers.cloudflare.com/workers/versions-and-deployments/
- https://developers.cloudflare.com/workers/versions-and-deployments/gradual-deployments/
- https://developers.cloudflare.com/workers/versions-and-deployments/rollbacks/