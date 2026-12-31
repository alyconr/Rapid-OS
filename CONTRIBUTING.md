# Contributing to Rapid OS

Thanks for helping. This page covers what you need to get a pull request merged. By taking part you accept the [Code of Conduct](CODE_OF_CONDUCT.md). To report a vulnerability, follow [SECURITY.md](SECURITY.md) instead of opening an issue.

For questions, use cases, or early design ideas, start a thread in [GitHub Discussions](https://github.com/alyconr/Rapid-OS/discussions). See [ROADMAP.md](ROADMAP.md) for current priorities and non-goals, [GOVERNANCE.md](GOVERNANCE.md) for how decisions are made, and [MAINTAINERS.md](MAINTAINERS.md) if you are interested in helping maintain Rapid OS.

## Your first contribution

1. Pick an open [good first issue](https://github.com/alyconr/Rapid-OS/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22good%20first%20issue%22). Check the assignee, comments and linked PRs. If nobody is working on it, comment with your plan and the check you will run. Coordinate with anyone already working on it.
2. Read the acceptance criteria. For docs, include the matching EN/ES edits and a preview. For a standalone example, use synthetic data and include a reproduction command. For architectural changes, check the [RFC process](rfcs/README.md) before writing code.
3. Fork the repository, clone your fork and create a branch from current upstream `main`. Keep the diff focused on one deliverable.
4. Run the [checks](#tests), update [Unreleased](CHANGELOG.md) and open a PR from your fork to `alyconr/Rapid-OS:main`. Link the issue, show the results and mention skipped checks or limitations.

If there are no open starter tasks, try the [booking pilot](benchmarks/booking-idempotency/README.md) or discuss a [draft proposal](.github/distribution/README.md) before starting work. A draft is an invitation for feedback, without a release commitment.

## Development environment

Use Python 3.10 or newer and Git. Replace `YOUR-USERNAME` with your GitHub login. If you have write access, you can also branch from an up-to-date clone of the upstream repository.

```bash
git clone https://github.com/YOUR-USERNAME/Rapid-OS.git
cd Rapid-OS
git remote add upstream https://github.com/alyconr/Rapid-OS.git
git fetch upstream
git switch -c docs/first-contribution upstream/main
python -m venv .venv
source .venv/bin/activate        # PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -e .
rapid --version
```

Rapid OS has no runtime dependencies (`dependencies = []` in `pyproject.toml`): the product code uses the standard library only. Keep it that way.

For broader local coverage, check the tools used by [CI](.github/workflows/tests.yml).

| Checks | Development tools |
| --- | --- |
| End-to-end stack examples | Go and Node.js on your PATH |
| Python design interactions | `python -m pip install pytest==9.0.3` in the development environment |
| Native design checks | JDK 17+ with `java` and `javac`, Node.js and TypeScript. Run `npm ci` in `website/` or set `RAPID_TYPESCRIPT` to the trusted `typescript/lib/typescript.js` file. CI uses TypeScript 5.6.3. |
| Documentation site | Node.js 20 or newer and npm |

## Tests

Use `python scripts/test.py` for fast feedback. **Run the full suite locally before opening a pull request.** Choose one of these commands.

```bash
python -m unittest discover      # the whole suite, serially
python scripts/test.py --all     # the same suite, in parallel
```

The parallel runner summarizes modules. Use `python -m unittest discover -v` to see individual skips and their reasons, or `python -m unittest -v tests.test_hooks` to inspect one module. Some tests depend on the operating system, installed tools or a live documentation URL.

Since [#107](https://github.com/alyconr/Rapid-OS/pull/107), a non-draft PR runs the fast Python suite on Python 3.12. Separate jobs check the Pi UI and relevant documentation or platform changes. The full Python 3.10 to 3.13 matrix runs after a merge to `main`, on `v*` tags, or by hand with `gh workflow run tests.yml --ref <branch>`.

Write tests along with the change. If a test module starts driving the CLI end to end, add it to `SLOW_MODULES` in `scripts/test.py`.

The suite gives the same result whether you run it in your own terminal or from an agent such as Claude Code or Codex. Rapid OS reads the harness of a run from its parent processes, so `tests/__init__.py` sets `RAPID_HARNESS_FROM_ANCESTRY=0`, which turns off only that detection for the CLI subprocesses the tests start. The `RAPID1310` barrier of `rapid approve` and the other decisions a person takes in their own terminal ignores this variable and always reads the process tree. Tests that check the process tree pass it in (the `ancestry` parameter of `detect_harness` and `execute_approve`).

### Goldens

The generated shortcuts are compared with `tests/golden/shortcuts/`. After an intentional change to `templates/shortcuts/`, regenerate them and review the diff:

```bash
RAPID_UPDATE_GOLDEN=1 python -m unittest tests.test_shortcuts
```

In PowerShell: `$env:RAPID_UPDATE_GOLDEN = "1"; python -m unittest tests.test_shortcuts`.

## Documentation

- A change in behavior carries its documentation in the same pull request.
- The English documentation lives in `docs/`, and its Spanish translation in `website/i18n/es/docusaurus-plugin-content-docs/current/`, at the same relative path. Update both, and write the Spanish with its accents (tildes).
- Document only what you can verify in the code, the parser or the tests. See [Maintaining the Documentation](docs/contributing/documentation.md).
- New commands and flags go in `docs/cli.md`, new `RAPIDxxxx` codes in `docs/troubleshooting/diagnostics.md`, and new pages in `website/sidebars.ts`.
- For site changes, run `npm ci`, `npm run typecheck` and `npm run build` from `website/`. A broken link fails the build. In PowerShell, use `npm.cmd` if script execution is restricted.

## Changelog

Add your change to the `[Unreleased]` section of `CHANGELOG.md`. Version numbers and released sections change only in the version pull request.

## Rapid OS invariants

These are the promises the product makes. A change that weakens one of them will not be merged, however useful it is. The full list is in [Product Limits and Boundaries](docs/concepts/product-boundaries.md).

- **It never records evidence of something it did not run.** Test gates count only evidence produced by `rapid check`; `rapid evidence add` refuses the producers reserved to Rapid OS (`rapid:*`).
- **The person approves.** Human gates move only with `rapid approve`, run by a person in their own terminal. Rapid OS, a shortcut, a hook or a harness never approves, waives or rejects one.
- **It never confirms on the person's behalf.** A document drafted by the agent stays a draft until `rapid setup doc <id> --confirm`.
- **It does not commit.** `rapid finish` leaves the commit to the person, except for `--merge` with their written confirmation.
- **Plumbing runs nothing from the repository.** The porcelain runs only `test_command`, the argv of `rapid check`, and the git commands it documents.
- **Evaluation is deterministic.** No LLM acts as a judge; Rapid OS does not launch agents or call model APIs.
- **Records are immutable and append-only.** Spec revisions, contracts, evidence and evaluation reports are not rewritten, and reports written with older rulesets still replay under their own rules.
- **Limits are stated.** When something is best-effort or is not guaranteed, the documentation says so.
- **Existing commands keep working.** Do not break existing commands, generated file locations or digests without a migration path.

## Pull requests and RFCs

Keep each pull request to one purpose, with few commits, and fill in the [template](.github/PULL_REQUEST_TEMPLATE.md).

For high-impact changes—such as a new behavioral ruleset, ledger schema changes under `.rapid-os/`, a new engineering mode, a new official harness integration, or changes touching the invariants above—open a lightweight [RFC](rfcs/README.md) first so the design can be reviewed before implementation.

Workflow actions are pinned to a full commit SHA with a `# vX.Y.Z` comment, and `tests/test_release_hygiene.py` enforces it. Dependabot keeps the pins current.
