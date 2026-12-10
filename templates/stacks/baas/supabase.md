# ⚡ TECH STACK: SUPABASE (BaaS)
- **Backend as a service:** Supabase (managed Postgres, Auth, Storage, Realtime and Edge Functions).
- **Data:** relational Postgres; the schema lives in `supabase/migrations/` and changes only through migrations (`supabase migration new`).
- **Data security:** RLS enabled on every table of an exposed schema, with policies tested in `supabase/tests/` (`supabase test db`, pgTAP).
- **Keys:** the publishable key (`sb_publishable_...`) is public; the secret key (`sb_secret_...`) and `service_role` never go to the client.
- **Server functions:** Edge Functions in `supabase/functions/<module>/` (TypeScript on Deno, `supabase functions serve` locally); shared code in `supabase/functions/_shared/`.
- **Local development:** Supabase CLI (`supabase init`, `supabase start` with Docker or another container runtime, `supabase db reset`); the person runs it.
- **Types:** `supabase gen types --lang typescript --local` generates the types from the local schema.
- **Testing:** the project's test command is the frontend's (`gate.tests` passes without Docker). The policies and the schema are tested with `supabase test db` in the CI job and, locally, the person runs it after `supabase start`.
- **Supply chain:** the project's package manager installs no version published less than seven days ago: with pnpm, the `pnpm-workspace.yaml` settings of the frontend template; with npm, `.npmrc` with `min-release-age=7` (days; npm 11.10 or later); with Yarn, `.yarnrc.yml` with `npmMinimalAgeGate: "7d"` (Yarn 4.10 or later). Without them semgrep `p/owasp-top-ten` fails the security workflow. Sources: https://docs.npmjs.com/cli/v11/using-npm/config#min-release-age, https://yarnpkg.com/configuration/yarnrc#npmMinimalAgeGate.
- **Version Control:** Git.
<!-- Sources (official documentation, verified when this template was written):
  https://supabase.com/docs/guides/local-development/cli/getting-started
  https://supabase.com/docs/reference/cli/supabase-start
  https://supabase.com/docs/reference/cli/supabase-test-db
  https://supabase.com/docs/guides/database/postgres/row-level-security
  https://supabase.com/docs/guides/api/api-keys
  https://supabase.com/docs/guides/functions/quickstart
  https://supabase.com/docs/guides/functions/development-tips -->
