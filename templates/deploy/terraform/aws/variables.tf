variable "region" {
  type    = string
  default = "us-east-1"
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
  description = "Image to deploy (the pipeline publishes it to ECR). The first time it can be a sample image."
  type        = string
}

variable "port" {
  type    = number
  default = 8080
}

variable "health_path" {
  description = "HTTP path that answers 200 when the application is healthy."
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
  description = "Secrets Manager secrets the task receives as environment variables (the value is loaded outside Terraform)."
  type        = list(string)
  default     = []
}

variable "database_engine" {
  description = "RDS: postgres, mysql or mariadb. Empty to create no database."
  type        = string
  default     = ""
}

variable "database_instance_class" {
  type    = string
  default = "db.t4g.micro"
}

variable "cache_node_type" {
  description = "ElastiCache (Valkey): node type. Empty to create no cache."
  type        = string
  default     = ""
}

variable "create_github_oidc_provider" {
  description = "false in the second environment of the same AWS account: the GitHub OIDC provider already exists."
  type        = bool
  default     = true
}

variable "github_repository" {
  description = "owner/repo that may deploy with OIDC (no keys). Empty if the CI is not GitHub Actions."
  type        = string
  default     = ""
}

variable "create_gitlab_oidc_provider" {
  description = "false in the second environment of the same AWS account: the GitLab OIDC provider already exists."
  type        = bool
  default     = true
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

variable "create_jenkins_oidc_provider" {
  description = "false in the second environment of the same AWS account: the Jenkins OIDC provider already exists."
  type        = bool
  default     = true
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
