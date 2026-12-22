"""'round 3.14159 to 2 decimal places': find the digit to keep and look at the next one."""
from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal

import sympy as sp

from .models import Solution, make_step
from .walkthrough import board_frame, move, result

_PLACES = {"ten": 1, "tens": 1, "hundred": 2, "hundreds": 2, "thousand": 3, "thousands": 3, "whole number": 0, "whole": 0,
           "one": 0, "unit": 0, "integer": 0, "tenth": -1, "tenths": -1, "hundredth": -2, "hundredths": -2,
           "thousandth": -3, "thousandths": -3}
_NAME = {1: "tens", 2: "hundreds", 3: "thousands", 0: "ones", -1: "tenths", -2: "hundredths", -3: "thousandths"}
_FORM = re.compile(r"^\s*round\s+(\d+(?:\.\d+)?)\s+to\s+(?:the\s+)?(?:nearest\s+)?(?:(\d+)\s+(?:decimal\s+places?|dp|d\.p\.)|(" + "|".join(sorted(_PLACES, key=len, reverse=True)) + r"))\s*$", re.I)


def _digits(raw: str, e: int):
    """(integer digits, fraction digits, index of the kept digit, index of the next digit) in one token list."""
    whole, _, frac = raw.partition(".")
    whole = whole.lstrip("0").rjust(max(e + 1, 1), "0") if e >= 0 else (whole.lstrip("0") or "0")
    frac = frac.ljust(max(-e + 1, 0), "0")
    toks = list(whole) + list(frac)
    keep = len(whole) - 1 - e if e >= 0 else len(whole) + (-e) - 1
    return whole, frac, toks, keep, keep + 1


def _tex(whole, frac, toks, keep, nxt, mark_next):
    out = []
    for i, d in enumerate(toks):
        if i == len(whole) and frac:
            out.append(".")
        if i == keep:
            d = rf"\underline{{{d}}}"
        if i == nxt and mark_next:
            d = move(d)
        out.append(d)
    return "".join(out)


def rounding_problem(text, problem):
    """Solution for 'round x to ...', or None."""
    m = _FORM.match(text)
    if not m:
        return None
    raw = m.group(0).split()[1]
    e = -int(m.group(2)) if m.group(2) else _PLACES[m.group(3).lower()]
    if e < -6:
        return None
    whole, frac, toks, keep, nxt = _digits(raw, e)
    digit, after = toks[keep], int(toks[nxt]) if nxt < len(toks) else 0
    unit = sp.Integer(10) ** e
    x = sp.Rational(raw)
    trunc = sp.floor(x / unit) * unit
    up = after >= 5
    value = trunc + unit if up else trunc
    shown = str(int(value)) if e >= 0 else format(Decimal(value.p) / Decimal(value.q), f".{-e}f")
    place = _NAME.get(e, f"10^{e}") if e >= -3 else f"{-e}th decimal place"
    plain = _tex(whole, frac, toks, keep, nxt, False)
    why = (f"The next digit is {after}. It is 5 or more, so the {digit} goes up by one." if up
           else f"The next digit is {after}. It is less than 5, so the {digit} stays.")
    frames = [
        board_frame(rf"\text{{round }} {raw} \text{{ to the {place}}}", "Start from this."),
        board_frame(plain, f"Find the {place} digit. It is the underlined {digit}: that is the digit we keep."),
        board_frame(_tex(whole, frac, toks, keep, nxt, True), why),
        board_frame(rf"{raw} \approx {result(shown)}", "Digits after the kept one are dropped" + (" (or become zeros)." if e >= 0 else ".")),
    ]
    ok = Decimal(raw).quantize(Decimal(1).scaleb(e), rounding=ROUND_HALF_UP) == Decimal(value.p) / Decimal(value.q)
    sol = Solution(problem=problem, type="rounding")
    sol.steps.append(make_step("round", f"{raw} rounded to the {place} is {shown}.", text.strip(), value, bool(ok),
                               walk=frames, title="Round the number"))
    sol.answer, sol.answer_latex = shown, shown
    return sol
