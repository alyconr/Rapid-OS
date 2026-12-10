variable "project_id" {
  description = "ID of the Google Cloud project."
  type        = string
}

variable "region" {
  description = "Region of Cloud Run, Artifact Registry and Cloud SQL."
  type        = string
  default     = "us-central1"
}

variable "app_name" {
  description = "Name of the service (lowercase letters, digits and hyphens)."
  type        = string
}

variable "environment" {
  description = "Environment: staging, production..."
  type        = string
}

variable "image" {
  description = "Image to deploy (the pipeline publishes it to Artifact Registry). The first time it can be a sample image."
  type        = string
}

variable "port" {
  description = "Port the application listens on."
  type        = number
  default     = 8080
}

variable "health_path" {
  description = "HTTP path that answers 200 when the application is healthy."
  type        = string
  default     = "/health"
}

variable "public" {
  description = "Whether the service accepts unauthenticated traffic."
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
  description = "Secret Manager secrets the application receives as environment variables (the value is loaded outside Terraform)."
  type        = list(string)
  default     = []
}

variable "database_version" {
  description = "Cloud SQL: POSTGRES_17, MYSQL_8_4... Empty to create no database."
  type        = string
  default     = ""
}

variable "database_tier" {
  type    = string
  default = "db-custom-1-3840"
}

variable "cache_memory_gb" {
  description = "Memorystore for Redis: size in GB. 0 to create no cache."
  type        = number
  default     = 0
}

variable "github_repository" {
  description = "owner/repo that may deploy with Workload Identity Federation (no keys). Empty if the CI is not GitHub Actions."
  type        = string
  default     = ""
}

variable "gitlab_project_path" {
  description = "GitLab group/project that may deploy with OIDC (no keys). Empty if the CI is not GitLab CI/CD."
  type        = string
  default     = ""
}

variable "gitlab_url" {
  description = "URL of the GitLab instance that issues the tokens (gitlab.com or yours), without a trailing slash."
  type        = string
  default     = "https://gitlab.com"
}

variable "gitlab_ref" {
  description = "Protected GitLab branch that deploys (the project's main branch)."
  type        = string
  default     = "main"
}

variable "jenkins_issuer_url" {
  description = "Issuer of the tokens of the Jenkins OpenID Connect Provider plugin (https://<jenkins>/oidc or the alternative issuer), without a trailing slash. Empty if Jenkins does not use OIDC."
  type        = string
  default     = ""
}

variable "jenkins_subject" {
  description = "Exact sub claim of the tokens of the job that deploys (by default, the job URL: https://<jenkins>/job/<folder>/job/<branch>/). Empty if Jenkins does not use OIDC."
  type        = string
  default     = ""
}
