# Your first desktop window

1. Follow [desktop setup](../guides/desktop.md) in a new project. Choose `desktop-only` and `python-pyside6` for a local inventory preview.
2. Ask `/rapid-feature` for a window with twelve available units and a reservation field. The first task connects a button to the use case and tests that reserving three leaves nine. For a prototype try [selective TDD](adaptive-tdd-lab.md).
3. Compare with [examples/desktop](https://github.com/alyconr/Rapid-OS/tree/main/examples/desktop) in the source checkout. Inside `python-pyside6` run `uv sync --frozen`, `uv run pytest` and `uv run python main.py`. For Electron or Tauri follow the examples README. Exercise the same rule without an API.
4. Add a persistence exercise. Save to a temporary directory, upgrade a copy and restore the original. Test a stale write after reconnection. Confirm the application preserves edits according to its conflict policy.
5. Review the package and SHA-256 from each native job. A successful local configuration check leaves package execution pending until CI runs.
