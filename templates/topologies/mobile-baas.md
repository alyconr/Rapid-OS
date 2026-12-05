<!-- rapid-topology: mobile-baas -->
# 🏗️ TOPOLOGY: MOBILE APP ON A MANAGED BACKEND

## ARCHITECTURE
- **Type:** One mobile app (`mobile/`) on a managed backend. There is no server of your own.
<!-- if supabase -->
- **Provider:** Supabase (Postgres, Auth, Storage, Realtime, Edge Functions).
<!-- endif -->
<!-- if firebase -->
- **Provider:** Firebase (Firestore, Authentication, Storage, Cloud Functions, Cloud Messaging).
<!-- endif -->
<!-- if provider-undecided -->
- **Provider:** the managed backend is not decided yet (`rapid setup set stack <id> --component baas`).
<!-- endif -->

## DATA STRATEGY
- **The provider's access rules are the only barrier.** The app talks to the provider directly and anyone can unpack it: nothing in the binary protects the data.
- **Privileged work** (payments, admin actions, third-party secrets, push to other users) goes in the provider's server functions, never in the app.
- **Tokens and sessions** live in the platform's secure storage (Keychain, Android Keystore), not in plain preferences.
<!-- if supabase -->
- **Access rules:** Row Level Security (RLS) is enabled on every table of an exposed schema, with policies tested by `supabase test db` (in the CI job, and by the person with Supabase running locally; not part of the project's test command).
- **Keys:** the publishable key (`sb_publishable_...`, formerly `anon`) may ship in the app. The secret key (`sb_secret_...`, formerly `service_role`) never leaves a server function.
- **Server functions:** Edge Functions in `supabase/functions/<module>/`.
<!-- endif -->
<!-- if firebase -->
- **Access rules:** Firestore and Storage rules deny by default (`allow read, write: if false;`) and open only what each feature needs; they are tested in the emulator.
- **App Check** is enabled for the services the app uses, with Play Integrity on Android and App Attest on iOS. The app's Firebase config only identifies the project; it is not a secret and it is not protection either.
- **Server functions:** Cloud Functions in `functions/src/<module>/`. Admin SDK and service-account credentials exist only on the server.
<!-- endif -->
