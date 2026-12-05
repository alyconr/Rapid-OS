---
title: Apps móviles
description: Crea una app móvil con Rapid OS - el componente mobile, sus topologías, el stack Expo y dónde vive cada parte.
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

`expo` es React Native con Expo SDK 58 y Expo Router. Flutter, Android (Kotlin) e iOS (Swift) llegan en los siguientes pull requests de la 3.3.

Además de los factores de todo stack, un stack móvil describe `platforms`, `native_access`, `build_requirements`, `ota_updates`, `app_size` y `ui_fidelity`. Su `hosting_fit` dice dónde se distribuye la app: `app-store`, `google-play` o ambas.

## Dónde vive cada parte

| Proyecto | Carpetas |
|---|---|
| Una app sola, o sobre un BaaS | La app en la raíz del proyecto. Las carpetas del proveedor (`supabase/`, `functions/`) también en la raíz. |
| Una app y un backend | `mobile/` y `backend/` |
| Un frontend web, una app y un backend | `frontend/`, `mobile/` y `backend/` |
| Un framework que es a la vez la app web y la API (Next.js, Nuxt, SvelteKit, Rails, Django, Laravel), y una app | `web/` y `mobile/` |

El comando de test de cada componente, su regla de arquitectura y las carpetas del workflow de seguridad siguen la misma disposición. Con `mobile-backend` el comando de test combinado ejecuta `pnpm --dir mobile exec jest` y el comando del backend en `backend/`.

## Arquitectura

La app sigue la regla de funcionalidades de los frontends: `src/features/<f>/` con `index.ts` como único punto público y las capas `ui`, `state`, `data-access` y `model`, más `src/shared/`. Las rutas de Expo Router viven en `src/app/` y solo importan el `index.ts` de cada funcionalidad. `model/` no importa React Native ni los módulos de Expo (`react-native`, `expo`, `expo-*`, `@expo/*`, `@react-navigation/*`): lo que toca el dispositivo vive en `data-access/`. Sobre Supabase o Firebase el SDK del proveedor se importa solo desde `data-access` y desde el cliente único de `shared`, como en un frontend web. `rapid arch check` comprueba ambas cosas.

## Seguridad

Un proyecto con app recibe una sección de `security.md` basada en [OWASP MASVS 2.1.0](https://mas.owasp.org/MASVS/): almacenamiento seguro para los tokens, nada secreto en el binario, TLS sin excepciones, enlaces profundos y WebViews tratados como entrada externa, la versión mínima soportada y las declaraciones de privacidad de ambas tiendas (`PrivacyInfo.xcprivacy` y la sección de seguridad de los datos de Google Play). Corporate añade resiliencia: Play Integrity y App Attest, comprobados por el servidor. Consulta la [base de seguridad](../concepts/security-baseline.md#apps-móviles).

El workflow de seguridad de una app Expo es el de TypeScript, ejecutado en la carpeta de la app.

## Compilar y publicar

Rapid OS nunca compila, firma ni publica una app. `tech-stack.md` dice cómo se compila (EAS Build en Expo), y la persona ejecuta `eas build` y `eas submit`. El material de firma (keystores, claves `.p8` y `.p12`, perfiles de aprovisionamiento, `key.properties`) está en las entradas de `.gitignore` del stack y vive en el almacén de secretos del CI. Generar y verificar el pipeline de las tiendas en `/rapid-deploy` llega más adelante en la 3.3.

## Detección en un repositorio existente

El escáner lee una dependencia `expo` en `package.json` como una app Expo, no como un frontend web de React, y sugiere la topología según lo que tiene al lado:

| Repositorio | Sugerencia |
|---|---|
| Una app Expo | `mobile=expo`, `mobile-only` |
| Una app Expo y un backend FastAPI | `mobile=expo`, `backend=python-fastapi`, `mobile-backend` |
| Una app Expo con Supabase | `mobile=expo`, `baas=supabase`, `mobile-baas` |
| Una app Next.js y una app Expo | `frontend=nextjs`, `backend=nextjs`, `mobile=expo`, `web-mobile-backend` |

React Native sin Expo aún no tiene stack en el catálogo: el escáner no sugiere nada para él.
