# Generado por rapid deploy scaffold. Rapid OS no ejecuta terraform apply: lo hace el pipeline o la persona.
terraform {
  required_version = ">= 1.6.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.75"
    }
  }

  # Estado remoto: crea antes el bucket S3 (con versionado y cifrado) y descomenta este bloque.
  # backend "s3" {
  #   bucket       = "<<STATE_BUCKET>>"
  #   key          = "<<APP_NAME>>/terraform.tfstate"
  #   region       = "<<REGION>>"
  #   use_lockfile = true
  # }
}

provider "aws" {
  region = var.region

  default_tags {
    tags = {
      app         = var.app_name
      environment = var.environment
      managed-by  = "terraform"
    }
  }
}
