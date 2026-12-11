# Rapid OS v3.12.0 release notes

**Release Version**: `3.12.0`
**Release date:** December 10, 2026

**Python:** 3.10 and later

Rapid OS prints CLI messages in English by default. Users can select Spanish for CLI messages, shortcuts, and deployment guides with rapid config language es, RAPID_LANG=es, or the project setting. Newly generated project files use English, while onboarding prompts follow the selected language. New text under .rapid-os remains English and existing records remain readable. JSON keys, error codes, commands, and file names stay stable.

The governance core still uses only the Python standard library. Optional integrations can use Node.js and `npx`, and may require network access depending on the selected feature.

## Upgrading from 3.11.x

- Run rapid config language es to keep the previous Spanish CLI experience. The environment and project settings have higher precedence.
- Run rapid shortcuts install again after changing languages. Doctor warns when installed shortcuts use a different language.
- Existing project files are not rewritten automatically. Use `rapid setup set archetype <id> --refresh` and `rapid setup ci --regenerate` for the applicable generated files; Rapid OS keeps backups.

## Included changes

- rapid config language stores the language for the user or project; RAPID_LANG overrides it.
- CLI output, deployment guides, and /rapid-* shortcuts use English by default and Spanish when selected.
- New project standards, setup documents, deployment artifacts, and agent files are generated in English; onboarding questions follow the selected language.
- Files written under .rapid-os use stable English text independent of the user's language.
