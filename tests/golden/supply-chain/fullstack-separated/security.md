# SECURITY: MANDATORY BASELINE

These rules are mandatory for all new code and every change. Each rule cites, in square brackets, the standard behind it. Speed never lowers this baseline.

## Verification level

- This project verifies OWASP ASVS 5.0.0 level L1. Review every change against the requirements of that level. [OWASP ASVS 5.0.0, https://github.com/OWASP/ASVS]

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

## NIST SSDF (SP 800-218)

- PO (Prepare the Organization): this baseline is the project's security requirement; every spec cites it and every story meets it. [NIST SP 800-218 PO]
- PS (Protect Software): code and artifacts live in a repository with controlled access; no secret in the repository. [NIST SP 800-218 PS]
- PW (Produce Well-Secured Software): the spec of every story that touches authentication, payments or personal data includes a short threat model (assets, who attacks, how, and the mitigation). [NIST SP 800-218 PW]
- PW: every change passes the human review of Rapid OS's final gate and the CI scans (secrets, static analysis, dependencies) before the merge. [NIST SP 800-218 PW]
- RV (Respond to Vulnerabilities): every vulnerability is handled by its CVSS severity: critical and high are fixed before release, medium in the next cycle, and the root cause of each one is recorded. [NIST SP 800-218 RV]

## Supply chain (SLSA 1.2)

- Commit the lockfile and pin dependencies to exact versions in every project. [SLSA 1.2, OWASP A03:2025]
- Pin CI actions by full commit SHA, with the version in a comment; never by tag or branch. [SLSA 1.2, OWASP A03:2025]
- The JavaScript package manager installs no version published less than seven days ago and no dependency that lowers the trust level; if the configuration file does not exist yet, create it with these settings during the scaffold (without them semgrep `p/owasp-top-ten` fails the security workflow): with pnpm, `pnpm-workspace.yaml` with `minimumReleaseAge: 10080` (minutes), `trustPolicy: no-downgrade` and `blockExoticSubdeps: true` (pnpm 10.26 or later); with npm, `.npmrc` with `min-release-age=7` (days; npm 11.10 or later); with Yarn, `.yarnrc.yml` with `npmMinimalAgeGate: "7d"` (Yarn 4.10 or later). [SLSA 1.2, OWASP A03:2025, CWE-829]
- uv resolves no version published less than seven days ago: `exclude-newer = "7 days"` in `[tool.uv]` of `pyproject.toml` (uv 0.9.17 or later); add it during the scaffold (without it semgrep `p/owasp-top-ten` fails the security workflow as soon as the file has `[tool.uv]`). [SLSA 1.2, OWASP A03:2025, CWE-829]

## Findings: CWE and CVSS

- Every security finding is reported with its CWE (https://cwe.mitre.org/) and its CVSS v4.0 vector (`CVSS:4.0/...`), the resulting severity and the rule of this file that covers it. [CWE, CVSS v4.0]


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
