# Desktop applications

Tell `/rapid-init` who uses the application, what must work offline and which clients share data. Pick a topology and a stack for the `desktop` component.

| Topology | Clients and services |
| --- | --- |
| `desktop-only` | Local application at the root |
| `desktop-backend` | Desktop and a first-party API |
| `desktop-baas` | Root client and managed provider |
| `web-desktop-backend` | Web and desktop with a shared API |
| `mobile-desktop-backend` | Mobile and desktop with a shared API |

With multiple clients or a separate API, put the desktop code in `desktop/`. Keep contracts independent of views. Authorize each operation in the API or provider rules even when the client validates it.

## Setup

Example terminal decisions. Follow `rapid setup next` for the remaining questions.

```bash
rapid setup set topology desktop-only
rapid setup set stack python-pyside6 --component desktop
rapid setup set archetype mvp
rapid setup set desktop-targets windows,macos,linux
rapid setup set desktop-storage sqlite
rapid setup next
```

`choose_desktop` asks for operating systems and then `none`, `files` or `sqlite`. `/rapid-init` defines the architecture. The first `/rapid-feature` task should open a window, connect a use case and test its rule. Start with `/rapid-explore` for prototypes. Try the [lab](../tutorials/desktop-lab.md).

## Architecture and tests

- `tauri` uses React and TypeScript in `src/features` and Rust in `src-tauri/src/modules`. Expose narrow commands with minimum permissions per window. Validate arguments in Rust. Run Vitest and Cargo.
- `electron` separates `src/renderer/features`, `src/preload`, `src/contracts` and `src/main/modules`. Enable context isolation and sandboxing, disable Node in the renderer and validate IPC senders and arguments. Test both processes with Vitest.
- `python-pyside6` separates presentation, application, domain and infrastructure in `app/modules`. Use signals to return to the UI thread. Run pytest and widget tests.

Select the recommended command. Review `rapid arch check` and `rapid check`. Import checks cannot establish runtime permissions. Exercise denied paths and invalid messages. Keep user tokens in the OS vault and privileged keys on the server. Test keyboard navigation, focus, scaling and reopening.

## Local data and synchronization

Use the per-user data directory. Validate file formats and replace files atomically. Use transactions and numbered migrations for SQLite. Take a consistent backup before upgrading. Test restoring to an empty directory and verify version and counts. Simulate disk exhaustion and interrupted migration.

Each application defines its conflict policy. One example stores a base version and a unique operation ID. Two clients edit version 7 offline. Accept the first write, flag the second as a conflict and preserve both until a person decides. Test that retrying cannot duplicate an operation and that deletion on one client concurrent with editing on another follows the chosen policy.

## Distribution

On Ubuntu runners that restrict user namespaces, the GitHub Actions recipe sets `RAPID_EPHEMERAL_APPARMOR=1`. For the Electron launch check it uses `sudo -n apparmor_parser` to load a temporary profile for the extracted executable and removes it after the check. This keeps Chromium sandboxing enabled. On shared runners leave this option unset and ask the administrator to provision a [suitable AppArmor profile](https://documentation.ubuntu.com/release-notes/24.04/).

Prepare a separate `deploy` plan with `rapid deploy --target desktop`. Set `platform` to `desktop` and `iac` to `native`. Choose `github-actions`, `gitlab-ci` or `jenkins`. Record `app_id`, `app_version`, `desktop_targets` and channels `internal`, `beta` or `production`. Test a prior channel before production. Keep prototypes out of production.

`rapid deploy scaffold` creates `desktop-release.json`, `rapid-desktop-build.py` and a CI pipeline. Pin `<<RAPID_REF>>` to a reviewed 40-character commit where present. `rapid deploy verify` checks local configuration. Package evidence comes from CI. Use clean runners with Python 3.12, Rapid, uv, Node 24, pnpm 12.29.0, native compilers and a display or Xvfb on Linux. Provision GitLab and Jenkins runners beforehand.

The recipe produces NSIS, DMG or AppImage for Tauri, ZIP for Electron Forge and Nuitka packages for PySide6. Require the executable to accept `--rapid-smoke`, open a window, print `RAPID_DESKTOP_READY` and exit with code zero. Retain packages and SHA-256 hashes for Windows and Linux x86_64 and macOS arm64. On failure check architecture, native dependencies and window output. A person reviews, signs, notarizes where required and publishes. Recalculate hashes after signing. Verify update signatures and retain the previous release with a compatible backup.
