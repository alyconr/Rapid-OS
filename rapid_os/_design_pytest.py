"""Optional pytest plugin loaded only by Rapid's design-aware gate.tests subprocess."""

import json
import os
from pathlib import Path
import sys

_manifest = os.environ.get("RAPID_DESIGN_MANIFEST")
_rules = json.loads(Path(_manifest).read_text(encoding="utf-8")) if _manifest else []
_prefix = "."
_observing = None


def _node(nodeid):
    return nodeid if _prefix == "." else f"{_prefix}/{nodeid}"


def _record(node, phase, passed):
    with Path(os.environ["RAPID_DESIGN_RESULTS"]).open("a", encoding="utf-8") as stream:
        stream.write(json.dumps([node, phase, passed]) + "\n")


def _symbol(reference):
    path, name = reference.split(":")
    return (Path(os.environ["RAPID_DESIGN_ROOT"]) / path).resolve(), name


def _matches(instance, symbol):
    path, name = symbol
    cls = type(instance)
    if cls.__name__ != name:
        return False
    module = sys.modules.get(cls.__module__)
    origin = getattr(module, "__file__", None)
    return bool(origin and vars(module).get(name) is cls and Path(origin).resolve() == path)


def _method_of(frame, symbol):
    """Match the actual function, including static and class methods on the named class."""
    path, name = symbol
    if frame is None or Path(frame.f_code.co_filename).resolve() != path:
        return False
    cls = frame.f_globals.get(name)
    if not isinstance(cls, type):
        return False
    method = vars(cls).get(frame.f_code.co_name)
    if isinstance(method, (staticmethod, classmethod)):
        method = method.__func__
    return getattr(method, "__code__", None) is frame.f_code


class _Observation:
    """Observe only declared interactions. Arguments and return values never enter the ledger."""

    def __init__(self, rule):
        self.rule = rule
        self.target = _symbol(rule["target"])
        self.consumer = _symbol(rule["consumer"]) if rule.get("consumer") else None
        self.implementations = {_symbol(s) for s in rule.get("implementations", ())}
        self.instances = {}
        self.seen = set()

    @property
    def observed(self):
        if self.rule["kind"] in ("factory", "strategy", "liskov-substitution"):
            return self.implementations == self.seen
        return bool(self.seen)

    def _mark_implementation(self, instance, frame=None):
        for symbol in self.implementations - self.seen:
            if _matches(instance, symbol) and (frame is None or _method_of(frame, symbol)):
                self.seen.add(symbol)
                return

    def observe(self, frame, event, result):
        name = frame.f_code.co_name
        kind = self.rule["kind"]
        if self.observed or name not in ("__init__", self.rule["method"]):
            return
        if kind == "factory":
            if (event == "return" and name == self.rule["method"] and _method_of(frame, self.target)
                    and _method_of(frame.f_back, self.consumer)):
                self._mark_implementation(result)
            return
        if event != "call":
            return
        instance = frame.f_locals.get("self")
        if kind == "liskov-substitution":
            if name == self.rule["method"]:
                self._mark_implementation(instance, frame)
            return
        if name == "__init__":
            if type(instance).__name__ != self.target[1] or not _method_of(frame, self.target):
                return
            provider = frame.f_locals.get(self.rule["parameter"])
            if provider is None or type(provider).__name__ in self.rule.get("adapters", ()):
                return
            if kind == "repository" and any(_matches(provider, s) for s in self.implementations):
                return
            self.instances[id(instance)] = instance, provider
        elif frame.f_back is not None:
            caller = frame.f_back
            if kind in ("adapter", "decorator") and caller.f_code.co_name != self.rule.get("operation", name):
                return
            pair = self.instances.get(id(caller.f_locals.get("self")))
            if pair and instance is pair[1] and _method_of(caller, self.target):
                if kind == "strategy":
                    self._mark_implementation(instance, frame)
                else:
                    self.seen.add(self.target)


def _observe(frame, event, arg):
    if event in ("call", "return"):
        for check in _observing:
            check.observe(frame, event, arg)


def pytest_runtest_logstart(nodeid, location):
    global _observing
    selected = [r for r in _rules if r["test"] == _node(nodeid)]
    if selected and sys.getprofile() is None:
        _observing = [_Observation(r) for r in selected]
        sys.setprofile(_observe)


def _stop():
    global _observing
    if sys.getprofile() is _observe:
        sys.setprofile(None)
    _observing = None


def pytest_runtest_logfinish(nodeid, location):
    _stop()


def pytest_configure(config):
    global _prefix
    _prefix = os.path.relpath(config.rootpath, os.environ["RAPID_DESIGN_ROOT"]).replace("\\", "/")


def pytest_collection_modifyitems(config, items):
    """Keep mandatory design cases on --no-check, even during a deliberately red bug reproduction."""
    if not _rules or os.environ.get("RAPID_DESIGN_ONLY") != "1":
        return
    required = {rule["test"] for rule in _rules}
    selected, deselected = [], []
    for item in items:
        (selected if _node(item.nodeid) in required else deselected).append(item)
    if deselected:
        config.hook.pytest_deselected(items=deselected)
        items[:] = selected


def pytest_runtest_logreport(report):
    node = _node(report.nodeid)
    if not any(r["test"] == node for r in _rules):
        return
    passed = report.passed and not hasattr(report, "wasxfail")
    if report.when == "setup" and _observing:
        # A fixture may build the instance, but the test itself must exercise it.
        for check in _observing:
            check.seen.clear()
    if report.when == "call" and _observing:
        missing = [c.rule["kind"] + " " + c.rule["target"] for c in _observing if not c.observed]
        _stop()
        if missing:
            print("RAPID1420 Missing design interactions: " + ", ".join(missing))
        _record(node, "design", not missing)
    _record(node, report.when, passed)
