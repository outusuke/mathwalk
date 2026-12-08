from __future__ import annotations

import sympy as sp

from .errors import SOFT_ERRORS
from .models import fmt, fmt_latex, sub


def _paren_latex(r) -> str:
    return r"\left(" + sp.latex(r) + r"\right)"


def _side(e, x, r):
    ph = sp.Symbol(f"({fmt(r)})")
    return fmt(e.subs(x, ph)), sp.latex(e, symbol_names={x: _paren_latex(r)})


def _val(v, approx: bool):
    v = sp.simplify(v)
    if approx and not v.is_Rational:
        try:
            return f"{fmt(v)} ≈ {sp.N(v, 4)}", rf"{sp.latex(v)} \approx {sp.N(v, 4)}"
        except SOFT_ERRORS:
            pass
    return fmt(v), sp.latex(v)


def check_subs(eq, x, roots, approx: bool = False) -> list:
    out = []
    try:
        for r in roots:
            name = f"{x} = {fmt(r)}"
            lt, ll = _side(eq.lhs, x, r)
            rt, rl = _side(eq.rhs, x, r)
            out.append(sub(f"Try {name}. Write the original equation and replace every {x} with ({fmt(r)}).",
                           f"{ll} = {rl}"))
            lv, lvl = _val(eq.lhs.subs(x, r), approx)
            rv, rvl = _val(eq.rhs.subs(x, r), approx)
            out.append(sub(f"Work out the left side first: {lt} = {lv}.", rf"{ll} = {lvl}"))
            out.append(sub(f"Now the right side: {rt} = {rv}.", rf"{rl} = {rvl}"))
            same = sp.simplify(eq.lhs.subs(x, r) - eq.rhs.subs(x, r)) == 0
            if not same:
                try:
                    same = abs(complex(sp.N(eq.lhs.subs(x, r) - eq.rhs.subs(x, r)))) < 1e-9
                except SOFT_ERRORS:
                    same = False
            if same:
                out.append(sub(f"Both sides are the same ({lv}), so {name} works ✓.", rf"{lvl} = {rvl}\;\checkmark"))
            else:
                out.append(sub(f"The sides are different ({lv} ≠ {rv}), so {name} is NOT a solution ✗. "
                               f"We throw it away.", rf"{lvl} \neq {rvl}\;\times"))
    except SOFT_ERRORS:
        return []
    return out


def two_cases_subs(inner, v, x) -> list:
    return [
        sub(f"|A| is the distance of A from 0 on the number line. Here A = {fmt(inner)} and the distance is {fmt(v)}.",
            rf"\left|{sp.latex(inner)}\right| = {sp.latex(v)}"),
        sub(f"Two numbers are exactly {fmt(v)} away from 0: {fmt(v)} itself and {fmt(-v)}. "
            f"So A can be {fmt(v)} or {fmt(-v)}.",
            rf"{sp.latex(inner)} = {sp.latex(v)} \quad\text{{or}}\quad {sp.latex(inner)} = {sp.latex(-v)}"),
        sub("We solve each of these two equations separately."),
    ]


def _is_square(n) -> bool:
    n = sp.Rational(n)
    return n > 0 and sp.sqrt(n).is_rational


def _explain_core(c, x, out, depth=0):
    from .quadratic import _factor_substeps  # avoids a circular import
    if depth > 3:
        return
    try:
        P = sp.Poly(c, x)
    except sp.PolynomialError:
        return
    deg = P.degree()
    if deg < 2:
        return
    fl = sp.factor_list(c)[1]
    if len(fl) == 1 and fl[0][1] == 1:
        out.append(sub(f"{fmt(c)} cannot be split any further using whole numbers."))
        return
    terms = [m[0] for m in P.monoms()]
    m = 0
    for e in terms:
        m = sp.igcd(m, e)
    # x^4 - 5x^2 + 4 is a quadratic in u = x^2
    if m > 1 and deg // m == 2:
        u = sp.Symbol("u")
        cu = sp.expand(c.subs(x, sp.Symbol("t")).subs(sp.Symbol("t"), u ** sp.Rational(1, m)))
        out.append(sub(f"Every power of {x} here is a multiple of {m}, so treat {fmt(x ** m)} as one block called u.",
                       rf"u = {sp.latex(x ** m)} \;\Rightarrow\; {sp.latex(c)} = {sp.latex(cu)}"))
        a, b, k = sp.Poly(cu, u).all_coeffs()
        out += _factor_substeps(a, b, k, u, sp.expand(b ** 2 - 4 * a * k))
        fu = sp.factor(cu)
        back = fu.subs(u, x ** m)
        out.append(sub(f"Put {fmt(x ** m)} back in place of u.", rf"{sp.latex(fu)} \;\to\; {sp.latex(back)}"))
        for f in sp.Mul.make_args(back):
            base = f.base if f.is_Pow else f
            if sp.Poly(base, x).degree() >= 2 and sp.factor(base) != base:
                out.append(sub(f"Look at ({fmt(base)}) again: it can be factored more."))
                _explain_core(sp.expand(base), x, out, depth + 1)
        out.append(sub("All the pieces together:", sp.latex(sp.factor(c))))
        return
    if deg == 2 and len(terms) == 2 and 0 in terms and P.all_coeffs()[0] > 0 and P.all_coeffs()[-1] < 0 \
            and _is_square(P.all_coeffs()[0]) and _is_square(-P.all_coeffs()[-1]):
        A = sp.sqrt(P.all_coeffs()[0]) * x
        B = sp.sqrt(-P.all_coeffs()[-1])
        out.append(sub("This is a difference of two squares: a² − b² = (a − b)(a + b).", r"a^2 - b^2 = (a-b)(a+b)"))
        out.append(sub(f"{fmt(c)} = ({fmt(A)})² − ({fmt(B)})², so a = {fmt(A)} and b = {fmt(B)}.",
                       rf"{sp.latex(c)} = \left({sp.latex(A)}\right)^2 - \left({sp.latex(B)}\right)^2 = "
                       rf"\left({sp.latex(A - B)}\right)\left({sp.latex(A + B)}\right)"))
        return
    if deg == 2:
        a, b, k = P.all_coeffs()
        if _is_square(a) and _is_square(k) and sp.simplify(b * b - 4 * a * k) == 0 and b != 0:
            A, B = sp.sqrt(a) * x, sp.sqrt(k)
            sg = "+" if b > 0 else "-"
            out.append(sub("Perfect square pattern: a² + 2ab + b² = (a + b)²  and  a² − 2ab + b² = (a − b)².",
                           r"a^2 \pm 2ab + b^2 = (a \pm b)^2"))
            out.append(sub(f"The first term is ({fmt(A)})², the last is ({fmt(B)})², and the middle is 2·({fmt(A)})·({fmt(B)}) = {fmt(abs(b) * x)}. It fits!",
                           rf"{sp.latex(c)} = \left({sp.latex(A)}\right)^2 {sg} 2\left({sp.latex(A)}\right)\left({sp.latex(B)}\right) + \left({sp.latex(B)}\right)^2 = \left({sp.latex(A)} {sg} {sp.latex(B)}\right)^2"))
            return
        out += _factor_substeps(a, b, k, x, sp.expand(b ** 2 - 4 * a * k))
        return
    if deg == 3 and len(terms) == 2 and 0 in terms:
        a3, k3 = P.all_coeffs()[0], P.all_coeffs()[-1]
        if sp.Rational(a3).is_Integer and sp.integer_nthroot(abs(int(a3)), 3)[1] and sp.integer_nthroot(abs(int(k3)), 3)[1]:
            A = sp.Integer(sp.integer_nthroot(abs(int(a3)), 3)[0]) * x
            B = sp.Integer(sp.integer_nthroot(abs(int(k3)), 3)[0])
            if k3 < 0:
                out.append(sub("This is a difference of two cubes: a³ − b³ = (a − b)(a² + ab + b²).",
                               r"a^3 - b^3 = (a-b)(a^2+ab+b^2)"))
                res = (A - B) * (A ** 2 + A * B + B ** 2)
            else:
                out.append(sub("This is a sum of two cubes: a³ + b³ = (a + b)(a² − ab + b²).",
                               r"a^3 + b^3 = (a+b)(a^2-ab+b^2)"))
                res = (A + B) * (A ** 2 - A * B + B ** 2)
            out.append(sub(f"Here a = {fmt(A)} and b = {fmt(B)}.", rf"{sp.latex(c)} = {sp.latex(res, order='none')}"))
            return
    lead, const = P.all_coeffs()[0], P.all_coeffs()[-1]
    if const == 0:
        return
    cands = []
    for p in sp.divisors(abs(int(sp.numer(const)))):
        for q in sp.divisors(abs(int(sp.numer(lead)))):
            for s in (1, -1):
                cands.append(sp.Rational(s * p, q))
    tried = []
    for r in sorted(set(cands), key=lambda v: (abs(v), -v)):
        val = sp.simplify(c.subs(x, r))
        tried.append((r, val))
        if val == 0:
            out.append(sub("Try simple numbers for x (divisors of the last number). If one gives 0, then (x − that number) is a factor."))
            for rr, vv in tried[:6]:
                out.append(sub(f"Try x = {fmt(rr)}: the polynomial gives {fmt(vv)}"
                               + (" — it is 0, so we found a factor." if vv == 0 else "."), ""))
                if vv == 0:
                    break
            lin = x - r
            q, rem = sp.div(c, lin, x)
            out.append(sub(f"So ({fmt(lin)}) is a factor. Divide the polynomial by ({fmt(lin)}) to find what is left.",
                           rf"\frac{{{sp.latex(c)}}}{{{sp.latex(lin)}}} = {sp.latex(q)}"))
            out.append(sub("Now c = (factor) × (quotient):", rf"{sp.latex(c)} = \left({sp.latex(lin)}\right)\left({sp.latex(q)}\right)"))
            if sp.Poly(q, x).degree() >= 2 and sp.factor(q) != q:
                out.append(sub(f"The leftover part ({fmt(q)}) can be factored more."))
                _explain_core(sp.expand(q), x, out, depth + 1)
            return


def factor_subs(poly, x) -> list:
    out = []
    try:
        P = sp.Poly(sp.expand(poly), x)
        k = min(m[0] for m in P.monoms())
        cont = sp.gcd_list([sp.Rational(cf).p for cf in P.coeffs()])
        g = sp.Integer(cont) * x ** k
        c = sp.expand(poly)
        if g != 1 and len(P.monoms()) > 1:
            c = sp.expand(poly / g)
            out.append(sub(f"Look at every term: they all contain {fmt(g)}. Take it out in front of a bracket.",
                           rf"{sp.latex(poly)} = {sp.latex(g)}\left({sp.latex(c)}\right)"))
        elif len(P.monoms()) > 1:
            out.append(sub("Look for a number or power of x that every term shares. There is none, so go straight to factoring."))
        _explain_core(c, x, out)
        out.append(sub("Fully factored:", rf"{sp.latex(poly)} = {sp.latex(sp.factor(poly))}"))
    except SOFT_ERRORS + (ValueError, TypeError):
        return out
    return out


def zero_product_subs(factors, x) -> list:
    out = [sub("Think about it: if two numbers multiply to give 0, at least one of them must already be 0 "
               "(for example 5 × 0 = 0, but 5 × 3 ≠ 0).", r"A \cdot B = 0 \;\Rightarrow\; A = 0 \;\text{ or }\; B = 0")]
    for f in factors:
        out.append(sub(f"The factor ({fmt(f)}) could be the one that is 0, so write ({fmt(f)}) = 0.", rf"{sp.latex(f)} = 0"))
    return out


def solve_case_subs(e, x, roots, subs) -> list:
    if subs:
        return subs
    try:
        if e.lhs == x:
            r = fmt(roots[0]) if roots else fmt(e.rhs)
            return [sub(f"{x} is already alone on the left, so there is nothing to do: {x} = {r}.")]
        if e.rhs == 0 and e.lhs.is_Pow and e.lhs.base == x:
            return [sub(f"A power of {x} is 0 only when {x} itself is 0, so {x} = 0.")]
    except SOFT_ERRORS:
        pass
    return []


def linear_solve_subs(eq, x) -> list:
    try:
        from .linear import solve_linear
        s = solve_linear(eq, x, fmt(eq))
        return [sub(st.explain, rf"{st.before_latex} \;\Rightarrow\; {st.after_latex}")
                for st in s.steps if st.rule != "check"]
    except SOFT_ERRORS + (ValueError, TypeError):
        return []


def plug_in_subs(var, expr, u, uval, result) -> list:
    try:
        shown = sp.latex(expr, symbol_names={u: _paren_latex(uval)})
        return [sub(f"We already know {fmt(u)} = {fmt(uval)}. Replace {fmt(u)} by ({fmt(uval)}) in the formula for {fmt(var)}.",
                    rf"{sp.latex(var)} = {shown}"),
                sub(f"Do the arithmetic: {fmt(var)} = {fmt(result)}.", rf"{sp.latex(var)} = {sp.latex(result)}")]
    except SOFT_ERRORS:
        return []


def isolate_subs(eq, v, expr, idx) -> list:
    try:
        return [sub(f"Choose the variable with coefficient 1 or −1: {fmt(v)} in equation {idx}. Dividing by 1 creates no fractions, so it is the easiest one to get alone.",
                    fmt_latex(eq)),
                sub(f"Move every other term to the right side (do the opposite operation on both sides) so that only {fmt(v)} stays on the left.",
                    fmt_latex(sp.Eq(v, expr, evaluate=False))),
                sub(f"Now {fmt(v)} is written in terms of the other variable. Keep this formula; we use it in the next step.",
                    fmt_latex(sp.Eq(v, expr, evaluate=False)))]
    except SOFT_ERRORS:
        return []


def poly_solve_subs(eq, u) -> list:
    try:
        d = sp.Poly(sp.expand(eq.lhs - eq.rhs), u).degree()
        if d <= 2:
            from .advanced import _inner
            return _inner(eq, u)[1]
        poly = sp.expand(eq.lhs - eq.rhs)
        out = factor_subs(poly, u)
        roots = [r for r in sp.roots(sp.Poly(poly, u)).keys()]
        out.append(sub("Zero-product rule: set each factor to 0 and solve.",
                       r"A\cdot B = 0 \Rightarrow A = 0 \text{ or } B = 0"))
        out.append(sub("Solutions: " + ", ".join(f"{fmt(u)} = {fmt(r)}" for r in sorted(roots, key=lambda r: float(sp.N(r))))))
        return out
    except SOFT_ERRORS + (ValueError, TypeError):
        return []


def expand_subs(before, after) -> list:
    try:
        before = sp.sympify(before)
        out = []
        factors = list(before.args) if before.is_Mul else [before]
        if before.is_Pow and before.exp.is_Integer and before.exp == 2 and before.base.is_Add:
            out.append(sub("Squaring means multiplying the bracket by itself. Write it twice.",
                           rf"{_paren_latex(before.base)}^2 = {_paren_latex(before.base)}{_paren_latex(before.base)}"))
            factors = [before.base, before.base]
        adds = [f for f in factors if f.is_Add]
        if before.is_Add:
            inner = next((a for a in before.args if any(f.is_Add for f in (a.args if a.is_Mul else [a.base if a.is_Pow else a]))), None)
            if inner is not None:
                out.append(sub(f"Handle the brackets first: {fmt(inner)}. The other terms wait.", sp.latex(inner)))
                out += [o for o in expand_subs(inner, sp.expand(inner)) if "add up like terms" not in o["text"]]
                out.append(sub("Put the expanded part back with the other terms, then add up like terms.", fmt_latex(after)))
                return out
        if len(adds) == 2 and len(factors) == 2:
            A, B = adds
            ta, tb = A.as_ordered_terms(), B.as_ordered_terms()
            tex = lambda t: sp.latex(t) if not t.could_extract_minus_sign() else rf"\left({sp.latex(t)}\right)"
            parts = [(a, b) for a in ta for b in tb]
            out.append(sub("Multiply EVERY term of the first bracket by EVERY term of the second bracket (first·first, first·second, ...). "
                           f"That is {len(ta)} × {len(tb)} = {len(parts)} products.",
                           " + ".join(rf"{tex(a)}\cdot {tex(b)}" for a, b in parts)))
            vals = [sp.expand(a * b) for a, b in parts]
            out.append(sub("Work out each product (watch the signs: negative × negative = positive).",
                           " + ".join(sp.latex(v) if not v.could_extract_minus_sign() else rf"\left({sp.latex(v)}\right)" for v in vals)))
        elif len(adds) == 1 and len(factors) >= 2:
            A = adds[0]
            outside = sp.Mul(*[f for f in factors if f is not A])
            out.append(sub(f"Multiply {fmt(outside)} by each term inside the bracket (the distributive law).",
                           rf"{sp.latex(outside)}\cdot{_paren_latex(A)} = " + " + ".join(sp.latex(sp.Mul(outside, a, evaluate=False)) for a in A.args)))
        else:
            out.append(sub("Multiply out the brackets using the distributive law: a(b + c) = ab + ac.", r"a(b+c) = ab + ac"))
        out.append(sub("Then add up like terms (terms with exactly the same letters and powers).", fmt_latex(after)))
        return out
    except SOFT_ERRORS + (TypeError, ValueError):
        return []


def combine_like_subs(cur, final) -> list:
    try:
        cur = sp.sympify(cur)
        groups = {}
        for t in sp.Add.make_args(cur):
            coeff, rest = t.as_coeff_Mul()
            groups.setdefault(rest, []).append(t)
        out = []
        multi = [(k, v) for k, v in groups.items() if len(v) > 1]
        if multi:
            out.append(sub("Like terms have exactly the same letters and powers (for example 3x and 5x). Only like terms can be added.",))
            for k, v in multi:
                out.append(sub(f"Add the numbers in front of {fmt(k) if k != 1 else 'the plain numbers'}: "
                               + " + ".join(f"({fmt(t)})" if len(v) > 1 and t.could_extract_minus_sign() else fmt(t) for t in v)
                               + f" = {fmt(sp.Add(*v))}.",
                               " + ".join(sp.latex(t) for t in v) + " = " + sp.latex(sp.Add(*v))))
        elif (final.is_Mul or final.is_Pow) and cur.is_Add and len(cur.free_symbols) == 1:
            xs = next(iter(cur.free_symbols))
            out.append(sub("This sum can be written as a product (factored form), which is shorter."))
            out += factor_subs(cur, xs)
        else:
            out.append(sub("Look for ways to make it shorter: cancel common factors, or use x^a · x^b = x^(a+b)."))
        out.append(sub("Write the simplified result.", fmt_latex(final)))
        return out
    except SOFT_ERRORS + (TypeError, ValueError):
        return []


def exp_same_base_subs(rhs, b, n, pexp, x) -> list:
    try:
        return [sub(f"To compare the two sides, write {fmt(rhs)} as a power of {fmt(b)}. Ask: {fmt(b)} to which power gives {fmt(rhs)}?",
                    rf"{sp.latex(rhs)} = {sp.latex(b)}^{{{sp.latex(n)}}}"),
                sub(f"Now both sides are a power of {fmt(b)}.", rf"{sp.latex(b)}^{{{sp.latex(pexp)}}} = {sp.latex(b)}^{{{sp.latex(n)}}}"),
                sub(f"If two powers with the same base ({fmt(b)}) are equal, their exponents must be equal. So {fmt(pexp)} = {fmt(n)}.",
                    rf"{sp.latex(pexp)} = {sp.latex(n)}")]
    except SOFT_ERRORS:
        return []


def exp_take_log_subs(rhs, b, pexp, x) -> list:
    try:
        if b == sp.E:
            return [sub(f"{fmt(rhs)} is not a neat power of e, so we use the natural logarithm ln, which undoes e: ln(e^A) = A.",
                        rf"e^{{{sp.latex(pexp)}}} = {sp.latex(rhs)}"),
                    sub("Take ln of both sides. The ln and the e cancel, leaving just the exponent.",
                        rf"\ln\left(e^{{{sp.latex(pexp)}}}\right) = \ln {sp.latex(rhs)} \;\Rightarrow\; {sp.latex(pexp)} = \ln {sp.latex(rhs)}")]
        return [sub(f"{fmt(rhs)} is not a neat power of {fmt(b)}, so we use a logarithm: the logarithm asks 'which power?'.",
                    rf"{sp.latex(b)}^{{{sp.latex(pexp)}}} = {sp.latex(rhs)}"),
                sub("Take log of both sides, then use the power rule log(aᵇ) = b·log(a) to bring the exponent down in front.",
                    rf"{sp.latex(pexp)}\cdot\log {sp.latex(b)} = \log {sp.latex(rhs)}"),
                sub(f"Divide both sides by log({fmt(b)}) to isolate the exponent.",
                    rf"{sp.latex(pexp)} = \frac{{\log {sp.latex(rhs)}}}{{\log {sp.latex(b)}}}")]
    except SOFT_ERRORS:
        return []
