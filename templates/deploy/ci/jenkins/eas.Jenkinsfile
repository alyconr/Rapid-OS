// Generado por rapid deploy scaffold. Crea un pipeline en Jenkins con Script Path: Jenkinsfile.mobile.
// En la rama principal, EAS Build construye la app (también la de iOS, en los servidores de Expo); cada subida a
// una pista de las tiendas (eas submit) espera una aprobación manual (input).
//
// El agente necesita node y npm (y permiso para npm install --global). Credencial en Manage Jenkins > Credentials (Secret text):
//   expo-token: un token de acceso de Expo (expo.dev > Account settings > Access tokens).
// La firma y las claves de las tiendas (App Store Connect, cuenta de servicio de Google Play) viven en EAS:
// las configura la persona con `eas credentials`. Nunca en el repositorio.
pipeline {
  agent any
  options {
    disableConcurrentBuilds()
  }
  environment {
    EXPO_TOKEN = credentials('expo-token')
  }
  stages {
    stage('Install') {
      when { branch 'main' }
      steps {
        dir('<<APP_DIR>>') {
          sh 'npm ci'
          sh 'npm install --global eas-cli'
        }
      }
    }
    stage('Build') {
      when { branch 'main' }
      steps {
        dir('<<APP_DIR>>') {
          sh 'eas build --platform <<EAS_PLATFORM>> --profile production --non-interactive --wait'
        }
      }
    }
// if internal
    stage('Submit internal') {
      when { branch 'main' }
      steps {
        input message: 'Subir el build a la pista internal?', ok: 'Subir'
        dir('<<APP_DIR>>') {
          sh 'eas submit --platform <<EAS_PLATFORM>> --profile internal --latest --non-interactive'
        }
      }
      // Comprobación tras publicar: <<SMOKE_CHECK>>
    }
// endif
// if beta
    stage('Submit beta') {
      when { branch 'main' }
      steps {
        input message: 'Subir el build a la pista beta?', ok: 'Subir'
        dir('<<APP_DIR>>') {
          sh 'eas submit --platform <<EAS_PLATFORM>> --profile beta --latest --non-interactive'
        }
      }
    }
// endif
// if production
    stage('Submit production') {
      when { branch 'main' }
      steps {
        input message: 'Subir el build a producción?', ok: 'Subir'
        dir('<<APP_DIR>>') {
          sh 'eas submit --platform <<EAS_PLATFORM>> --profile production --latest --non-interactive'
        }
      }
      // Reversión: <<ROLLBACK>>
    }
// endif
  }
}
