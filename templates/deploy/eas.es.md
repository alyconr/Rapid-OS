# Publicación en las tiendas con EAS (Expo)

Plantilla de partida para `docs/DEPLOYMENT.md` de una app Expo. Rapid OS no construye, no firma ni publica la app: lo hacen el pipeline o la persona.

## Destino
- **EAS Build** construye la app en los servidores de Expo, también la de iOS: no hace falta un Mac ni un runner macOS.
- **EAS Submit** sube el build a la App Store (App Store Connect y TestFlight) y a Google Play.
- Todo se declara en `eas.json`, en la carpeta de la app:
  - perfiles de `build`: `distribution: "internal"` da un APK o un IPA que se instala desde un enlace (pista internal); `distribution: "store"` da el build para las tiendas;
  - perfiles de `submit`: a qué tienda y a qué pista sube cada uno.

## Pistas (`environments` del plan)
| Pista | Google Play | App Store |
|---|---|---|
| internal | `track: "internal"` (el valor por defecto de EAS Submit) | TestFlight, testers internos |
| beta | `track: "beta"`, las pruebas abiertas; para unas pruebas cerradas, el nombre de esa pista | TestFlight, testers externos |
| production | `track: "production"`; con `releaseStatus: "inProgress"` y `rollout` (0–1) sale por fases | Versión en la App Store; la publicación por fases se elige en App Store Connect |

`releaseStatus` admite `completed` (por defecto), `draft`, `halted` e `inProgress`; `rollout` solo se acepta con `inProgress`.

## Configuración y secretos
- CI sin sesión: la variable `EXPO_TOKEN` (un token de acceso de Expo) en el gestor de secretos del CI. Nunca en el repositorio.
- Firma: las credenciales que gestiona EAS (`eas credentials`) o las que la persona sube allí. El keystore de Android, los certificados y los perfiles de aprovisionamiento no se versionan (`*.jks`, `*.keystore`, `*.p12`, `*.mobileprovision` en `.gitignore`).
- App Store: una clave de la API de App Store Connect (`ascApiKeyId`, `ascApiKeyIssuerId` y el archivo `.p8`), o la que guarda `eas credentials`; `ascAppId` identifica la app.
- Google Play: la clave JSON de una cuenta de servicio con acceso a la app (`serviceAccountKeyPath`), como secreto del CI.

## Lo que la persona ejecuta (Rapid OS nunca lo hace)
- `eas credentials`: preparar la firma.
- `eas build --profile preview`: el primer build interno, para comprobar que instala y abre.
- `eas submit` lo ejecuta el pipeline tras el merge, y la subida a producción solo tras una aprobación manual.

## Verificación y reversión
- Comprobación tras publicar: el build de la pista internal se instala y abre en un dispositivo real.
- Reversión en Google Play: detener el despliegue por fases (Halt rollout en Play Console); quien ya actualizó se queda en esa versión. Una corrección es un build nuevo.
- Reversión en la App Store: pausar la publicación por fases (dura 7 días; se puede pausar hasta 30 días en total). Una corrección es una versión nueva.

## Costes
- Plan Free de EAS: 15 builds de Android y 15 de iOS al mes, en cola de baja prioridad (https://expo.dev/pricing).
- Cuentas de las tiendas: Apple Developer Program, 99 USD al año; Google Play, 25 USD una vez.

## Fuentes oficiales
- https://expo.dev/pricing
- https://docs.expo.dev/build/internal-distribution/
- https://docs.expo.dev/accounts/programmatic-access/
- https://github.com/expo/eas-cli/blob/main/packages/eas-json/src/submit/schema.ts
- https://github.com/expo/eas-cli/blob/main/packages/eas-json/schema/eas.schema.json
- https://developer.apple.com/help/app-store-connect/update-your-app/release-a-version-update-in-phases/
- https://support.google.com/googleplay/android-developer/answer/6346149
- https://developers.google.com/android-publisher/tracks
- https://developer.apple.com/programs/enroll/
- https://support.google.com/googleplay/android-developer/answer/6112435
