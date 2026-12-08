"""Derivatives via explicit differentiation rules.

We keep an expression containing *unevaluated* Derivative(...) nodes and
rewrite one node per step. Each state's .doit() must equal the true derivative.
Every step also carries "Show how" sub-steps explaining why the rule applies.
"""
from __future__ import annotations

import sympy as sp

from .models import Solution, make_step, fmt, fmt_latex, sub
from .simplify import simpler_form
from .verify import same_expr

_FUNC_DERIV = {
    sp.sin: lambda u: sp.cos(u),
    sp.cos: lambda u: -sp.sin(u),
    sp.tan: lambda u: sp.sec(u) ** 2,
    sp.exp: lambda u: sp.exp(u),
    sp.log: lambda u: 1 / u,
    sp.asin: lambda u: 1 / sp.sqrt(1 - u**2),
    sp.acos: lambda u: -1 / sp.sqrt(1 - u**2),
    sp.atan: lambda u: 1 / (1 + u**2),
    sp.sinh: lambda u: sp.cosh(u),
    sp.cosh: lambda u: sp.sinh(u),
    sp.Abs: lambda u: sp.sign(u),
    sp.sign: lambda u: sp.S.Zero,
}

# Why each standard derivative is what it is (short, true statements).
_FUNC_WHY = {
    "sin": "This is a standard derivative: the slope of sin is cos.",
    "cos": "This is a standard derivative: the slope of cos is −sin (note the minus sign).",
    "tan": "Since tan = sin/cos, the quotient rule gives 1/cos² = sec².",
    "exp": "eˣ is the one function that is its own derivative.",
    "log": "ln(x) is the inverse of eˣ, and its slope at x is 1/x.",
    "asin": "Standard derivative of the inverse sine: 1/√(1 − x²).",
    "acos": "Standard derivative of the inverse cosine: −1/√(1 − x²).",
    "atan": "Standard derivative of the inverse tangent: 1/(1 + x²).",
    "sinh": "Standard derivative: the slope of sinh is cosh.",
    "cosh": "Standard derivative: the slope of cosh is sinh.",
    "sign": "sign(x) is constant (1 or -1) on each side of 0, so its slope is 0 everywhere except at the jump at x = 0.",
    "Abs": "|x| has slope 1 for x > 0 and -1 for x < 0, which is sign(x); at x = 0 there is a corner and no derivative.",
}


def _rewrite(expr, x, product_for_quotient=False):
    """Apply ONE rule to d/dx[expr] -> (rule, explanation, new_expr, substeps)."""
    D = lambda e: sp.Derivative(e, x)
    d = lambda e: fmt(D(e))                 # plain text  d/dx[e]
    dl = lambda e: fmt_latex(D(e))          # LaTeX       \frac{d}{dx} e
    L = fmt_latex

    if not expr.has(x):
        return ("constant", "The derivative of a constant is 0.", sp.S.Zero,
                [sub(f"{fmt(expr)} does not contain {x}, so it never changes as {x} changes."),
                 sub(f"A quantity that never changes has slope 0: {d(expr)} = 0.", f"{dl(expr)} = 0")])
    if expr == x:
        return ("variable", "The derivative of x is 1.", sp.S.One,
                [sub(f"{x} changes at exactly the rate of {x} itself, so the slope is 1.", f"{dl(x)} = 1")])

    if expr.is_Add:
        terms = list(expr.args)
        return ("sum_rule", "Sum rule: differentiate each term separately.",
                sp.Add(*[D(t) for t in terms]),
                [sub("Rule: d/dx[f + g] = f' + g'  (the derivative of a sum is the sum of the derivatives)."),
                 sub("Here the terms are: " + ",  ".join(fmt(t) for t in terms) + ".",
                     r"\text{terms: }" + r",\; ".join(L(t) for t in terms))])

    if expr.is_Mul:
        coeff, rest = expr.as_independent(x, as_Add=False)
        if coeff != 1:
            return ("constant_multiple",
                    f"Constant multiple rule: pull the constant {fmt(coeff)} out front.", coeff * D(rest),
                    [sub("Rule: d/dx[c·f] = c·f'  (a constant factor just stays in front)."),
                     sub(f"Here c = {fmt(coeff)} and f = {fmt(rest)}.",
                         f"c = {L(coeff)},\\quad f = {L(rest)}")])
        n, dd = sp.fraction(expr)
        if dd != 1 and dd.has(x) and product_for_quotient and n != 1:
            inv = dd ** -1
            return ("product_rule", "Product rule: write the fraction as f · g⁻¹, then (fg)' = f'g + fg'.",
                    D(n) * inv + n * D(inv),
                    [sub("A fraction f/g is the product f · g⁻¹, so the product rule works: (fg)' = f'g + fg'."),
                     sub(f"Here f = {fmt(n)} and g⁻¹ = {fmt(inv)}.", f"f = {L(n)},\\quad g^{{-1}} = {L(inv)}"),
                     sub("Result: (derivative of f)·g⁻¹ + f·(derivative of g⁻¹).",
                         f"{dl(n)}\\cdot {L(inv)} + {L(n)}\\cdot {dl(inv)}")])
        if dd != 1 and dd.has(x):
            return ("quotient_rule", "Quotient rule: (f/g)' = (f'g − fg') / g².",
                    (D(n) * dd - n * D(dd)) / dd**2,
                    [sub("The expression is a fraction with x in the denominator, so use the quotient rule: "
                         "(f/g)' = (f'g − fg') / g²."),
                     sub(f"Here f = {fmt(n)} and g = {fmt(dd)}.", f"f = {L(n)},\\quad g = {L(dd)}"),
                     sub(f"We need f' = {fmt(sp.diff(n, x))} and g' = {fmt(sp.diff(dd, x))}; "
                         "they are differentiated in the next steps.")])
        first, rest = expr.args[0], sp.Mul(*expr.args[1:])
        return ("product_rule", "Product rule: (fg)' = f'g + fg'.", D(first) * rest + first * D(rest),
                [sub("Two factors both contain x, so use the product rule: (fg)' = f'g + fg'."),
                 sub(f"Here f = {fmt(first)} and g = {fmt(rest)}.", f"f = {L(first)},\\quad g = {L(rest)}"),
                 sub("Result: (derivative of f)·g + f·(derivative of g).",
                     f"{dl(first)}\\cdot {L(rest)} + {L(first)}\\cdot {dl(rest)}")])

    if expr.is_Pow:
        b, e = expr.as_base_exp()
        if not e.has(x):
            if b == x:
                new = e * x ** (e - 1)
                return ("power_rule", "Power rule: d/dx[xⁿ] = n·xⁿ⁻¹.", new,
                        [sub("Rule: d/dx[xⁿ] = n·xⁿ⁻¹  (bring the exponent down, then lower it by 1)."),
                         sub(f"Here n = {fmt(e)}.", f"n = {L(e)}"),
                         sub(f"Worked out: {fmt(e)}·{x}^({fmt(e)} − 1) = {fmt(new)}.",
                             f"{L(e)}\\cdot {x}^{{{L(e)} - 1}} = {L(new)}")])
            return ("power_chain_rule",
                    "Power rule with chain rule: d/dx[uⁿ] = n·uⁿ⁻¹·u'.", e * b ** (e - 1) * D(b),
                    [sub("The base is not just x, so combine the power rule with the chain rule: d/dx[uⁿ] = n·uⁿ⁻¹·u'."),
                     sub(f"Here u = {fmt(b)} and n = {fmt(e)}.", f"u = {L(b)},\\quad n = {L(e)}"),
                     sub(f"u' = {d(b)} is differentiated in the next step.")])
        if not b.has(x):
            return ("exponential_rule", "Exponential rule: d/dx[aᵘ] = aᵘ·ln(a)·u'.",
                    expr * sp.log(b) * D(e),
                    [sub("The base is a constant and the exponent contains x: d/dx[aᵘ] = aᵘ·ln(a)·u'."),
                     sub(f"Here a = {fmt(b)} and u = {fmt(e)}.", f"a = {L(b)},\\quad u = {L(e)}")])
        return ("general_power", "Rewrite uᵛ as e^(v·ln u) and differentiate.", expr * D(e * sp.log(b)),
                [sub("Both the base and the exponent contain x, so write uᵛ = e^(v·ln u)."),
                 sub(f"Here u = {fmt(b)} and v = {fmt(e)}; then differentiate the exponent v·ln u.",
                     f"u = {L(b)},\\quad v = {L(e)}")])

    f = expr.func
    if f in _FUNC_DERIV and len(expr.args) == 1:
        u = expr.args[0]
        outer = _FUNC_DERIV[f](u)
        name = f.__name__
        if u == x:
            return (f"derivative_of_{name}", f"Standard derivative of {name}(x).", outer,
                    [sub(f"d/dx {name}(x) = {fmt(outer)}.", f"{dl(expr)} = {L(outer)}"),
                     sub(_FUNC_WHY.get(name, "This is a standard derivative from the table of derivatives."))])
        plain = _FUNC_DERIV[f](x)
        return ("chain_rule", f"Chain rule: differentiate the outer {name}, then multiply by u'.",
                outer * D(u),
                [sub(f"The input of {name} is {fmt(u)}, not just x, so use the chain rule: d/dx f(u) = f'(u)·u'."),
                 sub(f"Outer function: {name}(u) with u = {fmt(u)}.", f"u = {L(u)}"),
                 sub(f"Standard derivative: d/du {name}(u) = {fmt(_FUNC_DERIV[f](sp.Symbol('u')))}; with u = {fmt(u)} "
                     f"this is {fmt(outer)}."),
                 sub(f"Multiply by u' = {d(u)}, which is differentiated in the next step.")])

    return "sympy_fallback", "Differentiate directly.", sp.diff(expr, x), []


MAX_ORDER = 5
_ORDINAL = {1: "First", 2: "Second", 3: "Third", 4: "Fourth", 5: "Fifth"}


def solve_derivative(expr, x: sp.Symbol, problem: str, order: int = 1) -> Solution:
    sol, cur = _derivative_once(expr, x, problem)
    if order == 1:
        _add_methods(sol, expr, x, problem)
    for k in range(2, order + 1):
        nxt, cur = _derivative_once(cur, x, problem)
        if k == 2:
            for s in sol.steps:
                s.explain = f"({_ORDINAL[1]} derivative) {s.explain}"
        for s in nxt.steps:
            s.explain = f"({_ORDINAL[k]} derivative) {s.explain}"
        sol.steps += nxt.steps
        sol.verified = sol.verified and nxt.verified
        sol.answer, sol.answer_latex = nxt.answer, nxt.answer_latex
    return sol


def _no_delta(e):
    return e.replace(sp.DiracDelta, lambda *a: sp.S.Zero)


def _add_methods(sol, expr, x, problem):
    rules = [st.rule for st in sol.steps]
    if "quotient_rule" in rules:
        first, alt = ("quotient", "Using the quotient rule"), ("product", "Using the product rule")
        other = _derivative_once(expr, x, problem, product_for_quotient=True)[0]
        ok = "product_rule" in [st.rule for st in other.steps]
    elif expr.is_polynomial(x) and not expr.is_Add and sp.expand(expr) != expr and \
            {"product_rule", "power_chain_rule"} & set(rules):
        chain = "power_chain_rule" in rules and "product_rule" not in rules
        first, alt = (("chain", "Using the chain rule") if chain else ("product", "Using the product rule")), ("expand", "By expanding first")
        other = _derivative_once(expr, x, problem, expand_first=True)[0]
        ok = True
    else:
        return
    if not (ok and other.verified):
        return
    for (key, title), done in ((first, sol), (alt, other)):
        done.finalize()
        sol.methods.append({"key": key, "title": title, "default": done is sol, "steps": done.steps,
                            "answer": done.answer, "answer_latex": done.answer_latex, "check": done.check})


def _derivative_once(expr, x: sp.Symbol, problem: str, product_for_quotient=False, expand_first=False):
    """-> (Solution, the simplified derivative as an expression)"""
    xr = sp.Dummy("x", real=True)     # a plain symbol would make SymPy differentiate Abs through re() and im()
    truth = _no_delta(sp.diff(expr.subs(x, xr), xr))   # corners only matter at a single point
    sol = Solution(problem=problem, type="derivative")
    cur = sp.Derivative(expr, x)
    if expand_first:
        nxt = sp.Derivative(sp.expand(expr), x)
        sol.steps.append(make_step("expand", "Multiply out the brackets first, then differentiate term by term.", cur, nxt,
                                   same_expr(_no_delta(nxt.xreplace({x: xr}).doit()), truth),
                                   substeps=[sub("A product of brackets is a sum of powers of x once it is expanded, and sums are easy to differentiate.")]))
        cur = nxt
    for _ in range(100):
        nodes = sorted(cur.atoms(sp.Derivative), key=sp.default_sort_key)
        if not nodes:
            break
        node = nodes[0]
        rule, why, new, how = _rewrite(node.expr, x, product_for_quotient)
        nxt = cur.xreplace({node: new})
        sol.steps.append(make_step(rule, why, cur, nxt, same_expr(_no_delta(nxt.xreplace({x: xr}).doit()), truth), substeps=how))
        cur = nxt
    simp = simpler_form(cur)          # only show a simplify step if it is really shorter
    if simp is not None:
        sol.steps.append(make_step("simplify", "Simplify the result.", cur, simp, same_expr(simp.xreplace({x: xr}), truth),
                                   substeps=[sub("Combine like terms / cancel common factors until the expression is shorter.")]))
        cur = simp
    sol.answer, sol.answer_latex = fmt(cur), fmt_latex(cur)
    sol.verified = all(s.verified for s in sol.steps) and same_expr(cur.xreplace({x: xr}), truth)
    return sol, cur
