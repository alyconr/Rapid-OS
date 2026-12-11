# Deployment on Google Cloud

Starting point for docs/DEPLOYMENT.md. Rapid OS does not deploy; you do.

## Target
- Run containers on **Cloud Run** (a managed service that scales to zero). Store images in **Artifact Registry**.
- Prototype: gcloud run deploy --source . builds and deploys from source, without a Dockerfile or Terraform.
- MVP and corporate: use Terraform (rapid deploy scaffold generates infra/terraform) and CI/CD that builds, publishes to Artifact Registry, and deploys a new revision.

## Configuration and secrets
- Keep one configuration per environment (staging, production): one Cloud Run service per environment, with its own variables.
- Store secrets in **Secret Manager**, mounted as service environment variables; the runtime service account should only read its own secrets. Never put them in the repository or a versioned .env file.
- Deploy from CI without keys using **Workload Identity Federation** with GitHub Actions or GitLab CI/CD.

## Managed services
| Role | Google Cloud service |
|---|---|
| database (postgresql, mysql) | Cloud SQL |
| database (documents) | Firestore |
| cache (redis, valkey) | Memorystore |
| queue | Pub/Sub or Cloud Tasks |
| storage | Cloud Storage |
| registry | Artifact Registry |
| secrets | Secret Manager |

## Verification and rollback
- Configure Cloud Run startup and liveness probes for the health path; review logs and metrics after deployment.
- Rollback: route traffic to the previous revision (gcloud run services update-traffic <service> --to-revisions <revision>=100). Database migrations must remain backward-compatible.

## Official sources
- https://cloud.google.com/run/docs/overview/what-is-cloud-run
- https://cloud.google.com/run/docs/deploying-source-code
- https://cloud.google.com/run/docs/rollouts-rollbacks-traffic-migration
- https://cloud.google.com/artifact-registry/docs/overview
- https://cloud.google.com/secret-manager/docs/overview
- https://cloud.google.com/sql/docs/introduction
- https://cloud.google.com/memorystore/docs/redis/memorystore-for-redis-overview
- https://cloud.google.com/iam/docs/workload-identity-federation