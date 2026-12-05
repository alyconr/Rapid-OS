<!-- rapid-topology: mobile-backend -->
# 🏗️ TOPOLOGY: MOBILE APP & API

## ARCHITECTURE
- **Type:** One mobile app (`mobile/`) and one API of your own (`backend/`).
- **Communication:** HTTPS to the API, described by an OpenAPI contract that lives with the backend.
- **Database:** owned by the backend. The app never talks to the database.

## DATA STRATEGY
- **Old app versions keep working.** Users update late: the API stays compatible with the versions still in use and changes by adding, not by breaking. The backend knows the minimum supported app version and answers older ones with a clear "update the app" error.
- **Auth:** OAuth 2.0 with PKCE (or the provider's native SDK). The app never stores passwords; tokens go only in secure storage (Keychain, Android Keystore).
- **Secrets stay on the server.** Third-party keys, payments and admin actions run in the backend; nothing in the binary is secret.
- **Push notifications** are sent by the backend (APNs and FCM credentials live only there).
