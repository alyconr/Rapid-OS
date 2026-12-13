# Stock reservation

Each project opens a window and previews a reservation against twelve units. Reserve 3 and expect 9 available. Reopen to reset the preview. No account or database is required.

Start in one example folder. Use Python 3.12 and uv for Qt, or Node 24 and pnpm 12.29.0 for TypeScript. Install [Tauri prerequisites](https://v2.tauri.app/start/prerequisites/) including Rust for Tauri. Linux needs a display or Xvfb.

| Folder | Install | Test | Launch |
| --- | --- | --- | --- |
| `python-pyside6` | `uv sync --frozen` | `uv run --frozen pytest` | `uv run --frozen python main.py` |
| `electron` | `pnpm install --frozen-lockfile` | `pnpm test` | `pnpm start` |
| `tauri` | `pnpm install --frozen-lockfile` | `pnpm test` and `cargo test --locked --manifest-path src-tauri/Cargo.toml` | `pnpm start` |

The Python suite also contains [offline exercises](python-pyside6/tests/test_offline.py). It tests replacing a JSON file, restoring a SQLite snapshot, upgrading a schema, retrying an operation and reconciling a stale edit. The window keeps its preview in memory. Adapt the conflict policy to the application.

If Electron behaves like Node, clear `ELECTRON_RUN_AS_NODE` for that process. Use `QT_QPA_PLATFORM=offscreen` for headless Qt tests.

From a clean repository checkout with Rapid installed, run `python scripts/desktop_smoke.py electron windows` with the folder name and host OS (`windows`, `macos` or `linux`). The [CI matrix](../../.github/workflows/desktop.yml) requires native compilers. The packaged app must open with `--rapid-smoke`, emit `RAPID_DESKTOP_READY` and exit successfully. Keep the SHA-256 file and package in `desktop-packages/`. Use a disposable runner for the Windows Tauri installation. Signing and publication are manual.
