# Deployment on Railway

Starting point for docs/DEPLOYMENT.md. Rapid OS does not deploy; you do.

## Target
- Use one **project** with one **service** per component (source code or Docker image). Services in a project share a private network and can reach each other at <service>.railway.internal.
- Healthcheck: set a route on the service (for example, /health); a new deployment activates only after it returns 2xx.

## Configuration and secrets
- Set variables per service and environment. Reference another service's variables with the syntax `${{Service.VARIABLE}}`. Never put secrets in the repository.

## Managed services
| Role | Railway option |
|---|---|
| database (postgresql) | Railway-maintained PostgreSQL template: one node; configure high availability, backups, and point-in-time recovery separately |
| database (mysql, mongodb), cache (redis) | Railway-maintained templates; configure high availability and backups for your needs |
| mariadb, valkey, rabbitmq, kafka | No Railway-maintained database service documented: run a service with an image and a volume |

A service can have only one volume, and services with a volume do not support replicas.

## Verification and rollback
- Check the healthcheck and deployment logs.
- Rollback: return to an earlier deployment (not available beyond the plan's image retention period).

## Official sources
- https://docs.railway.com/overview/the-basics
- https://docs.railway.com/databases
- https://docs.railway.com/databases/postgresql
- https://docs.railway.com/databases/postgresql-ha
- https://docs.railway.com/databases/build-a-database-service
- https://docs.railway.com/reference/variables
- https://docs.railway.com/reference/volumes
- https://docs.railway.com/reference/deployments
- https://docs.railway.com/reference/healthchecks
- https://docs.railway.com/reference/private-networking
