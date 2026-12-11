---
title: Deploy Mode
description: Prepare a clean deployment with a governed run. Rapid OS analyzes the repository, agrees on the profile, platform, IaC and CI/CD with you, then generates and verifies the artifacts. It never deploys.
---

# Deploy Mode

**Deploy** mode prepares the deployment of your project inside a governed run. It analyzes the repository, recommends where and how to deploy it for your profile (prototype, MVP or corporate), and generates the artifacts: Terraform, the CI/CD pipeline, the Dockerfile or `wrangler.toml`. It then verifies them. **Rapid OS generates and verifies deployment artifacts; it never deploys.** It never runs `terraform apply`, `terraform plan`, `gcloud run deploy` or `wrangler deploy`. The pipeline deploys after the merge, or you do.

---

## With the `/rapid-deploy` shortcut

```text
/rapid-deploy
/rapid-deploy gcp with staging and production
```

(In Codex: `$rapid-deploy …`.) The shortcut drives the whole run; installation and per-harness invocation are in the [shortcuts guide](../shortcuts.md).

What its playbook does (`templates/modes/deploy.json` and the Conductor's rules):

1. **Analyze the repository.** The agent runs `rapid deploy recommend --json` and `rapid scan --json`, and reads `docs/DEPLOYMENT.md` if it exists. Then it reads the code to answer the questions that decide a deployment: the server's entry point and port, the environment variables it reads, the health route, background jobs or cron, external SDKs, migrations, writes to the local disk, websockets. If the project is indexed with [CodeGraph](../extras.md) (`codegraph.indexed` in the output of `recommend`), the agent asks those questions to `codegraph_explore`. If the CodeGraph CLI is installed but the project is not indexed, it offers you `codegraph init` once. Otherwise it reads the files. Each finding goes into the plan as a `code_facts` entry with its `file:line`.
2. **Ask for your profile first**, and explain what each one implies:

   | Profile | Platforms it recommends | IaC | CI/CD | Environments |
   | :--- | :--- | :--- | :--- | :--- |
   | `prototype` | Platforms that build from git: Vercel, Netlify, Cloudflare, Render, Railway, Firebase Hosting, Cloud Run from source | The platform's own file (`native`) or none. **Never Terraform** | The platform's git integration, or a minimal workflow | One |
   | `mvp` | A PaaS or managed containers (Cloud Run, ECS, Container Apps, Render, Railway) | `native`; Terraform optional | GitHub Actions, GitLab CI or Jenkins | `staging` + `production` |
   | `corporate` | AWS, Azure or GCP | **Terraform required** | Required, with OIDC/WIF and manual approval for `production` | `staging` + `production` |

   The default profile comes from the setup archetype (`corporate` → `corporate`, otherwise `mvp`); `prototype` exists only in the deploy plan.
3. **Present 2-3 options** from `recommend`, each with its reasons, effort, lock-in and what the repository already has. Existing configuration is reused, not duplicated: a `vercel.json`, `wrangler.toml`, `Jenkinsfile` or `*.tf` comes first. A need of the code (`--needs long-running,websockets,local-files,native-modules`) excludes the platforms that cannot meet it, and says why.
4. **For a prototype, free tiers.** `recommend` says whether each option covers every service of the project (hosting, database, cache…) entirely on free tiers (`free_tier.coverage`: `full`, `partial` or `none`), with its limits, its caveats (sleeps after inactivity, expiry, card required) and the official page and date it was checked. Free tiers change: confirm the limits at the source. A prototype never gets a paid service without the agent asking you.
5. **Write the spec** with its `deploy_plan` (below) and start the run. Then `rapid deploy scaffold` writes the files into the run's workspace; the agent fills each `<<PLACEHOLDER>>` and updates `docs/DEPLOYMENT.md`; and `rapid check --gate gate.deploy-verification -- rapid deploy verify` must pass.
6. **Hand over.** At `await_human_approval`, `rapid next` carries `action.deploy`: the plan, the commands you run with your credentials (`terraform -chdir=infra/terraform plan -var-file=<env>.tfvars`), who deploys after the merge, and a reminder that Rapid OS does not. The agent lists every check that `verify` skipped because a tool was missing.

The rest of this guide describes the same cycle with commands (**Advanced mode**), useful for CI, debugging and auditing.

---

## The deploy plan

A deploy spec carries `deploy_plan`; `rapid start deploy` refuses a spec without a valid one (`RAPID1445`).

```json
{
  "profile": "mvp",
  "platform": "gcp",
  "iac": "terraform",
  "ci": "github-actions",
  "environments": ["staging", "production"],
  "secrets_strategy": "Secret Manager per environment; CI without keys through Workload Identity Federation",
  "rollback": "Route traffic to the previous Cloud Run revision",
  "smoke_check": "GET /health returns 200 after each deployment",
  "registry": "Artifact Registry",
  "cost": "paid",
  "code_facts": [{"fact": "The server listens on PORT (8000 by default)", "source": "src/app/main.py:12"}]
}
```

- `profile`: `prototype`, `mvp` or `corporate`. `platform`: a guide in `templates/deploy/` (`aws`, `azure`, `gcp`, `cloudflare`, `vercel`, `netlify`, `firebase-hosting`, `render`, `railway`, `dokploy`).
- `iac`: `terraform` (only `aws`, `azure` and `gcp`), `native` or `none`. `ci`: `github-actions`, `gitlab-ci`, `jenkins` or `none`.
- The profile rules: a `prototype` with Terraform is refused; a `corporate` plan on `aws`, `azure` or `gcp` needs Terraform and a CI. With Jenkins it also needs `ci_auth: oidc`, or `ci_auth: store` with a `ci_auth_reason`.
- `environments` (at least one, no repeats), `secrets_strategy`, `rollback` and `smoke_check` are required. `artifacts` lists extra files that `verify` checks (relative paths, never under `.rapid-os/`). `cost` (`free-tier`, `paid`, `unknown`) and `code_facts` are optional.
- `ci_auth` (`oidc` or `store`) only applies to `jenkins` on `aws`, `azure` or `gcp`: how the Jenkinsfile reaches the cloud. Without it Jenkins uses the credential store, as before 3.4. `ci_auth_reason` only goes with `store`. GitHub Actions and GitLab CI/CD are always keyless and take no `ci_auth`.

## Store releases

A mobile app gets its own plan, apart from the hosting one: a project with a backend and an app runs `/rapid-deploy` twice. `rapid deploy recommend` adds `mobile_options` when the setup has a mobile stack, and `store_accounts`: the Apple Developer Program (99 USD a year) and the Google Play developer account (25 USD once), each with its source and the date it was checked.

```json
{
  "profile": "mvp",
  "platform": "eas",
  "iac": "native",
  "ci": "github-actions",
  "stores": ["app-store", "google-play"],
  "environments": ["internal", "production"],
  "secrets_strategy": "EXPO_TOKEN and the EAS credentials in the CI secret store",
  "rollback": "Halt the staged rollout on Google Play; pause the phased release on the App Store",
  "smoke_check": "The internal build installs and opens on a device"
}
```

- `platform`: `eas` (Expo only; it builds iOS on Expo's servers, without a Mac) or `fastlane` (every mobile stack; the iOS build needs a macOS runner). A native Android app reaches only `google-play`, a native iOS app only `app-store`.
- `stores` is required, and only a store platform takes it. `iac` is `native`: the configuration is `eas.json` or the Fastfile.
- `environments` are tracks: `internal` (Play internal testing, TestFlight internal testers), `beta` (Play open testing, or the name of a closed testing track; TestFlight external testers) and `production`. A `prototype` stops before `production`; `mvp` and `corporate` need `internal` or `beta` before `production`, and `corporate` needs a CI.
- The store pipeline lives beside the hosting one: `.github/workflows/rapid-release-mobile.yml`, `.gitlab/ci/rapid-mobile.yml` or `Jenkinsfile.mobile`.
- At the hand-over the person gets the commands they run themselves: `eas credentials` and `eas build --profile preview`, or `bundle exec fastlane <ios|android> beta`. Rapid OS never runs `eas build`, `eas submit`, `eas credentials` or a fastlane lane.

The guides `rapid deploy --target eas` and `rapid deploy --target fastlane` cover the tracks, the signing secrets, and the rollback: halting a staged rollout on Google Play, or pausing a phased release on the App Store (it lasts 7 days and can be paused for up to 30 days in total).

## Policy and gate

- `mvp` and `corporate`: risk `high`, class `architectural`. The run needs an isolated worktree (`rapid start deploy --spec-file - --worktree`), the baseline, the tests, the review and the final verification.
- `prototype`: risk `medium`, class `bounded`. It stays quick, with no isolated workspace or review.
- `corporate` adds `gate.security-review`.
- Every deploy run has `gate.deploy-verification`, which cannot be waived. It passes only with a `rapid check` whose command is `rapid deploy verify` and exits 0; any other command that exits 0 does not count.

## What `rapid deploy scaffold` writes

It reads the active run's plan and writes into its workspace. It never overwrites: if a file exists, the new version is written beside it as `<file>.new`, which the agent merges and deletes (`verify` fails while one remains). A `Dockerfile` or `wrangler.*` the project already has is reused as it is. Without an active deploy run with a plan it is `RAPID1447`.

| Plan | Files |
| :--- | :--- |
| `iac: terraform` (aws, azure, gcp) | `infra/terraform/{versions,variables,main,outputs}.tf` and one `<environment>.tfvars` per environment. The state backend is commented out: configure it before the first `terraform init`. Each `.tfvars` asks only for the keyless identity of the plan's CI: `github_repository` for GitHub Actions, `gitlab_project_path`, `gitlab_url` and `gitlab_ref` for GitLab CI/CD, or `jenkins_issuer_url` and `jenkins_subject` for Jenkins with `ci_auth: oidc`. |
| `ci: github-actions` | `.github/workflows/rapid-deploy.yml`: one job per environment, keyless (OIDC/WIF), actions pinned by SHA, `production` behind the environment's required reviewers. |
| `ci: gitlab-ci` | `.gitlab-ci.yml`: keyless on aws, azure and gcp (each job asks GitLab for an OIDC token with `id_tokens`), `production` with `when: manual` on a protected environment. See [Keyless GitLab CI/CD](#keyless-gitlab-cicd). |
| `ci: jenkins` | `Jenkinsfile`: an `input` step before `production`. On aws, azure and gcp, `ci_auth: oidc` binds an OpenID Connect token per build (`oidc-<environment>` credentials) and `ci_auth: store` (the default) reads long-lived keys from the Jenkins credential store; `scaffold` notes what each one leaves to you. |
| A container platform (aws, azure; gcp, render, railway, dokploy above `prototype`) | `Dockerfile` for Python, TypeScript/JavaScript, Go or Java/Kotlin: multi-stage, non-root `USER`, `HEALTHCHECK`. |
| `platform: cloudflare`, `iac: native` | `wrangler.toml` with `[env.staging]` and the D1, KV, R2, Hyperdrive and Queues bindings commented out. |
| `platform: eas` | `eas.json` in the app's folder (`mobile/` beside other code): the build profiles `development`, `preview` (internal distribution) and `production` (version numbers kept by EAS), and one submit profile per track, with `android` for Google Play (its `track`; `production` starts a staged rollout at 10 %) and `ios` for the App Store (`ascAppId`). |
| `platform: eas` with a CI | `.github/workflows/rapid-release-mobile.yml`, `.gitlab/ci/rapid-mobile.yml` (include it from `.gitlab-ci.yml`) or `Jenkinsfile.mobile`: EAS Build on the main branch, then one `eas submit` job per track, each behind an approval (a GitHub environment with required reviewers, `when: manual`, `input`). |
| `platform: fastlane` (Flutter, Android, iOS) | `fastlane/Fastfile`, `fastlane/Appfile` and `Gemfile` in the app's folder: per platform, a `beta` lane (`track:internal` or `track:beta`; TestFlight for iOS) and a `release` lane (Google Play `production` with a staged rollout at 10 %; the App Store with phased release, without submitting for review). The build is the stack's own (`flutter build`, `gradle bundle`, `build_app` with `match`), and the keys come from environment variables. An Expo app gets a note instead: release it with `eas`, or run `npx expo prebuild` and write the Fastfile from the guide. |
| `platform: fastlane` with a CI | The same pipeline file: one job per platform and track, each behind an approval, iOS on macOS (`macos-latest`; a placeholder for the GitLab runner tag or the Jenkins agent label). The Android job decodes the upload keystore from a base64 secret. |

After configuring the backend, run `terraform init` from `infra/terraform` through the official Terraform Registry and commit the generated `.terraform.lock.hcl`. The generated provider constraints are exact. While HashiCorp's [HCSEC-2026-64 investigation](https://discuss.hashicorp.com/t/hcsec-2026-64-security-update-regarding-hashicorp-ci-systems-updated-december-9-2026/78844) remains open, do not run `terraform init -upgrade`; review the advisory before changing provider pins.

Pipelines are generated for `aws`, `azure`, `gcp`, `cloudflare`, `eas` and `fastlane`. On the other platforms their own git integration deploys, and `scaffold` says so.

### Keyless GitLab CI/CD

On `aws`, `azure` and `gcp` the GitLab pipeline stores no cloud key. Each job asks GitLab for an ID token (`id_tokens`) and exchanges it for short-lived credentials of the deploy identity that the Terraform module creates when `gitlab_project_path` is set:

| Cloud | The job | What Terraform creates and trusts |
| :--- | :--- | :--- |
| `aws` | `aud: sts.amazonaws.com`; the AWS CLI assumes `AWS_ROLE_ARN` with the token file (`AWS_WEB_IDENTITY_TOKEN_FILE`) | An IAM OIDC provider for `gitlab_url` (`create_gitlab_oidc_provider = false` in the second environment of the same account) and the deployer role, for the `sub` `project_path:<gitlab_project_path>:ref_type:branch:ref:<gitlab_ref>` |
| `azure` | `aud: api://AzureADTokenExchange`; `az login --service-principal ... --federated-token` | A federated credential on the deploy identity, with issuer `gitlab_url` and the same `sub` |
| `gcp` | `aud: $CI_SERVER_URL`; `gcloud iam workload-identity-pools create-cred-config` and `gcloud auth login --cred-file` | A `gitlab` provider in the pool (issuer `gitlab_url/`, audience `gitlab_url`) that accepts only that project, `gitlab_ref` as a protected branch, and the module's environment |

Fill the pipeline's CI/CD variables from `terraform output` of each environment, scoped to that environment, and protect `gitlab_ref` and the `production` environment. GitLab's default `sub` does not carry the environment, so on `aws` and `azure` the staging and production identities trust the same project and branch: they are kept apart by the environment-scoped variables (`AWS_ROLE_ARN`, `AZURE_CLIENT_ID`) and the protected `production` environment. On `gcp` the provider also checks the token's `environment` claim.

The GCP job builds the image with Docker-in-Docker, as the GitHub workflow does, so the deploy service account needs no Cloud Build role. 
Jenkins is keyless with `ci_auth: oidc`. It needs the [OpenID Connect Provider](https://plugins.jenkins.io/oidc-provider/) plugin, and its issuer (`https://<jenkins>/oidc` by default) must be reachable by the cloud over HTTPS, or publish its keys at an alternate issuer. The modules then trust `jenkins_subject`, the exact `sub` of the deploying job (by default its URL), for the issuer `jenkins_issuer_url`. Each `oidc-<environment>` credential is an *OpenID Connect id token as file* with the audience the Jenkinsfile header names: `sts.amazonaws.com`, `api://AzureADTokenExchange`, or the `jenkins_token_audience` output on GCP. One job deploys both environments, so both identities trust the same `sub`: the `input` step and the per-environment credentials keep them apart. With `ci_auth: store` the Jenkinsfile keeps reading long-lived keys from the Jenkins credential store, and a `corporate` plan has to say why in `ci_auth_reason`.

## What `rapid deploy verify` checks

It prints `PASS`, `FAIL` or `SKIPPED` per check and exits 1 when one fails (`RAPID1446`):

- every file of the plan exists, and no `.new` is pending;
- no `<<PLACEHOLDER>>` is left outside comments, and no secret literal (cloud keys, private keys, tokens);
- the Dockerfile runs as a non-root `USER` and has a `HEALTHCHECK`;
- every `uses:` of the workflow is pinned to a 40-character SHA with its version in a comment;
- `production` has a manual approval in the chosen CI;
- a keyless pipeline for `aws`, `azure` or `gcp` (GitHub Actions, GitLab CI/CD, or Jenkins with `ci_auth: oidc`) names no long-lived cloud key: `AWS_SECRET_ACCESS_KEY`, `AZURE_CLIENT_SECRET` or an `az login` with a password, `activate-service-account`, `--key-file` or `credentials_json` (comments do not count);
- `wrangler.toml` parses as TOML.
- For a store plan: `eas.json` has the `preview` and `production` builds and a submit profile per track for each store; every job that uploads to a store (`eas submit`, `deliver`, `supply`, `pilot`, `upload_to_*`, a fastlane `beta` or `release` lane) waits for an approval; git tracks no signing material (`*.jks`, `*.keystore`, `*.p8`, `*.p12`, `*.mobileprovision`, `key.properties`; read with `git ls-files`); and a `.gitignore` of the project or the app lists those patterns. With `npx` and Expo installed in the app it also runs `npx expo config --json`. It never runs `eas build`, `eas submit` or `eas credentials`.
- For fastlane: the Fastfile has `beta` and `release` lanes for each store, reads the App Store Connect key with `app_store_connect_api_key` and no Play key from a file; every iOS job runs on macOS; and no Gradle build file of the app writes a signing password. With `bundle`, the Fastfile and `Gemfile.lock` it runs `bundle exec fastlane lanes`, which only lists the lanes; it never runs one.

With the tools on `PATH` it also runs `terraform fmt -check`, `terraform init -backend=false` and `terraform validate`, `docker build` (when the daemon answers and runs Linux containers: a Docker Desktop in Windows-container mode cannot build the Linux images of the templates, so the build is `SKIPPED`), `actionlint`, and `npx wrangler deploy --dry-run` (when the project depends on `wrangler`). A missing tool is `SKIPPED` with the warning `RAPID1448`. The gate passes with skipped checks, so the agent names each one at the hand-over. `verify` never runs `terraform plan` or `apply`: it prints the plan command for you.

## Advanced mode

```bash
rapid deploy recommend --profile prototype --json      # read-only: options, free tiers, CodeGraph state
rapid start deploy --json                              # the spec template (action.spec_template)
rapid start deploy --spec-file spec.json --worktree    # the run, with its isolated worktree
rapid deploy scaffold                                  # the files, in the run's workspace
rapid check --gate gate.deploy-verification -- rapid deploy verify
rapid next                                             # the hand-over with the plan
```

`rapid deploy <platform>` still prints the platform's guide and writes nothing; see [Deployment](../deployment.md).
