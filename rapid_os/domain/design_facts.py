"""Language-neutral declarations and static design constraints."""

from dataclasses import dataclass
from fnmatch import fnmatchcase
import re
from typing import NamedTuple

from rapid_os.core.i18n import tr
from rapid_os.domain.architecture import Violation


@dataclass(frozen=True)
class DesignViolation(Violation):
    def to_line(self) -> str:
        return f"RAPID1420 {self.file}:{self.line} [{self.rule}] {self.message}"


class Fact(NamedTuple):
    kind: str
    line: int
    name: str
    owner: str = ""


_STORAGE = {
    "java": ("java.sql", "javax.persistence", "jakarta.persistence", "org.springframework.data"),
    "typescript": ("@prisma/client", "typeorm", "drizzle-orm", "kysely", "pg", "mysql2", "mongoose", "sequelize"),
}


def check_facts(rule, files, coverage):
    findings = []
    label = f"custom:{rule.id}" if rule.kind == "custom" else rule.kind
    methods = rule.required_methods or rule.forbidden_methods
    pattern = rule.class_pattern or "*"
    selected = 0
    node = rule.language in ("typescript", "javascript")
    delimiter = "/" if node else "."

    def forbidden(name, prefixes):
        return any(name == prefix or name.startswith(prefix + delimiter) for prefix in prefixes)

    def report(path, line, symbol, message, kind=label):
        findings.append(DesignViolation(kind, path, line, symbol, message))

    for path, facts in files.items():
        declared = {}
        public = {}
        ports = {fact.name for fact in facts if fact.kind == "port"}
        for fact in facts:
            name, line = fact.name, fact.line
            if fact.kind == "error":
                report(path, line, path, name)
            elif fact.kind == "import":
                kind = None
                if forbidden(name, rule.forbidden_imports):
                    kind = label
                elif "dependency-inversion" in rule.enforce and "infrastructure" in re.split(r"[./]", name):
                    kind = "dependency-inversion"
                elif "repository" in rule.enforce and forbidden(name, _STORAGE["typescript" if node else "java"]):
                    kind = "repository"
                if kind:
                    report(path, line, name, tr("move dependency {name} out of this module").format(name=name), kind)
            elif fact.kind == "call" and name in rule.forbidden_calls:
                report(path, line, name, tr("forbidden call to {name}").format(name=name))
            elif fact.kind in ("method", "hidden"):
                declared.setdefault(fact.owner, {})[name] = line
                if fact.kind == "method":
                    public.setdefault(fact.owner, set()).add(name)
        for cls in facts:
            if cls.kind != "class" or not fnmatchcase(cls.name, pattern):
                continue
            selected += 1
            names = declared.get(cls.name, {})
            visible = public.get(cls.name, set())
            if "single-responsibility" in rule.enforce and len(visible) > 1 and cls.name not in ports:
                report(path, cls.line, cls.name,
                       tr("{name} exceeds the layer limit of one public method: {methods}").format(
                           name=cls.name, methods=", ".join(sorted(visible))), "single-responsibility")
            for method in rule.required_methods:
                if method not in names:
                    report(path, cls.line, cls.name,
                           tr("{name} must declare {method}").format(name=cls.name, method=method))
            for method in rule.forbidden_methods:
                if method in names:
                    report(path, names[method], cls.name,
                           tr("{name} must not declare {method}").format(name=cls.name, method=method))
    if not files and rule.kind == "custom":
        report(rule.scope, 1, rule.scope, tr("no source files match this scope"))
    elif methods and not selected:
        report(rule.scope, 1, pattern, tr("no top-level class matching {pattern} in this scope").format(pattern=pattern))
    if coverage is not None and methods:
        coverage["classes"] = selected
        if rule.class_pattern:
            coverage["class_pattern"] = pattern
    return findings
