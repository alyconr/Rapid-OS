"""Immutable, opt-in design constraints. Absent fields stay absent in previously issued contracts."""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import keyword
import re
from typing import Callable, Mapping

from rapid_os.domain.architecture import Violation
from rapid_os.domain.design_facts import DesignViolation, check_facts
from rapid_os.domain.design_scope import EXTENSIONS, matches_scope, validate_scope
from rapid_os.domain import python_design

_SYMBOL = re.compile(r"(?:[A-Za-z_]\w*/)*[A-Za-z_]\w*\.py:[A-Za-z_]\w*")
_TEST = re.compile(r"(?:[A-Za-z_]\w*/)*[A-Za-z_]\w*\.py::(?:[A-Za-z_]\w*::)?test_\w+")
_CUSTOM_LISTS = frozenset({"required_methods", "forbidden_methods", "forbidden_calls"})
_LISTS = {"methods", "implementations", "adapters", "forbidden_imports", "enforce"} | _CUSTOM_LISTS
LAYER_CHECKS = ("single-responsibility", "dependency-inversion", "repository")
# Every level keeps the domain free of framework and persistence libraries and adds application checks.
# Behavioral pattern rules name concrete classes and pytest cases, so no level can generate them.
DESIGN_LEVELS = {
    "basic": (),
    "standard": ("dependency-inversion", "repository"),
    "strict": ("dependency-inversion", "repository", "single-responsibility"),
}
DESIGN_LEVEL_SUMMARIES = {
    "basic": "The domain layer imports none of the framework and persistence libraries in architecture.json",
    "standard": "Basic, plus application code imports neither infrastructure modules nor known storage libraries",
    "strict": "Standard, plus each application class other than a port has at most one public method",
}


def _identifier(name: str) -> bool:
    return name.isidentifier() and not keyword.iskeyword(name)


@dataclass(frozen=True)
class DesignRule:
    kind: str
    target: str = ""
    port: str = ""
    parameter: str = ""
    method: str = ""
    test: str = ""
    adapters: tuple[str, ...] = ()
    methods: tuple[str, ...] = ()
    forbidden_imports: tuple[str, ...] = ()
    implementations: tuple[str, ...] = ()
    consumer: str = ""
    scope: str = ""
    class_pattern: str = ""
    enforce: tuple[str, ...] = ()
    id: str = ""
    required_methods: tuple[str, ...] = ()
    forbidden_methods: tuple[str, ...] = ()
    forbidden_calls: tuple[str, ...] = ()
    language: str = ""
    operation: str = ""

    def __post_init__(self):
        if not isinstance(self.kind, str) or self.kind not in VERIFIERS:
            raise ValueError(f"Unsupported design_rules kind '{self.kind}'. Supported: {', '.join(VERIFIERS)}.")
        verifier = VERIFIERS[self.kind]
        for field, value in asdict(self).items():
            if field in _LISTS:
                if not isinstance(value, (list, tuple)) or any(
                    not isinstance(v, str) or not 0 < len(v) <= 400 for v in value
                ):
                    raise ValueError(f"{self.kind}: {field} must be a list of names.")
                object.__setattr__(self, field, tuple(sorted(set(value))))
            elif not isinstance(value, str) or len(value) > 400:
                raise ValueError(f"{self.kind}: {field} must be a string of at most 400 characters.")
        verifier.validate_fields(self.kind, set(self.to_dict()))
        if self.language and self.language not in EXTENSIONS:
            raise ValueError(f"Unsupported design language: {self.language}.")
        if self.scope:
            validate_scope(self.scope, self.class_pattern)
        identifier = _identifier if self.language in ("", "python") else str.isidentifier
        if self.kind == "custom":
            if not re.fullmatch(r"[a-z][a-z0-9_-]*(?:\.[a-z0-9_-]+)*", self.id) or len(self.id) > 80:
                raise ValueError("custom: id must use lowercase letters, digits, dots, underscores or hyphens.")
            if not (self.required_methods or self.forbidden_methods):
                if self.class_pattern:
                    raise ValueError("custom: class_pattern requires a method constraint.")
                if not (self.forbidden_imports or self.forbidden_calls):
                    raise ValueError("custom: declare at least one constraint.")
            if set(self.required_methods).intersection(self.forbidden_methods):
                raise ValueError("custom: a method cannot be both required and forbidden.")
            if any(not all(identifier(p) for p in name.split(".")) for name in self.forbidden_calls):
                raise ValueError("custom: forbidden_calls must contain names such as print or os.system.")
        if self.kind == "layer":
            if not self.enforce and not self.forbidden_imports:
                raise ValueError("layer needs enforce or forbidden_imports.")
            if set(self.enforce) - set(LAYER_CHECKS):
                raise ValueError(f"Unknown layer check. Choose from {', '.join(LAYER_CHECKS)}.")
        for symbol in self.symbols:
            if not _SYMBOL.fullmatch(symbol):
                raise ValueError(f"{self.kind}: expected project-relative path.py:Class, got {symbol!r}.")
        if self.test and not _TEST.fullmatch(self.test):
            raise ValueError("design_rules test must name one pytest case, e.g. tests/test_pay.py::test_fake.")
        names = (*self.adapters, *self.methods, *self.required_methods, *self.forbidden_methods,
                 self.method, self.parameter, self.operation)
        if any(not identifier(name) for name in names if name) or self.parameter == "self":
            raise ValueError(f"{self.kind}: expected identifiers.")
        if any(name.startswith("_") for name in self.methods):
            raise ValueError(f"{self.kind}: methods must be public.")
        if self.language in ("typescript", "javascript"):
            if any(not re.fullmatch(r"[\w@.:/-]+", n) for n in self.forbidden_imports):
                raise ValueError("Expected module specifiers such as node:fs or @prisma/client.")
        elif any(not all(identifier(p) for p in name.split(".")) for name in self.forbidden_imports):
            raise ValueError(f"{self.kind}: forbidden_imports must contain module names.")
        if self.kind == "adapter" and (self.operation == self.method or self.operation.startswith("_")):
            raise ValueError("adapter: operation must be public and different from method.")
        if self.kind == "unit-of-work" and self.method == "rollback":
            raise ValueError("unit-of-work: method names the commit operation. The port must also declare rollback.")
        if self.kind == "cqrs" and self.method in self.forbidden_methods:
            raise ValueError("cqrs: the read operation cannot also be a forbidden write operation.")
        if self.kind in ("strategy", "liskov-substitution") and len(self.implementations) < 2:
            raise ValueError(f"{self.kind} requires at least two distinct implementations.")
        if (self.port or self.target) in self.implementations:
            raise ValueError(f"{self.kind}: an abstraction cannot be its own implementation.")
        if self.consumer and self.consumer == self.target:
            raise ValueError("factory: the consumer and the factory must be distinct.")

    @property
    def symbols(self) -> tuple[str, ...]:
        return tuple(s for s in (self.target, self.port, self.consumer, *self.implementations) if s)

    def to_dict(self) -> dict[str, object]:
        return {k: list(v) if k in _LISTS else v for k, v in asdict(self).items() if v}

    def describe(self) -> str:
        # This text is part of the immutable spec's artifact digest.
        if self.kind == "injected-port" and not self.scope:
            forbidden = f" Do not construct {', '.join(self.adapters)} here." if self.adapters else ""
            return (f"{self.kind} {self.target}: inject {self.parameter}: {self.port} in __init__, "
                    f"delegate {self.method} to it.{forbidden} Required pytest case: {self.test}.")
        details = []
        for key, value in self.to_dict().items():
            if key not in ("kind", "target", "scope"):
                details.append(f"{key}={', '.join(value) if isinstance(value, list) else value}")
        guidance = VERIFIERS[self.kind].guidance
        if self.language and self.kind == "layer":
            guidance = f"Check every matching {self.language} file, including new files."
        return f"{self.kind} {self.scope or self.target}: {guidance} " + ", ".join(details)


@dataclass(frozen=True)
class Verifier:
    required: frozenset[str]
    optional: frozenset[str]
    check: Callable[[DesignRule, Mapping[str, str]], list[Violation]]
    guidance: str
    language: str = "python"
    stack: str = "python-fastapi"

    def validate_fields(self, kind: str, fields: set[str]) -> None:
        if "scope" in fields and "target" in self.required:
            if "target" in fields:
                raise ValueError(f"{kind}: choose exactly one of scope and target.")
            fields = (fields - {"scope", "class_pattern"}) | {"target"}
        missing = self.required - fields
        unknown = fields - self.required - self.optional
        if missing or unknown:
            raise ValueError(f"{kind}: missing fields {sorted(missing)}, unexpected fields {sorted(unknown)}.")


_SURFACE = frozenset({"kind", "target", "methods"})
_CALL = frozenset({"kind", "target", "method", "test"})
_INJECTION = _CALL | {"port", "parameter"}
_IMPLEMENTATIONS = _CALL | {"implementations"}
VERIFIERS = {
    "injected-port": Verifier(_INJECTION, frozenset({"adapters"}), python_design.check_injection,
                              "Inject the declared port."),
    "single-responsibility": Verifier(_SURFACE, frozenset({"forbidden_imports"}), python_design.check_surface,
                                      "Keep exactly the declared public operations and respect module boundaries."),
    "open-closed": Verifier(_INJECTION, frozenset({"adapters"}), python_design.check_injection,
                            "Extend by injecting a provider. Avoid selecting it by type or discriminator."),
    "liskov-substitution": Verifier(_IMPLEMENTATIONS, frozenset(), python_design.check_substitution,
                                    "Exercise every implementation of the port under the same contract test."),
    "interface-segregation": Verifier(_SURFACE, frozenset(), python_design.check_surface,
                                      "Expose exactly the declared client operations on this port."),
    "repository": Verifier(_INJECTION | {"implementations"}, frozenset({"forbidden_imports"}),
                           python_design.check_injection, "Delegate storage through the repository port and test a fake."),
    "adapter": Verifier(_INJECTION | {"operation"}, frozenset(), python_design.check_injection,
                        "Translate a public operation into a call to the injected port."),
    "decorator": Verifier(_INJECTION, frozenset(), python_design.check_injection,
                          "Preserve the port signature, add behavior and delegate to the wrapped object."),
    "strategy": Verifier(_INJECTION | {"implementations"}, frozenset(), python_design.check_injection,
                         "Delegate to injected strategies and exercise all of them through the context."),
    "factory": Verifier(_IMPLEMENTATIONS | {"port", "consumer"}, frozenset(), python_design.check_factory,
                        "Create every declared product through the factory from the consumer."),
    "unit-of-work": Verifier(_INJECTION, frozenset({"adapters"}), python_design.check_injection,
                             "Commit and roll back only through the injected unit of work and test it with a fake."),
    "cqrs": Verifier(_INJECTION | {"forbidden_methods"}, frozenset({"adapters"}), python_design.check_injection,
                     "Answer the query through the injected read port, return the result and never call writes."),
    "value-object": Verifier(frozenset({"kind", "target"}), frozenset(), python_design.check_value_object,
                             "Keep the value frozen with immutable fields, validate it on creation and never modify it."),
    "layer": Verifier(frozenset({"kind", "scope"}), frozenset({"enforce", "forbidden_imports", "language"}),
                      python_design.check_layer, "Check every matching Python file, including new files."),
    "custom": Verifier(frozenset({"kind", "id", "scope"}),
                       _CUSTOM_LISTS | {"class_pattern", "forbidden_imports", "language"},
                       python_design.check_custom, "Apply the project's named constraints to matching files."),
}


def parse_rules(raw: object) -> tuple[DesignRule, ...]:
    if not isinstance(raw, (list, tuple)):
        raise ValueError("design_rules must be a list.")
    rules = []
    custom = {}
    for item in raw:
        if isinstance(item, DesignRule):
            rule = item
        else:
            if isinstance(item, dict) and "scope" in item and "kind" not in item:
                item = {"kind": "layer", **item}
            if not isinstance(item, dict) or not isinstance(item.get("kind"), str):
                raise ValueError("Each design_rules entry requires a kind.")
            kind = item["kind"]
            if kind not in VERIFIERS:
                raise ValueError(f"Unsupported design_rules kind '{kind}'. Supported: {', '.join(VERIFIERS)}.")
            VERIFIERS[kind].validate_fields(kind, set(item))
            rule = DesignRule(**item)
        if rule.kind == "custom" and custom.setdefault(rule.id, rule) != rule:
            raise ValueError(f"Conflicting definitions of custom rule '{rule.id}'.")
        if rule not in rules:
            rules.append(rule)
    return tuple(rules)


STACK_LANGUAGES = {
    "python-fastapi": "python", "python-django": "python",
    "node-fastify": "typescript", "node-nestjs": "typescript", "hono": "typescript",
    "java-spring-boot": "java",
}


def supported_rules(stack: str) -> list[str]:
    if stack not in STACK_LANGUAGES:
        return []
    return sorted(kind for kind, verifier in VERIFIERS.items()
                  if verifier.stack == stack or "language" in verifier.optional)


def supports_rule(stack: str, rule: DesignRule) -> bool:
    language = STACK_LANGUAGES.get(stack)
    return rule.kind in supported_rules(stack) and (
        (rule.language or "python") == language or (language == "typescript" and rule.language == "javascript"))


@dataclass
class DesignReport:
    violations: list[Violation]
    coverage: list[dict[str, object]]
    bound: list[DesignRule]


def evaluate_design(rules: tuple[DesignRule, ...], sources: Mapping[str, str], *, analyze=None) -> DesignReport:
    """Freeze selectors in the contract, resolve their targets against the current sources each time."""
    report = DesignReport([], [], [])
    batches = {}
    for language in sorted({r.language for r in rules} - {"", "python"}):
        scopes = [r.scope for r in rules if r.language == language]
        batch = {p: text for p, text in sources.items()
                 if any(matches_scope(s, p, language=language) for s in scopes)}
        try:
            if analyze is None:
                raise ValueError(f"Missing {language} analyzer.")
            batches[language] = analyze(language, batch)
        except ValueError as exc:
            report.violations.append(DesignViolation("analyzer", scopes[0], 1, language, str(exc)))
    for rule in rules:
        if not rule.scope:
            report.violations.extend(python_design.named_dependencies(rule, sources))
            report.bound.append(rule)
            continue
        matched = {p: sources[p] for p in sorted(sources) if matches_scope(rule.scope, p, language=rule.language)}
        counts = {"kind": rule.kind, "scope": rule.scope, "files": len(matched)}
        report.coverage.append(counts)
        if rule.kind == "custom":
            counts["id"] = rule.id
        if rule.language and rule.language != "python":
            counts["language"] = rule.language
            if rule.language in batches:
                facts = {p: batches[rule.language][p] for p in matched}
                report.violations.extend(check_facts(rule, facts, counts))
            continue
        if rule.kind == "custom":
            report.violations.extend(python_design.check_custom(rule, matched, coverage=counts))
            continue
        if rule.kind == "layer":
            report.violations.extend(VERIFIERS[rule.kind].check(rule, matched))
            continue
        targets, errors = python_design.scoped_targets(rule, matched)
        counts["classes"] = len(targets)
        if rule.class_pattern:
            counts["class_pattern"] = rule.class_pattern
        report.violations.extend(errors)
        for target in targets:
            try:
                report.bound.append(replace(rule, scope="", class_pattern="", target=target))
            except ValueError as exc:
                report.violations.append(python_design.DesignViolation(
                    rule.kind, target.split(":")[0], 1, rule.scope, str(exc)))
    for rule in report.bound:
        report.violations.extend(VERIFIERS[rule.kind].check(rule, sources))
    return report


def check_design(rules: tuple[DesignRule, ...], sources: Mapping[str, str]) -> list[Violation]:
    return evaluate_design(rules, sources).violations


_APP = "app/modules/payments/application"
_GATEWAY = f"{_APP}/ports.py:Gateway"
_CHARGE = f"{_APP}/charge.py:Charge"
_PAY = dict(target=_CHARGE, port=_GATEWAY, parameter="gateway", method="pay")
_PRODUCTS = (f"{_APP}/providers.py:Card", f"{_APP}/providers.py:Wallet")
_TEST_FILE = "tests/test_payment.py::"
EXAMPLES = (
    DesignRule(kind="injected-port", **_PAY, test=_TEST_FILE + "test_substitution", adapters=("Stripe",)),
    DesignRule(kind="single-responsibility", target=_CHARGE, methods=("execute",),
               forbidden_imports=("smtplib", "sqlalchemy")),
    DesignRule(kind="open-closed", **_PAY, adapters=("Card", "Wallet"), test=_TEST_FILE + "test_substitution"),
    DesignRule(kind="liskov-substitution", target=_GATEWAY, method="pay", implementations=_PRODUCTS,
               test=_TEST_FILE + "test_contract"),
    DesignRule(kind="interface-segregation", target=_GATEWAY, methods=("pay",)),
    DesignRule(kind="repository", target=f"{_APP}/record.py:RecordPayment", port=f"{_APP}/ports.py:Payments",
               parameter="payments", method="save", implementations=("app/modules/payments/infrastructure/store.py:Store",),
               test=_TEST_FILE + "test_repository"),
    DesignRule(kind="adapter", **_PAY, operation="execute", test=_TEST_FILE + "test_substitution"),
    DesignRule(kind="decorator", target=f"{_APP}/logged.py:LoggedGateway", port=_GATEWAY,
               parameter="gateway", method="pay", test=_TEST_FILE + "test_substitution"),
    DesignRule(kind="strategy", **_PAY, implementations=_PRODUCTS, test=_TEST_FILE + "test_strategies"),
    DesignRule(kind="factory", target=f"{_APP}/factory.py:GatewayFactory", method="create", port=_GATEWAY,
               consumer=f"{_APP}/checkout.py:Checkout", implementations=_PRODUCTS, test=_TEST_FILE + "test_factory"),
    DesignRule(kind="unit-of-work", target=f"{_APP}/settle.py:Settle",
               port="app/modules/payments/domain/ports.py:UnitOfWork",
               parameter="uow", method="commit", test=_TEST_FILE + "test_unit_of_work"),
    DesignRule(kind="cqrs", target=f"{_APP}/totals.py:PaymentTotal", port=f"{_APP}/ports.py:PaymentReader",
               parameter="reader", method="total", forbidden_methods=("delete", "save"), test=_TEST_FILE + "test_query"),
    DesignRule(kind="value-object", target="app/modules/payments/domain/money.py:Money"),
    DesignRule(kind="layer", scope="app/modules/*/application/**", enforce=LAYER_CHECKS),
    DesignRule(kind="custom", id="payments.operations", scope=_APP, class_pattern="*Payment",
               required_methods=("execute",), forbidden_methods=("save",), forbidden_imports=("sqlalchemy",),
               forbidden_calls=("print", "os.system")),
)


def examples_for(language: str, kind: str | None = None) -> list[dict]:
    if language == "python":
        return [e.to_dict() for e in EXAMPLES if not kind or e.kind == kind]
    java = language == "java"
    scope = ("src/main/java/com/example/app" if java else "src/modules") + "/*/application/**"
    examples = (
        DesignRule(kind="layer", language=language, scope=scope, enforce=LAYER_CHECKS),
        DesignRule(kind="custom", language=language, id="payments.operations", scope=scope,
                   class_pattern="*UseCase", required_methods=("execute",),
                   forbidden_imports=("java.sql" if java else "@prisma/client",),
                   forbidden_calls=("System.out.println" if java else "console.log",)),
    )
    return [e.to_dict() for e in examples if not kind or e.kind == kind]
