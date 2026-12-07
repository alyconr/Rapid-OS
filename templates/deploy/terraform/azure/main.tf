locals {
  name = "${var.app_name}-${var.environment}"
  # Nombres que Azure exige sin guiones y únicos: se completan con un sufijo aleatorio.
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

# La identidad con la que corre la app: descarga la imagen y lee sus secretos, nada más.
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

  # Cada secreto apunta a Key Vault (sin versión): su valor nunca pasa por Terraform.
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

# Base de datos (PostgreSQL flexible server), solo si postgres_version no está vacío. Para empezar admite
# conexiones desde servicios de Azure; en un despliegue corporate usa una subred delegada y DNS privado.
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

# Despliegue sin claves desde el CI del plan: una identidad con una credencial federada para ese repositorio
# (GitHub Actions, por entorno) o para ese proyecto y su rama protegida (GitLab CI/CD: GitLab no pone el entorno en
# el sub; staging y producción se separan con la rama protegida, las variables con alcance por entorno y el entorno
# protegido production).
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

# Jenkins (plugin OpenID Connect Provider): Azure exige que el sub coincida exactamente y lee las claves del emisor.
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
