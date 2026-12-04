// Generado por rapid deploy scaffold. Despliega en staging en cada build de la rama principal y en producción
// tras una aprobación manual (input). La infraestructura (infra/terraform) la aplica la persona con
// terraform plan/apply: este pipeline no la cambia.
//
// El agente necesita gcloud y curl. Credenciales en Manage Jenkins > Credentials:
//   gcp-deployer-staging, gcp-deployer-production: Secret file con las credenciales de una cuenta de servicio
//   con roles/run.developer, roles/cloudbuild.builds.editor y roles/iam.serviceAccountUser.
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
  withCredentials([file(credentialsId: "gcp-deployer-${target}", variable: 'GCP_CREDENTIALS')]) {
    sh 'gcloud auth activate-service-account --key-file "$GCP_CREDENTIALS"'
    sh "gcloud config set project '${env.GCP_PROJECT_ID}'"
    // Cloud Build construye la imagen con el Dockerfile del repositorio.
    sh "gcloud builds submit --tag '${image}' ."
    sh "gcloud run deploy '${service}' --image '${image}' --region '${env.GCP_REGION}' --quiet"
    // Comprobación tras desplegar: <<SMOKE_CHECK>>
    sh """
      url=\$(gcloud run services describe '${service}' --region '${env.GCP_REGION}' --format 'value(status.url)')
      curl --fail --retry 5 --retry-delay 5 "\$url<<HEALTH_PATH>>"
    """
  }
}
