"""'3 hours to minutes', '2.5 km to m': change a unit with one multiplication or division."""
from __future__ import annotations

import re

import sympy as sp

from .convert import _digits
from .models import Solution, make_step
from .walkthrough import board_frame, move, result

# (label, size in the smallest unit of its group, names it goes by)
_UNITS = {
    "length": [("mm", 1, "mm millimeter millimeters millimetre millimetres"), ("cm", 10, "cm centimeter centimeters centimetre centimetres"),
               ("m", 1000, "m meter meters metre metres"), ("km", 10 ** 6, "km kilometer kilometers kilometre kilometres")],
    "us length": [("in", 1, "in inch inches"), ("ft", 12, "ft foot feet"), ("yd", 36, "yd yard yards"), ("mi", 63360, "mi mile miles")],
    "mass": [("mg", 1, "mg milligram milligrams"), ("g", 1000, "g gram grams"), ("kg", 10 ** 6, "kg kilogram kilograms kilo kilos"),
             ("t", 10 ** 9, "t tonne tonnes")],
    "us mass": [("oz", 1, "oz ounce ounces"), ("lb", 16, "lb lbs pound pounds")],
    "time": [("seconds", 1, "s sec secs second seconds"), ("minutes", 60, "min mins minute minutes"), ("hours", 3600, "h hr hrs hour hours"),
             ("days", 86400, "d day days"), ("weeks", 604800, "wk week weeks")],
    "volume": [("ml", 1, "ml milliliter milliliters millilitre millilitres"), ("L", 1000, "l liter liters litre litres")],
}
_BY_NAME = {n: (g, label, size) for g, rows in _UNITS.items() for label, size, names in rows for n in names.split()}
_FORM = re.compile(r"^\s*(?:convert\s+)?(\d+(?:\.\d+)?|\d+\s*/\s*\d+)\s*([a-z]+)\s+(?:to|in|into|as)\s+([a-z]+)\s*$", re.I)


def unit_problem(text, problem):
    """Solution for '<number> <unit> to <unit>' within one group of units, or None."""
    m = _FORM.match(text)
    if not m:
        return None
    a, b = _BY_NAME.get(m.group(2).lower()), _BY_NAME.get(m.group(3).lower())
    if not a or not b or a[0] != b[0] or a[1] == b[1]:
        return None
    raw = m.group(1).replace(" ", "")
    n = sp.Rational(raw)
    ratio = sp.Rational(a[2], b[2])
    value = n * ratio
    flip = ratio < 1
    k = int(1 / ratio) if flip else int(ratio)
    if not flip and ratio.q != 1 or flip and (1 / ratio).q != 1:
        return None
    one = (rf"1 \text{{ {b[1]}}} = {move(k)} \text{{ {a[1]}}}", f"1 {b[1]} is {k} {a[1]}.") if flip else (rf"1 \text{{ {a[1]}}} = {move(k)} \text{{ {b[1]}}}", f"1 {a[1]} is {k} {b[1]}.")
    plain, tex = _digits(value)
    term = "…" not in plain
    shown = plain if term else str(value)
    arrow = rf"{raw} \text{{ {a[1]}}} \to \text{{ {b[1]}}}"
    do = (rf"{raw} \div {k} = {result(tex if term else sp.latex(value))} \text{{ {b[1]}}}",
          f"A {b[1]} is bigger than a {a[1]}, so there are fewer of them: divide by {k}.") if flip else \
        (rf"{raw} \cdot {k} = {result(tex)} \text{{ {b[1]}}}", f"A {a[1]} is bigger than a {b[1]}, so there are more of them: multiply by {k}.")
    frames = [board_frame(arrow, "Start from this."), board_frame(*one), board_frame(*do)]
    ok = value * b[2] == n * a[2]
    sol = Solution(problem=problem, type="units")
    sol.steps.append(make_step("unit_change", f"{raw} {a[1]} = {shown} {b[1]}.", text.strip(), value, bool(ok), walk=frames,
                               title=f"Change {a[1]} to {b[1]}"))
    sol.answer = f"{shown} {b[1]}"
    sol.answer_latex = rf"{tex if term else sp.latex(value)} \text{{ {b[1]}}}"
    if not term:
        sol.alt_forms = [f"As a decimal: {plain} {b[1]}"]
    return sol
