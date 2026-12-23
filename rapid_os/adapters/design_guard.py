"""Protect a run's original design inputs. Never take paths or commands from the saved digests."""

from __future__ import annotations

import ast
from fnmatch import fnmatchcase
import json
from pathlib import Path

from rapid_os.adapters.native_design import analyze
from rapid_os.adapters.setup_store import read_setup_file
from rapid_os.core.filesystem import resolve_child_path
from rapid_os.core.i18n import tr
from rapid_os.domain.design_rules import parse_rules
from rapid_os.domain.design_scope import matches_scope
from rapid_os.domain.policy import sha256_canonical_json, sha256_utf8
from rapid_os.domain.python_design import DesignViolation

WORKFLOW = ".github/workflows/rapid-design.yml"
CONFIG = ".rapid-os/config.json"
ARCHITECTURE = ".rapid-os/standards/architecture.json"
_FUNCTION = (ast.FunctionDef, ast.AsyncFunctionDef)


def _read(root, relative, *, optional=False):
    root = Path(root).resolve()
    try:
        path = resolve_child_path(root, relative)
        if path != root / relative:
            raise ValueError(relative)
        return path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        if optional:
            return None
    except (ValueError, OSError, RuntimeError):
        pass
    raise ValueError(f"Cannot read protected file {relative}.")


def _case(root, node):
    path, *names = node.split("::")
    source = _read(root, path, optional=True)
    if source is None:
        return None
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError):
        return None
    for name in names:
        definitions = [n for n in tree.body if isinstance(n, (*_FUNCTION, ast.ClassDef)) and n.name == name]
        if len(definitions) != 1:
            return None
        tree = definitions[0]
    return tree if isinstance(tree, _FUNCTION) else None


def _nontrivial(expr):
    if isinstance(expr, ast.Compare) and len(expr.ops) == 1:
        if ast.dump(expr.left) == ast.dump(expr.comparators[0]):
            return False
    if isinstance(expr, ast.BoolOp) and isinstance(expr.op, ast.Or):
        if any(isinstance(v, ast.Constant) and v.value for v in expr.values):
            return False
    return any(isinstance(part, (ast.Name, ast.Call)) for part in ast.walk(expr))


def _has_check(case):
    """Conservative syntax check. Runtime observation independently requires the actual interaction."""
    pending = list(case.body)
    while pending:
        node = pending.pop()
        if isinstance(node, (*_FUNCTION, ast.ClassDef, ast.Lambda)):
            continue
        if isinstance(node, ast.If) and isinstance(node.test, ast.Constant):
            pending.extend(node.body if node.test.value else node.orelse)
            continue
        if isinstance(node, ast.Assert):
            if _nontrivial(node.test):
                return True
            continue
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            method = node.func.attr
            if method in ("raises", "warns", "assertRaises", "assertWarns") or method.startswith("assert_"):
                return True
            if method in ("assertEqual", "assertIs") and len(node.args) >= 2:
                if ast.dump(node.args[0]) == ast.dump(node.args[1]):
                    continue
            count = 1 if method in ("assertTrue", "assertFalse") else 2
            if method.startswith("assert") and any(_nontrivial(a) for a in node.args[:count]):
                return True
        pending.extend(ast.iter_child_nodes(node))
    return False


def design_test_problems(root, tests):
    problems = []
    for node in sorted(set(tests)):
        try:
            case = _case(root, node)
        except ValueError:
            case = None
        if case is None or not _has_check(case):
            problems.append(DesignViolation(
                "design-guard", node.split("::")[0], getattr(case, "lineno", 1), node,
                tr("Required design test {node} is missing or lacks a meaningful assertion.").format(node=node)))
    return problems


def _test_controls(tests):
    controls = {"pytest.ini", ".pytest.ini", "pytest.toml", ".pytest.toml", "rapid_os.py", "rapid_os/__init__.py",
                "rapid_os/_design_pytest.py", "pytest.py", "pytest/__init__.py", "sitecustomize.py"}
    for node in tests:
        for parent in Path(node.split("::")[0]).parents:
            controls.add((parent / "conftest.py").as_posix())
    return controls


def _coverage(root, rules):
    from rapid_os.adapters.design_rules import _discover

    scoped = [rule for rule in rules if rule.scope]
    if not scoped:
        return
    errors = []
    scopes = {(r.scope, r.language) for r in scoped}
    batches = {}
    for path in _discover(root, scopes, errors):
        applicable = [r for r in scoped if matches_scope(r.scope, path, language=r.language)]
        yield path
        languages = {r.language for r in applicable} - {"", "python"}
        if languages:
            for lang in languages:
                batches.setdefault(lang, {})[path] = _read(root, path)
            continue
        try:
            tree = ast.parse(_read(root, path))
        except (SyntaxError, ValueError, RecursionError):
            # The ordinary design check reports invalid files. Keep protecting their paths.
            continue
        for definition in tree.body:
            if isinstance(definition, ast.ClassDef) and any(
                    fnmatchcase(definition.name, r.class_pattern or "*") for r in applicable):
                yield f"{path}:{definition.name}"
            elif isinstance(definition, _FUNCTION) and any(r.kind in ("layer", "custom") for r in applicable):
                yield f"{path}:{definition.name}()"
    if errors:
        raise ValueError(errors[0].to_line())
    for language, sources in batches.items():
        for path, facts in analyze(root, language, sources).items():
            patterns = [r.class_pattern or "*" for r in scoped if r.language == language
                        and matches_scope(r.scope, path, language=language)]
            for fact in facts:
                if fact.kind == "class" and any(fnmatchcase(fact.name, p) for p in patterns):
                    yield f"{path}:{fact.name}"
                elif fact.kind == "function":
                    yield f"{path}:{fact.name}()"


def design_snapshot(root, rapid_dir, rules, *, include_sources=False):
    """Pin obligations across edits. During a CI test run, also pin the implementation under test."""
    if rapid_dir.resolve() != rapid_dir.absolute():
        raise ValueError("Unsafe design policy directory.")
    config = json.loads(_read(rapid_dir, "config.json"))
    if not isinstance(config, dict):
        raise ValueError(f"Invalid {CONFIG}")
    project = parse_rules(config.get("design_rules", ()))
    setup, error = read_setup_file(rapid_dir)
    if error or not setup or not setup.stacks.get("backend"):
        raise ValueError(error or "Missing backend in .rapid-os/setup.json.")
    entries = {
        f"{CONFIG}:design_rules": sha256_canonical_json({"rules": [r.to_dict() for r in project]}),
        f"{CONFIG}:test_strength": sha256_canonical_json({"value": config.get("test_strength", True)}),
        ".rapid-os/setup.json:backend": sha256_utf8(setup.stacks["backend"].id),
        ARCHITECTURE: sha256_canonical_json(json.loads(_read(rapid_dir, "standards/architecture.json"))),
    }
    # An empty project can still choose its initial test command in the scaffold task.
    if config.get("test_command"):
        entries[f"{CONFIG}:test_command"] = sha256_canonical_json({"argv": config["test_command"]})
    tests = {rule.test for rule in rules if rule.test}
    for path in sorted({WORKFLOW} | (_test_controls(tests) if tests else set())):
        content = _read(root, path, optional=True)
        if path == WORKFLOW and content is None:
            continue  # allow initial installation, never removal
        entries[path] = sha256_canonical_json({"content": content})
    dependencies = _read(rapid_dir, "design-requirements.txt", optional=True)
    if dependencies is not None:
        entries[".rapid-os/design-requirements.txt"] = sha256_utf8(dependencies)
    for node in tests:
        case = _case(root, node)
        if case:
            # Preserve the signature, decorators and original sequence. New checks can be appended.
            body, case.body = case.body, []
            entries[node] = sha256_utf8(ast.dump(case))
            for index, statement in enumerate(body, 1):
                entries[f"{node}#{index}"] = sha256_utf8(ast.dump(statement))
    covered = set(_coverage(root, rules))
    for symbol in covered:
        entries[symbol] = sha256_utf8("covered")
    if include_sources:
        paths = {s.partition(":")[0] for rule in rules for s in rule.symbols}
        paths.update(node.partition("::")[0] for node in tests)
        paths.update(key for key in covered if ":" not in key)
        for path in paths:
            entries[f"{path}:source"] = sha256_canonical_json({"source": _read(root, path, optional=True)})
    return tuple(sorted(entries.items()))


def guard_violations(root, rapid_dir, rules, guard):
    """New protected sources are welcome. Losing a prior obligation requires a separate policy change."""
    if not guard:
        return []
    try:
        current = dict(design_snapshot(root, rapid_dir, rules))
    except (OSError, ValueError, RuntimeError) as exc:
        return [DesignViolation("design-guard", CONFIG, 1, "", str(exc))]
    problems = []
    for key, digest in guard:
        if current.get(key) != digest:
            problems.append(DesignViolation(
                "design-guard", key.partition(":")[0], 1, key,
                tr("Protected design input changed or disappeared: {key}. Restore it or review the policy separately.")
                .format(key=key)))
    return problems
