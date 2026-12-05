"""Page builders for integral steps (by parts, u-substitution, power rule, back-substitution, limits)."""
from __future__ import annotations

import sympy as sp

from .highlight import highlight
from .walks import new, par
from .walkthrough import tex_frame

L = sp.latex


def _hl(bl, al):
    return highlight(bl, al) if bl and al else (bl, al)


def parts_walk(u, dv, du, v, x, explain, bl, al, simplified_before_latex) -> list:
    """u/dv/du/v table, then the substituted formula, then the simplified result."""
    bh, ah = _hl(bl, al)
    tbl = lambda r1, r2: r"\begin{array}{ll}" + r1 + r" \\ " + r2 + r"\end{array}"
    row1 = lambda mark: (new(rf"u = {L(u)}") if mark else rf"u = {L(u)}") + " & " + \
        (new(rf"dv = {L(dv)}\,d{L(x)}") if mark else rf"dv = {L(dv)}\,d{L(x)}")
    return [tex_frame(bh or bl, explain),
            tex_frame(r"\int u\,dv = u\,v - \int v\,du", "The formula for integration by parts. We need to name u, dv, du and v."),
            tex_frame(tbl(row1(True), r"\phantom{u}"), "Choose u (something that gets simpler when differentiated) and dv (something we can integrate)."),
            tex_frame(tbl(row1(False), new(rf"du = {L(du)}\,d{L(x)}") + r" & \phantom{v}"), "Differentiate u to get du."),
            tex_frame(tbl(row1(False), rf"du = {L(du)}\,d{L(x)}" + " & " + new(rf"v = {L(v)}")), "Integrate dv to get v."),
            tex_frame(rf"{new(par(u) + chr(92) + 'cdot ' + par(v))} - \int {new(par(v) + chr(92) + 'cdot ' + par(du))}\,d{L(x)}",
                      "Put u, v and du into u·v − ∫ v du."),
            tex_frame(ah or al, "Simplify.")]


def usub_walk(uf, du, u_var, new_integrand, x, explain, bl, al) -> list:
    bh, ah = _hl(bl, al)
    fr = [tex_frame(bh or bl, explain),
          tex_frame(rf"u = {L(uf)}", "Let u be the inner part of the integrand."),
          tex_frame(rf"du = {L(du)}\,d{L(x)}", "Differentiate u: du is the derivative of u times dx.")]
    if du != 0:
        fr.append(tex_frame(rf"d{L(x)} = \frac{{du}}{{{L(du)}}}",
                            f"Solve for d{x}." + (f" The {x}-terms left in the integrand will cancel with this." if du.has(x) else "")))
    fr.append(tex_frame(ah or al, f"Write everything in terms of u and du: no {x} should be left."))
    return fr


def power_walk(x, n, F, bl, al) -> list:
    return [tex_frame(bl, f"This is a power of {x}, so use the power rule."),
            tex_frame(rf"\int {L(x)}^{{n}}\,d{L(x)} = \frac{{{L(x)}^{{n+1}}}}{{n+1}}", "The power rule (valid for n ≠ −1)."),
            tex_frame(rf"\int {L(x)}^{{{new(L(n))}}}\,d{L(x)} = \frac{{{L(x)}^{{{new(L(n))}+1}}}}{{{new(L(n))}+1}}",
                      f"Here n = {n}. Put it in."),
            tex_frame(rf"= {L(F)}", "Simplify the exponent and the denominator.")]


def back_walk(Fu, u_var, uf, res) -> list:
    return [tex_frame(rf"{L(Fu)}", "The integral in terms of u."),
            tex_frame(rf"u = {new(L(uf))}", "Now go back to the original variable: u was this expression."),
            tex_frame(rf"{L(res)}", "Replace every u by it.")]


def limits_walk(F, x, lo, hi, val, Fhi=None, Flo=None) -> list:
    at = lambda p: L(F, symbol_names={x: rf"\left({L(p)}\right)"})
    Fhi = F.subs(x, hi) if Fhi is None else Fhi
    Flo = F.subs(x, lo) if Flo is None else Flo
    return [tex_frame(rf"\left[{L(F)}\right]_{{{L(lo)}}}^{{{L(hi)}}}", "A definite integral is the antiderivative at the top limit minus the antiderivative at the bottom limit."),
            tex_frame(rf"{new(at(hi))} - {new(par_s(at(lo)))}", f"Substitute {x} = {hi} and {x} = {lo}. (The constant C cancels, so we leave it out.)"),
            tex_frame(rf"{L(Fhi)} - {par(Flo)}", "Evaluate each part."),
            tex_frame(rf"{L(val)}", "Subtract.")]


def par_s(s: str) -> str:
    return rf"\left({s}\right)"
