# Deployment on Vercel

Starting point for docs/DEPLOYMENT.md. Rapid OS does not deploy; you do.

## Target
- **Frontend and functions**: Vercel serves the frontend and runs Vercel Functions (one invocation per request, scaling automatically and to zero).
- **Do not use it for an API that needs persistent WebSocket connections or a continuously running worker.** Function limits depend on runtime, plan, and Fluid Compute: Node.js and Python functions default to 300 seconds, with up to 30 minutes on Pro and Enterprise when Fluid Compute is enabled (durations above 800 seconds are in beta). Request and response payloads are generally limited to 4.5 MB; an opt-in public beta raises request bodies to 20 MiB for supported runtimes when using 4 GB memory. Check the current limits before choosing Vercel for a backend. Run persistent services on another platform (aws, azure, render, railway, or dokploy) and the frontend on Vercel.

## Configuration and secrets
- Set environment variables per environment: Production, Preview, and Development (vercel env pull downloads them to a local .env file).
- Variables marked as secrets are write-only after saving. Changes apply only to new deployments. Never put them in the repository.

## Managed services
Vercel does not host its own databases in this guide; connect them through Marketplace integrations.
| Role | Option |
|---|---|
| database (postgresql) | Marketplace integrations (Neon, Supabase, Prisma Postgres, among others) |
| database (mongodb) | MongoDB Atlas (Marketplace) |
| cache (redis) | Upstash for Redis or Redis Cloud (Marketplace) |
| mysql, mariadb, queue, stream | No managed service documented: host them outside Vercel |

## With Supabase
- The Supabase Marketplace integration syncs project variables to Vercel (including NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY for the browser, and SUPABASE_SECRET_KEY for the server); change the browser prefix in the Supabase dashboard if needed. An SPA receives only public variables; never expose the secret key (sb_secret_...) to the browser.
- Do not deploy migrations or Edge Functions with Vercel. From CI, use the Supabase CLI (supabase link --project-ref <id>, supabase db push, supabase functions deploy) and store SUPABASE_ACCESS_TOKEN and SUPABASE_DB_PASSWORD as CI secrets.

## Verification and rollback
- Review the Preview deployment before promotion; check logs after production deployment.
- Rollback: use Instant Rollback in the dashboard (it does not change environment variables); vercel promote undoes the rollback.

## Official sources
- https://vercel.com/docs/functions
- https://vercel.com/docs/functions/limitations
- https://vercel.com/changelog/vercel-functions-can-now-run-up-to-30-minutes
- https://vercel.com/changelog/vercel-functions-now-support-request-bodies-up-to-20mib
- https://vercel.com/docs/environment-variables
- https://vercel.com/marketplace
- https://vercel.com/marketplace/supabase
- https://supabase.com/docs/guides/functions/deploy
- https://supabase.com/docs/guides/deployment/managing-environments
- https://vercel.com/docs/instant-rollback
