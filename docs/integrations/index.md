---
title: Coding Harness Integrations
description: Technical and operational integration guides for Rapid OS and seven supported AI coding environments.
---

# Coding Harness Integrations

These guides cover technical and operational integration between **Rapid OS** and the seven supported AI-assisted coding environments and agents.

## 1. Seven harnesses at a glance

Rapid OS generates `/rapid-*` shortcuts and hooks for all seven harnesses. What each harness enforces — and what it does not — is detailed in [The trust model](../concepts/trust-model.md).

| Harness (`--harness`) | Shortcut folder | Prefix | Hooks | Stop hook | Trust step |
| :--- | :--- | :--- | :--- | :--- | :--- |
| [**Claude Code**](claude-code.md) (`claude`) | `.claude/skills/<name>/SKILL.md` | `/` | `.claude/settings.json` (`PreToolUse`) | Yes (`Stop`) | None extra |
| [**Codex**](codex.md) (`codex`) | `.agents/skills/<name>/SKILL.md` | `$` | `.codex/hooks.json` (`PreToolUse`) | Yes (`Stop`) | Trust project and trust each hook in `/hooks` |
| [**Cursor**](cursor.md) (`cursor`) | `.cursor/skills/<name>/SKILL.md` | `/` | `.cursor/hooks.json` (`beforeShellExecution`, `preToolUse`) | Yes (`stop`) | Trusted workspace |
| [**VS Code**](vscode.md) (`vscode`) | `.github/prompts/<name>.prompt.md` | `/` | `.github/hooks/rapid-os.json` (`preToolUse`) | Yes (`agentStop`) | Trusted folder |
| [**Antigravity**](antigravity.md) (`antigravity`) | `.agents/skills/<name>/SKILL.md` | `/` | `.agents/hooks.json` (`"rapid-os"`, `PreToolUse`) | Yes (`Stop`) | None extra |
| [**OpenCode**](opencode.md) (`opencode`) | `.opencode/commands/<name>.md` | `/` | `.opencode/plugins/rapid-os.js` (plugin) | No (no stop hook event) | None extra |
| [**Pi**](pi.md) (`pi`) | `.pi/prompts/<name>.md` | `/` | `.pi/extensions/rapid-os.ts` (extension) | Yes (`agent_settled`) | Trust the project (`/trust`) |

See [Shortcuts by harness](../guides/shortcuts.md) for user-level (`--global`) folders and how to combine harnesses without overlapping folders.

## 2. Core principle: declared capabilities versus actual capabilities

In Rapid OS, a harness profile (`HarnessProfile`) models the standard capabilities associated with a tool in a **declarative and conservative** way.

> **Product truth rule:** A built-in profile (`builtin:cursor`, `builtin:codex`, and others) does **not** grant a model magical permissions or guarantee that the local environment can perform an operation. A coding harness can only perform actions the developer has allowed in the terminal, sandbox, or local configuration.

## 3. Canonical capability matrix

Rapid OS evaluates exactly **11 canonical capability identifiers**:

| Canonical ID | Capability | Typical built-in status |
|---|---|---|
| `context.consume` | Harness can read and consume the Context Bundle | `supported` |
| `repository.read` | Read repository files and directories | `supported` |
| `workspace.current` | Operate in the active workspace | `supported` |
| `repository.write` | Modify files on disk | `unknown` (requires local permissions) |
| `shell.execute` | Run commands in the terminal or shell | `unknown` (subject to sandbox and approval) |
| `tests.execute` | Run automated test suites | `unknown` (depends on the local test runner) |
| `git.inspect` | Inspect branches, diffs, and Git status | `unknown` |
| `git.modify` | Create commits or branches, or modify Git state | `unknown` |
| `workspace.isolated` | Work in isolated branches or Git worktrees | `unknown` |
| `mcp.invoke` | Invoke tools through the MCP protocol | `unknown` |
| `subagents.delegate` | Delegate work to subagents | `unknown` |

## 4. Main workflow: shortcuts

The main workflow for any of these harnesses uses `/rapid-<mode>` shortcuts (`$rapid-<mode>` in Codex). Run `rapid init --shortcuts` or `rapid shortcuts install --harness <id>` to generate them for your tool. The agent guides the run (`rapid next` → `rapid start` → `rapid check` → `rapid finish`) and stops when a person needs to act. The v3 commands (`rapid spec`, `rapid run`, `rapid evidence`, `rapid eval`, and others) remain available in **Advanced mode** for CI, debugging, and auditing. See the [shortcuts guide](../guides/shortcuts.md) for harness locations and invocation details.

## 5. Harness guides

The [Pi dashboard](./pi.md) can show a run and its evidence while you work. The [Comprehend shortcut](../guides/comprehend.md) works across all seven agents, including in repositories without Rapid OS.

Each guide starts with the main shortcut workflow and retains the advanced mode. Choose your tool:

1. [**OpenAI Codex / CLI**](codex.md): Headless execution workflows and governed scripts.
2. [**Anthropic Claude Code**](claude-code.md): Interactive CLI integration and terminal permissions.
3. [**Cursor IDE**](cursor.md): Composer integration, `.cursorrules` project rules, and context injection.
4. [**Visual Studio Code**](vscode.md): GitHub Copilot Chat, extensions, and integrated terminals.
5. [**Google Antigravity**](antigravity.md): Multi-agent orchestration, autonomous subagents, and advanced sandboxing.
6. [**OpenCode**](opencode.md): `/rapid-*` commands, the shared `AGENTS.md` and MCP in `opencode.json`.
7. [**Pi**](pi.md): `/rapid-*` prompt templates, the shared `AGENTS.md`, MCP in `.pi/mcp.json` and project trust.
