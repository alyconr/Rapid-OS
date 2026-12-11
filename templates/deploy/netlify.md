# Deployment on Netlify

Starting point for docs/DEPLOYMENT.md. Rapid OS does not deploy; you do.

## Target
- **Frontend**: Netlify builds the site with the command and publishes the directory configured under [build] in netlify.toml. The publish path is relative to the base directory (the repository root by default). Settings in the file override the UI.
- **With a BaaS** (Supabase): the frontend is an SPA or static site that talks to the provider from the browser; privileged work belongs in Supabase Edge Functions, not Netlify. Each deploy is atomic, and Deploy Previews let you review a change before publishing it.

## Configuration and secrets
- Set environment variables in the UI, CLI, or API, or by deploy context in netlify.toml ([context.production], [context.deploy-preview.environment], [context.branch-deploy.environment]). Netlify recommends keeping sensitive values in the UI, CLI, or API because netlify.toml is in the repository. Variables defined in netlify.toml are not available to the deploy environment.
- For a Supabase frontend, define only the client's public variables in the site (the project URL and publishable key, with the prefix required by your framework, such as VITE_). The secret key (sb_secret_...) must not be in Netlify or the repository.

## Managed services
| Role | Option |
|---|---|
| database (postgresql) | Netlify Database (managed Postgres on credit-based plans) or a Supabase project |
| auth, storage, realtime (Supabase) | The Supabase project on its platform; Netlify hosts the frontend |
| other database, cache, queue, stream | No other managed service documented in this guide: host them outside Netlify |

Deploy Supabase migrations and Edge Functions from CI with the Supabase CLI: supabase link --project-ref <id>, supabase db push, and supabase functions deploy. Store SUPABASE_ACCESS_TOKEN and SUPABASE_DB_PASSWORD as CI secrets (not Netlify site variables).

## Verification and rollback
- Review the Deploy Preview before merging; check the published site after deployment.
- Rollback: publish an earlier deploy with **Publish Deploy** (immediate; it does not start a new deploy). With automatic publishing on, the next Git deploy overwrites the rollback; pause deploys by disabling automatic publishing.

## Official sources
- https://docs.netlify.com/build/configure-builds/overview/
- https://docs.netlify.com/build/data-and-storage/netlify-database/
- https://docs.netlify.com/build/environment-variables/get-started/
- https://docs.netlify.com/deploy/manage-deploys/manage-deploys-overview/
- https://supabase.com/docs/guides/functions/deploy
- https://supabase.com/docs/guides/deployment/managing-environments
