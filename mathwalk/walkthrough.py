"""Photomath-style paged walkthroughs ("Show how").

A walkthrough is a list of *frames*; the UI shows one frame per page with a progress bar.

    {"kind": "grid", "cells": [{"r":0,"c":3,"t":"2","k":"new"}, ...], "rules": [...],
     "bracket": {"r":1,"c":3} | None, "narrow": [col, ...], "rows": R, "cols": C,
     "caption": "...", "callout": {"text": "28 : 11 = 2", "c": 3} | None}

    {"kind": "tex", "latex": "...", "caption": "...", "callout": {"text": "-3"} | None}

Cell kinds (space separated): "" normal, "new" just written, "hl" highlighted input,
"dim", "carry" (small), "strike" (crossed out).
"""
from __future__ import annotations

import math
from fractions import Fraction

PLACES = ["ones", "tens", "hundreds", "thousands", "ten-thousands", "hundred-thousands", "millions"]
DEC_PLACES = ["tenths", "hundredths", "thousandths", "ten-thousandths", "hundred-thousandths", "millionths"]


def place(i: int) -> str:
    return PLACES[i] if i < len(PLACES) else f"10^{i}s"


def place_dp(i: int, dp: int) -> str:
    """Name of digit `i` (0 = rightmost) in a number written with `dp` decimal places."""
    if i >= dp:
        return place(i - dp)
    j = dp - 1 - i
    return DEC_PLACES[j] if j < len(DEC_PLACES) else f"10^-{dp - i}s"


def _frac(q) -> Fraction:
    return Fraction(int(q.p), int(q.q)) if hasattr(q, "p") and hasattr(q, "q") else Fraction(q)


def places_of(q):
    """Decimal places of a terminating decimal (0 for integers); None if the decimal never ends (1/3)."""
    d = _frac(q).denominator
    twos = fives = 0
    while d % 2 == 0:
        d //= 2
        twos += 1
    while d % 5 == 0:
        d //= 5
        fives += 1
    return max(twos, fives) if d == 1 else None


def dec_str(q, places: int | None = None):
    """Exact decimal text of a Rational/Fraction (25/2 -> '12.5'); None if it does not terminate.
    `places` pads with zeros (12.5, 3 -> '12.500')."""
    q = _frac(q)
    k = places_of(q)
    if k is None:
        return None
    k = max(k, places or 0)
    n = abs(q.numerator) * 10 ** k // q.denominator
    t = str(n).zfill(k + 1)
    if k:
        t = t[:-k] + "." + t[-k:]
    return ("-" if q < 0 else "") + t


def scaled_str(n: int, dp: int) -> str:
    """The integer n written with dp decimal places: (375, 2) -> '3.75', (25, 2) -> '0.25'."""
    t = str(abs(n)).zfill(dp + 1)
    return ("-" if n < 0 else "") + (t[:-dp] + "." + t[-dp:] if dp else t)


class Cols:
    """Grid column of digit i (0 = rightmost) for a number with W digits, dp of them decimals.
    A narrow column for the decimal point sits between the ones and the tenths; column 0 is for the operator."""

    def __init__(self, W: int, dp: int = 0):
        self.W, self.dp = W, dp
        self.last = W + (1 if dp else 0)
        self.dot = self.last - dp if dp else None

    def __call__(self, i: int) -> int:
        return self.last - i - (1 if (self.dp and i >= self.dp) else 0)


# --------------------------------------------------------------------------- frames
def tex_frame(latex: str, caption: str, callout: str | None = None) -> dict:
    return {"kind": "tex", "latex": latex, "caption": caption,
            "callout": {"text": callout} if callout else None}


def numline_frame(marks, intervals, caption, callout=None, focus=None) -> dict:
    """A number line. `marks`: ordered critical points [{"label": "2", "style": "open|closed|hole"}].
    `intervals`: len(marks)+1 entries [{"sign": "+"|"-"|"", "state": "plain|active|good|bad",
    "test": {"label": "0"} | None}]. Intervals in state "good" are shaded. Drawn evenly spaced, not to scale."""
    assert len(intervals) == len(marks) + 1
    return {"kind": "numline", "marks": marks, "intervals": intervals, "caption": caption,
            "callout": {"text": callout} if callout else None, "focus": focus}


def circle_frame(guide, points, caption, arc=None, turn=None, var=None, callout=None) -> dict:
    """Unit circle. `guide`: {"fn": "sin|cos|tan", "value": float, "label": "1/2"} (the line y=c, x=c, or the tangent
    line x=1 with the ray to height c). `points`: [{"angle": radians, "label": "π/6", "state": "plain|new"}].
    `arc`: {"to": radians, "label": "π/6"} drawn from the positive x-axis. `turn`: "2π" | "π" draws a full-turn arrow
    labelled "+ 2πn" / "+ πn". `var`: text such as "θ = 2x" shown in the corner."""
    return {"kind": "circle", "guide": guide, "points": points, "arc": arc, "turn": turn, "var": var,
            "caption": caption, "callout": {"text": callout} if callout else None}


def _cls(name: str, s: str) -> str:
    return rf"\htmlClass{{{name}}}{{{s}}}"


def strike(s: str) -> str:
    """LaTeX of `s` crossed out in red."""
    return _cls("bd-cancel", rf"\cancel{{{s}}}")


def paren(latex: str, needed: bool = True) -> str:
    return rf"\left({latex}\right)" if needed else latex


def move(s: str) -> str:
    """LaTeX of `s` in the red of a board move."""
    return _cls("bd-op", s)


def result(s: str) -> str:
    """LaTeX of `s` in the green of a board result."""
    return _cls("bd-res", s)


def board_frame(latex: str, caption: str, margin: str = "") -> dict:
    f = {**tex_frame(latex, caption), "board": True}
    if margin:
        f["margin"] = margin
    return f


def check_board(lines, ok: bool, first: str, done: str, margin: str = "") -> list[dict]:
    """Board for putting an answer back in: `lines` are (left, right) LaTeX pairs, the last one gets the tick."""
    tick = result(r"\checkmark") if ok else move(r"\times")
    out = []
    for i, (l, r) in enumerate(lines):
        last = i == len(lines) - 1
        out.append(board_frame(rf"{l} = {r} \;{{{tick}}}" if last else f"{l} = {r}",
                               done if last else first if not i else "Work out each side.", margin if not i else ""))
    return out


def balance_walk(before, left, right, op, k, after_l, after_r, explain, done, rel="=", rel_after=None,
                 green="", struck=None, calc=None, margin="") -> list[dict]:
    """Blackboard pages for 'do the same to both sides': the move in red under both sides, what cancels
    crossed out, then the new side(s) in green. `green` is "l", "r" or "lr". `struck` is the LaTeX of the
    cancelling page, `calc` extra frames for the pager only, `margin` a short side sum shown beside the board line,
    `rel_after` a flipped inequality sign. The tex frames carry "board": True so the web page can stack them."""
    def both(r):
        if op in "+-":
            m = _cls("bd-op", rf"{op}\,{k}")
            return rf"{left} {m} {r} {right} {m}"
        m = _cls("bd-op", k)
        if op == "*":
            return rf"{m}\cdot\left({left}\right) {r} {m}\cdot\left({right}\right)"
        return rf"\dfrac{{{left}}}{{{m}}} {r} \dfrac{{{right}}}{{{m}}}"

    frames = [tex_frame(before, explain), tex_frame(both(rel), "Do the same to both sides so the equation stays balanced.")]
    if rel_after and rel_after != rel:
        frames.append(tex_frame(both(_cls("bd-op", rel_after)), "Dividing by a negative number flips the inequality sign."))
    if struck:
        frames.append(tex_frame(struck, "Cross out what cancels."))
    if margin:
        frames[-1]["margin"] = margin
    mark = lambda t, on: _cls("bd-res", t) if on else t
    last = tex_frame(rf"{mark(after_l, 'l' in green)} {rel_after or rel} {mark(after_r, 'r' in green)}", done)
    for f in (*frames, last):
        f["board"] = True
    return [*frames, *(calc or []), last]


class Board:
    """A grid of digits that is built up one frame at a time."""

    def __init__(self):
        self.cells: dict = {}
        self.fresh: set = set()
        self.rules: list = []
        self.bracket = None
        self.narrow: set = set()
        self.frames: list = []

    def put(self, r, c, t, k="", fresh=True):
        self.cells[(r, c)] = {"t": t, "k": k}
        if fresh:
            self.fresh.add((r, c))

    def put_right(self, r, c_end, text, k=""):
        out = []
        for i, ch in enumerate(reversed(text)):
            self.put(r, c_end - i, ch, k)
            out.append((r, c_end - i))
        return out[::-1]

    def put_num(self, r, cols, text, k="", only=None):
        """Write the digit string `text` right-aligned using the column map `cols`; `only` = digit indices to write."""
        for i, ch in enumerate(reversed(text)):
            if only is None or i in only:
                self.put(r, cols(i), ch, k)

    def erase(self, r, c):
        self.cells.pop((r, c), None)
        self.fresh.discard((r, c))

    def set_kind(self, r, c, k):
        if (r, c) in self.cells:
            self.cells[(r, c)]["k"] = k

    def snap(self, caption, hl=(), callout=None):
        hl = set(hl)
        cells = []
        for (r, c), v in sorted(self.cells.items()):
            ks = v["k"].split()
            if (r, c) in self.fresh:
                ks.append("new")
            elif (r, c) in hl:
                ks.append("hl")
            cells.append({"r": r, "c": c, "t": v["t"], "k": " ".join(ks)})
        cols = max([c["c"] for c in cells] + [x["c1"] for x in self.rules] + [callout["c"] if callout else 0]) + 1
        self.frames.append({
            "kind": "grid", "cells": cells, "rules": [dict(x) for x in self.rules],
            "bracket": dict(self.bracket) if self.bracket else None, "narrow": sorted(self.narrow),
            "rows": max(c["r"] for c in cells) + 1, "cols": cols, "caption": caption,
            "callout": dict(callout) if callout else None})
        self.fresh = set()


# --------------------------------------------------------------------------- long division
def long_division(a: int, b: int, max_dec: int = 6) -> dict:
    """Long division a : b (a >= 0, b >= 2), continuing into decimals until the remainder is 0,
    repeats, or max_dec digits were produced.

    Returns {"frames", "plain", "latex", "value": Fraction, "exact": bool, "capped": bool}.
    """
    digs, n, L = str(a), len(str(a)), len(str(b))
    d0 = L + 1
    B = Board()
    div_cells = {(1, i) for i in range(L)}
    for i, ch in enumerate(str(b)):
        B.put(1, i, ch, fresh=False)
    for i, ch in enumerate(digs):
        B.put(1, d0 + i, ch, fresh=False)
    B.bracket = {"r": 1, "c": d0}
    top = {"r": 1, "c0": d0, "c1": d0 + n - 1, "side": "top"}
    B.rules.append(top)

    m = next((k for k in range(1, n + 1) if int(digs[:k]) >= b), n)
    cur, col, nxt, row = int(digs[:m]), d0 + m - 1, m, 1
    partial = [(1, d0 + i) for i in range(m)]
    in_dec, qdec, seen, first = False, [], {}, True
    rep_from, capped, last_rem = None, False, 0
    int_end, rem_frame = None, None

    while True:
        q, rem = divmod(cur, b)
        if in_dec:
            qdec.append(q)
        if first:
            cap = (f"Start from the left by dividing the smallest number that can be divided by {b}"
                   if cur >= b else f"{a} is smaller than {b}, so it fits 0 times: write 0 in the quotient")
        elif q == 0:
            cap = f"{cur} is smaller than {b}, so it fits 0 times: write 0 in the quotient"
        else:
            cap = f"Divide {cur} by {b}"
        first = False
        # page 1: explain the division (digits used are highlighted, the answer is not written yet)
        B.snap(cap, hl=set(partial) | div_cells, callout={"text": f"{cur} : {b} = {q}", "c": col})
        # page 2: write the digit in the answer line; a dotted line joins it to the result in the callout
        B.put(0, col, str(q), "res", fresh=False)
        B.snap("Write the result in the answer line",
               callout={"text": f"{cur} : {b} = {q}", "c": col, "res": str(q), "link": {"r": 0, "c": col}})
        B.set_kind(0, col, "")

        if q == 0:
            old_cells = partial
        else:
            prod, prow = q * b, row + 1
            pcells = B.put_right(prow, col, str(prod))
            B.rules.append({"r": prow, "c0": col - len(str(prod)) + 1, "c1": col, "side": "bottom"})
            rrow = prow + 1
            old_cells = B.put_right(rrow, col, str(rem))
            # one page for "multiply, then subtract" (two pages per digit were too slow to click through)
            B.snap(f"Multiply {q} × {b} = {prod}, write it under {cur} and subtract: {cur} − {prod} = {rem}",
                   hl=set(partial) | set(pcells) | {(0, col)} | div_cells,
                   callout={"text": f"{cur} − {q} × {b} = {rem}", "c": col})
            row = rrow
        last_rem = rem

        # ---- is there anything left to do?
        if nxt >= n:
            if rem == 0:
                break
            if in_dec:
                if rem in seen:
                    rep_from = seen[rem]
                    break
                if len(qdec) >= max_dec:
                    capped = True
                    break
            seen[rem] = len(qdec)
            if not in_dec and int_end is None:      # whole-number part finished with a remainder: beginner stopping point
                int_end = len(B.frames)
                B.snap(f"There are no more digits to bring down: {a} : {b} = {a // b} remainder {rem}",
                       hl={(0, c["c"]) for c in B.frames[-1]["cells"] if c["r"] == 0} | {(row, c) for c in range(0)})
                rem_frame = B.frames.pop()

        # ---- bring down the next digit (or a zero after a decimal point)
        if nxt < n:
            dig, bcol, src = int(digs[nxt]), d0 + nxt, {(1, d0 + nxt)}
            cap, nxt = f"Bring down the next digit, {dig}", nxt + 1
        else:
            if not in_dec:
                in_dec = True
                dp = d0 + n
                B.narrow.add(dp)
                B.put(0, dp, ".")
                B.put(1, dp, ".")
                dp_note = f"No digits are left: write a decimal point after {a} and in the answer, then bring down a zero"
            dig, bcol = 0, d0 + n + 1 + len(qdec)
            B.put(1, bcol, "0", "dim")
            top["c1"] = bcol
            src = {(1, bcol), (0, dp), (1, dp)}
            cap = dp_note if not qdec else "Bring down another zero"
        if rem == 0:
            for rc in old_cells:
                B.erase(*rc)
            keep = []
        else:
            keep = old_cells
        B.put(row, bcol, str(dig))
        partial = keep + [(row, bcol)]
        B.snap(cap, hl=src)
        cur, col = rem * 10 + dig, bcol

    # ---- result
    qint = a // b
    if rep_from is not None:
        nonrep, period = "".join(map(str, qdec[:rep_from])), "".join(map(str, qdec[rep_from:]))
        plain = f"{qint}.{nonrep}({period})"
        latex = rf"{qint}.{nonrep}\overline{{{period}}}"
        k, p = len(nonrep), len(period)
        value = Fraction(qint) + (Fraction(int(nonrep or 0), 10 ** k) if k else 0) \
            + Fraction(int(period), (10 ** p - 1) * 10 ** k)
        cap = (f"The remainder {last_rem} appeared before, so the digits {period} repeat forever: "
               f"{a} : {b} = {plain}")
    else:
        dec = "".join(map(str, qdec))
        plain = f"{qint}.{dec}" if dec else str(qint)
        value = Fraction(plain)
        if capped:
            plain, latex = plain + "…", plain + r"\ldots"
            cap = f"We stop here: {a} : {b} ≈ {plain} (the digits would go on)"
        else:
            latex = plain
            cap = (f"The remainder is 0, so we are done: {a} : {b} = {plain}" if dec or True else "")
    B.snap(cap, hl={(0, c["c"]) for c in B.frames[-1]["cells"] if c["r"] == 0}, callout=None)
    B.frames[0]["no_intro"] = True          # Photomath opens straight on the division
    return {"frames": B.frames, "plain": plain, "latex": latex, "value": value,
            "exact": not capped, "capped": capped,
            "int_end": int_end, "rem_frame": rem_frame}


# --------------------------------------------------------------------------- column addition
def _write_aligned(B, cols, rows_text, orig_dp, dp, first_caption, zeros_caption):
    """Write numbers (digit strings, already padded to dp places) aligned on the decimal point. When some numbers had fewer
    decimals, the first page shows them as typed and a second page fills the empty places with zeros."""
    pad = [dp - o for o in orig_dp]
    for r, (text, p) in enumerate(zip(rows_text, pad), 1):
        B.put_num(r, cols, text, only=set(range(p, len(text))))
        if dp:
            B.put(r, cols.dot, ".")
    B.fresh.clear()
    B.snap(first_caption)
    if any(pad):
        for r, (text, p) in enumerate(zip(rows_text, pad), 1):
            B.put_num(r, cols, text, only=set(range(p)))
        B.snap(zeros_caption)


def column_add(nums: list[int], note: str = "", dp: int = 0, orig_dp: list[int] | None = None) -> list[dict]:
    """Add whole numbers in columns. With dp > 0 the numbers are the decimals scaled by 10^dp (1.5 + 2.25 -> 150, 225, dp=2)
    and a narrow column holds the decimal point."""
    nums = [int(n) for n in nums]
    k, total = len(nums), sum(nums)
    texts = [str(n).zfill(dp + 1) if dp else str(n) for n in nums]
    W = max(len(str(total)), dp + 1) if dp else len(str(total))
    cols = Cols(W, dp)
    B = Board()
    if dp:
        B.narrow.add(cols.dot)
    for r, t in enumerate(texts, 1):
        if not dp:
            B.put_right(r, W, t)
    B.put(k, 0, "+")
    B.rules.append({"r": k, "c0": 0, "c1": cols.last, "side": "bottom"})
    if dp:
        _write_aligned(B, cols, texts, orig_dp or [dp] * k, dp,
                       "Write the numbers one under the other so that the decimal points line up",
                       "Add zeros at the end so that every number has the same number of decimal places")
    else:
        B.fresh.clear()
        B.snap("Write the numbers one under the other, lined up by place value (ones under ones)")
    carry = 0
    for i in range(W):
        col = cols(i)
        digits = [(r, int(t[-1 - i])) for r, t in enumerate(texts, 1) if len(t) > i]
        if not digits:
            if carry:
                B.put(k + 1, col, str(carry))
                B.snap(f"Bring down the carry, {carry}", hl={(0, col)})
                carry = 0
            continue
        expr = " + ".join(str(d) for _, d in digits) + (f" + {carry}" if carry else "")
        s = sum(d for _, d in digits) + carry
        w, cout = s % 10, s // 10
        hl = {(r, col) for r, _ in digits} | ({(0, col)} if carry else set())
        B.put(k + 1, col, str(w))
        if cout:
            B.put(0, cols(i + 1) if i + 1 < W else col - 1, str(cout), "carry")
        cap = f"Add the {place_dp(i, dp)}: {expr} = {s}" + (f". Write {w} and carry {cout}" if cout else f". Write {w}")
        B.snap(cap, hl=hl, callout={"text": f"{expr} = {s}", "c": col})
        carry = cout
        if dp and i == dp - 1:
            B.put(k + 1, cols.dot, ".")
            B.snap("Write the decimal point in the answer, straight under the other decimal points",
                   hl={(r, cols.dot) for r in range(1, k + 1)})
    B.snap(f"The sum is {scaled_str(total, dp)}." + (f" {note}" if note else ""),
           hl={(k + 1, c) for c in range(1, cols.last + 1)})
    return B.frames


# --------------------------------------------------------------------------- column subtraction
def column_sub(a: int, b: int, note: str = "", dp: int = 0, orig_dp: list[int] | None = None, neg: bool = False) -> list[dict]:
    """a - b with a > b >= 0. With dp > 0 both are decimals scaled by 10^dp (12.3 - 4.56 -> 1230, 456, dp=2)."""
    res = a - b
    ta, tb = (str(a).zfill(dp + 1), str(b).zfill(dp + 1)) if dp else (str(a), str(b))
    W = max(len(ta), len(tb))
    cols = Cols(W, dp)
    B = Board()
    if dp:
        B.narrow.add(cols.dot)
    B.put(2, 0, "−")
    B.rules.append({"r": 2, "c0": 0, "c1": cols.last, "side": "bottom"})
    if dp:
        _write_aligned(B, cols, [ta, tb], orig_dp or [dp, dp], dp,
                       "Write the bigger number on top and the smaller one under it so that the decimal points line up",
                       "Add zeros at the end so that both numbers have the same number of decimal places")
    else:
        B.put_right(1, W, ta)
        B.put_right(2, W, tb)
        B.fresh.clear()
        B.snap("Write the bigger number on top, the smaller one under it, lined up by place value")
    ad, bd = [int(c) for c in reversed(ta)], [int(c) for c in reversed(tb)]
    eff = ad[:]
    for i in range(max(len(str(res)), dp + 1) if dp else len(str(res))):
        col, bot = cols(i), (bd[i] if i < len(bd) else 0)
        top = eff[i]
        if top < bot:
            j = next(j for j in range(i + 1, len(eff)) if eff[j] > 0)
            eff[j] -= 1
            for kk in range(i + 1, j):
                eff[kk] += 9
            eff[i] += 10
            for kk in range(i, j + 1):
                B.put(0, cols(kk), str(eff[kk]), "carry")
                B.set_kind(1, cols(kk), "strike")
            if j == i + 1:
                cap = (f"{top} is smaller than {bot}, so borrow 1 from the {place_dp(j, dp)}: "
                       f"the {place_dp(i, dp)} digit becomes {eff[i]} and the {place_dp(j, dp)} digit drops to {eff[j]}")
            else:
                cap = (f"{top} is smaller than {bot}, so borrow from the next non-zero digit, the {place_dp(j, dp)}: "
                       f"it drops to {eff[j]}, the zeros in between become 9, and the {place_dp(i, dp)} digit becomes {eff[i]}")
            B.snap(cap, hl={(0, cols(j)), (2, col)})
            top = eff[i]
        d = top - bot
        B.put(3, col, str(d))
        src = (0, col) if (0, col) in B.cells else (1, col)
        hl = {src} | ({(2, col)} if i < len(bd) else set())
        B.snap(f"Subtract the {place_dp(i, dp)}: {top} − {bot} = {d}", hl=hl, callout={"text": f"{top} − {bot} = {d}", "c": col})
        if dp and i == dp - 1:
            B.put(3, cols.dot, ".")
            B.snap("Write the decimal point in the answer, straight under the other decimal points",
                   hl={(r, cols.dot) for r in (1, 2)})
    n_dig = max(len(str(res)), dp + 1) if dp else len(str(res))
    if neg:                                  # the answer is negative: write the minus sign in front of the result
        B.put(3, cols(n_dig - 1) - 1, "−")
    B.snap(f"The difference is {scaled_str(res, dp)}." + (f" {note}" if note else ""),
           hl={(3, c) for c in range(cols(n_dig - 1) - (1 if neg else 0), cols.last + 1)})
    return B.frames


# --------------------------------------------------------------------------- column multiplication
def column_mul(a: int, b: int, note: str = "") -> list[dict]:
    top, bot = (a, b) if a >= b else (b, a)
    res, W = top * bot, len(str(top * bot))
    td, bd = [int(c) for c in reversed(str(top))], [int(c) for c in reversed(str(bot))]
    if len(td) * len(bd) > 24:
        return []
    B = Board()
    B.put_right(1, W, str(top))
    B.put_right(2, W, str(bot))
    B.put(2, 0, "×")
    B.rules.append({"r": 2, "c0": 0, "c1": W, "side": "bottom"})
    B.fresh.clear()
    B.snap(f"Write {top} on top and {bot} under it, lined up by place value")
    prow, pvs, prows = 2, [], []
    for j, d in enumerate(bd):
        if d == 0:
            continue
        prow += 1
        prows.append(prow)
        pvs.append(d * top * 10 ** j)
        for c in range(W + 1):
            B.erase(0, c)
        for z in range(j):
            B.put(prow, W - z, "0", "dim")
        carry = 0
        for i, t in enumerate(td):
            col, prod = W - j - i, d * t + carry
            last = i == len(td) - 1
            w, cout = prod % 10, prod // 10
            hl = {(1, W - i), (2, W - j)} | ({(0, W - i)} if carry else set())
            expr = f"{d} × {t}" + (f" + {carry}" if carry else "")
            if last:
                B.put_right(prow, col, str(prod))
                cap = f"Multiply the {place(j)} digit {d} by {t}" + (f" and add the carry {carry}" if carry else "") \
                      + f": {expr} = {prod}. Write {prod}"
                carry = 0
            else:
                B.put(prow, col, str(w))
                if cout:
                    B.put(0, W - i - 1, str(cout), "carry")
                cap = f"Multiply the {place(j)} digit {d} by {t}" + (f" and add the carry {carry}" if carry else "") \
                      + f": {expr} = {prod}. Write {w}" + (f" and carry {cout}" if cout else "")
                carry = cout
            B.snap(cap, hl=hl, callout={"text": f"{expr} = {prod}", "c": col})
    if len(pvs) >= 2:
        for c in range(W + 1):
            B.erase(0, c)
        B.rules.append({"r": prow, "c0": 0, "c1": W, "side": "bottom"})
        B.put_right(prow + 1, W, str(res))
        B.snap(f"Add the partial products: {' + '.join(map(str, pvs))} = {res}",
               hl={(r, c) for r in prows for c in range(1, W + 1)}, callout={"text": f"= {res}", "c": W})
        res_row = prow + 1
    else:
        res_row = prows[0]
    B.snap(f"{a} × {b} = {res}." + (f" {note}" if note else ""),
           hl={(res_row, c) for c in range(W - len(str(res)) + 1, W + 1)})
    return B.frames


# --------------------------------------------------------------------------- decimals: multiply / divide, signs
def _opening(frame: dict) -> dict:
    """Mark a tex frame as the first page of a visual walk: no extra intro page, but the standard outro is added."""
    frame["no_intro"] = frame["wrap"] = True
    return frame


def sign_frame(left: str, right: str, op: str, negative: bool, what: str) -> dict:
    """Opening page for an operation on numbers with signs: say what the sign of the result is, then drop the signs.
    `left`/`right` are the LaTeX of the signed numbers, `op` a LaTeX operator, `what` 'product' or 'quotient'."""
    if negative:
        cap = f"The numbers have different signs, so the {what} is negative. First work with the numbers without their signs"
    else:
        cap = f"The numbers have the same sign, so the {what} is positive. First work with the numbers without their signs"
    lt, rt = left.lstrip("-"), right.lstrip("-")
    return _opening(tex_frame(rf"\left({left}\right) {op}\left({right}\right) \;\to\; \htmlClass{{hl-new}}{{{lt}}} {op}\htmlClass{{hl-new}}{{{rt}}}", cap))


def _noun(n: int) -> str:
    return "place" if n == 1 else "places"


def _pl(n: int) -> str:
    return f"{n} {_noun(n)}"


def decimal_mul(a, b, note: str = "") -> list[dict]:
    """a x b for terminating decimals: multiply the whole numbers (columns), then count the decimal places."""
    a, b = _frac(a), _frac(b)
    ka, kb = places_of(a), places_of(b)
    sa, sb = dec_str(abs(a)), dec_str(abs(b))
    ia, ib = int(abs(a) * 10 ** ka), int(abs(b) * 10 ** kb)
    prod, k = ia * ib, ka + kb
    res = dec_str(abs(a * b))
    frames = []
    if a < 0 or b < 0:
        frames.append(sign_frame(dec_str(a), dec_str(b), r"\times ", (a < 0) != (b < 0), "product"))
    frames.append(tex_frame(rf"{sa} \times {sb} \;\to\; \htmlClass{{hl-new}}{{{ia}}} \times \htmlClass{{hl-new}}{{{ib}}}",
                            f"Ignore the decimal points for now and multiply the whole numbers: {ia} × {ib}"))
    if not frames[0].get("no_intro"):
        _opening(frames[0])
    cm = column_mul(ia, ib) if (ia >= 10 or ib >= 10) and ia and ib else []
    frames += cm or [tex_frame(rf"{ia} \times {ib} = {prod}", f"{ia} × {ib} = {prod}")]
    if k:
        frames.append(tex_frame(rf"\underbrace{{{sa}}}_{{{ka}\text{{ {_noun(ka)}}}}} \times \underbrace{{{sb}}}_{{{kb}\text{{ {_noun(kb)}}}}}"
                                rf" \;\Rightarrow\; {ka} + {kb} = \htmlClass{{hl-new}}{{{k}}}\text{{ {_noun(k)}}}",
                                f"Count the decimal places in the two numbers: {ka} + {kb} = {k}, so the answer has {_pl(k)} after the decimal point"))
        padded = str(prod).zfill(k + 1)
        pointed = padded[:-k] + "." + padded[-k:]
        tail = rf" = {res}" if pointed != res else ""
        cap = f"Starting from the right, count {k} places in {prod} and put the decimal point there: {pointed}"
        if pointed != res:
            cap += f". The zeros at the end can be dropped: {res}"
        frames.append(tex_frame(rf"{prod} \;\Rightarrow\; \htmlClass{{hl-new}}{{{pointed}}}{tail}", cap))
    out = f"-{res}" if (a * b) < 0 else res
    frames.append(tex_frame(rf"{dec_str(a)} \times {dec_str(b)} = {out}",
                            f"{dec_str(a)} × {dec_str(b)} = {out}." + (f" {note}" if note else "")))
    return frames


def decimal_div(a, b, note: str = "") -> list[dict]:
    """a : b for terminating decimals: move the decimal point in both numbers until both are whole, then long division."""
    a, b = _frac(a), _frac(b)
    ka, kb = places_of(a), places_of(b)
    m = max(ka, kb)
    sa, sb = dec_str(abs(a)), dec_str(abs(b))
    A, B_ = int(abs(a) * 10 ** m), int(abs(b) * 10 ** m)
    frames = []
    if a < 0 or b < 0:
        frames.append(sign_frame(dec_str(a), dec_str(b), r"\div ", (a < 0) != (b < 0), "quotient"))
    shift = tex_frame(rf"{sa} \div {sb} \;\to\; \htmlClass{{hl-new}}{{{A}}} \div \htmlClass{{hl-new}}{{{B_}}}",
                      f"Move the decimal point {m} place{'s' if m != 1 else ''} to the right in both numbers "
                      f"(multiply both by {10 ** m}) so that both become whole numbers: {A} : {B_}")
    frames.append(shift if frames else _opening(shift))
    if A and B_ >= 2:
        frames += long_division(A, B_)["frames"]
    elif A:
        frames.append(tex_frame(rf"{A} \div 1 = {A}", f"Dividing by 1 changes nothing: {A} : 1 = {A}"))
    q = abs(a / b)
    out = dec_str(q) or f"{q.numerator}/{q.denominator}"
    if a * b < 0:
        out = "-" + out
    frames.append(tex_frame(rf"{dec_str(a)} \div {dec_str(b)} = {out}", f"{dec_str(a)} : {dec_str(b)} = {out}." + (f" {note}" if note else "")))
    return frames


# --------------------------------------------------------------------------- fractions (bars)
def fracbar_frame(rows, caption, callout=None) -> dict:
    """Fraction bars. `rows`: [{\"label\": \"1/2\", \"q\": 2, \"segs\": [{\"n\": 1, \"c\": \"a|b|x\"}], \"sign\": \"+\"|\"-\"|\"=\"|\"\"}]
    Each row is cut into pieces of 1/q; segs are shaded runs of pieces (a = first colour, b = second, x = taken away)."""
    return {"kind": "fracbar", "rows": rows, "caption": caption, "callout": {"text": callout} if callout else None, "wrap": True}


def fracarea_frame(q1, q2, p1, p2, caption, callout=None) -> dict:
    """Area model for p1/q1 × p2/q2: a square cut into q1 columns and q2 rows; shaded columns / rows / their overlap."""
    return {"kind": "fracarea", "q1": q1, "q2": q2, "p1": p1, "p2": p2, "caption": caption,
            "callout": {"text": callout} if callout else None, "wrap": True}


def fraction_addsub(a, b) -> list[dict] | None:
    """a + b as bars (b may be negative). Only for two proper-or-improper fractions where a > 0 and the result is > 0;
    returns None when the bars would not make sense."""
    a, b = _frac(a), _frac(b)
    if a <= 0 or b == 0 or a.denominator == 1 or b.denominator == 1 or a + b <= 0 or a + b > 2 or a > 2 or abs(b) > 2:
        return None
    sub_ = b < 0
    if sub_ and abs(b) > a:
        return None
    qa, qb, pa, pb = a.denominator, b.denominator, a.numerator, abs(b.numerator)
    L = math.lcm(qa, qb)
    if L > 12:                      # pieces would be too small to read
        return None
    na, nb = pa * (L // qa), pb * (L // qb)
    op = "−" if sub_ else "+"
    sw = "take away" if sub_ else "add"
    row = lambda p, q, c, sign="": {"label": f"{p}/{q}", "q": q, "segs": [{"n": p, "c": c}], "sign": sign}
    out = []
    if qa != qb:
        out.append(fracbar_frame([row(pa, qa, "a"), row(pb, qb, "b", op)],
                                 f"The pieces are different sizes ({qa}ths and {qb}ths), so we cannot {sw} them yet",
                                 f"{pa}/{qa} {op} {pb}/{qb}"))
        out.append(fracbar_frame([row(na, L, "a"), row(nb, L, "b", op)],
                                 f"Cut both into pieces of the same size: the least common denominator of {qa} and {qb} is {L}",
                                 f"{pa}/{qa} = {na}/{L}  ·  {pb}/{qb} = {nb}/{L}"))
    tot = na - nb if sub_ else na + nb
    segs = [{"n": na - nb, "c": "a"}, {"n": nb, "c": "x"}] if sub_ else [{"n": na, "c": "a"}, {"n": nb, "c": "b"}]
    out.append(fracbar_frame([row(na, L, "a"), row(nb, L, "b", op),
                              {"label": f"{tot}/{L}", "q": L, "segs": segs, "sign": "="}],
                             f"Same size pieces, so {sw} the numerators and keep the denominator {L}",
                             f"{na} {op} {nb} = {tot}  →  {tot}/{L}"))
    g = math.gcd(tot, L)
    if g > 1:
        t2, L2 = tot // g, L // g
        out.append(fracbar_frame([{"label": f"{tot}/{L}", "q": L, "segs": [{"n": tot, "c": "a"}], "sign": ""},
                                  {"label": f"{t2}/{L2}", "q": L2, "segs": [{"n": t2, "c": "a"}], "sign": "="}],
                                 f"Both bars are the same length: divide top and bottom by {g} to use bigger pieces",
                                 f"{tot}/{L} = {t2}/{L2}"))
    return out


def fraction_mul(a, b) -> list[dict] | None:
    """a × b for two proper fractions as an area model (a unit square)."""
    a, b = _frac(a), _frac(b)
    if not (0 < a < 1 and 0 < b < 1):
        return None
    q1, q2, p1, p2 = a.denominator, b.denominator, a.numerator, b.numerator
    N, D = p1 * p2, q1 * q2
    out = [fracarea_frame(q1, q2, p1, 0, f"Cut a square into {q1} columns and shade {p1} of them: that is {p1}/{q1}", f"{p1}/{q1}"),
           fracarea_frame(q1, q2, p1, p2, f"Now cut it into {q2} rows and take {p2} of them: we want {p2}/{q2} of the shaded part",
                          f"{p2}/{q2} of {p1}/{q1}"),
           fracarea_frame(q1, q2, p1, p2, f"The overlap is {p1} × {p2} = {N} small pieces out of {q1} × {q2} = {D}",
                          f"{p1}×{p2} / {q1}×{q2} = {N}/{D}")]
    out[2]["focus"] = True
    g = math.gcd(N, D)
    if g > 1:
        out.append(fracarea_frame(q1, q2, p1, p2, f"Divide top and bottom by {g}: {N}/{D} = {N // g}/{D // g}", f"{N}/{D} = {N // g}/{D // g}"))
        out[-1]["focus"] = True
    return out


# --------------------------------------------------------------------------- generic pager
RULE_TITLES = {
    "add": "Add the numbers", "multiply": "Multiply the numbers", "divide": "Divide the numbers",
    "power": "Evaluate the power", "factorial": "Evaluate the factorial",
    "expand": "Expand the brackets", "distribute": "Distribute", "rationalize": "Rationalize the denominator", "long_division": "Divide the numbers",
    "subtract_constant": "Subtract from both sides", "subtract_variable_term": "Move the x terms",
    "divide_both_sides": "Divide both sides", "clear_fractions": "Clear the fractions",
    "simplify_sides": "Simplify both sides", "check": "Check the answer", "simplify_radical": "Simplify the root", "lhopital": "L'Hôpital's rule",
    "indeterminate_form": "Indeterminate form", "factor_and_cancel": "Factor and cancel",
    "pq_formula": "PQ formula", "pq_radicand": "Number under the root", "move_constant": "Move the constant",
    "complete_square": "Complete the square", "perfect_square": "Write as a square", "square_root": "Take the square root",
    "solve_for_x": "Solve for x",
}


def title_for(rule: str, explain: str) -> str:
    if rule in RULE_TITLES:
        return RULE_TITLES[rule]
    t = rule.replace("_", " ").strip().capitalize()
    return t or explain[:40]


def default_walk(explain, before_latex, after_latex, before_hl="", after_hl="", substeps=None) -> list[dict]:
    """Every step gets a pager: the reason, each sub-step, then the result."""
    frames = [tex_frame(before_hl or before_latex, explain)]
    last = before_latex
    for s in substeps or []:
        last = s.get("latex") or last
        frames.append(tex_frame(last, s["text"]))
    frames.append(tex_frame(after_hl or after_latex, "So we get:"))
    return frames


def wrap_specialized(frames, explain, before_latex, after_latex, before_hl="", after_hl="") -> list[dict]:
    """Intro frame (where we are in the problem) + visual frames + outro (put the result back)."""
    intro = [] if frames and frames[0].get("no_intro") else [tex_frame(before_hl or before_latex, explain)]
    return [*intro, *frames, tex_frame(after_hl or after_latex, "So we get:")]


# --------------------------------------------------------------------------- dev helper
def ascii_frame(f: dict) -> str:
    """Rough text rendering of a frame (CLI --walk and debugging)."""
    if f["kind"] == "tex":
        return f"[{f['latex']}]\n  {f['caption']}"
    if f["kind"] == "fracbar":
        lines = []
        for r in f["rows"]:
            cells = "".join({"a": "A", "b": "B", "x": "x"}[sg["c"]] * sg["n"] for sg in r["segs"]).ljust(r["q"], ".")
            lines.append(f"{r['sign'] or ' '} {r['label']:>6} |{cells}|")
        return "\n".join(lines) + (f"\n  ⟦ {f['callout']['text']} ⟧" if f["callout"] else "") + f"\n  {f['caption']}"
    if f["kind"] == "fracarea":
        return f"[area {f['q1']}x{f['q2']}: {f['p1']} cols, {f['p2']} rows]" + (f"\n  ⟦ {f['callout']['text']} ⟧" if f["callout"] else "") + f"\n  {f['caption']}"
    if f["kind"] == "circle":
        g = f["guide"]
        pts = ", ".join(f"{p['label']} ({int(round(__import__('math').degrees(p['angle'])))}°)" for p in f["points"]) or "none yet"
        out = f"( unit circle: {g['fn']} = {g['label']}; points: {pts}"
        out += f"; turn {f['turn']}" if f["turn"] else ""
        out += " )"
        if f["callout"]:
            out += f"\n  ⟦ {f['callout']['text']} ⟧"
        return out + f"\n  {f['caption']}"
    if f["kind"] == "numline":
        sym = {"open": "o", "closed": "●", "hole": "o"}
        shade = {"good": "=", "bad": "-", "active": "~", "plain": "-"}
        line, labs, sig = "", "", ""
        for i, iv in enumerate(f["intervals"]):
            seg = shade.get(iv["state"], "-") * 9
            line += seg
            sig += (iv.get("sign") or " ").center(9)
            labs += " " * 9
            if iv.get("test"):
                labs = labs[:-5] + "(" + iv["test"]["label"] + ")"
                labs = labs.ljust(len(line))
            if i < len(f["marks"]):
                m = f["marks"][i]
                line += sym[m["style"]]
                sig += " "
                labs += m["label"].ljust(1)
        out = f"{sig}\n<{line}>\n{labs}"
        if f["callout"]:
            out += f"\n  ⟦ {f['callout']['text']} ⟧"
        return out + f"\n  {f['caption']}"
    grid = [[" "] * (f["cols"] + 1) for _ in range(f["rows"])]
    for c in f["cells"]:
        t = c["t"]
        if "hl" in c["k"].split():
            t = {"0": "⁰"}.get(t, t)
        grid[c["r"]][c["c"]] = t
    lines = ["".join(r).rstrip() for r in grid]
    for x in f["rules"]:
        ln = list(lines[x["r"]].ljust(x["c1"] + 1))
        under = x["side"] == "bottom"
        rule = "".join("‾" if not under else "_" for _ in range(x["c0"], x["c1"] + 1))
        if under:
            lines[x["r"]] = "".join(ln)
            lines.insert(x["r"] + 1, " " * x["c0"] + rule)
        else:
            lines.insert(x["r"], " " * x["c0"] + rule)
    out = "\n".join(lines)
    if f["callout"]:
        out += f"\n  ⟦ {f['callout']['text']} ⟧"
    return out + f"\n  {f['caption']}"
