"""Hooks outside Claude Code: the Cursor and Codex dialects, their hook files and the CLI."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from rapid_os.adapters import agent_hooks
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
from tests.test_hooks import CWD, PROTECTED, HookCliTests, action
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


class AgentHookCliTests(unittest.TestCase):
    """The CLI half (`rapid shortcuts --hooks`, `rapid hook --harness`, doctor) for Cursor and Codex."""

    setUp = HookCliTests.setUp
    tearDown = HookCliTests.tearDown
    rapid = HookCliTests.rapid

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


if __name__ == "__main__":
    unittest.main()
