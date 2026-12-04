# Generado por rapid deploy scaffold. Rapid OS no ejecuta terraform apply: lo hace el pipeline o la persona.
terraform {
  required_version = ">= 1.6.0"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 8.12"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.9"
    }
  }

  # Estado remoto: crea antes el bucket (con versionado) y descomenta este bloque.
  # backend "gcs" {
  #   bucket = "<<STATE_BUCKET>>"
  #   prefix = "<<APP_NAME>>"
  # }
}

provider "google" {
  project = var.project_id
  region  = var.region
}
