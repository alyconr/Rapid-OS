# Deployment on Render

Starting point for docs/DEPLOYMENT.md. Rapid OS does not deploy; you do.

## Target
- Use a **Web Service** with the Docker or native runtime. Render builds on every push to the connected branch. The app must listen on 0.0.0.0 and the port in the PORT variable.
- Run internal services as **Private Services** (not accessible from the internet). Declare infrastructure in render.yaml (Blueprint).

## Configuration and secrets
- Set variables in the dashboard or render.yaml; variable groups can be shared between services. Values with sync: false are requested during creation. Never commit secret values.

## Managed services
| Role | Render service |
|---|---|
| database (postgresql) | Render Postgres (managed) |
| cache (redis, valkey) | Render Key Value (runs Valkey) |
| database (mysql, mariadb, mongodb) | Render manages only Postgres: use a private service with Docker and a persistent disk |
| queue (rabbitmq), stream (kafka) | No managed service: use a private service with Docker and a persistent disk |

A persistent disk prevents zero-downtime deploys and service scaling.

## Verification and rollback
- Check the web service healthcheck and review logs after deployment.
- Rollback: use the Deploys page to return to an earlier deploy (the build artifact must still be retained); this does not roll back disks. Disable autodeploys.

## Official sources
- https://render.com/docs/web-services
- https://render.com/docs/postgresql
- https://render.com/docs/key-value
- https://render.com/docs/private-services
- https://render.com/docs/disks
- https://render.com/docs/blueprint-spec
- https://render.com/docs/configure-environment-variables
- https://render.com/docs/rollbacks