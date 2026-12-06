---
title: Apps móviles
description: Crea una app móvil con Rapid OS - el componente mobile, sus topologías, los stacks Expo, Flutter, Android e iOS y dónde vive cada parte.
---

# Apps móviles

Un proyecto puede tener una app móvil como uno de sus componentes. La app es el componente `mobile`, que se elige como cualquier otro stack, y cinco topologías lo incluyen:

| Topología | Componentes | Qué es |
|---|---|---|
| `mobile-only` | `mobile` | Una app sin servidor propio; sus datos viven en el dispositivo. |
| `mobile-backend` | `mobile`, `backend` | Una app y una API propia. |
| `mobile-baas` | `mobile`, `baas` | Una app sobre Supabase o Firebase, sin servidor propio. |
| `web-mobile-backend` | `frontend`, `mobile`, `backend` | Una app web y una app móvil sobre una misma API propia. |
| `web-mobile-baas` | `frontend`, `mobile`, `baas` | Una app web y una app móvil sobre Supabase o Firebase, sin servidor propio. |

```bash
rapid setup set topology mobile-backend
rapid setup set stack expo --component mobile
rapid setup set stack python-fastapi --component backend
```

Con `web-mobile-baas` las reglas de acceso del proveedor protegen los datos frente a los dos clientes, y cada cliente importa el SDK del proveedor solo desde su capa de acceso a datos. `topology.md` sigue al proveedor y al framework web: con Next.js, Nuxt o SvelteKit las escrituras de la app web se hacen en su servidor.

## Stacks

| Stack | Lenguaje | Tests | Se compila con |
|---|---|---|---|
| `expo` | TypeScript | `pnpm exec jest` (preset `jest-expo`) | EAS Build, desde macOS, Linux o Windows |
| `flutter` | Dart | `flutter test`, ejecutado en la carpeta de la app | `flutter build appbundle` en cualquier sistema; `flutter build ipa` solo en macOS con Xcode |
| `android-kotlin` | Kotlin | `./gradlew testDebugUnitTest`, ejecutado en la carpeta de la app | `./gradlew bundleRelease` en Windows, macOS, Linux o ChromeOS |
| `ios-swift` | Swift | `swift test --package-path Modules` (solo macOS) | Xcode en un Mac, o un runner de macOS en el CI |

`expo` es React Native con Expo SDK 58 y Expo Router. `flutter` es Flutter 3.50 con Dart 3, para iOS 15 y Android 7 (API 24) o posteriores. `android-kotlin` es una app nativa de Android con Kotlin y Jetpack Compose, que se distribuye solo en Google Play. `ios-swift` es una app nativa de iOS con Swift 6 y SwiftUI, que se distribuye solo en la App Store.

Una app iOS necesita macOS con Xcode para sus tests y su compilación. En Windows o Linux, `rapid setup set stack ios-swift` y `rapid doctor` lo dicen (`RAPID1451`): escribe el código ahí y ejecuta los tests en un Mac o en un runner de macOS del CI.

Además de los factores de todo stack, un stack móvil describe `platforms`, `native_access`, `build_requirements`, `ota_updates`, `app_size` y `ui_fidelity`. Su `hosting_fit` dice dónde se distribuye la app: `app-store`, `google-play` o ambas.

## Dónde vive cada parte

| Proyecto | Carpetas |
|---|---|
| Una app sola, o sobre un BaaS | La app en la raíz del proyecto. Las carpetas del proveedor (`supabase/`, `functions/`) también en la raíz. |
| Una app y un backend | `mobile/` y `backend/` |
| Un frontend web, una app y un backend | `frontend/`, `mobile/` y `backend/` |
| Una app web y una app sobre un BaaS | `frontend/` y `mobile/`, también con Next.js, Nuxt o SvelteKit. Las carpetas del proveedor en la raíz. |
| Un framework que es a la vez la app web y la API (Next.js, Nuxt, SvelteKit, Rails, Django, Laravel), y una app | `web/` y `mobile/` |

El comando de test de cada componente, su regla de arquitectura y las carpetas del workflow de seguridad siguen la misma disposición. Con `mobile-backend` el comando de test combinado ejecuta `pnpm --dir mobile exec jest` (Expo), `flutter test` dentro de `mobile/` (Flutter), `./gradlew testDebugUnitTest` dentro de `mobile/` (Android; `gradlew.bat` en Windows) o `swift test --package-path mobile/Modules` (iOS), y el comando del backend en `backend/`. `rapid check` lee la línea de resumen de `flutter test` (`+pasados ~omitidos -fallidos`). Gradle solo imprime cuentas cuando falla un test (`6 tests completed, 1 failed, 2 skipped`), así que una ejecución de Android que pasa no tiene cuentas que leer. `swift test` imprime el resumen de XCTest (`Executed 6 tests, with 1 test skipped and 2 failures`) y el de Swift Testing (`Test run with 5 tests in 2 suites failed after 0.004 seconds with 2 issues`); Swift Testing cuenta incidencias, no tests fallidos, así que cada incidencia de error cuenta como un test fallido.

## Arquitectura

La app sigue la regla de funcionalidades de los frontends: `src/features/<f>/` con `index.ts` como único punto público y las capas `ui`, `state`, `data-access` y `model`, más `src/shared/`. Las rutas de Expo Router viven en `src/app/` y solo importan el `index.ts` de cada funcionalidad. `model/` no importa React Native ni los módulos de Expo (`react-native`, `expo`, `expo-*`, `@expo/*`, `@react-navigation/*`): lo que toca el dispositivo vive en `data-access/`. Sobre Supabase o Firebase el SDK del proveedor se importa solo desde `data-access` y desde el cliente único de `shared`, como en un frontend web. `rapid arch check` comprueba ambas cosas.

Una app Flutter mantiene las mismas capas bajo `lib/`, con los nombres de carpeta de Dart: `lib/features/<f>/` contiene `<f>.dart` (su único archivo público, que exporta lo que otras funcionalidades pueden usar), `ui/`, `state/`, `data/` (la capa de acceso a datos) y `model/`, más `lib/shared/`. `rapid arch check` lee las directivas `import` y `export`, tanto relativas como `package:`. `model/` es Dart puro: no importa Flutter (`package:flutter/...`), `dart:ui`, `dart:io` ni un cliente HTTP (`http`, `dio`). Pon en `namespace_root` de `architecture.json` el `name` de `pubspec.yaml` para que los imports `package:<name>/...` se resuelvan exactos. Sin él, un import `package:` cuya ruta empieza por `features/` o `shared/` se toma como propio de la app. Sobre Supabase o Firebase el SDK de Dart (`supabase_flutter`, `firebase_core`, `cloud_firestore`...) se importa solo desde `data/` y desde `lib/shared/supabase_client.dart` o `firebase_client.dart`.

Una app Android sigue las capas de la [guía de arquitectura de Android](https://developer.android.com/topic/architecture). Cada funcionalidad es un paquete bajo `app/src/main/java/com/example/app/feature/<f>/` con `ui/` (pantallas de Compose y su `ViewModel`), el `domain/` opcional (casos de uso) y `data/` (repositorios). `ui/` puede importar `domain/` y `data/`, `domain/` puede importar `data/`, y `data/` no importa ninguna de las dos. Otra funcionalidad, o `core/`, importa solo los tipos del paquete raíz de la funcionalidad (`<F>Navigation.kt`). `domain/` es Kotlin puro: no importa `android.*`, Compose, `androidx.lifecycle`, Room, Retrofit ni OkHttp. Cambia `com.example.app` por el `namespace` de tu app en `architecture.json` (`namespace_root`, `modules_root`, `shared_root`). Si tu código vive en `src/main/kotlin/`, cambia también esa parte de las rutas. Sobre Supabase (supabase-kt, `io.github.jan.supabase` o `io.supabase`) o Firebase (`com.google.firebase`) el SDK se importa solo desde `data/` y desde `core/SupabaseClient.kt` o `core/FirebaseClient.kt`.

Una app iOS guarda su código en un paquete local de Swift, `Modules/`, junto al target de la app en Xcode (`App/`). Cada funcionalidad es un target, `Modules/Sources/<F>/` con `Views/`, `State/`, `Data/` y `Model/`, más un target `Shared`. Un import de Swift nombra un módulo entero, así que la regla trabaja con módulos: una funcionalidad no importa otra (lo que comparten va en `Shared`), `Shared` no importa ninguna funcionalidad, y el target de la app las une. Lo que una funcionalidad expone es lo que declara `public`, y eso lo impone el compilador. Las capas dentro de un target no se distinguen desde un import, así que no se comprueban; aun así, un archivo de `Model/` no puede importar `SwiftUI`, `UIKit` ni `AppKit`. Sobre Supabase (supabase-swift: `Supabase`, `PostgREST`, `Realtime`) o Firebase (todo módulo `Firebase*`) el SDK se importa solo desde `Data/` y desde `Shared/SupabaseClient.swift` o `Shared/FirebaseClient.swift`.

## Seguridad

Un proyecto con app recibe una sección de `security.md` basada en [OWASP MASVS 2.1.0](https://mas.owasp.org/MASVS/): almacenamiento seguro para los tokens, nada secreto en el binario, TLS sin excepciones, enlaces profundos y WebViews tratados como entrada externa, la versión mínima soportada y las declaraciones de privacidad de ambas tiendas (`PrivacyInfo.xcprivacy` y la sección de seguridad de los datos de Google Play). Corporate añade resiliencia: Play Integrity y App Attest, comprobados por el servidor. Consulta la [base de seguridad](../concepts/security-baseline.md#apps-móviles).

El workflow de seguridad de una app Expo es el de TypeScript, ejecutado en la carpeta de la app. Una app Flutter recibe `rapid-security-dart.yml`: gitleaks, semgrep y, en la carpeta de la app, [OSV-Scanner](https://google.github.io/osv-scanner/) sobre `pubspec.lock`. El binario se descarga y se verifica su suma de comprobación. El grafo de dependencias de GitHub no cubre pub, así que no se usa la acción de revisión de dependencias. Haz commit de `pubspec.lock`: sin él el job falla. Una app Android recibe el workflow de Kotlin (`rapid-security-kotlin.yml`): gitleaks, semgrep y la revisión de dependencias de GitHub en los pull requests, que cubre todo el repositorio. Una app iOS recibe `rapid-security-swift.yml`: gitleaks, semgrep y, en la carpeta de la app, una comprobación de que las dependencias están fijadas (`Package.resolved`, y `Podfile.lock` junto a un `Podfile`). Ni el grafo de dependencias de GitHub ni OSV-Scanner leen esos archivos, así que ningún job busca vulnerabilidades en ellos: revisa a mano los avisos de las versiones fijadas.

## Compilar y publicar

Rapid OS nunca compila, firma ni publica una app. `tech-stack.md` dice cómo se compila (EAS Build en Expo; `flutter build appbundle` y `flutter build ipa` en Flutter; `./gradlew bundleRelease` en Android, con Play App Signing; un archivo de Xcode y TestFlight en iOS), y la persona ejecuta esos comandos. El material de firma (keystores, claves `.p8` y `.p12`, perfiles de aprovisionamiento, `key.properties`) está en las entradas de `.gitignore` del stack y vive en el almacén de secretos del CI. Para planear la publicación en la App Store y Google Play (EAS o fastlane, las tiendas, las pistas y los secretos de firma), ejecuta `/rapid-deploy`: consulta [Publicación en las tiendas](./modes/deploy.md#publicación-en-las-tiendas).

## Detección en un repositorio existente

El escáner lee una dependencia `expo` en `package.json` como una app Expo, no como un frontend web de React, y un `pubspec.yaml` que depende del SDK de Flutter (`flutter: sdk: flutter`) como una app Flutter, y un archivo de compilación de Gradle que aplica el plugin de aplicación de Android (`com.android.application`, o `alias(libs.plugins.android.application)`) como una app Android, y un proyecto de Xcode compilado para iOS (`SDKROOT = iphoneos` en `project.pbxproj`) o un `Podfile` con `platform :ios` como una app iOS. Un `Package.swift` solo dice Swift: puede ser un servidor o una biblioteca. Sugiere la topología según lo que tiene la app al lado:

| Repositorio | Sugerencia |
|---|---|
| Una app Expo | `mobile=expo`, `mobile-only` |
| Una app Expo y un backend FastAPI | `mobile=expo`, `backend=python-fastapi`, `mobile-backend` |
| Una app Expo con Supabase | `mobile=expo`, `baas=supabase`, `mobile-baas` |
| Una app Next.js y una app Expo | `frontend=nextjs`, `backend=nextjs`, `mobile=expo`, `web-mobile-backend` |
| Una app Next.js y una app Expo con Supabase | `frontend=nextjs`, `mobile=expo`, `baas=supabase`, `web-mobile-baas` |
| Una app Flutter | `mobile=flutter`, `mobile-only` |
| Una app Flutter y un backend FastAPI | `mobile=flutter`, `backend=python-fastapi`, `mobile-backend` |
| Una app Android | `mobile=android-kotlin`, `mobile-only` |
| Una app Android y un backend Java Spring Boot | `mobile=android-kotlin`, `backend=java-spring-boot`, `mobile-backend` |
| Una app iOS | `mobile=ios-swift`, `mobile-only` |
| Una app iOS y un backend FastAPI | `mobile=ios-swift`, `backend=python-fastapi`, `mobile-backend` |

Las carpetas `android/` e `ios/` de una app Flutter, Expo o React Native la alojan: sus archivos de Gradle y de Xcode no se leen como una app Android ni iOS. Un módulo de biblioteca de Android (`com.android.library`) no es una app. Un `pubspec.yaml` sin el SDK de Flutter es un paquete Dart, no una app. React Native sin Expo aún no tiene stack en el catálogo: el escáner no sugiere nada para él.
