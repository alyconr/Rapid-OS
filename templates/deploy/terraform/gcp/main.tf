locals {
  name = "${var.app_name}-${var.environment}"
  apis = [
    "run.googleapis.com",
    "artifactregistry.googleapis.com",
    "secretmanager.googleapis.com",
    "iamcredentials.googleapis.com",
    "sqladmin.googleapis.com",
    "redis.googleapis.com",
  ]
}

resource "google_project_service" "apis" {
  for_each           = toset(local.apis)
  service            = each.value
  disable_on_destroy = false
}

resource "google_artifact_registry_repository" "app" {
  location      = var.region
  repository_id = local.name
  format        = "DOCKER"
  depends_on    = [google_project_service.apis]
}

# The identity the service runs as: only what it needs.
resource "google_service_account" "runtime" {
  account_id   = substr("run-${local.name}", 0, 30)
  display_name = "Cloud Run ${local.name}"
}

resource "google_secret_manager_secret" "app" {
  for_each  = toset(var.secret_names)
  secret_id = "${local.name}-${each.value}"
  replication {
    auto {}
  }
  depends_on = [google_project_service.apis]
}

resource "google_secret_manager_secret_iam_member" "runtime" {
  for_each  = google_secret_manager_secret.app
  secret_id = each.value.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.runtime.email}"
}

resource "google_cloud_run_v2_service" "app" {
  name                = local.name
  location            = var.region
  ingress             = "INGRESS_TRAFFIC_ALL"
  deletion_protection = var.environment == "production"

  template {
    service_account = google_service_account.runtime.email

    scaling {
      min_instance_count = var.min_instances
      max_instance_count = var.max_instances
    }

    containers {
      image = var.image

      ports {
        container_port = var.port
      }

      dynamic "env" {
        for_each = google_secret_manager_secret.app
        content {
          name = upper(replace(env.key, "-", "_"))
          value_source {
            secret_key_ref {
              secret  = env.value.secret_id
              version = "latest"
            }
          }
        }
      }

      startup_probe {
        http_get {
          path = var.health_path
        }
      }

      liveness_probe {
        http_get {
          path = var.health_path
        }
      }

      dynamic "volume_mounts" {
        for_each = var.database_version == "" ? [] : [1]
        content {
          name       = "cloudsql"
          mount_path = "/cloudsql"
        }
      }
    }

    dynamic "volumes" {
      for_each = var.database_version == "" ? [] : [1]
      content {
        name = "cloudsql"
        cloud_sql_instance {
          instances = [google_sql_database_instance.db[0].connection_name]
        }
      }
    }
  }

  depends_on = [google_project_service.apis, google_secret_manager_secret_iam_member.runtime]
}

resource "google_cloud_run_v2_service_iam_member" "public" {
  count    = var.public ? 1 : 0
  name     = google_cloud_run_v2_service.app.name
  location = var.region
  role     = "roles/run.invoker"
  member   = "allUsers"
}

# Database (Cloud SQL), only if database_version is not empty.
resource "random_password" "db" {
  count   = var.database_version == "" ? 0 : 1
  length  = 32
  special = false
}

resource "google_sql_database_instance" "db" {
  count               = var.database_version == "" ? 0 : 1
  name                = "${local.name}-db"
  region              = var.region
  database_version    = var.database_version
  deletion_protection = var.environment == "production"

  settings {
    tier = var.database_tier
    backup_configuration {
      enabled = true
    }
  }

  depends_on = [google_project_service.apis]
}

resource "google_sql_database" "app" {
  count    = var.database_version == "" ? 0 : 1
  name     = var.app_name
  instance = google_sql_database_instance.db[0].name
}

resource "google_sql_user" "app" {
  count    = var.database_version == "" ? 0 : 1
  name     = var.app_name
  instance = google_sql_database_instance.db[0].name
  password = random_password.db[0].result
}

resource "google_project_iam_member" "runtime_sql" {
  count   = var.database_version == "" ? 0 : 1
  project = var.project_id
  role    = "roles/cloudsql.client"
  member  = "serviceAccount:${google_service_account.runtime.email}"
}

# Cache (Memorystore for Redis), only if cache_memory_gb > 0. Cloud Run reaches it with Direct VPC egress:
# add vpc_access to the service template with your network.
resource "google_redis_instance" "cache" {
  count          = var.cache_memory_gb > 0 ? 1 : 0
  name           = "${local.name}-cache"
  region         = var.region
  memory_size_gb = var.cache_memory_gb
  tier           = var.environment == "production" ? "STANDARD_HA" : "BASIC"
  depends_on     = [google_project_service.apis]
}

# Deployment without keys from the plan's CI (Workload Identity Federation): only that GitHub repository or that
# GitLab project, its protected branch and the environment of this module.
locals {
  ci_enabled = var.github_repository != "" || var.gitlab_project_path != "" || var.jenkins_subject != ""
  gitlab_url = trimsuffix(var.gitlab_url, "/")
}

resource "google_iam_workload_identity_pool" "github" {
  count                     = local.ci_enabled ? 1 : 0
  workload_identity_pool_id = substr("gh-${local.name}", 0, 32)
}

resource "google_iam_workload_identity_pool_provider" "github" {
  count                              = var.github_repository == "" ? 0 : 1
  workload_identity_pool_id          = google_iam_workload_identity_pool.github[0].workload_identity_pool_id
  workload_identity_pool_provider_id = "github"
  attribute_mapping = {
    "google.subject"        = "assertion.sub"
    "attribute.repository"  = "assertion.repository"
    "attribute.environment" = "assertion.environment"
  }
  attribute_condition = "assertion.repository == '${var.github_repository}' && assertion.environment == '${var.environment}'"
  oidc {
    issuer_uri = "https://token.actions.githubusercontent.com"
  }
}

# GitLab: the issuer has a trailing slash and the audience does not (the values GitLab's guide for Google Cloud asks for).
resource "google_iam_workload_identity_pool_provider" "gitlab" {
  count                              = var.gitlab_project_path == "" ? 0 : 1
  workload_identity_pool_id          = google_iam_workload_identity_pool.github[0].workload_identity_pool_id
  workload_identity_pool_provider_id = "gitlab"
  attribute_mapping = {
    "google.subject"          = "assertion.sub"
    "attribute.project_path"  = "assertion.project_path"
    "attribute.ref"           = "assertion.ref"
    "attribute.ref_protected" = "assertion.ref_protected"
    "attribute.environment"   = "assertion.environment"
  }
  attribute_condition = "assertion.project_path == '${var.gitlab_project_path}' && assertion.ref_type == 'branch' && assertion.ref == '${var.gitlab_ref}' && assertion.ref_protected == 'true' && assertion.environment == '${var.environment}'"
  oidc {
    issuer_uri        = "${local.gitlab_url}/"
    allowed_audiences = [local.gitlab_url]
  }
}

# Jenkins (OpenID Connect Provider plugin): only the jenkins_subject job. The Jenkins credential asks for the provider's
# default audience (the jenkins_token_audience output).
resource "google_iam_workload_identity_pool_provider" "jenkins" {
  count                              = var.jenkins_subject == "" ? 0 : 1
  workload_identity_pool_id          = google_iam_workload_identity_pool.github[0].workload_identity_pool_id
  workload_identity_pool_provider_id = "jenkins"
  attribute_mapping = {
    "google.subject" = "assertion.sub"
  }
  attribute_condition = "assertion.sub == '${var.jenkins_subject}'"
  oidc {
    issuer_uri = trimsuffix(var.jenkins_issuer_url, "/")
  }
}

resource "google_service_account" "deployer" {
  count        = local.ci_enabled ? 1 : 0
  account_id   = substr("deploy-${local.name}", 0, 30)
  display_name = "Deployment of ${local.name} from the CI"
}

resource "google_service_account_iam_member" "deployer_wif" {
  count              = var.github_repository == "" ? 0 : 1
  service_account_id = google_service_account.deployer[0].name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.github[0].name}/attribute.repository/${var.github_repository}"
}

resource "google_service_account_iam_member" "deployer_wif_gitlab" {
  count              = var.gitlab_project_path == "" ? 0 : 1
  service_account_id = google_service_account.deployer[0].name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.github[0].name}/attribute.project_path/${var.gitlab_project_path}"
}

resource "google_service_account_iam_member" "deployer_wif_jenkins" {
  count              = var.jenkins_subject == "" ? 0 : 1
  service_account_id = google_service_account.deployer[0].name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principal://iam.googleapis.com/${google_iam_workload_identity_pool.github[0].name}/subject/${var.jenkins_subject}"
}

resource "google_project_iam_member" "deployer" {
  for_each = local.ci_enabled ? toset(["roles/run.developer", "roles/artifactregistry.writer"]) : toset([])
  project  = var.project_id
  role     = each.value
  member   = "serviceAccount:${google_service_account.deployer[0].email}"
}

resource "google_service_account_iam_member" "deployer_acts_as_runtime" {
  count              = local.ci_enabled ? 1 : 0
  service_account_id = google_service_account.runtime.name
  role               = "roles/iam.serviceAccountUser"
  member             = "serviceAccount:${google_service_account.deployer[0].email}"
}
