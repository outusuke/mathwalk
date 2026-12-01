from mathwalk import solve


def subs(problem):
    return [t["text"] for st in solve(problem).steps for t in st.substeps]


def test_fraction_gcf_substeps():
    t = subs("286/22")
    assert any("greatest common factor" in x and "22" in x for x in t)
    assert any("13 × 22 = 286" in x for x in t)


def test_fraction_addition_substeps():
    sol = solve("1/2+1/3")
    assert sol.answer == "5/6" and sol.verified
    assert any("least common denominator" in x for x in subs("1/2+1/3"))
    assert "Decimal form" in sol.alt_forms[0]


def test_multiplication_and_power_substeps():
    assert any("1081" in x for x in subs("47*23"))
    assert any("2·2·2" in x for x in subs("2^3"))


def test_linear_has_check_step():
    sol = solve("2x+3=11")
    assert sol.steps[-1].rule == "check" and "✓" in sol.steps[-1].after
