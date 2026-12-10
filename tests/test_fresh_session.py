"""A clean context window for each story: after `rapid finish`, the next run starts in a new agent session
(RAPID1468), and the context of a run is budgeted from its essential sources."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from rapid_os.domain.context import (
    MAX_BUDGET_CHARS,
    MIN_BUDGET_CHARS,
    RUN_BUDGET_MARGIN,
    ContextBudgetExceededError,
    ContextCompiler,
    ContextManifest,
    ContextRequest,
    ContextSource,
    ContextSourceKind,
)
from rapid_os.domain.shortcuts import CLEAR_COMMANDS, HARNESS_FOLDERS
from rapid_os.orchestration import fresh_session as fresh
from rapid_os.orchestration.hooks import HookPayload, decide_pre_tool, find_rapid_start
from tests.test_intent_loop import LabScenarioBase

SPEC = {
    "title": "Booking availability",
    "business_objective": "Reject double bookings",
    "problem_statement": "Bookings can overlap",
    "acceptance_criteria": ["overlapping bookings are rejected"],
    "tasks": ["T001: Implement availability control"],
}
NEXT_SPEC = {**SPEC, "title": "Cancel a booking", "business_objective": "Free a slot when a booking is cancelled"}


class PureFreshSessionTests(unittest.TestCase):
    def test_rapid_start_is_found_wherever_it_runs(self):
        for command in ("rapid start feature --spec-file -", "cd x && rapid start bugfix",
                        "python -m rapid_os start feature", "bash -c 'rapid start feature'"):
            self.assertTrue(find_rapid_start(command), command)
        for command in ("rapid next --json", "rapid status", "rapid start --help", "echo rapid start"):
            self.assertFalse(find_rapid_start(command), command)

    def test_the_denial_only_applies_to_rapid_start(self):
        denial = fresh.fresh_session_denial("r1", "claude")
        payload = HookPayload(event="PreToolUse", session_id="s1", cwd="/p", tool_name="Bash",
                              tool_input={"command": "rapid start feature --spec-file -"})
        decision = decide_pre_tool(payload, ("/p/.rapid-os",), None, denial)
        self.assertIn("RAPID1468", decision.reason)
        self.assertIn("`/clear`", decision.reason)
        next_cmd = HookPayload(event="PreToolUse", session_id="s1", cwd="/p", tool_name="Bash",
                               tool_input={"command": "rapid next --json"})
        self.assertIsNone(decide_pre_tool(next_cmd, ("/p/.rapid-os",), None, denial))
        self.assertIsNone(decide_pre_tool(payload, ("/p/.rapid-os",), None, None))

    def test_every_harness_has_a_way_to_clear_the_window(self):
        self.assertEqual(set(CLEAR_COMMANDS), set(HARNESS_FOLDERS))
        self.assertEqual(fresh.clear_command("codex"), "`/new`")
        self.assertIn("/clear", fresh.clear_command("unknown"))

    def test_the_mark_and_the_sessions_live_in_scratch(self):
        with tempfile.TemporaryDirectory() as tmp:
            rapid_dir = Path(tmp) / ".rapid-os"
            self.assertIsNone(fresh.finished_run(rapid_dir))
            fresh.mark_finished(rapid_dir, "r1")
            self.assertEqual(fresh.finished_run(rapid_dir), "r1")
            fresh.record_session_run(rapid_dir, "s1", "r1")
            self.assertEqual(fresh.session_run(rapid_dir, "s1"), "r1")
            self.assertIsNone(fresh.session_run(rapid_dir, "s2"))
            fresh.clear_mark(rapid_dir)
            self.assertIsNone(fresh.finished_run(rapid_dir))
            self.assertEqual(fresh.session_key("codex", "t1"), "codex:t1")
            self.assertIsNone(fresh.session_key("claude", ""))


class FreshSessionScenarioTests(LabScenarioBase):
    LAB = "feature"

    def hook(self, session, command, harness=None):
        body = {"session_id": session, "cwd": str(self.project), "hook_event_name": "PreToolUse",
                "tool_name": "Bash", "tool_input": {"command": command}}
        args = ["hook", "pre-tool"] + (["--harness", harness] if harness else [])
        res = self._rapid(*args, input_str=json.dumps(body))
        self.assertEqual(res.returncode, 0, res.stderr)
        return json.loads(res.stdout) if res.stdout.strip() else None

    def contract(self, run_id):
        path = self.project / ".rapid-os" / "runs" / run_id / "contract.json"
        return json.loads(path.read_text(encoding="utf-8"))

    def finish_a_run(self, session="old"):
        data = self._start("feature", SPEC)
        self.assertIsNone(self.hook(session, "rapid next --json"))  # this session works on the run

        def implement(_action):
            self._copy_solution("booking.py", "tests/test_booking.py")

        action, _ = self._drive(implement)
        self.assertEqual(action["kind"], "await_human_approval")
        self.assertEqual(self._approve("gate.final-verification").returncode, 0)
        self.assertIsNone(self.hook(session, "rapid finish --json"))
        self._finish()
        return data["run_id"]

    def test_the_next_story_starts_in_a_new_session(self):
        run_id = self.finish_a_run()
        mark = json.loads((self.project / ".rapid-os" / "scratch" / "fresh-session.json").read_text(encoding="utf-8"))
        self.assertEqual(mark["run_id"], run_id)
        # rapid next says to commit and clear the window.
        harness = self.contract(run_id)["harness"]
        notes = json.loads(self._rapid("next", "--json").stdout)["notes"]
        self.assertTrue(any("commit the changes" in n and fresh.clear_command(harness) in n for n in notes), notes)

        # The session that finished the run cannot start the next one...
        denied = self.hook("old", "rapid start feature --spec-file -")
        self.assertEqual(denied["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertIn("RAPID1468", denied["hookSpecificOutput"]["permissionDecisionReason"])
        self.assertIsNone(self.hook("old", "rapid next --json"))
        # ...a new one (after /clear) can, and the mark goes with the new run.
        self.assertIsNone(self.hook("new", "rapid start feature --spec-file -"))
        self._git("add", "-A")
        self._git("commit", "-qm", "booking availability")
        self._start("feature", NEXT_SPEC)
        self.assertFalse((self.project / ".rapid-os" / "scratch" / "fresh-session.json").exists())
        self.assertIsNone(self.hook("old", "rapid start feature --spec-file -"))

    def test_a_project_can_turn_it_off(self):
        config_path = self.project / ".rapid-os" / "config.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        config["hooks"] = {"fresh_session": False}
        config_path.write_text(json.dumps(config), encoding="utf-8")
        self.finish_a_run()
        self.assertIsNone(self.hook("old", "rapid start feature --spec-file -"))

    def test_other_harnesses_key_their_own_sessions(self):
        self.finish_a_run(session="old")
        # The Claude session "old" worked on the run; a Codex thread with the same id did not.
        self.assertIsNone(self.hook("old", "rapid start feature --spec-file -", harness="codex"))

    def test_the_run_context_is_budgeted_from_its_essential_sources(self):
        data = self._start("feature", SPEC)
        run_dir = self.project / ".rapid-os" / "runs" / data["run_id"]
        manifest = json.loads((run_dir / "context-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["budget_margin"], RUN_BUDGET_MARGIN)
        expected = min(MAX_BUDGET_CHARS, max(MIN_BUDGET_CHARS, -(-manifest["essential_chars"] * 12 // 10)))
        self.assertEqual(manifest["max_chars"], expected)
        self.assertLessEqual(manifest["compiled_chars"], manifest["max_chars"])
        shown = self._rapid("context", "--spec", self.contract(data["run_id"])["spec_id"], "--manifest")
        self.assertEqual(shown.returncode, 0, shown.stderr)
        # `rapid context` compiles for its own mode (general by default), with the same rule.
        self.assertRegex(shown.stdout, r"Budget: \d+ / \d+ chars \(esenciales \d+ × 1\.2\)")


def source(id_, kind, size, priority=None):
    from rapid_os.domain.context import ContextPriority

    return ContextSource(id=id_, kind=kind, content="x" * size, priority=priority or ContextPriority.HIGH)


class EssentialBudgetTests(unittest.TestCase):
    def compile(self, sources, **request):
        return ContextCompiler().compile(ContextRequest(objective="o", mode="feature", **request), sources)

    def test_the_budget_is_the_essential_sources_plus_the_margin(self):
        sources = [source("tech", ContextSourceKind.TECH_STACK, 3000), source("arch", ContextSourceKind.ARCHITECTURE, 400),
                   source("design", ContextSourceKind.DESIGN, 5000)]
        compiled = self.compile(sources, budget_margin=1.2)
        manifest = compiled.manifest
        self.assertGreaterEqual(manifest.essential_chars, 3000)
        self.assertEqual(manifest.max_chars, -(-manifest.essential_chars * 12 // 10))
        selected = {e.source_id for e in manifest.selected}
        self.assertIn("tech", selected)  # essential: required
        self.assertIn("arch", selected)  # fits in the margin
        self.assertNotIn("design", selected)  # does not
        self.assertTrue(next(e for e in manifest.selected if e.source_id == "tech").required)
        # The manifest round-trips with the new fields; one without them (a fixed budget) still loads.
        self.assertEqual(ContextManifest.from_dict(manifest.to_dict()), manifest)
        fixed = self.compile(sources).manifest
        self.assertNotIn("essential_chars", fixed.to_dict())
        self.assertEqual(fixed.max_chars, 24000)

    def test_a_small_project_gets_the_minimum_and_max_chars_still_rules(self):
        small = self.compile([source("tech", ContextSourceKind.TECH_STACK, 10)], budget_margin=1.2).manifest
        self.assertEqual(small.max_chars, MIN_BUDGET_CHARS)
        explicit = self.compile([source("tech", ContextSourceKind.TECH_STACK, 10)], budget_margin=1.2, max_chars=5000)
        self.assertEqual(explicit.manifest.max_chars, 5000)
        self.assertNotIn("essential_chars", explicit.manifest.to_dict())

    def test_essentials_beyond_half_the_window_are_refused(self):
        with self.assertRaises(ContextBudgetExceededError):
            self.compile([source("tech", ContextSourceKind.TECH_STACK, MAX_BUDGET_CHARS + 1)], budget_margin=1.2)

    def test_the_margin_is_checked(self):
        with self.assertRaises(ValueError):
            ContextRequest(budget_margin=0.5)


if __name__ == "__main__":
    unittest.main()
