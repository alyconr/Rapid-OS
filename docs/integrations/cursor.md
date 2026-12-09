# Cursor IDE Integration

Learn how to integrate **Cursor** (Composer and workspace rules) with the deterministic architecture of **RAPID OS v3**.

---

## 1. What Cursor is and how it fits with RAPID OS

Cursor is a code editor forked from VS Code and optimized for multi-file AI assistance through Composer, contextual chat, and project rules.

**How it fits with RAPID OS:**
Cursor provides the user interface and the assisted-editing capabilities in the editor, while RAPID OS governs the lifecycle of the technical change, preventing the model from making unauthorized modifications or closing tasks without evidence of real tests.

---

## 2. Configuration in RAPID OS

The `cursor` profile comes predefined in RAPID OS:

```bash
rapid harness show cursor
```

It declares native support for consuming context and operating in the editor's current workspace.

---

## 3. Configuration in Cursor (`.cursorrules`)

So that the model in Cursor automatically respects the RAPID OS rules, add a `.cursorrules` file at the root of your project:

```markdown
# RAPID OS Governance Rules
1. Before starting any task, consult `.rapid-os/specs/` to learn the requirements.
2. Do not modify files that are not part of the scope of the current execution contract.
3. After modifying code, always run the unit tests in the terminal.
4. Do not consider a task finished without generating and recording the evidence in RAPID OS.
```

---

## Main workflow: shortcuts

The recommended way to work with Cursor is through the `/rapid-<mode>` shortcuts. The 11 shortcuts, the loop they follow, human approval, and common errors are covered in the [shortcuts guide](../guides/shortcuts.md).

### Install

```bash
rapid init --shortcuts                                # when initializing the project
rapid shortcuts install --harness cursor              # in an already initialized project
```

This generates `.cursor/skills/rapid-*/SKILL.md` (the 11 shortcuts; [Cursor skills documentation](https://cursor.com/docs/context/skills)). After updating Rapid OS, run `rapid shortcuts install` again. `.cursorrules` continues to provide the project rules.

### First step: `/rapid-init` (onboarding)

A project's entry point is `/rapid-init`: it drives the onboarding (`rapid setup next`), asks you for the stack of each component, the architecture, the services, and the documents, and reviews the drafts with you before closing. After that you use `/rapid-feature` and the other modes. See [First project](../getting-started/first-project.md).

To have `/rapid-init` and the other shortcuts in all your projects without installing them in each one, install them in your user folder (`~/.cursor/skills/`); the Rapid OS installer asks you about this when it finishes:

```bash
rapid shortcuts install --global --harness cursor
```

Shortcuts and hooks run `rapid` from the agent's shell: if it is not on the `PATH`, `rapid init` and `rapid doctor` warn with `RAPID1414` (a warning, not an error). See the [shortcuts guide](../guides/shortcuts.md).

### Invocation

In the Agent chat, type `/` and search for the shortcut:

```text
/rapid-feature add CSV export to the monthly report
```

- `/rapid-approve` carries `disable-model-invocation`: it is only included if you invoke it yourself. It **does not approve**: it gives you the command to run in your terminal (`RAPID1310` if an agent tries it).
- Cursor also reads `.agents/skills/` and `.claude/skills/`. If you use Cursor together with Claude Code, Codex, or Antigravity, see [how to combine harnesses](../guides/shortcuts.md#if-you-combine-harnesses) before adding `cursor` to the installation.

---

## Hooks (run enforcement)

`rapid setup finish` (with `cursor` among the agents) or `rapid shortcuts install --harness cursor --hooks` writes the Rapid OS hooks to `.cursor/hooks.json`. Your own hooks in that file are kept.

- `beforeShellExecution` and `preToolUse` (`Write`, `Edit`, `Delete`) run `rapid hook pre-tool --harness cursor`. They deny the agent `rapid approve`, `rapid abort`, `rapid run gate`, `rapid evidence add` and `rapid spec status`, and any write inside `.rapid-os/`; the agent receives the reason and what to do instead.
- `stop` runs `rapid hook stop --harness cursor`. While the run still has work for the agent, it answers with a `followup_message`, which Cursor sends as the next message. It never continues a turn you aborted. Rapid OS stops after `hooks.max_stop_blocks` blocks for the same action (default 3), and Cursor's `loop_limit` is 10.
- Cursor runs project hooks in a trusted workspace; on Windows, through PowerShell. If `rapid` does not start, Cursor lets the action through and `rapid doctor` warns (`RAPID1339`). See [shortcuts, section 6](../guides/shortcuts.md#6-hooks).
- **A clean window for each story.** After `rapid finish`, commit and clear the context window with a new chat before the next story: the state is in `.rapid-os/` and in Git. The pre-tool hook refuses `rapid start` in the session that finished the run (`RAPID1468`); in the new session, `/rapid-next` goes on. See [shortcuts, section 4](../guides/shortcuts.md#a-clean-context-window-for-each-story).

## Third-party extras (optional)

`rapid extras install ponytail codegraph --harness cursor` installs, only when you run it (the Rapid OS installer offers it with `[s/N]`), the six ponytail skills in `~/.cursor/skills`, and CodeGraph in `~/.cursor/mcp.json`. In each project, `rapid extras use ponytail codegraph` adds to `.cursorrules` the rules that tell Cursor when to use them, and `codegraph init` builds the index. See [Third-party extras](../guides/extras.md).

## Advanced mode (v3 commands)

The v3 commands (`rapid spec`, `rapid run`, `rapid evidence`, `rapid eval`…) remain available for CI, debugging, and auditing, and you do not need to use them by hand day to day. Sections 4 and 5 keep the full manual workflow.

## 4. Workflow in Cursor Composer

1. **Create the Run:**
```bash
rapid run create --spec <spec-id> --harness cursor
```

2. **Verify the Baseline:**
Run the baseline tests, saving the authentic log as an artifact (`base.log`), record the baseline evidence (following [`evidence_baseline.json`](../tutorials/first-governed-project.md#1-record-baseline-evidence-and-acknowledge-gatebaseline)), and acknowledge `gate.baseline` before activating the run:
```bash
python -m unittest discover -s tests -t . > base.log 2>&1
rapid evidence add --run <run-id> --input evidence_baseline.json
rapid run gate <run-id> gate.baseline acknowledged
rapid run status <run-id> active
rapid run task <run-id> T001 in_progress
```

3. **Inject Context into Composer:**
In Cursor's Composer window, reference the generated file:
> `@.rapid-os/runs/<run-id>/contract.json implement task T001 and run the tests.`

4. **Verify Tests in the Terminal:**
Check that the tests pass in Cursor's integrated terminal.

5. **Record Evidence:**
Ingest the results with `rapid evidence add` (see the structures in the [Under the hood lab](../tutorials/first-governed-project.md#7-evidence-collection)):
- [`evidence_files.json`](../tutorials/first-governed-project.md#3-record-code-change-evidence-file_change): file modification evidence.
- [`evidence_tests.json`](../tutorials/first-governed-project.md#4-record-passing-test-evidence-test_result): test result with attached log.
- [`evidence_workspace.json`](../tutorials/first-governed-project.md#5-record-workspace-evidence-workspace): current workspace (`workspace.current`).
- [`evidence_review.json`](../tutorials/first-governed-project.md#6-record-final-review-evidence-review): approved contractual review.

```bash
rapid evidence add --run <run-id> --input evidence_files.json
rapid evidence add --run <run-id> --input evidence_tests.json
rapid evidence add --run <run-id> --input evidence_workspace.json
rapid evidence add --run <run-id> --input evidence_review.json
rapid run gate <run-id> gate.tests acknowledged
rapid run gate <run-id> gate.final-verification acknowledged
rapid run task <run-id> T001 done
rapid run status <run-id> finished
```

6. **Evaluate:**
```bash
rapid eval run --run <run-id> --write --require-pass
```

---

## 5. Common Problems

- **Composer adds unwanted temporary files:** Make sure `.gitignore` excludes temporary files and that only the necessary paths appear in the `file_change` evidence.
