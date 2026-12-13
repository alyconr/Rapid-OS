# Desktop distribution

Use a separate `deploy` run with `platform: desktop`, `iac: native`, a CI system, `app_id` (reverse DNS), `app_version` (x.y.z) and `desktop_targets` (windows, macos, linux). Start on internal or beta before production.

Keep signing credentials outside builds. Pin the tools, test the installed application using `--rapid-smoke` and inspect SHA-256 checksums. A person signs, notarizes where required, and releases through a trusted channel. Recheck hashes after signing. Preserve the previous signed build and a compatible data backup for rollback.
