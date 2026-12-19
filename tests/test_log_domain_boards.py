from mathwalk.engine import solve


def _walk(q, rule):
    sol = solve(q)
    return next(s.walk for s in sol.steps if s.rule == rule)


def test_log_domain_step_is_a_board():
    frames = _walk("log(x)+log(x-1)=1", "log_domain")
    assert all(f.get("board") for f in frames) and "bd-res" in frames[-1]["latex"]


def test_extraneous_log_root_is_struck_and_kept_one_green():
    frames = _walk("log(x)+log(x-1)=1", "reject_extraneous")
    assert "bd-cancel" in frames[0]["latex"] and "bd-res" in frames[0]["latex"]


def test_forbidden_values_and_rejection_are_boards():
    assert all(f.get("board") for f in _walk("(x+1)/(x-1)=3", "restrictions"))
    frames = _walk("x/(x-2)=2/(x-2)", "reject_extraneous")
    assert "bd-cancel" in frames[0]["latex"]
