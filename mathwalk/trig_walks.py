"""Unit-circle pages for trig equations (sin/cos/tan of a linear argument = number)."""
from __future__ import annotations

import math

import sympy as sp

from .highlight import highlight
from .models import fmt, fmt_latex
from .walkthrough import tex_frame, circle_frame

_WHAT = {
    "sin": "On the unit circle, sin θ is the height (y-coordinate) of the point at angle θ.",
    "cos": "On the unit circle, cos θ is the horizontal position (x-coordinate) of the point at angle θ.",
    "tan": "On the unit circle, tan θ is the slope of the line from the centre to the point at angle θ. "
           "It is read where that line meets the vertical line x = 1.",
}


def lab(v) -> str:
    return fmt(v).replace("*pi", "π").replace("pi", "π").replace("*", "")


def _f(v) -> float:
    return float(sp.N(v))


def _intro_outro(bl, al, why):
    bh, ah = highlight(bl, al) if bl and al else (bl, al)
    return tex_frame(bh or bl, why), tex_frame(ah or al, "So we get:")


def guide(name, c):
    return {"fn": name, "value": _f(c), "label": lab(c)}


def inverse_walk(name, arg, c, th, iso, result, why):
    g = guide(name, c)
    var = None if arg.is_Symbol else f"θ = {fmt(arg).replace(chr(42), "")}"
    intro, outro = _intro_outro(fmt_latex(iso), fmt_latex(result), why)
    ang = _f(th)
    pts = [{"angle": ang, "label": lab(th), "state": "new"}]
    deg = sp.simplify(th * 180 / sp.pi)
    nice = th.is_Rational or sp.simplify(th / sp.pi).is_Rational
    return [intro,
            circle_frame(g, [], _WHAT[name] + f" The {'line' if name != 'tan' else 'point'} marks the value {lab(c)}.", var=var),
            circle_frame(g, pts, f"The inverse function gives one angle: {name}⁻¹({lab(c)}) = {lab(th)}" + (f" (= {fmt(deg)}°)." if nice else "."),
                         arc={"to": ang, "label": lab(th)}, var=var),
            outro]


def second_walk(name, arg, c, th, fam, before, after, why):
    g = guide(name, c)
    var = None if arg.is_Symbol else f"θ = {fmt(arg).replace(chr(42), "")}"
    intro, outro = _intro_outro(fmt_latex(before), fmt_latex(after), why)
    pts = [{"angle": _f(f_), "label": lab(f_), "state": "plain" if i == 0 else "new"} for i, f_ in enumerate(fam)]
    return [intro, circle_frame(g, pts, why, var=var), outro]


def periods_walk(name, arg, c, fam, period, before, after, why):
    g = guide(name, c)
    var = None if arg.is_Symbol else f"θ = {fmt(arg).replace(chr(42), "")}"
    intro, outro = _intro_outro(fmt_latex(before), fmt_latex(after), why)
    allv = list(fam)
    if name == "tan":
        allv = [fam[0], fam[0] + sp.pi]
    pts = [{"angle": _f(f_), "label": lab(f_), "state": "plain"} for f_ in allv]
    tag = "2π" if period == 2 * sp.pi else "π"
    cap = (f"Going once round the circle brings us back to the same point, so every angle can be repeated: add {tag}·n."
           if name != "tan" else
           "Opposite points of the circle lie on the same line through the centre, so they have the same tangent: "
           "the solutions repeat every π.")
    return [intro, circle_frame(g, pts, cap, turn=tag, var=var), outro]
