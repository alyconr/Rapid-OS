"""Immutable, opt-in design constraints. Absent fields stay absent in previously issued contracts."""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import keyword
import re
from typing import Callable, Mapping

from rapid_os.domain.architecture import Violation
from rapid_os.domain.design_scope import matches_scope, validate_scope
from rapid_os.domain import python_design

_SYMBOL = re.compile(r"(?:[A-Za-z_]\w*/)*[A-Za-z_]\w*\.py:[A-Za-z_]\w*")
_TEST = re.compile(r"(?:[A-Za-z_]\w*/)*[A-Za-z_]\w*\.py::(?:[A-Za-z_]\w*::)?test_\w+")
_LISTS = {"methods", "implementations", "adapters", "forbidden_imports", "enforce"}
LAYER_CHECKS = ("single-responsibility", "dependency-inversion", "repository")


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
        if self.scope:
            validate_scope(self.scope, self.class_pattern)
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
        names = (*self.adapters, *self.methods, self.method, self.parameter)
        if any(not _identifier(name) for name in names if name) or self.parameter == "self":
            raise ValueError(f"{self.kind}: expected Python identifiers.")
        if any(name.startswith("_") for name in self.methods):
            raise ValueError(f"{self.kind}: methods must be public.")
        if any(not all(_identifier(p) for p in name.split(".")) for name in self.forbidden_imports):
            raise ValueError(f"{self.kind}: forbidden_imports must contain Python module names.")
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
        return f"{self.kind} {self.scope or self.target}: {VERIFIERS[self.kind].guidance} " + ", ".join(details)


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
    "strategy": Verifier(_INJECTION | {"implementations"}, frozenset(), python_design.check_injection,
                         "Delegate to injected strategies and exercise all of them through the context."),
    "factory": Verifier(_IMPLEMENTATIONS | {"port", "consumer"}, frozenset(), python_design.check_factory,
                        "Create every declared product through the factory from the consumer."),
    "layer": Verifier(frozenset({"kind", "scope"}), frozenset({"enforce", "forbidden_imports"}),
                      python_design.check_layer, "Check every matching Python file, including new files."),
}


def parse_rules(raw: object) -> tuple[DesignRule, ...]:
    if not isinstance(raw, (list, tuple)):
        raise ValueError("design_rules must be a list.")
    rules = []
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
        if rule not in rules:
            rules.append(rule)
    return tuple(rules)


def supported_rules(stack: str) -> list[str]:
    return sorted(kind for kind, verifier in VERIFIERS.items() if verifier.stack == stack)


@dataclass
class DesignReport:
    violations: list[Violation]
    coverage: list[dict[str, object]]
    bound: list[DesignRule]


def evaluate_design(rules: tuple[DesignRule, ...], sources: Mapping[str, str]) -> DesignReport:
    """Freeze selectors in the contract, resolve their targets against the current sources each time."""
    report = DesignReport([], [], [])
    for rule in rules:
        if not rule.scope:
            report.violations.extend(python_design.named_dependencies(rule, sources))
            report.bound.append(rule)
            continue
        matched = {p: sources[p] for p in sorted(sources) if matches_scope(rule.scope, p)}
        counts = {"kind": rule.kind, "scope": rule.scope, "files": len(matched)}
        report.coverage.append(counts)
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
    DesignRule(kind="strategy", **_PAY, implementations=_PRODUCTS, test=_TEST_FILE + "test_strategies"),
    DesignRule(kind="factory", target=f"{_APP}/factory.py:GatewayFactory", method="create", port=_GATEWAY,
               consumer=f"{_APP}/checkout.py:Checkout", implementations=_PRODUCTS, test=_TEST_FILE + "test_factory"),
    DesignRule(kind="layer", scope="app/modules/*/application/**", enforce=LAYER_CHECKS),
)
