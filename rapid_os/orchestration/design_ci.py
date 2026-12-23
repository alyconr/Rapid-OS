"""Independent project checks using a separate, trusted checkout. No run session or ledger is needed."""

from pathlib import Path
import os
import subprocess
import sys

from rapid_os.adapters.design_guard import WORKFLOW, design_snapshot, guard_violations
from rapid_os.adapters.design_rules import design_report, project_rules, validate_profile
from rapid_os.core.filesystem import resolve_child_path, safe_write_text
from rapid_os.orchestration.check import _run_design_suite


def install_design_workflow(root: Path, templates: Path, regenerate: bool) -> dict:
    """Install on explicit request. Never overwrite edits, including edits to a proposed replacement."""
    root = root.resolve()
    template = (templates / "ci" / "rapid-design.yml").read_text(encoding="utf-8")
    path = resolve_child_path(root, WORKFLOW)
    if path != root / WORKFLOW:
        raise ValueError(f"Unsafe workflow path: {WORKFLOW}")
    result = {"file": WORKFLOW, "status": "missing", "action": "written", "written": WORKFLOW}
    if path.exists():
        if path.read_text(encoding="utf-8") == template:
            return dict(result, status="current", action="unchanged", written="")
        if not regenerate:
            return dict(result, status="edited", action="unchanged", written="")
        result.update(status="edited", action="new", written=WORKFLOW + ".new")
        path = resolve_child_path(root, result["written"])
        if path != root / result["written"]:
            raise ValueError("Unsafe replacement workflow path.")
        if path.exists() and path.read_text(encoding="utf-8") == template:
            return result
    safe_write_text(path, template, encoding="utf-8", allow_overwrite=False)
    return result


def _required_cases(root, rules):
    # Import the verifier and pytest before adding application import paths. Do not run an argv from the PR.
    launcher = (
        "import os, sys, pytest\n"
        "sys.path.insert(0, sys.argv[1])\n"
        "import rapid_os._design_pytest\n"
        "sys.path.extend([os.getcwd(), os.path.join(os.getcwd(), 'backend')])\n"
        "raise SystemExit(pytest.main(sys.argv[2:]))"
    )
    files = sorted({r.test.split('::')[0] for r in rules if r.test})
    command = [sys.executable, "-I", "-c", launcher, str(Path(__file__).resolve().parents[2]),
               "-q", "-p", "no:cacheprovider", *files]
    env = {k: v for k, v in os.environ.items() if k not in ("PYTEST_PLUGINS", "PYTEST_ADDOPTS", "PYTHONPATH")}
    return _run_design_suite(command, root, 600, env, command, rules, design_only=True)


def verify_design_ci(root: Path, base: Path) -> dict:
    result = {"schema_version": 1, "ok": False, "violations": [], "design_tests": [], "design_coverage": []}
    try:
        root, base = root.resolve(), base.resolve(strict=True)
        if root.is_relative_to(base) or base.is_relative_to(root):
            raise ValueError("The trusted base and the candidate must be separate, non-nested checkouts.")
        rapid = base / ".rapid-os"
        rules = project_rules(rapid)
        if not rules:
            raise ValueError("The trusted base must contain project design_rules.")
        validate_profile(rapid, rules)
        guard = design_snapshot(base, rapid, rules)
        tests = sorted({r.test for r in rules if r.test})
        report = design_report(root, rules)
        result["design_coverage"] = report.coverage
        problems = guard_violations(root, root / ".rapid-os", rules, guard) + report.violations
        if not problems and tests:
            before = design_snapshot(root, root / ".rapid-os", rules, include_sources=True)
            output, code, _ = _required_cases(root, report.bound)
            if code:
                result["error"] = f"RAPID1420 Required pytest cases failed: {', '.join(tests)}\n{output[-4000:]}"
                return result
            after = design_snapshot(root, root / ".rapid-os", rules, include_sources=True)
            if before != after:
                raise ValueError("The design inputs changed during CI verification.")
            problems = design_report(root, rules).violations
        result["violations"] = [v.to_dict() for v in problems]
        if not problems:
            result.update(ok=True, design_tests=tests)
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        result["error"] = f"RAPID1420 {exc}"
    return result
