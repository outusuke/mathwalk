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


_CHANGE = (
    re.compile(rf"^\s*{_NUM}\s*%\s*(more|less)\s+than\s+{_NUM}\s*$", re.I),
    re.compile(rf"^\s*{_NUM}\s*([+-])\s*{_NUM}\s*%\s*$"),
)
_WHAT = (
    re.compile(rf"^\s*what\s+(?:percent|%)\s+(?:is|of)\s+{_NUM}\s+(?:of|in)\s+{_NUM}\s*\??\s*$", re.I),
    re.compile(rf"^\s*{_NUM}\s+is\s+what\s+(?:percent|%)\s+of\s+{_NUM}\s*\??\s*$", re.I),
)


def percent_change(text, problem):
    """'20% more than 50', '50 - 20%': add or take away a percent of a number."""
    if (m := _CHANGE[0].match(text)):
        p, n, down = sp.Rational(m.group(1)), sp.Rational(m.group(3)), m.group(2).lower() == "less"
    elif (m := _CHANGE[1].match(text)):
        n, p, down = sp.Rational(m.group(1)), sp.Rational(m.group(3)), m.group(2) == "-"
    else:
        return None
    part = p * n / 100
    value = n - part if down else n + part
    pt, nt, vt, at = _tex(p), _tex(n), _tex(value), _tex(part)
    sign, verb = ("-", "Take it away") if down else ("+", "Add it on")
    frames = [
        board_frame(rf"{nt} {sign} {pt}\%", "Start from this: the percent is a part of the number."),
        board_frame(rf"{pt}\% \text{{ of }} {nt} = \dfrac{{{pt}}}{{100}} \cdot {nt} = {move(at)}", "First find how much the percent is."),
        board_frame(rf"{nt} {sign} {at} = {result(vt)}", f"{verb}: {nt} {sign} {at} = {vt}."),
    ]
    whole = 100 - p if down else 100 + p
    one = [
        board_frame(rf"{nt} {sign} {pt}\%", "Start from this."),
        board_frame(rf"100\% {sign} {pt}\% = {move(_tex(whole) + chr(92) + chr(37))}", "The whole number is 100%, so work out the new percent."),
        board_frame(rf"{_tex(whole)}\% \text{{ of }} {nt} = {_dec(whole / 100)} \cdot {nt} = {result(vt)}", "One multiplication gives the answer."),
    ]
    sol = Solution(problem=problem, type="percent")
    check = parse(f"{_dec(n)}*(1{sign}{_dec(p)}/100)")
    sol.steps.append(make_step("percent_change", f"{nt} {sign} {pt}% = {fmt(value)}.", text.strip(), value,
                               bool(sp.simplify(check - value) == 0), walk=frames, title="Find the percent"))
    sol.answer, sol.answer_latex = fmt(value), vt
    sol.alt_walks.append({"title": "Another way: one multiplication", "frames": one})
    return sol


def percent_what(text, problem):
    """'what percent is 15 of 60': part over whole, times 100."""
    if (m := _WHAT[0].match(text)):
        a, b = m.group(1), m.group(2)
    elif (m := _WHAT[1].match(text)):
        a, b = m.group(1), m.group(2)
    else:
        return None
    a, b = sp.Rational(a), sp.Rational(b)
    if b == 0:
        return None
    value = a / b * 100
    at, bt, vt = _tex(a), _tex(b), _tex(value)
    frames = [
        board_frame(rf"\text{{what }}\% \text{{ is }} {at} \text{{ of }} {bt}", "Start from this."),
        board_frame(rf"\dfrac{{{at}}}{{{bt}}} = {move(_tex(a / b))}", "Put the part over the whole."),
        board_frame(rf"{_tex(a / b)} \cdot 100 = {result(vt + chr(92) + chr(37))}", "Multiply by 100 to turn it into a percent."),
    ]
    dec = [
        board_frame(rf"{at} \div {bt} = {move(_dec(a / b))}", "Divide the part by the whole."),
        board_frame(rf"{_dec(a / b)} \cdot 100 = {result(_dec(value) + chr(92) + chr(37))}", "Move the decimal point two places to the right."),
    ]
    sol = Solution(problem=problem, type="percent")
    check = parse(f"{m.group(1)}/{m.group(2)}*100")
    sol.steps.append(make_step("percent_what", f"{at} of {bt} = {at}/{bt} × 100 = {fmt(value)}%.", text.strip(), value,
                               bool(sp.simplify(check - value) == 0), walk=frames, title="Find the percent"))
    sol.answer, sol.answer_latex = f"{fmt(value)}%", rf"{vt}\%"
    if not value.is_Integer:
        sol.alt_forms = [f"As a decimal: {float(value):.6g}%"]
    if set(sp.factorint(int((a / b).q))) <= {2, 5}:       # a repeating decimal would show rounded
        sol.alt_walks.append({"title": "Another way: divide, then move the point", "frames": dec})
    return sol


def percent_problem(text, problem):
    """Any of the percent forms, or None."""
    return percent_of(text, problem) or percent_change(text, problem) or percent_what(text, problem)
