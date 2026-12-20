from mathwalk.engine import solve


def test_nonlinear_system_check_is_a_board():
    sol = solve("y=x^2, y=x+2")
    walk = next(s.walk for s in sol.steps if s.rule == "check")
    assert len(walk) == 4 and all(f.get("board") for f in walk)
    assert "bd-op" in walk[0]["latex"] and "bd-res" in walk[1]["latex"]
