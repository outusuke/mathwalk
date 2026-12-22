"""Switch a number between fraction, decimal and percent, drawn as boards for beginners."""
from __future__ import annotations

import re

import sympy as sp

from .fraction_walks import _val
from .models import Solution, make_step
from .walkthrough import board_frame, move, result

_X = r"(\d+\s*/\s*\d+|\d*\.\d+|\d+(?:\.\d+)?\s*%)"
_FORM = re.compile(rf"^\s*(?:convert\s+)?{_X}\s+(?:as|to|into|in)\s+(?:a\s+|an\s+)?(fraction|decimal|percent|percentage)\s*$", re.I)


def _digits(v):
    """(plain, latex) for the decimal expansion of a rational, with a repeating block marked."""
    v = sp.Rational(v)
    sign = "-" if v < 0 else ""
    v = abs(v)
    whole, rem = divmod(v.p, v.q)
    seen, out = {}, []
    while rem and rem not in seen:
        seen[rem] = len(out)
        rem *= 10
        out.append(str(rem // v.q))
        rem %= v.q
    if not rem:
        tail = "".join(out)
        s = f"{whole}.{tail}" if tail else str(whole)
        return sign + s, sign + s
    i = seen[rem]
    head, rep = "".join(out[:i]), "".join(out[i:])
    return f"{sign}{whole}.{head}{rep * (3 if len(rep) == 1 else 2)}…", rf"{sign}{whole}.{head}\overline{{{rep}}}"


def _places(s: str) -> int:
    return len(s.split(".")[1]) if "." in s else 0


def convert_problem(text, problem):
    """'0.75 as a fraction', '3/8 to percent', '37.5% to decimal' ..., or None."""
    m = _FORM.match(text)
    if not m:
        return None
    raw, target = m.group(1).replace(" ", ""), m.group(2).lower()
    target = "percent" if target.startswith("percent") else target
    if raw.endswith("%"):
        src, num = "percent", raw[:-1]
        value = sp.Rational(num) / 100
    elif "/" in raw:
        src, num = "fraction", raw
        a, b = raw.split("/")
        if int(b) == 0:
            return None
        value = sp.Rational(int(a), int(b))
    else:
        src, num = "decimal", raw
        value = sp.Rational(raw)
    if src == target:
        return None
    dec_tex = _digits(value)[1]
    pct_tex = _digits(value * 100)[1]
    pct_plain = _digits(value * 100)[0]
    dec_plain = _digits(value)[0]
    g = None

    if (src, target) == ("decimal", "fraction"):
        k = _places(raw)
        top, bottom = int(sp.Rational(raw) * 10 ** k), 10 ** k
        g = sp.gcd(top, bottom)
        frames = [board_frame(rf"{raw}", "Start from this."),
                  board_frame(rf"{raw} = \dfrac{{{top}}}{{{move(bottom)}}}", f"Write the digits over 1 and as many zeros as there are decimal places ({k} gives {bottom})."),
                  ]
        frames.append(board_frame(rf"\dfrac{{{top}}}{{{bottom}}} = \dfrac{{{top} {move(rf'\div {g}')}}}{{{bottom} {move(rf'\div {g}')}}} = {result(_val(value))}", f"Divide the top and the bottom by {g} to simplify.")
                      if g > 1 else board_frame(result(_val(value)), "It cannot be simplified."))
        answer, answer_tex = str(value) if value.q != 1 else str(value.p), _val(value)
    elif (src, target) == ("fraction", "decimal"):
        a, b = raw.split("/")
        frames = [board_frame(rf"\dfrac{{{a}}}{{{b}}}", "Start from this."),
                  board_frame(rf"{a} \div {b} = {result(dec_tex)}", "A fraction is a division: the top divided by the bottom."
                              + (" The digits under the bar repeat forever." if "overline" in dec_tex else ""))]
        answer, answer_tex = dec_plain, dec_tex
    elif (src, target) == ("fraction", "percent"):
        a, b = raw.split("/")
        frames = [board_frame(rf"\dfrac{{{a}}}{{{b}}}", "Start from this."),
                  board_frame(rf"\dfrac{{{a}}}{{{b}}} \cdot {move(100)} = \dfrac{{{int(a) * 100}}}{{{b}}} = {result(pct_tex + chr(92) + chr(37))}",
                              "Multiply by 100 to turn it into a percent, then divide.")]
        answer, answer_tex = pct_plain + "%", pct_tex + r"\%"
    elif (src, target) == ("percent", "fraction"):
        k = _places(num)
        top, bottom = int(sp.Rational(num) * 10 ** k), 100 * 10 ** k
        g = sp.gcd(top, bottom)
        frames = [board_frame(rf"{num}\%", "Start from this."),
                  board_frame(rf"{num}\% = \dfrac{{{num}}}{{{move(100)}}}", "Percent means \"out of 100\".")]
        if k:
            frames.append(board_frame(rf"\dfrac{{{num}}}{{100}} = \dfrac{{{top}}}{{{move(bottom)}}}", f"Remove the decimal point by multiplying the top and the bottom by {10 ** k}."))
        frames.append(board_frame(rf"\dfrac{{{top}}}{{{bottom}}} = \dfrac{{{top} {move(rf'\div {g}')}}}{{{bottom} {move(rf'\div {g}')}}} = {result(_val(value))}", f"Divide the top and the bottom by {g} to simplify.")
                      if g > 1 else board_frame(rf"\dfrac{{{top}}}{{{bottom}}} = {result(_val(value))}", "It cannot be simplified."))
        answer, answer_tex = str(value) if value.q != 1 else str(value.p), _val(value)
    elif (src, target) == ("decimal", "percent"):
        frames = [board_frame(raw, "Start from this."),
                  board_frame(rf"{raw} \cdot {move(100)} = {result(pct_tex + chr(92) + chr(37))}", "Multiply by 100: move the decimal point two places to the right.")]
        answer, answer_tex = pct_plain + "%", pct_tex + r"\%"
    else:
        frames = [board_frame(rf"{num}\%", "Start from this."),
                  board_frame(rf"{num} \div {move(100)} = {result(dec_tex)}", "Divide by 100: move the decimal point two places to the left.")]
        answer, answer_tex = dec_plain, dec_tex

    shown = {"fraction": str(value), "decimal": dec_plain, "percent": pct_plain + "%"}[target]
    if src == "percent":
        check_ok = sp.Rational(num) / 100 == value
    elif src == "decimal":
        check_ok = sp.Rational(raw) == value
    else:
        check_ok = sp.Rational(*(int(t) for t in raw.split("/"))) == value
    sol = Solution(problem=problem, type="convert")
    sol.steps.append(make_step("convert", f"{raw} as a {target} is {shown}.", text.strip(), shown, bool(check_ok),
                               walk=frames, title=f"Change to a {target}"))
    sol.answer, sol.answer_latex = answer, answer_tex
    return sol
