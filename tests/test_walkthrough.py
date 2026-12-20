import random
from fractions import Fraction

from mathwalk import solve
from mathwalk.walkthrough import column_add, column_mul, column_sub, long_division


def row_value(frame, r):
    cells = sorted((c["c"], c["t"]) for c in frame["cells"] if c["r"] == r)
    return "".join(t for _, t in cells)


def test_long_division_matches_screenshot_flow():
    r = long_division(288, 11)
    f0 = r["frames"][0]
    assert f0["callout"]["text"] == "28 : 11 = 2" and "smallest number" in f0["caption"]
    assert r["plain"] == "26.(18)" and r["value"] == Fraction(288, 11)


def test_long_division_random_values_are_exact():
    rnd = random.Random(1)
    for _ in range(500):
        a, b = rnd.randint(1, 99999), rnd.randint(2, 999)
        r = long_division(a, b)
        if r["exact"]:
            assert r["value"] == Fraction(a, b), (a, b)
        else:
            assert abs(r["value"] - Fraction(a, b)) < Fraction(1, 10 ** 6)
        assert all(f["caption"] for f in r["frames"])


def test_column_methods_write_the_right_result():
    rnd = random.Random(2)
    for _ in range(300):
        a, b = rnd.randint(10, 99999), rnd.randint(10, 99999)
        assert row_value(column_add([a, b])[-1], 3) == str(a + b)
        hi, lo = max(a, b), min(a, b)
        assert row_value(column_sub(hi, lo)[-1], 3).lstrip() == str(hi - lo)
        a, b = rnd.randint(10, 9999), rnd.randint(2, 99)
        fr = column_mul(a, b)
        if fr:
            res_rows = [r for r in range(1, 12) if row_value(fr[-1], r) == str(a * b)]
            assert res_rows, (a, b)


def test_borrow_across_zeros():
    fr = column_sub(1000, 457)
    assert any("borrow" in f["caption"] for f in fr) and row_value(fr[-1], 3) == "543"


def test_bare_fraction_gets_long_division_step():
    sol = solve("288/11")
    assert sol.verified and sol.steps[0].rule == "long_division" and sol.steps[0].title == "Divide the numbers"
    assert sol.steps[0].walk[1]["callout"]["text"] == "28 : 11 = 2"
    assert any("26.(18)" in t for t in sol.alt_forms)


def test_integer_operations_get_visual_pages():
    for q, title in [("1234+5678", "Add the numbers"), ("1000-457", "Subtract the numbers"),
                     ("47*23", "Multiply the numbers"), ("144/12", "Divide the numbers")]:
        st = solve(q).steps[0]
        assert st.title == title and any(f["kind"] == "grid" for f in st.walk), q


def test_every_step_has_a_pager():
    for q in ["2x+3=11", "x^2-5x+6=0", "d/dx x^2*sin(x)", "x+y=5, x-y=1", "integrate cos(3x)", "lim x->0 sin(x)/x"]:
        for st in solve(q).steps:
            assert len(st.walk) >= 2 and st.title and all(f["caption"] for f in st.walk), (q, st.rule)


def test_linear_balance_method_and_check_pages():
    sol = solve("2x+3=11")
    assert sol.steps[0].walk[1]["latex"].count("bd-op") == 2           # "-3" written under both sides
    chk = sol.steps[-1].walk
    assert "checkmark" in chk[-1]["latex"] and "Replace x" in chk[0]["caption"]


def test_decimal_pager_for_fraction_results():
    sol = solve("2/3+3/4*5")
    assert sol.alt_walks and "Decimal form" in sol.alt_walks[0]["title"]


def _tex(sol, rule):
    return [f["latex"] for st in sol.steps if st.rule == rule for f in st.walk if f["kind"] == "tex"]


def test_quadratic_factor_pages_show_pair_search():
    t = _tex(solve("x^2-5x+6=0"), "factor")
    assert any("\\times" in x and "checkmark" in x for x in t)       # table of pairs with the hit marked
    t = _tex(solve("2x^2+7x+3=0"), "factor")
    assert len(t) >= 5                                               # a*c method: split, group, factor


def test_quadratic_formula_pages():
    sol = solve("x^2-2x-1=0")
    assert "\\dfrac{-b \\pm \\sqrt{D}}{2a}" in _tex(sol, "quadratic_formula")[0]
    assert len(sol.steps[2].walk) >= 3 and len(sol.steps[-1].walk) == 4        # roots + check per root


def test_system_pages():
    sol = solve("3x+2y=16, 5x-4y=6")
    assert any("hline" in x for x in _tex(sol, "add_equations"))
    sol = solve("x+y=5, x-y=1")
    assert any("bd-op" in x for x in _tex(sol, "substitute"))
    assert len(sol.steps[-1].walk) == 4


def test_divide_is_two_pages_explain_then_write():
    fr = long_division(288, 11)["frames"]
    a, b = fr[0], fr[1]
    assert a["callout"]["text"] == b["callout"]["text"] == "28 : 11 = 2"
    assert not [c for c in a["cells"] if c["r"] == 0]                       # nothing written in the answer line yet
    assert b["caption"] == "Write the result in the answer line"
    assert b["callout"]["res"] == "2" and b["callout"]["link"] == {"r": 0, "c": 4}
    q = [c for c in b["cells"] if c["r"] == 0]
    assert len(q) == 1 and q[0]["t"] == "2" and "res" in q[0]["k"].split()
    assert not any("res" in c["k"].split() for c in fr[2]["cells"])        # the teal chip is only for the write page


def test_every_divide_page_pair_and_no_intro():
    fr = long_division(288, 11)["frames"]
    explain = [f for f in fr if f["callout"] and ":" in f["callout"]["text"]]
    write = [f for f in fr if f["caption"] == "Write the result in the answer line"]
    assert len(explain) == len(write) * 2 and all(f["callout"].get("link") for f in write)
    sol = solve("288/11")
    walk = sol.steps[0].walk
    assert walk[0]["kind"] == "grid" and walk[-1]["kind"] == "tex"          # opens on the division, ends with the result


def test_decimal_point_and_zero_share_one_page():
    fr = long_division(288, 11)["frames"]
    caps = [f["caption"] for f in fr]
    assert sum("decimal point" in c for c in caps) == 1 and not any(c == "Bring down a zero" for c in caps)


def _latex(st):
    return [f["latex"] for f in st.walk if f["kind"] == "tex"]


def test_balance_pages_use_red_move_green_result_and_crossed_out_factor():
    sub, div, _ = solve("3x+3=12").steps
    assert "bd-res}{9}" in _latex(sub)[-1]
    t = _latex(div)
    assert t[1].count("bd-op") == 2 and "cancel{3}" in t[2] and t[-1] == "x = 3"
    assert any(f["kind"] == "grid" for f in div.walk)                    # 9 : 3 side calculation


def test_balance_pages_for_multiplying_and_negative_division():
    mul = next(st for st in solve("x/2+x/3=5").steps if st.rule == "clear_fractions")
    assert _latex(mul)[1].startswith(r"\htmlClass{bd-op}{6}\cdot") and _latex(mul)[-1].count("bd-res") == 2
    div = next(st for st in solve("-2x+3<7").steps if st.rule == "divide_both_sides")
    assert any("bd-op}{>}" in x for x in _latex(div)) and _latex(div)[-1] == "x > -2"      # sign flip page


def test_balance_pages_for_denominators_and_variable_terms():
    for q, rule in [("(x+1)/(x-2)=3", "clear_denominators"), ("5x-7=3x+9", "subtract_variable_term")]:
        st = next(st for st in solve(q).steps if st.rule == rule)
        assert "bd-op" in _latex(st)[1] and "bd-res" in _latex(st)[-1], q


def test_balance_frames_are_flagged_for_the_board_and_carry_the_side_sum():
    div = solve("3x+3=12").steps[1]
    board = [f for f in div.walk if f.get("board")]
    assert [f["latex"] for f in board][-1] == "x = 3" and all(f["kind"] == "tex" for f in board)
    assert [f["margin"] for f in board if "margin" in f] == ["9 ÷ 3 = 3"]
    assert any(f["kind"] == "grid" and not f.get("board") for f in div.walk)           # the pager keeps the long division


def test_check_elimination_and_cancel_walks_are_boards():
    def walk(q, rule):
        return next(st.walk for st in solve(q).steps if st.rule == rule)
    chk = walk("3x+3=12", "check")
    assert all(f["board"] for f in chk) and [f["latex"].split(" =")[0] for f in chk] == [r"3 \cdot 3 + 3", "9 + 3", "12"]
    assert "bd-res" in chk[-1]["latex"] and "checkmark" in chk[-1]["latex"]
    scale = walk("2x+3y=7, 3x-2y=4", "scale_equations")
    assert all(f["board"] for f in scale) and scale[1]["latex"].count("bd-op") == 4 and "bd-res" in scale[-1]["latex"]
    add = walk("2x+3y=7, 3x-2y=4", "add_equations")
    assert all(f["board"] for f in add) and add[1]["latex"].count("bd-cancel") == 2 and "bd-res" in add[1]["latex"]
    for q, rule in (("(x^2-4)/(x-2)", "cancel_common_factor"), ("lim x->2 (x^2-4)/(x-2)", "factor_and_cancel")):
        w = walk(q, rule)
        assert all(f["board"] for f in w) and any("bd-cancel" in f["latex"] for f in w) and "bd-res" in w[-1]["latex"], q


def test_root_check_factor_solving_and_system_solving_are_boards():
    def walk(q, rule):
        return next(st.walk for st in solve(q).steps if st.rule == rule)
    chk = walk("sqrt(x)=x-2", "check")
    assert all(f["board"] for f in chk) and "bd-op" in chk[1]["latex"] and "bd-res" in chk[3]["latex"]
    fac = walk("2x^2+7x+3=0", "solve_factors")
    assert all(f["board"] for f in fac if f["kind"] == "tex") and sum("bd-cancel" in f["latex"] for f in fac) == 1
    for q in ("2x+3y=7, 3x-2y=4", "x+y=5, x-y=1"):
        w = [f for f in walk(q, "solve_one_variable") if f["kind"] == "tex"]
        assert all(f["board"] for f in w) and any("bd-cancel" in f["latex"] for f in w), q


def test_limit_infinity_steps_and_abs_cases_are_boards():
    def walks(q, rule):
        return [st.walk for st in solve(q).steps if st.rule == rule]
    div = walks("lim x->oo (3x^2+1)/(x^2-5)", "divide_by_highest_power")[0]
    assert all(f["board"] for f in div) and "bd-op" in div[1]["latex"] and "bd-res" in div[-1]["latex"]
    rec = walks("lim x->oo (3x^2+1)/(x^2-5)", "limit_of_reciprocal_powers")[0]
    assert all(f["board"] for f in rec) and "bd-res" in rec[2]["latex"]
    cases = walks("|x-2|=5", "solve_case")
    assert len(cases) == 2 and all(f["board"] for w in cases for f in w if f["kind"] == "tex")
    assert not any(f.get("board") for f in walks("|2x+1|=|x-4|", "solve_case")[0])      # both sides have x: pager


def test_substitution_method_steps_are_boards():
    sol = solve("x+2y=8, 3x-y=3")
    iso = next(st.walk for st in sol.steps if st.rule == "isolate_variable")
    sub = next(st.walk for st in sol.steps if st.rule == "substitute")
    assert all(f["board"] for f in iso + sub) and iso[1]["latex"].count("bd-op") == 2 and "bd-res" in iso[-1]["latex"]
    assert "bd-op" in sub[1]["latex"] and "bd-res" in sub[-1]["latex"]
