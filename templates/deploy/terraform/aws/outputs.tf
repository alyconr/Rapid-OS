output "service_url" {
  value = "http://${aws_lb.app.dns_name}"
}

output "image_repository" {
  value = aws_ecr_repository.app.repository_url
}

output "ecs_cluster" {
  value = aws_ecs_cluster.app.name
}

output "ecs_service" {
  value = aws_ecs_service.app.name
}

output "deployer_role_arn" {
  description = "GitHub Actions: secreto AWS_DEPLOY_ROLE_ARN. GitLab CI/CD: variable AWS_ROLE_ARN del entorno. Jenkins: credencial aws-role-arn-<entorno>."
  value       = local.ci_enabled ? aws_iam_role.deployer[0].arn : null
}

output "database_endpoint" {
  value = var.database_engine == "" ? null : aws_db_instance.db[0].endpoint
}
