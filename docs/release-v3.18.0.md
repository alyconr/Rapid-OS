# Rapid OS v3.18.0 release notes

**Release Version**: `3.18.0`

December 23, 2026 · Python 3.10+

## Design rules by level

- `rapid arch suggest --level basic|standard|strict` proposes design rules by enforcement level. `basic` keeps the domain free of framework and persistence libraries. `standard`, the default, also checks application imports. `strict` also limits each application class other than a port to one public method.
- Changing the level replaces only the generated rules. `/rapid-init` offers the levels before `rapid setup finish`, and you still activate the rules in your terminal with `rapid setup set design-rules rules.json`.

## More FastAPI patterns

- `unit-of-work` requires commit and rollback through the injected unit of work, rejects persistence imports and needs a pytest case that commits through a substitute.
- `cqrs` checks the query side: a read port without write operations, no write calls and a returned result, exercised through a substitute.
- `value-object` requires a frozen dataclass or frozen pydantic model with immutable field types, validation that raises and no methods that modify the instance. With `scope`, one rule covers a whole folder.

## Fixes

- The `single-responsibility` layer check no longer flags ports, so a port with several operations can live in an application layer under `strict`. Ports are Python classes that inherit directly from `Protocol`, Python ABCs whose public methods are all abstract, Java interfaces, and Java or TypeScript abstract classes whose public methods are all abstract.

## Documentation

- The design CI guide covers every backend that supports design rules and the analyzers it needs. The diagnostics catalog explains `RAPID1420` design findings, and the CLI reference documents `rapid setup set design-rules`.

The governance core still uses only the Python standard library. TypeScript and JavaScript checks require Node.js and a trusted TypeScript compiler. Java checks require JDK 17 or newer. Installing optional tools with npm or npx may require network access.

See the [design rules guide](https://alyconr.github.io/Rapid-OS/concepts/architecture) and the [upgrade guide](https://alyconr.github.io/Rapid-OS/installation/upgrade#22-from-317-to-318). Existing policies remain active. New rules and levels are opt-in.
