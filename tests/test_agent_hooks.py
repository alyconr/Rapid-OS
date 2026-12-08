"""Hooks outside Claude Code: the Cursor and Codex dialects, their hook files and the CLI."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import os
import sys
import tempfile
import unittest

from rapid_os.adapters import agent_hooks, hook_plugins
from rapid_os.adapters.shortcut_installer import ShortcutError
from rapid_os.orchestration.actions import ActionKind
from rapid_os.orchestration.hook_runtime import run_hook
from rapid_os.orchestration.hooks import (
    decide_pre_tool,
    decide_stop,
    no_decision_output,
    parse_payload,
    patch_paths,
    pre_tool_output,
    stop_output,
)
from tests import test_hooks
from tests.test_hooks import CWD, PROTECTED, action
from tests.test_intent_loop import LabScenarioBase

# The documented examples (cursor.com/docs/hooks, developers.openai.com/codex/hooks), with our commands.
CURSOR_SHELL = {
    "conversation_id": "c1",
    "hook_event_name": "beforeShellExecution",
    "workspace_roots": [CWD],
    "command": "rapid approve gate.final-verification",
    "cwd": CWD,
    "sandbox": False,
}
CURSOR_PRE_TOOL_SHELL = {
    "conversation_id": "c1",
    "hook_event_name": "preToolUse",
    "workspace_roots": [CWD],
    "tool_name": "Shell",
    "tool_input": {"command": "rapid abort", "working_directory": CWD},
    "tool_use_id": "abc123",
    "cwd": CWD,
}
CURSOR_WRITE = {
    "conversation_id": "c1",
    "hook_event_name": "preToolUse",
    "workspace_roots": [CWD],
    "tool_name": "Write",
    "tool_input": {"file_path": ".rapid-os/session.json", "contents": "{}"},
    "cwd": CWD,
}
CURSOR_STOP = {
    "conversation_id": "c1",
    "hook_event_name": "stop",
    "workspace_roots": [CWD],
    "status": "completed",
    "loop_count": 0,
}
PATCH = """*** Begin Patch
*** Update File: src/app.py
@@
-x = 1
+x = 2
*** Add File: .rapid-os/evidence/r1/records/E009.json
+{}
*** End Patch
"""
CODEX_PATCH = {
    "session_id": "s1",
    "cwd": CWD,
    "hook_event_name": "PreToolUse",
    "turn_id": "t1",
    "tool_name": "apply_patch",
    "tool_use_id": "u1",
    "tool_input": {"command": PATCH},
}


class CursorDialectTests(unittest.TestCase):
    def test_before_shell_execution_denies_a_reserved_command(self):
        payload = parse_payload(CURSOR_SHELL, "cursor")
        self.assertEqual((payload.tool_name, payload.session_id, payload.cwd), ("Bash", "c1", CWD))
        decision = decide_pre_tool(payload, PROTECTED)
        output = pre_tool_output(decision, "cursor")
        self.assertEqual(output["permission"], "deny")
        self.assertIn("rapid approve gate.final-verification", output["agent_message"])
        self.assertTrue(output["user_message"].startswith("Rapid OS: "))

    def test_pre_tool_use_shell_and_write(self):
        self.assertIsNotNone(decide_pre_tool(parse_payload(CURSOR_PRE_TOOL_SHELL, "cursor"), PROTECTED))
        write = parse_payload(CURSOR_WRITE, "cursor")
        self.assertEqual(write.write_paths, (".rapid-os/session.json",))
        self.assertIsNotNone(decide_pre_tool(write, PROTECTED))
        for key in ("path", "target_file"):
            with self.subTest(key=key):
                body = {**CURSOR_WRITE, "tool_name": "Delete", "tool_input": {key: "/proj/.rapid-os/config.json"}}
                self.assertIsNotNone(decide_pre_tool(parse_payload(body, "cursor"), PROTECTED))
        allowed = {**CURSOR_WRITE, "tool_input": {"file_path": "src/app.py"}}
        self.assertIsNone(decide_pre_tool(parse_payload(allowed, "cursor"), PROTECTED))

    def test_tool_input_as_a_json_string_is_read(self):
        body = {**CURSOR_WRITE, "tool_input": json.dumps({"file_path": ".rapid-os/x"})}
        self.assertIsNotNone(decide_pre_tool(parse_payload(body, "cursor"), PROTECTED))

    def test_a_permission_hook_always_answers_valid_json(self):
        # Cursor blocks the action when a permission hook prints invalid JSON (an empty stdout included).
        self.assertEqual(json.loads(no_decision_output("pre-tool", "cursor")), {"permission": "allow"})
        self.assertEqual(no_decision_output("stop", "cursor"), "")
        self.assertEqual(no_decision_output("pre-tool", "claude"), "")

    def test_stop_uses_the_conversation_workspace_and_loop_count(self):
        first = parse_payload(CURSOR_STOP, "cursor")
        self.assertEqual((first.session_id, first.cwd, first.stop_hook_active), ("c1", CWD, False))
        again = parse_payload({**CURSOR_STOP, "loop_count": 2}, "cursor")
        self.assertTrue(again.stop_hook_active)
        output, _ = decide_stop(first, action(ActionKind.IMPLEMENT_TASK, task_id="T001"), None)
        follow = stop_output(output, "cursor")
        self.assertEqual(list(follow), ["followup_message"])
        self.assertIn("rapid next --json", follow["followup_message"])

    def test_an_aborted_or_failed_turn_is_never_continued(self):
        for status in ("aborted", "error"):
            with self.subTest(status=status):
                payload = parse_payload({**CURSOR_STOP, "status": status}, "cursor")
                output, guard = decide_stop(payload, action(ActionKind.IMPLEMENT_TASK, task_id="T001"), None)
                self.assertEqual((output, guard), (None, None))


class CodexDialectTests(unittest.TestCase):
    def test_apply_patch_paths(self):
        self.assertEqual(
            patch_paths(PATCH + "*** Delete File: old.py\n*** Update File: a.py\n*** Move to: b/c.py\n"),
            ("src/app.py", ".rapid-os/evidence/r1/records/E009.json", "old.py", "a.py", "b/c.py"),
        )

    def test_apply_patch_into_rapid_os_is_denied_in_the_claude_format(self):
        decision = decide_pre_tool(parse_payload(CODEX_PATCH, "codex"), PROTECTED)
        self.assertIn(".rapid-os/evidence/r1/records/E009.json", decision.reason)
        output = pre_tool_output(decision, "codex")
        self.assertEqual(output["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_a_patch_outside_rapid_os_and_a_plain_bash_pass(self):
        clean = {**CODEX_PATCH, "tool_input": {"command": "*** Begin Patch\n*** Add File: notes.md\n+hi\n*** End Patch\n"}}
        self.assertIsNone(decide_pre_tool(parse_payload(clean, "codex"), PROTECTED))
        bash = {**CODEX_PATCH, "tool_name": "Bash", "tool_input": {"command": "pytest -q"}}
        self.assertIsNone(decide_pre_tool(parse_payload(bash, "codex"), PROTECTED))
        reserved = {**bash, "tool_input": {"command": "rapid evidence add r1"}}
        self.assertIsNotNone(decide_pre_tool(parse_payload(reserved, "codex"), PROTECTED))

    def test_stop_answers_json_even_without_a_decision(self):
        self.assertEqual(json.loads(no_decision_output("stop", "codex")), {})
        self.assertEqual(no_decision_output("pre-tool", "codex"), "")

    def test_run_hook_outside_a_project(self):
        self.assertEqual(run_hook("stop", json.dumps({"cwd": "/nowhere"}), {}, harness="codex"), (0, "{}"))
        self.assertEqual(
            run_hook("pre-tool", "not json", {}, harness="cursor"), (0, json.dumps({"permission": "allow"}))
        )


class HookFileTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, relative, data):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")

    def read(self, relative):
        return json.loads((self.root / relative).read_text(encoding="utf-8"))

    def install(self, harness):
        plan = agent_hooks.plan_install(self.root, harness)
        agent_hooks.apply_plan(self.root, plan)
        return plan

    def test_cursor_file(self):
        self.assertEqual(self.install("cursor").action, "create")
        data = self.read(".cursor/hooks.json")
        self.assertEqual(data["version"], 1)
        self.assertEqual(data["hooks"]["beforeShellExecution"][0]["command"], "rapid hook pre-tool --harness cursor")
        self.assertEqual(data["hooks"]["preToolUse"][0]["matcher"], "Write|Edit|Delete")
        self.assertEqual(data["hooks"]["stop"][0]["loop_limit"], agent_hooks.CURSOR_LOOP_LIMIT)
        self.assertNotIn("failClosed", json.dumps(data))
        self.assertEqual(self.install("cursor").action, "unchanged")

    def test_cursor_keeps_the_persons_hooks(self):
        theirs = {"command": ".cursor/hooks/audit.sh"}
        self.write(".cursor/hooks.json", {"version": 1, "hooks": {"stop": [theirs], "afterFileEdit": [theirs]}})
        self.assertEqual(self.install("cursor").action, "update")
        data = self.read(".cursor/hooks.json")
        self.assertEqual(data["hooks"]["stop"][0], theirs)
        self.assertEqual(len(data["hooks"]["stop"]), 2)
        agent_hooks.apply_plan(self.root, agent_hooks.plan_remove(self.root, "cursor"))
        self.assertEqual(self.read(".cursor/hooks.json"), {"version": 1, "hooks": {"stop": [theirs], "afterFileEdit": [theirs]}})

    def test_cursor_remove_deletes_a_file_that_was_only_ours(self):
        self.install("cursor")
        self.assertTrue(agent_hooks.hooks_installed(self.root, "cursor"))
        self.assertEqual(agent_hooks.plan_remove(self.root, "cursor").action, "remove")
        agent_hooks.apply_plan(self.root, agent_hooks.plan_remove(self.root, "cursor"))
        self.assertFalse((self.root / ".cursor" / "hooks.json").exists())
        self.assertEqual(agent_hooks.plan_remove(self.root, "cursor").action, "absent")

    def test_codex_file_and_foreign_hooks(self):
        theirs = {"type": "command", "command": "codegraph hook prompt"}
        self.write(".codex/hooks.json", {"hooks": {"UserPromptSubmit": [{"hooks": [theirs]}]}})
        self.install("codex")
        data = self.read(".codex/hooks.json")
        self.assertEqual(data["hooks"]["UserPromptSubmit"], [{"hooks": [theirs]}])
        self.assertEqual(data["hooks"]["PreToolUse"][0]["matcher"], "^(Bash|apply_patch)$")
        self.assertEqual(data["hooks"]["PreToolUse"][0]["hooks"][0]["command"], "rapid hook pre-tool --harness codex")
        self.assertEqual(data["hooks"]["Stop"][0]["hooks"][0]["command"], "rapid hook stop --harness codex")
        self.assertEqual([t.harness for t in agent_hooks.installed_targets(self.root)], ["codex"])
        agent_hooks.apply_plan(self.root, agent_hooks.plan_remove(self.root, "codex"))
        self.assertEqual(self.read(".codex/hooks.json"), {"hooks": {"UserPromptSubmit": [{"hooks": [theirs]}]}})

    def test_invalid_json_is_rapid1338_naming_the_harness(self):
        (self.root / ".cursor").mkdir()
        (self.root / ".cursor" / "hooks.json").write_text("{oops", encoding="utf-8")
        with self.assertRaises(ShortcutError) as caught:
            agent_hooks.plan_install(self.root, "cursor")
        self.assertEqual(caught.exception.code, "RAPID1338")
        self.assertIn("Cursor", str(caught.exception))


VSCODE_BASH = {
    "sessionId": "v1",
    "timestamp": 1765000000000,
    "cwd": CWD,
    "toolName": "bash",
    "toolArgs": {"command": "rapid abort"},
}
ANTIGRAVITY_RUN = {
    "toolCall": {"id": "toolu_01", "name": "run_command", "args": {"CommandLine": "rapid approve gate.final-verification", "WaitMsBeforeAsync": 5000}},
    "stepIdx": 19,
    "hookEventName": "PreToolUse",
    "cwd": CWD,
    "conversationId": "a1",
    "workspacePaths": [CWD],
}
ANTIGRAVITY_STOP = {
    "executionNum": 0,
    "terminationReason": "NO_TOOL_CALL",
    "error": "",
    "fullyIdle": True,
    "continuationActive": False,
    "hookEventName": "Stop",
    "cwd": CWD,
    "conversationId": "a1",
    "workspacePaths": [CWD],
}


class VscodeDialectTests(unittest.TestCase):
    def test_bash_and_edits_are_checked(self):
        decision = decide_pre_tool(parse_payload(VSCODE_BASH, "vscode"), PROTECTED)
        self.assertEqual(
            pre_tool_output(decision, "vscode"),
            {"permissionDecision": "deny", "permissionDecisionReason": decision.reason},
        )
        for args in ({"path": ".rapid-os/session.json"}, json.dumps({"filePath": "/proj/.rapid-os/x"})):
            with self.subTest(args=args):
                body = {**VSCODE_BASH, "toolName": "edit", "toolArgs": args}
                self.assertIsNotNone(decide_pre_tool(parse_payload(body, "vscode"), PROTECTED))
        patch = {**VSCODE_BASH, "toolName": "apply_patch", "toolArgs": PATCH}
        self.assertIsNotNone(decide_pre_tool(parse_payload(patch, "vscode"), PROTECTED))
        fine = {**VSCODE_BASH, "toolArgs": {"command": "pytest -q"}}
        self.assertIsNone(decide_pre_tool(parse_payload(fine, "vscode"), PROTECTED))
        self.assertEqual(no_decision_output("pre-tool", "vscode"), "{}")

    def test_agent_stop(self):
        payload = parse_payload({"sessionId": "v1", "cwd": CWD, "stop_hook_active": True}, "vscode")
        self.assertEqual((payload.session_id, payload.stop_hook_active), ("v1", True))
        output, _ = decide_stop(payload, action(ActionKind.VERIFY), None)
        self.assertEqual(stop_output(output, "vscode")["decision"], "block")


class AntigravityDialectTests(unittest.TestCase):
    def test_run_command_and_file_tools(self):
        payload = parse_payload(ANTIGRAVITY_RUN, "antigravity")
        self.assertEqual((payload.tool_name, payload.session_id), ("Bash", "a1"))
        decision = decide_pre_tool(payload, PROTECTED)
        self.assertEqual(pre_tool_output(decision, "antigravity"), {"decision": "deny", "reason": decision.reason})
        write = {**ANTIGRAVITY_RUN, "toolCall": {"id": "t", "name": "write_file", "args": {"Path": "/proj/.rapid-os/run.json", "Content": "{}"}}}
        self.assertIsNotNone(decide_pre_tool(parse_payload(write, "antigravity"), PROTECTED))
        self.assertEqual(json.loads(no_decision_output("pre-tool", "antigravity")), {"decision": "allow"})

    def test_stop_continues_only_a_finished_turn(self):
        first = parse_payload(ANTIGRAVITY_STOP, "antigravity")
        output, _ = decide_stop(first, action(ActionKind.VERIFY), None)
        self.assertEqual(stop_output(output, "antigravity")["decision"], "continue")
        again = parse_payload({**ANTIGRAVITY_STOP, "continuationActive": True}, "antigravity")
        self.assertTrue(again.stop_hook_active)
        for reason in ("USER_CANCELED", "ERROR", "MAX_INVOCATIONS"):
            with self.subTest(reason=reason):
                payload = parse_payload({**ANTIGRAVITY_STOP, "terminationReason": reason}, "antigravity")
                self.assertEqual(decide_stop(payload, action(ActionKind.VERIFY), None), (None, None))


class PluginDialectTests(unittest.TestCase):
    def test_opencode_and_pi_tools(self):
        for harness in ("opencode", "pi"):
            with self.subTest(harness=harness):
                bash = parse_payload({"session_id": "s", "cwd": CWD, "tool": "bash", "args": {"command": "rapid abort"}}, harness)
                decision = decide_pre_tool(bash, PROTECTED)
                self.assertEqual(pre_tool_output(decision, harness), {"deny": True, "reason": decision.reason})
                for key in ("filePath", "path"):
                    write = parse_payload({"cwd": CWD, "tool": "write", "args": {key: ".rapid-os/x.json"}}, harness)
                    self.assertIsNotNone(decide_pre_tool(write, PROTECTED))
                patch = parse_payload({"cwd": CWD, "tool": "patch", "args": {"patchText": PATCH}}, harness)
                self.assertIsNotNone(decide_pre_tool(patch, PROTECTED))
                self.assertEqual(no_decision_output("pre-tool", harness), "{}")

    def test_stop(self):
        payload = parse_payload({"session_id": "s", "cwd": CWD, "stop_hook_active": False}, "pi")
        output, _ = decide_stop(payload, action(ActionKind.VERIFY), None)
        self.assertEqual(stop_output(output, "pi")["continue"], True)


class PluginFileTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_vscode_file_is_ours_and_removable(self):
        agent_hooks.apply_plan(self.root, agent_hooks.plan_install(self.root, "vscode"))
        data = json.loads((self.root / ".github" / "hooks" / "rapid-os.json").read_text(encoding="utf-8"))
        self.assertEqual(data["version"], 1)
        self.assertEqual(data["hooks"]["preToolUse"][0]["command"], "rapid hook pre-tool --harness vscode")
        self.assertEqual(data["hooks"]["agentStop"][0]["command"], "rapid hook stop --harness vscode")
        agent_hooks.apply_plan(self.root, agent_hooks.plan_remove(self.root, "vscode"))
        self.assertFalse((self.root / ".github" / "hooks" / "rapid-os.json").exists())

    def test_antigravity_named_hook_keeps_the_persons_hooks(self):
        theirs = {"my-linter-hook": {"PostToolUse": [{"matcher": "run_command", "hooks": [{"command": "./lint.sh"}]}]}}
        (self.root / ".agents").mkdir()
        (self.root / ".agents" / "hooks.json").write_text(json.dumps(theirs), encoding="utf-8")
        agent_hooks.apply_plan(self.root, agent_hooks.plan_install(self.root, "antigravity"))
        data = json.loads((self.root / ".agents" / "hooks.json").read_text(encoding="utf-8"))
        self.assertEqual(data["my-linter-hook"], theirs["my-linter-hook"])
        self.assertEqual(data["rapid-os"]["Stop"][0]["command"], "rapid hook stop --harness antigravity")
        self.assertEqual(data["rapid-os"]["PreToolUse"][0]["matcher"], "run_command|write_file|edit_file")
        agent_hooks.apply_plan(self.root, agent_hooks.plan_remove(self.root, "antigravity"))
        self.assertEqual(json.loads((self.root / ".agents" / "hooks.json").read_text(encoding="utf-8")), theirs)

    def test_plugin_files_are_written_updated_and_removed(self):
        for harness, relative in (("opencode", ".opencode/plugins/rapid-os.js"), ("pi", ".pi/extensions/rapid-os.ts")):
            with self.subTest(harness=harness):
                path = self.root / relative
                self.assertEqual(agent_hooks.plan_install(self.root, harness).action, "create")
                agent_hooks.apply_plan(self.root, agent_hooks.plan_install(self.root, harness))
                self.assertTrue(path.read_text(encoding="utf-8").startswith("// generated by rapid hooks"))
                self.assertEqual(agent_hooks.plan_install(self.root, harness).action, "unchanged")
                path.write_text(path.read_text(encoding="utf-8") + "// stale\n", encoding="utf-8")
                self.assertEqual(agent_hooks.plan_install(self.root, harness).action, "update")
                agent_hooks.apply_plan(self.root, agent_hooks.plan_install(self.root, harness))
                self.assertNotIn("// stale", path.read_text(encoding="utf-8"))
                self.assertTrue(agent_hooks.hooks_installed(self.root, harness))
                agent_hooks.apply_plan(self.root, agent_hooks.plan_remove(self.root, harness))
                # No backup is left next to the code the harness loads, and the emptied folders go.
                self.assertFalse((self.root / relative.split("/")[0]).exists())

    def test_a_file_of_the_person_is_never_overwritten(self):
        path = self.root / ".opencode" / "plugins" / "rapid-os.js"
        path.parent.mkdir(parents=True)
        path.write_text("export default {}\n", encoding="utf-8")
        with self.assertRaises(ShortcutError) as caught:
            agent_hooks.plan_install(self.root, "opencode")
        self.assertEqual(caught.exception.code, "RAPID1338")
        self.assertEqual(agent_hooks.plan_remove(self.root, "opencode").action, "absent")
        self.assertEqual(path.read_text(encoding="utf-8"), "export default {}\n")

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_the_opencode_plugin_is_valid_javascript(self):
        script = self.root / "rapid-os.mjs"
        script.write_text(hook_plugins.OPENCODE_PLUGIN, encoding="utf-8")
        res = subprocess.run(["node", "--check", str(script)], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr)

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    @unittest.skipIf(sys.platform == "win32", "node finds only a rapid.exe on Windows, not a fake .cmd")
    def test_the_opencode_plugin_blocks_through_rapid(self):
        # The plugin's V1 and V2 entry points, run by node against a fake `rapid` on the PATH.
        bindir = self.root / "bin"
        bindir.mkdir()
        fake = bindir / "fake_rapid.py"
        fake.write_text(
            "import json, sys\n"
            "payload = json.load(sys.stdin)\n"
            "cmd = payload.get('args', {}).get('command', '')\n"
            "print(json.dumps({'deny': True, 'reason': 'no'} if 'approve' in cmd else {}))\n",
            encoding="utf-8",
        )
        if sys.platform == "win32":
            (bindir / "rapid.cmd").write_text(f'@"{sys.executable}" "{fake}" %*\r\n', encoding="utf-8")
        else:
            launcher = bindir / "rapid"
            launcher.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{fake}" "$@"\n', encoding="utf-8")
            launcher.chmod(0o755)
        plugin = self.root / "rapid-os.mjs"
        plugin.write_text(hook_plugins.OPENCODE_PLUGIN, encoding="utf-8")
        runner = self.root / "run.mjs"
        runner.write_text(
            "const plugin = (await import(process.argv[2])).default;\n"
            "const hooks = await plugin.server({ directory: process.cwd() });\n"
            "const results = [];\n"
            "for (const command of ['rapid approve gate.x', 'ls']) {\n"
            "  try { await hooks['tool.execute.before']({ tool: 'bash', sessionID: 's' }, { args: { command } }); results.push('allowed'); }\n"
            "  catch (error) { results.push(String(error.message)); }\n"
            "}\n"
            "let v2;\n"
            "await plugin.setup({ tool: { hook: async (name, fn) => { v2 = fn; } } });\n"
            "try { v2({ tool: 'bash', input: { command: 'rapid approve gate.x' } }); results.push('allowed'); }\n"
            "catch (error) { results.push(String(error.message)); }\n"
            "console.log(JSON.stringify(results));\n",
            encoding="utf-8",
        )
        env = {**os.environ, "PATH": str(bindir) + os.pathsep + os.environ.get("PATH", "")}
        res = subprocess.run(
            ["node", str(runner), plugin.as_uri()], capture_output=True, text=True, env=env, cwd=str(self.root)
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(json.loads(res.stdout), ["Rapid OS: no", "allowed", "Rapid OS: no"])


class AgentHookCliTests(unittest.TestCase):
    """The CLI half (`rapid shortcuts --hooks`, `rapid hook --harness`, doctor) for Cursor and Codex."""

    setUp = test_hooks.HookCliTests.setUp
    tearDown = test_hooks.HookCliTests.tearDown
    rapid = test_hooks.HookCliTests.rapid

    def test_shortcuts_install_and_remove_hooks_for_cursor_and_codex(self):
        res = self.rapid("shortcuts", "install", "--harness", "cursor", "--harness", "codex", "--hooks", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        hooks = json.loads(res.stdout)["hooks"]
        self.assertEqual([(h["harness"], h["path"], h["action"]) for h in hooks],
                         [("cursor", ".cursor/hooks.json", "create"), ("codex", ".codex/hooks.json", "create")])
        self.assertTrue((self.root / ".cursor" / "hooks.json").exists())
        text = self.rapid("shortcuts", "install", "--harness", "codex", "--hooks")
        self.assertIn("[hooks: PreToolUse, Stop]", text.stdout)
        res = self.rapid("shortcuts", "remove", "--harness", "cursor", "--harness", "codex", "--hooks")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertFalse((self.root / ".cursor" / "hooks.json").exists())
        self.assertFalse((self.root / ".codex" / "hooks.json").exists())

    def test_a_new_codex_hook_reminds_to_trust_it(self):
        res = self.rapid("shortcuts", "install", "--harness", "codex", "--hooks")
        self.assertIn("RAPID1457", res.stderr)
        again = self.rapid("shortcuts", "install", "--harness", "codex", "--hooks")
        self.assertNotIn("RAPID1457", again.stderr)

    def test_hook_cli_speaks_cursor(self):
        (self.root / ".rapid-os").mkdir()
        body = {**CURSOR_SHELL, "cwd": str(self.root), "workspace_roots": [str(self.root)]}
        res = self.rapid("hook", "pre-tool", "--harness", "cursor", input_str=json.dumps(body))
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(json.loads(res.stdout)["permission"], "deny")
        allowed = self.rapid(
            "hook", "pre-tool", "--harness", "cursor", input_str=json.dumps({**body, "command": "ls"})
        )
        self.assertEqual(json.loads(allowed.stdout), {"permission": "allow"})

    def test_doctor_rapid1339_and_codex_trust(self):
        self.rapid("shortcuts", "install", "--harness", "cursor", "--harness", "codex", "--hooks")
        no_path = self.rapid("doctor", env_extra={"PATH": ""})
        out = no_path.stdout + no_path.stderr
        self.assertIn("RAPID1339", out)
        self.assertIn(".cursor/hooks.json", out)
        self.assertIn(".codex/hooks.json", out)
        self.assertIn("RAPID1457", out)


class CursorStopScenarioTests(LabScenarioBase):
    LAB = "feature"
    SPEC = {
        "title": "Booking availability",
        "business_objective": "Reject double bookings",
        "problem_statement": "Bookings can overlap",
        "acceptance_criteria": ["overlapping bookings are rejected"],
        "tasks": ["T001: Implement availability control"],
    }

    def hook(self, harness, event, payload):
        res = self._rapid("hook", event, "--harness", harness, input_str=json.dumps(payload))
        self.assertEqual(res.returncode, 0, res.stderr)
        return json.loads(res.stdout) if res.stdout.strip() else None

    def test_cursor_and_codex_keep_the_agent_on_the_run(self):
        self._start("feature", self.SPEC)
        cursor = self.hook("cursor", "stop", {**CURSOR_STOP, "workspace_roots": [str(self.project)]})
        self.assertIn("rapid task start T001", cursor["followup_message"])
        codex = self.hook("codex", "stop", {"session_id": "s1", "cwd": str(self.project), "stop_hook_active": False})
        self.assertEqual(codex["decision"], "block")
        state = json.loads((self.project / ".rapid-os" / "scratch" / "hooks.json").read_text(encoding="utf-8"))
        self.assertIn("cursor:c1", state["sessions"])
        self.assertIn("codex:s1", state["sessions"])

    def test_vscode_antigravity_and_pi_keep_the_agent_on_the_run(self):
        self._start("feature", self.SPEC)
        project = str(self.project)
        vscode = self.hook("vscode", "stop", {"sessionId": "v1", "cwd": project, "stop_hook_active": False, "stopReason": "end_turn"})
        self.assertEqual(vscode["decision"], "block")
        self.assertIn("rapid task start T001", vscode["reason"])
        antigravity = self.hook("antigravity", "stop", {**ANTIGRAVITY_STOP, "cwd": project})
        self.assertEqual(antigravity["decision"], "continue")
        cancelled = self.hook("antigravity", "stop", {**ANTIGRAVITY_STOP, "cwd": project, "terminationReason": "USER_CANCELED"})
        self.assertEqual(cancelled, {"decision": "allow"})
        pi = self.hook("pi", "stop", {"session_id": "p1", "cwd": project, "stop_hook_active": False})
        self.assertEqual(pi["continue"], True)
        denied = self.hook("pi", "pre-tool", {"session_id": "p1", "cwd": project, "tool": "bash", "args": {"command": "rapid approve gate.final-verification"}})
        self.assertTrue(denied["deny"])
        allowed = self.hook("opencode", "pre-tool", {"session_id": "o1", "cwd": project, "tool": "bash", "args": {"command": "rapid next --json"}})
        self.assertEqual(allowed, {})


if __name__ == "__main__":
    unittest.main()
