from mathwalk import solve


def texts(sol):
    return [t["text"] for st in sol.steps for t in st.substeps]


# ---- A) simplify only when shorter --------------------------------------------
def test_no_pointless_simplify_in_derivative():
    sol = solve("d/dx x^2*sin(x)")
    assert sol.verified and "simplify" not in [s.rule for s in sol.steps]
    assert sol.answer == "x^2*cos(x) + 2*x*sin(x)"


def test_simplify_still_shown_when_shorter():
    sol = solve("d/dx (x^2+1)/(x^2-1)")
    assert sol.verified and sol.steps[-1].rule == "simplify"
    assert sol.answer == "-4*x/(x^2 - 1)^2"
    assert len(sol.answer) < len(sol.steps[-1].before)


def test_simpler_form_helper():
    import sympy as sp
    from mathwalk.simplify import simpler_form
    x = sp.Symbol("x")
    assert simpler_form(sp.sin(x)**2 + sp.cos(x)**2) == 1
    assert simpler_form(x**2*sp.cos(x) + 2*x*sp.sin(x)) is None


# ---- B) derivative sub-steps ---------------------------------------------------
def test_derivative_substeps():
    t = texts(solve("d/dx x^2*sin(x)"))
    assert any("product rule" in s for s in t)
    assert any("d/dx sin(x) = cos(x)" in s for s in t)
    assert any("2·x^(2 − 1) = 2*x" in s for s in t)      # worked power-rule line


def test_chain_rule_substeps():
    sol = solve("d/dx sin(x^2)")
    assert sol.verified and any("chain rule" in s for s in texts(sol))


def test_every_derivative_step_has_substeps():
    for p in ["d/dx 3*x^4", "d/dx (x+1)/(x-1)", "d/dx exp(2*x)", "d/dx 2^x", "d/dx cos(x)"]:
        sol = solve(p)
        assert sol.verified, p
        assert all(st.substeps for st in sol.steps), p


# ---- B) quadratic sub-steps ----------------------------------------------------
def test_quadratic_factoring_pair_search():
    sol = solve("x^2-5x+6=0")
    t = texts(sol)
    assert any("a = 1" in s and "b = -5" in s and "c = 6" in s for s in t)
    assert any("multiply to c = 6 and add to b = -5" in s for s in t)
    assert any("-3 × -2 = 6, sum -5  ✓" in s for s in t)
    assert any("D = (-5)² − 4·1·6 = 1" in s for s in t)


def test_quadratic_ac_method():
    sol = solve("2x^2+7x+3=0")
    assert sol.verified
    t = texts(sol)
    assert any("a·c = 2·3 = 6" in s for s in t)
    assert any("1 × 6 = 6, sum 7  ✓" in s for s in t)


def test_quadratic_check_each_root():
    for p in ["x^2-5x+6=0", "x^2-2x-1=0", "x^2+x+1=0", "x^2-2x+1=0", "x^2-3x=0", "6x^2-x-2=0"]:
        sol = solve(p)
        last = sol.steps[-1]
        assert sol.verified and last.rule == "check" and last.verified, p
        assert "✗" not in last.after and "✓" in last.after, p
        assert all("✓" in s["text"] for s in last.substeps), p


def test_quadratic_formula_discriminant_substeps():
    t = texts(solve("x^2-2x-1=0"))
    assert any("not a perfect square" in s for s in t)
    t = texts(solve("x^2+x+1=0"))
    assert any("D < 0" in s for s in t)
