"""'2:3 of 20': share a number in a ratio by finding what one part is worth."""
from __future__ import annotations

import re

import sympy as sp

from .fraction_walks import _val
from .models import Solution, make_step
from .walkthrough import board_frame, move, result

_FORM = re.compile(r"^\s*(\d+(?:\s*:\s*\d+){1,3})\s+of\s+(\d+)\s*$", re.I)


def ratio_share(text, problem):
    """Solution for 'a:b of n' (two to four parts), or None."""
    m = _FORM.match(text)
    if not m:
        return None
    ratio = [int(t) for t in re.split(r"\s*:\s*", m.group(1))]
    n = int(m.group(2))
    if min(ratio) < 1:
        return None
    total = sum(ratio)
    one = sp.Rational(n, total)
    shares = [one * r for r in ratio]
    shown = ":".join(map(str, ratio))
    joined = " + ".join(map(str, ratio))
    frames = [
        board_frame(rf"{shown} \text{{ of }} {n}", "Start from this."),
        board_frame(rf"{joined} = {move(total)} \text{{ parts}}", "Add the numbers of the ratio to count all the equal parts."),
        board_frame(rf"{n} \div {total} = {move(_val(one))}", f"Split {n} into {total} equal parts. One part is worth {sp.nsimplify(one)}."),
        board_frame(r"\begin{gathered}" + r" \\ ".join(rf"{r} \cdot {_val(one)} = {result(_val(s))}" for r, s in zip(ratio, shares)) + r"\end{gathered}",
                    "Each share is its number of parts times the value of one part."),
        board_frame(rf"{' + '.join(_val(s) for s in shares)} = {result(str(n))}", f"Check: the shares add up to {n}."),
    ]
    ok = sum(shares) == n and all(shares[i] * ratio[0] == shares[0] * ratio[i] for i in range(len(ratio)))
    sol = Solution(problem=problem, type="ratio")
    sol.steps.append(make_step("ratio_share", f"Share {n} in the ratio {shown}.", text.strip(), ", ".join(str(sp.nsimplify(s)) for s in shares),
                               bool(ok), walk=frames, title="Share in a ratio"))
    sol.answer = " and ".join(str(sp.nsimplify(s)) for s in shares)
    sol.answer_latex = r" \text{ and } ".join(_val(s) for s in shares)
    return sol
