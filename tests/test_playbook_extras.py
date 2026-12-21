"""The engineering modes guide the agent with CodeGraph and ponytail only when the project uses them.

A playbook's `extras` holds, per extra, text that `load_playbook` appends to an action's instructions when the
project lists that extra in `.rapid-os/config.json` (`rapid extras use`). Without extras the instructions are the
playbook's own, unchanged."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from rapid_os.adapters.extras import EXTRAS
from rapid_os.orchestration.actions import ActionKind
from rapid_os.orchestration.lifecycle import execute_next
from rapid_os.orchestration.playbooks import PlaybookError, load_playbook

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"
MODES = ("feature", "bugfix", "refactor", "hardening", "research", "deploy")


def raw(mode: str) -> dict:
    return json.loads((TEMPLATES / "modes" / f"{mode}.json").read_text(encoding="utf-8"))


class PlaybookExtrasTests(unittest.TestCase):
    def test_every_mode_names_only_known_extras_and_action_kinds(self):
        for mode in MODES:
            with self.subTest(mode=mode):
                extras = raw(mode).get("extras", {})
                for name in EXTRAS:
                    self.assertIn(name, extras)
                    playbook = load_playbook(mode, templates_dir=TEMPLATES, extras=(name,))
                    for action in (ActionKind.AUTHOR_SPEC, ActionKind.IMPLEMENT_TASK):
                        self.assertIn(name, playbook.get_instruction(action).lower())
                self.assertLessEqual(set(extras), set(EXTRAS))
                for by_kind in extras.values():
                    for kind in by_kind:
                        ActionKind.coerce(kind)

    def test_without_extras_the_instructions_are_the_playbooks_own(self):
        for mode in MODES:
            with self.subTest(mode=mode):
                self.assertEqual(load_playbook(mode, templates_dir=TEMPLATES).instructions, raw(mode)["instructions"])

    def test_each_extra_appends_only_its_own_text(self):
        base = raw("hardening")["instructions"]["implement_task"]
        with_codegraph = load_playbook("hardening", templates_dir=TEMPLATES, extras=("codegraph",))
        implement = with_codegraph.get_instruction(ActionKind.IMPLEMENT_TASK)
        self.assertTrue(implement.startswith(base))
        self.assertIn("codegraph_explore", implement)
        self.assertNotIn("ponytail", implement)
        both = load_playbook("hardening", templates_dir=TEMPLATES, extras=("ponytail", "codegraph"))
        self.assertIn("ponytail-review", both.get_instruction(ActionKind.IMPLEMENT_TASK))
        self.assertIn("codegraph_explore", both.get_instruction(ActionKind.AUTHOR_SPEC))
        # Actions without extras text keep their instructions.
        self.assertEqual(both.get_instruction(ActionKind.FINISH), raw("hardening")["instructions"]["finish"])

    def test_hardening_never_trades_a_control_for_a_smaller_diff(self):
        text = raw("hardening")["extras"]["ponytail"]["implement_task"]
        self.assertIn("never remove or simplify a validation", text)

    def test_the_worktree_has_no_index_and_that_is_expected(self):
        for mode in MODES:
            with self.subTest(mode=mode):
                text = raw(mode)["extras"]["codegraph"]["implement_task"]
                self.assertIn("worktree", text)
                self.assertIn("projectPath", text)
        rule = (TEMPLATES / "extras" / "codegraph" / "rules.md").read_text(encoding="utf-8")
        self.assertIn("isolated worktree", rule)

    def test_malformed_extras_are_refused(self):
        playbook = raw("feature")
        cases = (
            ["codegraph"],
            {"codegraph": "texto"},
            {"codegraph": {"implement_task": 1}},
            {"codegraph": {"no_such_action": "texto"}},
        )
        for extras in cases:
            with self.subTest(extras=extras), tempfile.TemporaryDirectory() as tmp:
                (Path(tmp) / "modes").mkdir()
                (Path(tmp) / "modes" / "feature.json").write_text(
                    json.dumps({**playbook, "extras": extras}), encoding="utf-8")
                with self.assertRaises(PlaybookError):
                    load_playbook("feature", templates_dir=Path(tmp))


class ProjectExtrasReachTheActionTests(unittest.TestCase):
    def test_explore_has_conditional_guidance_before_and_during_an_experiment(self):
        from rapid_os.orchestration.explore import explore_view
        from rapid_os.domain.explore import ExploreSession
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rapid_dir = root / ".rapid-os"
            rapid_dir.mkdir()
            cfg = rapid_dir / "config.json"
            for selected in ([], ["ponytail"], ["codegraph"], list(EXTRAS)):
                cfg.write_text(json.dumps({"extras": selected}), encoding="utf-8")
                for active in (None, ExploreSession(id="E1", hypothesis="Try a prototype", started_at="2026-10-01T00:00:00Z")):
                    with patch("rapid_os.orchestration.explore.active_session", return_value=active):
                        view = explore_view(root, rapid_dir)
                    for text in (view.to_dict()["action"]["instructions"], " ".join(view.lines())):
                        for name in EXTRAS:
                            self.assertEqual(name in text.lower(), name in selected, text)
    def _next(self, config: dict) -> str:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rapid_dir = root / ".rapid-os"
            rapid_dir.mkdir()
            (rapid_dir / "config.json").write_text(json.dumps(config), encoding="utf-8")
            _code, action = execute_next(root, rapid_dir, templates_dir=TEMPLATES)
            self.assertEqual(action.kind, ActionKind.AUTHOR_SPEC)
            return action.instructions

    def test_a_project_that_uses_codegraph_gets_its_instructions(self):
        self.assertIn("codegraph_explore", self._next({"extras": ["codegraph"]}))

    def test_a_project_without_extras_gets_none(self):
        instructions = self._next({})
        self.assertNotIn("codegraph", instructions.lower())
        self.assertNotIn("ponytail", instructions)


if __name__ == "__main__":
    unittest.main()
