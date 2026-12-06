# Publicación en las tiendas con fastlane

Plantilla de partida para `docs/DEPLOYMENT.md` de una app Expo, Flutter, Android (Kotlin) o iOS (Swift). Rapid OS no construye, no firma ni publica la app: lo hacen el pipeline o la persona.

## Destino
- **fastlane** corre en tu CI o en la máquina de la persona y automatiza la subida a las tiendas. Se configura en `fastlane/Fastfile` (lanes) y `fastlane/Appfile`, dentro de la carpeta de la app; un `Gemfile` fija su versión (`bundle exec fastlane ...`).
- Una lane `beta` y una `release` por plataforma:
  - Google Play: `upload_to_play_store` (alias `supply`) sube el AAB a una pista;
  - App Store: `upload_to_testflight` (alias `pilot`) sube a TestFlight y `upload_to_app_store` (alias `deliver`) prepara la versión de la App Store.
- El build de iOS necesita macOS: en el CI, un runner macOS. El de Android corre en Linux.

## Pistas (`environments` del plan)
| Pista | Google Play (`upload_to_play_store`) | App Store |
|---|---|---|
| internal | `track: "internal"` | `upload_to_testflight`, testers internos |
| beta | `track: "beta"`, las pruebas abiertas; para unas pruebas cerradas, el nombre de esa pista | `upload_to_testflight`, testers externos |
| production | `track: "production"`; con `rollout` (0–1) sale por fases | `upload_to_app_store` con `phased_release: true` |

Ojo: `upload_to_play_store` usa `track: "production"` por defecto; la lane `beta` debe nombrar su pista. `release_status` admite `completed`, `draft`, `halted` e `inProgress`.

## Configuración y secretos
- App Store: una clave de la API de App Store Connect, cargada con `app_store_connect_api_key(key_id:, issuer_id:, key_content:)` desde variables del CI (por ejemplo `ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_CONTENT`). El `.p8` nunca en el repositorio.
- Google Play: la clave JSON de una cuenta de servicio con acceso a la app, como secreto del CI (`json_key_data` lee su contenido sin escribirla en disco).
- Firma de Android: el keystore de subida como secreto en base64 que el CI decodifica antes del build; ni el `.jks` ni `key.properties` se versionan.
- Firma de iOS: certificados y perfiles de aprovisionamiento fuera del repositorio (`*.p12`, `*.mobileprovision`, `*.p8` en `.gitignore`).

## Lo que genera `rapid deploy scaffold`
- `fastlane/Fastfile`, `fastlane/Appfile` y `Gemfile` en la carpeta de la app (Flutter, Android o iOS). Una app Expo no recibe Fastfile: se publica con eas, o genera antes sus carpetas nativas con `npx expo prebuild`.
- iOS firma con `match` (`setup_ci` crea un llavero temporal en el CI y `match` corre en modo `readonly`): la persona crea antes los certificados con `bundle exec fastlane match appstore`.
- La configuración de firma de Gradle lee `ANDROID_KEYSTORE_PATH`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` y `ANDROID_KEY_PASSWORD` del entorno; en Flutter, el pipeline escribe `android/key.properties`.

## Lo que la persona ejecuta (Rapid OS nunca lo hace)
- `bundle exec fastlane android beta` y `bundle exec fastlane ios beta`: el primer build de prueba, con sus credenciales.
- Las lanes `release` las ejecuta el pipeline tras el merge, solo después de una aprobación manual.

## Verificación y reversión
- Comprobación tras publicar: el build de la pista internal se instala y abre en un dispositivo real.
- Reversión en Google Play: detener el despliegue por fases (Halt rollout en Play Console, o `release_status: "halted"`); quien ya actualizó se queda en esa versión. Una corrección es un build nuevo.
- Reversión en la App Store: pausar la publicación por fases (dura 7 días; se puede pausar hasta 30 días en total). Una corrección es una versión nueva.

## Costes
- fastlane es gratuito y de código abierto; el coste es el del CI (los runners macOS cuestan más que los Linux).
- Cuentas de las tiendas: Apple Developer Program, 99 USD al año; Google Play, 25 USD una vez.

## Fuentes oficiales
- https://docs.fastlane.tools/actions/upload_to_play_store/
- https://docs.fastlane.tools/actions/upload_to_testflight/
- https://docs.fastlane.tools/actions/upload_to_app_store/
- https://docs.fastlane.tools/actions/app_store_connect_api_key/
- https://docs.fastlane.tools/actions/match/
- https://docs.fastlane.tools/actions/setup_ci/
- https://docs.fastlane.tools/advanced/#directory-behavior
- https://docs.flutter.dev/deployment/cd
- https://docs.fastlane.tools/getting-started/android/release-deployment/
- https://developer.apple.com/help/app-store-connect/update-your-app/release-a-version-update-in-phases/
- https://support.google.com/googleplay/android-developer/answer/6346149
- https://developers.google.com/android-publisher/tracks
- https://developer.apple.com/programs/enroll/
- https://support.google.com/googleplay/android-developer/answer/6112435
