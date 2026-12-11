# Deployment on Firebase Hosting

Starting point for docs/DEPLOYMENT.md. Rapid OS does not deploy; you do.

## Target
- **Static frontend or SPA**: run firebase init hosting from the project root, then firebase deploy --only hosting. The deployed directory is public in firebase.json (public by default; for a Vite SPA, use the build output directory). A SPA needs this rewrite so nonexistent routes serve index.html: {"rewrites": [{"source": "**", "destination": "/index.html"}]}.
- **Functions**: firebase deploy --only functions deploys Cloud Functions from functions/; for rules, run firebase deploy --only firestore.
- **Server-rendered applications** (Next.js or Angular with SSR): Firebase recommends App Hosting for full-stack apps; classic Hosting is for static content.

## Configuration and secrets
- Firebase web configuration (including apiKey) identifies the project and is not a secret; security rules and App Check provide protection. It can be included in frontend configuration.
- Service-account credentials and the Admin SDK are server-only. In Google environments, use Application Default Credentials. If using a key file, set GOOGLE_APPLICATION_CREDENTIALS and store the file securely outside the repository.
- For GitHub deployment, firebase init hosting:github creates a service account, encrypts its key, and uploads it as a repository secret.

## Managed services
| Role | Option |
|---|---|
| database | Cloud Firestore (documents) |
| auth | Firebase Authentication |
| storage | Cloud Storage for Firebase |
| cache, queue, stream | No managed service documented in this guide: host them outside Firebase |

## Verification and rollback
- Before production, test rules and functions in the Emulator Suite (firebase emulators:start); emulators are not for production.
- Check the site and rules after deployment. Rollback: redeploy the previous content and rules files from the repository.

## Official sources
- https://firebase.google.com/docs/hosting/quickstart
- https://firebase.google.com/docs/hosting/full-config
- https://firebase.google.com/docs/hosting/github-integration
- https://firebase.google.com/docs/functions/get-started
- https://firebase.google.com/docs/admin/setup
- https://firebase.google.com/docs/projects/api-keys
