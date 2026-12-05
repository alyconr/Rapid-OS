<!-- rapid-topology: web-mobile-backend -->
# 🏗️ TOPOLOGY: WEB APP, MOBILE APP & API

## ARCHITECTURE
- **Type:** Two clients on one API of your own: a web app (`frontend/`, or `web/` with a framework that also serves the API) and a mobile app (`mobile/`), plus the backend (`backend/`).
- **Communication:** HTTPS to the API, described by one OpenAPI contract that both clients follow.
- **Database:** owned by the backend. Neither client talks to the database.

## DATA STRATEGY
- **One API, two clients.** Business rules live in the backend, not twice in the clients. A rule a client needs offline is a copy, and the backend still checks it.
- **Old app versions keep working.** The web app updates on deploy, but phones update late: the API changes by adding, and the backend answers app versions below the minimum supported one with a clear "update the app" error.
- **Auth:** the same accounts for both clients. The web app keeps the session in secure cookies; the mobile app uses OAuth 2.0 with PKCE and keeps tokens only in secure storage (Keychain, Android Keystore).
- **Secrets stay on the server.** Nothing in the web bundle or in the app binary is secret.
