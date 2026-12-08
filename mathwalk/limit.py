"""Limits: direct substitution, factor-and-cancel, leading-term (at infinity), L'Hôpital (also offered as an alternative).
Every answer is compared with sympy.limit (both sides for two-sided limits)."""
from __future__ import annotations

import re
import sympy as sp
from .errors import SOFT_ERRORS
from . import verify as V

from .models import Solution, Step, fmt, fmt_latex, sub, Ratio
from . import limit_walks as W

LIM_RE = re.compile(r"^\s*(?:limit\s+of\b|limit\b|lim\b)\s*_?", re.I)
_AS = re.compile(r"^(.*?)\s+as\s+([a-zA-Z])\s*(?:->|→|=>)\s*(\S+)\s*$", re.I)
_HEAD = re.compile(r"^[\s({]*([a-zA-Z])\s*(?:->|→|=>)\s*([^\s})]+)[\s})]*(.*)$")



def _direct_subs(cur, x, a, v):
    try:
        shown = sp.latex(cur, symbol_names={x: r"\left(" + sp.latex(a) + r"\right)"})
        return [sub(f"Replace every {fmt(x)} in the expression with {fmt(a)}.", shown),
                sub(f"Now do the arithmetic. The result is {fmt(v)}.", rf"{shown} = {sp.latex(v)}")]
    except SOFT_ERRORS:
        return []


def parse_limit(text: str):
    """-> (body, var, target_text, direction) with direction in {'+','-','+-'}."""
    t = LIM_RE.sub("", text.strip(), count=1).replace("→", "->").replace("∞", "oo")
    t = re.sub(r"\binf(inity)?\b", "oo", t, flags=re.I)
    m = _AS.match(t)
    if m:
        body, var, tgt = m.group(1), m.group(2), m.group(3)
    else:
        m = _HEAD.match(t)
        if not m:
            raise ValueError("Write limits like: lim x->0 sin(x)/x")
        var, tgt, body = m.group(1), m.group(2), m.group(3)
    d = "+-"
    mm = re.match(r"^(.*?)\^?\{?([+-])\}?$", tgt)
    if mm and mm.group(1) and mm.group(1) not in ("", "-", "+"):
        tgt, d = mm.group(1), mm.group(2)
    if not body.strip():
        raise ValueError("Missing expression after the limit.")
    return body.strip(), var, tgt, d


def _tt(a, d):
    return fmt(a) + ({"+": "⁺", "-": "⁻"}.get(d, "") if a not in (sp.oo, -sp.oo) else "")


def _disp(f):
    """Show a quotient as top/bottom (x*exp(-x) -> x/exp(x))."""
    if isinstance(f, Ratio):
        return f
    n, dn = sp.fraction(sp.together(f))
    return Ratio(n, dn) if dn != 1 and sp.simplify(n / dn - f) == 0 else f


def _L(f, x, a, d):
    f = _disp(f)
    body = fmt(f)
    if not isinstance(f, Ratio) and (f.is_Add):
        body = f"({body})"
    return f"lim[{fmt(x)}→{_tt(a, d)}] {body}"


def _LL(f, x, a, d):
    sup = {"+": "^+", "-": "^-"}.get(d, "") if a not in (sp.oo, -sp.oo) else ""
    return rf"\lim_{{{sp.latex(x)}\to {sp.latex(a)}{sup}}} {fmt_latex(_disp(f))}"


def _agree(r, l) -> bool:
    # oo - oo is nan, so equal infinities need a direct comparison
    return bool(r == l or (r.is_finite and l.is_finite and sp.simplify(r - l) == 0))


def _lim(f, x, a, *side):
    v = sp.limit(f, x, a, *side)
    return None if v.has(sp.AccumBounds) else v     # it only oscillates between bounds, e.g. sin(x) as x -> oo


def true_limit(f, x, a, d):
    """(value or None if DNE)."""
    if d in ("+", "-"):
        return _lim(f, x, a, d)
    if a in (sp.oo, -sp.oo):
        return _lim(f, x, a)
    r, l = _lim(f, x, a, "+"), _lim(f, x, a, "-")
    return r if r is not None and l is not None and _agree(r, l) else None


def _same_val(p, q) -> bool:
    return (p is None and q is None) or (p is not None and q is not None and _agree(p, q))


def _val(v):
    return "does not exist" if v is None else fmt(v)


def _sub_at(f, x, a):
    try:
        v = f.subs(x, a)
        v = sp.simplify(v)
    except SOFT_ERRORS:
        return None
    if v.has(sp.nan) or v.has(sp.zoo):
        return None
    return v


class _Unsound(Exception):
    """The worked steps reached a value that SymPy's own limit does not agree with."""


def solve_limit(f, x, a, d, problem) -> Solution:
    try:
        sol = _solve_limit_steps(f, x, a, d, problem)
    except _Unsound:
        return _solve_limit_steps(f, x, a, d, problem, cas_only=True)
    _add_lhopital_method(sol, f, x, a, d, problem)
    return sol


_FIRST_METHOD = {"factor_and_cancel": ("factor", "By factoring and cancelling"),
                 "divide_by_highest_power": ("highest_power", "By dividing by the highest power")}


def _add_lhopital_method(sol, f, x, a, d, problem):
    rules = [st.rule for st in sol.steps]
    first = next((m for r, m in _FIRST_METHOD.items() if r in rules), None)
    if first is None or not sol.detailed:
        return
    try:
        alt = _solve_limit_steps(f, x, a, d, problem, method="lhopital")
    except _Unsound:
        return
    if not (alt.detailed and alt.verified and "lhopital" in [st.rule for st in alt.steps]):
        return
    for (key, title), other in ((first, sol), (("lhopital", "Using L'Hôpital's rule"), alt)):
        other.finalize()
        sol.methods.append({"key": key, "title": title, "default": other is sol, "steps": other.steps,
                            "answer": other.answer, "answer_latex": other.answer_latex, "check": other.check})


def _solve_limit_steps(f, x, a, d, problem, cas_only=False, method=None) -> Solution:
    sol = Solution(problem=problem, type="limit")
    truth = true_limit(f, x, a, d)
    steps = sol.steps

    def push(rule, why, before_f, after_txt, after_ltx, ok=False, subs=None, bf_txt=None, bf_ltx=None, walk=None,
             check="none"):
        bl = bf_ltx or _LL(before_f, x, a, d)
        steps.append(Step(rule, why, bf_txt or _L(before_f, x, a, d), after_txt,
                          bl, after_ltx, ok, subs or [], walk=walk(bl, after_ltx) if walk else [], check=check))

    def finish(val):
        sol.answer = _val(val)
        sol.answer_latex = "\\text{does not exist}" if val is None else fmt_latex(val)
        same = (truth is None and val is None) or (truth is not None and val is not None and sp.simplify(val - truth) == 0) \
            or (truth == val)
        if not same:
            raise _Unsound
        sol.verified = bool(same) and all(s.verified for s in steps)
        try:
            sol.alt_walks = [{"title": "Table of values", "frames": W.table_frames(f, x, a, d, val)}]
        except SOFT_ERRORS:
            pass
        return sol

    at_inf = a in (sp.oo, -sp.oo)
    cur = f

    def cas_fallback():
        sol.detailed = False
        push("solve_with_cas", "No detailed steps are available for this kind of limit yet, so the answer comes from computer algebra. Use a table of values (below) to see why it is true.",
             cur, _val(truth), "\\text{does not exist}" if truth is None else fmt_latex(truth),
             check=V.sampled(V.limit_agrees(cur, x, a, d, truth)))
        return finish(truth)

    if cas_only:
        return cas_fallback()
    # 1) direct substitution --------------------------------------------------
    v = _sub_at(cur, x, a) if not at_inf else None
    if v is not None and v.is_finite and truth is not None and sp.simplify(v - truth) == 0:
        push("direct_substitution", f"The function is continuous at {fmt(a)}, so just substitute x = {fmt(a)}.",
             cur, fmt(v), fmt_latex(v), sp.simplify(v - truth) == 0 if truth is not None else False,
             subs=[sub("A function with no breaks (no division by 0, no square root of a negative...) at this point has a limit "
                       "equal to its value there, so plugging in is allowed.")] + _direct_subs(cur, x, a, v),
             walk=lambda bl, al: W.direct_walk(cur, x, a, v, bl, al, f"The function is continuous at {fmt(a)}, so just substitute x = {fmt(a)}."))
        return finish(v)

    num, den = sp.fraction(sp.together(cur))
    # 2) at infinity, rational function --------------------------------------
    if at_inf and den.has(x) and method != "lhopital":
        try:
            pn, pd = sp.Poly(num, x), sp.Poly(den, x)
        except sp.PolynomialError:
            pn = pd = None
        if pn is not None:
            n = max(pn.degree(), pd.degree())
            xn = x ** n
            top = sp.expand(sp.expand(num) / xn)
            bot = sp.expand(sp.expand(den) / xn)
            push("divide_by_highest_power",
                 f"Divide the top and bottom by the highest power of x, which is x^{n}.",
                 cur, fmt(Ratio(top, bot)),
                 fmt_latex(Ratio(top, bot)),
                 bool(sp.simplify(top / bot - cur) == 0),
                 subs=[sub("Each term c/x^k with k > 0 goes to 0 as x → ∞.")],
                 walk=lambda bl, al: W.divide_walk(num, den, x, n, top, bot, bl, al,
                                                   f"Divide the top and bottom by the highest power of x, which is x^{n}."))
            res = sp.limit(top / bot, x, a)
            push("limit_of_reciprocal_powers", "Every term with x in the denominator tends to 0, so only the constants remain.",
                 top / bot, fmt(res), fmt_latex(res), sp.simplify(res - truth) == 0 if truth is not None and res.is_finite else res == truth,
                 bf_txt=_L(Ratio(top, bot), x, a, d),
                 bf_ltx=_LL(top / bot, x, a, d),
                 walk=lambda bl, al: W.reciprocal_walk(top, bot, x, res, bl, al))
            return finish(res)

    # 3) 0/0 at a finite point: factor and cancel ----------------------------
    if den.has(x) and not at_inf and method != "lhopital":
        n0, d0 = _sub_at(num, x, a), _sub_at(den, x, a)
        if n0 == 0 and d0 == 0:
            try:
                sp.Poly(num, x); sp.Poly(den, x); is_poly = True
            except sp.PolynomialError:
                is_poly = False
            if is_poly:
                push("indeterminate_form", "Substituting gives 0/0, which is undefined. Factor and cancel first.",
                     cur, "0/0", r"\tfrac{0}{0}", sp.limit(num, x, a) == 0 and sp.limit(den, x, a) == 0,
                     subs=[sub(f"Top at x = {fmt(a)}: 0. Bottom at x = {fmt(a)}: 0. So (x − {fmt(a)}) is a factor of both.")],
                     walk=lambda bl, al: W.zero_zero_walk(num, den, x, a, bl, "Substituting gives 0/0, which is undefined. Factor and cancel first."))
                fr = Ratio(sp.factor(num), sp.factor(den))
                red = sp.cancel(cur)
                push("factor_and_cancel", "Factor the top and bottom and cancel the common factor.",
                     cur, fmt(red), fmt_latex(red), bool(sp.simplify(red - cur) == 0),
                     subs=[sub(f"Factored: {fmt(fr)}")],
                     walk=lambda bl, al: W.cancel_walk(num, den, x, a, red, bl, "Factor the top and bottom and cancel the common factor."))
                cur = red
                v = _sub_at(cur, x, a)
                if v is not None and v.is_finite:
                    push("direct_substitution", f"Now substitute x = {fmt(a)}.", cur, fmt(v), fmt_latex(v),
                         sp.simplify(v - truth) == 0 if truth is not None else False,
                         subs=[sub("The common factor is gone, so the bottom is no longer 0 at this point. Substituting is allowed now.")]
                              + _direct_subs(cur, x, a, v),
                         walk=lambda bl, al: W.direct_walk(cur, x, a, v, bl, al, f"Now substitute x = {fmt(a)}."))
                    return finish(v)
                num, den = sp.fraction(sp.together(cur))

    # 4) L'Hôpital for 0/0 or oo/oo --------------------------------------------
    def lim_of(e):
        try:
            return sp.limit(e, x, a, d if d != "+-" else "+") if not at_inf else sp.limit(e, x, a)
        except SOFT_ERRORS:
            return None

    if den.has(x):
        ln, ld = lim_of(num), lim_of(den)
        zero_zero = ln == 0 and ld == 0
        inf_inf = ln in (sp.oo, -sp.oo) and ld in (sp.oo, -sp.oo)
        if zero_zero or inf_inf:
            form = "0/0" if zero_zero else "∞/∞"
            push("indeterminate_form", f"Both the top and the bottom tend to {'0' if zero_zero else '∞'}, giving {form}. "
                 "L'Hôpital's rule applies.", cur, form, form.replace("∞", r"\infty").replace("0/0", r"\tfrac{0}{0}"), bool(zero_zero or inf_inf),
                 subs=[sub("L'Hôpital's rule: if f/g gives 0/0 or ∞/∞, then lim f/g = lim f′/g′ (when that limit exists).",
                           r"\lim \frac{f}{g}=\lim \frac{f'}{g'}")])
            for _ in range(4):
                n2, d2 = sp.diff(num, x), sp.diff(den, x)
                new = sp.simplify(n2 / d2)
                ok = truth is not None and lim_of(new) == truth or (truth is None and lim_of(new) is None)
                push("lhopital", "Differentiate the top and the bottom separately.",
                     cur, fmt(Ratio(n2, d2)),
                     fmt_latex(Ratio(n2, d2)), bool(ok),
                     subs=[sub("Differentiate the top and the bottom separately. Do NOT use the quotient rule: this is not the derivative of the whole fraction.",
                               r"\\lim \\frac{f}{g} \\to \\lim \\frac{f'}{g'}"),
                           sub(f"Top: d/d{fmt(x)}[{fmt(num)}] = {fmt(n2)}", rf"\\frac{{d}}{{d{sp.latex(x)}}}\\left[{sp.latex(num)}\\right] = {sp.latex(n2)}"),
                           sub(f"Bottom: d/d{fmt(x)}[{fmt(den)}] = {fmt(d2)}", rf"\\frac{{d}}{{d{sp.latex(x)}}}\\left[{sp.latex(den)}\\right] = {sp.latex(d2)}"),
                           sub("Write the new fraction (top′ over bottom′) and try substituting again.")],
                     walk=lambda bl, al: W.lhopital_walk(num, den, n2, d2, x, bl, al, "Apply L'Hôpital's rule."))
                cur, num, den = new, *sp.fraction(sp.together(new))
                v = _sub_at(cur, x, a) if not at_inf else None
                if at_inf:
                    v = lim_of(cur) if not den.has(x) else None
                    if v is None:
                        try:
                            pn, pd = sp.Poly(num, x), sp.Poly(den, x)
                            v = lim_of(cur) if pn.degree() <= pd.degree() else None
                        except sp.PolynomialError:
                            v = None
                if v is not None and (v.is_finite or at_inf):
                    why = f"Substitute x = {fmt(a)}." if not at_inf else "Now the limit can be read off directly."
                    push("direct_substitution", why, cur, fmt(v), fmt_latex(v),
                         bool(truth is not None and sp.simplify(v - truth) == 0) if v.is_finite else v == truth,
                         subs=(_direct_subs(cur, x, a, v) if not at_inf else
                               [sub("As x grows without bound, every term with x in the denominator shrinks to 0, so we can read the limit off.")]),
                         walk=(lambda bl, al: W.direct_walk(cur, x, a, v, bl, al, why)) if not at_inf else None)
                    return finish(v)
                ln, ld = lim_of(num), lim_of(den)
                if not (ln == 0 and ld == 0) and not (ln in (sp.oo, -sp.oo) and ld in (sp.oo, -sp.oo)):
                    break
            fin = truth
            push("evaluate", "Evaluate the limit.", cur, _val(fin), "\\text{does not exist}" if fin is None else fmt_latex(fin),
                 _same_val(true_limit(cur, x, a, d), fin))
            return finish(fin)

    # 5) vertical-asymptote style: nonzero / 0 ------------------------------------
    if den.has(x) and not at_inf:
        n0, d0 = _sub_at(num, x, a), _sub_at(den, x, a)
        if n0 not in (None, 0) and d0 == 0:
            r, l = sp.limit(cur, x, a, "+"), sp.limit(cur, x, a, "-")
            push("denominator_to_zero", "The bottom tends to 0 but the top does not, so the function blows up. "
                 "Check which side it goes to.", cur, f"from the right: {fmt(r)};  from the left: {fmt(l)}",
                 rf"\text{{right: }}{fmt_latex(r)},\ \text{{left: }}{fmt_latex(l)}",
                 r in (sp.oo, -sp.oo) and l in (sp.oo, -sp.oo),
                 subs=[sub("The top is a nonzero number; the bottom is a tiny positive or negative number depending on the side.")],
                 walk=lambda bl, al: W.blowup_walk(num, den, x, a, r, l, d, bl, "The bottom tends to 0 but the top does not, so the function blows up. Check which side it goes to."))
            val = truth
            if d == "+-":
                sub_t = _agree(r, l)
                push("compare_sides", "A two-sided limit exists only if both sides agree.",
                     cur, "the sides agree" if sub_t else "the sides disagree, so the limit does not exist",
                     r"\text{the sides agree}" if sub_t else r"\text{the sides disagree, so the limit does not exist}",
                     sub_t == (r == l or (r.is_finite and l.is_finite and bool(sp.simplify(r - l) == 0))),
                     bf_txt=f"{fmt(r)} vs {fmt(l)}", bf_ltx=f"{fmt_latex(r)}\\ \\text{{vs}}\\ {fmt_latex(l)}",
                     subs=[sub("A two-sided limit asks what value the function approaches as x comes close to the point from BOTH sides."),
                           sub(f"From the right (x slightly bigger than {fmt(a)}) the function goes to {fmt(r).replace("oo", "∞")}.", rf"\lim_{{x\to {sp.latex(a)}^+}} = {fmt_latex(r)}"),
                           sub(f"From the left (x slightly smaller than {fmt(a)}) the function goes to {fmt(l).replace("oo", "∞")}.", rf"\lim_{{x\to {sp.latex(a)}^-}} = {fmt_latex(l)}"),
                           sub("If the two sides go to the same value, that is the limit. If they go to different values, "
                               "the two-sided limit does not exist.")])
            return finish(val)

    # 6) fallback ---------------------------------------------------------------
    return cas_fallback()
