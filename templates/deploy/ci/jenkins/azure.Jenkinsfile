// Generado por rapid deploy scaffold. Despliega en staging en cada build de la rama principal y en producción
// tras una aprobación manual (input). La infraestructura (infra/terraform) la aplica la persona con
// terraform plan/apply: este pipeline no la cambia.
//
// if oidc
// Sin claves: el plugin OpenID Connect Provider emite un token por build y az entra con la credencial federada de
// la identidad de despliegue que crea infra/terraform (jenkins_issuer_url, jenkins_subject). Azure lee las claves
// públicas del emisor: Jenkins debe servirlo por HTTPS accesible desde Azure, o publicarlas en un emisor
// alternativo. El agente necesita az. Credenciales en Manage Jenkins > Credentials:
//   oidc-staging, oidc-production: OpenID Connect id token as file, con audiencia api://AzureADTokenExchange.
//   azure-client-id-staging, azure-client-id-production: Secret text con el output deployer_client_id del entorno.
// endif
// if store
// El agente necesita az. Credenciales en Manage Jenkins > Credentials:
//   azure-deployer-staging, azure-deployer-production: Username with password (client id / client secret) de
//   un principal de servicio con AcrPush sobre el registro y Contributor sobre el grupo de recursos del entorno.
// endif
pipeline {
  agent any
  options {
    disableConcurrentBuilds()
  }
  environment {
    AZURE_TENANT_ID = '<<AZURE_TENANT_ID>>'
    AZURE_ACR_NAME = '<<AZURE_ACR_NAME>>'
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
      // Reversión: az containerapp update --name ca-<nombre> --resource-group rg-<nombre> --image <imagen anterior>
    }
  }
}

def deploy(String target) {
  withEnv(["NAME=<<APP_NAME>>-${target}"]) {
    // if oidc
    withCredentials([file(credentialsId: "oidc-${target}", variable: 'ID_TOKEN_FILE'),
                     string(credentialsId: "azure-client-id-${target}", variable: 'AZURE_CLIENT_ID')]) {
      sh '''
        set -eu
        az login --service-principal --username "$AZURE_CLIENT_ID" --tenant "$AZURE_TENANT_ID" --federated-token "$(cat "$ID_TOKEN_FILE")"
      '''
    // endif
    // if store
    withCredentials([usernamePassword(credentialsId: "azure-deployer-${target}",
                                      usernameVariable: 'AZURE_CLIENT_ID',
                                      passwordVariable: 'AZURE_CLIENT_SECRET')]) {
      sh '''
        set -eu
        az login --service-principal --username "$AZURE_CLIENT_ID" --password "$AZURE_CLIENT_SECRET" --tenant "$AZURE_TENANT_ID"
      '''
    // endif
      sh '''
        set -eu
        az acr build --registry "$AZURE_ACR_NAME" --image "<<APP_NAME>>:$GIT_COMMIT" .
        az containerapp update --name "ca-$NAME" --resource-group "rg-$NAME" \
          --image "$AZURE_ACR_NAME.azurecr.io/<<APP_NAME>>:$GIT_COMMIT"
      '''
      // Comprobación tras desplegar: <<SMOKE_CHECK>>
    }
  }
}
