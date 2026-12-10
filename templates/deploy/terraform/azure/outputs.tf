output "service_url" {
  value = "https://${azurerm_container_app.app.ingress[0].fqdn}"
}

output "registry_login_server" {
  value = azurerm_container_registry.app.login_server
}

output "resource_group" {
  value = azurerm_resource_group.app.name
}

output "container_app" {
  value = azurerm_container_app.app.name
}

output "key_vault_uri" {
  value = azurerm_key_vault.app.vault_uri
}

output "deployer_client_id" {
  description = "GitHub Actions: secret AZURE_CLIENT_ID. GitLab CI/CD: environment variable AZURE_CLIENT_ID. Jenkins: credential azure-client-id-<environment>."
  value       = local.ci_enabled ? azurerm_user_assigned_identity.deployer[0].client_id : null
}

output "tenant_id" {
  description = "GitHub Actions: secret AZURE_TENANT_ID. GitLab CI/CD: variable AZURE_TENANT_ID."
  value       = data.azurerm_client_config.current.tenant_id
}
