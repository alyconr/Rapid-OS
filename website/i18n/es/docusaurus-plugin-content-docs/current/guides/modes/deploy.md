---
title: Modo Deploy
description: Prepara un despliegue limpio con un run gobernado. Rapid OS analiza el repositorio, acuerda contigo el perfil, la plataforma, la IaC y el CI/CD, y genera y verifica los artefactos. Nunca despliega.
---

# Modo Deploy

El modo **Deploy** prepara el despliegue de tu proyecto dentro de un run gobernado. Analiza el repositorio, recomienda dónde y cómo desplegarlo según tu perfil (prototipo, MVP o corporativo) y genera los artefactos: Terraform, el pipeline de CI/CD, el Dockerfile o `wrangler.toml`. Después los verifica. **Rapid OS genera y verifica los artefactos de despliegue; nunca despliega.** Nunca ejecuta `terraform apply`, `terraform plan`, `gcloud run deploy` ni `wrangler deploy`. Despliega el pipeline después del merge, o lo haces tú.

---

## Con el shortcut `/rapid-deploy`

```text
/rapid-deploy
/rapid-deploy gcp con staging y producción
```

(En Codex: `$rapid-deploy …`.) El shortcut conduce el run completo; la instalación y la invocación por harness están en la [guía de shortcuts](../shortcuts.md).

Qué hace su playbook (`templates/modes/deploy.json` y las reglas del Conductor):

1. **Analiza el repositorio.** El agente ejecuta `rapid deploy recommend --json` y `rapid scan --json`, y lee `docs/DEPLOYMENT.md` si existe. Después lee el código para responder las preguntas que deciden un despliegue: el punto de entrada del servidor y su puerto, las variables de entorno que lee, la ruta de salud, los jobs en segundo plano o cron, los SDK externos, las migraciones, las escrituras en el disco local, los websockets. Si el proyecto está indexado con [CodeGraph](../extras.md) (`codegraph.indexed` en la salida de `recommend`), el agente le hace esas preguntas a `codegraph_explore`. Si la CLI de CodeGraph está instalada pero el proyecto no tiene índice, te ofrece `codegraph init` una vez. Si no, lee los archivos. Cada hallazgo entra en el plan como una entrada de `code_facts` con su `archivo:línea`.
2. **Te pregunta primero el perfil** y te explica qué implica cada uno:

   | Perfil | Plataformas que recomienda | IaC | CI/CD | Entornos |
   | :--- | :--- | :--- | :--- | :--- |
   | `prototype` | Plataformas que construyen desde git: Vercel, Netlify, Cloudflare, Render, Railway, Firebase Hosting, Cloud Run desde el código | El archivo propio de la plataforma (`native`) o ninguno. **Nunca Terraform** | La integración con git de la plataforma, o un workflow mínimo | Uno |
   | `mvp` | Un PaaS o contenedores gestionados (Cloud Run, ECS, Container Apps, Render, Railway) | `native`; Terraform opcional | GitHub Actions, GitLab CI o Jenkins | `staging` + `production` |
   | `corporate` | AWS, Azure o GCP | **Terraform obligatorio** | Obligatorio, con OIDC/WIF y aprobación manual para `production` | `staging` + `production` |

   El perfil por defecto sale del arquetipo del setup (`corporate` → `corporate`; si no, `mvp`); `prototype` solo existe en el plan de despliegue.
3. **Presenta 2-3 opciones** de `recommend`, cada una con sus razones, su esfuerzo, su dependencia de la plataforma y lo que el repositorio ya tiene. La configuración que existe se reutiliza, no se duplica: un `vercel.json`, `wrangler.toml`, `Jenkinsfile` o `*.tf` va primero. Una necesidad del código (`--needs long-running,websockets,local-files,native-modules`) descarta las plataformas que no la cumplen, y dice por qué.
4. **En un prototipo, capas gratuitas.** `recommend` dice si cada opción cubre todos los servicios del proyecto (hosting, base de datos, caché…) enteramente en capas gratuitas (`free_tier.coverage`: `full`, `partial` o `none`), con sus límites, sus advertencias (se duerme tras inactividad, caduca, pide tarjeta) y la página oficial y la fecha en que se comprobó. Las capas gratuitas cambian: confirma los límites en la fuente. Un prototipo nunca recibe un servicio de pago sin que el agente te lo pregunte.
5. **Redacta la spec** con su `deploy_plan` (abajo) e inicia el run. Después `rapid deploy scaffold` escribe los archivos en el workspace del run; el agente rellena cada `<<MARCADOR>>` y actualiza `docs/DEPLOYMENT.md`; y `rapid check --gate gate.deploy-verification -- rapid deploy verify` tiene que pasar.
6. **Entrega.** En `await_human_approval`, `rapid next` trae `action.deploy`: el plan, los comandos que ejecutas con tus credenciales (`terraform -chdir=infra/terraform plan -var-file=<entorno>.tfvars`), quién despliega después del merge y el recordatorio de que Rapid OS no lo hace. El agente lista cada comprobación que `verify` omitió porque faltaba una herramienta.

El resto de esta guía describe el mismo ciclo con comandos (**Modo avanzado**), útil para CI, depuración y auditoría.

---

## El plan de despliegue

Una spec de despliegue lleva `deploy_plan`; `rapid start deploy` rechaza una spec sin un plan válido (`RAPID1445`).

```json
{
  "profile": "mvp",
  "platform": "gcp",
  "iac": "terraform",
  "ci": "github-actions",
  "environments": ["staging", "production"],
  "secrets_strategy": "Secret Manager por entorno; CI sin claves con Workload Identity Federation",
  "rollback": "Dirigir el tráfico a la revisión anterior de Cloud Run",
  "smoke_check": "GET /health devuelve 200 tras cada despliegue",
  "registry": "Artifact Registry",
  "cost": "paid",
  "code_facts": [{"fact": "El servidor escucha en el puerto de PORT (8000 por defecto)", "source": "src/app/main.py:12"}]
}
```

- `profile`: `prototype`, `mvp` o `corporate`. `platform`: una guía de `templates/deploy/` (`aws`, `azure`, `gcp`, `cloudflare`, `vercel`, `netlify`, `firebase-hosting`, `render`, `railway`, `dokploy`).
- `iac`: `terraform` (solo `aws`, `azure` y `gcp`), `native` o `none`. `ci`: `github-actions`, `gitlab-ci`, `jenkins` o `none`.
- Las reglas del perfil: un `prototype` con Terraform se rechaza; un plan `corporate` en `aws`, `azure` o `gcp` necesita Terraform y un CI. Con Jenkins necesita además `ci_auth: oidc`, o `ci_auth: store` con un `ci_auth_reason`.
- `environments` (al menos uno, sin repetir), `secrets_strategy`, `rollback` y `smoke_check` son obligatorios. `artifacts` lista archivos adicionales que `verify` comprueba (rutas relativas, nunca bajo `.rapid-os/`). `cost` (`free-tier`, `paid`, `unknown`) y `code_facts` son opcionales.
- `ci_auth` (`oidc` o `store`) solo se usa con `jenkins` en `aws`, `azure` o `gcp`: cómo entra el Jenkinsfile en la nube. Sin él, Jenkins usa el almacén de credenciales, como antes de la 3.4. `ci_auth_reason` solo va con `store`. GitHub Actions y GitLab CI/CD despliegan siempre sin claves y no llevan `ci_auth`.

## Publicación en las tiendas

Una app móvil tiene su propio plan, aparte del de hosting: un proyecto con backend y app ejecuta `/rapid-deploy` dos veces. `rapid deploy recommend` añade `mobile_options` cuando el setup tiene un stack móvil, y `store_accounts`: el Apple Developer Program (99 USD al año) y la cuenta de desarrollador de Google Play (25 USD, un único pago), cada una con su fuente y la fecha en que se comprobó.

```json
{
  "profile": "mvp",
  "platform": "eas",
  "iac": "native",
  "ci": "github-actions",
  "stores": ["app-store", "google-play"],
  "environments": ["internal", "production"],
  "secrets_strategy": "EXPO_TOKEN y las credenciales de EAS en el gestor de secretos del CI",
  "rollback": "Detener el despliegue por fases en Google Play; pausar la publicación por fases en la App Store",
  "smoke_check": "El build interno se instala y abre en un dispositivo"
}
```

- `platform`: `eas` (solo Expo; construye iOS en los servidores de Expo, sin Mac) o `fastlane` (cualquier stack móvil; el build de iOS necesita un runner macOS). Una app Android nativa solo llega a `google-play`, y una iOS nativa solo a `app-store`.
- `stores` es obligatorio, y solo lo admite una plataforma de tiendas. `iac` es `native`: la configuración es `eas.json` o el Fastfile.
- `environments` son pistas: `internal` (pruebas internas de Play, testers internos de TestFlight), `beta` (las pruebas abiertas de Play, o el nombre de una pista de pruebas cerradas; testers externos de TestFlight) y `production`. Un `prototype` se queda antes de `production`; `mvp` y `corporate` necesitan `internal` o `beta` antes de `production`, y `corporate` necesita un CI.
- El pipeline de las tiendas vive junto al de hosting: `.github/workflows/rapid-release-mobile.yml`, `.gitlab/ci/rapid-mobile.yml` o `Jenkinsfile.mobile`.
- En la entrega, la persona recibe los comandos que ejecuta ella: `eas credentials` y `eas build --profile preview`, o `bundle exec fastlane <ios|android> beta`. Rapid OS nunca ejecuta `eas build`, `eas submit`, `eas credentials` ni una lane de fastlane.

Las guías `rapid deploy --target eas` y `rapid deploy --target fastlane` cubren las pistas, los secretos de firma y la reversión: detener un despliegue por fases en Google Play, o pausar una publicación por fases en la App Store (dura 7 días y se puede pausar hasta 30 días en total).

## Política y gate

- `mvp` y `corporate`: riesgo `high`, clase `architectural`. El run necesita un worktree aislado (`rapid start deploy --spec-file - --worktree`), la baseline, los tests, la revisión y la verificación final.
- `prototype`: riesgo `medium`, clase `bounded`. Sigue siendo rápido, sin workspace aislado ni revisión.
- `corporate` añade `gate.security-review`.
- Todo run de despliegue tiene `gate.deploy-verification`, que no se puede dispensar. Solo pasa con un `rapid check` cuyo comando es `rapid deploy verify` y que sale en 0; otro comando que salga en 0 no cuenta.

## Qué escribe `rapid deploy scaffold`

Lee el plan del run activo y escribe en su workspace. Nunca sobrescribe: si un archivo existe, la versión nueva se escribe a su lado como `<archivo>.new`, que el agente integra y borra (`verify` falla mientras quede uno). Un `Dockerfile` o un `wrangler.*` que el proyecto ya tiene se reutiliza tal cual. Sin un run de despliegue activo con plan es `RAPID1447`.

| Plan | Archivos |
| :--- | :--- |
| `iac: terraform` (aws, azure, gcp) | `infra/terraform/{versions,variables,main,outputs}.tf` y un `<entorno>.tfvars` por entorno. El backend del estado va comentado: configúralo antes del primer `terraform init`. Cada `.tfvars` pide solo la identidad sin claves del CI del plan: `github_repository` con GitHub Actions, `gitlab_project_path`, `gitlab_url` y `gitlab_ref` con GitLab CI/CD, o `jenkins_issuer_url` y `jenkins_subject` con Jenkins y `ci_auth: oidc`. |
| `ci: github-actions` | `.github/workflows/rapid-deploy.yml`: un job por entorno, sin claves (OIDC/WIF), acciones fijadas por SHA y `production` tras los revisores obligatorios del entorno. |
| `ci: gitlab-ci` | `.gitlab-ci.yml`: sin claves en aws, azure y gcp (cada job pide a GitLab un token OIDC con `id_tokens`), `production` con `when: manual` en un entorno protegido. Consulta [GitLab CI/CD sin claves](#gitlab-cicd-sin-claves). |
| `ci: jenkins` | `Jenkinsfile`: un paso `input` antes de `production`. En aws, azure y gcp, `ci_auth: oidc` usa un token de OpenID Connect por build (credenciales `oidc-<entorno>`) y `ci_auth: store` (el valor por defecto) lee claves de larga duración del almacén de credenciales de Jenkins; `scaffold` anota lo que cada uno te deja a ti. |
| Una plataforma de contenedores (aws, azure; gcp, render, railway, dokploy por encima de `prototype`) | `Dockerfile` para Python, TypeScript/JavaScript, Go o Java/Kotlin: multi-stage, `USER` sin privilegios, `HEALTHCHECK`. |
| `platform: cloudflare`, `iac: native` | `wrangler.toml` con `[env.staging]` y los bindings de D1, KV, R2, Hyperdrive y Queues comentados. |
| `platform: eas` | `eas.json` en la carpeta de la app (`mobile/` junto a otro código): los perfiles de build `development`, `preview` (distribución interna) y `production` (los números de versión los lleva EAS), y un perfil de submit por pista, con `android` para Google Play (su `track`; `production` empieza un despliegue por fases al 10 %) e `ios` para la App Store (`ascAppId`). |
| `platform: eas` con CI | `.github/workflows/rapid-release-mobile.yml`, `.gitlab/ci/rapid-mobile.yml` (inclúyelo desde `.gitlab-ci.yml`) o `Jenkinsfile.mobile`: EAS Build en la rama principal y después un job de `eas submit` por pista, cada uno tras una aprobación (un entorno de GitHub con revisores obligatorios, `when: manual`, `input`). |
| `platform: fastlane` (Flutter, Android, iOS) | `fastlane/Fastfile`, `fastlane/Appfile` y `Gemfile` en la carpeta de la app: por plataforma, una lane `beta` (`track:internal` o `track:beta`; TestFlight en iOS) y una `release` (`production` de Google Play con un despliegue por fases al 10 %; la App Store con publicación por fases, sin enviarla a revisión). El build es el del stack (`flutter build`, `gradle bundle`, `build_app` con `match`), y las claves llegan por variables de entorno. Una app Expo recibe una nota en su lugar: publícala con `eas`, o ejecuta `npx expo prebuild` y escribe el Fastfile a partir de la guía. |
| `platform: fastlane` con CI | El mismo archivo de pipeline: un job por plataforma y pista, cada uno tras una aprobación, iOS en macOS (`macos-latest`; un marcador para la etiqueta del runner de GitLab o la del agente de Jenkins). El job de Android decodifica el keystore de subida desde un secreto en base64. |

Después de configurar el backend, ejecuta `terraform init` desde `infra/terraform` usando el Terraform Registry oficial y confirma el `.terraform.lock.hcl` generado. Las restricciones de proveedor generadas son exactas. Mientras siga abierta la investigación [HCSEC-2026-64 de HashiCorp](https://discuss.hashicorp.com/t/hcsec-2026-64-security-update-regarding-hashicorp-ci-systems-updated-december-9-2026/78844), no ejecutes `terraform init -upgrade`; revisa el aviso antes de cambiar los pins de proveedores.

Se generan pipelines para `aws`, `azure`, `gcp`, `cloudflare`, `eas` y `fastlane`. En las demás plataformas despliega su propia integración con git, y `scaffold` lo dice.

### GitLab CI/CD sin claves

En `aws`, `azure` y `gcp` el pipeline de GitLab no guarda ninguna clave de la nube. Cada job pide a GitLab un token de identidad (`id_tokens`) y lo cambia por credenciales temporales de la identidad de despliegue que crea el módulo de Terraform cuando `gitlab_project_path` tiene valor:

| Nube | El job | Lo que crea Terraform y en qué confía |
| :--- | :--- | :--- |
| `aws` | `aud: sts.amazonaws.com`; la CLI de AWS asume `AWS_ROLE_ARN` con el archivo del token (`AWS_WEB_IDENTITY_TOKEN_FILE`) | Un proveedor OIDC de IAM para `gitlab_url` (`create_gitlab_oidc_provider = false` en el segundo entorno de la misma cuenta) y el rol de despliegue, para el `sub` `project_path:<gitlab_project_path>:ref_type:branch:ref:<gitlab_ref>` |
| `azure` | `aud: api://AzureADTokenExchange`; `az login --service-principal ... --federated-token` | Una credencial federada en la identidad de despliegue, con emisor `gitlab_url` y el mismo `sub` |
| `gcp` | `aud: $CI_SERVER_URL`; `gcloud iam workload-identity-pools create-cred-config` y `gcloud auth login --cred-file` | Un proveedor `gitlab` en el pool (emisor `gitlab_url/`, audiencia `gitlab_url`) que solo acepta ese proyecto, `gitlab_ref` como rama protegida y el entorno del módulo |

Rellena las variables de CI/CD del pipeline con `terraform output` de cada entorno, con alcance a ese entorno, y protege `gitlab_ref` y el entorno `production`. El `sub` por defecto de GitLab no lleva el entorno, así que en `aws` y `azure` las identidades de staging y de producción confían en el mismo proyecto y la misma rama: las separan las variables con alcance por entorno (`AWS_ROLE_ARN`, `AZURE_CLIENT_ID`) y el entorno protegido `production`. En `gcp` el proveedor comprueba además la claim `environment` del token.

El job de GCP construye la imagen con Docker-in-Docker, como el workflow de GitHub, así que la cuenta de servicio de despliegue no necesita ningún rol de Cloud Build. 
Jenkins despliega sin claves con `ci_auth: oidc`. Necesita el plugin [OpenID Connect Provider](https://plugins.jenkins.io/oidc-provider/), y la nube tiene que poder leer su emisor (`https://<jenkins>/oidc` por defecto) por HTTPS, o Jenkins publica sus claves en un emisor alternativo. Los módulos confían entonces en `jenkins_subject`, la `sub` exacta del job que despliega (por defecto, su URL), para el emisor `jenkins_issuer_url`. Cada credencial `oidc-<entorno>` es un *OpenID Connect id token as file* con la audiencia que nombra la cabecera del Jenkinsfile: `sts.amazonaws.com`, `api://AzureADTokenExchange`, o el output `jenkins_token_audience` en GCP. Un mismo job despliega los dos entornos, así que las dos identidades confían en la misma `sub`: las separan el paso `input` y las credenciales por entorno. Con `ci_auth: store` el Jenkinsfile sigue leyendo claves de larga duración del almacén de credenciales de Jenkins, y un plan `corporate` tiene que explicar el motivo en `ci_auth_reason`.

## Qué comprueba `rapid deploy verify`

Imprime `PASS`, `FAIL` o `SKIPPED` por comprobación y sale con 1 cuando falla alguna (`RAPID1446`):

- existe cada archivo del plan y no queda ningún `.new` pendiente;
- no queda ningún `<<MARCADOR>>` fuera de los comentarios, ni secretos en claro (claves de nube, claves privadas, tokens);
- el Dockerfile corre con un `USER` sin privilegios y tiene `HEALTHCHECK`;
- cada `uses:` del workflow está fijado a un SHA de 40 caracteres con su versión en un comentario;
- `production` tiene una aprobación manual en el CI elegido;
- un pipeline sin claves para `aws`, `azure` o `gcp` (GitHub Actions, GitLab CI/CD, o Jenkins con `ci_auth: oidc`) no nombra ninguna clave de la nube de larga duración: `AWS_SECRET_ACCESS_KEY`, `AZURE_CLIENT_SECRET` o un `az login` con contraseña, `activate-service-account`, `--key-file` o `credentials_json` (los comentarios no cuentan);
- `wrangler.toml` es TOML válido.
- En un plan de tiendas: `eas.json` tiene los builds `preview` y `production` y un perfil de submit por pista para cada tienda; todo job que sube a una tienda (`eas submit`, `deliver`, `supply`, `pilot`, `upload_to_*`, una lane `beta` o `release` de fastlane) espera una aprobación; git no sigue material de firma (`*.jks`, `*.keystore`, `*.p8`, `*.p12`, `*.mobileprovision`, `key.properties`; leído con `git ls-files`); y un `.gitignore` del proyecto o de la app lista esos patrones. Con `npx` y Expo instalado en la app también ejecuta `npx expo config --json`. Nunca ejecuta `eas build`, `eas submit` ni `eas credentials`.
- En fastlane: el Fastfile tiene las lanes `beta` y `release` de cada tienda, lee la clave de App Store Connect con `app_store_connect_api_key` y ninguna clave de Play desde un archivo; todo job de iOS corre en macOS; y ningún archivo de Gradle de la app escribe una contraseña de firma. Con `bundle`, el Fastfile y `Gemfile.lock` ejecuta `bundle exec fastlane lanes`, que solo lista las lanes; nunca ejecuta una.

Con las herramientas en el `PATH` también ejecuta `terraform fmt -check`, `terraform init -backend=false` y `terraform validate`, `docker build` (si el daemon responde y usa contenedores Linux: un Docker Desktop en modo de contenedores Windows no puede construir las imágenes Linux de las plantillas, así que la construcción queda `SKIPPED`), `actionlint` y `npx wrangler deploy --dry-run` (si el proyecto depende de `wrangler`). Una herramienta que falta queda `SKIPPED` con el aviso `RAPID1448`. El gate pasa con comprobaciones omitidas, por eso el agente las nombra una a una en la entrega. `verify` nunca ejecuta `terraform plan` ni `apply`: te imprime el comando del plan.

## Modo avanzado

```bash
rapid deploy recommend --profile prototype --json      # solo lectura: opciones, capas gratuitas, estado de CodeGraph
rapid start deploy --json                              # la plantilla de la spec (action.spec_template)
rapid start deploy --spec-file spec.json --worktree    # el run, con su worktree aislado
rapid deploy scaffold                                  # los archivos, en el workspace del run
rapid check --gate gate.deploy-verification -- rapid deploy verify
rapid next                                             # la entrega con el plan
```

`rapid deploy <plataforma>` sigue imprimiendo la guía de la plataforma sin escribir nada; ver [Despliegue](../deployment.md).
