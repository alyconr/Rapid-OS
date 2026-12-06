<!-- rapid-topology: web-mobile-baas -->
# 🏗️ TOPOLOGY: WEB APP & MOBILE APP ON A MANAGED BACKEND

## ARCHITECTURE
- **Type:** Two clients on a managed backend: a web app (`frontend/`) and a mobile app (`mobile/`). There is no server of your own.
<!-- if supabase -->
- **Provider:** Supabase (Postgres, Auth, Storage, Realtime, Edge Functions).
<!-- endif -->
<!-- if firebase -->
- **Provider:** Firebase (Firestore, Authentication, Storage, Cloud Functions, Cloud Messaging).
<!-- endif -->
<!-- if provider-undecided -->
- **Provider:** the managed backend is not decided yet (`rapid setup set stack <id> --component baas`).
<!-- endif -->
<!-- if ssr -->
- **Web app:** runs code on a server (SSR framework). Its server holds the provider session and runs the web app's mutations.
<!-- endif -->
<!-- if spa -->
- **Web app:** single-page app. The provider SDK runs in the browser.
<!-- endif -->
- **Mobile app:** the provider SDK runs on the device.

## DATA STRATEGY
- **The provider's access rules are the only barrier.** The mobile app talks to the provider directly and anyone can unpack it: nothing in the binary protects the data. The same rules protect the data from the web app.
- **One set of rules, two clients.** Business rules live in the access rules and the provider's server functions, not twice in the clients. A rule a client needs offline is a copy, and the provider still checks it.
- **Old app versions keep working.** The web app updates on deploy, but phones update late: change the schema and the server functions by adding, and keep the rules valid for the app versions still supported.
- **Privileged work** (payments, admin actions, third-party secrets, push to other users) goes in the provider's server functions, never in either client.
<!-- if ssr -->
- **Web mutations:** create, update and delete from the web app's server, with the provider client built for the server. The server client reads the user's session from cookies; never trust an id sent by the client.
<!-- endif -->
- **Tokens and sessions** in the mobile app live in the platform's secure storage (Keychain, Android Keystore), not in plain preferences.
<!-- if supabase -->
- **Access rules:** Row Level Security (RLS) is enabled on every table of an exposed schema, with policies tested by `supabase test db` (in the CI job, and by the person with Supabase running locally; not part of the project's test command).
- **Keys:** the publishable key (`sb_publishable_...`, formerly `anon`) may ship to the browser and in the app. The secret key (`sb_secret_...`, formerly `service_role`) never leaves a server function.
- **Server functions:** Edge Functions in `supabase/functions/<module>/`.
<!-- endif -->
<!-- if firebase -->
- **Access rules:** Firestore and Storage rules deny by default (`allow read, write: if false;`) and open only what each feature needs; they are tested in the emulator.
- **App Check** is enabled for the services both clients use, with reCAPTCHA Enterprise on the web, Play Integrity on Android and App Attest on iOS. The Firebase config of each client only identifies the project; it is not a secret and it is not protection either.
- **Server functions:** Cloud Functions in `functions/src/<module>/`. Admin SDK and service-account credentials exist only on the server.
<!-- endif -->
- **Auth:** managed by the provider, with the same accounts for both clients; neither client stores passwords or issues tokens.
- **SDK imports:** in each client the provider SDK is imported only from the data-access layer of a feature and from the single provider client in `shared`. `rapid arch check` enforces it.
