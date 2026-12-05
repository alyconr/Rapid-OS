---
title: Apps móviles
description: Crea una app móvil con Rapid OS - el componente mobile, sus topologías, los stacks Expo, Flutter y Android y dónde vive cada parte.
---

# Apps móviles

Un proyecto puede tener una app móvil como uno de sus componentes. La app es el componente `mobile`, que se elige como cualquier otro stack, y cuatro topologías lo incluyen:

| Topología | Componentes | Qué es |
|---|---|---|
| `mobile-only` | `mobile` | Una app sin servidor propio; sus datos viven en el dispositivo. |
| `mobile-backend` | `mobile`, `backend` | Una app y una API propia. |
| `mobile-baas` | `mobile`, `baas` | Una app sobre Supabase o Firebase, sin servidor propio. |
| `web-mobile-backend` | `frontend`, `mobile`, `backend` | Una app web y una app móvil sobre una misma API propia. |

```bash
rapid setup set topology mobile-backend
rapid setup set stack expo --component mobile
rapid setup set stack python-fastapi --component backend
```

Una app web y una app móvil sobre Supabase o Firebase (`web-mobile-baas`) está prevista para una versión posterior de la 3.3.

## Stacks

| Stack | Lenguaje | Tests | Se compila con |
|---|---|---|---|
| `expo` | TypeScript | `pnpm exec jest` (preset `jest-expo`) | EAS Build, desde macOS, Linux o Windows |
| `flutter` | Dart | `flutter test`, ejecutado en la carpeta de la app | `flutter build appbundle` en cualquier sistema; `flutter build ipa` solo en macOS con Xcode |
| `android-kotlin` | Kotlin | `./gradlew testDebugUnitTest`, ejecutado en la carpeta de la app | `./gradlew bundleRelease` en Windows, macOS, Linux o ChromeOS |

`expo` es React Native con Expo SDK 58 y Expo Router. `flutter` es Flutter 3.50 con Dart 3, para iOS 15 y Android 7 (API 24) o posteriores. `android-kotlin` es una app nativa de Android con Kotlin y Jetpack Compose, que se distribuye solo en Google Play. iOS (Swift) llega en el siguiente pull request de la 3.3.

Además de los factores de todo stack, un stack móvil describe `platforms`, `native_access`, `build_requirements`, `ota_updates`, `app_size` y `ui_fidelity`. Su `hosting_fit` dice dónde se distribuye la app: `app-store`, `google-play` o ambas.

## Dónde vive cada parte

| Proyecto | Carpetas |
|---|---|
| Una app sola, o sobre un BaaS | La app en la raíz del proyecto. Las carpetas del proveedor (`supabase/`, `functions/`) también en la raíz. |
| Una app y un backend | `mobile/` y `backend/` |
| Un frontend web, una app y un backend | `frontend/`, `mobile/` y `backend/` |
| Un framework que es a la vez la app web y la API (Next.js, Nuxt, SvelteKit, Rails, Django, Laravel), y una app | `web/` y `mobile/` |

El comando de test de cada componente, su regla de arquitectura y las carpetas del workflow de seguridad siguen la misma disposición. Con `mobile-backend` el comando de test combinado ejecuta `pnpm --dir mobile exec jest` (Expo), `flutter test` dentro de `mobile/` (Flutter) o `./gradlew testDebugUnitTest` dentro de `mobile/` (Android; `gradlew.bat` en Windows), y el comando del backend en `backend/`. `rapid check` lee la línea de resumen de `flutter test` (`+pasados ~omitidos -fallidos`). Gradle solo imprime cuentas cuando falla un test (`6 tests completed, 1 failed, 2 skipped`), así que una ejecución de Android que pasa no tiene cuentas que leer.

## Arquitectura

La app sigue la regla de funcionalidades de los frontends: `src/features/<f>/` con `index.ts` como único punto público y las capas `ui`, `state`, `data-access` y `model`, más `src/shared/`. Las rutas de Expo Router viven en `src/app/` y solo importan el `index.ts` de cada funcionalidad. `model/` no importa React Native ni los módulos de Expo (`react-native`, `expo`, `expo-*`, `@expo/*`, `@react-navigation/*`): lo que toca el dispositivo vive en `data-access/`. Sobre Supabase o Firebase el SDK del proveedor se importa solo desde `data-access` y desde el cliente único de `shared`, como en un frontend web. `rapid arch check` comprueba ambas cosas.

Una app Flutter mantiene las mismas capas bajo `lib/`, con los nombres de carpeta de Dart: `lib/features/<f>/` contiene `<f>.dart` (su único archivo público, que exporta lo que otras funcionalidades pueden usar), `ui/`, `state/`, `data/` (la capa de acceso a datos) y `model/`, más `lib/shared/`. `rapid arch check` lee las directivas `import` y `export`, tanto relativas como `package:`. `model/` es Dart puro: no importa Flutter (`package:flutter/...`), `dart:ui`, `dart:io` ni un cliente HTTP (`http`, `dio`). Pon en `namespace_root` de `architecture.json` el `name` de `pubspec.yaml` para que los imports `package:<name>/...` se resuelvan exactos. Sin él, un import `package:` cuya ruta empieza por `features/` o `shared/` se toma como propio de la app. Sobre Supabase o Firebase el SDK de Dart (`supabase_flutter`, `firebase_core`, `cloud_firestore`...) se importa solo desde `data/` y desde `lib/shared/supabase_client.dart` o `firebase_client.dart`.

Una app Android sigue las capas de la [guía de arquitectura de Android](https://developer.android.com/topic/architecture). Cada funcionalidad es un paquete bajo `app/src/main/java/com/example/app/feature/<f>/` con `ui/` (pantallas de Compose y su `ViewModel`), el `domain/` opcional (casos de uso) y `data/` (repositorios). `ui/` puede importar `domain/` y `data/`, `domain/` puede importar `data/`, y `data/` no importa ninguna de las dos. Otra funcionalidad, o `core/`, importa solo los tipos del paquete raíz de la funcionalidad (`<F>Navigation.kt`). `domain/` es Kotlin puro: no importa `android.*`, Compose, `androidx.lifecycle`, Room, Retrofit ni OkHttp. Cambia `com.example.app` por el `namespace` de tu app en `architecture.json` (`namespace_root`, `modules_root`, `shared_root`). Si tu código vive en `src/main/kotlin/`, cambia también esa parte de las rutas. Sobre Supabase (supabase-kt, `io.github.jan.supabase` o `io.supabase`) o Firebase (`com.google.firebase`) el SDK se importa solo desde `data/` y desde `core/SupabaseClient.kt` o `core/FirebaseClient.kt`.

## Seguridad

Un proyecto con app recibe una sección de `security.md` basada en [OWASP MASVS 2.1.0](https://mas.owasp.org/MASVS/): almacenamiento seguro para los tokens, nada secreto en el binario, TLS sin excepciones, enlaces profundos y WebViews tratados como entrada externa, la versión mínima soportada y las declaraciones de privacidad de ambas tiendas (`PrivacyInfo.xcprivacy` y la sección de seguridad de los datos de Google Play). Corporate añade resiliencia: Play Integrity y App Attest, comprobados por el servidor. Consulta la [base de seguridad](../concepts/security-baseline.md#apps-móviles).

El workflow de seguridad de una app Expo es el de TypeScript, ejecutado en la carpeta de la app. Una app Flutter recibe `rapid-security-dart.yml`: gitleaks, semgrep y, en la carpeta de la app, [OSV-Scanner](https://google.github.io/osv-scanner/) sobre `pubspec.lock`. El binario se descarga y se verifica su suma de comprobación. El grafo de dependencias de GitHub no cubre pub, así que no se usa la acción de revisión de dependencias. Haz commit de `pubspec.lock`: sin él el job falla. Una app Android recibe el workflow de Kotlin (`rapid-security-kotlin.yml`): gitleaks, semgrep y la revisión de dependencias de GitHub en los pull requests, que cubre todo el repositorio.

## Compilar y publicar

Rapid OS nunca compila, firma ni publica una app. `tech-stack.md` dice cómo se compila (EAS Build en Expo; `flutter build appbundle` y `flutter build ipa` en Flutter; `./gradlew bundleRelease` en Android, con Play App Signing), y la persona ejecuta esos comandos. El material de firma (keystores, claves `.p8` y `.p12`, perfiles de aprovisionamiento, `key.properties`) está en las entradas de `.gitignore` del stack y vive en el almacén de secretos del CI. Generar y verificar el pipeline de las tiendas en `/rapid-deploy` llega más adelante en la 3.3.

## Detección en un repositorio existente

El escáner lee una dependencia `expo` en `package.json` como una app Expo, no como un frontend web de React, y un `pubspec.yaml` que depende del SDK de Flutter (`flutter: sdk: flutter`) como una app Flutter, y un archivo de compilación de Gradle que aplica el plugin de aplicación de Android (`com.android.application`, o `alias(libs.plugins.android.application)`) como una app Android. Sugiere la topología según lo que tiene la app al lado:

| Repositorio | Sugerencia |
|---|---|
| Una app Expo | `mobile=expo`, `mobile-only` |
| Una app Expo y un backend FastAPI | `mobile=expo`, `backend=python-fastapi`, `mobile-backend` |
| Una app Expo con Supabase | `mobile=expo`, `baas=supabase`, `mobile-baas` |
| Una app Next.js y una app Expo | `frontend=nextjs`, `backend=nextjs`, `mobile=expo`, `web-mobile-backend` |
| Una app Flutter | `mobile=flutter`, `mobile-only` |
| Una app Flutter y un backend FastAPI | `mobile=flutter`, `backend=python-fastapi`, `mobile-backend` |
| Una app Android | `mobile=android-kotlin`, `mobile-only` |
| Una app Android y un backend Java Spring Boot | `mobile=android-kotlin`, `backend=java-spring-boot`, `mobile-backend` |

Las carpetas `android/` e `ios/` de una app Flutter, Expo o React Native la alojan: sus archivos de Gradle y de Xcode no se leen como una app Android ni como un proyecto Swift. Un módulo de biblioteca de Android (`com.android.library`) no es una app. Un `pubspec.yaml` sin el SDK de Flutter es un paquete Dart, no una app. React Native sin Expo aún no tiene stack en el catálogo: el escáner no sugiere nada para él.
