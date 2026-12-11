# Despliegue en Google Cloud

Plantilla de partida para `docs/DEPLOYMENT.md`. Rapid OS no despliega: lo haces tú.

## Destino
- Contenedores en **Cloud Run** (servicio gestionado, escala a cero). Imagen en **Artifact Registry**.
- Prototipo: `gcloud run deploy --source .` construye y despliega desde el código, sin Dockerfile ni Terraform.
- MVP y corporativo: infraestructura con Terraform (`rapid deploy scaffold` genera `infra/terraform`) y CI/CD que construye, publica en Artifact Registry y despliega una revisión nueva.

## Configuración y secretos
- Una configuración por entorno (staging, producción): un servicio de Cloud Run por entorno, con sus variables.
- Secretos en **Secret Manager**, montados como variables de entorno del servicio; la cuenta de servicio del runtime solo puede leer los suyos. Nunca en el repositorio ni en `.env` versionado.
- Despliegue desde CI sin claves: **Workload Identity Federation** con GitHub Actions o GitLab CI/CD.

## Servicios gestionados
| Rol | Servicio de Google Cloud |
|---|---|
| database (postgresql, mysql) | Cloud SQL |
| database (documentos) | Firestore |
| cache (redis, valkey) | Memorystore |
| queue | Pub/Sub o Cloud Tasks |
| storage | Cloud Storage |
| registry | Artifact Registry |
| secrets | Secret Manager |

## Verificación y reversión
- Sondas de arranque y de vida de Cloud Run sobre la ruta de salud; revisar logs y métricas tras el despliegue.
- Reversión: dirigir el tráfico a la revisión anterior (`gcloud run services update-traffic <servicio> --to-revisions <revisión>=100`); las migraciones de datos deben ser compatibles hacia atrás.

## Fuentes oficiales
- https://cloud.google.com/run/docs/overview/what-is-cloud-run
- https://cloud.google.com/run/docs/deploying-source-code
- https://cloud.google.com/run/docs/rollouts-rollbacks-traffic-migration
- https://cloud.google.com/artifact-registry/docs/overview
- https://cloud.google.com/secret-manager/docs/overview
- https://cloud.google.com/sql/docs/introduction
- https://cloud.google.com/memorystore/docs/redis/memorystore-for-redis-overview
- https://cloud.google.com/iam/docs/workload-identity-federation
