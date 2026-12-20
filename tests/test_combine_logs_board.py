from mathwalk.engine import solve


def test_combine_logs_step_is_a_board_ending_green():
    sol = solve("log(x)+log(x-1)=1")
    walk = next(s.walk for s in sol.steps if s.rule == "combine_logs")
    assert all(f.get("board") for f in walk) and "bd-res" in walk[-1]["latex"]


def test_power_rule_gets_its_own_frame():
    sol = solve("2log(x)-log(x-1)=1")
    walk = next(s.walk for s in sol.steps if s.rule == "combine_logs")
    assert len(walk) == 3 and "bd-res" in walk[1]["latex"]
