"""Which fraction is bigger: put both over the same bottom and compare the tops."""
from __future__ import annotations

import re
from math import lcm

import sympy as sp

from .fraction_walks import _val
from .models import Solution, make_step
from .walkthrough import board_frame, move, result

_REL = {"<": "<", ">": ">", "<=": r"\le", ">=": r"\ge"}
_PLAIN = re.compile(r"\s*-?\s*\d+\s*(/\s*\d+)?\s*")


def compare_numbers(text, l, op, r, problem):
    """l op r for plain numbers where one side is a fraction or decimal. None if the sides are not rational numbers."""
    l, r = sp.nsimplify(l, rational=True), sp.nsimplify(r, rational=True)
    if not (l.is_Rational and r.is_Rational) or (l.is_Integer and r.is_Integer):
        return None
    holds = bool({"<": l < r, "<=": l <= r, ">": l > r, ">=": l >= r}[op])
    rel = _REL[op]
    sides = re.split(r"<=|>=|≤|≥|<|>", text, maxsplit=1)
    worked = [s for s, v in zip(sides, (l, r)) if not _PLAIN.fullmatch(s)]
    frames = [board_frame(rf"{_val(l)} \; {rel} \; {_val(r)}", "Start from this.")]
    common = lcm(int(l.q), int(r.q))
    if int(l.q) != int(r.q):
        ml, mr = common // int(l.q), common // int(r.q)
        frames.append(board_frame(
            rf"\dfrac{{{l.p} {move(rf'\cdot {ml}')}}}{{{l.q} {move(rf'\cdot {ml}')}}} \; {rel} \; "
            rf"\dfrac{{{r.p} {move(rf'\cdot {mr}')}}}{{{r.q} {move(rf'\cdot {mr}')}}}",
            f"Give both fractions the same bottom, {common}, by multiplying the top and the bottom by the same number."))
    tl, tr = int(l.p) * (common // int(l.q)), int(r.p) * (common // int(r.q))
    frames.append(board_frame(rf"\dfrac{{{tl}}}{{{common}}} \; {rel} \; \dfrac{{{tr}}}{{{common}}}",
                              "The bottoms are equal now, so just compare the tops."))
    word = "greater than" if tl > tr else "less than" if tl < tr else "equal to"
    frames.append(board_frame(result(rf"{tl} \; {rel} \; {tr} \;\Rightarrow\; \text{{{'true' if holds else 'false'}}}"),
                              f"{tl} is {word} {tr}, so the statement is {'true' if holds else 'false'}."))
    agrees = bool({"<": tl < tr, "<=": tl <= tr, ">": tl > tr, ">=": tl >= tr}[op]) == holds
    sol = Solution(problem=problem, type="comparison")
    why = "Put both sides over the same bottom, then compare the tops."
    if worked:
        why = "Work out each side first (" + ", ".join(f"{s.strip()} = {sp.nsimplify(v)}" for s, v in zip(sides, (l, r)) if s in worked) + "). " + why
    sol.steps.append(make_step("compare_fractions", why, text.strip(), "true" if holds else "false", agrees, walk=frames))
    sol.answer, sol.answer_latex = ("True", r"\text{True}") if holds else ("False", r"\text{False}")
    sol.alt_forms = [f"As decimals: {float(l):.6g} and {float(r):.6g}"]
    return sol
