"""Build a reviewable rule set from the selected backend and its actual directory layout."""

import json
from pathlib import Path

from rapid_os.adapters.architecture_files import load_config
from rapid_os.adapters.design_rules import design_report, project_rules
from rapid_os.adapters.setup_store import read_setup_file
from rapid_os.core.filesystem import resolve_child_path, safe_write_text
from rapid_os.domain.architecture import architecture_document, load_rules
from rapid_os.domain.design_rules import DESIGN_LEVELS, STACK_LANGUAGES, parse_rules, supports_rule
from rapid_os.orchestration.setup_apply import architecture_style


def _proposals(profile, level="standard"):
    prefix = profile.modules_root + ("/" if profile.layout == "layered" else "/*/")
    for role, checks in (
        (profile.pure_layer, {"forbidden_imports": profile.domain_forbidden_imports}),
        ("application", {"enforce": list(DESIGN_LEVELS[level])}),
    ):
        if role not in profile.layers or not any(checks.values()):
            continue
        for folder in profile.role_dirs(role, "*"):
            proposal = {"kind": "layer", "scope": prefix + folder + "/**", **checks}
            if profile.language != "python":
                proposal["language"] = profile.language
            yield proposal


def suggest_design(root: Path, rapid_dir: Path, out=None, level="standard"):
    state, error = read_setup_file(rapid_dir)
    backend = state.stacks.get("backend") if state else None
    if error or not backend or backend.id not in STACK_LANGUAGES:
        raise ValueError(error or "Select a supported backend in rapid setup first.")
    profiles = load_config(rapid_dir)
    if profiles is None and not state.finished:
        stacks = {name: choice.id for name, choice in state.stacks.items()}
        profiles = load_rules(architecture_document(stacks, architecture_style(state)))
    profile = next((p for p in profiles or () if p.component == "backend"
                    and p.language == STACK_LANGUAGES[backend.id]), None)
    if not profile:
        raise ValueError("Missing or incompatible backend architecture.json.")
    # Switching levels replaces only rules that some level generates. The person's own rules stay in place.
    target = parse_rules(list(_proposals(profile, level)))
    generated = {rule for name in DESIGN_LEVELS for rule in parse_rules(list(_proposals(profile, name)))}
    kept = [rule for rule in project_rules(rapid_dir) if rule not in generated or rule in target]
    rules = parse_rules([*kept, *target])
    if not rules or not all(supports_rule(backend.id, r) for r in rules):
        raise ValueError("Check the existing design rules and backend profile.")
    report = design_report(root, rules)
    document = {"design_rules": [r.to_dict() for r in rules]}
    if out is not None:
        path = resolve_child_path(root, out)
        relative = path.relative_to(Path(root).resolve())
        if path.suffix != ".json" or any(part.startswith(".") for part in relative.parts):
            raise ValueError("Choose a new project-relative .json file outside hidden directories.")
        safe_write_text(path, json.dumps(document, indent=2, ensure_ascii=False) + "\n", allow_overwrite=False)
    return {**document, "level": level, "backend": backend.id, "coverage": report.coverage,
            "violations": [v.to_dict() for v in report.violations],
            "person_command": ["rapid", "setup", "set", "design-rules", str(out or "<file.json>")]}
