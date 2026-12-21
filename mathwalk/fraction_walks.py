"""Other ways to do a fraction sum, product or simplification, drawn as boards for beginners."""
from __future__ import annotations

from math import gcd

import sympy as sp

from .walkthrough import board_frame, move, result, strike


def _val(v) -> str:
    if v.is_Integer:
        return str(v)
    return ("-" if v < 0 else "") + rf"\dfrac{{{abs(v.p)}}}{{{v.q}}}"


def _fr(f) -> str:
    return rf"\dfrac{{{f.p}}}{{{f.q}}}"


def cross_multiply_walk(x, y, value):
    """x +/- y by cross-multiplying (the butterfly): a/b + c/d = (a*d + b*c)/(b*d). Both are positive fractions or y is the subtracted one."""
    sign = "-" if y < 0 else "+"
    a, b, c, d = int(x.p), int(x.q), abs(int(y.p)), int(y.q)
    top = a * d - b * c if sign == "-" else a * d + b * c
    bottom = b * d
    frames = [
        board_frame(rf"{_fr(x)} {sign} {_fr(abs(y))}", "Start from this."),
        board_frame(rf"\dfrac{{{move(f'{a} \\cdot {d}')} \;{sign}\; {move(f'{b} \\cdot {c}')}}}{{{move(f'{b} \\cdot {d}')}}}",
                    "Multiply across the X: top-left times bottom-right, then bottom-left times top-right, and bottom times bottom."),
        board_frame(result(rf"\dfrac{{{a * d} \;{sign}\; {b * c}}}{{{bottom}}} = \dfrac{{{top}}}{{{bottom}}}"), "Work out the numbers."),
    ]
    g = gcd(abs(top), bottom)
    if g > 1:
        frames.append(board_frame(rf"\dfrac{{{top}}}{{{bottom}}} = \dfrac{{{top} {move(rf'\div {g}')}}}{{{bottom} {move(rf'\div {g}')}}}",
                                  f"Both numbers divide by {g}, so simplify."))
        frames.append(board_frame(result(_val(value)), "That is the answer in its simplest form."))
    return frames


def cancel_first_walk(p1, p2, value):
    """p1 * p2 where a top and the opposite bottom share a factor: cancel it before multiplying. None if nothing cancels."""
    a, b, c, d = int(p1.p), int(p1.q), int(p2.p), int(p2.q)
    g1, g2 = gcd(a, d), gcd(c, b)
    if g1 == 1 and g2 == 1:
        return None
    na, nd, nc, nb = a // g1, d // g1, c // g2, b // g2

    def cell(old, new, g):
        return rf"{strike(str(old))}\,{move(str(new))}" if g > 1 else str(old)

    return [
        board_frame(rf"{_fr(p1)} \cdot {_fr(p2)}", "Start from this."),
        board_frame(rf"\dfrac{{{cell(a, na, g1)}}}{{{cell(b, nb, g2)}}} \cdot \dfrac{{{cell(c, nc, g2)}}}{{{cell(d, nd, g1)}}}",
                    "A top and the bottom across from it that share a factor can be divided by it first."),
        board_frame(rf"\dfrac{{{na} \cdot {nc}}}{{{nb} \cdot {nd}}} = {result(_val(value))}", "Now multiply: the numbers are smaller."),
    ]


def prime_factor_walk(p, q, value):
    """p/q in lowest terms by writing both as primes and crossing out what they share. None if p/q is already in lowest terms."""
    if gcd(p, q) == 1:
        return None
    fp = [k for k, e in sorted(sp.factorint(p).items()) for _ in range(e)] or [1]
    fq = [k for k, e in sorted(sp.factorint(q).items()) for _ in range(e)] or [1]
    left = list(fq)
    shared = []
    for k in fp:
        if k in left and k != 1:
            left.remove(k)
            shared.append(k)
    pool = list(shared)

    def row(fs):
        left_over = list(pool)
        out = []
        for k in fs:
            if k in left_over:
                left_over.remove(k)
                out.append(strike(str(k)))
            else:
                out.append(str(k))
        return r" \cdot ".join(out)

    plain = lambda fs: r" \cdot ".join(map(str, fs))  # noqa: E731
    return [
        board_frame(rf"\dfrac{{{p}}}{{{q}}}", "Start from this."),
        board_frame(rf"\dfrac{{{p}}}{{{q}}} = \dfrac{{{move(plain(fp))}}}{{{move(plain(fq))}}}", "Break each number into prime factors."),
        board_frame(rf"\dfrac{{{row(fp)}}}{{{row(fq)}}}", "Cross out each factor that is on the top and on the bottom."),
        board_frame(rf"\dfrac{{{p}}}{{{q}}} = {result(_val(value))}", "What is left is the simplest form."),
    ]


def _show(r) -> str:
    return str(r) if r.is_Integer else rf"\dfrac{{{r.p}}}{{{r.q}}}"


def flip_walk(a, b, value):
    """a / b for a fraction b: keep a, change the sign to times, flip b (red), then multiply."""
    return [
        board_frame(rf"{_show(a)} \div {_show(b)}", "Start from this."),
        board_frame(rf"{_show(a)} {move(r'\cdot')} \dfrac{{{move(str(b.q))}}}{{{move(str(b.p))}}}",
                    "Keep the first one, change the divide to times, and flip the second fraction upside down."),
        board_frame(rf"\dfrac{{{a.p} \cdot {b.q}}}{{{a.q} \cdot {b.p}}} = {result(_val(value))}", "Now multiply across, and simplify."),
    ]


def _fraction_division(node):
    """(dividend, divisor) when node is a positive number divided by one positive fraction, else None."""
    tops = [x for x in node.args if not (x.is_Pow and x.exp == -1)]
    bottoms = [x.base for x in node.args if x.is_Pow and x.exp == -1]
    if not all(x.is_Integer and x > 0 for x in tops) or not bottoms:
        return None
    fr = [b for b in bottoms if not b.is_Integer]
    if len(fr) != 1 or not fr[0].is_Rational or fr[0] <= 0:
        return None
    return sp.Mul(*tops) / sp.Mul(*[b for b in bottoms if b.is_Integer]), fr[0]


def many_fractions_walk(args, value):
    """a/b + c/d + e/f ...: one common bottom for all, then add the tops."""
    fr = [sp.Rational(a) for a in args]
    L = int(sp.ilcm(*[int(f.q) for f in fr]))
    mult = [L // int(f.q) for f in fr]

    def join(parts):
        out = parts[0]
        for f, part in zip(fr[1:], parts[1:]):
            out += (r" - " if f < 0 else r" + ") + part
        return out

    start = join([_fr(abs(f)) if i else _val(f) for i, f in enumerate(fr)])
    frames = [board_frame(start, "Start from this."),
              board_frame(rf"\text{{common bottom}} = {move(L)}", f"The bottoms are {', '.join(str(int(f.q)) for f in fr)}. The smallest number they all go into is {L}.")]
    scaled = join([rf"\dfrac{{{abs(int(f.p))} {move(rf'\cdot {m}')}}}{{{int(f.q)} {move(rf'\cdot {m}')}}}" if i else
                   rf"{'-' if f < 0 else ''}\dfrac{{{abs(int(f.p))} {move(rf'\cdot {m}')}}}{{{int(f.q)} {move(rf'\cdot {m}')}}}"
                   for i, (f, m) in enumerate(zip(fr, mult))])
    frames.append(board_frame(scaled, f"Give every fraction the bottom {L} by multiplying its top and bottom by the same number."))
    tops = [int(f.p) * m for f, m in zip(fr, mult)]
    same = join([rf"\dfrac{{{abs(t)}}}{{{L}}}" if i else rf"{'-' if t < 0 else ''}\dfrac{{{abs(t)}}}{{{L}}}" for i, t in enumerate(tops)])
    frames.append(board_frame(same, "The bottoms are equal now, so only the tops change."))
    total = sum(tops)
    sums = "".join((("-" if t < 0 else "+") if i else ("-" if t < 0 else "")) + str(abs(t)) for i, t in enumerate(tops))
    frames.append(board_frame(result(rf"\dfrac{{{sums}}}{{{L}}} = \dfrac{{{total}}}{{{L}}}"), f"Add the tops: the sum is {total} over {L}."))
    g = gcd(abs(total), L)
    if g > 1 and L > 1:
        frames.append(board_frame(rf"\dfrac{{{total}}}{{{L}}} = \dfrac{{{total} {move(rf'\div {g}')}}}{{{L} {move(rf'\div {g}')}}}", f"Both numbers divide by {g}, so simplify."))
        frames.append(board_frame(result(_val(value)), "That is the answer in its simplest form."))
    return frames


def fraction_alt_walks(node, args, value, flat_pair):
    """Extra 'another way' pagers for one fraction operation: [{"title", "frames"}]."""
    out = []
    try:
        if node.is_Add and len(args) == 2 and all(a.is_Rational and not a.is_Integer for a in args):
            x, y = sorted(args, key=lambda a: bool(a < 0))      # the positive one first, so a minus sign shows as "-"
            if x > 0:
                out.append({"title": "Another way: cross-multiply", "frames": cross_multiply_walk(x, y, value)})
        elif flat_pair:
            frames = cancel_first_walk(*flat_pair, value)
            if frames:
                out.append({"title": "Another way: cancel before multiplying", "frames": frames})
        elif node.is_Mul and (div := _fraction_division(node)):
            out.append({"title": "Another way: keep, change, flip", "frames": flip_walk(*div, value)})
        elif node.is_Mul and len(node.args) == 2 and value.is_Rational and not value.is_Integer:
            n, d = sp.fraction(node)
            if n.is_Integer and d.is_Integer and n > 1 and d > 1:
                frames = prime_factor_walk(int(n), int(d), value)
                if frames:
                    out.append({"title": "Another way: prime factors", "frames": frames})
    except (TypeError, ValueError, ZeroDivisionError):
        return []
    return out


_TOKEN = r"(?P<mixed>(\d+)\s+(\d+)\s*/\s*(\d+))|(?P<frac>(\d+)\s*/\s*(\d+))|(?P<int>\d+)|(?P<op>[+\-*×·÷])|(?P<sp>\s+)"


def mixed_number_walk(text, value):
    """Typed mixed numbers (1 1/2 + 2 1/3): change each to an improper fraction (red), work it out (green), and change back. None if there is none."""
    import re
    pieces, pos = [], 0
    for m in re.finditer(_TOKEN, text):
        if m.start() != pos:
            return None
        pos = m.end()
        if m["sp"]:
            continue
        pieces.append(m)
    if pos != len(text) or not any(m["mixed"] for m in pieces):
        return None
    ops = {"+": "+", "-": "-", "*": r"\cdot", "×": r"\cdot", "·": r"\cdot", "÷": r"\div"}
    shown, improper = [], []
    for m in pieces:
        if m["mixed"]:
            w, n, d = int(m.group(2)), int(m.group(3)), int(m.group(4))
            shown.append(rf"{w}\dfrac{{{n}}}{{{d}}}")
            improper.append(move(rf"\dfrac{{{w * d + n}}}{{{d}}}"))
        elif m["frac"]:
            shown.append(rf"\dfrac{{{m.group(6)}}}{{{m.group(7)}}}")
            improper.append(shown[-1])
        elif m["int"]:
            shown.append(m["int"])
            improper.append(m["int"])
        else:
            shown.append(ops[m["op"]])
            improper.append(ops[m["op"]])
    frames = [
        board_frame(" ".join(shown), "Start from this."),
        board_frame(" ".join(improper), "Turn each mixed number into one fraction: whole number times the bottom, plus the top."),
        board_frame(result(_val(value)), "Work it out with fractions, as in the steps above."),
    ]
    if value.is_Rational and not value.is_Integer and abs(value) > 1:
        whole, rest = divmod(abs(int(value.p)), int(value.q))
        frames.append(board_frame(rf"{_val(value)} = {result(('-' if value < 0 else '') + rf'{whole}\dfrac{{{rest}}}{{{value.q}}}')}",
                                  "Change back to a mixed number: how many whole ones, and what is left over."))
    return frames
