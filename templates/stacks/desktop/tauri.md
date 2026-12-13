# TECH STACK: Tauri

## Runtime
- **Language:** TypeScript + Rust
- **Framework:** Tauri
TypeScript + Rust with pnpm. Commit lockfiles for every runtime. Build on each target operating system.

## Framework
The React view uses typed calls in data-access. Rust commands validate input and delegate to application services. Grant only the capabilities each window needs. Run `cargo test` in `src-tauri/` as well.

## Data and validation
Use typed inputs. Keep file access, SQLite and provider calls in adapters. Store user data outside the installation folder. Back up before migrations and test restores. Keep credentials in the OS vault.

## Testing
Run `pnpm exec vitest run` in the app directory. Exercise domain rules, adapter failures and a packaged launch. Keep unit tests independent of remote services.

## Distribution
See [packaging](https://v2.tauri.app/distribute/). Record checksums, test upgrades and document how to roll back. Review dependency licences before distribution.
