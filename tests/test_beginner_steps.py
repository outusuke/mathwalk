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


def test_system_without_real_solutions_explains_why():
    sol = solve("x^2+y^2=25, x+y=10")
    assert sol.type == "nonlinear_system" and sol.verified
    assert "I" in sol.answer and "Real solutions only: none" in sol.alt_forms[0]
    assert "no real solutions" in " ".join(t["text"] for st in sol.steps for t in st.substeps)


def test_two_curves_keep_old_path():
    assert solve("x^2+y^2=25, x^2-y=5").type == "system_generic"


def test_double_angle_equation_is_solved_with_steps():
    sol = solve("sin(2x)=cos(x)")
    assert sol.type == "trig_equation" and sol.verified and sol.check == "exact"
    rules = [st.rule for st in sol.steps]
    assert rules[:4] == ["double_angle", "move_to_one_side", "factor", "zero_product"]
    assert sol.answer == "x = pi*n + pi/2   or   x = 2*pi*n + pi/6   or   x = 2*pi*n + 5*pi/6   (n = any integer)"


def test_cosine_double_angle_becomes_a_quadratic_in_one_function():
    sol = solve("cos(2x)=cos(x)")
    assert sol.verified and sol.check == "exact"
    assert sol.alt_forms[0] == "Between 0 and 2π: 0.0000, 2.0944, 4.1888"


def test_product_of_sine_and_cosine_merges_families():
    sol = solve("sin(x)cos(x)=0")
    assert sol.verified and sol.answer == "x = pi*n/2   (n = any integer)"
    assert "combine_families" in [st.rule for st in sol.steps]


def test_reverse_double_angle_and_out_of_range():
    sol = solve("2sin(x)cos(x)=1")
    assert sol.steps[0].rule == "reverse_double_angle" and sol.answer == "x = pi*n + pi/4   (n = any integer)"
    none = solve("sin(x)cos(x)=1")
    assert none.answer == "No solution" and none.verified


def test_factor_with_impossible_branch_keeps_the_valid_one():
    sol = solve("sin(2x)=3cos(x)")
    assert sol.verified and sol.answer == "x = pi*n + pi/2   (n = any integer)"


def test_unexplained_periodic_answers_are_readable():
    sol = solve("tan(2x)=tan(x)")
    assert "ImageSet" not in sol.answer and sol.answer.startswith("x = ")


def test_equal_sine_and_cosine_use_the_cofunction_identity():
    sol = solve("sin(3x)=cos(x)")
    assert [st.rule for st in sol.steps][:3] == ["cofunction", "equal_angles", "solve_linear"]
    assert sol.answer == "x = pi*n/2 + pi/8   or   x = pi*n + pi/4   (n = any integer)"
    assert all(st.verified for st in sol.steps)


def test_equal_tangents_drop_angles_where_tan_is_undefined():
    sol = solve("tan(3x)=tan(x)")
    assert "exclude_undefined" in [st.rule for st in sol.steps]
    assert sol.answer == "x = pi*n   (n = any integer)"


def test_equal_functions_never_claim_an_exact_proof():
    assert solve("cos(3x)=cos(x)").check == "sampled"


def test_two_absolute_values_split_into_equal_and_opposite():
    sol = solve("|2x|=|x-3|")
    assert sol.type == "absolute_value_equation" and sol.verified
    assert [st.rule for st in sol.steps][:3] == ["abs_equal", "solve_case", "solve_case"]
    assert sol.answer == "x = -3   or   x = 1"


def test_rejected_rational_root_shows_the_zero_denominator():
    sol = solve("(x+1)/(x-2)=3/(x-2)")
    st = next(s for s in sol.steps if s.rule == "reject_extraneous")
    assert sol.type == "rational_equation" and sol.answer == "No solution"
    assert "= 0, so we cannot divide" in " ".join(t["text"] for t in st.substeps)


def test_log_equation_with_equal_logs_keeps_its_explained_path():
    sol = solve("log(2x+1)=log(x+5)")
    st = next(s for s in sol.steps if s.rule == "clear_denominator")
    assert sol.type == "log_equation" and sol.answer == "x = 4"
    assert "Multiply BOTH sides" in " ".join(t["text"] for t in st.substeps)


def test_exponential_back_substitution_solves_each_power():
    sol = solve("2^(2x)-3*2^x+2=0")
    st = next(s for s in sol.steps if s.rule == "back_substitute")
    assert sol.answer == "x = 0   or   x = 1" and "same base" in " ".join(t["text"] for t in st.substeps)


def test_two_square_roots_are_removed_one_at_a_time():
    sol = solve("sqrt(x+1)+sqrt(x)=2")
    assert sol.type == "radical_equation" and sol.verified and sol.answer == "x = 9/16"
    assert [st.rule for st in sol.steps] == ["isolate_radical", "square_both_sides", "isolate_radical",
                                             "square_both_sides", "solve_polynomial", "check"]
    squared = next(s for s in sol.steps if s.rule == "square_both_sides")
    assert "TWO parts" in " ".join(t["text"] for t in squared.substeps)


def test_two_square_roots_reject_fake_answers():
    sol = solve("sqrt(x)-sqrt(x+1)=1")
    assert sol.type == "radical_equation" and sol.answer == "No solution" and sol.verified


def test_two_square_roots_that_cancel_after_one_squaring():
    sol = solve("3sqrt(x)-sqrt(x+8)=0")
    assert sol.type == "radical_equation" and sol.answer == "x = 1" and len(sol.steps) == 4


def test_base_e_quadratic_in_exponential_uses_u_substitution_and_ln():
    sol = solve("e^(2x)-5e^x+6=0")
    assert sol.type == "exponential_equation" and sol.verified and sol.answer == "x = log(2)   or   x = log(3)"
    back = next(s for s in sol.steps if s.rule == "back_substitute")
    assert "natural logarithm" in " ".join(t["text"] for t in back.substeps)


def test_base_e_drops_the_negative_value_of_u():
    sol = solve("e^(2x)+e^x-6=0")
    assert sol.answer == "x = log(2)" and "keep_positive" in [s.rule for s in sol.steps]
