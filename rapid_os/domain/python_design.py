"""Mechanical Python design checks. Inspect syntax without importing project code."""

from __future__ import annotations

import ast
from fnmatch import fnmatchcase
from pathlib import PurePosixPath
from typing import TYPE_CHECKING, Mapping

from rapid_os.core.i18n import tr
from rapid_os.domain.architecture import Violation
from rapid_os.domain.design_facts import DesignViolation, Fact, check_facts

if TYPE_CHECKING:
    from rapid_os.domain.design_rules import DesignRule

_STORAGE = ("sqlalchemy", "sqlmodel", "sqlite3", "asyncpg", "psycopg", "psycopg2", "pymongo")
_STORAGE_KINDS = ("repository", "unit-of-work")
_ABSTRACT_BASES = {"typing.Protocol", "typing_extensions.Protocol", "abc.ABC"}
# Shallow immutability is not enough when a field holds a mutable container.
_MUTABLE = frozenset({
    "list", "dict", "set", "bytearray", "typing.List", "typing.Dict", "typing.Set", "typing.DefaultDict",
    "typing.MutableMapping", "typing.MutableSequence", "typing.MutableSet", "collections.defaultdict",
    "collections.OrderedDict", "collections.deque", "collections.abc.MutableMapping",
    "collections.abc.MutableSequence", "collections.abc.MutableSet",
})
_VALIDATORS = frozenset({"pydantic.field_validator", "pydantic.model_validator"})


class _Invalid(ValueError):
    def __init__(self, symbol: str, message: str, line: int = 1):
        super().__init__(message)
        self.symbol = symbol
        self.line = line


def _verify(check):
    def inspect(rule: DesignRule, sources: Mapping[str, str]) -> list[Violation]:
        try:
            check(rule, sources)
        except _Invalid as exc:
            return [DesignViolation(rule.kind, exc.symbol.split(":")[0], exc.line,
                                    rule.port or rule.target, f"{exc.symbol}: {exc}")]
        return []
    return inspect


def _name(node: ast.AST | None) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return f"{_name(node.value)}.{node.attr}"
    return ""


def _imported_names(tree: ast.Module) -> dict[str, str]:
    names = {}
    for node in tree.body:
        if isinstance(node, ast.ImportFrom):
            for item in node.names:
                prefix = "." * node.level + (node.module + "." if node.module else "")
                names[item.asname or item.name] = prefix + item.name
        elif isinstance(node, ast.Import):
            for item in node.names:
                if item.asname:
                    names[item.asname] = item.name
    return names


def _resolve(name: str, aliases: dict[str, str]) -> str:
    first, dot, rest = name.partition(".")
    return aliases.get(first, first) + dot + rest


def _reference(annotation: ast.AST | None, aliases: dict[str, str], source: str, symbol: str) -> bool:
    name = (annotation.value if isinstance(annotation, ast.Constant) and isinstance(annotation.value, str)
            else _name(annotation))
    path, port = symbol.split(":")
    target = source.split(":")[0]
    if target == path and name == port and name not in aliases:
        return True
    qualified = _resolve(name, aliases)
    if not qualified.endswith("." + port):
        return False
    module = qualified[:-(len(port) + 1)]
    if module.startswith("."):
        depth = len(module) - len(module.lstrip("."))
        parents = PurePosixPath(target).parents
        if depth > len(parents):
            return False
        if not module.lstrip("."):
            return False
        resolved = parents[depth - 1] / module.lstrip(".").replace(".", "/")
        return resolved.with_suffix(".py").as_posix() == path
    return path.removesuffix(".py").replace("/", ".") in (module, "backend." + module)


def _methods(cls: ast.ClassDef):
    return [m for m in cls.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))]


def _parse(path, text):
    try:
        return ast.parse(text, filename=path)
    except (ValueError, SyntaxError, RecursionError) as exc:
        raise _Invalid(path, str(exc), getattr(exc, "lineno", None) or 1) from exc


def _imports(tree):
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            prefix = node.module + "." if isinstance(node, ast.ImportFrom) and node.module else ""
            for item in node.names:
                yield node, prefix + item.name


def _forbidden(name, prefixes):
    return any(name == lib or name.startswith(lib + ".") for lib in prefixes)


def _scoped_modules(rule, sources, errors):
    for path, source in sources.items():
        try:
            yield path, _parse(path, source)
        except _Invalid as exc:
            errors.append(DesignViolation(rule.kind, path, exc.line, rule.scope, str(exc)))


def _module_violations(rule, path, tree):
    """Check the whole module, including local imports and modules without classes."""
    for node, name in _imports(tree):
        if _forbidden(name, rule.forbidden_imports):
            kind = rule.kind
        elif (rule.kind in _STORAGE_KINDS or "repository" in rule.enforce) and _forbidden(name, _STORAGE):
            kind = rule.kind if rule.kind in _STORAGE_KINDS else "repository"
        elif "dependency-inversion" in rule.enforce and "infrastructure" in name.split("."):
            kind = "dependency-inversion"
        else:
            continue
        yield DesignViolation(kind, path, node.lineno, name,
                              tr("move dependency {name} out of this module").format(name=name))


def named_dependencies(rule: DesignRule, sources):
    """Class checks report unreadable or missing targets. Check file-level dependencies once."""
    if not rule.forbidden_imports and rule.kind not in _STORAGE_KINDS:
        return []
    path = rule.target.split(":")[0]
    if path not in sources:
        return []
    try:
        tree = _parse(path, sources[path])
    except _Invalid:
        return []
    return list(_module_violations(rule, path, tree))


def _is_port(cls: ast.ClassDef, aliases: dict[str, str]) -> bool:
    """A direct Protocol, or a direct ABC whose public methods are all abstract."""
    bases = {_resolve(_name(b.value if isinstance(b, ast.Subscript) else b), aliases) for b in cls.bases}
    if bases & {"typing.Protocol", "typing_extensions.Protocol"}:
        return True
    meta = {_resolve(_name(k.value), aliases) for k in cls.keywords if k.arg == "metaclass"}
    if "abc.ABC" not in bases and "abc.ABCMeta" not in meta:
        return False
    return all(any(_resolve(_name(d), aliases) == "abc.abstractmethod" for d in m.decorator_list)
               for m in _methods(cls) if not m.name.startswith("_"))


def check_layer(rule: DesignRule, sources):
    errors = []
    for path, tree in _scoped_modules(rule, sources, errors):
        errors.extend(_module_violations(rule, path, tree))
        if "single-responsibility" in rule.enforce:
            aliases = _imported_names(tree)
            for cls in tree.body:
                if not isinstance(cls, ast.ClassDef) or _is_port(cls, aliases):
                    continue
                public = {m.name for m in _methods(cls) if not m.name.startswith("_")}
                if len(public) > 1:
                    errors.append(DesignViolation(
                        "single-responsibility", path, cls.lineno, rule.scope,
                        tr("{name} exceeds the layer limit of one public method: {methods}").format(
                            name=cls.name, methods=", ".join(sorted(public)))))
    return errors


def check_custom(rule: DesignRule, sources, *, coverage=None):
    files = {}
    for path, source in sources.items():
        try:
            tree = _parse(path, source)
        except _Invalid as exc:
            files[path] = [Fact("error", exc.line, str(exc))]
            continue
        facts = [Fact("import", node.lineno, name) for node, name in _imports(tree)]
        if rule.forbidden_calls:
            aliases = _imported_names(tree)
            facts.extend(Fact("call", call.lineno, _resolve(_name(call.func), aliases))
                         for call in ast.walk(tree) if isinstance(call, ast.Call))
        for cls in tree.body:
            if isinstance(cls, ast.ClassDef):
                facts.append(Fact("class", cls.lineno, cls.name))
                facts.extend(Fact("method", method.lineno, method.name, cls.name)
                             for method in cls.body if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)))
        files[path] = facts
    return check_facts(rule, files, coverage)


def scoped_targets(rule: DesignRule, sources):
    targets, errors = [], []
    for path, tree in _scoped_modules(rule, sources, errors):
        if rule.forbidden_imports or rule.kind in _STORAGE_KINDS:
            errors.extend(_module_violations(rule, path, tree))
        targets.extend(f"{path}:{cls.name}" for cls in tree.body
                       if isinstance(cls, ast.ClassDef) and fnmatchcase(cls.name, rule.class_pattern or "*"))
    if not targets and not errors:
        errors.append(DesignViolation(
            rule.kind, rule.scope, 1, rule.scope,
            tr("no top-level class matching {pattern} in this scope").format(pattern=rule.class_pattern or "*")))
    return targets, errors


class _Class:
    def __init__(self, symbol: str, sources: Mapping[str, str]):
        self.symbol = symbol
        self.path, self.name = symbol.split(":")
        if self.path not in sources:
            raise _Invalid(symbol, tr("missing or unreadable source file"))
        self.tree = _parse(self.path, sources[self.path])
        matches = [n for n in self.tree.body if isinstance(n, ast.ClassDef) and n.name == self.name]
        if len(matches) != 1:
            raise _Invalid(symbol, tr("expected one top-level class"))
        self.node = matches[0]
        self.aliases = _imported_names(self.tree)
        self.methods = {}
        for method in _methods(self.node):
            if method.name in self.methods:
                self.fail(tr("ambiguous method {name}").format(name=method.name), method)
            self.methods[method.name] = method
        self.public = {name for name in self.methods if not name.startswith("_")}

    def fail(self, message, node=None):
        raise _Invalid(self.symbol, message, (node or self.node).lineno)

    def require_port(self, required):
        bases = {_resolve(_name(base), self.aliases) for base in self.node.bases}
        protocol = bool(bases & {"typing.Protocol", "typing_extensions.Protocol"})
        abstract_methods = {m.name for m in self.methods.values()
                            if any(_resolve(_name(d), self.aliases) == "abc.abstractmethod"
                                   for d in m.decorator_list)}
        for name in sorted(required):
            if name not in self.methods or not (protocol or ("abc.ABC" in bases and name in abstract_methods)):
                self.fail(tr("declare {name} on a Protocol or as an ABC abstract method").format(
                    name=f"{self.name}.{name}"))
        if not required:
            self.fail(tr("declare a public port operation"))


@_verify
def check_surface(rule: DesignRule, sources):
    cls = _Class(rule.target, sources)
    if rule.kind == "interface-segregation":
        cls.require_port(rule.methods)
        if any(_resolve(_name(b), cls.aliases) not in _ABSTRACT_BASES for b in cls.node.bases):
            cls.fail(tr("declare the interface directly without inherited operations"))
    if cls.public != set(rule.methods):
        cls.fail(tr("expected public methods {expected}, found {actual}").format(
            expected=", ".join(rule.methods), actual=", ".join(sorted(cls.public)) or "-"))


def _signature(method):
    """Conservative contract: same calling shape, parameter names, optionality, and sync/async kind."""
    args = method.args
    positional = args.posonlyargs + args.args
    return (isinstance(method, ast.AsyncFunctionDef), len(args.posonlyargs),
            tuple(a.arg for a in positional), len(args.defaults),
            tuple(sorted((a.arg, d is None) for a, d in zip(args.kwonlyargs, args.kw_defaults))),
            bool(args.vararg), bool(args.kwarg))


def _implementations(rule: DesignRule, port: _Class, sources):
    port.require_port(port.public)
    for symbol in rule.implementations:
        impl = _Class(symbol, sources)
        for name in sorted(port.public):
            operation = impl.methods.get(name)
            if operation is None or _signature(operation) != _signature(port.methods[name]):
                impl.fail(tr("match the calling signature of {name}").format(name=f"{port.name}.{name}"), operation)
            body = [s for s in operation.body if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))]
            if (not body or all(isinstance(s, ast.Pass) for s in body)
                    or any(isinstance(s, ast.Raise) and _name(s.exc.func if isinstance(s.exc, ast.Call)
                                                               else s.exc) == "NotImplementedError" for s in body)
                    or any(_resolve(_name(d), impl.aliases) == "abc.abstractmethod" for d in operation.decorator_list)):
                impl.fail(tr("implement {name} instead of leaving a stub").format(name=name), operation)


@_verify
def check_substitution(rule: DesignRule, sources):
    port = _Class(rule.target, sources)
    port.require_port([rule.method])
    _implementations(rule, port, sources)


def _concrete_names(rule: DesignRule):
    return set(rule.adapters) | {s.split(":")[1] for s in rule.implementations}


def _check_extension_point(cls, rule, field, assignment):
    """Permit calls through the port. Reject selection by identity, type, flags, aliases or name."""
    allowed = {assignment}
    for call in ast.walk(cls.node):
        if isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and call.func.attr == rule.method:
            allowed.add(call.func.value)
    concrete = _concrete_names(rule)
    for node in ast.walk(cls.node):
        if not isinstance(node, (ast.Name, ast.Attribute)) or not isinstance(node.ctx, ast.Load):
            continue
        name = _name(node)
        if name in (field, rule.parameter) and node not in allowed:
            cls.fail(tr("use {field} only through the declared operation").format(field=field), node)
        if _resolve(name, cls.aliases).split(".")[-1] in concrete:
            cls.fail(tr("remove the concrete dependency {name} from the extension point").format(name=name), node)


@_verify
def check_injection(rule: DesignRule, sources):
    target = _Class(rule.target, sources)
    port = _Class(rule.port, sources)
    port.require_port([rule.method, "rollback"] if rule.kind == "unit-of-work" else [rule.method])
    if rule.kind == "cqrs":
        writes = sorted(set(port.methods) & set(rule.forbidden_methods))
        if writes:
            port.fail(tr("keep write operations off the read port: {names}").format(names=", ".join(writes)),
                      port.methods[writes[0]])
    if rule.implementations:
        _implementations(rule, port, sources)
    init = target.methods.get("__init__")
    hint = tr("inject {parameter}: {port} in __init__ without a default").format(
        parameter=rule.parameter, port=port.name)
    if not init:
        target.fail(hint)
    args = init.args
    positional = args.posonlyargs + args.args
    required = positional[:len(positional) - len(args.defaults)]
    required.extend(a for a, default in zip(args.kwonlyargs, args.kw_defaults) if default is None)
    if not any(a.arg == rule.parameter and _reference(a.annotation, target.aliases, rule.target, rule.port)
               for a in required):
        target.fail(hint, init)

    assignments = []
    for stmt in init.body:
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
            dest = stmt.targets[0]
        elif isinstance(stmt, ast.AnnAssign):
            dest = stmt.target
        else:
            continue
        if isinstance(dest, ast.Attribute) and _name(dest.value) == "self" and _name(stmt.value) == rule.parameter:
            assignments.append((dest, stmt.value))
    if len(assignments) != 1:
        target.fail(tr("store {parameter} directly on self in __init__").format(parameter=rule.parameter), init)
    dest, assignment = assignments[0]
    field = _name(dest)
    if rule.kind in ("strategy", "open-closed"):
        _check_extension_point(target, rule, field, assignment)
    operation = rule.operation
    if rule.kind == "decorator":
        operation = rule.method
        wrapper = target.methods.get(operation)
        if not wrapper or _signature(wrapper) != _signature(port.methods[operation]):
            target.fail(tr("match the calling signature of {name}").format(name=f"{port.name}.{operation}"), wrapper)
        body = [s for s in wrapper.body if not isinstance(s, ast.Pass)
                and not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))]
        if len(body) == 1 and isinstance(body[0], (ast.Return, ast.Expr)):
            value = body[0].value
            if isinstance(value, ast.Await):
                value = value.value
            if isinstance(value, ast.Call) and _name(value.func) == f"{field}.{operation}":
                target.fail(tr("add behavior around the delegated call"), wrapper)
    delegated = False
    forbidden = _concrete_names(rule)
    for method in target.methods.values():
        for node in ast.walk(method):
            if isinstance(node, ast.Attribute) and isinstance(node.ctx, (ast.Store, ast.Del)):
                if node is not dest and _name(node) == field:
                    target.fail(tr("do not overwrite {field}").format(field=field), node)
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store) and method is init:
                if node.id == rule.parameter:
                    target.fail(tr("do not overwrite {field}").format(field=rule.parameter), node)
            if not isinstance(node, ast.Call):
                continue
            attribute = node.func.attr if isinstance(node.func, ast.Attribute) else ""
            if (rule.kind == "unit-of-work" and attribute in ("commit", "rollback", rule.method)
                    and _name(node.func.value) != field):
                target.fail(tr("commit and roll back only through the injected {field}").format(field=field), node)
            if rule.kind == "cqrs" and attribute in rule.forbidden_methods:
                target.fail(tr("do not call the write operation {name} from a query").format(name=attribute), node)
            if isinstance(node.func, ast.Attribute) and node.func.attr == rule.method:
                if _name(node.func.value) != field:
                    target.fail(tr("delegate to the injected {call}").format(call=f"{field}.{rule.method}"), node)
                delegated |= method is not init and (not operation or method.name == operation)
            callee = _resolve(_name(node.func), target.aliases).split(".")[-1]
            if callee in forbidden:
                target.fail(tr("construct {adapter} outside {target} and inject dependencies").format(
                    adapter=callee, target=target.name), node)
    if not delegated:
        target.fail(tr("call {call} in the use case").format(call=f"{field}.{rule.method}"))
    if rule.kind == "cqrs" and not any(
            isinstance(node, ast.Return) and node.value is not None
            and not (isinstance(node.value, ast.Constant) and node.value.value is None)
            for method in target.methods.values() if method is not init for node in ast.walk(method)):
        target.fail(tr("return the query result"))


def _decorator_name(node, aliases):
    return _resolve(_name(node.func if isinstance(node, ast.Call) else node), aliases)


def _frozen_model_config(statement, aliases):
    """Pydantic v2: `model_config = ConfigDict(frozen=True)` or the equivalent dict literal, annotated or not."""
    if isinstance(statement, ast.Assign):
        targets, value = statement.targets, statement.value
    elif isinstance(statement, ast.AnnAssign):
        targets, value = [statement.target], statement.value
    else:
        return False
    if [_name(t) for t in targets] != ["model_config"]:
        return False
    if isinstance(value, ast.Call) and _resolve(_name(value.func), aliases) == "pydantic.ConfigDict":
        return any(k.arg == "frozen" and isinstance(k.value, ast.Constant) and k.value.value is True
                   for k in value.keywords)
    return isinstance(value, ast.Dict) and any(
        isinstance(k, ast.Constant) and k.value == "frozen" and isinstance(v, ast.Constant) and v.value is True
        for k, v in zip(value.keys, value.values))


def _annotation(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        try:
            return ast.parse(node.value, mode="eval").body
        except SyntaxError:
            return node
    return node


@_verify
def check_value_object(rule: DesignRule, sources):
    cls = _Class(rule.target, sources)
    dataclass = next((d for d in cls.node.decorator_list
                      if _decorator_name(d, cls.aliases) == "dataclasses.dataclass"), None)
    if dataclass is not None:
        frozen = isinstance(dataclass, ast.Call) and any(
            k.arg == "frozen" and isinstance(k.value, ast.Constant) and k.value.value is True
            for k in dataclass.keywords)
        validators = [cls.methods.get("__post_init__")]
    elif any(_resolve(_name(base), cls.aliases) == "pydantic.BaseModel" for base in cls.node.bases):
        frozen = any(_frozen_model_config(statement, cls.aliases) for statement in cls.node.body)
        validators = [m for m in cls.methods.values()
                      if any(_decorator_name(d, cls.aliases) in _VALIDATORS for d in m.decorator_list)]
    else:
        frozen, validators = False, []
    if not frozen:
        cls.fail(tr("declare {name} as a frozen dataclass or a frozen pydantic model").format(name=cls.name))
    for statement in cls.node.body:
        if isinstance(statement, ast.AnnAssign) and _name(statement.target) != "model_config":
            if any(_resolve(_name(node), cls.aliases) in _MUTABLE for node in ast.walk(_annotation(statement.annotation))):
                cls.fail(tr("use an immutable type for {field}").format(field=_name(statement.target)), statement)
    if not any(method and any(isinstance(node, ast.Raise) for node in ast.walk(method)) for method in validators):
        cls.fail(tr("validate the value and raise an error for invalid input"))
    for method in cls.methods.values():
        if method.name == "__post_init__":
            continue
        for node in ast.walk(method):
            stored = (isinstance(node, ast.Attribute) and isinstance(node.ctx, (ast.Store, ast.Del))
                      and _name(node.value) == "self")
            if stored or (isinstance(node, ast.Call) and _name(node.func) in (
                    "object.__setattr__", "object.__delattr__", "setattr", "delattr")):
                cls.fail(tr("do not modify {name} after it is created").format(name=cls.name), node)


@_verify
def check_factory(rule: DesignRule, sources):
    factory = _Class(rule.target, sources)
    consumer = _Class(rule.consumer, sources)
    port = _Class(rule.port, sources)
    _implementations(rule, port, sources)
    create = factory.methods.get(rule.method)
    if not create or not _reference(create.returns, factory.aliases, rule.target, rule.port):
        factory.fail(tr("declare {method} returning {port}").format(method=rule.method, port=port.name))
    products = set()
    for node in ast.walk(create):
        if not isinstance(node, ast.Return):
            continue
        product = next((s for s in rule.implementations if isinstance(node.value, ast.Call)
                        and _reference(node.value.func, factory.aliases, rule.target, s)), None)
        if not product:
            factory.fail(tr("return a declared product directly from the factory"), node)
        products.add(product)
    if products != set(rule.implementations):
        factory.fail(tr("missing factory products {names}").format(
            names=", ".join(sorted(set(rule.implementations) - products))), create)
    delegated = False
    for call in ast.walk(consumer.node):
        if isinstance(call, ast.Call):
            callee = _resolve(_name(call.func), consumer.aliases).split(".")[-1]
            if callee in _concrete_names(rule):
                consumer.fail(tr("construct {adapter} outside {target} and inject dependencies").format(
                    adapter=callee, target=consumer.name), call)
            delegated |= isinstance(call.func, ast.Attribute) and call.func.attr == rule.method
    if not delegated:
        consumer.fail(tr("call {call} in the use case").format(call=f"{factory.name}.{rule.method}"))
