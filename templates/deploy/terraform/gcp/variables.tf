variable "project_id" {
  description = "ID del proyecto de Google Cloud."
  type        = string
}

variable "region" {
  description = "Región de Cloud Run, Artifact Registry y Cloud SQL."
  type        = string
  default     = "us-central1"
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
  description = "Imagen a desplegar (la publica el pipeline en Artifact Registry). La primera vez puede ser una imagen de ejemplo."
  type        = string
}

variable "port" {
  description = "Puerto en el que escucha la aplicación."
  type        = number
  default     = 8080
}

variable "health_path" {
  description = "Ruta HTTP que responde 200 cuando la aplicación está sana."
  type        = string
  default     = "/health"
}

variable "public" {
  description = "Si el servicio acepta tráfico sin autenticar."
  type        = bool
  default     = true
}

variable "min_instances" {
  type    = number
  default = 0
}

variable "max_instances" {
  type    = number
  default = 3
}

variable "secret_names" {
  description = "Secretos de Secret Manager que la aplicación recibe como variables de entorno (el valor se carga fuera de Terraform)."
  type        = list(string)
  default     = []
}

variable "database_version" {
  description = "Cloud SQL: POSTGRES_17, MYSQL_8_4... Vacío para no crear base de datos."
  type        = string
  default     = ""
}

variable "database_tier" {
  type    = string
  default = "db-custom-1-3840"
}

variable "cache_memory_gb" {
  description = "Memorystore for Redis: tamaño en GB. 0 para no crear caché."
  type        = number
  default     = 0
}

variable "github_repository" {
  description = "owner/repo que puede desplegar con Workload Identity Federation (sin claves). Vacío si el CI no es GitHub Actions."
  type        = string
  default     = ""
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
