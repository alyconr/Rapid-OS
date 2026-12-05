---
title: Mobile apps
description: Build a mobile app with Rapid OS - the mobile component, its topologies, the Expo, Flutter and Android stacks and where each part lives.
---

# Mobile apps

A project can have a mobile app as one of its components. The app is the `mobile` component, chosen like any other stack, and four topologies include it:

| Topology | Components | What it is |
|---|---|---|
| `mobile-only` | `mobile` | One app with no server of its own; its data lives on the device. |
| `mobile-backend` | `mobile`, `backend` | One app and one API of your own. |
| `mobile-baas` | `mobile`, `baas` | One app on Supabase or Firebase, with no server of your own. |
| `web-mobile-backend` | `frontend`, `mobile`, `backend` | A web app and a mobile app on one API of your own. |

```bash
rapid setup set topology mobile-backend
rapid setup set stack expo --component mobile
rapid setup set stack python-fastapi --component backend
```

A web app and a mobile app on Supabase or Firebase (`web-mobile-baas`) is planned for a later 3.3 release.

## Stacks

| Stack | Language | Tests | Built with |
|---|---|---|---|
| `expo` | TypeScript | `pnpm exec jest` (`jest-expo` preset) | EAS Build, from macOS, Linux or Windows |
| `flutter` | Dart | `flutter test`, run in the app's folder | `flutter build appbundle` anywhere; `flutter build ipa` only on macOS with Xcode |
| `android-kotlin` | Kotlin | `./gradlew testDebugUnitTest`, run in the app's folder | `./gradlew bundleRelease` on Windows, macOS, Linux or ChromeOS |

`expo` is React Native with Expo SDK 58 and Expo Router. `flutter` is Flutter 3.50 with Dart 3, for iOS 15 and Android 7 (API 24) or later. `android-kotlin` is a native Android app with Kotlin and Jetpack Compose, distributed only on Google Play. iOS (Swift) arrives in the next 3.3 pull request.

Besides the factors every stack has, a mobile stack describes `platforms`, `native_access`, `build_requirements`, `ota_updates`, `app_size` and `ui_fidelity`. Its `hosting_fit` says where the app is distributed: `app-store`, `google-play` or both.

## Where each part lives

| Project | Folders |
|---|---|
| An app alone, or on a BaaS | The app at the project root. The provider's folders (`supabase/`, `functions/`) also at the root. |
| An app and a backend | `mobile/` and `backend/` |
| A web frontend, an app and a backend | `frontend/`, `mobile/` and `backend/` |
| A framework that is both the web app and the API (Next.js, Nuxt, SvelteKit, Rails, Django, Laravel), and an app | `web/` and `mobile/` |

The test command of each component, its architecture rule and the folders of the security workflow follow the same layout. With `mobile-backend` the combined test command runs `pnpm --dir mobile exec jest` (Expo), `flutter test` inside `mobile/` (Flutter) or `./gradlew testDebugUnitTest` inside `mobile/` (Android; `gradlew.bat` on Windows), and the backend's command in `backend/`. `rapid check` reads the summary line of `flutter test` (`+passed ~skipped -failed`). Gradle prints counts only when a test fails (`6 tests completed, 1 failed, 2 skipped`), so a passing Android run has no counts to read.

## Architecture

The app follows the feature rule of the frontends: `src/features/<f>/` with `index.ts` as its only public entry and the layers `ui`, `state`, `data-access` and `model`, plus `src/shared/`. The routes of Expo Router live in `src/app/` and only import the `index.ts` of each feature. `model/` imports neither React Native nor the modules of Expo (`react-native`, `expo`, `expo-*`, `@expo/*`, `@react-navigation/*`): what touches the device lives in `data-access/`. On Supabase or Firebase the provider SDK is imported only from `data-access` and from the single client in `shared`, as in a web frontend. `rapid arch check` enforces both.

A Flutter app keeps the same layers under `lib/`, with Dart's folder names: `lib/features/<f>/` holds `<f>.dart` (its only public file, which exports what other features may use), `ui/`, `state/`, `data/` (the data-access layer) and `model/`, plus `lib/shared/`. `rapid arch check` reads `import` and `export` directives, both relative and `package:`. `model/` is plain Dart: it imports neither Flutter (`package:flutter/...`), `dart:ui`, `dart:io` nor an HTTP client (`http`, `dio`). Set `namespace_root` in `architecture.json` to the `name` in `pubspec.yaml`, so that `package:<name>/...` imports are resolved exactly. Without it, a `package:` import whose path starts with `features/` or `shared/` is taken as the app's own. On Supabase or Firebase the Dart SDK (`supabase_flutter`, `firebase_core`, `cloud_firestore`...) is imported only from `data/` and from `lib/shared/supabase_client.dart` or `firebase_client.dart`.

An Android app follows the layers of the [Android architecture guide](https://developer.android.com/topic/architecture). Each feature is a package under `app/src/main/java/com/example/app/feature/<f>/` with `ui/` (Compose screens and their `ViewModel`), the optional `domain/` (use cases) and `data/` (repositories). `ui/` may import `domain/` and `data/`, `domain/` may import `data/`, and `data/` imports neither. Another feature, or `core/`, imports only the types in the feature's root package (`<F>Navigation.kt`). `domain/` is plain Kotlin: it imports neither `android.*`, Compose, `androidx.lifecycle`, Room, Retrofit nor OkHttp. Change `com.example.app` to your app's `namespace` in `architecture.json` (`namespace_root`, `modules_root`, `shared_root`). If your code lives in `src/main/kotlin/`, change that part of the paths too. On Supabase (supabase-kt, `io.github.jan.supabase` or `io.supabase`) or Firebase (`com.google.firebase`) the SDK is imported only from `data/` and from `core/SupabaseClient.kt` or `core/FirebaseClient.kt`.

## Security

A project with an app gets a section of `security.md` based on [OWASP MASVS 2.1.0](https://mas.owasp.org/MASVS/): secure storage for tokens, nothing secret in the binary, TLS without exceptions, deep links and WebViews treated as external input, the minimum supported version, and the privacy declarations of both stores (`PrivacyInfo.xcprivacy` and Google Play's Data safety section). Corporate adds resilience: Play Integrity and App Attest, checked by the server. See [Security baseline](../concepts/security-baseline.md#mobile-apps).

The security workflow of an Expo app is the TypeScript one, run in the app's folder. A Flutter app gets `rapid-security-dart.yml`: gitleaks, semgrep and, in the app's folder, [OSV-Scanner](https://google.github.io/osv-scanner/) over `pubspec.lock`. The binary is downloaded and its checksum is verified. GitHub's dependency graph does not cover pub, so the dependency review action is not used. Commit `pubspec.lock`: without it the job fails. An Android app gets the Kotlin workflow (`rapid-security-kotlin.yml`): gitleaks, semgrep and GitHub's dependency review on pull requests, which covers the whole repository.

## Building and publishing

Rapid OS never builds, signs or submits an app. `tech-stack.md` says how the app is built (EAS Build for Expo, `flutter build appbundle` and `flutter build ipa` for Flutter, `./gradlew bundleRelease` for Android with Play App Signing), and the person runs those commands. Signing material (keystores, `.p8` and `.p12` keys, provisioning profiles, `key.properties`) is in the stack's `.gitignore` entries and lives in the CI secret store. Generating and verifying the store pipeline in `/rapid-deploy` comes later in 3.3.

## Detection in an existing repository

The scanner reads an `expo` dependency in `package.json` as an Expo app, not as a React web frontend, and a `pubspec.yaml` that depends on the Flutter SDK (`flutter: sdk: flutter`) as a Flutter app, and a Gradle build file that applies the Android application plugin (`com.android.application`, or `alias(libs.plugins.android.application)`) as an Android app. It suggests the topology from what sits beside the app:

| Repository | Suggestion |
|---|---|
| An Expo app | `mobile=expo`, `mobile-only` |
| An Expo app and a FastAPI backend | `mobile=expo`, `backend=python-fastapi`, `mobile-backend` |
| An Expo app with Supabase | `mobile=expo`, `baas=supabase`, `mobile-baas` |
| A Next.js app and an Expo app | `frontend=nextjs`, `backend=nextjs`, `mobile=expo`, `web-mobile-backend` |
| A Flutter app | `mobile=flutter`, `mobile-only` |
| A Flutter app and a FastAPI backend | `mobile=flutter`, `backend=python-fastapi`, `mobile-backend` |
| An Android app | `mobile=android-kotlin`, `mobile-only` |
| An Android app and a Java Spring Boot backend | `mobile=android-kotlin`, `backend=java-spring-boot`, `mobile-backend` |

The `android/` and `ios/` folders of a Flutter, Expo or React Native app host it: their Gradle and Xcode files are not read as an Android app or a Swift project. An Android library module (`com.android.library`) is not an app. A `pubspec.yaml` without the Flutter SDK is a Dart package, not an app. React Native without Expo has no catalog stack yet: the scanner suggests nothing for it.
