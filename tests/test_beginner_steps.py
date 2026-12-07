from mathwalk import solve


def step(problem, rule):
    sol = solve(problem)
    return sol, next(st for st in sol.steps if st.rule == rule)


def texts(st):
    return " ".join(t["text"] for t in st.substeps)


def test_check_replaces_and_compares_both_sides():
    sol, st = step("3^(x+1)=27", "check")
    assert sol.answer == "x = 2" and sol.check == "exact"
    assert len(st.substeps) >= 4
    assert "left side" in texts(st) and "right side" in texts(st)


def test_exponent_step_writes_rhs_as_power():
    _, st = step("3^(x+1)=27", "same_base")
    assert "exponents must be equal" in texts(st)


def test_negative_divisor_explains_sign_flip():
    _, st = step("-2x>6", "divide_both_sides")
    assert "flip" in texts(st) and "−2 > −5" in texts(st)


def test_abs_split_explains_distance():
    _, st = step("|2x-1|=5", "split_abs")
    assert "distance" in texts(st)


def test_factor_pages_cover_u_substitution():
    _, st = step("x^4-5x^2+4=0", "factor")
    assert "u" in texts(st) and "difference of two squares" in texts(st)
    assert len(st.substeps) >= 6


def test_zero_product_explains_rule():
    _, st = step("x^3-x=0", "zero_product")
    assert "must already be 0" in texts(st)


def test_system_isolate_and_back_substitute_have_pages():
    sol = solve("2x+y=7, x-y=2")
    rules = {st.rule: st for st in sol.steps}
    assert rules["isolate_variable"].substeps
    assert rules["back_substitute"].substeps


def test_integral_rewrite_names_identity_and_check_differentiates():
    sol = solve("integrate sin(x)^2")
    rules = {st.rule: st for st in sol.steps}
    assert "half-angle" in texts(rules["rewrite"])
    assert "Differentiate" in texts(rules["check_by_derivative"])


def test_sqrt_simplification_pulls_out_perfect_square():
    sol = solve("sqrt(50)")
    t = " ".join(x["text"] for st in sol.steps for x in st.substeps)
    assert "perfect square" in t and "25" in t


def test_expand_shows_every_product():
    _, st = step("(x+3)(x-2)", "expand")
    assert "EVERY term" in texts(st)


def test_fraction_division_flips_and_multiplies():
    sol = solve("(2/3)/(4/5)")
    t = " ".join(x["text"] for st in sol.steps for x in st.substeps)
    assert sol.answer == "5/6" and sol.verified
    assert "upside down" in t and "multiplying by 5/4" in t


def test_line_and_circle_system_is_solved_by_substitution():
    sol = solve("x^2+y^2=25, x+y=7")
    assert sol.type == "nonlinear_system"
    assert sol.answer == "x = 3, y = 4   or   x = 4, y = 3"
    assert sol.verified and sol.check == "exact"
    rules = [st.rule for st in sol.steps]
    assert rules[:5] == ["isolate_variable", "substitute", "solve_one_variable", "back_substitute", "check"]
    assert all(st.verified for st in sol.steps)


def test_system_with_irrational_answers_and_one_unknown_left_linear():
    assert solve("2x+y=3, x^2-y=1").type == "nonlinear_system"
    sol = solve("x^2-y^2=3, x+y=3")
    assert sol.type == "nonlinear_system" and sol.answer == "x = 2, y = 1" and sol.verified


def test_system_without_real_solutions_keeps_old_path():
    assert solve("x^2+y^2=25, x+y=10").type == "system_generic"


def test_two_curves_keep_old_path():
    assert solve("x^2+y^2=25, x^2-y=5").type == "system_generic"
