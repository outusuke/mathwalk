"""Classify a problem and dispatch to the right step engine."""
from __future__ import annotations

import re
import sympy as sp
from sympy.printing.latex import LatexPrinter
from .compare import compare_numbers
from .averages import average_problem
from .convert import convert_problem
from .trig_values import trig_value
from .units import unit_problem
from .rounding import rounding_problem
from .divisors import divisor_problem
from .fraction_of import fraction_of
from .ratio import ratio_share
from .percent import percent_problem
from .errors import SOFT_ERRORS

from .arithmetic import solve_arithmetic
from .derivative import MAX_ORDER, solve_derivative
from .complex_equation import solve_complex_equation
from .complex_expression import reduce_sides_step, solve_complex_expression, without_unit_factors
from .linear import solve_linear
from .models import Solution, make_step, sub, fmt, fmt_latex, decimal_mode
from .parser import ParseError, has_decimals, i_as_unit, imaginary_unit_active, normalize, parse, parse_equation, reads_i_as_unit
from .simplify import simpler_form, same_expr_real
from .quadratic import solve_quadratic
from . import advanced
from .integral import INT_RE, parse_integral, solve_integral
from .systems import split_system, solve_system
from .inequality import REL_RE, parse_inequality, solve_inequality, set_ineq_text, _OPS
from .trig_inequality import solve_trig_inequality
from . import verify as V
from .verify import same_expr
from .limit import LIM_RE, parse_limit, solve_limit
from .rational import simplify_rational
from . import transcendental
from .numeric import solve_numeric
from .teach import expand_subs, combine_like_subs, factor_subs
from .walks import box_expand_walk, quad_factor_walk


class UnsupportedProblem(ValueError):
    def __init__(self, message, variables=None):
        super().__init__(message)
        self.variables = variables


_DERIV_RE = re.compile(
    r"^\s*(?:d(?:\^(?P<n1>\d+)|(?P<n2>\d+))?\s*/\s*d\s*(?P<var>[a-zA-Z])(?:\^(?P<m1>\d+)|(?P<m2>\d+))?\s*:?"
    r"|(?:(?P<word>second|third|fourth|fifth|\d+(?:st|nd|rd|th))\s+)?derivative\s+of|diff\s*(?=\())", re.I)
_ORDER_WORDS = {"second": 2, "third": 3, "fourth": 4, "fifth": 5}


def _derivative_order(m) -> int:
    top = m.group("n1") or m.group("n2")
    bottom = m.group("m1") or m.group("m2")
    if m.group("word"):
        w = m.group("word").lower()
        order = _ORDER_WORDS.get(w) or int(w[:-2])
    elif top or bottom:
        if top != bottom:
            raise ParseError("Write a higher derivative as d^2/dx^2 (the same number on top and bottom).")
        order = int(top)
    else:
        return 1
    if not 1 <= order <= MAX_ORDER:
        raise UnsupportedProblem(f"Derivatives up to order {MAX_ORDER} are supported.")
    return order


I_BESIDE_LETTERS = ("i is next to another letter here, so it is read as an ordinary letter, and no answer is given that holds "
                    "for every value of the letters. Put numbers in for the letters you are not solving for. "
                    "(i is read as the imaginary unit only when it is the only letter.)")


def _pick_var(expr, var: str | None) -> sp.Symbol:
    syms = sorted(expr.free_symbols, key=lambda s: s.name)
    if var:
        return sp.Symbol(var)
    if len(syms) == 1:
        return syms[0]
    if not syms:
        raise UnsupportedProblem("No variable found.")
    names = [s.name for s in syms]
    raise UnsupportedProblem(f"This has several variables ({', '.join(names)}). Choose which one to solve for.", names)


def _refuse_unknown_in_complex_exponent(*exprs):
    """e^(i*pi*x) = 1 repeats every full turn, so a finite list of answers would be incomplete."""
    if any(t.has(sp.I) and t.free_symbols for ex in exprs for t in ex.atoms(sp.exp)):
        raise UnsupportedProblem("The unknown is inside an exponent with i, so there are infinitely many solutions "
                                 "(they repeat every full turn). This solver can't list them yet.")


def solve(problem: str, var: str | None = None, i_is_var: bool = False) -> Solution:
    """Solve `problem` (plain text) and return a verified step-by-step Solution. i_is_var keeps i an ordinary letter."""
    with decimal_mode(has_decimals(problem)), i_as_unit(reads_i_as_unit(problem) and not i_is_var):
        sol = _solve(problem, var).finalize()
    if _reads_log_as_ln(problem):
        sol.alt_forms.append(LOG_NOTE)
    return sol


LOG_NOTE = "Note: log(x) means the natural logarithm (base e), the same as ln(x). For base 10 write log10(x) or log(x, 10)."


def _reads_log_as_ln(text: str) -> bool:
    """True if some log( has a single argument, i.e. no comma at its own bracket level."""
    for m in re.finditer(r"(?<![A-Za-z0-9_])log\s*\(", text):
        depth = 1
        for ch in text[m.end():]:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    return True
            elif ch == "," and depth == 1:
                break
    return False


def _solve(problem: str, var: str | None = None) -> Solution:
    text = problem.strip()
    if re.match(r"\s*(sin|cos|tan)\s*\(", text, re.I) and (done := trig_value(text, problem)):
        return done
    if re.match(r"\s*round\s", text, re.I) and (done := rounding_problem(text, problem)):
        return done
    if (done := convert_problem(text, problem) or unit_problem(text, problem)):
        return done
    if re.match(r"\s*(gcd|gcf|hcf|lcm|prime factors|factors)\b", text, re.I) and (done := divisor_problem(text, problem)):
        return done
    if re.match(r"\s*(average|mean|median|range)\s+of\b", text, re.I) and (done := average_problem(text, problem)):
        return done
    if " of " in text.lower() and (done := fraction_of(text, problem) or ratio_share(text, problem)):
        return done
    if ("%" in text or "percent" in text.lower()) and (done := percent_problem(text, problem)):
        return done

    # ---- derivative: "d/dx x^2 sin(x)", "derivative of ...", "diff(...)" ----
    m = _DERIV_RE.match(text)
    if m:
        body = text[m.end():].strip()
        if m.group(0).lower().lstrip().startswith("diff"):   # diff(expr) -> expr
            body = body[1:-1] if body.endswith(")") else body[1:]
        order = _derivative_order(m)
        expr = parse(body)
        x = sp.Symbol(m.group("var")) if m.group("var") else _pick_var(expr, var)
        return solve_derivative(expr, x, problem, order)

    # ---- integrals: "integrate x^2 sin(x)", "∫ x dx", "integrate x^2 from 0 to 1" ----
    if INT_RE.match(text):
        body, ivar, lim = parse_integral(text)
        expr = parse(body)
        x = sp.Symbol(ivar) if ivar else _pick_var(expr, var)
        limits = tuple(parse(t) for t in lim) if lim else None
        return solve_integral(expr, x, problem, limits)

    # ---- limits: "lim x->0 sin(x)/x", "limit of ... as x->oo" ---------------------
    if LIM_RE.match(text):
        try:
            body, lv, tgt, dr = parse_limit(text)
        except ValueError as exc:
            raise ParseError(str(exc)) from exc
        x = sp.Symbol(lv)
        try:
            return solve_limit(parse(body), x, parse(tgt), dr, problem)
        except NotImplementedError as exc:
            raise UnsupportedProblem(f"This limit is beyond what the solver can do yet ({exc}).") from exc

    # ---- systems: "x+y=5, x-y=1" ------------------------------------------
    parts = split_system(text)
    if len(parts) >= 2 and all(p.count("=") == 1 for p in parts):
        if imaginary_unit_active():
            sides = [parse(side) for p in parts for side in p.split("=")]
            _refuse_unknown_in_complex_exponent(*sides)
            if any(s.has(sp.I) for s in sides):
                raise UnsupportedProblem("Systems with non-real numbers in them aren't supported yet.")
        try:
            return solve_system(parts, problem)
        except (NotImplementedError, sp.PolynomialError) as exc:
            raise UnsupportedProblem("This system is beyond what the solver can do yet.") from exc

    # ---- inequalities: x^2-5x+6>0, 2x+3<=11 ---------------------------------
    if REL_RE.search(text) and "->" not in text and "=" not in text.replace("<=", "").replace(">=", "").replace("≤", "").replace("≥", ""):
        l, op, r = parse_inequality(text)
        if (l - r).has(sp.I):
            raise UnsupportedProblem("Complex numbers can't be put in order, so this inequality has no meaning.")
        if not (l.free_symbols | r.free_symbols) and var is None:
            compared = None if _typed_symbols(text) else compare_numbers(text, l, op, r, problem)
            return compared or _constant_relation(text, l, op, r, problem)
        x = _pick_var(l + r, var)
        if any(t.has(x) for t in (l - r).atoms(sp.sin, sp.cos, sp.tan, sp.cot, sp.sec, sp.csc)):
            # SymPy gives one turn of a periodic answer, so only the shapes we can prove are answered
            sol = solve_trig_inequality(l, op, r, x, problem)
            if sol is None:
                raise UnsupportedProblem("No proven answer for this inequality. Inequalities with sin, cos or tan "
                                         "are supported as trig(a*x + b) compared with a number, e.g. sin(x) > 1/2.")
            return sol
        return _with_domain(solve_inequality(l, op, r, x, problem), text, (l, op, r))

    # ---- equations -----------------------------------------------------------
    if text.count("=") == 1:
        return _with_domain(_solve_equation(text, var, problem), text)

    if "=" in text:
        raise UnsupportedProblem("Expected exactly one '=' sign.")

    # ---- plain expressions -------------------------------------------------
    expr = parse(text)
    if imaginary_unit_active():
        done = solve_complex_expression(text, problem)
        if done is not None:
            return done
    if not expr.free_symbols and not _typed_symbols(text):
        return solve_arithmetic(text)
    return _simplify_expression(expr, problem)


def _solve_equation(text, var, problem):
    eq = parse_equation(text)
    _refuse_unknown_in_complex_exponent(eq.lhs, eq.rhs)
    if not (eq.lhs.free_symbols | eq.rhs.free_symbols) and var is None:
        return _constant_equation(eq, text, problem)
    x = _pick_var(eq.lhs + eq.rhs, var)
    if (eq.lhs.free_symbols | eq.rhs.free_symbols) - {x}:   # symbolic constants, e.g. x + y = 3
        sol = _linear_in_parameters(eq, x, problem)
        if sol is None and sp.Symbol("i") in eq.lhs.free_symbols | eq.rhs.free_symbols:
            raise UnsupportedProblem(I_BESIDE_LETTERS)
        return sol or _generic_equation(eq, x, problem)
    if (eq.lhs - eq.rhs).has(sp.I):
        sol = solve_complex_equation(eq, x, problem)
        if sol is None:
            raise UnsupportedProblem("This equation has non-real numbers in it, and no complete list of answers could be found.")
        return sol
    try:
        deg = sp.Poly(sp.expand(eq.lhs - eq.rhs), x).degree()
    except sp.PolynomialError:
        deg = None
    if deg in (0, 1, -sp.oo) and eq.lhs.is_polynomial(x) and eq.rhs.is_polynomial(x):   # 0 or -oo = x cancelled out (contradiction / identity)
        return solve_linear(eq, x, problem)
    if deg == 2:
        return solve_quadratic(eq, x, problem, methods=True)
    return _advanced(eq, x, problem)

def _with_domain(sol, text, ineq=None):
    """Plain parsing cancels x/x to 1, which silently puts x = 0 back into the domain; say so again."""
    pts = _lost_points(text)
    if not pts or " except " in sol.answer:
        return sol
    sol.methods = []    # the alternatives would not carry the domain steps added below
    x, holes = pts
    shown = ", ".join(fmt(h) for h in holes)
    if sol.answer.startswith("All real numbers"):
        sol.answer = f"All real numbers except {x} = {shown}"
        sol.answer_latex = f"\\text{{All real numbers except }} {fmt_latex(x)} = {', '.join(fmt_latex(h) for h in holes)}"
        sol.steps.append(make_step("restrictions", "A denominator can't be 0, so these values are not allowed.",
                                   text.strip(), f"{x} ≠ {shown}", all(_is_pole(text, x, h) for h in holes)))
        return sol
    if ineq is not None and sol.answer != "No solution":
        l, op, r = ineq
        truth = sp.solveset(_OPS[op](l, r), x, sp.S.Reals)
        if isinstance(truth, sp.ConditionSet) or not any(truth.contains(h) == sp.true for h in holes):
            return sol
        left = truth - sp.FiniteSet(*holes)
        sol.answer, sol.answer_latex = set_ineq_text(left, x), set_ineq_text(left, x, latex=True)
        sol.steps.append(make_step("restrictions", "A denominator can't be 0, so take these values out of the answer.",
                                   text.strip(), f"{x} ≠ {shown}", all(_is_pole(text, x, h) for h in holes)))
        return sol
    parts = sol.answer.split("   or   ")
    if all(p.startswith(f"{x} = ") for p in parts):
        kept = [p for p in parts if p[len(f"{x} = "):] not in {fmt(h) for h in holes}]
        if len(kept) != len(parts):
            sol.answer = "   or   ".join(kept) or "No solution"
            if not kept:
                sol.answer_latex = sol.answer
            gone = ", ".join(fmt(h) for h in holes if fmt(h) in {q[len(f"{x} = "):] for q in parts})
            sol.steps.append(make_step("reject_undefined", f"{x} = {gone} makes a denominator 0 in the original equation, so it is thrown out.",
                                       "   or   ".join(parts), sol.answer,
                                       all(_is_pole(text, x, h) for h in holes if fmt(h) in gone.split(", "))))
    return sol


def _typed_exprs(text):
    parts = [t for t in re.split(r"<=|>=|<|>|≤|≥|=", normalize(text)) if t.strip()]
    return [parse(t, evaluate=False) for t in parts]


def _typed_symbols(text):
    return set().union(*(e.free_symbols for e in _typed_exprs(text)))


def _lost_points(text):
    """(unknown, points where a denominator of the problem exactly as typed is 0), or None."""
    exprs = _typed_exprs(text)
    syms = _typed_symbols(text)
    if len(syms) != 1:
        return None
    x = next(iter(syms))
    holes = set()
    for e in exprs:
        for p in e.atoms(sp.Pow):
            if p.exp.is_number and p.exp.is_negative and p.base.has(x):
                s = sp.solveset(p.base, x, sp.S.Reals)
                if not isinstance(s, sp.FiniteSet):
                    return None
                holes |= set(s)
    if not holes:
        return None
    return x, sorted(holes, key=lambda h: float(sp.N(h)))


def _is_pole(text, x, h):
    return any(p.base.subs(x, h) == 0 for e in _typed_exprs(text) for p in e.atoms(sp.Pow)
               if p.exp.is_number and p.exp.is_negative and p.base.has(x))


def _constant_relation(text, l, op, r, problem):
    """The unknown cancelled (x - x < 1, x/x >= 1): true everywhere it is defined, or nowhere."""
    if not _typed_symbols(text):
        raise UnsupportedProblem("No variable found.")
    holds = {"<": l < r, "<=": l <= r, ">": l > r, ">=": l >= r}[op]
    if holds not in (sp.true, sp.false):
        raise UnsupportedProblem("Could not decide whether this holds.")
    d = float(sp.N(l - r))
    by_number = {"<": d < 0, "<=": d <= 0, ">": d > 0, ">=": d >= 0}[op]
    sol = Solution(problem=problem, type="inequality")
    sol.steps.append(make_step("compare_sides", "No unknown is left, so just compare the two sides.",
                               text.strip(), "true" if holds else "false", bool(holds) == by_number))
    sol.answer = sol.answer_latex = "All real numbers" if holds else "No solution"
    return _with_domain(sol, text)


def _euler_working(t, power):
    c, s_ = sp.cos(t), sp.sin(t)
    tl, cl, sl = sp.latex(t), sp.latex(c), sp.latex(s_)
    el = sp.latex(power)
    tl = rf"\left({tl}\right)" if t.could_extract_minus_sign() else tl
    sl = rf"\left({sl}\right)" if s_.could_extract_minus_sign() else sl
    value = sp.expand_complex(sp.exp(sp.I * t))
    return [
        sub("Write the power of e as cosine plus i times sine.", rf"e^{{{el}}} = \cos {tl} + i\sin {tl}"),
        sub("Evaluate the cosine and the sine.", rf"= {cl} + i\cdot {sl}"),
        sub("Simplify.", rf"= {sp.latex(value)}"),
    ]


class _ValuesTex(LatexPrinter):
    """Prints the problem with each key of `values` replaced by its text."""

    def __init__(self, values):
        super().__init__()
        self.values = values

    def _print(self, expr, **kwargs):
        if isinstance(expr, sp.Basic) and expr in self.values:
            return self.values[expr]
        return super()._print(expr, **kwargs)


def _evaluated_exponents(e):
    """The expression as typed, with each exponent of e worked out, so i*2 shows as 2i and not i 2."""
    args = [_evaluated_exponents(a) for a in e.args]
    if isinstance(e, sp.Pow) and e.base == sp.E:
        args[1] = args[1].doit()
    elif isinstance(e, sp.exp):
        args[0] = args[0].doit()
    if e.is_Add or e.is_Mul or e.is_Pow:
        return e.func(*args, evaluate=False)
    return e.func(*args) if args else e


def _euler_step(text, eq):
    left, right = normalize(text).split("=", 1)
    with i_as_unit(False):   # keep i as a plain symbol so the step can show the problem as typed
        typed = sp.Eq(_evaluated_exponents(without_unit_factors(parse(left, evaluate=False))), parse(right), evaluate=False)
    i = sp.Symbol("i")
    powers = sorted({p for side in (typed.lhs, typed.rhs) for p in (*side.atoms(sp.Pow), *side.atoms(sp.exp))
                     if p.base == sp.E and p.exp.has(i) and not (p.exp.free_symbols - {i})}, key=sp.default_sort_key)
    if not powers:
        return None
    angles = {p: sp.simplify(p.exp / i) for p in powers}
    working = [line for p in powers for line in _euler_working(angles[p], p.exp)]
    shown = _ValuesTex({p: rf"\left({sp.latex(sp.expand_complex(sp.exp(sp.I * angles[p])))}\right)" for p in powers})
    working.append(sub("Put the value back into the problem." if len(powers) == 1 else "Put the values back into the problem.",
                       f"{shown.doprint(typed.lhs)} = {shown.doprint(typed.rhs)}"))
    value = (typed.lhs - typed.rhs).xreplace({i: sp.I})
    same = abs(complex(sp.N(value)) - complex(sp.N(eq.lhs - eq.rhs))) < 1e-9
    return make_step("euler_formula", "Euler's formula, e^(i*t) = cos(t) + i*sin(t), turns each power of e with an i "
                     "in it into an ordinary complex number.", typed, eq, same, substeps=working)


def _constant_equation(eq, text, problem, as_unit=None):
    """Both sides are numbers (the unknown cancelled, as in x - x = 1, or was multiplied by 0)."""
    left, right = normalize(text).split("=", 1)
    typed_unknown = bool(parse(left, evaluate=False).free_symbols | parse(right, evaluate=False).free_symbols)
    imaginary = as_unit is not None
    both = eq if as_unit is None else as_unit
    diff = both.lhs - both.rhs
    equal = sp.simplify(sp.expand_complex(diff) if imaginary else diff) == 0
    numerically_equal = abs(complex(sp.N(diff))) < 1e-9
    if numerically_equal and not equal:
        raise UnsupportedProblem("Could not decide whether the two sides are equal.")
    after = "true" if equal else "false"
    sol = Solution(problem=problem, type="equation")
    before = eq
    if imaginary_unit_active() and reads_i_as_unit(text):
        first = _euler_step(text, eq)
        if first is None:
            first = reduce_sides_step(text, eq)
            if first is not None:
                before = sp.Eq(sp.expand_complex(eq.lhs), sp.expand_complex(eq.rhs), evaluate=False)
        if first is not None:
            sol.steps.append(first)
    note = "i is the imaginary unit here, and no unknown is left, so compare the two sides as complex numbers."
    sol.steps.append(make_step("compare_sides", note if imaginary else "No unknown is left, so just compare the two sides.",
                               before, after, equal == numerically_equal))
    if typed_unknown and not imaginary:
        sol.answer = sol.answer_latex = "All real numbers" if equal else "No solution"
    else:
        sol.answer = sol.answer_latex = "True" if equal else "False"
    return sol


def _advanced(eq, x, problem):
    f = eq.lhs - eq.rhs
    tries = []
    if eq.has(sp.log): tries.append(transcendental.solve_log)
    if any(t.has(x) for t in f.atoms(sp.sin, sp.cos, sp.tan)): tries.append(transcendental.solve_trig)
    if f.has(sp.Abs): tries.append(advanced.solve_abs)
    if any(p.exp.has(x) and not p.base.has(x) for p in f.atoms(sp.Pow)) or any(t.has(x) for t in f.atoms(sp.exp)): tries.append(advanced.solve_exponential)
    if any(p.exp.is_Rational and p.exp.q == 2 and p.base.has(x) for p in f.atoms(sp.Pow)): tries.append(advanced.solve_radical)
    if any(sp.denom(sp.together(t)).has(x) for t in (eq.lhs, eq.rhs)): tries.append(advanced.solve_rational)
    try:
        if sp.Poly(sp.expand(f), x).degree() >= 3: tries.append(advanced.solve_polynomial)
    except sp.PolynomialError:
        pass
    for fn in tries:
        try:
            r = fn(eq, x, problem)
        except SOFT_ERRORS:
            r = None
        if r is not None:
            return r
    return _generic_equation(eq, x, problem)


def _linear_in_parameters(eq, x, problem):
    """a·x + g = 0 with a a nonzero number and g holding other letters: x = -g/a for every value of those letters."""
    f = sp.expand(eq.lhs - eq.rhs)
    if not f.free_symbols - {x}:
        return None
    try:
        a, g = sp.Poly(f, x).all_coeffs() if sp.Poly(f, x).degree() == 1 else (None, None)
    except sp.PolynomialError:
        return None
    if a is None or a.free_symbols or a == 0:
        return None
    s = sp.simplify(-g / a)
    sol = Solution(problem=problem, type="linear_equation")
    sol.steps.append(make_step("solve_for_variable",
                               f"The equation is linear in {fmt(x)}. Move the other terms to the right"
                               + (f" and divide by {fmt(a)}." if a != 1 else "."),
                               eq, sp.Eq(x, s, evaluate=False), V.is_zero(f - a * (x - s))))
    sol.answer, sol.answer_latex = fmt(sp.Eq(x, s, evaluate=False)), fmt_latex(sp.Eq(x, s, evaluate=False))
    sol.verified = sol.steps[0].verified
    return sol


def _periodic_families(result):
    parts = result.args if isinstance(result, sp.Union) else (result,)
    n = sp.Symbol("n", integer=True)
    out = []
    for p in parts:
        if not (isinstance(p, sp.ImageSet) and p.base_set == sp.S.Integers):
            return None
        lam = p.lamda
        out.append(lam.expr.subs(lam.variables[0], n))
    return out


def _generic_equation(eq, x, problem) -> Solution:
    """Fallback: right answer from SymPy, but only ONE opaque step."""
    result = sp.solveset(sp.Eq(eq.lhs, eq.rhs), x, sp.S.Reals)
    if result.has(sp.ConditionSet):
        numeric_sol = solve_numeric(eq, x, problem)
        if numeric_sol is not None:
            return numeric_sol
        raise UnsupportedProblem("This equation type isn't supported yet, so no reliable answer can be given.")
    sol = Solution(problem=problem, type="equation_generic", detailed=False)
    gap = sp.Complement(sp.S.Reals, result)
    shown = f"All real numbers except {fmt(x)} = {', '.join(fmt(g) for g in sorted(gap, key=lambda g: float(sp.N(g))))}" \
        if isinstance(gap, sp.FiniteSet) and result != sp.S.Reals else fmt(result)
    sol.steps.append(make_step("solve_with_cas",
                               "No detailed steps available for this equation type yet; solved by computer algebra.",
                               eq, shown, check=V.sampled(V.eq_agrees(eq, x, result))))
    if isinstance(result, sp.FiniteSet) and result:
        ordered = sorted(result, key=lambda r: float(sp.N(r)))
        shown = "   or   ".join(f"{fmt(x)} = {fmt(r)}" for r in ordered)
        sol.steps[-1].after = shown
        sol.answer = shown
        sol.answer_latex = r" \quad\text{or}\quad ".join(f"{fmt_latex(x)} = {fmt_latex(r)}" for r in ordered)
    elif _periodic_families(result):
        fams = _periodic_families(result)
        shown = "   or   ".join(f"{fmt(x)} = {fmt(v)}" for v in fams) + "   (n = any integer)"
        sol.steps[-1].after = shown
        sol.answer = shown
        sol.answer_latex = r" \quad\text{or}\quad ".join(f"{fmt_latex(x)} = {fmt_latex(v)}" for v in fams) + r"\quad (n\in\mathbb{Z})"
    elif result == sp.S.EmptySet:
        sol.answer = sol.answer_latex = "No solution"
    elif result == sp.S.Reals:
        sol.answer = sol.answer_latex = "All real numbers"
    elif shown != fmt(result):
        sol.answer = sol.answer_latex = shown
    else:
        sol.answer, sol.answer_latex = fmt(result), sp.latex(result)
    if isinstance(result, sp.FiniteSet) and result.has(sp.CRootOf):
        sol.alt_forms.append("In decimals: " + "   or   ".join(f"{fmt(x)} ≈ {sp.N(r, 10)}" for r in sorted(result, key=lambda r: float(sp.N(r)))))
    if _has_complex_roots(eq, x):
        sol.alt_forms.append("Real solutions only. This polynomial also has complex (non-real) roots.")
    return sol


def _has_complex_roots(eq, x) -> bool:
    try:
        sqf = sp.Poly(sp.Poly(eq.lhs - eq.rhs, x).sqf_part(), x)
        return sqf.degree() >= 3 and sqf.degree() > sqf.count_roots()
    except SOFT_ERRORS:
        return False


def _simplify_expression(expr, problem) -> Solution:
    rat = simplify_rational(expr, problem)
    if rat is not None:
        return rat
    sol = Solution(problem=problem, type="simplify_expression")
    cur = expr
    nxt = sp.expand(cur)
    if nxt != cur:
        sol.steps.append(make_step("expand", "Expand brackets and multiply out.", cur, nxt, same_expr_real(cur, nxt),
                                   substeps=expand_subs(cur, nxt), walk=box_expand_walk(cur, nxt) or None))
        cur = nxt
    final = simpler_form(cur, real=True)
    if final is not None and sol.steps and sp.expand(final) == cur:
        final = None                  # typed brackets were asked to be multiplied out; don't fold them back
    if final is None and not sol.steps:
        final = _factored(cur)
    if final is not None and sp.expand(final) == cur and not sol.steps:
        sol.steps.append(_factor_step(cur, final))
        cur = final
    elif final is not None:
        sol.steps.append(make_step("simplify", "Combine and simplify.", cur, final, same_expr_real(cur, final),
                                   substeps=combine_like_subs(cur, final)))
        cur = final
    sol.answer, sol.answer_latex = fmt(cur), fmt_latex(cur)
    sol.verified = all(s.verified for s in sol.steps) and same_expr_real(expr, cur)   # with no steps this is the only check
    try:
        typed = parse(problem, evaluate=False)    # parsing already turned e^(ln x) and x/x into x and 1 and lost the domain
    except (ParseError, ValueError):
        typed = expr
    before, after = _pole_conditions(typed), _pole_conditions(cur)
    if before and not before <= after and not cur.has(sp.tan, sp.cot, sp.sec, sp.csc):
        shown = [f"{fmt(c)} = 0" for c in sorted(before, key=fmt)]
        sol.alt_forms.append("Equal wherever the original is defined: it is undefined where "
                             + (", ".join(shown[:-1]) + " or " + shown[-1] if len(shown) > 1 else shown[0]) + ".")
    elif len(expr.free_symbols) == 1:
        note = _narrower_domain(typed, cur) if typed.has(sp.log, sp.Pow, sp.exp) else None
        if note:
            sol.alt_forms.append(note)
    return sol


def _factored(e):
    """sp.factor(e) for a polynomial in letters that does change, else None."""
    try:
        if not e.free_symbols or not e.is_polynomial(*e.free_symbols):
            return None
        f = sp.factor(e)
    except SOFT_ERRORS:
        return None
    return f if f != e else None


def _factor_step(cur, final):
    syms = sorted(cur.free_symbols, key=str)
    walk, subs = None, []
    if len(syms) == 1:
        x = syms[0]
        subs = factor_subs(cur, x)
        P = sp.Poly(cur, x)
        if P.degree() == 2:
            c, b, a = (P.coeff_monomial(x ** k) for k in (0, 1, 2))
            walk = quad_factor_walk(a, b, c, x, cur, final, zero=False) or None
    return make_step("factor", "Factor the expression.", cur, final, same_expr_real(cur, final), substeps=subs, walk=walk)


def _pole_conditions(e):
    """Numerators of every denominator in e as typed: the expressions that must not be 0."""
    out = set()
    for p in e.atoms(sp.Pow):
        if p.exp.is_number and p.exp.is_negative and p.base.free_symbols:
            out.add(sp.factor(sp.fraction(sp.together(p.base))[0]))
    return {c for c in out if not c.is_number}


def _real_domain(e, x):
    """Where every log argument is > 0 and every even root has an argument >= 0 (None if SymPy can't say)."""
    dom = sp.S.Reals
    for t in e.atoms(sp.log, sp.Pow):
        if isinstance(t, sp.log):
            cond = sp.Gt(t.args[0], 0)
        elif t.exp.is_Rational and t.exp.q % 2 == 0 and t.base.has(x):
            cond = sp.Ge(t.base, 0)
        else:
            continue
        if not cond.has(x):
            continue
        part = sp.solveset(cond, x, sp.S.Reals)
        if isinstance(part, sp.ConditionSet):
            return None
        dom = dom & part
    return dom


def _narrower_domain(orig, result):
    """A note when the original (e^(ln x), sqrt(x)^2) exists on fewer real x than its simplified form."""
    x = next(iter(orig.free_symbols))
    try:
        d0, d1 = _real_domain(orig, x), _real_domain(result, x)
    except SOFT_ERRORS:
        return None
    if d0 is None or d1 is None or d0 == d1 or d0 == sp.S.Reals or not d0.is_subset(d1):
        return None
    return f"Equal wherever the original is defined, which is only {set_ineq_text(d0, x)}."
