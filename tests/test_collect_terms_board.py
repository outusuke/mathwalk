from mathwalk.engine import solve


def test_collect_terms_of_a_linear_inequality_is_a_board():
    for q in ["2x+3<7", "3x+1<=2x+5"]:
        walk = next(s.walk for s in solve(q).steps if s.rule == "collect_terms")
        assert all(f.get("board") for f in walk)
        assert "bd-op" in walk[1]["latex"] and "bd-res" in walk[-1]["latex"]
