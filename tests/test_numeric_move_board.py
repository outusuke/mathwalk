from mathwalk.engine import solve


def test_numeric_move_to_one_side_is_a_board():
    sol = solve("x^3=2^x")
    walk = next(s.walk for s in sol.steps if s.rule == "move_to_one_side")
    assert all(f.get("board") for f in walk) and "bd-res" in walk[-1]["latex"]
