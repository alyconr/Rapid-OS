// Generado por rapid deploy scaffold. Despliega en staging en cada build de la rama principal y en producción
// tras una aprobación manual (input). La infraestructura (infra/terraform) la aplica la persona con
// terraform plan/apply: este pipeline no la cambia.
//
// if oidc
// Sin claves: el plugin OpenID Connect Provider emite un token por build y la CLI de AWS lo cambia por
// credenciales temporales del rol de despliegue que crea infra/terraform (jenkins_issuer_url, jenkins_subject).
// AWS lee las claves públicas del emisor: Jenkins debe servirlo por HTTPS accesible desde AWS, o publicarlas en
// un emisor alternativo. El agente necesita docker, aws y jq. Credenciales en Manage Jenkins > Credentials:
//   oidc-staging, oidc-production: OpenID Connect id token as file, con audiencia sts.amazonaws.com.
//   aws-role-arn-staging, aws-role-arn-production: Secret text con el output deployer_role_arn de ese entorno.
// endif
// if store
// El agente necesita docker, aws y jq. Credenciales en Manage Jenkins > Credentials:
//   aws-deployer-staging, aws-deployer-production: Username with password (access key id / secret) de un
//   usuario con permisos solo sobre ECR y ECS de ese entorno. Con el plugin AWS Credentials, o un agente en
//   AWS con un rol de instancia, sustituye withCredentials por ese mecanismo.
// endif
pipeline {
  agent any
  options {
    disableConcurrentBuilds()
  }
  environment {
    AWS_REGION = '<<AWS_REGION>>'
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
      // Reversión: aws ecs update-service --cluster <nombre> --service <nombre> --task-definition <revisión anterior>
    }
  }
}

def deploy(String target) {
  withEnv(["NAME=<<APP_NAME>>-${target}"]) {
    // if oidc
    // Con AWS_ROLE_ARN y el archivo del token, la CLI de AWS asume el rol (AssumeRoleWithWebIdentity).
    withCredentials([file(credentialsId: "oidc-${target}", variable: 'AWS_WEB_IDENTITY_TOKEN_FILE'),
                     string(credentialsId: "aws-role-arn-${target}", variable: 'AWS_ROLE_ARN')]) {
    // endif
    // if store
    withCredentials([usernamePassword(credentialsId: "aws-deployer-${target}",
                                      usernameVariable: 'AWS_ACCESS_KEY_ID',
                                      passwordVariable: 'AWS_SECRET_ACCESS_KEY')]) {
    // endif
      sh '''
        set -eu
        registry="$(aws sts get-caller-identity --query Account --output text).dkr.ecr.$AWS_REGION.amazonaws.com"
        aws ecr get-login-password --region "$AWS_REGION" | docker login --username AWS --password-stdin "$registry"
        image="$registry/$NAME:$GIT_COMMIT"
        docker build -t "$image" .
        docker push "$image"
        aws ecs describe-task-definition --task-definition "$NAME" --query taskDefinition > task.json
        jq --arg image "$image" '.containerDefinitions[0].image = $image
          | del(.taskDefinitionArn, .revision, .status, .requiresAttributes, .compatibilities, .registeredAt, .registeredBy)' \
          task.json > task-new.json
        arn=$(aws ecs register-task-definition --cli-input-json file://task-new.json --query taskDefinition.taskDefinitionArn --output text)
        aws ecs update-service --cluster "$NAME" --service "$NAME" --task-definition "$arn"
        aws ecs wait services-stable --cluster "$NAME" --services "$NAME"
      '''
      // Comprobación tras desplegar: <<SMOKE_CHECK>>
    }
  }
}
