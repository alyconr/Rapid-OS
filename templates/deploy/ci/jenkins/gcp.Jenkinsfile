// Generado por rapid deploy scaffold. Despliega en staging en cada build de la rama principal y en producción
// tras una aprobación manual (input). La infraestructura (infra/terraform) la aplica la persona con
// terraform plan/apply: este pipeline no la cambia.
//
// if oidc
// Sin claves (Workload Identity Federation): el plugin OpenID Connect Provider emite un token por build y gcloud
// lo cambia por credenciales temporales de la cuenta de servicio de despliegue que crea infra/terraform
// (jenkins_issuer_url, jenkins_subject). Google lee las claves públicas del emisor: Jenkins debe servirlo por HTTPS
// accesible desde Google, o publicarlas en un emisor alternativo. El agente necesita gcloud, docker y curl.
// Credenciales en Manage Jenkins > Credentials:
//   oidc-staging, oidc-production: OpenID Connect id token as file, con el output jenkins_token_audience del entorno.
//   gcp-workload-identity-provider-<entorno>: Secret text con el output workload_identity_provider del entorno.
//   gcp-service-account-<entorno>: Secret text con el output deployer_service_account del entorno.
// endif
// if store
// El agente necesita gcloud y curl. Credenciales en Manage Jenkins > Credentials:
//   gcp-deployer-staging, gcp-deployer-production: Secret file con las credenciales de una cuenta de servicio
//   con roles/run.developer, roles/cloudbuild.builds.editor y roles/iam.serviceAccountUser.
// endif
pipeline {
  agent any
  options {
    disableConcurrentBuilds()
  }
  environment {
    GCP_PROJECT_ID = '<<GCP_PROJECT_ID>>'
    GCP_REGION = '<<GCP_REGION>>'
  }
  stages {
    stage('Staging') {
      when { branch 'main' }
      steps {
        deploy('staging')
      }
    }
    stage('Production') {
      when { branch 'main' }
      steps {
        input message: 'Desplegar en producción?', ok: 'Desplegar'
        deploy('production')
      }
      // Reversión: gcloud run services update-traffic <servicio> --to-revisions <revisión anterior>=100
    }
  }
}

def deploy(String target) {
  def service = "<<APP_NAME>>-${target}"
  def image = "${env.GCP_REGION}-docker.pkg.dev/${env.GCP_PROJECT_ID}/${service}/<<APP_NAME>>:${env.GIT_COMMIT}"
  // if oidc
  withCredentials([file(credentialsId: "oidc-${target}", variable: 'ID_TOKEN_FILE'),
                   string(credentialsId: "gcp-workload-identity-provider-${target}", variable: 'GCP_WORKLOAD_IDENTITY_PROVIDER'),
                   string(credentialsId: "gcp-service-account-${target}", variable: 'GCP_SERVICE_ACCOUNT')]) {
    sh '''
      set -eu
      gcloud iam workload-identity-pools create-cred-config "$GCP_WORKLOAD_IDENTITY_PROVIDER" \
        --service-account "$GCP_SERVICE_ACCOUNT" --credential-source-file "$ID_TOKEN_FILE" \
        --output-file "$WORKSPACE_TMP/gcp-credentials.json"
      gcloud auth login --brief --cred-file "$WORKSPACE_TMP/gcp-credentials.json"
    '''
    sh "gcloud config set project '${env.GCP_PROJECT_ID}'"
    // El agente construye la imagen: la cuenta de servicio de despliegue no tiene roles de Cloud Build.
    sh "gcloud auth configure-docker '${env.GCP_REGION}-docker.pkg.dev' --quiet"
    sh "docker build -t '${image}' . && docker push '${image}'"
  // endif
  // if store
  withCredentials([file(credentialsId: "gcp-deployer-${target}", variable: 'GCP_CREDENTIALS')]) {
    sh 'gcloud auth activate-service-account --key-file "$GCP_CREDENTIALS"'
    sh "gcloud config set project '${env.GCP_PROJECT_ID}'"
    // Cloud Build construye la imagen con el Dockerfile del repositorio.
    sh "gcloud builds submit --tag '${image}' ."
  // endif
    sh "gcloud run deploy '${service}' --image '${image}' --region '${env.GCP_REGION}' --quiet"
    // Comprobación tras desplegar: <<SMOKE_CHECK>>
    sh """
      url=\$(gcloud run services describe '${service}' --region '${env.GCP_REGION}' --format 'value(status.url)')
      curl --fail --retry 5 --retry-delay 5 "\$url<<HEALTH_PATH>>"
    """
  }
}
