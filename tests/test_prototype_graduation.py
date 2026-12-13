"""`rapid prototype summary|graduate` and `rapid setup set architecture-style`."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from rapid_os.domain.explore import ExploreSession
from rapid_os.domain.journal import next_entry
from rapid_os.domain.prototype import PrototypeFacts, render_demo, render_graduation
from rapid_os.domain.setup import SetupState
from rapid_os.orchestration.hooks import find_reserved_use
from tests.test_security_baseline import Project


def _entries():
    entries = []
    for kind, text in (("decision", "SQLite"), ("learning", "API lenta"), ("dead-end", "WebSockets"),
                       ("debt", "sin validación"), ("question", "¿escala?")):
        entries.append(next_entry(entries, kind=kind, text=text, created_at="2026-12-08T10:00:00Z", author="person",
                                  files=["app/x.py"], session_id="E001"))
    return tuple(entries)


SESSION = ExploreSession(id="E001", hypothesis="¿X con Y?", started_at="2026-12-08T09:00:00Z",
                         ended_at="2026-12-08T12:00:00Z", outcome="validated", conclusion="Sí, con caché")


class RenderTests(unittest.TestCase):
    def test_no_test_files_and_no_inventory_are_distinct_at_graduation(self):
        from rapid_os.domain.setup import SetupState
        from rapid_os.orchestration.prototype import _missing_for_mvp

        state = SetupState()
        empty = " ".join(_missing_for_mvp(state, []))
        unavailable = " ".join(_missing_for_mvp(state, None))
        self.assertIn("Tests for what the prototype validated", empty)
        self.assertNotIn("Tests for what the prototype validated", unavailable)
        self.assertIn("Test inventory unavailable", unavailable)

    def test_the_demo_tells_hypothesis_outcome_and_every_kind(self):
        facts = PrototypeFacts("demo", (SESSION,), _entries(), commits=("abc1234 primera versión",))
        text = render_demo(facts)
        self.assertEqual(text, render_demo(facts))
        for needle in ("# Demo: demo", "¿X con Y?", "validated", "Sí, con caché", "abc1234 primera versión",
                       "`app/x.py`", "SQLite (N001)", "API lenta", "WebSockets", "sin validación",
                       "Resolve: ¿escala?", "Pay the debt: sin validación"):
            self.assertIn(needle, text)

    def test_graduation_lists_the_open_problems_first_and_proposes_modular(self):
        facts = PrototypeFacts("demo", (SESSION,), _entries(), violations=("RAPID1427 app/domain/a.py:1 importa 'app.api'",),
                               reopened_docs=("business",), missing=("Un comando de test.",))
        text = render_graduation(facts)
        self.assertLess(text.index("Open architecture violations"), text.index("Debt of the prototype"))
        for needle in ("app/domain/a.py", "sin validación", "¿escala?", "Un comando de test.", "`business`",
                       "rapid setup set architecture-style modular", "rapid start refactor"):
            self.assertIn(needle, text)

    def test_the_style_round_trips_and_is_omitted_by_default(self):
        self.assertNotIn("architecture_style", SetupState().to_dict())
        state = SetupState.from_dict({**SetupState().to_dict(), "architecture_style": "layered"})
        self.assertEqual(state.architecture_style, "layered")
        with self.assertRaises(ValueError):
            SetupState.from_dict({**SetupState().to_dict(), "architecture_style": "hexagonal"})


class LeavingThePrototypeTests(unittest.TestCase):
    def test_set_archetype_keeps_the_layers_and_a_prototype_refuses_modular(self):
        from rapid_os.orchestration.setup_apply import SetupApplyError, architecture_style, set_decision
        from tests.test_security_baseline import CATALOG

        prototype = SetupState(archetype="prototype")
        mvp, notes = set_decision(prototype, "archetype", "mvp", CATALOG, ("codex",))
        self.assertEqual((mvp.architecture_style, architecture_style(mvp)), ("layered", "layered"))
        self.assertIn("architecture-style modular", notes[0])
        self.assertEqual(architecture_style(set_decision(SetupState(), "archetype", "mvp", CATALOG, ("codex",))[0]),
                         "modular")
        with self.assertRaises(SetupApplyError) as ctx:
            set_decision(prototype, "architecture-style", "modular", CATALOG, ("codex",))
        self.assertEqual(ctx.exception.code, "RAPID1461")


class ReservedTests(unittest.TestCase):
    def test_the_agent_may_summarize_but_not_graduate_nor_change_the_style(self):
        self.assertIsNone(find_reserved_use("rapid prototype summary --json"))
        self.assertIsNone(find_reserved_use("rapid setup set archetype mvp"))
        self.assertEqual(find_reserved_use("rapid prototype graduate").command, "prototype graduate")
        self.assertEqual(find_reserved_use("rapid setup set architecture-style modular").command,
                         "setup set architecture-style")
        self.assertEqual(
            find_reserved_use("python -c \"import rapid_os.cli.main as m; m.main(['prototype', 'graduate'])\"").command,
            "prototype graduate",
        )


class GraduationProjectTests(Project):
    def setUp(self):
        super().setUp()
        self.env["RAPID_HARNESS"] = "claude"
        # Graduating seals the journal with this user's signing key: never with the real one of the machine.
        self.home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        self.env.update(HOME=str(self.home), USERPROFILE=str(self.home))
        self.finish("python-api", archetype="prototype", ai="no")
        self.git("init", "-q")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "t")
        self.git("add", "-A")
        self.git("commit", "-qm", "init")

    def tty(self, *args, answers=("s",)):
        """`rapid <args>` with a faked interactive terminal and no agent in the process tree."""
        code = (
            "import sys, unittest.mock as mock, rapid_os.cli.main as m; "
            f"sys.argv = ['rapid'] + {list(args)!r}; "
            "mock.patch('sys.stdin.isatty', return_value=True).start(); "
            "mock.patch('rapid_os.orchestration.lifecycle.stdin_is_windows_nul', return_value=False).start(); "
            "mock.patch('rapid_os.orchestration.lifecycle.read_ancestry', "
            "return_value=__import__('rapid_os.core.ancestry', fromlist=['x']).AncestryResult(())).start(); "
            f"mock.patch('builtins.input', side_effect={list(answers)!r}).start(); "
            "sys.exit(m.main())"
        )
        return subprocess.run([sys.executable, "-c", code], cwd=self.root, capture_output=True, text=True,
                              encoding="utf-8", env=self.env)

    def ok(self, *args):
        result = self.rapid(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def setup_state(self):
        return json.loads((self.root / ".rapid-os" / "setup.json").read_text(encoding="utf-8"))

    def rule(self):
        data = json.loads((self.standards / "architecture.json").read_text(encoding="utf-8"))
        return data["rules"][0] if "rules" in data else data

    def explore_and_note(self):
        self.ok("explore", "start", "¿X con Y?", "--timebox", "2h")
        (self.root / "app").mkdir(exist_ok=True)
        (self.root / "app" / "main.py").write_text("print('hola')\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", "main")
        self.ok("note", "decision", "usar SQLite")
        self.ok("note", "debt", "sin validación de entrada")

    def test_summary_writes_demo_md(self):
        self.explore_and_note()
        summary = json.loads(self.ok("prototype", "summary", "--json").stdout)
        self.assertEqual(summary["file"], "DEMO.md")
        self.assertEqual(summary["notes"], 2)
        self.assertTrue(any("main" in c for c in summary["commits"]))
        demo = (self.root / "DEMO.md").read_text(encoding="utf-8")
        self.assertIn("usar SQLite", demo)
        self.assertIn("in progress", demo)
        unknown = self.rapid("prototype", "summary", "--session", "E009")
        self.assertEqual(unknown.returncode, 1)
        self.assertIn("RAPID1460", unknown.stderr)
        outside = self.rapid("prototype", "summary", "--out", "../fuera.md")
        self.assertEqual(outside.returncode, 1)
        self.assertIn("RAPID1413", outside.stderr)

    def test_graduate_is_for_a_person_and_never_with_an_active_session(self):
        refused = self.rapid("prototype", "graduate")
        self.assertEqual(refused.returncode, 1)
        self.assertIn("RAPID1310", refused.stderr)
        self.explore_and_note()
        active = self.tty("prototype", "graduate")
        self.assertEqual(active.returncode, 1)
        self.assertIn("RAPID1460", active.stderr)
        no = self.tty("prototype", "graduate", answers=("n",))
        self.assertIn("Nothing changed", no.stdout)
        self.assertEqual(self.setup_state()["archetype"], "prototype")

    @unittest.skipIf(shutil.which("ssh-keygen") is None, "ssh-keygen (OpenSSH) is not available")
    def test_graduate_seals_the_journal_when_signing_is_set_up(self):
        from rapid_os.adapters import ssh_signing
        from rapid_os.domain.signing import allowed_signers_line, parse_public_key

        key = self.home / ".ssh" / "id_ed25519"
        key.parent.mkdir(parents=True)
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "t", "-f", str(key)],
                       check=True, capture_output=True)
        ssh_signing.save_signing_config(ssh_signing.SigningConfig(key, "lab@example.com"), self.home)
        public = parse_public_key(key.with_name("id_ed25519.pub").read_text(encoding="utf-8"))
        (self.root / ".rapid-os" / "allowed_signers").write_text(
            allowed_signers_line("lab@example.com", public) + "\n", encoding="utf-8")
        self.explore_and_note()
        self.ok("explore", "end", "--outcome", "validated", "--conclusion", "funciona")
        result = self.tty("prototype", "graduate")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Journal sealed up to", result.stdout)
        notes = json.loads(self.ok("note", "list", "--json").stdout)["entries"]
        seal = json.loads((self.root / ".rapid-os" / "journal" / "seals.jsonl").read_text(encoding="utf-8"))
        self.assertEqual((seal["entry_id"], seal["reason"]), (notes[-1]["id"], "prototype graduate"))
        codes = {d["code"] for d in json.loads(self.rapid("validate", "--json").stdout)["diagnostics"]}
        self.assertNotIn("RAPID1465", codes)

    def test_graduate_moves_to_mvp_and_keeps_the_layers_as_a_gate(self):
        self.explore_and_note()
        (self.root / "test_stock.py").write_text("def test_stock(): assert True")
        (self.root / "conftest.py").write_text("# fixture")
        self.ok("explore", "end", "--outcome", "validated", "--conclusion", "funciona")
        result = self.tty("prototype", "graduate")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("The journal is not sealed", result.stdout)

        state = self.setup_state()
        self.assertEqual((state["archetype"], state["architecture_style"], state["finished"]), ("mvp", "layered", False))
        self.assertEqual(state["docs"]["business"]["status"], "pending")
        self.assertEqual(self.rule()["layout"], "layered")
        self.assertNotIn("PROTOTYPE", (self.standards / "coding-rules.md").read_text(encoding="utf-8"))
        self.assertIn("ASVS 5.0.0 level L1", self.security())
        self.assertTrue(any((self.root / ".rapid-os" / "backups").iterdir()))
        graduation = (self.root / "GRADUATION.md").read_text(encoding="utf-8")
        self.assertIn("sin validación de entrada", graduation)
        self.assertIn("Inherited test files", graduation)
        self.assertIn("`test_stock.py`", graduation)
        self.assertNotIn("`conftest.py`", graduation)
        self.assertNotIn("Tests for what the prototype validated", graduation)
        self.assertIn("Testing history", graduation)
        self.assertIn("`business`", graduation)
        notes = json.loads(self.ok("note", "list", "--kind", "decision", "--json").stdout)["entries"]
        self.assertIn("moves to mvp", notes[-1]["text"])

        # The onboarding asks for the documents again; skipped, `finish` keeps the layered rule.
        for doc in ("business", "data-model", "architecture", "deployment"):
            self.ok("setup", "doc", doc, "--skip")
        self.ok("setup", "finish")
        self.assertEqual(self.rule()["layout"], "layered")
        codes = {d["code"] for d in json.loads(self.rapid("doctor", "--json").stdout)["diagnostics"]}
        self.assertIn("RAPID1462", codes)
        start = self.rapid("start", "feature", "x")
        self.assertNotIn("RAPID1461", start.stderr)
        again = self.tty("prototype", "graduate")
        self.assertEqual(again.returncode, 1)
        self.assertIn("not a prototype", again.stderr)

        # The person migrates to the modular monolith.
        refused = self.rapid("setup", "set", "architecture-style", "modular")
        self.assertEqual(refused.returncode, 1)
        self.assertIn("RAPID1310", refused.stderr + refused.stdout)
        modular = self.tty("setup", "set", "architecture-style", "modular")
        self.assertEqual(modular.returncode, 0, modular.stderr)
        self.assertNotIn("layout", self.rule())
        self.assertTrue(list(self.standards.glob("architecture.json*.bak")) or
                        any(p.name.startswith("architecture.json") for p in self.standards.iterdir() if p.suffix == ".bak"))
        self.assertEqual(self.setup_state()["architecture_style"], "modular")
        self.assertIn("rapid start refactor", modular.stderr + modular.stdout)
        codes = {d["code"] for d in json.loads(self.rapid("doctor", "--json").stdout)["diagnostics"]}
        self.assertNotIn("RAPID1462", codes)

    def test_after_an_exploration_only_graduate_leaves_the_prototype(self):
        """3.6.1: `setup set archetype mvp` skipped GRADUATION.md, the reopened documents and the person."""
        self.explore_and_note()
        self.ok("explore", "end", "--outcome", "validated", "--conclusion", "funciona")
        for target in ("mvp", "corporate"):
            refused = self.rapid("setup", "set", "archetype", target)
            self.assertEqual(refused.returncode, 1)
            self.assertIn("RAPID1461", refused.stderr + refused.stdout)
            self.assertIn("rapid prototype graduate", refused.stderr + refused.stdout)
            refused = self.tty("setup", "set", "archetype", target)
            self.assertEqual(refused.returncode, 1)
            self.assertIn("RAPID1461", refused.stderr + refused.stdout)
        self.assertEqual(self.setup_state()["archetype"], "prototype")
        self.assertFalse((self.root / "GRADUATION.md").exists())
        self.ok("setup", "set", "archetype", "prototype")  # the same archetype is no change
        init = self.rapid("init", "--yes", "--archetype", "mvp", "--stack", "python-api", "--agents", "2")
        self.assertEqual(init.returncode, 1)
        self.assertIn("RAPID1461", init.stdout + init.stderr)
        self.assertEqual(self.setup_state()["archetype"], "prototype")

    def test_before_any_exploration_the_archetype_can_still_be_corrected(self):
        result = self.ok("setup", "set", "archetype", "mvp")
        self.assertNotIn("RAPID1461", result.stderr)
        self.assertEqual(self.setup_state()["archetype"], "mvp")

    def test_a_prototype_stays_layered(self):
        result = self.tty("setup", "set", "architecture-style", "modular")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("RAPID1461", result.stderr + result.stdout)
        self.assertEqual(self.rule()["layout"], "layered")


class EnteringThePrototypeTests(Project):
    """3.6.1: turning a governed project into a prototype drops the human approvals: only the person does it."""

    tty = GraduationProjectTests.tty
    ok = GraduationProjectTests.ok
    setup_state = GraduationProjectTests.setup_state

    def setUp(self):
        super().setUp()
        self.env["RAPID_HARNESS"] = "claude"
        self.finish("python-api", archetype="mvp", ai="no")

    def test_an_agent_cannot_turn_a_governed_project_into_a_prototype(self):
        for start in ("mvp", "corporate"):
            if start == "corporate":
                self.tty("setup", "set", "archetype", "corporate")
                self.assertEqual(self.setup_state()["archetype"], "corporate")
            refused = self.rapid("setup", "set", "archetype", "prototype")
            self.assertEqual(refused.returncode, 1)
            self.assertIn("RAPID1310", refused.stderr + refused.stdout)
            self.assertEqual(self.setup_state()["archetype"], start)
        allowed = self.tty("setup", "set", "archetype", "prototype")
        self.assertEqual(allowed.returncode, 0, allowed.stderr)
        self.assertEqual(self.setup_state()["archetype"], "prototype")

    def test_moving_between_mvp_and_corporate_does_not_change(self):
        self.ok("setup", "set", "archetype", "corporate")
        self.ok("setup", "set", "archetype", "mvp")
        self.assertEqual(self.setup_state()["archetype"], "mvp")

    def test_rapid_init_over_the_project_follows_the_same_rule(self):
        refused = self.rapid("init", "--yes", "--archetype", "prototype", "--stack", "python-api",
                             "--topology", "fullstack-separated", "--agents", "2")
        self.assertEqual(refused.returncode, 1)
        self.assertIn("RAPID1310", refused.stdout + refused.stderr)
        self.assertEqual(self.setup_state()["archetype"], "mvp")

    def test_the_first_onboarding_may_choose_prototype(self):
        fresh = Project()
        fresh.setUp()
        self.addCleanup(fresh.tearDown)
        fresh.write_decisions("python-api", "fullstack-separated", "mvp", "no")
        result = fresh.rapid("setup", "set", "archetype", "prototype")
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
