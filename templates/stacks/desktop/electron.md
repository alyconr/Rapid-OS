# TECH STACK: Electron

## Runtime
- **Language:** TypeScript
- **Framework:** Electron
TypeScript with pnpm. Commit lockfiles for every runtime. Build on each target operating system.

## Framework
Isolate the renderer from Node. Use a sandboxed preload to expose one method per action. Validate the sender and payload in main. Test the bridge and the process lifecycle.

## Data and validation
Use typed inputs. Keep file access, SQLite and provider calls in adapters. Store user data outside the installation folder. Back up before migrations and test restores. Keep credentials in the OS vault.

## Testing
Run `pnpm exec vitest run` in the app directory. Exercise domain rules, adapter failures and a packaged launch. Keep unit tests independent of remote services.

## Distribution
See [packaging](https://www.electronforge.io/core-concepts/build-lifecycle). Record checksums, test upgrades and document how to roll back. Review dependency licences before distribution.
