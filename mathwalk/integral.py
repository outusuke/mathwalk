"""Integrals: walk SymPy's manualintegrate rule tree and narrate each rule as a step.
Correctness: the final antiderivative is verified by differentiating it back."""
from __future__ import annotations

import re
import sympy as sp
from .errors import SOFT_ERRORS
from sympy.calculus.util import continuous_domain
from sympy.integrals.manualintegrate import integral_steps, manualintegrate

from .models import Solution, Step, fmt, fmt_latex, sub
from .parser import ParseError
from . import verify as V
from .verify import same_expr
from .integral_walks import parts_walk, usub_walk, power_walk, back_walk, limits_walk

INT_RE = re.compile(r"^\s*(?:integrate\b|integral\s+of\b|int\b|∫)\s*", re.I)
_LIMITS = re.compile(r"\s+from\s+(.+?)\s+to\s+(.+?)\s*$", re.I)
_DVAR = re.compile(r"\s+d([a-zA-Z])\s*$")
_BOUND = r"(\{[^{}]*\}|\([^()]*\)|[-+]?[\w.]+)"
_BOUNDS = re.compile(r"^_\s*" + _BOUND + r"\s*\^\s*" + _BOUND + r"\s*")
_BARE_TO = re.compile(r"(?<![A-Za-z])to(?![A-Za-z])")


def _disp(e):
    if isinstance(e, sp.Basic):
        return e.xreplace({s: sp.Symbol("u") for s in e.free_symbols if isinstance(s, sp.Dummy)})
    return e


def _I(f, v):
    return f"∫ {fmt(_disp(f))} d{fmt(_disp(v))}"


def _IL(f, v):
    return rf"\int {sp.latex(_disp(f))}\,d{sp.latex(_disp(v))}"


class _Walker:
    def __init__(self):
        self.steps: list[Step] = []
        self.leaf_ok = True

    def add(self, rule, why, before, after, bl, al, ok=False, substeps=None, walk=None):
        self.steps.append(Step(rule, why, before, after, bl, al, ok, substeps or [], walk=walk or []))

    def emit(self, r, f_in=None):
        # SymPy's URule.integrand can be the parent's, so callers pass the real one as f_in
        n = type(r).__name__
        f, v = (f_in if f_in is not None else r.integrand), r.variable
        b, bl = _I(f, v), _IL(f, v)
        if n == "AlternativeRule":
            return self.emit(r.alternatives[0])
        if n == "DontKnowRule":
            raise ValueError("no manual integration rule")
        if n == "AddRule":
            parts = [s.integrand for s in r.substeps]
            self.add("sum_rule", "The integral of a sum is the sum of the integrals: split it term by term.",
                     b, " + ".join(_I(p, v) for p in parts), bl, " + ".join(_IL(p, v) for p in parts),
                     ok=same_expr(f, sp.Add(*parts)))
            for s in r.substeps:
                self.emit(s)
        elif n == "ConstantTimesRule":
            self.add("constant_multiple", f"Pull the constant {fmt(_disp(r.constant))} out of the integral.",
                     b, f"{fmt(_disp(r.constant))} · {_I(r.other, v)}",
                     bl, rf"{sp.latex(_disp(r.constant))}\cdot {_IL(r.other, v)}",
                     ok=same_expr(f, r.constant * r.other))
            self.emit(r.substep, f_in=r.other)
        elif n == "ConstantRule":
            self._leaf("constant_rule", "The integral of a constant c is c·x.", r)
        elif n == "PowerRule":
            e = r.exp
            why = ("Power rule: ∫ xⁿ dx = xⁿ⁺¹ / (n+1), here n = " + fmt(e) + ".") if e != -1 else "∫ 1/x dx = ln|x|."
            self._leaf("power_rule", why, r, walk=(lambda F, bl, al: power_walk(v, e, F, bl, al)) if (f == v**e and e != -1) else None)
        elif n == "PartsRule":
            u, dv = r.u, r.dv
            du = sp.diff(u, v)
            vv = sp.integrate(dv, v)
            nxt = r.second_step.integrand
            after = f"{fmt(_disp(u * vv))} + {_I(nxt, v)}"
            afterl = rf"{sp.latex(_disp(u * vv))} + {_IL(nxt, v)}"
            self.add("integration_by_parts",
                     "Integration by parts: ∫ u dv = u·v − ∫ v du.",
                     b, after, bl, afterl,
                     ok=same_expr(f, u * dv) and same_expr(sp.diff(vv, v), dv) and same_expr(nxt, vv * du),
                     substeps=[sub(f"Choose u = {fmt(u)} and dv = {fmt(dv)} dx."),
                               sub(f"Differentiate u: du = {fmt(du)} dx."),
                               sub(f"Integrate dv: v = {fmt(vv)}."),
                               sub("Plug into u·v − ∫ v du (the minus sign is already inside the new integral).")],
                     walk=parts_walk(_disp(u), _disp(dv), _disp(du), _disp(vv), v, "Integration by parts: split the integrand into u and dv.", bl, afterl, None))
            self.emit(r.second_step)
        elif n == "URule":
            uf = r.u_func
            du = sp.diff(uf, v)
            self.add("u_substitution",
                     f"Substitute u = {fmt(uf)}, so du = {fmt(du)} dx.",
                     b, _I(r.substep.integrand, r.u_var), bl, _IL(r.substep.integrand, r.u_var),
                     ok=same_expr(f, r.substep.integrand.subs(r.u_var, uf) * du),
                     substeps=[sub("Replace every x-part by u and dx by du / (dx/du); only u should remain.")],
                     walk=usub_walk(_disp(uf), _disp(du), r.u_var, r.substep.integrand, v,
                                    f"Substitute u = {fmt(uf)}, so du = {fmt(du)} dx.", bl, _IL(r.substep.integrand, r.u_var)))
            self.emit(r.substep)
            Fu = sp.integrate(r.substep.integrand, r.u_var)
            res = Fu.subs(r.u_var, uf)
            self.add("back_substitute", f"Substitute back u = {fmt(uf)}.", fmt(_disp(Fu)), fmt(res),
                     sp.latex(_disp(Fu)), sp.latex(res), self._d(res, f, v),
                     walk=back_walk(_disp(Fu), r.u_var, _disp(uf), res))
        elif n == "RewriteRule":
            self.add("rewrite", "Rewrite the integrand into an easier form.", b, _I(r.rewritten, v), bl, _IL(r.rewritten, v),
                     ok=same_expr(f, r.rewritten))
            self.emit(r.substep, f_in=r.rewritten)
        elif hasattr(r, "substep") and r.substep is not None and type(r.substep).__name__ != "NoneType":
            self.add("method", f"Use the {n.replace('Rule', '')} method.", b, _I(r.substep.integrand, v), bl, _IL(r.substep.integrand, v),
                     ok=same_expr(f, r.substep.integrand))
            self.emit(r.substep)
        else:
            self._leaf("standard_integral", f"Standard integral ({n.replace('Rule', '')}).", r)

    def _d(self, F, f, v):
        try:
            ok = sp.simplify(sp.diff(F, v) - f) == 0
        except SOFT_ERRORS:
            ok = False
        self.leaf_ok &= ok
        return ok

    def _leaf(self, rule, why, r, walk=None):
        f, v = r.integrand, r.variable
        F = sp.integrate(f, v)
        bl, al = _IL(f, v), sp.latex(_disp(F))
        self.add(rule, why, _I(f, v), fmt(_disp(F)), bl, al, self._d(F, f, v),
                 walk=walk(_disp(F), bl, al) if walk else None)


def parse_integral(text: str):
    """-> (integrand_text, var or None, (lo, hi) or None)"""
    text = re.sub(r"\binf(inity)?\b", "oo", text.replace("∞", "oo"), flags=re.I)
    body = INT_RE.sub("", text, count=1)
    lim = None
    m = _BOUNDS.match(body)
    if m:
        lim, body = tuple(g[1:-1] if g[0] in "{(" and g[-1] in "})" else g for g in m.groups()), body[m.end():]
    m = _LIMITS.search(body)
    if m:
        if lim:
            raise ParseError("Give the limits once: either ∫_a^b or 'from a to b'.")
        lim, body = (m.group(1), m.group(2)), body[:m.start()]
    if _BARE_TO.search(body):
        raise ParseError("Write the limits as ∫_a^b or 'integrate ... from a to b'.")
    var = None
    m = _DVAR.search(body)
    if m:
        var, body = m.group(1), body[:m.start()]
    return body.strip(), var, lim


def _crosses_singularity(expr, x, lo, hi) -> bool:
    try:
        a, b = (lo, hi) if lo <= hi else (hi, lo)
        span = sp.Interval.open(a, b)
        return continuous_domain(expr, x, span) != span
    except (TypeError, NotImplementedError):
        return False


def _abs_logs(F, x, expr):
    """log(u) -> log(|u|) unless u is positive for every real x. Same derivative, valid on both sides of a pole."""
    if expr.has(sp.log):     # the integrand is only defined where its own logs are, so |.| would widen the domain
        return F
    xr = sp.Dummy("x", real=True)
    reps = {l: sp.log(sp.Abs(l.args[0])) for l in F.atoms(sp.log)
            if len(l.args) == 1 and l.args[0].has(x) and l.args[0].subs(x, xr).is_positive is not True}
    return F.xreplace(reps) if reps else F


def _at(F, x, p):
    return sp.limit(F, x, p) if p in (sp.oo, -sp.oo) else F.subs(x, p)


def _numeric_integral_agrees(expr, x, lo, hi, val) -> bool:
    try:
        want = complex(sp.N(val))
        got = complex(sp.Integral(expr, (x, lo, hi)).evalf(15))
        return abs(got - want) < 1e-6 * (1 + abs(want))
    except SOFT_ERRORS:
        return False


def _piecewise_antiderivative_agrees(F, expr, x) -> bool:
    """Sampled: F' matches the integrand on both sides of every break, and F is continuous across each break."""
    try:
        cuts = sorted({float(sp.N(r.rhs)) for _, c in F.args for r in c.atoms(sp.Rel) if r.rhs.is_number})
        pts = [sp.Rational(k, 4) for k in range(-40, 41) if k % 4] + [sp.Float(c + d) for c in cuts for d in (-0.37, 0.37)]
        dF = sp.diff(F, x)
        if any(abs(complex(sp.N(dF.subs(x, q) - expr.subs(x, q)))) > 1e-9 for q in pts):
            return False
        return all(abs(complex(sp.N(F.subs(x, c - 1e-9) - F.subs(x, c + 1e-9)))) < 1e-6 for c in cuts)
    except SOFT_ERRORS:
        return False


def _integral_by_cas(expr, x, limits, sol) -> Solution:
    """No rule tree for this integrand: let SymPy do it. A real x lets it handle things like Abs(x)."""
    from .engine import UnsupportedProblem
    sol.detailed = False
    why = "No detailed steps for this integral yet; solved by computer algebra."
    xr = sp.Dummy("x", real=True)
    er = expr.subs(x, xr)
    if limits:
        lo, hi = limits
        val = sp.integrate(er, (xr, lo, hi))
        if val.has(sp.Integral, sp.nan, sp.zoo):
            raise UnsupportedProblem("Could not find the value of this integral.")
        sol.steps = [Step("solve_with_cas", why, _I(expr, x), fmt(val), _IL(expr, x), sp.latex(val), False,
                          check=V.sampled(_numeric_integral_agrees(expr, x, lo, hi, val)))]
        sol.answer, sol.answer_latex = fmt(val), sp.latex(val)
        return sol
    F = sp.integrate(expr, x)
    back = not F.has(sp.Integral) and sp.simplify(sp.diff(F, x) - expr) == 0
    if F.has(sp.Integral):
        Fr = sp.integrate(er, xr)
        if Fr.has(sp.Integral):
            raise UnsupportedProblem("Could not find an antiderivative for this.")
        F, back = Fr.subs(xr, x), sp.simplify(sp.diff(Fr, xr) - er) == 0
    Fs = _abs_logs(F, x, expr)
    sampled = isinstance(Fs, sp.Piecewise) and _piecewise_antiderivative_agrees(Fs, expr, x)
    sol.steps = [Step("solve_with_cas", why, _I(expr, x), fmt(Fs), _IL(expr, x), sp.latex(Fs), back,
                      check=V.sampled(sampled))]
    sol.answer, sol.answer_latex = fmt(Fs) + " + C", sp.latex(Fs) + " + C"
    sol.verified = back
    return sol


def solve_integral(expr, x, problem, limits=None) -> Solution:
    if limits and _crosses_singularity(expr, x, *limits):
        from .engine import UnsupportedProblem
        raise UnsupportedProblem("The function is not continuous on that interval, so this is an improper integral "
                                 "(it may diverge). This solver does not handle those.")
    sol = Solution(problem=problem, type="definite_integral" if limits else "indefinite_integral")
    w = _Walker()
    try:
        w.emit(integral_steps(expr, x))
        F = manualintegrate(expr, x)
        if F.has(sp.Integral):
            raise ValueError("incomplete")
    except SOFT_ERRORS:
        return _integral_by_cas(expr, x, limits, sol)
    sol.steps = w.steps
    ok = sp.simplify(sp.diff(F, x) - expr) == 0
    Fs = _abs_logs(F, x, expr)
    for s in sol.steps:
        if not ok:
            s.fail()
    if len(sol.steps) > 1:
        sol.steps.append(Step("combine", "Put the pieces together (and simplify).", _I(expr, x), fmt(Fs),
                              _IL(expr, x), sp.latex(Fs), ok))
    sol.steps.append(Step("check_by_derivative", "Check: differentiate the result; you must get the original integrand back.",
                          f"d/d{fmt(x)}[{fmt(Fs)}]", fmt(sp.diff(F, x)) + ("   ✓" if ok else ""),
                          rf"\frac{{d}}{{d{sp.latex(x)}}}\left[{sp.latex(Fs)}\right]", sp.latex(sp.diff(F, x)), ok))
    if limits:
        lo, hi = limits
        Fhi, Flo = _at(Fs, x, hi), _at(Fs, x, lo)
        val = sp.simplify(Fhi - Flo)
        if val.has(sp.nan, sp.zoo):
            from .engine import UnsupportedProblem
            raise UnsupportedProblem("Could not evaluate this improper integral.")
        truth = sp.integrate(expr, (x, lo, hi))
        agree = val == truth or not truth.has(sp.nan) and sp.simplify(val - truth) == 0
        inf = " At ±∞, take the limit of F." if sp.oo in (hi, lo) or -sp.oo in (hi, lo) else ""
        sol.steps.append(Step("evaluate_limits", f"Definite integral: evaluate at the limits, F({fmt(hi)}) − F({fmt(lo)}). (+C cancels.){inf}",
                              f"[{fmt(Fs)}] from {fmt(lo)} to {fmt(hi)}", f"{fmt(Fhi)} − ({fmt(Flo)}) = {fmt(val)}",
                              rf"\left[{sp.latex(Fs)}\right]_{{{sp.latex(lo)}}}^{{{sp.latex(hi)}}}", sp.latex(val),
                              ok and agree,
                              walk=limits_walk(Fs, x, lo, hi, val, Fhi, Flo), title="Evaluate at the limits"))
        sol.answer, sol.answer_latex = fmt(val), sp.latex(val)
        if val.is_number and not val.is_Rational:
            sol.alt_forms = [f"≈ {sp.N(val, 8)}"]
    else:
        sol.answer, sol.answer_latex = fmt(Fs) + " + C", sp.latex(Fs) + " + C"
    sol.verified = all(s.verified for s in sol.steps)
    return sol
