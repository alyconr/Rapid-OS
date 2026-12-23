# Rapid OS v3.17.0 release notes

**Release Version**: `3.17.0`

December 23, 2026 · Python 3.10+

## Project-specific design checks

- Define named `custom` rules for prohibited imports, calls and methods, and required operations on selected classes.
- Check `layer` and `custom` policies in Python, TypeScript, JavaScript and Java. Native analyzers inspect the syntax of matching files.
- Verify Adapter and Decorator in FastAPI using both code structure and observed pytest interactions.
- Preview coverage with `rapid arch suggest --out rules.json`. Review the file before activating it in your terminal with `rapid setup set design-rules rules.json`.

The governance core still uses only the Python standard library. TypeScript and JavaScript checks require Node.js and a trusted TypeScript compiler. Java checks require JDK 17 or newer. Installing optional tools with npm or npx may require network access.

See the [analyzer requirements and limits](https://alyconr.github.io/Rapid-OS/concepts/architecture) and [upgrade guide](https://alyconr.github.io/Rapid-OS/installation/upgrade). Existing policies remain active. New rules are opt-in.
