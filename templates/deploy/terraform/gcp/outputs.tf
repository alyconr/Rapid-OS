output "service_url" {
  value = google_cloud_run_v2_service.app.uri
}

output "image_repository" {
  value = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.app.repository_id}"
}

output "workload_identity_provider" {
  description = "Para google-github-actions/auth (secreto GCP_WORKLOAD_IDENTITY_PROVIDER)."
  value       = var.github_repository == "" ? null : google_iam_workload_identity_pool_provider.github[0].name
}

output "deployer_service_account" {
  description = "Para google-github-actions/auth (secreto GCP_SERVICE_ACCOUNT)."
  value       = var.github_repository == "" ? null : google_service_account.deployer[0].email
}

output "database_connection_name" {
  value = var.database_version == "" ? null : google_sql_database_instance.db[0].connection_name
}
