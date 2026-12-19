"""Exponential equations a^f(x) = c: the same-base method and the logarithm method, when both work."""
from __future__ import annotations

import sympy as sp

from . import verify as V
from .advanced import _check_step, _eq, _finish, _inner
from .models import Solution, fmt, make_step, sub
from .teach import exp_take_log_subs, solve_case_subs
from .walks import common_base_walk, roots_walk, take_log_walk


def _log_alt(sol, eq, x, problem, prefix, cur, pexp, rhs, b):
    alt = Solution(problem=problem, type="exponential_equation")
    alt.steps = list(prefix)
    new = _eq(pexp, sp.log(rhs) / sp.log(b))
    alt.steps.append(make_step("take_log", "Take the logarithm of both sides to bring the exponent down.", cur, new,
                               V.equiv(cur, new, x, V.R), substeps=exp_take_log_subs(rhs, b, pexp, x),
                               walk=take_log_walk(cur, b, pexp, rhs, new)))
    roots, subs = _inner(new, x)
    alt.steps.append(make_step("solve_exponent", "Solve for x.", new, "   or   ".join(f"{x} = {fmt(r)}" for r in roots),
                               V.roots_are(new, roots, x), substeps=subs or solve_case_subs(new, x, roots, subs),
                               walk=roots_walk(new, x, roots)))
    tidy = [sp.simplify(sp.expand_log(r, force=True)) for r in roots]
    if tidy != roots:
        alt.steps.append(make_step(
            "simplify_log", f"Simplify: {fmt(rhs)} is a power of {fmt(b)}, so the two logarithms cancel to a plain number.",
            "   or   ".join(f"{x} = {fmt(r)}" for r in roots), "   or   ".join(f"{x} = {fmt(r)}" for r in tidy),
            all(sp.simplify(sp.expand_log(r - t, force=True)) == 0 for r, t in zip(roots, tidy)),
            substeps=[sub(f"log({fmt(rhs)}) = log({fmt(b)}^{fmt(sp.log(rhs, b))}) = {fmt(sp.log(rhs, b))}·log({fmt(b)}), so the log({fmt(b)}) factors cancel.",
                          r"\log(b^n) = n\log b")]))
        roots = tidy
    _check_step(alt, eq, x, roots)
    alt.alt_forms = sol.alt_forms
    return _finish(alt, eq, x, roots)


def _power_of(q, p):
    """The integer m with q = p^m (p prime, q a positive rational), else None."""
    if not q.is_Rational or q <= 0 or q == 1:
        return None
    num, den = sp.factorint(q.p), sp.factorint(q.q)
    if set(num) - {p} or set(den) - {p}:
        return None
    return num.get(p, 0) - den.get(p, 0)


def _common_base_alt(sol, eq, x, problem, prefix, cur, pexp, rhs, b):
    if not (b.is_Rational and rhs.is_Rational):
        return None
    primes = sp.primefactors(b.p * b.q)
    if len(primes) != 1:
        return None
    p = primes[0]
    m, k = _power_of(b, p), _power_of(rhs, p)
    if m is None or k is None:
        return None
    alt = Solution(problem=problem, type="exponential_equation")
    alt.steps = list(prefix)
    both = _eq(sp.Pow(p, m * pexp, evaluate=False), sp.Pow(p, k, evaluate=False))
    alt.steps.append(make_step(
        "common_base", f"Write both sides as powers of {p}.", cur, both, V.equiv(cur, both, x, V.R),
        substeps=[sub(f"{fmt(b)} = {p}^{m}, so {fmt(b)}^({fmt(pexp)}) = ({p}^{m})^({fmt(pexp)}) = {p}^({fmt(m * pexp)}).",
                      rf"({p}^{{{m}}})^{{{sp.latex(pexp)}}} = {p}^{{{sp.latex(m * pexp)}}}"),
                  sub(f"{fmt(rhs)} = {p}^{k}.")]))
    same = _eq(m * pexp, k)
    alt.steps.append(make_step("same_base", "The bases are equal, so the exponents must be equal.", both, same,
                               V.equiv(both, same, x, V.R),
                               substeps=[sub(f"{p}^A = {p}^B means A = B, because a power of {p} takes each value only once.")],
                               walk=common_base_walk(both, p, same)))
    roots, subs = _inner(same, x)
    alt.steps.append(make_step("solve_exponent", "Solve for x.", same, "   or   ".join(f"{x} = {fmt(r)}" for r in roots),
                               V.roots_are(same, roots, x), substeps=subs or solve_case_subs(same, x, roots, subs),
                               walk=roots_walk(same, x, roots)))
    _check_step(alt, eq, x, roots)
    alt.alt_forms = sol.alt_forms
    return _finish(alt, eq, x, roots)


def add_exp_methods(sol, eq, x, problem, prefix, cur, pexp, rhs, b, same_base_is_default):
    args = (sol, eq, x, problem, prefix, cur, pexp, rhs, b)
    alt = _log_alt(*args) if same_base_is_default else _common_base_alt(*args)
    if alt is None or not alt.verified or alt.answer != sol.answer:
        return
    names = [("same_base", "By the same base"), ("logarithm", "By taking logarithms")]
    first, second = names if same_base_is_default else (names[1], ("common_base", "By a common base"))
    for (key, title), done in ((first, sol), (second, alt)):
        done.finalize()
        sol.methods.append({"key": key, "title": title, "default": done is sol, "steps": done.steps,
                            "answer": done.answer, "answer_latex": done.answer_latex, "check": done.check})
