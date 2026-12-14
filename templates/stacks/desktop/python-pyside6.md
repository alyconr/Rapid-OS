# TECH STACK: PySide6

## Runtime
- **Language:** Python
- **Framework:** PySide6
Python with uv. Commit lockfiles for every runtime. Build on each target operating system.

## Framework
Use Qt Widgets in presentation. Inject use cases into the window. Move long work off the event loop and return results using signals. Run headless widget tests with the offscreen platform.

## Data and validation
Use typed inputs. Keep file access, SQLite and provider calls in adapters. Store user data outside the installation folder. Back up before migrations and test restores. Keep credentials in the OS vault.

## Testing
Run `uv run pytest` in the app directory. Exercise domain rules, adapter failures and a packaged launch. Keep unit tests independent of remote services.

## Distribution
See [packaging](https://doc.qt.io/qtforpython-6/deployment/deployment-pyside6-deploy.html). Record checksums, test upgrades and document how to roll back. Review dependency licences before distribution.
