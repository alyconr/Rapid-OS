---
title: Prepare a Deployment
description: Take a small HTTP service from no deployment to a verified Dockerfile and a keyless pipeline with an approval before production. Rapid OS generates and verifies the files; it never deploys.
---

# Prepare a Deployment

A service that works on your machine still needs an image, a pipeline, environments and a way back. In this lab Rapid OS recommends where to deploy a small HTTP service. The agent agrees the plan with you, generates the files and verifies them. Nothing is deployed: **Rapid OS generates and verifies deployment artifacts; it never deploys.**

## The pain this lab shows

An agent asked to "deploy this" may write a pipeline with a long-lived cloud key, an image that runs as root, or actions pinned to a moving tag. Worse, it may deploy on the spot with your credentials. Here the plan is agreed first and the files are checked against those mistakes. Deploying stays with the pipeline after the merge, or with you.

## With shortcuts

### 1. Prepare the example project

```bash
cp -r ~/.rapid-os/examples/deploy-lab/starter greeting-service && cd greeting-service
git init -b main && git add . && git commit -m "starter"
```

In Windows PowerShell, copy it with `Copy-Item -Recurse $HOME\.rapid-os\examples\deploy-lab\starter greeting-service`. If you installed Rapid OS with `pip`, the example is in [`examples/deploy-lab`](https://github.com/alyconr/Rapid-OS/tree/main/examples/deploy-lab).

This lab was added after 3.12.0. If `~/.rapid-os/examples/deploy-lab` does not exist, take it from the repository: `git clone --depth 1 https://github.com/alyconr/Rapid-OS.git rapid-os-main`, then copy `rapid-os-main/examples/deploy-lab/starter`.

### 2. Set up the project

Open your agent in the folder and enter `/rapid-init` (`$rapid-init` in Codex). Accept the Python stack, the test command (`python -m unittest discover`) and the `mvp` archetype. Commit what it wrote (`git add . && git commit -m "rapid os"`).

### 3. See the options first

```bash
rapid deploy recommend
```

**Checkpoint 1.** It reads the repository and writes nothing:

```text
Profile: mvp (archetype)
1. render · IaC native · CI/CD github-actions · environments staging, production · ...
2. railway · IaC native · CI/CD github-actions · environments staging, production · ...
3. gcp · IaC native · CI/CD github-actions · environments staging, production · ...
Ruled out vercel: does not run the backend (Python)
...
Rapid OS generates and verifies the deployment; it never deploys.
```

### 4. Agree the plan with the agent

```text
/rapid-deploy gcp with staging and production
```

The agent reads the code for what a deployment needs: the port (`PORT`, 8000 by default), the health route (`/health`) and the start command. It asks for your profile (choose **`mvp`**) and confirms the plan with you: Cloud Run on `gcp`, IaC `native`, CI/CD `github-actions`, environments `staging` and `production`. Then it starts the run.

An `mvp` deployment is high risk, so the run works in an isolated worktree next to your checkout (`../greeting-service-<run-id>`). Your checkout does not change until you merge.

### 5. Generate and verify

The agent runs `rapid deploy scaffold`. It writes a `Dockerfile` and `.github/workflows/rapid-deploy.yml` into the run's worktree, with markers such as `<<PORT>>` or `<<HEALTH_PATH>>` for the agent to fill.

**Checkpoint 2.** Run `rapid deploy verify` in your terminal while the markers are still there, and it fails:

```text
  FAIL    no <<…>> placeholders — .github/workflows/rapid-deploy.yml line 29: <<APP_NAME>>; ... Dockerfile line 11: <<PORT>>; ...
  PASS    Dockerfile: USER and HEALTHCHECK
  PASS    actions pinned by SHA
  PASS    manual production approval
  PASS    CI without long-lived keys
RAPID1446 The deployment verification failed: fix the FAIL items and run it again.
```

The agent fills the markers from the code, writes `docs/DEPLOYMENT.md` and verifies again. **Checkpoint 3.** Every check passes. A check whose tool is missing on your machine (`docker build`, `actionlint`) is `SKIPPED` with `RAPID1448`, and the agent names it for you.

### 6. Review the hand-over

The agent stops for two approvals: `gate.review` and `gate.final-verification`. In your terminal:

```bash
rapid next
```

**Checkpoint 4.**

```text
Deployment plan:
  Profile: mvp · Platform: gcp · IaC: native · CI/CD: github-actions
  Environments: staging, production
  Rollback: Route traffic to the previous Cloud Run revision
  From the code: The server listens on PORT (8000 by default) (app.py:34)
The pipeline (github-actions, .github/workflows/rapid-deploy.yml) deploys after the merge, with a manual approval for production.
Rapid OS does not run terraform apply or the deployment: the pipeline or the person runs them.
```

### 7. Approve and merge

```bash
rapid approve gate.final-verification
rapid approve gate.review
rapid finish --merge
```

Answer `y` each time. `rapid finish --merge` lists the files that go into the commit, commits them on the run's `rapid/<run-id>` branch and merges it into your checkout after your `y`. It keeps the worktree and prints the two commands that remove it.

**Result:** the run ends with a `pass` verdict. Your repository has a verified `Dockerfile`, a keyless pipeline with an approval before production, and `docs/DEPLOYMENT.md`. Nothing was deployed: the pipeline deploys once you push to a repository with the GitHub environments configured.

No shortcuts yet? Install them once with `rapid shortcuts install --global --harness claude`, or run `rapid init --shortcuts` inside the folder. Replace `claude` with your agent. See the [shortcuts guide](../guides/shortcuts.md).

## Lab details

### Starting state

```text
greeting-service/
├── app.py
├── requirements.txt
└── tests/
    ├── __init__.py
    └── test_app.py
```

`app.py` uses only the standard library (`http.server`). It answers `GET /hello?name=` and `GET /health`, and reads `PORT` from the environment. `requirements.txt` lists no dependencies; the generated `Dockerfile` installs from it.

### Requirements

1. `rapid deploy verify` passes without `FAIL`.
2. Production requires a manual approval in the pipeline.
3. The pipeline reaches the cloud without a long-lived key.
4. `docs/DEPLOYMENT.md` describes the deployment, the secrets and the rollback.

### Checkpoints

| Step | What you do | What Rapid OS shows |
| :--- | :--- | :--- |
| 3 | `rapid deploy recommend` | options for the `mvp` profile, and the platforms ruled out with their reason |
| 5 | `rapid deploy verify` with markers left | `FAIL` on the placeholders, `RAPID1446` |
| 5 | The agent fills the markers | every check `PASS`; a missing tool is `SKIPPED` (`RAPID1448`) |
| 6 | `rapid next` | the plan, who deploys, and that Rapid OS does not |
| 7 | You approve and merge | `pass` verdict |

### Other plans

The same run works for other profiles and platforms: a `prototype` on a free tier, or a `corporate` plan with Terraform. The [deploy mode guide](../guides/modes/deploy.md) describes each profile, what `scaffold` writes and what `verify` checks.

## Advanced mode

You do not need this for the lab. The same cycle with commands (`rapid deploy recommend --json`, `rapid start deploy --spec-file spec.json --worktree`, `rapid deploy scaffold`, `rapid check --gate gate.deploy-verification -- rapid deploy verify`) is in the [deploy mode guide](../guides/modes/deploy.md#advanced-mode). The governed loop typed by hand is in the [manual walkthrough](first-governed-project.md).
