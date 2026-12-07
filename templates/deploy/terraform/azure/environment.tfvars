# Valores del entorno <<ENVIRONMENT>>. Sin secretos: los valores de los secretos se cargan en Key Vault.
subscription_id   = "<<SUBSCRIPTION_ID>>"
location          = "<<REGION>>"
app_name          = "<<APP_NAME>>"
environment       = "<<ENVIRONMENT>>"
image             = "<<IMAGE>>"
port              = <<PORT>>
health_path       = "<<HEALTH_PATH>>"
postgres_version  = "<<POSTGRES_VERSION>>"
# if github-actions
github_repository = "<<GITHUB_REPOSITORY>>"
# endif
# if gitlab-ci

gitlab_project_path = "<<GITLAB_PROJECT_PATH>>"
gitlab_url          = "<<GITLAB_URL>>"
gitlab_ref          = "<<GITLAB_REF>>"
# endif
# if jenkins
# if oidc

jenkins_issuer_url = "<<JENKINS_ISSUER_URL>>"
jenkins_subject    = "<<JENKINS_SUBJECT>>"
# endif
# endif
