import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from rapid_os.adapters.agents import DEFAULT_AGENT_REGISTRY, create_default_agent_registry
from rapid_os.domain.agents import (
    generate_agent_contexts,
    generate_antigravity_config,
    generate_claude_config,
    generate_cursor_rules,
    generate_vscode_instructions,
)


REPO_ROOT = Path(__file__).resolve().parents[1]


def workspace_tempdir():
    return tempfile.TemporaryDirectory(dir=REPO_ROOT)


def generate_quietly(func, *args):
    with redirect_stdout(io.StringIO()):
        func(*args)


class AgentAdapterTests(unittest.TestCase):
    def test_default_registry_contains_supported_v2_agents(self):
        registry = create_default_agent_registry()

        self.assertEqual(
            registry.ids(),
            ("cursor", "claude", "antigravity", "vscode", "codex", "opencode", "pi"),
        )

    def test_adapters_declare_output_files_and_metadata(self):
        self.assertEqual(
            DEFAULT_AGENT_REGISTRY.get("cursor").output_files,
            (Path(".cursorrules"),),
        )
        self.assertEqual(
            DEFAULT_AGENT_REGISTRY.get("claude").output_files,
            (Path("CLAUDE.md"),),
        )
        self.assertEqual(
            DEFAULT_AGENT_REGISTRY.get("antigravity").output_files,
            (Path(".agent") / "rules" / "constitution.md",),
        )
        self.assertEqual(
            DEFAULT_AGENT_REGISTRY.get("vscode").output_files,
            (Path("INSTRUCTIONS.md"),),
        )
        self.assertEqual(
            DEFAULT_AGENT_REGISTRY.get("codex").output_files,
            (Path("AGENTS.md"),),
        )
        self.assertIn("activation", DEFAULT_AGENT_REGISTRY.get("cursor").metadata)
        self.assertEqual(
            DEFAULT_AGENT_REGISTRY.get("codex").metadata["scope"],
            "repository",
        )

    def test_legacy_wrappers_render_existing_file_contents(self):
        with workspace_tempdir() as tmp:
            current_dir = Path(tmp)
            context = "project context"

            generate_quietly(generate_cursor_rules, context, current_dir)
            generate_quietly(generate_claude_config, context, current_dir)
            generate_quietly(generate_antigravity_config, context, current_dir)
            generate_quietly(generate_vscode_instructions, context, current_dir)

            self.assertEqual(
                (current_dir / ".cursorrules").read_text(encoding="utf-8"),
                "# RAPID OS - SYSTEM CONTEXT\n"
                "# DO NOT EDIT. Generated automatically.\n\n"
                "project context",
            )
            self.assertEqual(
                (current_dir / "CLAUDE.md").read_text(encoding="utf-8"),
                "# PROJECT MEMORY\n"
                "# SOURCE OF TRUTH FOR AI.\n\n"
                "project context",
            )
            self.assertEqual(
                (current_dir / ".agent" / "rules" / "constitution.md").read_text(
                    encoding="utf-8"
                ),
                "# PROJECT CONSTITUTION\n"
                "# ACTIVATION: ALWAYS_ON\n\n"
                "# IMMUTABLE TRUTH FOR GEMINI AGENTS.\n"
                "project context",
            )
            self.assertEqual(
                (current_dir / "INSTRUCTIONS.md").read_text(encoding="utf-8"),
                "# AI INSTRUCTIONS (COPILOT)\n\n"
                "project context",
            )

    def test_generate_agent_contexts_uses_registered_agents_and_ignores_unknown_tools(self):
        with workspace_tempdir() as tmp:
            current_dir = Path(tmp)

            generate_quietly(
                generate_agent_contexts,
                "project context",
                ["context7", "vscode", "firecrawl", "cursor", "unknown-agent"],
                current_dir,
            )

            self.assertTrue((current_dir / ".cursorrules").exists())
            self.assertTrue((current_dir / "INSTRUCTIONS.md").exists())
            self.assertFalse((current_dir / "CLAUDE.md").exists())
            self.assertFalse(
                (current_dir / ".agent" / "rules" / "constitution.md").exists()
            )
            self.assertFalse((current_dir / "AGENTS.md").exists())

    def test_codex_adapter_renders_exact_agents_md_content(self):
        codex = DEFAULT_AGENT_REGISTRY.get("codex")

        self.assertEqual(
            codex.render("project context"),
            {
                Path("AGENTS.md"): (
                    "# RAPID OS - PROJECT INSTRUCTIONS\n"
                    "# SOURCE OF TRUTH FOR AI AGENTS.\n\n"
                    "project context"
                )
            },
        )

    def test_generate_agent_contexts_writes_codex_agents_md_when_selected(self):
        with workspace_tempdir() as tmp:
            current_dir = Path(tmp)

            generate_quietly(
                generate_agent_contexts,
                "project context",
                ["codex"],
                current_dir,
            )

            self.assertEqual(
                (current_dir / "AGENTS.md").read_text(encoding="utf-8"),
                "# RAPID OS - PROJECT INSTRUCTIONS\n"
                "# SOURCE OF TRUTH FOR AI AGENTS.\n\n"
                "project context",
            )
            self.assertFalse((current_dir / ".cursorrules").exists())
            self.assertFalse((current_dir / "CLAUDE.md").exists())
            self.assertFalse(
                (current_dir / ".agent" / "rules" / "constitution.md").exists()
            )
            self.assertFalse((current_dir / "INSTRUCTIONS.md").exists())

    def test_adapter_activation_keeps_backup_behavior(self):
        with workspace_tempdir() as tmp:
            current_dir = Path(tmp)
            target = current_dir / ".cursorrules"
            target.write_text("old", encoding="utf-8")

            generate_quietly(generate_cursor_rules, "new", current_dir)

            # The backup lives in .rapid-os/backups, not in the project root.
            self.assertEqual(list(current_dir.glob(".cursorrules.*.bak")), [])
            backups = list((current_dir / ".rapid-os" / "backups").glob(".cursorrules.*.bak"))
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_text(encoding="utf-8"), "old")

    def test_regenerating_without_changes_creates_no_backup(self):
        with workspace_tempdir() as tmp:
            current_dir = Path(tmp)
            for _ in range(3):
                generate_quietly(generate_claude_config, "same context", current_dir)

            self.assertTrue((current_dir / "CLAUDE.md").is_file())
            self.assertEqual(list(current_dir.glob("*.bak")), [])
            self.assertEqual(list((current_dir / ".rapid-os").glob("backups/*")), [])

    def test_backups_go_to_rapid_os_backups_and_only_the_latest_five_are_kept(self):
        with workspace_tempdir() as tmp:
            current_dir = Path(tmp)
            for version in range(8):
                generate_quietly(generate_claude_config, f"context {version}", current_dir)

            self.assertEqual(list(current_dir.glob("*.bak")), [])
            backups = sorted((current_dir / ".rapid-os" / "backups").glob("CLAUDE.md.*.bak"))
            self.assertEqual(len(backups), 5)
            contents = sorted(path.read_text(encoding="utf-8") for path in backups)
            # 8 writes leave 7 backups of versions 0..6; the five most recent are 2..6.
            self.assertEqual(
                [text.rsplit("context ", 1)[1] for text in contents], ["2", "3", "4", "5", "6"]
            )
            self.assertIn("context 7", (current_dir / "CLAUDE.md").read_text(encoding="utf-8"))

    def test_nested_agent_files_are_backed_up_by_name_in_the_same_folder(self):
        with workspace_tempdir() as tmp:
            current_dir = Path(tmp)
            generate_quietly(generate_antigravity_config, "one", current_dir)
            generate_quietly(generate_antigravity_config, "two", current_dir)

            self.assertEqual(list((current_dir / ".agent" / "rules").glob("*.bak")), [])
            self.assertEqual(
                len(list((current_dir / ".rapid-os" / "backups").glob("constitution.md.*.bak"))), 1
            )


if __name__ == "__main__":
    unittest.main()
