# Values of the <<ENVIRONMENT>> environment. No secrets: the secret values are loaded into Secrets Manager.
region          = "<<REGION>>"
app_name        = "<<APP_NAME>>"
environment     = "<<ENVIRONMENT>>"
image           = "<<IMAGE>>"
port            = <<PORT>>
health_path     = "<<HEALTH_PATH>>"
database_engine = "<<DATABASE_ENGINE>>"
cache_node_type = "<<CACHE_NODE_TYPE>>"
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
