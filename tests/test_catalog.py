import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

from rapid_os.cli import main as cli_main
from rapid_os.domain.catalog import (
    GENERIC_STACK_HEADER,
    CatalogError,
    build_generic_stack,
    load_catalog,
    load_setup_doc_banks,
    load_stack_questions,
)
from rapid_os.domain.project import Confidence, Evidence, ProjectFact, ProjectModel
from rapid_os.domain.validation import (
    infer_stack,
    infer_topology,
    validate_stack_topology,
    validate_templates,
)

REPO = Path(__file__).resolve().parent.parent
TEMPLATES = REPO / "templates"

# Content of a tech-stack.md written before the component catalog, as `infer_stack` reads it.
LEGACY_CONTENT = {
    "python-api": "# TECH STACK: PYTHON API\n- FastAPI\n",
    "python-ai": "# TECH STACK: PYTHON AI AGENT\n- FastAPI\n",
    "nodejs-ai": "# TECH STACK: NODEJS AI AGENT\n- Bun.js\n",
    "web-modern": "# TECH STACK: MODERN WEB\n- Next.js\n",
    "frontend-creative": "# TECH STACK: CREATIVE & MOTION\n",
    "docs-modern": "# TECH STACK: MODERN DOCS\n- Docusaurus\n",
}

# Diagnostics (non-informational codes) of each stack with each topology.
_NO = []
# The mobile topologies: a backend fits the two with a backend of their own, a web frontend the two with a web app.
_MOBILE_TOPOLOGIES = ("mobile-only", "mobile-backend", "mobile-baas", "web-mobile-baas", "web-mobile-backend")
_DESKTOP_TOPOLOGIES = ('desktop-only', 'desktop-backend', 'desktop-baas', 'web-desktop-backend', 'mobile-desktop-backend')
_BACKEND = {"backend-only": _NO, "doc-site": ["RAPID403"], "front-end-only": ["RAPID404"], "fullstack-baas": ["RAPID404"], "fullstack-separated": _NO,
            "mobile-only": ["RAPID404"], "mobile-backend": _NO, "mobile-baas": ["RAPID404"], "web-mobile-baas": ["RAPID404"],
            "web-mobile-backend": _NO}
_FRONTEND = {"backend-only": ["RAPID404"], "doc-site": ["RAPID403"], "front-end-only": _NO, "fullstack-baas": _NO, "fullstack-separated": _NO,
             "mobile-only": ["RAPID404"], "mobile-backend": ["RAPID404"], "mobile-baas": ["RAPID404"], "web-mobile-baas": _NO,
             "web-mobile-backend": _NO}
_BACKEND.update({t: _NO if t.endswith("-backend") else ["RAPID404"] for t in _DESKTOP_TOPOLOGIES})
_FRONTEND.update({t: _NO if t.startswith("web-") else ["RAPID404"] for t in _DESKTOP_TOPOLOGIES})
EXPECTED_STACK_TOPOLOGY = {
    (s, t): _NO if t in _DESKTOP_TOPOLOGIES else ["RAPID403" if t == "doc-site" else "RAPID404"]
    for s in ("tauri", "electron", "python-pyside6") for t in _BACKEND
}
for _stack in ("python-fastapi", "python-django", "node-nestjs", "node-fastify", "hono", "go", "rust-axum", "ruby-rails",
               "dotnet-aspnetcore", "java-spring-boot", "kotlin-spring-boot", "php-laravel"):
    for _topology, _codes in _BACKEND.items():
        EXPECTED_STACK_TOPOLOGY[(_stack, _topology)] = _codes
for _stack in ("react-vite", "nextjs", "angular", "vue-vite", "nuxt", "svelte-vite", "sveltekit", "astro"):
    for _topology, _codes in _FRONTEND.items():
        EXPECTED_STACK_TOPOLOGY[(_stack, _topology)] = _codes
# A BaaS provider only fits the topologies that have a baas component.
_BAAS = {"backend-only": ["RAPID404"], "doc-site": ["RAPID403"], "front-end-only": ["RAPID404"], "fullstack-baas": _NO, "fullstack-separated": ["RAPID404"],
         "mobile-only": ["RAPID404"], "mobile-backend": ["RAPID404"], "mobile-baas": _NO, "web-mobile-baas": _NO,
         "web-mobile-backend": ["RAPID404"]}
_BAAS.update({t: _NO if t == "desktop-baas" else ["RAPID404"] for t in _DESKTOP_TOPOLOGIES})
for _stack in ("supabase", "firebase"):
    for _topology, _codes in _BAAS.items():
        EXPECTED_STACK_TOPOLOGY[(_stack, _topology)] = _codes
# A mobile app fits every mobile topology and no other.
_MOBILE = {"backend-only": ["RAPID404"], "doc-site": ["RAPID403"], "front-end-only": ["RAPID404"], "fullstack-baas": ["RAPID404"],
           "fullstack-separated": ["RAPID404"], **{t: _NO for t in _MOBILE_TOPOLOGIES + _DESKTOP_TOPOLOGIES}}
_MOBILE.update({t: _NO if t.startswith("mobile-") else ["RAPID404"] for t in _DESKTOP_TOPOLOGIES})
for _stack in ("expo", "flutter", "android-kotlin", "ios-swift"):
    for _topology, _codes in _MOBILE.items():
        EXPECTED_STACK_TOPOLOGY[(_stack, _topology)] = _codes
EXPECTED_STACK_TOPOLOGY.update(
    {
        ("docs-modern", "backend-only"): ["RAPID402"],
        ("docs-modern", "doc-site"): [],
        ("docs-modern", "front-end-only"): ["RAPID402"],
        ("docs-modern", "fullstack-baas"): ["RAPID402"],
        ("docs-modern", "fullstack-separated"): ["RAPID402"],
        **{("docs-modern", t): ["RAPID402"] for t in _MOBILE_TOPOLOGIES + _DESKTOP_TOPOLOGIES},
    }
)
# The ids of before the component catalog keep validating an existing project as they always did
# (python-ai with fullstack-baas is only a warning, RAPID405).
EXPECTED_LEGACY_STACK_TOPOLOGY = {
    ("frontend-creative", "backend-only"): ["RAPID404"],
    ("frontend-creative", "doc-site"): ["RAPID403"],
    ("frontend-creative", "front-end-only"): [],
    ("frontend-creative", "fullstack-baas"): [],
    ("frontend-creative", "fullstack-separated"): [],
    ("nodejs-ai", "backend-only"): [],
    ("nodejs-ai", "doc-site"): ["RAPID403"],
    ("nodejs-ai", "front-end-only"): ["RAPID404"],
    ("nodejs-ai", "fullstack-baas"): [],
    ("nodejs-ai", "fullstack-separated"): [],
    ("python-ai", "backend-only"): [],
    ("python-ai", "doc-site"): ["RAPID403"],
    ("python-ai", "front-end-only"): ["RAPID404"],
    ("python-ai", "fullstack-baas"): ["RAPID405"],
    ("python-ai", "fullstack-separated"): [],
    ("python-api", "backend-only"): [],
    ("python-api", "doc-site"): ["RAPID403"],
    ("python-api", "front-end-only"): ["RAPID404"],
    ("python-api", "fullstack-baas"): [],
    ("python-api", "fullstack-separated"): [],
    ("web-modern", "backend-only"): ["RAPID404"],
    ("web-modern", "doc-site"): ["RAPID403"],
    ("web-modern", "front-end-only"): [],
    ("web-modern", "fullstack-baas"): [],
    ("web-modern", "fullstack-separated"): [],
    # The ids of before the component catalog never had a mobile component.
    **{(s, t): ["RAPID404"] for s in ("frontend-creative", "nodejs-ai", "python-ai", "python-api", "web-modern")
       for t in _MOBILE_TOPOLOGIES + _DESKTOP_TOPOLOGIES},
}


def _diagnostic_codes(stack, topology):
    with tempfile.TemporaryDirectory() as tmp:
        standards = Path(tmp) / "standards"
        standards.mkdir()
        if stack in LEGACY_CONTENT:
            stack_text = LEGACY_CONTENT[stack]
        else:
            entry = load_catalog(TEMPLATES).stacks[stack]
            stack_text = (TEMPLATES / "stacks" / f"{entry.template}.md").read_text(encoding="utf-8")
            stack_text += f"\n<!-- rapid-stack: {entry.component or 'docs'}={stack} -->\n"
        (standards / "tech-stack.md").write_text(stack_text, encoding="utf-8")
        (standards / "topology.md").write_text(
            (TEMPLATES / "topologies" / f"{topology}.md").read_text(encoding="utf-8"), encoding="utf-8"
        )
        report = validate_stack_topology(Path(tmp), TEMPLATES)
    return sorted(d.code for d in report.diagnostics if d.level != "info")


def _fact(category, value):
    return ProjectFact(category, value, Confidence.HIGH, (Evidence(Path("marker"), 'test'),))


def _copy_templates(tmp: str) -> Path:
    target = Path(tmp) / "templates"
    for folder in ("stacks", "topologies", "archetypes", "mcp", "services"):
        shutil.copytree(TEMPLATES / folder, target / folder)
    return target


def _run_rapid(cwd: Path, *argv: str):
    return subprocess.run(
        [sys.executable, str(REPO / "rapid.py"), *argv],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={**os.environ, "CLAUDECODE": "", "PYTHONPATH": str(REPO)},
    )


class StackTopologyParityTests(unittest.TestCase):
    def test_table_covers_every_stack_and_topology_pair(self):
        catalog = load_catalog(TEMPLATES)
        stacks = {s for s in catalog.stacks if s != "generic"}
        topologies = {p.stem for p in (TEMPLATES / "topologies").glob("*.md")}
        self.assertEqual(
            set(EXPECTED_STACK_TOPOLOGY),
            {(s, t) for s in stacks for t in topologies},
        )
        self.assertEqual(
            set(EXPECTED_LEGACY_STACK_TOPOLOGY),
            {(s, t) for s in LEGACY_CONTENT if s != "docs-modern" for t in topologies},
        )

    def test_stack_topology_table_matches_the_catalog(self):
        for (stack, topology), expected in EXPECTED_STACK_TOPOLOGY.items():
            with self.subTest(stack=stack, topology=topology):
                self.assertEqual(_diagnostic_codes(stack, topology), expected)

    def test_the_ids_of_before_the_component_catalog_keep_their_behavior(self):
        for (stack, topology), expected in EXPECTED_LEGACY_STACK_TOPOLOGY.items():
            with self.subTest(stack=stack, topology=topology):
                self.assertEqual(_diagnostic_codes(stack, topology), expected)


LEGACY_DEFAULT_TOPOLOGY_BY_STACK = {
    "docs-modern": "doc-site",
    "python-ai": "fullstack-separated",
    "nodejs-ai": "fullstack-separated",
    "web-modern": "fullstack-separated",
    "frontend-creative": "front-end-only",
}


def _legacy_default_topology(stack_name, suggested_topology, topologies):
    """Copy of default_topology_for_stack from 7cf4878 (oracle)."""
    if stack_name == "docs-modern":
        return "doc-site" if "doc-site" in topologies else None
    if (
        suggested_topology in topologies
        and suggested_topology != "doc-site"
        and not (suggested_topology == "front-end-only" and stack_name in ("python-ai", "nodejs-ai"))
    ):
        return suggested_topology
    required = LEGACY_DEFAULT_TOPOLOGY_BY_STACK.get(stack_name)
    if required in topologies:
        return required
    for name in topologies:
        if name != "doc-site":
            return name
    return None


class DefaultTopologyTests(unittest.TestCase):
    def test_matches_legacy_function_for_every_stack_and_suggestion(self):
        catalog = load_catalog(TEMPLATES)
        # The oracle knows the stacks and topologies that existed in 7cf4878; later ones have their own test.
        topologies = [
            name for name in sorted(catalog.topologies) if name != "backend-only" and name not in _MOBILE_TOPOLOGIES + _DESKTOP_TOPOLOGIES
        ]
        for stack in sorted(LEGACY_DEFAULT_TOPOLOGY_BY_STACK):
            for suggestion in [None, *topologies]:
                with self.subTest(stack=stack, suggestion=suggestion):
                    self.assertEqual(
                        catalog.default_topology_for_stack(stack, suggestion, topologies),
                        _legacy_default_topology(stack, suggestion, topologies),
                    )

    def test_python_fastapi_replaces_python_api_and_python_ai(self):
        catalog = load_catalog(TEMPLATES)
        topologies = sorted(catalog.topologies)
        for suggestion in [None, *topologies]:
            with self.subTest(suggestion=suggestion):
                # Only a topology with a backend fits; a suggestion it does not fit is not followed.
                followed = ("backend-only", "mobile-backend", "web-mobile-backend", "desktop-backend", "web-desktop-backend", "mobile-desktop-backend")
                self.assertEqual(
                    catalog.default_topology_for_stack("python-fastapi", suggestion, topologies),
                    suggestion if suggestion in followed else "fullstack-separated",
                )
        entry = catalog.stacks["python-fastapi"]
        self.assertEqual(
            entry.compatible_topologies, ("backend-only", "desktop-backend", "fullstack-separated", "mobile-backend", "mobile-desktop-backend", "web-desktop-backend", "web-mobile-backend")
        )
        self.assertEqual(entry.default_topology, "fullstack-separated")
        text = (TEMPLATES / "stacks" / "backend" / "python-fastapi.md").read_text(encoding="utf-8")
        for name in ("FastAPI", "Pydantic V2", "SQLAlchemy 2", "Alembic", "PostgreSQL", "pytest", "httpx"):
            self.assertIn(name, text)
        ai = (TEMPLATES / "stacks" / "backend" / "python-fastapi.ai.md").read_text(encoding="utf-8")
        for name in ("LangChain", "CrewAI"):
            self.assertIn(name, ai)
            self.assertNotIn(name, text)

    def test_infer_stack_reads_the_marker_and_the_titles_of_before(self):
        from rapid_os.domain.validation import infer_stack

        for stack, content in LEGACY_CONTENT.items():
            self.assertEqual(infer_stack(content), stack)
        self.assertEqual(infer_stack("# x\n<!-- rapid-stack: backend=go -->\n"), "go")

    def test_web_modern_defaults_to_fullstack_separated(self):
        catalog = load_catalog(TEMPLATES)
        self.assertEqual(
            catalog.default_topology_for_stack("web-modern", None, sorted(catalog.topologies)),
            "fullstack-separated",
        )


class CatalogSidecarTests(unittest.TestCase):
    def test_every_stack_and_topology_has_a_valid_sidecar(self):
        catalog = load_catalog(TEMPLATES)
        for folder, entries in (("stacks", catalog.stacks), ("topologies", catalog.topologies)):
            for markdown in (TEMPLATES / folder).glob("*.md"):
                with self.subTest(template=markdown.name):
                    self.assertIn(markdown.stem, entries)
        for markdown in (TEMPLATES / "stacks").glob("*/*.md"):
            if markdown.stem.count(".") == 0:
                with self.subTest(template=markdown.name):
                    self.assertIn(markdown.stem, catalog.stacks)
        self.assertIn("generic", catalog.stacks)
        self.assertEqual(
            set(catalog.stacks["generic"].compatible_topologies),
            set(catalog.topologies) - {"doc-site"},
        )

    def test_default_topology_is_compatible_and_only_docs_default_to_doc_site(self):
        catalog = load_catalog(TEMPLATES)
        for stack_id, entry in catalog.stacks.items():
            with self.subTest(stack=stack_id):
                self.assertTrue(catalog.is_compatible(stack_id, entry.default_topology))
                if stack_id != "docs-modern":
                    self.assertNotEqual(entry.default_topology, "doc-site")

    def test_setup_banks_load_and_cover_required_documents(self):
        banks = load_setup_doc_banks(TEMPLATES)
        self.assertEqual(set(banks), {"brief", "business", "data-model", "architecture", "deployment"})
        for bank in banks.values():
            self.assertTrue(bank.questions and bank.required_sections)
            for section in bank.required_sections:
                self.assertGreaterEqual(len(section.titles), 2)
        brief_titles = {t for sec in banks["brief"].required_sections for t in sec.titles}
        self.assertTrue({"Problema", "Problem"} <= brief_titles)
        stories = next(q for q in banks["brief"].questions if q.id == "stories")
        self.assertIn("- [ ] H001:", stories.text)
        self.assertEqual(
            {q.id for q in load_stack_questions(TEMPLATES)},
            {"product_type", "team_languages", "load_latency", "infra_budget", "realtime", "compute_ai",
             "maintenance_horizon", "org_constraints"},
        )

    def test_setup_banks_have_the_agreed_values(self):
        expected = {
            "brief": ("docs/PRODUCT_BRIEF.md", "HIGH", 5000, {
                "problem": ("Problem", "Problema"), "users": ("Users", "Usuarios"),
                "stories": ("Stories", "Historias")}),
            "business": ("docs/BUSINESS_RULES.md", "HIGH", 6000, {
                "goal": ("Goal", "Objetivo"),
                "rules": ("Non-negotiable rules", "Reglas no negociables"),
                "constraints": ("Constraints", "Restricciones"),
                "assumptions": ("Assumptions", "Supuestos"),
                "glossary": ("Glossary", "Glosario")}),
            "data-model": ("docs/DATA_MODEL.md", "MEDIUM", 5000, {
                "entities": ("Entities", "Entidades"),
                "relationships": ("Relationships", "Relaciones"),
                "invariants": ("Invariants", "Invariantes"),
                "states": ("States", "Estados")}),
            "architecture": ("docs/ARCHITECTURE.md", "HIGH", 6000, {
                "decision": ("Decision", "Decisión"), "rationale": ("Rationale", "Por qué"),
                "alternatives": ("Rejected alternatives", "Alternativas descartadas"),
                "consequences": ("Consequences", "Consecuencias"),
                "modules": ("Modules", "Módulos"),
                "dependency_rules": ("Dependency rules", "Reglas de dependencia"),
                "services": ("Infrastructure services", "Servicios de infraestructura")}),
            "deployment": ("docs/DEPLOYMENT.md", "LOW", 5000, {
                "target": ("Target", "Destino"),
                "config": ("Configuration and secrets", "Configuración y secretos"),
                "managed": ("Managed services", "Servicios gestionados"),
                "verification": ("Verification and rollback", "Verificación y reversión")}),
        }
        banks = load_setup_doc_banks(TEMPLATES)
        for doc_id, (file, priority, max_chars, sections) in expected.items():
            with self.subTest(doc=doc_id):
                bank = banks[doc_id]
                self.assertEqual((bank.file, bank.context_priority, bank.max_chars), (file, priority, max_chars))
                self.assertEqual({s.id: s.titles for s in bank.required_sections}, sections)
                self.assertEqual([s.id for s in bank.required_sections], list(sections))
                question_ids = {question.id for question in bank.questions}
                for section_id in sections:
                    self.assertIn(section_id, question_ids)
                for question in bank.questions:
                    self.assertIsInstance(question.required, bool)

    def test_bank_section_without_matching_question_raises_rapid1401(self):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(TEMPLATES / "setup", Path(tmp) / "setup")
            brief = Path(tmp) / "setup" / "docs" / "brief.json"
            data = json.loads(brief.read_text(encoding="utf-8"))
            data["questions"] = [q for q in data["questions"] if q["id"] != "users"]
            brief.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(CatalogError):
                load_setup_doc_banks(Path(tmp))

    def test_rapid404_message_names_compatible_topologies_unless_backend_case(self):
        def message(stack, topology):
            with tempfile.TemporaryDirectory() as tmp:
                standards = Path(tmp) / "standards"
                standards.mkdir()
                (standards / "tech-stack.md").write_text(
                    (TEMPLATES / "stacks" / "backend" / f"{stack}.md").read_text(encoding="utf-8")
                    + f"\n<!-- rapid-stack: backend={stack} -->\n",
                    encoding="utf-8",
                )
                (standards / "topology.md").write_text(
                    (TEMPLATES / "topologies" / f"{topology}.md").read_text(encoding="utf-8"), encoding="utf-8")
                report = validate_stack_topology(Path(tmp), TEMPLATES)
            return next(d.message for d in report.diagnostics if d.code == "RAPID404")

        self.assertIn("requires backend/database capabilities", message("go", "front-end-only"))
        generic = message("go", "fullstack-baas")
        self.assertNotIn("requires backend/database capabilities", generic)
        self.assertEqual(
            generic,
            "go is not compatible with fullstack-baas "
            "(compatible: backend-only, desktop-backend, fullstack-separated, mobile-backend, mobile-desktop-backend, web-desktop-backend, web-mobile-backend).",
        )

    def test_broken_sidecars_raise_rapid1401(self):
        cases = {
            "missing field": ("frontend/nextjs", lambda d: d.pop("language")),
            "id mismatch": ("frontend/nextjs", lambda d: d.update(id="other")),
            "bad schema": ("frontend/nextjs", lambda d: d.update(schema_version=2)),
            "no factors": ("frontend/nextjs", lambda d: d.pop("factors")),
            "a factor without sources": ("backend/go", lambda d: d["sources"].pop("performance")),
            "a source that is not an https URL": ("backend/go", lambda d: d["sources"].update(typing=["go.dev"])),
            "hosting_fit outside the list": ("backend/go", lambda d: d["factors"].update(hosting_fit="mainframe")),
            "unknown component": ("backend/go", lambda d: d.update(component="mobile")),
            "an engine that is not in the catalog": (
                "backend/go", lambda d: d["supported_services"].update(oracle={"driver": "x", "url": "y"})),
            "unknown topology": ("generic", lambda d: d.update(compatible_topologies=["nope"])),
            "default outside list": ("generic", lambda d: d.update(default_topology="doc-site")),
        }
        for name, (where, mutate) in cases.items():
            with self.subTest(case=name), tempfile.TemporaryDirectory() as tmp:
                templates = _copy_templates(tmp)
                sidecar = templates / "stacks" / f"{where}.json"
                data = json.loads(sidecar.read_text(encoding="utf-8"))
                mutate(data)
                sidecar.write_text(json.dumps(data), encoding="utf-8")
                with self.assertRaises(CatalogError) as ctx:
                    load_catalog(templates)
                self.assertEqual(ctx.exception.code, "RAPID1401")
                report = validate_templates(templates)
                self.assertIn("RAPID1401", [d.code for d in report.diagnostics])

    def test_unreadable_sidecar_json_raises_rapid1401(self):
        with tempfile.TemporaryDirectory() as tmp:
            templates = _copy_templates(tmp)
            (templates / "topologies" / "doc-site.json").write_text("{", encoding="utf-8")
            with self.assertRaises(CatalogError):
                load_catalog(templates)

    def test_template_without_sidecar_is_a_warning_and_usable(self):
        with tempfile.TemporaryDirectory() as tmp:
            templates = _copy_templates(tmp)
            (templates / "stacks" / "custom.md").write_text("# Custom stack\n", encoding="utf-8")
            (templates / "topologies" / "edge.md").write_text("# Edge\n", encoding="utf-8")
            (templates / "topologies" / "doc-site.json").unlink()
            catalog = load_catalog(templates)
            self.assertEqual(catalog.sidecarless_stacks, ("custom",))
            self.assertEqual(set(catalog.sidecarless_topologies), {"edge", "doc-site"})
            self.assertTrue(catalog.is_compatible("custom", "edge"))
            self.assertTrue(catalog.is_compatible("custom", "fullstack-baas"))
            self.assertFalse(catalog.is_compatible("custom", "doc-site"))
            report = validate_templates(templates)
            self.assertFalse(report.has_errors, [d.message for d in report.diagnostics if d.level == "error"])
            warnings = [d for d in report.diagnostics if d.code == "RAPID1412"]
            self.assertEqual(len(warnings), 3)
            self.assertTrue(all(d.level == "warning" for d in warnings))

    def test_rapid_validate_exits_zero_with_custom_stack_without_sidecar(self):
        with tempfile.TemporaryDirectory() as tmp:
            templates = _copy_templates(tmp)
            (templates / "stacks" / "custom.md").write_text("# Custom stack\n", encoding="utf-8")
            project = Path(tmp) / "project"
            project.mkdir()
            (project / "pyproject.toml").write_text("", encoding="utf-8")
            self.assertEqual(_run_rapid(project, "init", "--yes").returncode, 0)
            stdout = io.StringIO()
            with patch.object(cli_main, "CURRENT_DIR", project), patch.object(
                cli_main, "PROJECT_RAPID_DIR", project / ".rapid-os"
            ), patch.object(
                cli_main, "CONFIG_FILE", project / ".rapid-os" / "config.json"
            ), patch.object(
                cli_main, "TEMPLATES_DIR", templates
            ), contextlib.redirect_stdout(stdout):
                with self.assertRaises(SystemExit) as ctx:
                    cli_main.validate_command(Namespace(json=False, strict=False))
            self.assertEqual(ctx.exception.code, 0, stdout.getvalue())
            self.assertIn("RAPID1412", stdout.getvalue())

    def test_custom_stack_without_sidecar_never_defaults_to_doc_site(self):
        with tempfile.TemporaryDirectory() as tmp:
            templates = _copy_templates(tmp)
            (templates / "stacks" / "custom.md").write_text("# Custom stack\n", encoding="utf-8")
            catalog = load_catalog(templates)
            self.assertEqual(
                catalog.default_topology_for_stack("custom", None, ["doc-site", "edge-free"]),
                "edge-free",
            )

    def test_init_with_broken_sidecar_reports_rapid1401_without_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            templates = _copy_templates(tmp)
            (templates / "stacks" / "docs-modern.json").write_text("[]", encoding="utf-8")
            project = Path(tmp) / "project"
            project.mkdir()
            stdout = io.StringIO()
            with patch.object(cli_main, "CURRENT_DIR", project), patch.object(
                cli_main, "PROJECT_RAPID_DIR", project / ".rapid-os"
            ), patch.object(
                cli_main, "CONFIG_FILE", project / ".rapid-os" / "config.json"
            ), patch.object(
                cli_main, "TEMPLATES_DIR", templates
            ), contextlib.redirect_stdout(stdout):
                with self.assertRaises(SystemExit) as ctx:
                    cli_main.init_project(Namespace(stack="web-modern", yes=True, no_scan=True))
            self.assertEqual(ctx.exception.code, 1)
            self.assertIn("RAPID1401", stdout.getvalue())
            self.assertNotIn("Traceback", stdout.getvalue())


class GenericStackTests(unittest.TestCase):
    def test_build_generic_stack_is_pure_and_lists_detected_facts(self):
        model = ProjectModel(
            root=Path("."),
            facts=(
                _fact("language", "python"),
                _fact("package_manager", "uv"),
                _fact("framework", "fastapi"),
                _fact("testing", "pytest"),
            ),
        )
        text = build_generic_stack(model)
        self.assertEqual(text, build_generic_stack(model))
        for expected in ("Python", "uv", "fastapi", "pytest", "existing conventions"):
            self.assertIn(expected, text)
        self.assertEqual(infer_stack(text), "generic")

    def test_generic_is_detected_by_exact_header_not_by_body_heuristics(self):
        text = build_generic_stack(ProjectModel(root=Path(".")))
        self.assertEqual(text.splitlines()[0], GENERIC_STACK_HEADER)
        text += "- **Framework:** Next.js, FastAPI (docusaurus, bun.js)\n"
        self.assertEqual(infer_stack(text), "generic")
        self.assertEqual(infer_stack("Detected Next.js\n" + GENERIC_STACK_HEADER + " extra\n"), "web-modern")

    def test_no_scan_does_not_claim_nothing_was_detected(self):
        text = build_generic_stack(ProjectModel(root=Path(".")), scanned=False)
        self.assertIn("not scanned (--no-scan)", text)
        self.assertNotIn("not detected", text)
        self.assertEqual(infer_stack(text), "generic")

    def test_init_no_scan_writes_not_scanned(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            init = _run_rapid(project, "init", "--yes", "--no-scan")
            self.assertEqual(init.returncode, 0, init.stderr)
            stack = (project / ".rapid-os" / "standards" / "tech-stack.md").read_text(encoding="utf-8")
            self.assertIn("not scanned (--no-scan)", stack)
            self.assertNotIn("not detected", stack)

    def test_empty_model_renders_not_detected(self):
        text = build_generic_stack(ProjectModel(root=Path(".")))
        self.assertIn("not detected", text)
        self.assertEqual(infer_stack(text), "generic")


class InitDefaultsTests(unittest.TestCase):
    def test_pyproject_only_project_gets_generic_stack_and_validates(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            (project / "pyproject.toml").write_text("", encoding="utf-8")
            init = _run_rapid(project, "init", "--yes")
            self.assertEqual(init.returncode, 0, init.stderr)
            standards = project / ".rapid-os" / "standards"
            stack = (standards / "tech-stack.md").read_text(encoding="utf-8")
            self.assertEqual(infer_stack(stack), "generic")
            self.assertIn("Python", stack)
            topology = infer_topology((standards / "topology.md").read_text(encoding="utf-8"))
            self.assertIsNotNone(topology)
            self.assertNotEqual(topology, "doc-site")
            validate = _run_rapid(project, "validate")
            self.assertEqual(validate.returncode, 0, validate.stdout + validate.stderr)

    def test_nextjs_project_selects_nextjs(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            (project / "package.json").write_text(
                json.dumps({"dependencies": {"next": "14.0.0", "react": "18.0.0"}}),
                encoding="utf-8",
            )
            init = _run_rapid(project, "init", "--yes")
            self.assertEqual(init.returncode, 0, init.stderr)
            stack = (project / ".rapid-os" / "standards" / "tech-stack.md").read_text(
                encoding="utf-8"
            )
            self.assertEqual(infer_stack(stack), "nextjs")


class PackagingTests(unittest.TestCase):
    def test_pyproject_ships_every_templates_directory_with_json(self):
        try:
            import tomllib
        except ImportError:  # Python 3.10
            self.skipTest("tomllib requires Python 3.11+")
        config = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["setuptools"]
        packages = set(config["packages"])
        package_dir = config["package-dir"]
        package_data = config["package-data"]
        self.assertIn(
            "recursive-include templates *.md *.json",
            (REPO / "MANIFEST.in").read_text(encoding="utf-8"),
        )
        for directory in sorted({p.parent for p in TEMPLATES.rglob("*.json")}):
            relative = directory.relative_to(REPO).as_posix()
            package = "rapid_os." + relative.replace("/", ".")
            with self.subTest(package=package):
                self.assertIn(package, packages)
                self.assertEqual(package_dir.get(package), relative)
                self.assertIn("*.json", package_data.get(package, []))


if __name__ == "__main__":
    unittest.main()
