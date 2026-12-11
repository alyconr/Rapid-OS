---
title: Deployment
description: Document a deployment target and managed services for a Rapid OS project.
---

# Deployment

Rapid OS generates and verifies deployment artifacts; it never deploys. The deployment itself is done by your CI/CD pipeline after the merge, or by a person. During onboarding, it offers an optional `docs/DEPLOYMENT.md` document as the last item in the list. The document has sections for `Target`, `Configuration and secrets`, `Managed services`, and `Verification and rollback`. The first question asks for a platform: `aws`, `azure`, `gcp`, `vercel`, `cloudflare`, `netlify`, `firebase-hosting`, `render`, `railway`, or `dokploy`.

To prepare the deployment itself (Terraform, the CI/CD pipeline for GitHub Actions, GitLab CI or Jenkins, the Dockerfile or `wrangler.toml`), use the [`/rapid-deploy` shortcut](./modes/deploy.md). It analyzes the repository (with CodeGraph when the project is indexed), asks your profile (prototype, MVP or corporate), recommends 2-3 options (on free tiers for a prototype), and then generates and verifies the files in a governed run:

```bash
rapid deploy recommend --json   # read-only: ranked options for this repository
rapid deploy scaffold           # in a deploy run: writes the files into its workspace
rapid deploy verify             # checks them; exit 1 when a check fails
```

A mobile app is not hosted: it goes to the App Store and Google Play. `rapid deploy recommend` lists those options apart, in `mobile_options` (`eas` for Expo, `fastlane` for every mobile stack), with the store account fees and their sources. A project with a backend and an app runs `/rapid-deploy` twice: once for the hosting and once for the stores. Rapid OS never builds, signs or publishes the app. See [Deploy mode](./modes/deploy.md#store-releases).

If you prefer to decide later, skip it (`rapid setup doc deployment --skip`) and return to it at any time:

```bash
rapid deploy --target railway       # prints the platform template; writes nothing
rapid setup doc deployment --reopen # reopens the project document
```

`rapid deploy` no longer writes `DEPLOY.md`: it prints the platform guide in the language in effect and the command to reopen the document. English guides are in `templates/deploy/<platform>.md`; Spanish guides are in the matching `templates/deploy/<platform>.es.md`. An unknown platform returns `RAPID1413`.

## Platforms and services

The templates cite the official pages consulted. If the consulted documentation does not describe a managed service, the template says "no managed service" and the service must be hosted in your own container.

| Platform | Target | Database | Cache | Queue | Stream |
|---|---|---|---|---|---|
| aws | ECS with Fargate (App Runner no longer accepts new customers) | RDS (PostgreSQL, MySQL, MariaDB); DocumentDB is MongoDB-compatible | ElastiCache (Valkey, Redis OSS) | Amazon MQ (RabbitMQ) | MSK (Kafka) |
| gcp | Cloud Run (from source for a prototype; image in Artifact Registry otherwise) | Cloud SQL (PostgreSQL, MySQL); Firestore | Memorystore | Pub/Sub or Cloud Tasks | Outside Google Cloud (or Pub/Sub) |
| azure | Container Apps or App Service | PostgreSQL and MySQL Flexible Server; Cosmos DB for MongoDB | Azure Managed Redis | Service Bus (not RabbitMQ) | Event Hubs with Kafka endpoint |
| vercel | Frontend and functions; not an API with persistent connections | Marketplace (Neon, Supabase, MongoDB Atlas...) | Marketplace (Upstash, Redis Cloud) | Outside Vercel | Outside Vercel |
| cloudflare | Workers with Static Assets; an API in Workers (Hono), FastAPI in Python Workers only with synchronous data access | Hyperdrive to an external PostgreSQL or MySQL; D1 for SQLite | KV (not Redis) | Queues (not RabbitMQ) | Outside Cloudflare |
| netlify | Frontend (and the Deploy Previews); with Supabase the data lives in the provider | Supabase (provider) | Outside Netlify | Outside Netlify | Outside Netlify |
| firebase-hosting | Static frontend or SPA; Cloud Functions for the server code | Cloud Firestore | Outside Firebase | Outside Firebase | Outside Firebase |
| render | Docker web service and private services | Render Postgres | Render Key Value (Valkey) | Container with disk | Container with disk |
| railway | Services in a project with a private network | PostgreSQL template (single node) | Container with volume | Container with volume | Container with volume |
| dokploy | Self-hosted server with Docker and Traefik | PostgreSQL, MySQL, MariaDB, MongoDB | Redis | Compose | Compose |

**Vercel** serves frontends and functions with a maximum duration per invocation; put an API with WebSockets or long-running processes on another platform. Keep secrets in the platform's secret manager, never in the repository.

**Cloudflare** recommends Workers with Static Assets for new projects; Pages keeps working. A Worker runs per request, not as a persistent process, so a stack that needs one goes to another platform or to Cloudflare Containers, with the frontend on Cloudflare. FastAPI runs in Python Workers only with synchronous data access: when the data access option of the backend (the one recommended for the engine if none was chosen) does not fit Workers, or a decided service has no equivalent there (RabbitMQ and Kafka get Queues, Redis and Valkey get KV, MongoDB stays outside Cloudflare), the `deployment` action carries a note in `platform_notes.cloudflare`, which informs and blocks nothing. `rapid deploy --target cloudflare` prints the template, and the scanner reports `wrangler.toml`, `wrangler.json` and `wrangler.jsonc` as the `cloudflare` provider.
