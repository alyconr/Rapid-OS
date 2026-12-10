locals {
  name = "${var.app_name}-${var.environment}"
  # Names Azure requires without hyphens and unique: they are completed with a random suffix.
  compact = substr(replace("${var.app_name}${var.environment}", "-", ""), 0, 16)
  providers = [
    "Microsoft.App",
    "Microsoft.ContainerRegistry",
    "Microsoft.KeyVault",
    "Microsoft.OperationalInsights",
    "Microsoft.ManagedIdentity",
    "Microsoft.DBforPostgreSQL",
  ]
}

data "azurerm_client_config" "current" {}

resource "azurerm_resource_provider_registration" "used" {
  for_each = toset(local.providers)
  name     = each.value
}

resource "random_string" "suffix" {
  length  = 6
  upper   = false
  special = false
}

resource "azurerm_resource_group" "app" {
  name     = "rg-${local.name}"
  location = var.location
}

resource "azurerm_log_analytics_workspace" "app" {
  name                = "log-${local.name}"
  location            = azurerm_resource_group.app.location
  resource_group_name = azurerm_resource_group.app.name
  sku                 = "PerGB2018"
  retention_in_days   = 30
}

resource "azurerm_container_registry" "app" {
  name                = "acr${local.compact}${random_string.suffix.result}"
  resource_group_name = azurerm_resource_group.app.name
  location            = azurerm_resource_group.app.location
  sku                 = "Basic"
  admin_enabled       = false
  depends_on          = [azurerm_resource_provider_registration.used]
}

# The identity the app runs as: it pulls the image and reads its secrets, nothing more.
resource "azurerm_user_assigned_identity" "runtime" {
  name                = "id-${local.name}"
  location            = azurerm_resource_group.app.location
  resource_group_name = azurerm_resource_group.app.name
}

resource "azurerm_role_assignment" "runtime_pull" {
  scope                = azurerm_container_registry.app.id
  role_definition_name = "AcrPull"
  principal_id         = azurerm_user_assigned_identity.runtime.principal_id
}

resource "azurerm_key_vault" "app" {
  name                       = "kv${local.compact}${random_string.suffix.result}"
  location                   = azurerm_resource_group.app.location
  resource_group_name        = azurerm_resource_group.app.name
  tenant_id                  = data.azurerm_client_config.current.tenant_id
  sku_name                   = "standard"
  rbac_authorization_enabled = true
  purge_protection_enabled   = var.environment == "production"
  depends_on                 = [azurerm_resource_provider_registration.used]
}

resource "azurerm_role_assignment" "runtime_secrets" {
  scope                = azurerm_key_vault.app.id
  role_definition_name = "Key Vault Secrets User"
  principal_id         = azurerm_user_assigned_identity.runtime.principal_id
}

resource "azurerm_container_app_environment" "app" {
  name                       = "cae-${local.name}"
  location                   = azurerm_resource_group.app.location
  resource_group_name        = azurerm_resource_group.app.name
  log_analytics_workspace_id = azurerm_log_analytics_workspace.app.id
  depends_on                 = [azurerm_resource_provider_registration.used]
}

resource "azurerm_container_app" "app" {
  name                         = substr("ca-${local.name}", 0, 32)
  container_app_environment_id = azurerm_container_app_environment.app.id
  resource_group_name          = azurerm_resource_group.app.name
  revision_mode                = "Single"

  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.runtime.id]
  }

  registry {
    server   = azurerm_container_registry.app.login_server
    identity = azurerm_user_assigned_identity.runtime.id
  }

  # Each secret points to Key Vault (without a version): its value never goes through Terraform.
  dynamic "secret" {
    for_each = toset(var.secret_names)
    content {
      name                = secret.value
      identity            = azurerm_user_assigned_identity.runtime.id
      key_vault_secret_id = "${azurerm_key_vault.app.vault_uri}secrets/${secret.value}"
    }
  }

  ingress {
    external_enabled = true
    target_port      = var.port
    transport        = "http"
    traffic_weight {
      latest_revision = true
      percentage      = 100
    }
  }

  template {
    min_replicas = var.min_replicas
    max_replicas = var.max_replicas

    container {
      name   = var.app_name
      image  = var.image
      cpu    = 0.5
      memory = "1Gi"

      dynamic "env" {
        for_each = toset(var.secret_names)
        content {
          name        = upper(replace(env.value, "-", "_"))
          secret_name = env.value
        }
      }

      liveness_probe {
        transport = "HTTP"
        port      = var.port
        path      = var.health_path
      }

      readiness_probe {
        transport = "HTTP"
        port      = var.port
        path      = var.health_path
      }
    }
  }

  depends_on = [azurerm_role_assignment.runtime_pull, azurerm_role_assignment.runtime_secrets]
}

# Database (PostgreSQL flexible server), only if postgres_version is not empty. To start with it accepts
# connections from Azure services; in a corporate deployment use a delegated subnet and private DNS.
resource "random_password" "db" {
  count   = var.postgres_version == "" ? 0 : 1
  length  = 32
  special = false
}

resource "azurerm_postgresql_flexible_server" "db" {
  count                  = var.postgres_version == "" ? 0 : 1
  name                   = "psql-${local.name}-${random_string.suffix.result}"
  resource_group_name    = azurerm_resource_group.app.name
  location               = azurerm_resource_group.app.location
  version                = var.postgres_version
  administrator_login    = "app"
  administrator_password = random_password.db[0].result
  sku_name               = "B_Standard_B1ms"
  storage_mb             = 32768
  backup_retention_days  = 7
  depends_on             = [azurerm_resource_provider_registration.used]
}

resource "azurerm_postgresql_flexible_server_firewall_rule" "azure_services" {
  count            = var.postgres_version == "" ? 0 : 1
  name             = "allow-azure-services"
  server_id        = azurerm_postgresql_flexible_server.db[0].id
  start_ip_address = "0.0.0.0"
  end_ip_address   = "0.0.0.0"
}

# Deployment without keys from the plan's CI: an identity with a federated credential for that repository
# (GitHub Actions, per environment) or for that project and its protected branch (GitLab CI/CD: GitLab does not put the environment in
# the sub; staging and production are kept apart by the protected branch, the environment-scoped variables and the protected
# production environment).
locals {
  ci_enabled = var.github_repository != "" || var.gitlab_project_path != "" || var.jenkins_subject != ""
}

resource "azurerm_user_assigned_identity" "deployer" {
  count               = local.ci_enabled ? 1 : 0
  name                = "id-${local.name}-deploy"
  location            = azurerm_resource_group.app.location
  resource_group_name = azurerm_resource_group.app.name
}

resource "azurerm_federated_identity_credential" "github" {
  count                     = var.github_repository == "" ? 0 : 1
  name                      = "github-${var.environment}"
  user_assigned_identity_id = azurerm_user_assigned_identity.deployer[0].id
  audience                  = ["api://AzureADTokenExchange"]
  issuer                    = "https://token.actions.githubusercontent.com"
  subject                   = "repo:${var.github_repository}:environment:${var.environment}"
}

resource "azurerm_federated_identity_credential" "gitlab" {
  count                     = var.gitlab_project_path == "" ? 0 : 1
  name                      = "gitlab-${var.environment}"
  user_assigned_identity_id = azurerm_user_assigned_identity.deployer[0].id
  audience                  = ["api://AzureADTokenExchange"]
  issuer                    = trimsuffix(var.gitlab_url, "/")
  subject                   = "project_path:${var.gitlab_project_path}:ref_type:branch:ref:${var.gitlab_ref}"
}

# Jenkins (OpenID Connect Provider plugin): Azure requires the sub to match exactly and reads the issuer's keys.
resource "azurerm_federated_identity_credential" "jenkins" {
  count                     = var.jenkins_subject == "" ? 0 : 1
  name                      = "jenkins-${var.environment}"
  user_assigned_identity_id = azurerm_user_assigned_identity.deployer[0].id
  audience                  = ["api://AzureADTokenExchange"]
  issuer                    = trimsuffix(var.jenkins_issuer_url, "/")
  subject                   = var.jenkins_subject
}

resource "azurerm_role_assignment" "deployer_push" {
  count                = local.ci_enabled ? 1 : 0
  scope                = azurerm_container_registry.app.id
  role_definition_name = "AcrPush"
  principal_id         = azurerm_user_assigned_identity.deployer[0].principal_id
}

resource "azurerm_role_assignment" "deployer_app" {
  count                = local.ci_enabled ? 1 : 0
  scope                = azurerm_resource_group.app.id
  role_definition_name = "Contributor"
  principal_id         = azurerm_user_assigned_identity.deployer[0].principal_id
}
