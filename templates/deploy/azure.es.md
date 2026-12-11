# Despliegue en Azure

Plantilla de partida para `docs/DEPLOYMENT.md`. Rapid OS no despliega: lo haces tú.

## Destino
- Contenedores en **Azure Container Apps** (plataforma sin servidores para contenedores) o **Azure App Service** para aplicaciones web y APIs. Imagen en Azure Container Registry.
- CI/CD desde GitHub Actions o GitLab CI/CD sin claves (credencial federada); infraestructura como código (Bicep o Terraform).

## Configuración y secretos
- Una configuración por entorno en variables de la aplicación.
- Secretos en **Azure Key Vault**; nunca en el repositorio.

## Servicios gestionados
| Rol | Servicio de Azure |
|---|---|
| database (postgresql) | Azure Database for PostgreSQL |
| database (mysql) | Azure Database for MySQL flexible server |
| database (mongodb) | Azure Cosmos DB for MongoDB (compatible; Microsoft no ejecuta MongoDB) |
| cache (redis) | Azure Managed Redis |
| queue | Azure Service Bus (cola o tema propio de Azure, no es RabbitMQ) |
| stream (kafka) | Azure Event Hubs con endpoint Kafka (niveles standard, premium y dedicated) |
| database (mariadb) | Azure Database for MariaDB dejó de tener soporte el 19 de septiembre de 2025; la tabla del ciclo de vida de Microsoft indica el 20 de septiembre de 2025 (PT): usa MySQL flexible server o ejecuta MariaDB en un contenedor en Azure Container Apps |
| cache (valkey), queue (rabbitmq) | Sin servicio gestionado documentado: contenedor en Azure Container Apps |

## Verificación y reversión
- Sondas de salud y revisiones de la aplicación; comprobar logs y métricas tras desplegar.
- Reversión: activar la revisión anterior (Container Apps) o el slot anterior (App Service); las migraciones deben ser compatibles hacia atrás.

## Fuentes oficiales
- https://learn.microsoft.com/en-us/azure/container-apps/overview
- https://learn.microsoft.com/en-us/azure/app-service/overview
- https://learn.microsoft.com/en-us/azure/postgresql/flexible-server/overview
- https://learn.microsoft.com/en-us/azure/mysql/flexible-server/overview
- https://learn.microsoft.com/en-us/azure/cosmos-db/mongodb/introduction
- https://learn.microsoft.com/en-us/azure/redis/overview
- https://learn.microsoft.com/en-us/azure/service-bus-messaging/service-bus-messaging-overview
- https://learn.microsoft.com/en-us/azure/event-hubs/azure-event-hubs-apache-kafka-overview
- https://learn.microsoft.com/en-us/azure/key-vault/general/overview
- https://learn.microsoft.com/en-us/lifecycle/end-of-support/end-of-support-2025 (indica que el soporte de Azure Database for MariaDB terminó el 19 de septiembre de 2025)
- https://learn.microsoft.com/lifecycle/products/azure-database-for-mariadb (la tabla del ciclo de vida indica retiro el 20 de septiembre de 2025; las fechas se muestran en hora del Pacífico)
- https://learn.microsoft.com/en-us/azure/mariadb/overview
