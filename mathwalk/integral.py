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


_FORMULAS = {
    "ConstantRule": ("The integral of a constant c is c·x, because the derivative of c·x is c.", r"\int c\,dx = c\,x + C"),
    "ExpRule": ("The exponential function is its own derivative, so e^x integrates to e^x "
                "(for another base a: ∫ aˣ dx = aˣ / ln a).", r"\int e^{x}\,dx = e^{x} + C"),
    "SinRule": ("The derivative of cos x is −sin x, so the antiderivative of sin x is −cos x.", r"\int \sin x\,dx = -\cos x + C"),
    "CosRule": ("The derivative of sin x is cos x, so the antiderivative of cos x is sin x.", r"\int \cos x\,dx = \sin x + C"),
    "Sec2Rule": ("The derivative of tan x is sec² x.", r"\int \sec^2 x\,dx = \tan x + C"),
    "Csc2Rule": ("The derivative of cot x is −csc² x.", r"\int \csc^2 x\,dx = -\cot x + C"),
    "SecTanRule": ("The derivative of sec x is sec x·tan x.", r"\int \sec x\tan x\,dx = \sec x + C"),
    "CscCotRule": ("The derivative of csc x is −csc x·cot x.", r"\int \csc x\cot x\,dx = -\csc x + C"),
    "ReciprocalRule": ("The derivative of ln|x| is 1/x.", r"\int \frac{1}{x}\,dx = \ln|x| + C"),
    "ArctanRule": ("The derivative of arctan x is 1/(1 + x²).", r"\int \frac{1}{1+x^2}\,dx = \arctan x + C"),
    "ArcsinRule": ("The derivative of arcsin x is 1/√(1 − x²).", r"\int \frac{1}{\sqrt{1-x^2}}\,dx = \arcsin x + C"),
    "SinhRule": ("The derivative of cosh x is sinh x.", r"\int \sinh x\,dx = \cosh x + C"),
    "CoshRule": ("The derivative of sinh x is cosh x.", r"\int \cosh x\,dx = \sinh x + C"),
}


_NAMES = {"ExpRule": "∫ eˣ dx = eˣ", "SinRule": "∫ sin x dx = −cos x", "CosRule": "∫ cos x dx = sin x",
          "Sec2Rule": "∫ sec² x dx = tan x", "Csc2Rule": "∫ csc² x dx = −cot x", "SecTanRule": "∫ sec x tan x dx = sec x",
          "CscCotRule": "∫ csc x cot x dx = −csc x", "ReciprocalRule": "∫ 1/x dx = ln|x|",
          "ArctanRule": "∫ 1/(1+x²) dx = arctan x", "ArcsinRule": "∫ 1/√(1−x²) dx = arcsin x",
          "SinhRule": "∫ sinh x dx = cosh x", "CoshRule": "∫ cosh x dx = sinh x"}


def _leaf_subs(rname, f, v, F):
    out = []
    try:
        text, tex = _FORMULAS.get(rname, ("This is one of the basic integrals from the table of standard integrals.", ""))
        out.append(sub("Ask the question backwards: which function has " + fmt(_disp(f)) + " as its derivative? " + text, tex))
        out.append(sub(f"For our integrand, the answer is {fmt(_disp(F))} (the + C is added once, at the very end).",
                       rf"{_IL(f, v)} = {sp.latex(_disp(F))}"))
        d = sp.diff(F, v)
        out.append(sub(f"Quick proof: differentiate {fmt(_disp(F))} and you get {fmt(_disp(d))}, the integrand we started with.",
                       rf"\frac{{d}}{{d{sp.latex(_disp(v))}}}\left[{sp.latex(_disp(F))}\right] = {sp.latex(_disp(d))}"))
    except SOFT_ERRORS:
        return []
    return out


def _rewrite_hint(f, g, v):
    try:
        if f.has(sp.sin) and f.is_Pow and f.exp == 2:
            return "Use the half-angle identity sin²x = (1 − cos 2x) / 2, because sin² cannot be integrated directly."
        if f.has(sp.cos) and f.is_Pow and f.exp == 2:
            return "Use the half-angle identity cos²x = (1 + cos 2x) / 2, because cos² cannot be integrated directly."
        if f.has(sp.tan) and f.is_Pow and f.exp == 2:
            return "Use tan²x = sec²x − 1, because sec² has a known integral."
        if sp.simplify(sp.expand(f) - g) == 0 and sp.expand(f) != f:
            return "Multiply out the brackets so the integrand becomes a sum of simple terms."
        if sp.simplify(sp.apart(f, v) - g) == 0 and sp.apart(f, v) != f:
            return "Split the fraction into simpler fractions (partial fractions) that we can integrate one by one."
        if sp.simplify(sp.cancel(f) - g) == 0:
            return "Cancel common factors from the fraction."
    except SOFT_ERRORS:
        pass
    return "Rewrite it without changing its value, so that it matches an integral we know how to do."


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
                     ok=same_expr(f, sp.Add(*parts)),
                     substeps=[sub("Integrating is linear: ∫ (A + B) dx = ∫ A dx + ∫ B dx. Each term is integrated on its own.",
                                   r"\int (A+B)\,dx = \int A\,dx + \int B\,dx")]
                              + [sub(f"Term {i}: {fmt(_disp(p))}", _IL(p, v)) for i, p in enumerate(parts, 1)]
                              + [sub(f"We now solve these {len(parts)} small integrals one at a time.")])
            for s in r.substeps:
                self.emit(s)
        elif n == "ConstantTimesRule":
            self.add("constant_multiple", f"Pull the constant {fmt(_disp(r.constant))} out of the integral.",
                     b, f"{fmt(_disp(r.constant))} · {_I(r.other, v)}",
                     bl, rf"{sp.latex(_disp(r.constant))}\cdot {_IL(r.other, v)}",
                     ok=same_expr(f, r.constant * r.other),
                     substeps=[sub("A constant factor does not affect integration: it can wait outside and multiply the answer at the end. "
                                   "(The derivative of k·F is k·F′, so k·∫f works.)", r"\int k\,f(x)\,dx = k\int f(x)\,dx"),
                               sub(f"Here k = {fmt(_disp(r.constant))} and f = {fmt(_disp(r.other))}.",
                                   rf"{_IL(f, v)} = {sp.latex(_disp(r.constant))}\cdot {_IL(r.other, v)}")])
            self.emit(r.substep, f_in=r.other)
        elif n == "ConstantRule":
            self._leaf("constant_rule", "The integral of a constant c is c·x.", r)
        elif n == "PowerRule":
            e = r.exp
            why = ("Power rule: ∫ xⁿ dx = xⁿ⁺¹ / (n+1), here n = " + fmt(e) + ".") if e != -1 else "∫ 1/x dx = ln|x|."
            self._leaf("power_rule", why, r, walk=(lambda F, bl, al: power_walk(_disp(v), e, F, bl, al)) if (f == v**e and e != -1) else None)
        elif n == "PartsRule":
            u, dv = r.u, r.dv
            du = sp.diff(u, v)
            vv = sp.integrate(dv, v)
            nxt = r.second_step.integrand
            after = f"{fmt(_disp(u * vv))} − {_I(nxt, v)}"
            afterl = rf"{sp.latex(_disp(u * vv))} - {_IL(nxt, v)}"
            self.add("integration_by_parts",
                     "Integration by parts: ∫ u dv = u·v − ∫ v du.",
                     b, after, bl, afterl,
                     ok=same_expr(f, u * dv) and same_expr(sp.diff(vv, v), dv) and same_expr(nxt, vv * du),
                     substeps=[sub(f"Choose u = {fmt(u)} and dv = {fmt(dv)} dx."),
                               sub(f"Differentiate u: du = {fmt(du)} dx."),
                               sub(f"Integrate dv: v = {fmt(vv)}."),
                               sub("Plug into u·v − ∫ v du.")],
                     walk=parts_walk(_disp(u), _disp(dv), _disp(du), _disp(vv), _disp(v), "Integration by parts: split the integrand into u and dv.", bl, afterl, None))
            self.emit(r.second_step)
        elif n == "URule":
            uf = r.u_func
            du = sp.diff(uf, v)
            self.add("u_substitution",
                     f"Substitute u = {fmt(_disp(uf))}, so du = {fmt(_disp(du))} dx.",
                     b, _I(r.substep.integrand, r.u_var), bl, _IL(r.substep.integrand, r.u_var),
                     ok=same_expr(f, r.substep.integrand.subs(r.u_var, uf) * du),
                     substeps=[sub("Replace every x-part by u and dx by du / (dx/du); only u should remain.")],
                     walk=usub_walk(_disp(uf), _disp(du), r.u_var, r.substep.integrand, _disp(v),
                                    f"Substitute u = {fmt(_disp(uf))}, so du = {fmt(_disp(du))} dx.", bl, _IL(r.substep.integrand, r.u_var)))
            self.emit(r.substep)
            Fu = sp.integrate(r.substep.integrand, r.u_var)
            res = Fu.subs(r.u_var, uf)
            self.add("back_substitute", f"Substitute back u = {fmt(_disp(uf))}.", fmt(_disp(Fu)), fmt(_disp(res)),
                     sp.latex(_disp(Fu)), sp.latex(_disp(res)), self._d(res, f, v),
                     walk=back_walk(_disp(Fu), r.u_var, _disp(uf), _disp(res)),
                     substeps=[sub(f"We introduced u as a helper. The original problem is in {fmt(_disp(v))}, so the answer must be too."),
                               sub(f"Replace every u by {fmt(_disp(uf))}.", rf"u = {sp.latex(_disp(uf))} \;\Rightarrow\; {sp.latex(_disp(res))}")])
        elif n == "RewriteRule":
            self.add("rewrite", "Rewrite the integrand into an easier form.", b, _I(r.rewritten, v), bl, _IL(r.rewritten, v),
                     ok=same_expr(f, r.rewritten),
                     substeps=[sub(_rewrite_hint(f, r.rewritten, v)),
                               sub("Both forms have exactly the same value; only the look changed.",
                                   rf"{sp.latex(_disp(f))} = {sp.latex(_disp(r.rewritten))}")])
            self.emit(r.substep, f_in=r.rewritten)
        elif hasattr(r, "substep") and r.substep is not None and type(r.substep).__name__ != "NoneType":
            self.add("method", f"Use the {n.replace('Rule', '')} method.", b, _I(r.substep.integrand, v), bl, _IL(r.substep.integrand, v),
                     ok=same_expr(f, r.substep.integrand))
            self.emit(r.substep)
        else:
            self._leaf("standard_integral", f"Standard integral from the table: {_NAMES.get(n, n.replace('Rule', ''))}.", r)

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
                 walk=walk(_disp(F), bl, al) if walk else None,
                 substeps=None if walk else _leaf_subs(type(r).__name__, f, v, F))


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
    try:
        rule = integral_steps(expr, x)
    except SOFT_ERRORS:
        rule = None
    sol = _integral_by_rule(expr, x, problem, limits, rule)
    leaves = _leaf_rules(rule)
    if len(leaves) > 1 and sol.detailed and sol.steps and sol.steps[0].rule != "solve_with_cas":
        _add_methods(sol, expr, x, problem, limits, leaves)
    return sol


def _leaf_rules(rule):
    if type(rule).__name__ != "AlternativeRule":
        return [rule]
    return [leaf for a in rule.alternatives for leaf in _leaf_rules(a)]


def _method_title(rule):
    n = type(rule).__name__
    if n == "URule":
        return f"By substitution (u = {fmt(_disp(rule.u_func))})"
    if n == "PartsRule":
        return "By parts"
    if n == "RewriteRule":
        return f"By rewriting as {fmt(_disp(rule.rewritten))}"
    return f"By the {n.replace('Rule', '').lower()} rule"


def _only_reshapes_denominator(rule, expr, x):
    if type(rule).__name__ != "RewriteRule":
        return False
    (n0, d0), (n1, d1) = sp.fraction(expr), sp.fraction(rule.rewritten)
    return d0.has(x) and sp.expand(d0 - d1) == 0 and sp.expand(n0 - n1) == 0


def _add_methods(sol, expr, x, problem, limits, leaves):
    seen = {tuple((st.rule, st.after) for st in sol.steps)}
    found = [(_method_title(leaves[0]), sol)]
    for leaf in leaves[1:]:
        if _only_reshapes_denominator(leaf, expr, x):
            continue
        alt = _integral_by_rule(expr, x, problem, limits, leaf, alternative=True)
        sig = alt and tuple((st.rule, st.after) for st in alt.steps)
        if alt is None or not alt.verified or sig in seen:
            continue
        seen.add(sig)
        found.append((_method_title(leaf), alt))
    if len(found) < 2:
        return
    for i, (title, done) in enumerate(found[:4]):
        done.finalize()
        sol.methods.append({"key": f"method{i + 1}", "title": title, "default": done is sol, "steps": done.steps,
                            "answer": done.answer, "answer_latex": done.answer_latex, "check": done.check})


def _integral_by_rule(expr, x, problem, limits, rule, alternative=False):
    sol = Solution(problem=problem, type="definite_integral" if limits else "indefinite_integral")
    w = _Walker()
    try:
        if rule is None:
            raise ValueError("no manual integration rule")
        w.emit(rule)
        F = rule.eval() if alternative else manualintegrate(expr, x)
        if F.has(sp.Integral):
            raise ValueError("incomplete")
    except SOFT_ERRORS:
        return None if alternative else _integral_by_cas(expr, x, limits, sol)
    sol.steps = w.steps
    ok = sp.simplify(sp.diff(F, x) - expr) == 0
    Fs = _abs_logs(F, x, expr)
    for s in sol.steps:
        if not ok:
            s.fail()
    if len(sol.steps) > 1:
        sol.steps.append(Step("combine", "Put the pieces together (and simplify).", _I(expr, x), fmt(Fs),
                              _IL(expr, x), sp.latex(Fs), ok,
                              substeps=[sub("Every small integral has been solved above. Replace each integral by its answer and add them up."),
                                        sub("Tidy up: combine like terms and simplify.", sp.latex(Fs)),
                                        sub("Finally add + C. Many functions share the same derivative because "
                                            "the derivative of a constant is 0, so C stands for any constant.",
                                            sp.latex(Fs) + " + C")]))
    sol.steps.append(Step("check_by_derivative", "Check: differentiate the result; you must get the original integrand back.",
                          f"d/d{fmt(x)}[{fmt(Fs)}]", fmt(sp.diff(F, x)) + ("   ✓" if ok else ""),
                          rf"\frac{{d}}{{d{sp.latex(x)}}}\left[{sp.latex(Fs)}\right]", sp.latex(sp.diff(F, x)), ok,
                          substeps=[sub("Integrating and differentiating undo each other, so differentiating our answer should bring back the original function."),
                                    sub(f"Differentiate {fmt(Fs)}. (The + C disappears, since the derivative of a constant is 0.)",
                                        rf"\frac{{d}}{{d{sp.latex(x)}}}\left[{sp.latex(Fs)}\right] = {sp.latex(sp.diff(F, x))}"),
                                    sub(f"Compare with the original integrand {fmt(expr)}: " + ("they are the same ✓" if ok else "they differ ✗"),
                                        rf"{sp.latex(sp.diff(F, x))} = {sp.latex(expr)}")]))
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
