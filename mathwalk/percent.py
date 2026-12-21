"""'15% of 80': percent as a fraction of 100, with the 10% shortcut and the decimal way as other ways."""
from __future__ import annotations

import re

import sympy as sp

from .models import Solution, fmt, make_step
from .parser import parse
from .walkthrough import board_frame, move, result

_NUM = r"(\d+(?:\.\d+)?)"
_FORMS = (
    re.compile(rf"^\s*{_NUM}\s*%\s*(?:of|\*|×|·)\s*{_NUM}\s*$", re.I),
    re.compile(rf"^\s*{_NUM}\s*(?:\*|×|·)\s*{_NUM}\s*%\s*$"),
)


def _tex(v) -> str:
    v = sp.nsimplify(v)
    return str(v) if v.is_Integer else sp.latex(float(v) if v.is_Float else v)


def _dec(v) -> str:
    return f"{float(v):.10g}"


def _walks(p, n, value):
    """The 'another way' pagers: [{"title", "frames"}]."""
    pt, nt, vt = _tex(p), _tex(n), _tex(value)
    out = [{"title": "Another way: use the decimal", "frames": [
        board_frame(rf"{pt}\% \text{{ of }} {nt}", "Start from this."),
        board_frame(rf"{pt}\% = {pt} \div 100 = {move(_dec(p / 100))}", "Divide the percent by 100 to get a decimal."),
        board_frame(rf"{_dec(p / 100)} \cdot {nt} = {result(vt)}", "Multiply the decimal by the number."),
    ]}]
    if p % 5 == 0 and p >= 5:
        tens, five = int(p // 10), int(p % 10) == 5
        ten = n / 10
        frames = [board_frame(rf"{pt}\% \text{{ of }} {nt}", "Start from this."),
                  board_frame(rf"10\% \text{{ of }} {nt} = {nt} \div 10 = {move(_tex(ten))}", "10% is easy: divide the number by 10.")]
        if tens and five:
            frames.append(board_frame(rf"5\% = \text{{half of }} {_tex(ten)} = {move(_tex(ten / 2))}", "5% is half of 10%."))
            lots = "10%" if tens == 1 else f"{tens} lots of 10%"
            frames.append(board_frame(rf"{pt}\% = {_tex(ten * tens)} + {_tex(ten / 2)} = {result(vt)}", f"{lots} plus 5%."))
        elif tens > 1:
            frames.append(board_frame(rf"{pt}\% = {tens} \cdot {_tex(ten)} = {result(vt)}", f"{pt}% is {tens} lots of 10%."))
        elif five:
            frames.append(board_frame(rf"5\% = \text{{half of }} {_tex(ten)} = {result(vt)}", "5% is half of 10%."))
        out.append({"title": "Another way: start from 10%", "frames": frames})
    return out


def percent_of(text, problem):
    """Solution for 'p% of n' (also 'n * p%'), or None if the text is not that."""
    for k, form in enumerate(_FORMS):
        m = form.match(text)
        if m:
            p, n = (sp.Rational(g) for g in (m.group(1), m.group(2))[::1 if k == 0 else -1])
            break
    else:
        return None
    value = p * n / 100
    pt, nt, vt = _tex(p), _tex(n), _tex(value)
    top = p * n
    frames = [
        board_frame(rf"{pt}\% \text{{ of }} {nt}", "Start from this."),
        board_frame(rf"\dfrac{{{pt}}}{{{move(100)}}} \cdot {nt}", "Percent means \"out of 100\", so write the percent as a fraction over 100. \"Of\" means multiply."),
        board_frame(rf"\dfrac{{{pt} \cdot {nt}}}{{100}} = \dfrac{{{_tex(top)}}}{{100}} = {result(vt)}", "Multiply the top, then divide by 100."),
    ]
    sol = Solution(problem=problem, type="percent")
    check = parse(f"{m.group(1)}/100*{m.group(2)}" if k == 0 else f"{m.group(2)}/100*{m.group(1)}")
    sol.steps.append(make_step("percent_of", f"{pt}% of {nt} = {pt}/100 × {nt} = {fmt(value)}.", text.strip(), value,
                               bool(sp.simplify(check - value) == 0), walk=frames, title="Find the percent"))
    sol.answer, sol.answer_latex = fmt(value), vt
    if not value.is_Integer:
        sol.alt_forms = [f"As a decimal: {float(value):.6g}"]
    sol.alt_walks += _walks(p, n, value)
    return sol
