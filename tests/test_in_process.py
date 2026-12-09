import importlib.util
import threading
import time
import urllib.request
from pathlib import Path

from mathwalk import server

ANDROID_MAIN = Path(__file__).parent.parent / "android" / "app" / "src" / "main" / "python" / "android_main.py"


def test_solves_in_a_thread_when_child_processes_are_off(monkeypatch):
    monkeypatch.setenv("MATHWALK_IN_PROCESS", "1")
    code, data = server.solve_isolated("x^2-5x+6=0", None)
    assert code == 200 and data["answer"] == "x = 2   or   x = 3"
    assert server.solve_isolated("sin(x)^2>1/4", None)[0] == 400


def test_a_runaway_solve_is_stopped_after_the_timeout(monkeypatch):
    def forever(*_a, **_k):
        while True:
            pass
    monkeypatch.setenv("MATHWALK_IN_PROCESS", "1")
    monkeypatch.setattr(server, "TIMEOUT", 0.3)
    monkeypatch.setattr(server, "solve", forever)
    before = threading.active_count()
    code, data = server.solve_isolated("1+1", None)
    assert code == 500 and "took longer" in data["error"]
    time.sleep(0.5)
    assert threading.active_count() <= before


def test_android_entry_point_serves_the_page(monkeypatch):
    spec = importlib.util.spec_from_file_location("android_main", ANDROID_MAIN)
    mod = importlib.util.module_from_spec(spec)
    monkeypatch.setenv("MATHWALK_IN_PROCESS", "1")
    monkeypatch.setattr(server.Handler, "limits", server.Handler.limits)
    spec.loader.exec_module(mod)
    port = mod.start()
    assert mod.start() == port
    assert urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=3).read().strip() == b"ok"
    assert b"MathSteps" in urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=3).read()
