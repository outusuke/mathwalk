"""'3/4 of 80': split into equal parts and take some, or multiply first."""
from __future__ import annotations

import re

import sympy as sp

from .fraction_walks import _fr, _val
from .models import Solution, fmt, make_step
from .parser import parse
from .walkthrough import board_frame, move, result

_FORM = re.compile(r"^\s*(\d+)\s*/\s*(\d+)\s+of\s+(\d+)\s*$", re.I)


def fraction_of(text, problem):
    """Solution for 'a/b of n' with whole n, or None."""
    m = _FORM.match(text)
    if not m or int(m.group(2)) == 0:
        return None
    a, b, n = (int(g) for g in m.groups())
    value = sp.Rational(a * n, b)
    start = board_frame(rf"\dfrac{{{a}}}{{{b}}} \text{{ of }} {n}", "Start from this.")
    g = sp.gcd(a * n, b)
    multiply = [
        start,
        board_frame(rf"\dfrac{{{a}}}{{{b}}} \cdot {n} = \dfrac{{{a} \cdot {n}}}{{{b}}} = \dfrac{{{a * n}}}{{{b}}}",
                    '"Of" means multiply: multiply the top by the number and keep the bottom.'),
    ]
    if g > 1 and b > 1:
        multiply.append(board_frame(rf"\dfrac{{{a * n}}}{{{b}}} = \dfrac{{{a * n} {move(rf'\div {g}')}}}{{{b} {move(rf'\div {g}')}}} = {result(_val(value))}",
                                    f"Divide the top and the bottom by {g} to simplify."))
    else:
        multiply.append(board_frame(rf"\dfrac{{{a * n}}}{{{b}}} = {result(_val(value))}", "That is the answer in its simplest form."))
    sol = Solution(problem=problem, type="fraction_of")
    if n % b == 0 and b > 1:
        part = n // b
        frames = [
            start,
            board_frame(rf"{n} \div {b} = {move(part)}", f"The bottom, {b}, says to split {n} into {b} equal parts. One part is {part}."),
            board_frame(rf"{a} \cdot {part} = {result(str(int(value)))}", f"The top, {a}, says to take {a} of those parts."),
        ]
        alt = {"title": "Another way: multiply first", "frames": multiply}
    else:
        frames, alt = multiply, None
    check = parse(f"{a}/{b}*{n}")
    sol.steps.append(make_step("fraction_of", f"{a}/{b} of {n} = {fmt(value)}.", text.strip(), value,
                               bool(sp.simplify(check - value) == 0), walk=frames, title="Find the fraction of a number"))
    sol.answer, sol.answer_latex = fmt(value), _val(value)
    if alt:
        sol.alt_walks.append(alt)
    return sol
