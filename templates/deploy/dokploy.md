# Deployment on Dokploy

Starting point for docs/DEPLOYMENT.md. Rapid OS does not deploy; you do.

## Target
- **Dokploy** is an open-source, self-hosted alternative to Heroku, Vercel, and Netlify, based on Docker and Traefik. You provide and maintain the server.
- Deploy applications from Git or an image, or use a complete compose.yaml (Docker Compose or Swarm Stack mode).

## Configuration and secrets
- Set variables at the project, environment, or service level. Compose mode stores them in a .env file beside the compose file; reference them with env_file or ${VAR}.
- Secrets can come from an external manager (HashiCorp Vault, Infisical, AWS Secrets Manager, Doppler, Azure Key Vault) without being stored in Dokploy. Never put them in the repository.

## Managed services
| Role | Dokploy option |
|---|---|
| database (postgresql, mysql, mariadb, mongodb) | Dokploy databases; scheduled backups can be configured to an S3 bucket |
| cache (redis) | Dokploy Redis |
| valkey, rabbitmq, kafka | No documented managed service: deploy them with Compose |

Because you own the server, the team is responsible for updates, disk, and backups.

## Verification and rollback
- Check logs and the health endpoint after deployment.
- Rollback: registry-based rollback (an image per deployment) or automatic Swarm rollback when healthchecks fail (requires /health and curl in the container).

## Official sources
- https://docs.dokploy.com/docs/core
- https://docs.dokploy.com/docs/core/databases
- https://docs.dokploy.com/docs/core/databases/backups
- https://docs.dokploy.com/docs/core/docker-compose
- https://docs.dokploy.com/docs/core/variables
- https://docs.dokploy.com/docs/core/applications/rollbacks
- https://docs.dokploy.com/docs/core/volume-backups
