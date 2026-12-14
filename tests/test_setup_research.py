"""H-37: the dated catalog and `rapid setup research`, what the agent checked online before deciding."""

import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from rapid_os.domain.catalog import CatalogError, _checked, checked_date, load_catalog, stack_claims
from rapid_os.domain.data_access import DATA_ACCESS_INSTRUCTION
from rapid_os.orchestration.setup_conductor import _choose_services, verify_payload
from rapid_os.domain.setup import (
    DataAccessChoice,
    ResearchRecord,
    ServiceChoice,
    SetupState,
    SetupStateError,
    StackChoice,
    merge_research,
)
from rapid_os.orchestration import setup_apply as apply
from tests.test_setup_writes import FILES, SetupWriteBase, decide_everything, rapid

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"
CATALOG = load_catalog(TEMPLATES)
TODAY = date(2026, 12, 7)
SOURCE = "https://fastapi.tiangolo.com/release-notes/"


def state(**extra):
    return SetupState(
        stacks={"backend": StackChoice("python-fastapi", "catalog"), "frontend": StackChoice("react-vite", "catalog")},
        topology="fullstack-separated",
        services=(ServiceChoice("database", "postgresql", "now"),),
        data_access={"backend": DataAccessChoice("sqlalchemy-async")},
        **extra,
    )


def record(**overrides):
    values = dict(subject="stack", option_id="python-fastapi", source=SOURCE, checked="2026-12-01",
                  result="matches", today=TODAY)
    values.update(overrides)
    return apply.record_research(state(), CATALOG, **values)


class DatedCatalogTests(unittest.TestCase):
    def test_every_catalog_stack_says_when_it_was_checked(self):
        for stack_id, entry in CATALOG.stacks.items():
            with self.subTest(stack=stack_id):
                if stack_id == "generic":
                    self.assertEqual(entry.checked, "")  # no version claims to check
                else:
                    self.assertIsNotNone(checked_date(entry.checked), entry.checked)

    def test_checked_must_be_a_real_past_date(self):
        self.assertEqual(checked_date("2026-12-07", today=TODAY), "2026-12-07")
        for value in ("2026-12-08", "2026-02-30", "07/12/2026", "", None, 20261207):
            with self.subTest(value=value):
                self.assertIsNone(checked_date(value, today=TODAY))

    def test_a_component_stack_without_checked_fails_to_load(self):
        with self.assertRaises(CatalogError) as raised:
            _checked(Path("x.json"), {"id": "x"}, required=True)
        self.assertIn("checked", str(raised.exception))
        self.assertEqual(_checked(Path("x.json"), {"id": "x"}, required=False), "")


class VerifyPayloadTests(unittest.TestCase):
    def test_every_catalog_stack_but_generic_has_claims_to_check(self):
        for stack_id, entry in CATALOG.stacks.items():
            with self.subTest(stack=stack_id):
                self.assertEqual(bool(entry.claims), stack_id != "generic")
                self.assertFalse(any("{" in claim for claim in entry.claims))  # no template placeholder

    def test_claims_are_the_version_lines_of_the_markdown(self):
        with tempfile.TemporaryDirectory() as tmp:
            markdown = Path(tmp) / "x.md"
            markdown.write_text(
                "# X\n- **Runtime:** Go 1.27.\n- **Linting:** golangci-lint.\n- **Testing:** go test.\n",
                encoding="utf-8",
            )
            self.assertEqual(stack_claims(markdown), ("Runtime: Go 1.27.", "Testing: go test."))
            self.assertEqual(stack_claims(Path(tmp) / "missing.md"), ())

    def test_each_choice_says_how_to_record_the_check(self):
        self.assertEqual(
            verify_payload("stack", "backend")["command"],
            ["rapid", "setup", "research", "<id>", "--source", "<https-url>", "--date", "<YYYY-MM-DD>",
             "--result", "<matches|differs>", "--component", "backend"],
        )
        services = _choose_services(SetupState(stacks={"backend": StackChoice("go", "catalog")}), CATALOG).payload
        self.assertEqual(services["verify"]["command"][-2:], ["--subject", "service"])
        self.assertTrue(all(item["sources"] for item in services["catalog"]))
        self.assertIn("verify.command", services["instruction"])
        self.assertIn("verify.command", DATA_ACCESS_INSTRUCTION)
        self.assertEqual(verify_payload("data_access", "backend")["command"][-4:],
                         ["--subject", "data_access", "--component", "backend"])


class ResearchRecordTests(unittest.TestCase):
    def test_a_record_is_kept_without_changing_any_decision(self):
        before = state()
        after = record()
        self.assertEqual(after.research[0].key, ("stack", "python-fastapi", ""))
        self.assertEqual(after.stacks, before.stacks)
        self.assertEqual(after.services, before.services)
        self.assertEqual(after.finished, before.finished)

    def test_invalid_records_are_rapid1413(self):
        cases = {
            "https": dict(source="http://fastapi.tiangolo.com"),
            "future": dict(checked="2026-12-08"),
            "YYYY-MM-DD": dict(checked="7-12-2026"),
            "real date": dict(checked="2026-02-30"),
            "needs a note": dict(result="differs"),
            "result": dict(result="maybe"),
            "catalog": dict(option_id="no-such-stack"),
            "subject": dict(subject="framework"),
            "component": dict(component="unknown_component"),
        }
        for label, overrides in cases.items():
            with self.subTest(label), self.assertRaises(apply.SetupApplyError) as raised:
                record(**overrides)
            self.assertEqual(raised.exception.code, "RAPID1413")

    def test_services_and_data_access_options_are_checked_against_the_catalog(self):
        self.assertTrue(record(subject="service", option_id="postgresql").research)
        self.assertTrue(record(subject="data_access", option_id="sqlalchemy-async", component="backend").research)
        with self.assertRaises(apply.SetupApplyError):
            record(subject="service", option_id="python-fastapi")

    def test_a_second_record_of_the_same_option_replaces_the_first(self):
        first = ResearchRecord("stack", "go", SOURCE, "2026-12-01", "matches")
        second = ResearchRecord("stack", "go", SOURCE, "2026-12-05", "differs", note="Go 1.28 salió.")
        other = ResearchRecord("stack", "go", SOURCE, "2026-12-05", "matches", component="backend")
        merged = merge_research(merge_research((first,), other), second)
        self.assertCountEqual(merged, (second, other))


class ResearchStateTests(unittest.TestCase):
    def test_an_old_setup_json_without_research_loads(self):
        data = state().to_dict()
        self.assertNotIn("research", data)
        self.assertEqual(SetupState.from_dict(data).research, ())

    def test_research_round_trips(self):
        researched = record(result="differs", note="FastAPI 0.130 es la actual.", component="backend")
        data = json.loads(json.dumps(researched.to_dict()))
        self.assertEqual(SetupState.from_dict(data), researched)

    def test_an_invalid_record_in_setup_json_is_rapid1406(self):
        data = state().to_dict()
        data["research"] = [{"subject": "stack", "id": "go", "source": "ftp://x", "checked": "2026-12-01",
                             "result": "matches"}]
        with self.assertRaises(SetupStateError) as raised:
            SetupState.from_dict(data)
        self.assertEqual(raised.exception.code, "RAPID1406")

    def test_unverified_lists_every_decision_without_a_record(self):
        self.assertEqual(
            apply.unverified_decisions(state()),
            [
                {"subject": "stack", "id": "python-fastapi", "component": "backend"},
                {"subject": "stack", "id": "react-vite", "component": "frontend"},
                {"subject": "service", "id": "postgresql"},
                {"subject": "data_access", "id": "sqlalchemy-async", "component": "backend"},
            ],
        )
        # A record without a component covers the option wherever it was decided.
        self.assertNotIn("python-fastapi", [item["id"] for item in apply.unverified_decisions(record())])


class VerificationSectionTests(unittest.TestCase):
    def test_tech_stack_says_what_was_checked_and_what_was_not(self):
        researched = apply.record_research(
            record(), CATALOG, subject="stack", option_id="react-vite", source="https://react.dev/versions",
            checked="2026-12-02", result="differs", note="React 19.3 es la actual.", today=TODAY,
        )
        section = apply.render_research_section(researched, CATALOG)
        self.assertTrue(section.startswith("## Verification\n"))
        self.assertIn(f"- `python-fastapi` (backend), stack: matches its official source (2026-12-01, {SOURCE}).",
                      section)
        self.assertIn("- `react-vite` (frontend), stack: differs from its official source (2026-12-02, "
                      "https://react.dev/versions): React 19.3 es la actual.", section)
        self.assertIn("- `postgresql`, service: not verified.", section)
        checked = CATALOG.entry("python-fastapi").checked
        self.assertIn(f"stack: not verified (catalog reviewed on {checked}).", apply.render_research_section(state(), CATALOG))

    def test_refresh_rewrites_only_the_section(self):
        with tempfile.TemporaryDirectory() as tmp:
            rapid_dir = Path(tmp)
            target = rapid_dir / "standards" / "tech-stack.md"
            target.parent.mkdir()
            mine = "# MI STACK\n- **Runtime:** editado por mí.\n"
            target.write_text(mine, encoding="utf-8")
            # Nothing checked and no section: the person's file is not touched.
            self.assertFalse(apply.refresh_research_section(rapid_dir, state(), CATALOG))
            self.assertEqual(target.read_text(encoding="utf-8"), mine)
            self.assertTrue(apply.refresh_research_section(rapid_dir, record(), CATALOG))
            first = target.read_text(encoding="utf-8")
            self.assertTrue(first.startswith(mine))
            self.assertEqual(first.count("## Verification"), 1)
            target.write_text(first + "\n## Notas\nmías\n", encoding="utf-8")
            later = record(result="differs", note="Cambió.", checked="2026-12-06")
            self.assertTrue(apply.refresh_research_section(rapid_dir, later, CATALOG))
            text = target.read_text(encoding="utf-8")
            self.assertEqual(text.count("## Verification"), 1)
            self.assertIn("differs from its official source (2026-12-06", text)
            self.assertIn("## Notas\nmías", text)
            self.assertTrue(text.startswith(mine))
            self.assertFalse(apply.refresh_research_section(rapid_dir, later, CATALOG))  # idempotent

    def test_refresh_replaces_the_spanish_section_of_an_older_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            rapid_dir = Path(tmp)
            target = rapid_dir / "standards" / "tech-stack.md"
            target.parent.mkdir()
            mine = "# MY STACK\n- **Runtime:** mine.\n"
            target.write_text(mine + "\n## Verificación\n\n- stack: sin verificar.\n", encoding="utf-8")
            self.assertTrue(apply.refresh_research_section(rapid_dir, record(), CATALOG))
            text = target.read_text(encoding="utf-8")
            self.assertNotIn("## Verificación", text)
            self.assertNotIn("sin verificar", text)
            self.assertEqual(text.count("## Verification"), 1)
            self.assertTrue(text.startswith(mine))


class ResearchCliTests(SetupWriteBase):
    def research(self, *argv):
        return rapid(self.root, "setup", "research", *argv)

    def test_research_records_and_finish_lists_what_was_not_checked(self):
        decide_everything(self.root)
        for doc_id in FILES:
            rapid(self.root, "setup", "doc", doc_id, "--skip")
        today = date.today().isoformat()
        result = self.research("python-fastapi", "--source", SOURCE, "--date", today, "--result", "matches", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["kind"], "finish")  # it decides nothing
        refused = self.research("react-vite", "--source", "https://react.dev", "--date", today, "--result", "differs")
        self.assertEqual(refused.returncode, 1)
        self.assertIn("RAPID1413", refused.stderr)

        finished = rapid(self.root, "setup", "finish", "--json")
        self.assertEqual(finished.returncode, 0, finished.stderr)
        self.assertEqual(json.loads(finished.stdout)["unverified"],
                         [{"subject": "stack", "id": "react-vite", "component": "frontend"}])
        self.assertIn("rapid setup research", finished.stderr)
        tech_stack = self.root / ".rapid-os" / "standards" / "tech-stack.md"
        self.assertIn("`python-fastapi` (backend), stack: matches", tech_stack.read_text(encoding="utf-8"))

        # After the onboarding a record rewrites the section and reopens nothing.
        later = self.research("react-vite", "--source", "https://react.dev/versions", "--date", today,
                              "--result", "differs", "--note", "React 19.3 es la actual.", "--json")
        self.assertEqual(later.returncode, 0, later.stderr)
        payload = json.loads(later.stdout)
        self.assertEqual(payload["kind"], "done")
        self.assertIn("React 19.3 es la actual.", payload["notes"][0])
        self.assertTrue(self.setup_state().finished)
        text = tech_stack.read_text(encoding="utf-8")
        self.assertEqual(text.count("## Verification"), 1)
        self.assertIn("`react-vite` (frontend), stack: differs", text)
        again = rapid(self.root, "setup", "finish", "--json")
        self.assertNotIn("unverified", json.loads(again.stdout))


if __name__ == "__main__":
    unittest.main()
