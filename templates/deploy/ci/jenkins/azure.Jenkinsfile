// Generado por rapid deploy scaffold. Despliega en staging en cada build de la rama principal y en producción
// tras una aprobación manual (input). La infraestructura (infra/terraform) la aplica la persona con
// terraform plan/apply: este pipeline no la cambia.
//
// El agente necesita az. Credenciales en Manage Jenkins > Credentials:
//   azure-deployer-staging, azure-deployer-production: Username with password (client id / client secret) de
//   un principal de servicio con AcrPush sobre el registro y Contributor sobre el grupo de recursos del entorno.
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
    withCredentials([usernamePassword(credentialsId: "azure-deployer-${target}",
                                      usernameVariable: 'AZURE_CLIENT_ID',
                                      passwordVariable: 'AZURE_CLIENT_SECRET')]) {
      sh '''
        set -eu
        az login --service-principal --username "$AZURE_CLIENT_ID" --password "$AZURE_CLIENT_SECRET" --tenant "$AZURE_TENANT_ID"
        az acr build --registry "$AZURE_ACR_NAME" --image "<<APP_NAME>>:$GIT_COMMIT" .
        az containerapp update --name "ca-$NAME" --resource-group "rg-$NAME" \
          --image "$AZURE_ACR_NAME.azurecr.io/<<APP_NAME>>:$GIT_COMMIT"
      '''
      // Comprobación tras desplegar: <<SMOKE_CHECK>>
    }
  }
}
