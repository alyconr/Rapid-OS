# SECURITY: MANDATORY BASELINE

<!-- if not prototype -->
These rules are mandatory for all new code and every change. Each rule cites, in square brackets, the standard behind it. Speed never lowers this baseline.

## Verification level

- This project verifies OWASP ASVS 5.0.0 level {ASVS_LEVEL}. Review every change against the requirements of that level. [OWASP ASVS 5.0.0, https://github.com/OWASP/ASVS]
<!-- endif -->
<!-- if prototype -->
This project is a prototype: it does not verify an OWASP ASVS level. The floor below is mandatory and is never relaxed; the rest of the document is good practice the agent follows when it does not slow the exploration down. Each rule cites, in square brackets, the standard behind it.

## Prototype floor (mandatory)

- No secret in the repository: keys go in `.env` (ignored by git) or in the platform's secret manager; CI runs gitleaks on every change. [OWASP A04:2025, CWE-798]
- No API key (AI models, payments, cloud) in frontend or mobile code nor in public variables (`NEXT_PUBLIC_*`, `VITE_*`, `EXPO_PUBLIC_*`, `NUXT_PUBLIC_*`, `PUBLIC_*`): those calls go through the backend or a provider function. Only keys that are publishable by design (Supabase's publishable key, Firebase's web key, Stripe's publishable key) go to the client. `rapid doctor` checks it (RAPID1463). [OWASP A04:2025, CWE-522]
- Fake data only: no real personal or customer data, and no copies of production databases. [CWE-359]
- Nothing in production: the prototype is deployed only as a demo (deploy profile `prototype`), never against production accounts, databases or stores.
- Dependencies pinned in a committed lockfile; CI audits them and warns about known vulnerabilities without blocking. [OWASP A03:2025, CWE-1104]
<!-- endif -->
<!-- if corporate -->
- This project also meets SLSA 1.2 Build L2 and Source L2 (see the supply chain section). [SLSA 1.2]
<!-- endif -->

## OWASP Top 10:2025

### A01 Broken Access Control

- Deny by default: every private operation checks authentication and authorization on the server, never only on the client. [OWASP A01:2025, CWE-862]
- Check that the user owns the resource before reading or changing it; a received id is never enough. [OWASP A01:2025, CWE-639]

### A02 Security Misconfiguration

- The production configuration is explicit: no debug mode, no default accounts or credentials, no exposed admin ports or endpoints. [OWASP A02:2025, CWE-16]
- Send the HTTP security headers and limit CORS to the origins that need it, never `*` with credentials. [OWASP A02:2025]

### A03 Software Supply Chain Failures

- Declare and pin every dependency; review a new dependency before adding it and prefer maintained ones. [OWASP A03:2025, CWE-1104]
- Dependencies are audited on every PR (the `rapid-security-<language>.yml` workflow already does it); a high or critical finding blocks the merge. [OWASP A03:2025]

### A04 Cryptographic Failures

- Encrypt sensitive data in transit (TLS) and at rest; do not invent cryptography, use the standard libraries. [OWASP A04:2025, CWE-327]
- Store passwords only with a slow, salted hash algorithm (Argon2id, scrypt or bcrypt); never in plain text or with a fast hash. [OWASP A04:2025, CWE-916]
- No secret, key or token in the repository, in logs or in client code; use a secret manager. [OWASP A04:2025, CWE-798]

### A05 Injection

- Use parameterized queries and safe APIs; never build SQL, shell commands, paths or templates by concatenating text. [OWASP A05:2025, CWE-89, CWE-78]
- Escape output for its context (HTML, attributes, URL, JavaScript) and validate all external input: type, length and allowed values. [OWASP A05:2025, CWE-79]

### A06 Insecure Design

- Design with a threat model: what the system must never allow is written as a rule and tested. [OWASP A06:2025]
- Limit what can be abused by design: attempt, size and rate limits on the operations the business does not want repeated without restraint. [OWASP A06:2025]

### A07 Authentication Failures

- Limit authentication attempts and block or slow down brute force; error messages do not reveal whether the user exists. [OWASP A07:2025, CWE-307]
- Sessions and tokens expire, are invalidated on logout and are regenerated on authentication. [OWASP A07:2025, CWE-613]

### A08 Software or Data Integrity Failures

- Do not deserialize untrusted data with formats that execute code; validate the schema before using the data. [OWASP A08:2025, CWE-502]
- Verify the integrity of what is installed or downloaded (lockfile with hashes, signatures or checksums). [OWASP A08:2025]

### A09 Security Logging and Alerting Failures

- Log security events (authentication, access denials, permission changes) with user and request identifiers, and make them reach someone who can react. [OWASP A09:2025, CWE-778]
- Do not log secrets, passwords, tokens or unnecessary personal data. [OWASP A09:2025, CWE-532]

### A10 Mishandling of Exceptional Conditions

- Fail closed: on an error, the operation is denied, never granted. [OWASP A10:2025]
- Handle every error and timeout path; the client gets a generic error and the detail stays only in the log. [OWASP A10:2025, CWE-209]

<!-- if supabase -->
## Backend as a service: Supabase

- RLS enabled on every table of an exposed schema (`alter table ... enable row level security`) with explicit policies per operation: a table with RLS and no policies returns no data to the API. [OWASP A01:2025, CWE-862, OWASP ASVS V8]
- Revoke the default privileges of `anon` and `authenticated` and grant only what is needed: RLS does not replace GRANTs. [OWASP A01:2025, CWE-732]
- Each policy is tested with `supabase test db` (pgTAP), with one case that allows and one that denies per role and per user; a migration that creates tables brings its tests, and those tests run in CI on every PR. [OWASP A06:2025, CWE-285]
- A policy that uses `auth.uid()` accounts for it returning `null` without a session. [OWASP A07:2025, CWE-862]
- The publishable key (`sb_publishable_...`, formerly `anon`) is public and may go to the client; the secret key (`sb_secret_...`, formerly `service_role`) bypasses RLS and never goes to the client, the repository or a log. [OWASP A04:2025, CWE-798, OWASP ASVS V13]
- Privileged operations (the ones that use the secret key) live only in Edge Functions or on a server, authenticate the user, validate the input and do not trust an id sent by the client. [OWASP A01:2025, CWE-639, OWASP ASVS V8]

<!-- Verified sources (Supabase): https://supabase.com/docs/guides/database/postgres/row-level-security , https://supabase.com/docs/guides/api/api-keys , https://supabase.com/docs/reference/cli/supabase-test-db , https://supabase.com/docs/guides/functions -->
<!-- endif -->
<!-- if firebase -->
## Backend as a service: Firebase

- Firestore and Storage rules deny by default (`allow read, write: if false;`) and open only what each feature needs, with `request.auth` and an owner check; never open rules outside the emulator. [OWASP A01:2025, CWE-862, OWASP ASVS V8]
- The rules are tested in the emulator with `@firebase/rules-unit-testing` (cases that allow and cases that deny) through the `test:rules` script, and those tests run in CI on every PR. [OWASP A06:2025, CWE-285]
- App Check is on for the services the app uses (Firestore, Storage, Authentication, callable functions): it checks that the caller is your app, not just a user. [OWASP A06:2025]
- The `apiKey` of the web configuration identifies the project: it is not a secret and it is not a defense either; the protection is the rules and App Check. [OWASP A02:2025, CWE-16]
- Service account credentials and the Admin SDK exist only on the server; in Google environments use Application Default Credentials instead of key files, and they never go to the client or the repository. [OWASP A04:2025, CWE-798, OWASP ASVS V13]

<!-- Verified sources (Firebase): https://firebase.google.com/docs/firestore/security/get-started , https://firebase.google.com/docs/rules/unit-tests , https://firebase.google.com/docs/app-check , https://firebase.google.com/docs/projects/api-keys , https://firebase.google.com/docs/admin/setup -->
<!-- endif -->
<!-- if documents -->
## Document databases (Firestore, MongoDB)

- NoSQL injection: never pass an object, an operator (`$where`, `$gt`, `$ne`, `$regex`, `$expr`...) or a field name taken from input to a query; validate the type of each value before building the query (an id is a string, not an object `{"$ne": null}`) and do not run server-side JavaScript (`$where`, `mapReduce`, `$function`, `$accumulator`) with user data; in MongoDB, turn it off if you do not use it (`security.javascriptEnabled: false`). [OWASP A05:2025, CWE-943, OWASP ASVS V1]
- Validate the shape of each document before writing it (allowed fields, types and sizes) on the server or in the provider's rules: a collection enforces no schema by itself. [OWASP A05:2025, CWE-20, OWASP ASVS V2]

<!-- Verified sources (NoSQL): https://cwe.mitre.org/data/definitions/943.html , https://top10.owasp.org/2025/A05_2025-Injection , https://cheatsheetseries.owasp.org/cheatsheets/Injection_Prevention_Cheat_Sheet.html , https://www.mongodb.com/docs/manual/faq/fundamentals/#how-does-mongodb-address-sql-or-query-injection -->
<!-- endif -->
<!-- if mongodb -->
## MongoDB

- Authentication is on in every environment, local included: the application connects with its own user and the minimum role on its database, never with the root user or without credentials. [OWASP A07:2025, CWE-306, OWASP ASVS V6]
- The port listens only on `127.0.0.1` in development (like the `compose.yaml` Rapid OS generates) and is never published to the internet; in production, a private network and TLS. [OWASP A02:2025, CWE-668]

<!-- Verified sources (MongoDB): https://www.mongodb.com/docs/manual/administration/security-checklist/ , https://www.mongodb.com/docs/manual/core/security-mongodb-configuration/ -->
<!-- endif -->

<!-- if desktop -->
## Installed desktop clients

- Keep provider credentials and signing keys outside builds. Use the OS vault for user tokens. For OAuth, use the system browser and PKCE.
- Limit native permissions to the window and operation that need them. Validate IPC origins, commands, arguments and selected file paths. Keep Electron sandboxed with context isolation and Node disabled in the renderer.
- Store data in the per-user application folder. Protect sensitive fields, back up before migrations and test restore with sample data. Redact logs and crash reports.
- Pin dependencies and audit every runtime. Require human-controlled signing, verify update signatures before installation and rehearse rollback including data compatibility.

<!-- endif -->
<!-- if mobile -->
## Mobile app (OWASP MASVS 2.1.0)

- Storage: tokens, credentials and personal data go only in the platform's secure storage (Keychain on iOS, Keystore on Android, `expo-secure-store` on Expo); never in preferences, unencrypted files, logs or screenshots. [MASVS-STORAGE-1, MASVS-STORAGE-2, CWE-922]
- Nothing in the binary is secret: anyone can unpack the app. Third-party keys that must stay secret live on the server; the app carries only keys that are public by design (the provider's publishable key). [MASVS-CRYPTO-2, MASVS-CODE-2, CWE-798]
- Cryptography uses the platform APIs and current algorithms; keys are generated and stored in the system keystore, never written in the code. [MASVS-CRYPTO-1, MASVS-CRYPTO-2, CWE-321]
- Authentication: the server (or the provider's rules) decides each access; the app does not trust a role or an id it stores itself. Sign-in with OAuth 2.0 and PKCE or with the provider's SDK, and biometrics only to unlock a credential kept in secure storage. [MASVS-AUTH-1, MASVS-AUTH-2, MASVS-AUTH-3, OWASP A07:2025]
- Network: all traffic goes over TLS; no ATS exceptions on iOS and no `cleartextTrafficPermitted` on Android outside local development. [MASVS-NETWORK-1, CWE-319]
- Platform: deep links (deep links, universal links, app links) validate their input like any external request and do not run privileged actions without confirmation; WebViews do not load untrusted content with JavaScript enabled nor expose native bridges to it; the app asks only for the permissions it uses. [MASVS-PLATFORM-1, MASVS-PLATFORM-2, MASVS-PLATFORM-3, CWE-939]
- Code: dependencies are pinned by lockfile and audited in CI; the app knows its minimum supported version and asks to update when the server rejects it. [MASVS-CODE-1, MASVS-CODE-2, MASVS-CODE-3, OWASP A03:2025]
- Privacy: the app collects only the data it uses; the iOS privacy manifest (`PrivacyInfo.xcprivacy`) and Google Play's data safety section declare what the app and its SDKs collect, and match what the code does. [MASVS-PRIVACY-1, MASVS-PRIVACY-3]
<!-- if corporate -->
- Resilience: the app checks its integrity with the platform (Play Integrity on Android, App Attest on iOS) and the server validates that attestation before sensitive operations; the production build carries no debug code or menus. [MASVS-RESILIENCE-1, MASVS-RESILIENCE-2, MASVS-RESILIENCE-4]
<!-- endif -->

<!-- Verified sources (MASVS): https://mas.owasp.org/MASVS/ , https://github.com/OWASP/masvs/releases , https://developer.apple.com/documentation/bundleresources/privacy-manifest-files , https://support.google.com/googleplay/android-developer/answer/10787469 , https://developer.android.com/google/play/integrity , https://developer.apple.com/documentation/devicecheck/establishing-your-app-s-integrity -->

<!-- endif -->
<!-- if api -->
## OWASP API Security Top 10:2023

- API1 Broken Object Level Authorization: authorize per object in every endpoint that receives an id; check that the authenticated user can access that specific object. [OWASP API1:2023, CWE-639]
- API2 Broken Authentication: API authentication uses a standard mechanism, limits attempts and accepts no unsigned or expired tokens. [OWASP API2:2023]
- API3 Broken Object Property Level Authorization: define explicit output schemas without sensitive fields and reject mass assignment (accept only the allowed input fields). [OWASP API3:2023, CWE-915]
- API4 Unrestricted Resource Consumption: enforce request size limits, capped pagination and rate limits on every API. [OWASP API4:2023, CWE-770]
- API5 Broken Function Level Authorization: every administrative or privileged function checks the role on the server. [OWASP API5:2023]
- API6 Unrestricted Access to Sensitive Business Flows: protect abusable business flows (purchases, sign-ups, bookings) with limits and automation detection. [OWASP API6:2023]
- API7 Server Side Request Forgery: validate and restrict with an allowlist every URL the server fetches at the user's request. [OWASP API7:2023, CWE-918]
- API8 Security Misconfiguration: apply the secure configuration to the API too (strict CORS, allowed methods, no error traces in responses). [OWASP API8:2023]
- API9 Improper Inventory Management: keep an inventory of endpoints and versions; retire what is no longer used and do not expose test environments. [OWASP API9:2023]
- API10 Unsafe Consumption of APIs: validate the signature and content of webhooks and third-party responses before using them; treat them as untrusted input. [OWASP API10:2023]
<!-- endif -->

## NIST SSDF (SP 800-218)

- PO (Prepare the Organization): this baseline is the project's security requirement; every spec cites it and every story meets it. [NIST SP 800-218 PO]
- PS (Protect Software): code and artifacts live in a repository with controlled access; no secret in the repository. [NIST SP 800-218 PS]
- PW (Produce Well-Secured Software): the spec of every story that touches authentication, payments or personal data includes a short threat model (assets, who attacks, how, and the mitigation). [NIST SP 800-218 PW]
- PW: every change passes the human review of Rapid OS's final gate and the CI scans (secrets, static analysis, dependencies) before the merge. [NIST SP 800-218 PW]
- RV (Respond to Vulnerabilities): every vulnerability is handled by its CVSS severity: critical and high are fixed before release, medium in the next cycle, and the root cause of each one is recorded. [NIST SP 800-218 RV]

## Supply chain (SLSA 1.2)

- Commit the lockfile and pin dependencies to exact versions in every project. [SLSA 1.2, OWASP A03:2025]
- Pin CI actions by full commit SHA, with the version in a comment; never by tag or branch. [SLSA 1.2, OWASP A03:2025]
<!-- if node -->
- The JavaScript package manager installs no version published less than seven days ago and no dependency that lowers the trust level; if the configuration file does not exist yet, create it with these settings during the scaffold (without them semgrep `p/owasp-top-ten` fails the security workflow): with pnpm, `pnpm-workspace.yaml` with `minimumReleaseAge: 10080` (minutes), `trustPolicy: no-downgrade` and `blockExoticSubdeps: true` (pnpm 10.26 or later); with npm, `.npmrc` with `min-release-age=7` (days; npm 11.10 or later); with Yarn, `.yarnrc.yml` with `npmMinimalAgeGate: "7d"` (Yarn 4.10 or later). [SLSA 1.2, OWASP A03:2025, CWE-829]
<!-- endif -->
<!-- if uv -->
- uv resolves no version published less than seven days ago: `exclude-newer = "7 days"` in `[tool.uv]` of `pyproject.toml` (uv 0.9.17 or later); add it during the scaffold (without it semgrep `p/owasp-top-ten` fails the security workflow as soon as the file has `[tool.uv]`). [SLSA 1.2, OWASP A03:2025, CWE-829]
<!-- endif -->
<!-- if bundler -->
- Bundler resolves no gem published less than seven days ago: each public `source` of the `Gemfile` carries `cooldown: 7` (`source "https://rubygems.org", cooldown: 7`; Bundler 4.0.13 or later). Without it semgrep `p/owasp-top-ten` fails the security workflow. [SLSA 1.2, OWASP A03:2025, CWE-829]
<!-- endif -->
<!-- if corporate -->
- Build L2: the published artifact comes from a hosted build platform and carries signed provenance (the `rapid-security-<language>.yml` workflow generates it with an attestation). [SLSA 1.2 Build L2]
- Source L2 (history and provenance): the history of `main` is continuous, immutable and retained (protected `main` branch, no force push or deletion) and the code platform issues the provenance of each revision. As a project practice, every change also comes in through a reviewed PR. This part is completed when the repository is configured. [SLSA 1.2 Source L2]
<!-- endif -->

## Findings: CWE and CVSS

- Every security finding is reported with its CWE (https://cwe.mitre.org/) and its CVSS v4.0 vector (`CVSS:4.0/...`), the resulting severity and the rule of this file that covers it. [CWE, CVSS v4.0]

<!-- if ai -->
## AI security (LLMs and agents)

Applies to every component that uses models or agents. [OWASP Top 10 for LLM Applications 2025, OWASP Top 10 for Agentic Applications 2026]

- Model output is untrusted input: validate and handle it before using it in queries, commands, HTML or calls to other systems. [LLM05:2025 Improper Output Handling]
- Defend against prompt injection: separate instructions from data, do not obey instructions that arrive inside documents, emails or pages, and limit what external text can trigger. [LLM01:2025 Prompt Injection, ASI01 Agent Goal Hijack]
- The agent's tools are on an allowlist with least privilege: only what the task needs, with their own scoped credentials. [LLM06:2025 Excessive Agency, ASI02 Tool Misuse and Exploitation, ASI03 Identity and Privilege Abuse]
- Irreversible actions (payments, deletions, messages to customers) require explicit human approval. [LLM06:2025 Excessive Agency, ASI09 Human-Agent Trust Exploitation]
- No secret in prompts or in the agent's memory; memory and retrieved context are treated as untrusted. [LLM02:2025 Sensitive Information Disclosure, LLM07:2025 System Prompt Leakage, ASI06 Memory & Context Poisoning]
- Set cost and iteration limits per request and per user, with an automatic cutoff. [LLM10:2025 Unbounded Consumption, ASI08 Cascading Failures]
- Verify the origin of the models, data and tools the agent takes in (AI supply chain) and do not run generated code without isolation. [LLM03:2025 Supply Chain, ASI04 Agentic Supply Chain Vulnerabilities, ASI05 Unexpected Code Execution (RCE)]
<!-- endif -->

<!-- Verified sources:
OWASP ASVS 5.0.0: https://github.com/OWASP/ASVS
OWASP Top 10:2025: https://top10.owasp.org/2025
OWASP API Security Top 10:2023: https://owasp.org/API-Security/editions/2023/en/0x11-t10/
OWASP Top 10 for LLM Applications 2025: https://genai.owasp.org/llm-top-10/
OWASP Top 10 for Agentic Applications for 2026: https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/
NIST SP 800-218 (SSDF 1.1): https://csrc.nist.gov/pubs/sp/800/218/final
SLSA 1.2: https://slsa.dev/spec/v1.2/
CVSS v4.0: https://www.first.org/cvss/v4-0/specification-document
CWE: https://cwe.mitre.org/
semgrep p/owasp-top-ten package_managers rules: https://semgrep.dev/p/owasp-top-ten
pnpm (minimumReleaseAge, trustPolicy, blockExoticSubdeps): https://pnpm.io/settings, https://github.com/pnpm/pnpm/releases/tag/v10.16.0, https://github.com/pnpm/pnpm/releases/tag/v10.21.0, https://github.com/pnpm/pnpm/releases/tag/v10.26.0
npm (min-release-age): https://docs.npmjs.com/cli/v11/using-npm/config#min-release-age
Yarn (npmMinimalAgeGate): https://yarnpkg.com/configuration/yarnrc#npmMinimalAgeGate
uv (exclude-newer): https://docs.astral.sh/uv/concepts/resolution/#dependency-cooldowns
Bundler (cooldown): https://blog.rubygems.org/2026/06/03/cooldown-let-new-gems-be-vetted.html
-->
