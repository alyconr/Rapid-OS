# Valores del entorno <<ENVIRONMENT>>. Sin secretos: los valores de los secretos se cargan en Secret Manager.
project_id        = "<<PROJECT_ID>>"
region            = "<<REGION>>"
app_name          = "<<APP_NAME>>"
environment       = "<<ENVIRONMENT>>"
image             = "<<IMAGE>>"
port              = <<PORT>>
health_path       = "<<HEALTH_PATH>>"
database_version  = "<<DATABASE_VERSION>>"
cache_memory_gb   = <<CACHE_MEMORY_GB>>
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
