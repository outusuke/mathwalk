import json
import socket
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from mathwalk import server


@pytest.fixture
def url():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_port}"
    httpd.shutdown()
    httpd.server_close()


def test_index_has_security_headers(url):
    r = urllib.request.urlopen(url + "/")
    assert r.headers["Content-Security-Policy"] == server.CSP
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["Referrer-Policy"] == "no-referrer"


def test_busy_server_answers_503(url, monkeypatch):
    full = threading.BoundedSemaphore(1)
    full.acquire()
    monkeypatch.setattr(server, "_slots", full)
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(url + "/api/solve?q=1%2B1")
    assert e.value.code == 503 and e.value.headers["Retry-After"] == "2"


def test_slot_is_released_after_each_solve(url, monkeypatch):
    monkeypatch.setattr(server, "_slots", threading.BoundedSemaphore(1))
    for _ in range(3):
        assert urllib.request.urlopen(url + "/api/solve?q=1%2B1").status == 200


def test_stalled_client_is_dropped(monkeypatch):
    monkeypatch.setattr(server.Handler, "timeout", 0.3)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        with socket.create_connection(("127.0.0.1", httpd.server_port)) as s:
            s.settimeout(3)
            assert s.recv(1) == b""
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_several_variables_error_lists_them_for_the_page(url):
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(url + "/api/solve?q=2x%2By%3D10")
    body = json.loads(e.value.read())
    assert e.value.code == 400 and body["variables"] == ["x", "y"]


def test_chosen_variable_is_used(url):
    d = json.load(urllib.request.urlopen(url + "/api/solve?q=2x%2By%3D10&var=y"))
    assert d["answer"] == "y = 10 - 2*x"


@pytest.mark.parametrize("bad", ["x%20y", "1x", "x%3B", "a" * 17])
def test_variable_name_is_validated(url, bad):
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(url + "/api/solve?q=2x%2By%3D10&var=" + bad)
    assert e.value.code == 400


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def test_client_limit_is_a_sliding_minute():
    clock = FakeClock()
    lim = server.ClientLimits(per_minute=3, max_inflight=0, clock=clock)
    for _ in range(3):
        assert lim.enter("a") is None
        clock.now += 10
    assert lim.enter("a") == 30          # the oldest hit is 30 s old, so 30 s of the minute remain
    assert lim.enter("b") is None        # other clients are unaffected
    clock.now += 31
    assert lim.enter("a") is None


def test_client_inflight_cap_is_released_by_leave():
    lim = server.ClientLimits(per_minute=0, max_inflight=2)
    assert lim.enter("a") is None and lim.enter("a") is None
    assert lim.enter("a") == 1
    lim.leave("a")
    assert lim.enter("a") is None
    assert lim.enter("b") is None


def test_rate_limited_client_gets_429_with_retry_after(url, monkeypatch):
    monkeypatch.setattr(server.Handler, "limits", server.ClientLimits(per_minute=2, max_inflight=0))
    for _ in range(2):
        assert urllib.request.urlopen(url + "/api/solve?q=1%2B1").status == 200
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(url + "/api/solve?q=1%2B1")
    assert e.value.code == 429 and int(e.value.headers["Retry-After"]) >= 1
    assert "Too many" in json.loads(e.value.read())["error"]


def test_inflight_slot_is_released_after_an_error(url, monkeypatch):
    monkeypatch.setattr(server.Handler, "limits", server.ClientLimits(per_minute=0, max_inflight=1))
    for q in ["2x%2By%3D10", "1%2B1", "x%2B%3D", "1%2B1"]:
        try:
            urllib.request.urlopen(url + "/api/solve?q=" + q)
        except urllib.error.HTTPError as e:
            assert e.code == 400


def test_solving_does_not_fork_a_threaded_process():
    import warnings
    stop = threading.Event()
    t = threading.Thread(target=stop.wait, daemon=True)
    t.start()
    try:
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always")
            assert server.solve_isolated("1+1", None)[0] == 200
        assert not [w for w in seen if "multi-threaded" in str(w.message)]
    finally:
        stop.set()


def test_the_i_is_a_variable_option_reaches_the_solver():
    code, data = server.solve_isolated("2i+3=11", None, True)
    assert code == 200 and data["answer"] == "i = 4"
    assert server.solve_isolated("2i+3=11", None)[1]["answer"] == "False"
