output "service_url" {
  value = google_cloud_run_v2_service.app.uri
}

output "image_repository" {
  value = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.app.repository_id}"
}

output "workload_identity_provider" {
  description = "GitHub Actions: secret GCP_WORKLOAD_IDENTITY_PROVIDER. GitLab CI/CD: variable GCP_WORKLOAD_IDENTITY_PROVIDER. Jenkins: credential gcp-workload-identity-provider-<environment>."
  value       = try(concat(google_iam_workload_identity_pool_provider.github[*].name, google_iam_workload_identity_pool_provider.gitlab[*].name, google_iam_workload_identity_pool_provider.jenkins[*].name)[0], null)
}

output "jenkins_token_audience" {
  description = "Jenkins: the audience of the OpenID Connect id token as file credential (oidc-<environment>)."
  value       = var.jenkins_subject == "" ? null : "https://iam.googleapis.com/${google_iam_workload_identity_pool_provider.jenkins[0].name}"
}

output "deployer_service_account" {
  description = "GitHub Actions: secret GCP_SERVICE_ACCOUNT. GitLab CI/CD: variable GCP_SERVICE_ACCOUNT."
  value       = local.ci_enabled ? google_service_account.deployer[0].email : null
}

output "database_connection_name" {
  value = var.database_version == "" ? null : google_sql_database_instance.db[0].connection_name
}
