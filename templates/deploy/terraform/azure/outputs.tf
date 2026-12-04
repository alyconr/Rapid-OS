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
  description = "Para azure/login (secreto AZURE_CLIENT_ID)."
  value       = var.github_repository == "" ? null : azurerm_user_assigned_identity.deployer[0].client_id
}

output "tenant_id" {
  description = "Para azure/login (secreto AZURE_TENANT_ID)."
  value       = data.azurerm_client_config.current.tenant_id
}
