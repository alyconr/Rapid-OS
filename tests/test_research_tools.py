"""The research MCP servers in `rapid setup` (`research-tools`) and `rapid mcp` for several editors at once."""

import argparse
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from rapid_os.cli import main as cli_main
from rapid_os.domain.setup import SetupActionKind, SetupState, SetupStateError
from rapid_os.orchestration.setup_apply import SetupApplyError, set_decision
from tests.test_setup import AGENT_IDS, CATALOG, FULL_STATE, next_action, run_rapid

REPO = Path(__file__).resolve().parent.parent


class ResearchToolsDecisionTests(unittest.TestCase):
    def set(self, state, value):
        return set_decision(state, "research-tools", value, CATALOG, AGENT_IDS)[0]

    def test_the_values_it_takes(self):
        self.assertEqual(self.set(FULL_STATE, "context7").research_tools, ("context7",))
        self.assertEqual(self.set(FULL_STATE, " Firecrawl , context7,firecrawl").research_tools, ("firecrawl", "context7"))
        self.assertEqual(self.set(FULL_STATE, "none").research_tools, ())
        for wrong in ("tavily", "context7,tavily", " , "):
            with self.subTest(value=wrong), self.assertRaises(SetupApplyError) as caught:
                self.set(FULL_STATE, wrong)
            self.assertEqual(caught.exception.code, "RAPID1413")

    def test_the_state_round_trips_and_omits_the_field_while_unanswered(self):
        self.assertNotIn("research_tools", FULL_STATE.to_dict())
        for tools in ((), ("context7", "firecrawl")):
            state = replace(FULL_STATE, research_tools=tools)
            self.assertEqual(state.to_dict()["research_tools"], list(tools))
            self.assertEqual(SetupState.from_dict(state.to_dict()).research_tools, tools)
        broken = {**FULL_STATE.to_dict(), "research_tools": ["tavily"]}
        with self.assertRaises(SetupStateError):
            SetupState.from_dict(broken)

    def test_it_is_offered_with_the_agents_and_at_finish_and_never_blocks(self):
        asking = replace(FULL_STATE, agents=())
        action = next_action(asking)
        self.assertEqual(action.kind, SetupActionKind.CHOOSE_AGENTS)
        offer = action.payload["research_tools"]
        self.assertEqual([o["id"] for o in offer["options"]], ["context7", "firecrawl"])
        self.assertEqual(offer["command"], ["rapid", "setup", "set", "research-tools", "<id,id|none>"])

        finish = next_action(FULL_STATE)
        self.assertEqual(finish.kind, SetupActionKind.FINISH)  # unanswered: finish is not blocked
        self.assertIn("research_tools", finish.payload)

        answered = replace(FULL_STATE, research_tools=())
        self.assertNotIn("research_tools", next_action(answered).payload)
        self.assertNotIn("research_tools", next_action(replace(answered, agents=())).payload)


class ResearchToolsCliTests(unittest.TestCase):
    def tools(self, project):
        return json.loads((project / ".rapid-os" / "config.json").read_text(encoding="utf-8"))["tools"]

    def onboard(self, project, agents, research=None):
        decisions = [
            ("stack", "generic"), ("topology", "fullstack-baas"), ("archetype", "mvp"), ("ai", "no"),
            ("agents", agents), ("test-command", "none"), ("services", "none"),
        ]
        if research is not None:
            decisions.append(("research-tools", research))
        for key, value in decisions:
            result = run_rapid(project, "setup", "set", key, value)
            self.assertEqual(result.returncode, 0, result.stderr)
        for doc in ("brief", "business", "data-model", "architecture", "deployment"):
            self.assertEqual(run_rapid(project, "setup", "doc", doc, "--skip").returncode, 0)
        finished = run_rapid(project, "setup", "finish")
        self.assertEqual(finished.returncode, 0, finished.stderr)

    def test_the_answer_goes_into_the_config_and_a_later_one_replaces_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            self.onboard(project, "claude", research="context7,firecrawl")
            self.assertEqual(self.tools(project), ["claude", "context7", "firecrawl"])

            # After the onboarding the answer takes effect at once and the onboarding stays finished.
            self.assertEqual(run_rapid(project, "setup", "set", "research-tools", "none").returncode, 0)
            self.assertEqual(self.tools(project), ["claude"])
            self.assertEqual(run_rapid(project, "setup", "set", "research-tools", "firecrawl").returncode, 0)
            self.assertEqual(self.tools(project), ["claude", "firecrawl"])
            show = json.loads(run_rapid(project, "setup", "show", "--json").stdout)["state"]
            self.assertEqual((show["research_tools"], show["finished"]), (["firecrawl"], True))

            wrong = run_rapid(project, "setup", "set", "research-tools", "tavily")
            self.assertNotEqual(wrong.returncode, 0)
            self.assertIn("RAPID1413", wrong.stderr + wrong.stdout)

    def test_an_onboarding_without_the_answer_finishes_and_keeps_the_tools_it_had(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            (project / ".rapid-os").mkdir()
            (project / ".rapid-os" / "config.json").write_text(json.dumps({"tools": ["context7"]}), encoding="utf-8")
            self.onboard(project, "cursor")
            self.assertEqual(self.tools(project), ["cursor", "context7"])
            # The state derived from that config counts context7 as the answer already given.
            state = json.loads((project / ".rapid-os" / "setup.json").read_text(encoding="utf-8"))
            self.assertEqual(state["research_tools"], ["context7"])

    def test_an_onboarding_that_never_answers_finishes_without_the_field(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            self.onboard(project, "cursor")
            self.assertEqual(self.tools(project), ["cursor"])
            state = json.loads((project / ".rapid-os" / "setup.json").read_text(encoding="utf-8"))
            self.assertNotIn("research_tools", state)


class McpSeveralEditorsTests(unittest.TestCase):
    def project(self, tmp, tools):
        current = Path(tmp) / "project"
        rapid_dir = current / ".rapid-os"
        (rapid_dir / "standards").mkdir(parents=True)
        (rapid_dir / "standards" / "topology.md").write_text("Database: PostgreSQL", encoding="utf-8")
        (rapid_dir / "config.json").write_text(json.dumps({"tools": tools}), encoding="utf-8")
        return current, rapid_dir

    def run_mcp(self, current, rapid_dir, ide, scope=None):
        out, err = io.StringIO(), io.StringIO()
        with patch.object(cli_main, "CURRENT_DIR", current), patch.object(
            cli_main, "PROJECT_RAPID_DIR", rapid_dir
        ), patch.object(cli_main, "CONFIG_FILE", rapid_dir / "config.json"), patch.object(
            cli_main, "TEMPLATES_DIR", REPO / "templates"
        ), patch("builtins.input", side_effect=AssertionError("asked a question")), redirect_stdout(
            out
        ), redirect_stderr(err):
            code = cli_main.generate_mcp_config(argparse.Namespace(ide=ide, scope=scope))
        return code, out.getvalue() + err.getvalue()

    def servers(self, path, key="mcpServers"):
        return set(json.loads(path.read_text(encoding="utf-8"))[key])

    def test_a_list_writes_each_editor_in_its_format_without_asking(self):
        with tempfile.TemporaryDirectory() as tmp:
            current, rapid_dir = self.project(tmp, ["claude", "context7"])
            code, output = self.run_mcp(current, rapid_dir, "claude, cursor,vscode,claude")
            self.assertIsNone(code, output)
            expected = {"filesystem", "postgres", "context7"}
            self.assertEqual(self.servers(current / ".mcp.json"), expected)
            self.assertEqual(self.servers(current / ".cursor" / "mcp.json"), expected)
            self.assertEqual(self.servers(current / ".vscode" / "mcp.json", "servers"), expected)
            self.assertIn("(cursor, project)", output)

    def test_all_takes_the_agents_of_the_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            current, rapid_dir = self.project(tmp, ["codex", "cursor", "firecrawl"])
            code, output = self.run_mcp(current, rapid_dir, "all")
            self.assertIsNone(code, output)
            self.assertEqual(self.servers(current / ".cursor" / "mcp.json"), {"filesystem", "postgres", "firecrawl"})
            self.assertIn("[mcp_servers.firecrawl]", (current / ".codex" / "config.toml").read_text(encoding="utf-8"))
            self.assertFalse((current / ".mcp.json").exists())

    def test_all_without_agents_and_an_unknown_editor_write_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            current, rapid_dir = self.project(tmp, ["context7"])
            for ide in ("all", "claude,zed"):
                with self.subTest(ide=ide):
                    code, output = self.run_mcp(current, rapid_dir, ide)
                    self.assertEqual(code, 1)
                    self.assertIn("RAPID1413", output)
            self.assertFalse((current / ".mcp.json").exists())

    def test_an_editor_that_cannot_take_the_scope_fails_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            current, rapid_dir = self.project(tmp, [])
            # Antigravity only has a global file: with --scope project it fails, and Claude is written all the same.
            code, output = self.run_mcp(current, rapid_dir, "antigravity,claude", scope="project")
            self.assertEqual(code, 1)
            self.assertIn("antigravity:", output)
            self.assertEqual(self.servers(current / ".mcp.json"), {"filesystem", "postgres"})

    def test_the_command_exits_1_when_an_editor_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            current, _ = self.project(tmp, ["context7"])
            result = run_rapid(current, "mcp", "--ide", "all")
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("RAPID1413", result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
