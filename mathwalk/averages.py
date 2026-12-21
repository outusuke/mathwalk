"""Mean (average), median and range of a few numbers, drawn as boards for beginners."""
from __future__ import annotations

import re

import sympy as sp

from .fraction_walks import _val
from .models import Solution, fmt, make_step
from .walkthrough import board_frame, move, result

_FORM = re.compile(r"^\s*(average|mean|median|range)\s+of\s+(-?\d+(?:\.\d+)?(?:\s*(?:,|\s)\s*-?\d+(?:\.\d+)?)+)\s*$", re.I)


def _tex(v) -> str:
    return _val(v) if not v.is_Float else f"{float(v):g}"


def _numbers(v) -> str:
    return ", ".join(_tex(x) for x in v)


def _mean(nums, value):
    n = len(nums)
    total = sum(nums)
    plus = " + ".join(f"({_tex(x)})" if x < 0 else _tex(x) for x in nums)
    return [
        board_frame(rf"\text{{mean of }} {_numbers(nums)}", "The mean (average) is the total divided by how many numbers there are."),
        board_frame(rf"{plus} = {move(_tex(total))}", "Add all the numbers."),
        board_frame(rf"\text{{count}} = {move(n)}", f"There are {n} numbers."),
        board_frame(rf"{_tex(total)} \div {n} = {result(_tex(value))}", "Divide the total by the count."),
    ]


def _median(nums, value):
    ordered = sorted(nums)
    n = len(ordered)
    frames = [board_frame(rf"\text{{median of }} {_numbers(nums)}", "The median is the middle number when they are in order."),
              board_frame(move(_numbers(ordered)), "Put the numbers in order, smallest first.")]
    if n % 2:
        mid = ordered[n // 2]
        frames.append(board_frame(rf"\text{{middle}} = {result(_tex(mid))}", f"With {n} numbers the middle one is number {n // 2 + 1}."))
    else:
        lo, hi = ordered[n // 2 - 1], ordered[n // 2]
        frames.append(board_frame(rf"\text{{middle two}} = {move(_tex(lo) + ' , ' + _tex(hi))}", f"With {n} numbers there are two in the middle."))
        frames.append(board_frame(rf"\dfrac{{{_tex(lo)} + {_tex(hi)}}}{{2}} = {result(_tex(value))}", "The median is halfway between them."))
    return frames


def _range(nums, value):
    lo, hi = min(nums), max(nums)
    return [board_frame(rf"\text{{range of }} {_numbers(nums)}", "The range is the biggest number minus the smallest."),
            board_frame(rf"\text{{biggest}} = {move(_tex(hi))}, \quad \text{{smallest}} = {move(_tex(lo))}", "Find the biggest and the smallest."),
            board_frame(rf"{_tex(hi)} - ({_tex(lo)}) = {result(_tex(value))}" if lo < 0 else rf"{_tex(hi)} - {_tex(lo)} = {result(_tex(value))}",
                        "Subtract the smallest from the biggest.")]


def average_problem(text, problem):
    """Solution for 'mean/average/median/range of 4, 8, 15', or None."""
    m = _FORM.match(text)
    if not m:
        return None
    kind = m.group(1).lower()
    nums = [sp.nsimplify(t, rational=True) for t in re.split(r"[,\s]+", m.group(2).strip())]
    if kind == "range":
        value, walk = max(nums) - min(nums), _range
    elif kind == "median":
        ordered = sorted(nums)
        k = len(ordered)
        value, walk = (ordered[k // 2] if k % 2 else (ordered[k // 2 - 1] + ordered[k // 2]) / 2), _median
    else:
        value, walk, kind = sum(nums) / len(nums), _mean, "mean"
    if kind == "mean":
        ok = sp.simplify(sp.Add(*nums) / len(nums) - value) == 0
    elif kind == "range":
        ok = value == sp.Max(*nums) - sp.Min(*nums)
    else:
        ok = sum(1 for x in nums if x < value) <= len(nums) / 2 and sum(1 for x in nums if x > value) <= len(nums) / 2
    sol = Solution(problem=problem, type="average")
    sol.steps.append(make_step(f"{kind}", f"The {kind} of {', '.join(map(fmt, nums))} is {fmt(value)}.", text.strip(), value, bool(ok),
                               walk=walk(nums, value), title=f"Find the {kind}"))
    sol.answer, sol.answer_latex = fmt(value), _tex(value)
    if not value.is_Integer:
        sol.alt_forms = [f"As a decimal: {float(value):.6g}"]
    return sol
