import random
import threading
import urllib.error
import urllib.request
from fractions import Fraction
from http.server import ThreadingHTTPServer

import pytest

from mathwalk import solve
from mathwalk.server import Handler, vendor_file
from mathwalk.walkthrough import column_add, column_sub, dec_str


def test_exact_decimal_answers():
    for q, ans in [("12.5/2.5", "5"), ("1.5+2.25", "3.75"), ("3.6/0.12", "30"), ("12.3-4.56", "7.74"), ("1.2*0.35", "0.42")]:
        sol = solve(q)
        assert sol.answer == ans and sol.verified and all(s.verified for s in sol.steps), q
        assert "0000" not in sol.pretty()


def test_random_decimals_match_fractions():
    rnd = random.Random(3)
    lit = lambda: f"{rnd.randint(0, 999)}.{str(rnd.randint(0, 999)).zfill(rnd.randint(1, 3))[:3]}"
    for _ in range(150):
        a, b, op = lit(), lit(), rnd.choice("+-*/")
        if op == "/" and Fraction(b) == 0:
            continue
        exp = eval(f"Fraction('{a}'){op}Fraction('{b}')")
        sol = solve(f"{a}{op}{b}")
        assert sol.verified and sol.answer == (dec_str(exp) or f"{exp.numerator}/{exp.denominator}"), (a, op, b)


def test_decimal_columns_have_point_column_and_place_names():
    fr = column_sub(1230, 456, dp=2, orig_dp=[1, 2])
    assert fr[0]["narrow"] and any("tenths" in f["caption"] for f in fr) and any("zeros" in f["caption"] for f in fr)
    assert fr[-1]["caption"].startswith("The difference is 7.74")
    assert not any("zeros" in f["caption"] for f in column_add([150, 225], dp=2, orig_dp=[2, 2]))


def test_decimal_multiply_and_divide_pages():
    caps = [f["caption"] for f in solve("1.2*0.35").steps[0].walk]
    assert any("12 × 35" in c for c in caps) and any("1 + 2 = 3" in c for c in caps)
    walk = solve("3.6/0.12").steps[0].walk
    assert "360" in walk[0]["latex"] and any(f.get("callout") and f["callout"]["text"] == "36 : 12 = 3" for f in walk)


def test_negatives_have_steps_and_sign_notes():
    sol = solve("7/-2")
    assert sol.answer == "-7/2" and sol.verified and sol.steps and any("negative" in s["text"] for s in sol.steps[0].substeps)
    assert solve("-24/-6").answer == "4"
    sol = solve("-288/11")
    assert "negative" in sol.steps[0].walk[0]["caption"] and sol.steps[0].after.startswith("-26")
    assert solve("-3.6/0.12").answer == "-30" and solve("-1.5+2.25").answer == "0.75"


def test_long_division_merges_multiply_and_subtract():
    walk = solve("288/11").steps[0].walk
    s = solve("288/11")
    assert len(walk) == 9 and not any(f["caption"].startswith("Subtract to find") for f in walk)
    assert "remainder 2" in walk[-2]["caption"] and "26" in walk[-1]["latex"] and "remainder" in walk[-1]["latex"]
    cont = [w for w in s.alt_walks if w["title"] == "Continue with decimals"][0]["frames"]
    assert len(walk) - 2 + len(cont) == 16 and "decimal point" in cont[0]["caption"]


def test_negative_decimal_difference_shows_minus_sign():
    last = [f for f in solve("1.5-2.75").steps[0].walk if f["kind"] == "grid"][-1]
    assert any(c["r"] == 3 and c["t"] == "−" for c in last["cells"])


def test_vendor_route_refuses_traversal():
    assert vendor_file("/vendor/katex/katex.min.js")
    for bad in ["/vendor/../server.py", "/vendor/%2e%2e/server.py", "/vendor//etc/passwd", "/vendor/katex/..%2f..%2fserver.py",
                "/vendor/katex\\..\\..\\server.py", "/vendor/", "/vendor/katex"]:
        assert vendor_file(bad) is None, bad


def test_vendor_served_over_http():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        r = urllib.request.urlopen(base + "/vendor/katex/katex.min.js")
        assert r.status == 200 and "javascript" in r.headers["Content-Type"]
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(base + "/vendor/%2e%2e/server.py")
        assert e.value.code == 404
        assert b"/vendor/katex/katex.min.js" in urllib.request.urlopen(base + "/").read()
    finally:
        srv.shutdown()
