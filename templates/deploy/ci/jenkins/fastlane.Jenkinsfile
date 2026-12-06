// Generado por rapid deploy scaffold. Crea un pipeline en Jenkins con Script Path: Jenkinsfile.mobile.
// En la rama principal, cada etapa construye la app y la sube a una pista con fastlane, tras una aprobación manual
// (input). Las de iOS corren en un agente macOS.
//
// Credenciales en Manage Jenkins > Credentials:
//   Secret file: android-upload-keystore (el keystore de subida), play-service-account (la clave JSON).
//   Secret text: android-keystore-password, android-key-alias, android-key-password, asc-key-id, asc-issuer-id,
//   asc-key-content, match-git-url, match-password, match-git-basic-authorization.
// La configuración de firma de Gradle lee ANDROID_KEYSTORE_PATH y las demás variables del entorno (Flutter:
// android/key.properties, que escribe la etapa).
pipeline {
  agent none
  options {
    disableConcurrentBuilds()
  }
  stages {
// if google-play
// if internal
    stage('Android internal') {
      when { branch 'main' }
      agent { label '<<ANDROID_AGENT_LABEL>>' }
      environment {
        ANDROID_KEYSTORE_PATH = credentials('android-upload-keystore')
        ANDROID_KEYSTORE_PASSWORD = credentials('android-keystore-password')
        ANDROID_KEY_ALIAS = credentials('android-key-alias')
        ANDROID_KEY_PASSWORD = credentials('android-key-password')
        PLAY_SERVICE_ACCOUNT_FILE = credentials('play-service-account')
      }
      steps {
        input message: 'Subir el build de Android a internal?', ok: 'Subir'
        dir('<<APP_DIR>>') {
// if flutter
          sh 'printf "storeFile=%s\\nstorePassword=%s\\nkeyAlias=%s\\nkeyPassword=%s\\n" "$ANDROID_KEYSTORE_PATH" "$ANDROID_KEYSTORE_PASSWORD" "$ANDROID_KEY_ALIAS" "$ANDROID_KEY_PASSWORD" > android/key.properties'
// endif
          sh 'bundle install'
          sh 'PLAY_SERVICE_ACCOUNT_JSON="$(cat "$PLAY_SERVICE_ACCOUNT_FILE")" bundle exec fastlane android beta track:internal'
        }
      }
    }
// endif
// if beta
    stage('Android beta') {
      when { branch 'main' }
      agent { label '<<ANDROID_AGENT_LABEL>>' }
      environment {
        ANDROID_KEYSTORE_PATH = credentials('android-upload-keystore')
        ANDROID_KEYSTORE_PASSWORD = credentials('android-keystore-password')
        ANDROID_KEY_ALIAS = credentials('android-key-alias')
        ANDROID_KEY_PASSWORD = credentials('android-key-password')
        PLAY_SERVICE_ACCOUNT_FILE = credentials('play-service-account')
      }
      steps {
        input message: 'Subir el build de Android a beta?', ok: 'Subir'
        dir('<<APP_DIR>>') {
// if flutter
          sh 'printf "storeFile=%s\\nstorePassword=%s\\nkeyAlias=%s\\nkeyPassword=%s\\n" "$ANDROID_KEYSTORE_PATH" "$ANDROID_KEYSTORE_PASSWORD" "$ANDROID_KEY_ALIAS" "$ANDROID_KEY_PASSWORD" > android/key.properties'
// endif
          sh 'bundle install'
          sh 'PLAY_SERVICE_ACCOUNT_JSON="$(cat "$PLAY_SERVICE_ACCOUNT_FILE")" bundle exec fastlane android beta track:beta'
        }
      }
    }
// endif
// if production
    stage('Android production') {
      when { branch 'main' }
      agent { label '<<ANDROID_AGENT_LABEL>>' }
      environment {
        ANDROID_KEYSTORE_PATH = credentials('android-upload-keystore')
        ANDROID_KEYSTORE_PASSWORD = credentials('android-keystore-password')
        ANDROID_KEY_ALIAS = credentials('android-key-alias')
        ANDROID_KEY_PASSWORD = credentials('android-key-password')
        PLAY_SERVICE_ACCOUNT_FILE = credentials('play-service-account')
      }
      steps {
        input message: 'Subir el build de Android a production?', ok: 'Subir'
        dir('<<APP_DIR>>') {
// if flutter
          sh 'printf "storeFile=%s\\nstorePassword=%s\\nkeyAlias=%s\\nkeyPassword=%s\\n" "$ANDROID_KEYSTORE_PATH" "$ANDROID_KEYSTORE_PASSWORD" "$ANDROID_KEY_ALIAS" "$ANDROID_KEY_PASSWORD" > android/key.properties'
// endif
          sh 'bundle install'
          sh 'PLAY_SERVICE_ACCOUNT_JSON="$(cat "$PLAY_SERVICE_ACCOUNT_FILE")" bundle exec fastlane android release'
        }
      }
    }
// endif
// endif
// if app-store
// if internal
    stage('iOS internal') {
      when { branch 'main' }
      // Un agente macOS con Xcode, Ruby y Bundler.
      agent { label '<<MACOS_AGENT_LABEL>>' }
      environment {
        ASC_KEY_ID = credentials('asc-key-id')
        ASC_ISSUER_ID = credentials('asc-issuer-id')
        ASC_KEY_CONTENT = credentials('asc-key-content')
        MATCH_GIT_URL = credentials('match-git-url')
        MATCH_PASSWORD = credentials('match-password')
        MATCH_GIT_BASIC_AUTHORIZATION = credentials('match-git-basic-authorization')
      }
      steps {
        input message: 'Subir el build de iOS a internal?', ok: 'Subir'
        dir('<<APP_DIR>>') {
          sh 'bundle install'
          sh 'bundle exec fastlane ios beta track:internal'
        }
      }
    }
// endif
// if beta
    stage('iOS beta') {
      when { branch 'main' }
      // Un agente macOS con Xcode, Ruby y Bundler.
      agent { label '<<MACOS_AGENT_LABEL>>' }
      environment {
        ASC_KEY_ID = credentials('asc-key-id')
        ASC_ISSUER_ID = credentials('asc-issuer-id')
        ASC_KEY_CONTENT = credentials('asc-key-content')
        MATCH_GIT_URL = credentials('match-git-url')
        MATCH_PASSWORD = credentials('match-password')
        MATCH_GIT_BASIC_AUTHORIZATION = credentials('match-git-basic-authorization')
      }
      steps {
        input message: 'Subir el build de iOS a beta?', ok: 'Subir'
        dir('<<APP_DIR>>') {
          sh 'bundle install'
          sh 'bundle exec fastlane ios beta track:beta'
        }
      }
    }
// endif
// if production
    stage('iOS production') {
      when { branch 'main' }
      // Un agente macOS con Xcode, Ruby y Bundler.
      agent { label '<<MACOS_AGENT_LABEL>>' }
      environment {
        ASC_KEY_ID = credentials('asc-key-id')
        ASC_ISSUER_ID = credentials('asc-issuer-id')
        ASC_KEY_CONTENT = credentials('asc-key-content')
        MATCH_GIT_URL = credentials('match-git-url')
        MATCH_PASSWORD = credentials('match-password')
        MATCH_GIT_BASIC_AUTHORIZATION = credentials('match-git-basic-authorization')
      }
      steps {
        input message: 'Subir el build de iOS a production?', ok: 'Subir'
        dir('<<APP_DIR>>') {
          sh 'bundle install'
          sh 'bundle exec fastlane ios release'
        }
      }
    }
// endif
// endif
  }
}
