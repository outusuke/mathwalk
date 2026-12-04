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
