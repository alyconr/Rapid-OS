variable "region" {
  type    = string
  default = "us-east-1"
}

variable "app_name" {
  description = "Nombre del servicio (minúsculas, números y guiones)."
  type        = string
}

variable "environment" {
  description = "Entorno: staging, production..."
  type        = string
}

variable "image" {
  description = "Imagen a desplegar (la publica el pipeline en ECR). La primera vez puede ser una imagen de ejemplo."
  type        = string
}

variable "port" {
  type    = number
  default = 8080
}

variable "health_path" {
  description = "Ruta HTTP que responde 200 cuando la aplicación está sana."
  type        = string
  default     = "/health"
}

variable "cpu" {
  type    = number
  default = 256
}

variable "memory" {
  type    = number
  default = 512
}

variable "desired_count" {
  type    = number
  default = 1
}

variable "secret_names" {
  description = "Secretos de Secrets Manager que la tarea recibe como variables de entorno (el valor se carga fuera de Terraform)."
  type        = list(string)
  default     = []
}

variable "database_engine" {
  description = "RDS: postgres, mysql o mariadb. Vacío para no crear base de datos."
  type        = string
  default     = ""
}

variable "database_instance_class" {
  type    = string
  default = "db.t4g.micro"
}

variable "cache_node_type" {
  description = "ElastiCache (Valkey): tipo de nodo. Vacío para no crear caché."
  type        = string
  default     = ""
}

variable "create_github_oidc_provider" {
  description = "false en el segundo entorno de la misma cuenta de AWS: el proveedor OIDC de GitHub ya existe."
  type        = bool
  default     = true
}

variable "github_repository" {
  description = "owner/repo que puede desplegar con OIDC (sin claves). Vacío si el CI no es GitHub Actions."
  type        = string
  default     = ""
}

variable "create_gitlab_oidc_provider" {
  description = "false en el segundo entorno de la misma cuenta de AWS: el proveedor OIDC de GitLab ya existe."
  type        = bool
  default     = true
}

variable "gitlab_project_path" {
  description = "grupo/proyecto de GitLab que puede desplegar con OIDC (sin claves). Vacío si el CI no es GitLab CI/CD."
  type        = string
  default     = ""
}

variable "gitlab_url" {
  description = "URL de la instancia de GitLab que emite los tokens (gitlab.com o la tuya), sin barra final."
  type        = string
  default     = "https://gitlab.com"
}

variable "gitlab_ref" {
  description = "Rama protegida de GitLab que despliega (la rama principal del proyecto)."
  type        = string
  default     = "main"
}

variable "create_jenkins_oidc_provider" {
  description = "false en el segundo entorno de la misma cuenta de AWS: el proveedor OIDC de Jenkins ya existe."
  type        = bool
  default     = true
}

variable "jenkins_issuer_url" {
  description = "Emisor de los tokens del plugin OpenID Connect Provider de Jenkins (https://<jenkins>/oidc o el emisor alternativo), sin barra final. Vacío si Jenkins no usa OIDC."
  type        = string
  default     = ""
}

variable "jenkins_subject" {
  description = "Claim sub exacta de los tokens del job que despliega (por defecto, la URL del job: https://<jenkins>/job/<carpeta>/job/<rama>/). Vacío si Jenkins no usa OIDC."
  type        = string
  default     = ""
}
