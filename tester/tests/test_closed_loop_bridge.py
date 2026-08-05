import os, sys, time, types

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC_DIR = os.path.join(ROOT, 'tester', 'src')
# Ensure tester/src is on path so `src` package and modules are importable
sys.path.insert(0, SRC_DIR)
sys.path.insert(0, ROOT)

from closed_loop_bridge import ClosedLoopBridge
from src.testcases.base import TestResult


class DummyEngine:
    def __init__(self):
        self.events = []

    def process_event(self, event, now=None):
        self.events.append((event, now))
        # Minimal processed dict
        return {"candidate": False, "processed_at": now}


def make_result(details=None):
    r = TestResult("tc")
    if details:
        r.details = details
    return r


def test_window_index_monotonicity():
    engine = DummyEngine()
    bridge = ClosedLoopBridge(engine=engine)

    # First call without window_index -> index 0
    r1 = make_result({"supi": "001010", "origin": "cellX"})
    res1 = bridge.process_result(r1)
    assert res1["forwarded"] is True
    assert res1["event"]["window_index"] == 0

    # Second call without window_index -> index 1
    r2 = make_result({"supi": "001010", "origin": "cellX"})
    res2 = bridge.process_result(r2)
    assert res2["event"]["window_index"] == 1

    # Provided lower window_index -> bumped to 2
    r3 = make_result({"supi": "001010", "origin": "cellX", "window_index": 0})
    res3 = bridge.process_result(r3)
    assert res3["event"]["window_index"] == 2

    # Provided higher window_index -> accepted
    r4 = make_result({"supi": "001010", "origin": "cellX", "window_index": 10})
    res4 = bridge.process_result(r4)
    assert res4["event"]["window_index"] == 10


def test_per_supi_isolated_counters():
    engine = DummyEngine()
    bridge = ClosedLoopBridge(engine=engine)

    # SUPI A increments independently
    a1 = make_result({"supi": "A", "origin": "c1"})
    a2 = make_result({"supi": "A", "origin": "c1"})
    bridge.process_result(a1)
    bridge.process_result(a2)

    # SUPI B starts at 0
    b1 = make_result({"supi": "B", "origin": "c2"})
    resb1 = bridge.process_result(b1)
    assert resb1["event"]["window_index"] == 0


def test_origin_preference_from_gnb_object():
    engine = DummyEngine()
    bridge = ClosedLoopBridge(engine=engine)

    class Gnb:
        def __init__(self, name):
            self.gnb_name = name

    gnb = Gnb("real_gnb")
    r = make_result({"supi": "001010", "gnb": gnb})
    res = bridge.process_result(r)
    assert res["event"]["origin"] == "real_gnb"


def test_no_supi_warns_once(caplog):
    engine = DummyEngine()
    bridge = ClosedLoopBridge(engine=engine)

    r = make_result({"origin": "x"})
    res = bridge.process_result(r)
    assert res["forwarded"] is False
    # second call should not log another warning
    r2 = make_result({"origin": "x"})
    res2 = bridge.process_result(r2)
    assert res2["forwarded"] is False
