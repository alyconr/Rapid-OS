---
title: Documentation Maintenance and Operations
description: Ongoing maintenance guidelines for the accuracy, security, and health of the Rapid OS documentation site.
---

# Documentation Maintenance and Operations

This document sets operating guidelines to keep the **Rapid OS** documentation site technically healthy, secure, accurate, and current.

## 1. Maintenance schedule

### Monthly: link and dependency audit

1. **Update Node.js dependencies:** Check vulnerabilities with `npm audit` and update minor/patch versions while respecting pinned Docusaurus versions:
   ```bash
   cd website
   npm audit
   npm update
   ```
2. **Check for broken links:** Docusaurus configuration (`onBrokenLinks: 'throw'`) blocks internal broken links during every build. Periodically audit external links to repositories and coding harness tools.

### Quarterly: SEO and metadata audit

1. Verify that Open Graph and Twitter Card tags render correctly in preview tools (for example, opengraph.xyz).
2. Inspect `sitemap.xml` to ensure new site pages are indexed.
3. Check screen-reader compatibility and WCAG 2.1 AA accessibility with Lighthouse audits.

## 2. Documentation and releases

The portal follows the product. Check the [v3.18.0 release notes](../release-v3.18.0.md) for the released CLI. The `main` branch may also contain changes listed under `[Unreleased]` in the repository changelog.

- Open a pull request against `main`. The documentation workflow validates changes to `docs/` and `website/` on pull requests and pushes to `main`.
- A published, non-prerelease GitHub release triggers the Pages deployment from `main`. Maintainers can also dispatch the workflow on `main` to publish between releases. A merge alone leaves the deployed site unchanged. See [Documentation deployment](documentation-deployment.md).
- The portal serves one documentation set in English and Spanish. Use release notes and tagged source for historical behavior. If versioned snapshots are introduced later, create them from verified releases and preserve the original historical record.

## 3. Contribution and review policy

- Update English content in `docs/` and the matching Spanish files in `website/i18n/es/docusaurus-plugin-content-docs/current/`. Do not duplicate or edit content in `website/build/` or create parallel folders in `website/docs/`.
- **Required automated verification:** Any PR affecting documentation must pass without warnings or errors:
  - `npm ci`
  - `npm run typecheck`
  - `npm run build`
  - Python documentation tests (`tests/test_documentation_labs.py`, `tests/test_documentation_deployment.py`).

## 4. The `site/` directory was removed

The repository used to contain a `site/` directory with the default Docusaurus template (`README.md`, `blog/`, `debug_rapid_config.py`, `docusaurus.config.ts`, and others). No workflow, test, packaging config, or document used it: the site is built and published **only** from `website/` (`docs.path = '../docs'`). It was removed to avoid having two Docusaurus projects. If you need the template, consult Git history; do not recreate `site/`. Documentation belongs in `docs/`, and navigation belongs in `website/sidebars.ts`.
