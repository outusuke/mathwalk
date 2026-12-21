"""Powers and square roots of whole numbers, drawn as boards for beginners."""
from __future__ import annotations

import sympy as sp

from .walkthrough import board_frame, move, result


def _base(b: int) -> str:
    return f"({b})" if b < 0 else str(b)


def power_walk(base: int, e: int, value):
    """base^e as repeated multiplication, then one multiplication at a time."""
    b = _base(base)
    times = r" \cdot ".join([b] * e)
    frames = [board_frame(rf"{b}^{{{e}}}", "Start from this."),
              board_frame(rf"{b}^{{{e}}} = {move(times)}", f"{b}^{e} means {b} multiplied by itself {e} times.")]
    if e >= 3:
        acc, rows = base, []
        for _ in range(e - 1):
            rows.append(rf"{_base(acc)} \cdot {b} = {acc * base}")
            acc *= base
        frames.append(board_frame(r"\begin{gathered}" + r" \\ ".join(rows) + r"\end{gathered}",
                                  "Multiply one step at a time, always by the next number."))
    frames.append(board_frame(rf"{b}^{{{e}}} = {result(str(int(value)))}", "That is the answer."))
    return frames


def root_walk(n: int, value):
    """sqrt(n): a perfect square gives a whole number; otherwise take the biggest perfect square out."""
    if value.is_Integer:
        r = int(value)
        return [board_frame(rf"\sqrt{{{n}}}", "Start from this."),
                board_frame(rf"{r} \cdot {r} = {move(n)}", f"Find the number that gives {n} when multiplied by itself."),
                board_frame(rf"\sqrt{{{n}}} = {result(str(r))}", f"So the square root of {n} is {r}.")]
    k = int(sp.Mul(*(p ** (e // 2) for p, e in sp.factorint(n).items())))
    if k == 1:
        return []
    rest = n // (k * k)
    return [
        board_frame(rf"\sqrt{{{n}}}", "Start from this."),
        board_frame(rf"\sqrt{{{move(k * k)} \cdot {rest}}}", f"The biggest perfect square that divides {n} is {k * k}, because {n} = {k * k} × {rest}."),
        board_frame(rf"\sqrt{{{k * k}}} \cdot \sqrt{{{rest}}}", "A root of a product is the product of the roots."),
        board_frame(rf"{move(k)} \sqrt{{{rest}}}", f"√{k * k} = {k}, so {k} comes outside the root and √{rest} stays."),
        board_frame(rf"\sqrt{{{n}}} = {result(rf'{k}\sqrt{{{rest}}}')}", "That is the answer."),
    ]
