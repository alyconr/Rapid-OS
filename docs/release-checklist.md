# Rapid OS v3.18.0 Release Checklist

Run this checklist after the release-preparation PR is merged into main. Do not tag or publish until every pre-tag gate passes.

## 1. Pre-tag gates on main

- [ ] main is up to date and the working tree is clean.
- [ ] python rapid.py --version prints Rapid OS 3.18.0.
- [ ] python scripts/test.py --all passes.
- [ ] cd website && npm run build succeeds.
- [ ] python -m build creates dist/rapid_os-3.18.0-py3-none-any.whl and dist/rapid_os-3.18.0.tar.gz.
- [ ] clean wheel installation succeeds outside repository checkout: confirm rapid --version, rapid --help, and rapid deploy --target cloudflare work.
- [ ] From a clean install, check `rapid explore start --help`, `rapid deploy --target desktop` in both languages and the presence of all three desktop stacks and CI templates.
- [ ] From the installed wheel, confirm the deployment guide is English by default and Spanish with RAPID_LANG=es; confirm both language variants are included in the wheel.
- [ ] Tests workflow is green: declared Python versions (`3.10`, `3.11`, `3.12`, `3.13`) are green in CI, including wheel and sdist installation.
- [ ] stable installer resolves exact `v3.18.0` tag (`install.sh` and `install.ps1`); stable installation docs do not track `main`.
- [ ] README, installation pages, and the upgrade guide point to v3.18.0.
- [ ] SECURITY.md lists the supported line as 3.18.x.
- [ ] Verify the Pi UI jobs on Windows and Linux for Pi 1.10.0 and 1.4.0. Check installation and removal from both Python distributions.
- [ ] Verify all 12 shortcuts including `/rapid-comprehend`. Check the Pi lab and Comprehend guide in both languages.
- [ ] Review deployment-template sources and pinned actions, providers, and images before release.
- [ ] Check the [desktop examples matrix](https://github.com/alyconr/Rapid-OS/actions/workflows/desktop.yml) for successful launches across all three stacks and operating systems. Review the nine packages and SHA-256 files.

### Verification commands

Run from a clean checkout of main:

    git checkout main
    git pull --ff-only origin main
    git status --short --branch
    python rapid.py --version
    python scripts/test.py --all
    cd website
    npm run build
    cd ..
    python -m build

For the deployment-guide locale smoke check, use the built wheel from a temporary directory:

    RAPID_LANG=en rapid deploy --target cloudflare
    RAPID_LANG=es rapid deploy --target cloudflare

Confirm the first output contains ## Target and the second contains ## Destino.

Run the installed-wheel smoke checks in a temporary Git project:

    rapid init --yes --test-command "python -m unittest discover"
    rapid shortcuts install --harness claude --dry-run --json
    rapid start feature --spec-file - --json

The shortcuts output must not contain `RAPID1315` in its warnings. The final command accepts a JSON feature spec on stdin and should return exit code 0.

A complete Linux wheel check can use:

    python -m venv /tmp/rapid-wheel-check
    /tmp/rapid-wheel-check/bin/pip install dist/rapid_os-3.18.0-py3-none-any.whl
    (cd /tmp && /tmp/rapid-wheel-check/bin/rapid --version)
    (cd /tmp && /tmp/rapid-wheel-check/bin/rapid deploy --target cloudflare)
    (cd /tmp && RAPID_LANG=es /tmp/rapid-wheel-check/bin/rapid deploy --target cloudflare)

## 2. Tag v3.18.0

After the pre-tag gates pass on main:

    git checkout main
    git pull --ff-only origin main
    git tag -a v3.18.0 -m "Rapid OS v3.18.0"
    git push origin v3.18.0

## 3. Publish the GitHub release

    gh release create v3.18.0 --title "Rapid OS v3.18.0" --notes-file docs/release-v3.18.0.md

## 4. Confirm the documentation deployment

The portal is published automatically when the release is published on GitHub (not a prerelease): `.github/workflows/docs-deploy.yml` runs on `main`. A merge to `main` or a pushed tag alone does not publish the portal. Confirm the workflow finishes with build, deploy, and smoke-test green, and that the live portal shows the 3.18.0 documentation.
