"""The CLI's examples describe the same executable payment feature."""

import json
from pathlib import Path
import tempfile
import unittest

from rapid_os.domain.design_rules import EXAMPLES, VERIFIERS, check_design, parse_rules
from rapid_os.orchestration.check import _run_design_suite
from tests import test_architecture_baseline as baseline
from tests.test_design_rules import GOOD, HAS_PYTEST, INTERFACE, PYTEST, TEST


APP = "app/modules/payments/application/"
STORE = "app/modules/payments/infrastructure/store.py"
MONEY = "app/modules/payments/domain/money.py"
DOMAIN_PORTS = "app/modules/payments/domain/ports.py"
VALUE = """from dataclasses import dataclass

@dataclass(frozen=True)
class Money:
    amount: int
    currency: str

    def __post_init__(self):
        if self.amount < 0:
            raise ValueError("negative amount")

    def add(self, other: "Money") -> "Money":
        return Money(self.amount + other.amount, self.currency)
"""
PYDANTIC_VALUE = """from pydantic import BaseModel, ConfigDict, field_validator

class Money(BaseModel):
    model_config = ConfigDict(frozen=True)
    amount: int

    @field_validator("amount")
    @classmethod
    def positive(cls, value):
        if value < 0:
            raise ValueError("negative amount")
        return value
"""
SOURCES = {
    APP + "charge.py": GOOD,
    APP + "ports.py": INTERFACE + """
class Payments(Protocol):
    def save(self, amount: int) -> None: ...

class PaymentReader(Protocol):
    def total(self) -> int: ...
""",
    DOMAIN_PORTS: """from typing import Protocol

class PaymentLog(Protocol):
    def append(self, amount: int) -> None: ...

class UnitOfWork(Protocol):
    payments: PaymentLog

    def commit(self) -> None: ...

    def rollback(self) -> None: ...
""",
    APP + "settle.py": """from ..domain.ports import UnitOfWork

class Settle:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def execute(self, amount: int):
        try:
            self.uow.payments.append(amount)
            self.uow.commit()
        except Exception:
            self.uow.rollback()
            raise
""",
    APP + "totals.py": """from .ports import PaymentReader

class PaymentTotal:
    def __init__(self, reader: PaymentReader):
        self.reader = reader

    def execute(self) -> int:
        return self.reader.total()
""",
    MONEY: VALUE,
    APP + "logged.py": """from .ports import Gateway

class LoggedGateway:
    def __init__(self, gateway: Gateway):
        self.gateway = gateway
        self.calls = 0

    def pay(self, amount: int) -> int:
        self.calls += 1
        return self.gateway.pay(amount)
""",
    APP + "providers.py": """class Card:
    def pay(self, amount: int) -> int:
        return amount

class Wallet:
    def pay(self, amount: int) -> int:
        return amount
""",
    APP + "record.py": """from .ports import Payments

class RecordPayment:
    def __init__(self, payments: Payments):
        self.payments = payments

    def execute(self, amount: int):
        self.payments.save(amount)
""",
    STORE: """class Store:
    def __init__(self):
        self.amounts = []

    def save(self, amount: int) -> None:
        self.amounts.append(amount)
""",
    APP + "factory.py": """from .ports import Gateway
from .providers import Card, Wallet

class GatewayFactory:
    def create(self, channel: str) -> Gateway:
        if channel == "card":
            return Card()
        return Wallet()
""",
    APP + "checkout.py": """from .factory import GatewayFactory

class Checkout:
    def __init__(self, factory: GatewayFactory):
        self.factory = factory

    def execute(self, channel, amount):
        return self.factory.create(channel).pay(amount)
""",
}
CASES = """from app.modules.payments.application.charge import Charge
from app.modules.payments.application.checkout import Checkout
from app.modules.payments.application.factory import GatewayFactory
from app.modules.payments.application.providers import Card, Wallet
from app.modules.payments.application.record import RecordPayment
from app.modules.payments.application.logged import LoggedGateway
from app.modules.payments.application.settle import Settle
from app.modules.payments.application.totals import PaymentTotal
from app.modules.payments.infrastructure.store import Store

class FakeGateway:
    def pay(self, amount):
        return amount

class FakeStore:
    def __init__(self):
        self.amounts = []

    def save(self, amount):
        self.amounts.append(amount)

def test_substitution():
    assert Charge(FakeGateway()).execute(7) == 7
    decorated = LoggedGateway(FakeGateway())
    assert decorated.pay(8) == 8
    assert decorated.calls == 1

def test_contract():
    for gateway in (Card(), Wallet()):
        assert gateway.pay(8) == 8

def test_strategies():
    for strategy in (Card(), Wallet()):
        assert Charge(strategy).execute(9) == 9

def test_repository():
    store = FakeStore()
    RecordPayment(store).execute(10)
    assert store.amounts == [10]

def test_factory():
    checkout = Checkout(GatewayFactory())
    for channel in ("card", "wallet"):
        assert checkout.execute(channel, 11) == 11

class FakeUnitOfWork:
    def __init__(self):
        self.payments = []
        self.committed = False

    def commit(self):
        self.committed = True

    def rollback(self):
        pass

class FakeReader:
    def total(self):
        return 12

def test_unit_of_work():
    uow = FakeUnitOfWork()
    Settle(uow).execute(12)
    assert uow.committed and uow.payments == [12]

def test_query():
    assert PaymentTotal(FakeReader()).execute() == 12
"""
RULES = {r.kind: r for r in EXAMPLES}


class CatalogTests(unittest.TestCase):
    def test_complete_round_trip(self):
        self.assertEqual(set(RULES), set(VERIFIERS))
        self.assertEqual(parse_rules([r.to_dict() for r in EXAMPLES]), EXAMPLES)
        self.assertEqual(check_design(EXAMPLES, SOURCES), [])

    def test_adapter_needs_a_distinct_public_operation(self):
        for name in ("pay", "_execute", ""):
            with self.assertRaises(ValueError):
                parse_rules([{**RULES["adapter"].to_dict(), "operation": name}])

    def test_rules_reject_invalid_fields_and_vacuous_contracts(self):
        def change(kind, **fields):
            return {**RULES[kind].to_dict(), **fields}

        for bad in (
            change("interface-segregation", methods=[]),
            change("interface-segregation", methods=["_secret"]),
            change("interface-segregation", test="tests/test_case.py::test_port"),
            change("single-responsibility", forbidden_imports=["mod/*"]),
            change("single-responsibility", methods="pay"),
            change("liskov-substitution", implementations=["a.py:A"] * 2),
            change("liskov-substitution", implementations=[RULES["liskov-substitution"].target, "a.py:A"]),
            change("strategy", implementations=["a.py:A"]),
            change("factory", consumer=RULES["factory"].target),
            change("repository", implementations=[]),
            change("unit-of-work", method="rollback"),
            change("cqrs", forbidden_methods=[]),
            change("cqrs", forbidden_methods=["total"]),
            change("value-object", test="tests/test_payment.py::test_money"),
            change("value-object", methods=["add"]),
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_rules([bad])

    def test_architecture_rejects_boundary_violations(self):
        for kind, file, original, replacement in (
            ("single-responsibility", "charge", "def execute", "def export(self): pass\n    def execute"),
            ("single-responsibility", "charge", "return self", "import smtplib as smtp\n        return self"),
            ("interface-segregation", "ports", "class Payments", "    def refund(self): ...\nclass Payments"),
            ("interface-segregation", "ports", "(Protocol)", "(Extra, Protocol)"),
            ("open-closed", "charge", "return self", "if isinstance(self.gateway, Card): return 1\n        return self"),
            ("open-closed", "charge", "return self", "if self.gateway.kind == 'wallet': return 2\n        return self"),
            ("strategy", "charge", "return self", "choose(self.gateway)\n        return self"),
            ("adapter", "charge", "def execute", "def other"),
            ("decorator", "logged", "self.calls += 1", "pass"),
            ("decorator", "logged", "def pay", "async def pay"),
            ("strategy", "providers", "def pay", "async def pay"),
            ("liskov-substitution", "providers", "amount: int", "amount: int, currency"),
            ("liskov-substitution", "providers", "return amount", "raise NotImplementedError()"),
            ("liskov-substitution", "providers", "class Wallet:", "class Other:"),
            ("repository", "record", "from .ports", "from sqlalchemy.orm import Session as S\nfrom .ports"),
            ("repository", "record", "self.payments.save", "Store().save"),
            ("factory", "factory", "return Card()", "return Wallet()"),
            ("factory", "factory", "-> Gateway", "-> Wallet"),
            ("factory", "factory", "return Wallet()", "return Other()"),
            ("factory", "checkout", "return self", "Card()\n        return self"),
            ("factory", "checkout", "self.factory.create", "self.factory.other"),
            ("unit-of-work", "settle", "self.uow.rollback()", "self.uow.payments.rollback()"),
            ("unit-of-work", "settle", "self.uow.commit()", "self.uow.payments.commit()"),
            ("unit-of-work", "settle", "self.uow.commit()", "pass"),
            ("unit-of-work", "settle", "from ..domain.ports", "import sqlalchemy\nfrom ..domain.ports"),
            ("unit-of-work", DOMAIN_PORTS, "def rollback", "def undo"),
            ("cqrs", "totals", "return self.reader.total()", "self.reader.delete()\n        return self.reader.total()"),
            ("cqrs", "totals", "return self.reader.total()", "self.reader.total()"),
            ("cqrs", "ports", "def total", "def save(self) -> None: ...\n    def total"),
        ):
            with self.subTest(kind=kind, file=file, replacement=replacement):
                path = file if file.endswith(".py") else APP + file + ".py"
                code = SOURCES[path].replace(original, replacement, 1)
                self.assertNotEqual(code, SOURCES[path])
                problems = check_design((RULES[kind],), {**SOURCES, path: code})
                self.assertEqual([v.rule for v in problems], [kind])
                self.assertIn(path, problems[0].to_line())

    @unittest.skipUnless(HAS_PYTEST, "integration with the optional pytest runner")
    def test_passing_cases_must_exercise_each_rule_even_on_a_shared_test(self):
        with tempfile.TemporaryDirectory() as tmp:
            for file, source in {**SOURCES, TEST: CASES}.items():
                path = Path(tmp) / file
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(source, encoding="utf-8")
            output, code, _ = _run_design_suite(PYTEST, tmp, 60, None, PYTEST, EXAMPLES)
            self.assertEqual(code, 0, output)
            # Each assertion still passes. The shared fake case satisfies DIP but fails OCP.
            partial = (CASES.replace("Charge(FakeGateway())", "Charge(Card())")
                       .replace("(Card(), Wallet())", "(Card(), Card())")
                       .replace("store = FakeStore()", "store = Store()")
                       .replace("checkout.execute(channel, 11)", "GatewayFactory().create(channel).pay(11)")
                       .replace("Settle(uow).execute(12)", "uow.payments.append(12)\n    uow.commit()")
                       .replace("PaymentTotal(FakeReader()).execute()", "FakeReader().total()"))
            (Path(tmp) / TEST).write_text(partial, encoding="utf-8")
            output, code, _ = _run_design_suite(PYTEST, tmp, 60, None, PYTEST, EXAMPLES)
            self.assertIn("7 passed", output)
            self.assertEqual(code, 1, output)
            for case in {r.test for r in EXAMPLES if r.test}:
                self.assertIn(case, output)
            self.assertIn("open-closed", output)
            self.assertIn("unit-of-work", output)
            self.assertIn("cqrs", output)
            self.assertNotIn("injected-port", output)


class ValueObjectTests(unittest.TestCase):
    def problems(self, code, rule=None):
        return check_design((rule or RULES["value-object"],), {MONEY: code})

    def test_frozen_dataclass_and_frozen_pydantic_model_pass(self):
        self.assertEqual(self.problems(VALUE), [])
        self.assertEqual(self.problems(VALUE.replace("from dataclasses import dataclass", "import dataclasses")
                                       .replace("@dataclass", "@dataclasses.dataclass")), [])
        self.assertEqual(self.problems(PYDANTIC_VALUE), [])
        self.assertEqual(self.problems(PYDANTIC_VALUE.replace("ConfigDict(frozen=True)", '{"frozen": True}')), [])
        self.assertEqual(self.problems(PYDANTIC_VALUE.replace("model_config =", "model_config: ConfigDict =")), [])

    def test_mutable_or_unvalidated_values_are_rejected(self):
        for code in (
            VALUE.replace("@dataclass(frozen=True)", "@dataclass"),
            VALUE.replace("@dataclass(frozen=True)", "@dataclass(frozen=False)"),
            VALUE.replace("@dataclass(frozen=True)\n", ""),
            VALUE.replace("currency: str", "currency: list[str]"),
            VALUE.replace("currency: str", "currency: 'Optional[Dict[str, int]]'").replace(
                "from dataclasses", "from typing import Dict, Optional\nfrom dataclasses"),
            VALUE.replace('raise ValueError("negative amount")', "pass"),
            VALUE.replace("    def __post_init__(self):\n        if self.amount < 0:\n"
                          "            raise ValueError(\"negative amount\")\n\n", ""),
            VALUE + '\n    def rename(self, currency):\n        object.__setattr__(self, "currency", currency)\n',
            VALUE + "\n    def clear(self):\n        self.amount = 0\n",
            PYDANTIC_VALUE.replace("    model_config = ConfigDict(frozen=True)\n", ""),
            PYDANTIC_VALUE.replace("frozen=True", "frozen=False"),
            PYDANTIC_VALUE.replace('raise ValueError("negative amount")', "value = 0"),
        ):
            with self.subTest(code=code):
                self.assertEqual([v.rule for v in self.problems(code)], ["value-object"])

    def test_a_scope_covers_every_value_in_the_folder(self):
        rule = parse_rules([{"kind": "value-object", "scope": "app/modules/*/domain/**"}])[0]
        self.assertEqual(self.problems(VALUE, rule), [])
        other = VALUE.replace("class Money", "class Rate").replace("Money(", "Rate(").replace('"Money"', '"Rate"')
        sources = {MONEY: VALUE, "app/modules/payments/domain/rate.py": other.replace("@dataclass(frozen=True)",
                                                                                        "@dataclass")}
        problems = check_design((rule,), sources)
        self.assertEqual([(v.rule, v.file) for v in problems],
                         [("value-object", "app/modules/payments/domain/rate.py")])


class FeatureTests(baseline.Project):
    def test_static_rules_allow_unittest_but_still_block_a_new_operation(self):
        example = json.loads(self.ok("arch", "rules", "single-responsibility").stdout)
        self.assertEqual(example["design_rules"], [RULES["single-responsibility"].to_dict()])
        self.start(spec={**baseline.FEATURE_SPEC, **example})
        self.write(APP + "charge.py", GOOD)
        self.ok("check", "--gate", "gate.tests")
        self.ok("arch", "check", "--new-only")
        self.write(APP + "charge.py", GOOD + "\n    def export(self): pass\n")
        blocked = self.check("--new-only")
        self.assertEqual(blocked.returncode, 1, blocked.stderr)
        self.assertIn("single-responsibility", blocked.stdout)

    @unittest.skipUnless(HAS_PYTEST, "integration with the optional pytest runner")
    def test_all_examples_in_a_single_feature(self):
        config = self.root / ".rapid-os" / "config.json"
        config.write_text(json.dumps({**json.loads(config.read_text("utf-8")), "test_command": PYTEST}),
                          encoding="utf-8")
        rules = json.loads(self.ok("arch", "rules").stdout)
        self.assertEqual(parse_rules(rules["design_rules"]), EXAMPLES)
        self.start(spec={**baseline.FEATURE_SPEC, **rules})
        for file, source in {**SOURCES, TEST: CASES}.items():
            self.write(file, source)
        self.ok("check", "--gate", "gate.tests")
        self.ok("check", "--gate", "gate.architecture", "--", "rapid", "arch", "check", "--new-only")
