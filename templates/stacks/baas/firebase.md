# 🔥 TECH STACK: FIREBASE (BaaS)
- **Backend as a service:** Firebase (Cloud Firestore, Authentication, Cloud Storage, Cloud Functions and Hosting).
- **Data:** Firestore collections and documents; the queries drive the model and the indexes live in the repository.
- **Data security:** Firestore and Storage rules that deny by default (`allow read, write: if false;`), tested in the emulator with `@firebase/rules-unit-testing`; App Check on in production.
- **Credentials:** the web configuration (its `apiKey` included) identifies the project and is not secret; service account credentials and the Admin SDK exist only on the server.
- **Server functions:** Cloud Functions for Firebase (Node.js 20 or 22) in `functions/src/<module>/`; the TypeScript code compiles to `functions/lib/`.
- **Local development:** Firebase CLI and Emulator Suite (`firebase emulators:start`, `firebase emulators:exec`); the person runs it. The emulators are not for production.
- **Testing:** the project's test command is the frontend's (`gate.tests` passes without Java or emulators). The rules are tested with `firebase emulators:exec "<manager> run test:rules"` in the CI job and, locally, the person runs it.
- **Supply chain:** the project's package manager installs no version published less than seven days ago: with pnpm, the `pnpm-workspace.yaml` settings of the frontend template; with npm, `.npmrc` with `min-release-age=7` (days; npm 11.10 or later); with Yarn, `.yarnrc.yml` with `npmMinimalAgeGate: "7d"` (Yarn 4.10 or later). Without them semgrep `p/owasp-top-ten` fails the security workflow. Sources: https://docs.npmjs.com/cli/v11/using-npm/config#min-release-age, https://yarnpkg.com/configuration/yarnrc#npmMinimalAgeGate.
- **Version Control:** Git.
<!-- Sources (official documentation, verified when this template was written):
  https://firebase.google.com/docs/emulator-suite/install_and_configure
  https://firebase.google.com/docs/rules/unit-tests
  https://firebase.google.com/docs/firestore/security/get-started
  https://firebase.google.com/docs/app-check
  https://firebase.google.com/docs/admin/setup
  https://firebase.google.com/docs/projects/api-keys
  https://firebase.google.com/docs/functions/get-started
  https://firebase.google.com/docs/functions/typescript -->
