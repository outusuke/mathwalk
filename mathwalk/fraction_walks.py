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
        elif node.is_Mul and len(node.args) == 2 and value.is_Rational and not value.is_Integer:
            n, d = sp.fraction(node)
            if n.is_Integer and d.is_Integer and n > 1 and d > 1:
                frames = prime_factor_walk(int(n), int(d), value)
                if frames:
                    out.append({"title": "Another way: prime factors", "frames": frames})
    except (TypeError, ValueError, ZeroDivisionError):
        return []
    return out
