---
title: Mobile apps
description: Build a mobile app with Rapid OS - the mobile component, its topologies, the Expo stack and where each part lives.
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

`expo` is React Native with Expo SDK 58 and Expo Router. Flutter, Android (Kotlin) and iOS (Swift) arrive in the next 3.3 pull requests.

Besides the factors every stack has, a mobile stack describes `platforms`, `native_access`, `build_requirements`, `ota_updates`, `app_size` and `ui_fidelity`. Its `hosting_fit` says where the app is distributed: `app-store`, `google-play` or both.

## Where each part lives

| Project | Folders |
|---|---|
| An app alone, or on a BaaS | The app at the project root. The provider's folders (`supabase/`, `functions/`) also at the root. |
| An app and a backend | `mobile/` and `backend/` |
| A web frontend, an app and a backend | `frontend/`, `mobile/` and `backend/` |
| A framework that is both the web app and the API (Next.js, Nuxt, SvelteKit, Rails, Django, Laravel), and an app | `web/` and `mobile/` |

The test command of each component, its architecture rule and the folders of the security workflow follow the same layout. With `mobile-backend` the combined test command runs `pnpm --dir mobile exec jest` and the backend's command in `backend/`.

## Architecture

The app follows the feature rule of the frontends: `src/features/<f>/` with `index.ts` as its only public entry and the layers `ui`, `state`, `data-access` and `model`, plus `src/shared/`. The routes of Expo Router live in `src/app/` and only import the `index.ts` of each feature. `model/` imports neither React Native nor the modules of Expo (`react-native`, `expo`, `expo-*`, `@expo/*`, `@react-navigation/*`): what touches the device lives in `data-access/`. On Supabase or Firebase the provider SDK is imported only from `data-access` and from the single client in `shared`, as in a web frontend. `rapid arch check` enforces both.

## Security

A project with an app gets a section of `security.md` based on [OWASP MASVS 2.1.0](https://mas.owasp.org/MASVS/): secure storage for tokens, nothing secret in the binary, TLS without exceptions, deep links and WebViews treated as external input, the minimum supported version, and the privacy declarations of both stores (`PrivacyInfo.xcprivacy` and Google Play's Data safety section). Corporate adds resilience: Play Integrity and App Attest, checked by the server. See [Security baseline](../concepts/security-baseline.md#mobile-apps).

The security workflow of an Expo app is the TypeScript one, run in the app's folder.

## Building and publishing

Rapid OS never builds, signs or submits an app. `tech-stack.md` says how the app is built (EAS Build for Expo), and the person runs `eas build` and `eas submit`. Signing material (keystores, `.p8` and `.p12` keys, provisioning profiles, `key.properties`) is in the stack's `.gitignore` entries and lives in the CI secret store. Generating and verifying the store pipeline in `/rapid-deploy` comes later in 3.3.

## Detection in an existing repository

The scanner reads an `expo` dependency in `package.json` as an Expo app, not as a React web frontend, and suggests the topology from what sits beside it:

| Repository | Suggestion |
|---|---|
| An Expo app | `mobile=expo`, `mobile-only` |
| An Expo app and a FastAPI backend | `mobile=expo`, `backend=python-fastapi`, `mobile-backend` |
| An Expo app with Supabase | `mobile=expo`, `baas=supabase`, `mobile-baas` |
| A Next.js app and an Expo app | `frontend=nextjs`, `backend=nextjs`, `mobile=expo`, `web-mobile-backend` |

React Native without Expo has no catalog stack yet: the scanner suggests nothing for it.
