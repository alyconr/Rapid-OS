// Generado por rapid deploy scaffold. En cada pull request sube una versión de vista previa; en la rama
// principal despliega en staging y, tras una aprobación manual (input), en producción.
//
// El agente necesita node y npm. Credenciales en Manage Jenkins > Credentials (Secret text):
//   cloudflare-api-token (permiso solo para editar Workers), cloudflare-account-id
// wrangler.toml define [env.staging]; el entorno de producción es el principal.
pipeline {
  agent any
  options {
    disableConcurrentBuilds()
  }
  environment {
    CLOUDFLARE_API_TOKEN = credentials('cloudflare-api-token')
    CLOUDFLARE_ACCOUNT_ID = credentials('cloudflare-account-id')
  }
  stages {
    stage('Install') {
      steps {
        sh 'npm ci'
      }
    }
    stage('Preview') {
      when { changeRequest() }
      steps {
        sh 'npx wrangler versions upload --env staging'
      }
    }
    stage('Staging') {
      when { branch 'main' }
      steps {
        sh 'npx wrangler deploy --env staging'
        // Comprobación tras desplegar: <<SMOKE_CHECK>>
      }
    }
    stage('Production') {
      when { branch 'main' }
      steps {
        input message: 'Desplegar en producción?', ok: 'Desplegar'
        sh 'npx wrangler deploy'
      }
      // Reversión: npx wrangler rollback (vuelve a la versión anterior del Worker)
    }
  }
}
