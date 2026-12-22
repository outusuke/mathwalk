"""sin, cos or tan of a special angle (30, 45, 60, 90 and their mirrors), drawn as boards for beginners."""
from __future__ import annotations

import re

import sympy as sp

from .errors import SOFT_ERRORS
from .models import Solution, fmt, fmt_latex, make_step
from .parser import ParseError, parse
from .walkthrough import board_frame, move, result

_CALL = re.compile(r"^\s*(sin|cos|tan)\s*\(\s*(.+?)\s*\)\s*$", re.I)
_PLAIN = re.compile(r"^\s*(sin|cos|tan)\s*\(\s*(-?\d+(?:\.\d+)?)\s*\)\s*$", re.I)
_TRIANGLE = {30: ("30-60-90", "1, √3 and 2"), 60: ("30-60-90", "1, √3 and 2"), 45: ("45-45-90", "1, 1 and √2")}
_POSITIVE = {1: "all three are positive", 2: "only sine is positive", 3: "only tangent is positive", 4: "only cosine is positive"}
_SIGN = {1: (1, 1, 1), 2: (1, -1, -1), 3: (-1, -1, 1), 4: (-1, 1, -1)}


def _degrees(arg: str):
    """The angle in degrees as a Rational, or None when it is not a clean multiple of 15."""
    try:
        e = parse(arg)
    except (ParseError, ValueError) + SOFT_ERRORS:
        return None
    if e.free_symbols:
        return None
    d = sp.nsimplify(e / sp.pi * 180) if e.has(sp.pi) else None
    if d is None or not d.is_Rational or d.q != 1 or int(d) % 15:
        return None
    return int(d)


def trig_value(text, problem):
    """Solution for sin/cos/tan of a special angle, a note for a bare number, or None."""
    m = _CALL.match(text)
    if not m:
        return None
    name = m.group(1).lower()
    deg = _degrees(m.group(2))
    if deg is None or int(deg) % 30 and int(deg) % 45:
        return _radian_note(text, problem) if _PLAIN.match(text) else None
    d = deg % 360
    quad = 1 if d < 90 else 2 if d < 180 else 3 if d < 270 else 4
    ref = d if d < 90 else 180 - d if d < 180 else d - 180 if d < 270 else 360 - d
    on_axis = d % 90 == 0
    func = {"sin": sp.sin, "cos": sp.cos, "tan": sp.tan}[name]
    value = func(sp.Integer(d) * sp.pi / 180)
    if value is sp.zoo:
        return None                      # left to the usual "undefined" refusal
    fn = rf"\{name}"
    in_rad = "°" not in text and "pi" in text.lower()
    start = rf"{fn}\left({fmt_latex(parse(m.group(2)))}\right)" if in_rad else rf"{fn}\left({deg}^\circ\right)"
    frames = [board_frame(start, "Start from this.")]
    if in_rad:
        frames.append(board_frame(rf"{fmt_latex(parse(m.group(2)))} = {move(rf'{deg}^\circ')}", "π radians is 180°, so multiply by 180/π to change to degrees."))
    if d != deg:
        frames.append(board_frame(rf"{deg}^\circ = {move(rf'{d}^\circ')}", f"Turn full circles (360°) off the angle until it is between 0° and 360°."))
    if on_axis:
        x, y = sp.cos(sp.Integer(d) * sp.pi / 180), sp.sin(sp.Integer(d) * sp.pi / 180)
        frames.append(board_frame(rf"\left(\cos {d}^\circ,\ \sin {d}^\circ\right) = {move(rf'({x},\ {y})')}",
                                  f"{d}° points along an axis, so the point on the unit circle is ({x}, {y}). Cosine is the x-value and sine is the y-value."))
        if name == "tan":
            frames.append(board_frame(rf"\tan {d}^\circ = \dfrac{{\sin {d}^\circ}}{{\cos {d}^\circ}} = \dfrac{{{y}}}{{{x}}} = {result('0')}",
                                      "Tangent is sine divided by cosine."))
    else:
        if d != ref:
            sign = _SIGN[quad][("sin", "cos", "tan").index(name)]
            frames.append(board_frame(rf"{d}^\circ \to \text{{reference angle }} {move(rf'{ref}^\circ')}",
                                      f"{d}° is in quadrant {'I' * quad if quad < 4 else 'IV'}. The reference angle is its distance to the x-axis: {ref}°. "
                                      f"In this quadrant {_POSITIVE[quad]}, so {name} {'is positive' if sign > 0 else 'is negative'}."))
        tri, sides = _TRIANGLE[ref]
        base = {"sin": sp.sin, "cos": sp.cos, "tan": sp.tan}[name](sp.Integer(ref) * sp.pi / 180)
        how = {"sin": "opposite ÷ hypotenuse", "cos": "adjacent ÷ hypotenuse", "tan": "opposite ÷ adjacent"}[name]
        frames.append(board_frame(rf"{fn} {ref}^\circ = {move(fmt_latex(base))}",
                                  f"In a {tri} triangle the sides are {sides}. {name} = {how}."))
        if d != ref:
            frames.append(board_frame(rf"{fn} {d}^\circ = {result(fmt_latex(value)) if value == base else '-' + fmt_latex(abs(base)) + ' = ' + result(fmt_latex(value))}",
                                      f"Use the sign for quadrant {'I' * quad if quad < 4 else 'IV'}."))
    if not on_axis and d == ref or on_axis and name != "tan":
        frames.append(board_frame(rf"{start} = {result(fmt_latex(value))}", "That is the exact value."))
    shown = fmt(value)
    ok = sp.simplify(value - func(sp.Rational(deg, 180) * sp.pi)) == 0
    sol = Solution(problem=problem, type="trig_value")
    sol.steps.append(make_step("trig_value", f"{name}({deg}°) = {shown}.", text.strip(), shown, bool(ok), walk=frames, title=f"Find the {name}"))
    sol.answer = shown
    sol.answer_latex = fmt_latex(value)
    if not value.is_Integer:
        sol.alt_forms = [f"Decimal form: {float(value):.6g}"]
    return sol


def _radian_note(text, problem):
    """sin(30) with no unit is in radians; say so and point to the degree form."""
    name, num = _PLAIN.match(text).groups()
    f = {"sin": sp.sin, "cos": sp.cos, "tan": sp.tan}[name.lower()]
    sol = Solution(problem=problem, type="trig_value")
    sol.answer, sol.answer_latex = f"{name.lower()}({num})", rf"\{name.lower()}\left({num}\right)"
    sol.alt_forms = [f"A bare number is in radians: {float(f(sp.Float(num))):.6g}. For degrees, type {name.lower()}({num}°)."]
    sol.verified = True
    return sol
