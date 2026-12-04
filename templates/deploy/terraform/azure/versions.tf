# Generado por rapid deploy scaffold. Rapid OS no ejecuta terraform apply: lo hace el pipeline o la persona.
terraform {
  required_version = ">= 1.6.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 5.16"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.9"
    }
  }

  # Estado remoto: crea antes la cuenta de almacenamiento y el contenedor, y descomenta este bloque.
  # backend "azurerm" {
  #   resource_group_name  = "<<STATE_RESOURCE_GROUP>>"
  #   storage_account_name = "<<STATE_STORAGE_ACCOUNT>>"
  #   container_name       = "tfstate"
  #   key                  = "<<APP_NAME>>.tfstate"
  #   use_azuread_auth     = true
  # }
}

# Desde azurerm 5.0 el proveedor no registra Resource Providers por defecto: main.tf registra los que usa.
provider "azurerm" {
  features {}
  subscription_id = var.subscription_id
}
