# Deployment on Azure

Starting point for docs/DEPLOYMENT.md. Rapid OS does not deploy; you do.

## Target
- Run containers on **Azure Container Apps** (a serverless container platform) or web apps and APIs on **Azure App Service**. Store images in Azure Container Registry.
- Use GitHub Actions or GitLab CI/CD with federated credentials, and infrastructure as code (Bicep or Terraform).

## Configuration and secrets
- Keep one configuration per environment in the application variables.
- Store secrets in **Azure Key Vault**; never put them in the repository.

## Managed services
| Role | Azure service |
|---|---|
| database (postgresql) | Azure Database for PostgreSQL |
| database (mysql) | Azure Database for MySQL flexible server |
| database (mongodb) | Azure Cosmos DB for MongoDB (compatible; Microsoft does not run MongoDB) |
| cache (redis) | Azure Managed Redis |
| queue | Azure Service Bus (Azure's own queue or topic service, not RabbitMQ) |
| stream (kafka) | Azure Event Hubs with a Kafka endpoint (standard, premium, and dedicated tiers) |
| database (mariadb) | Azure Database for MariaDB reached end of support on September 19, 2025; Microsoft's lifecycle table lists September 20, 2025 (PT): use MySQL flexible server or run MariaDB in a container on Azure Container Apps |
| cache (valkey), queue (rabbitmq) | No documented managed service: run a container on Azure Container Apps |

## Verification and rollback
- Check health probes and application revisions; review logs and metrics after deployment.
- Rollback: activate the previous revision (Container Apps) or slot (App Service). Database migrations must remain backward-compatible.

## Official sources
- https://learn.microsoft.com/en-us/azure/container-apps/overview
- https://learn.microsoft.com/en-us/azure/app-service/overview
- https://learn.microsoft.com/en-us/azure/postgresql/flexible-server/overview
- https://learn.microsoft.com/en-us/azure/mysql/flexible-server/overview
- https://learn.microsoft.com/en-us/azure/cosmos-db/mongodb/introduction
- https://learn.microsoft.com/en-us/azure/redis/overview
- https://learn.microsoft.com/en-us/azure/service-bus-messaging/service-bus-messaging-overview
- https://learn.microsoft.com/en-us/azure/event-hubs/azure-event-hubs-apache-kafka-overview
- https://learn.microsoft.com/en-us/azure/key-vault/general/overview
- https://learn.microsoft.com/en-us/lifecycle/end-of-support/end-of-support-2025 (lists Azure Database for MariaDB end of support as September 19, 2025)
- https://learn.microsoft.com/lifecycle/products/azure-database-for-mariadb (lifecycle table lists retirement as September 20, 2025; dates are shown in Pacific Time)
- https://learn.microsoft.com/en-us/azure/mariadb/overview
