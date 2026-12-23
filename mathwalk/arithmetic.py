"""Step-by-step evaluation of numeric expressions (order of operations)."""
from __future__ import annotations

from math import gcd

import math
import re
import sympy as sp
from .errors import SOFT_ERRORS

from .models import Solution, make_step, fmt, fmt_latex, sub, decimal_mode, _DEC
from .parser import parse, has_decimals
from . import walkthrough as wt
from .power_walks import power_walk, root_walk
from .fraction_walks import fraction_alt_walks, many_fractions_walk, mixed_number_walk


def _is_num(n) -> bool:
    """A number literal, including a written negative like -3."""
    return n.is_Number or (n.is_Mul and len(n.args) == 2 and n.args[0] == -1 and n.args[1].is_Number)


def _evaluable(node, parent) -> bool:
    if node.is_Atom or _is_num(node):
        return False
    if node.is_Pow and node.exp == -1 and parent is not None and parent.is_Mul:
        return False  # evaluate "6 ÷ 3" as one step, not "3^-1" first
    try:
        if node.doit() == node:      # e.g. sqrt(2): nothing left to evaluate
            return False
    except SOFT_ERRORS:
        pass
    for a in node.args:
        ok = _is_num(a) or (node.is_Mul and a.is_Pow and a.exp == -1 and _is_num(a.base))
        if not ok:
            return False
    return True


def _norm(node):
    """-1*5 -> -5 ; a/b already in lowest terms -> a fraction literal (not a step)."""
    if node.is_Atom:
        return node
    node = node.func(*[_norm(a) for a in node.args], evaluate=False)
    if node.is_Mul and len(node.args) == 2:
        a, b = node.args
        if a == -1 and b.is_Number:
            return -b
        if (a.is_Integer and b.is_Pow and b.exp == -1 and b.base.is_Integer and b.base > 0
                and gcd(int(a), int(b.base)) == 1):          # 7/-2 is not "already simple": its minus sign needs a step
            return sp.Rational(a, b.base)
    return node


def _find(node, parent=None, path=()):
    """Deepest-leftmost evaluable sub-expression -> (path, node)."""
    for i, child in enumerate(node.args):
        hit = _find(child, node, path + (i,))
        if hit:
            return hit
    return (path, node) if _evaluable(node, parent) else None


def _replace(node, path, value):
    if not path:
        return value
    args = list(node.args)
    args[path[0]] = _replace(args[path[0]], path[1:], value)
    return node.func(*args, evaluate=False)



def _fac(n: int) -> str:
    f = sp.factorint(n)
    return "·".join("·".join([str(p)] * e) for p, e in sorted(f.items())) if n > 1 else str(n)


def _signed_args(node):
    """sympy flattens -24/-6 to Mul(-1, 24, 1/-6); give the minus sign back to the first number: (-24, 1/-6)."""
    args = node.args
    if node.is_Mul and len(args) >= 3 and args[0] == -1 and args[1].is_Number:
        return (-args[1], *args[2:])
    return args


def _sign_text(a, b, what: str) -> str:
    if (a < 0) != (b < 0):
        return f"The numbers have different signs, so the {what} is negative."
    return f"The numbers have the same sign, so the {what} is positive."


def _sign_note(node) -> str:
    """One sentence on the sign rule for a sum or product of two whole numbers when one of them is negative."""
    args = _signed_args(node)
    if len(args) != 2 or not all(a.is_Integer and a != 0 for a in args) or not any(a < 0 for a in args):
        return ""
    a, b = int(args[0]), int(args[1])
    if node.is_Mul:
        return "A negative times a negative is positive." if a < 0 and b < 0 else "The signs are different, so the product is negative."
    if a < 0 and b < 0:
        return f"Both are negative: add the sizes ({-a} + {-b}) and keep the minus sign."
    if a + b == 0:
        return "The sizes are equal and the signs differ, so they cancel."
    big = a if abs(a) > abs(b) else b
    return (f"The signs differ: subtract the smaller size from the bigger ({abs(big)} − {abs(a + b - big)}). "
            f"The number with the bigger size, {big}, is {'negative' if big < 0 else 'positive'}, so the answer is {'negative' if a + b < 0 else 'positive'}.")


def _division(a: int, b: int):
    if a == 0 or b == 0:
        return []
    if a < 0 or b < 0:
        neg = (a < 0) != (b < 0)
        A, B = abs(a), abs(b)
        head = [sub(_sign_text(a, b, "quotient") + f" Divide without the signs: {A} ÷ {B}.")]
        tail = _division(A, B)
        if neg:
            left = f"{a}/({b})" if b < 0 else f"{a}/{b}"
            tail = tail + [sub(f"Put the negative sign back: {left} = -({A}/{B})" + (f" = -{A // B}." if A % B == 0 else "."))]
        return head + tail
    g, out = gcd(a, b), []
    if g > 1:
        out.append(sub(f"Find the greatest common factor of {a} and {b}: {a} = {_fac(a)} and {b} = {_fac(b)}, so the GCF is {g}."))
        out.append(sub(f"Divide the numerator and the denominator by {g}: {a}/{b} = ({a}÷{g})/({b}÷{g}) = {a//g}/{b//g}."))
    p, q = a // g, b // g
    if q == 1:
        out.append(sub(f"Check: {p} × {b} = {a}."))
    elif p > q:
        w, r = divmod(p, q)
        out.append(sub(f"As a mixed number: {p}/{q} = {w} and {r}/{q}  (since {q} × {w} + {r} = {p})."))
    return out


def _digits_split(n: int):
    return [int(d) * 10 ** i for i, d in enumerate(reversed(str(n))) if d != "0"]


def _multiplication(a: int, b: int):
    sign = -1 if (a < 0) != (b < 0) else 1
    if a == 0 or b == 0:
        return []
    a, b = abs(a), abs(b)
    if max(a, b) < 10:                       # single digits: no layout, but the sign rule is worth a line
        return [sub(_sign_text(sign * a, b, "product") + f" {a} × {b} = {a * b}, so the answer is {sign * a * b}.")] if sign < 0 else []
    big, small = max(a, b), min(a, b)
    parts = _digits_split(small)
    if len(parts) == 1:               # e.g. 47 x 3: the one-digit factor stays whole, split the other
        pieces = _digits_split(big)
        rows = [f"{pc}×{small}" for pc in pieces]
        vals = [pc * small for pc in pieces]
        head = f"Split {big} by place value: {big} = " + " + ".join(map(str, pieces))
    else:
        rows = [f"{big}×{pt}" for pt in parts]
        vals = [big * pt for pt in parts]
        head = f"Split {small} by place value: {small} = " + " + ".join(map(str, parts))
    out = [sub(head + "."),
           sub(f"{a}×{b} = " + " + ".join(rows) + " = " + " + ".join(map(str, vals)) + "."),
           sub(f"Add the partial products: {' + '.join(map(str, vals))} = {sum(vals)}" +
               (f", then apply the negative sign: {sign * sum(vals)}." if sign < 0 else "."))]
    return out


def _power(base: int, e: int):
    b = f"({base})" if base < 0 else str(base)
    return [sub(f"{b}^{e} means {b} multiplied by itself {e} times: " + "·".join([b] * e) + f" = {int(base) ** e}.")]


def _factorial_text(n: int, value) -> str:
    if n < 2:
        return f"{n}! = 1."
    if n <= 10:
        return f"{n}! = " + " × ".join(str(i) for i in range(n, 0, -1)) + f" = {value}."
    return f"{n}! is the product of every whole number from 1 to {n}: {value}."


def _factorial(n: int):
    out = [sub(f"{n}! means the product of all whole numbers from {n} down to 1.")]
    acc = n
    for k in range(n - 1, 1, -1):
        out.append(sub(f"{acc} × {k} = {acc * k}."))
        acc *= k
    return out


def _fraction_add(args, value):
    fr = [sp.Rational(a) for a in args]
    L = int(sp.ilcm(*[f.q for f in fr]))
    out = [sub(f"Find the least common denominator of {', '.join(map(str, sorted({f.q for f in fr})))}: {L}.")]
    nums = [int(f.p) * (L // int(f.q)) for f in fr]
    out.append(sub("Rewrite each number with denominator " + f"{L}: " +
                   ", ".join(f"{f.p}/{f.q} = {n}/{L}" if f.q != 1 else f"{f.p} = {n}/{L}" for f, n in zip(fr, nums)) + "."))
    tot = sum(nums)
    out.append(sub("Add the numerators: " + " + ".join(f"({n})" if n < 0 else str(n) for n in nums) +
                   f" = {tot}, so the sum is {tot}/{L}."))
    if L > 1 and gcd(abs(tot), L) > 1:
        out.append(sub(f"Simplify by dividing top and bottom by {gcd(abs(tot), L)}: {tot}/{L} = {value}."))
    return out


def _fraction_mul(args, value):
    fr = [sp.Rational(a) for a in args]
    N, D = 1, 1
    for f in fr:
        N, D = N * int(f.p), D * int(f.q)
    out = [sub("Multiply the numerators together and the denominators together: " +
               " × ".join(f"{f.p}/{f.q}" for f in fr) + f" = {N}/{D}.")]
    if D != 1 and gcd(abs(N), D) > 1:
        out.append(sub(f"Simplify by dividing top and bottom by {gcd(abs(N), D)}: {N}/{D} = {value}."))
    return out


def _fraction_divide(args, value):
    nums = [a for a in args if not (a.is_Pow and a.exp == -1)]
    dens = [a.base for a in args if a.is_Pow and a.exp == -1]
    try:
        top = sp.Rational(sp.Mul(*nums).doit())
        bottoms = [sp.Rational(d.doit()) for d in dens]
    except (TypeError, ValueError):
        return []
    if not any(not d.is_Integer for d in bottoms) or 0 in bottoms:
        return []
    out = [sub("Dividing by a fraction is the same as multiplying by that fraction turned upside down (its reciprocal).",
               r"\frac{a}{b} \div \frac{c}{d} = \frac{a}{b} \cdot \frac{d}{c}")]
    for d in bottoms:
        out.append(sub(f"Dividing by {d} becomes multiplying by {1 / d}.",
                       rf"\div {sp.latex(d)} \;\to\; \cdot {sp.latex(1 / d)}"))
    flips = [1 / d for d in bottoms]
    return out + _fraction_mul([top] + flips, value)


def _terminating(args) -> bool:
    return all(a.is_Rational and wt.places_of(a) is not None for a in args)


def _scaled(args):
    """(dp, [a·10^dp, ...]) for terminating decimals, else None."""
    if not _terminating(args):
        return None
    dp = max(wt.places_of(a) for a in args)
    return dp, [int(a * 10 ** dp) for a in args]


def _is_decimal_op(args) -> bool:
    return _terminating(args) and any(not a.is_Integer for a in args)


def _decimal_op(node, args):
    """('add' | 'mul' | 'div', operands) when the node is a sum, or one product / quotient, of terminating decimals
    with at least one non-whole number; else None."""
    if node.is_Add and len(args) >= 2 and _is_decimal_op(args):
        return "add", list(args)
    if node.is_Mul and len(args) == 2:
        if args[1].is_Pow and args[1].exp == -1:
            ops = [args[0], args[1].base]
            return ("div", ops) if _is_decimal_op(ops) else None
        if _is_decimal_op(args):
            return "mul", list(args)
    return None


def _decimal_substeps(kind, ops, value):
    """Text steps for + - × ÷ on decimals (the visual pages are built in _walk)."""
    S = wt.dec_str
    if kind == "add":
        dp, ints = _scaled(ops)
        pl = f"{dp} decimal place{'s' if dp != 1 else ''}"
        names = " + ".join(wt.scaled_str(i, dp) if i >= 0 else f"({wt.scaled_str(i, dp)})" for i in ints)
        out = [sub(f"Line up the decimal points and write zeros at the end so that every number has {pl}: {names}.")]
        neg = [i < 0 for i in ints]
        if len(ints) == 2 and neg[0] != neg[1]:
            p, q = sorted((abs(i) for i in ints), reverse=True)
            big_neg = ints[0] < 0 if abs(ints[0]) > abs(ints[1]) else ints[1] < 0
            out.append(sub(f"The signs are different, so subtract the smaller number from the bigger one as whole numbers: "
                           f"{p} − {q} = {p - q}, and keep the sign of the bigger number ({'negative' if big_neg else 'positive'})."))
        elif all(neg):
            out.append(sub(f"Both numbers are negative: add them without their signs, {' + '.join(str(abs(i)) for i in ints)} = "
                           f"{abs(sum(ints))}, and the sum is negative."))
        else:
            out.append(sub(f"Add them as whole numbers: {' + '.join(str(i) for i in ints)} = {sum(ints)}."))
        out.append(sub(f"Put the decimal point back, {dp} place{'s' if dp != 1 else ''} from the right: {S(value)}."))
        return out
    a, b = ops
    if kind == "div":
        m = max(wt.places_of(a), wt.places_of(b))
        A, B = int(abs(a) * 10 ** m), int(abs(b) * 10 ** m)
        out = []
        if a < 0 or b < 0:
            out.append(sub(_sign_text(a, b, "quotient") + " Divide the numbers without their signs."))
        out.append(sub(f"Move the decimal point {m} place{'s' if m != 1 else ''} to the right in both numbers: "
                       f"{S(abs(a))} ÷ {S(abs(b))} = {A} ÷ {B}."))
        out.append(sub(f"Divide: {A} ÷ {B} = {S(abs(value)) or f'{abs(value).p}/{abs(value).q}'}."))
        if value < 0:
            out.append(sub(f"Put the negative sign back: {S(value) or value}."))
        return out
    ka, kb = wt.places_of(a), wt.places_of(b)
    ia, ib = int(abs(a) * 10 ** ka), int(abs(b) * 10 ** kb)
    k = ka + kb
    out = []
    if a < 0 or b < 0:
        out.append(sub(_sign_text(a, b, "product") + " Multiply the numbers without their signs."))
    out += [sub(f"Ignore the decimal points and multiply the whole numbers: {ia} × {ib} = {ia * ib}."),
            sub(f"Count the decimal places: {ka} + {kb} = {k}, so the answer has {k} decimal place{'s' if k != 1 else ''}."),
            sub(f"Put the decimal point {k} place{'s' if k != 1 else ''} from the right in {ia * ib}: {S(abs(value))}."
                + (f" The answer is negative: {S(value)}." if value < 0 else ""))]
    return out


def _sqrt_subs(n: int):
    r = math.isqrt(n)
    if r * r == n:
        return [sub(f"The square root of {n} is the number that gives {n} when multiplied by itself.", rf"\sqrt{{{n}}}"),
                sub(f"Try it: {r} × {r} = {n}, so the square root is {r}.", rf"{r}\cdot {r} = {n} \;\Rightarrow\; \sqrt{{{n}}} = {r}")]
    k = 1
    for cand in range(r, 1, -1):
        if n % (cand * cand) == 0:
            k = cand
            break
    if k == 1:
        return [sub(f"No perfect square (4, 9, 16, 25, ...) divides {n}, so √{n} cannot be simplified. It stays as √{n}.")]
    m = n // (k * k)
    return [sub("To simplify a root, look for a perfect square (4, 9, 16, 25, 36, ...) that divides the number.",
                rf"\sqrt{{{n}}}"),
            sub(f"The biggest perfect square that divides {n} is {k * k} = {k}², because {n} = {k * k} × {m}.",
                rf"\sqrt{{{n}}} = \sqrt{{{k * k}\cdot {m}}}"),
            sub("A root of a product is the product of the roots: √(a·b) = √a · √b.",
                rf"\sqrt{{{k * k}\cdot {m}}} = \sqrt{{{k * k}}}\cdot\sqrt{{{m}}}"),
            sub(f"√{k * k} = {k}, so we can take {k} outside the root. √{m} stays.",
                rf"{k}\sqrt{{{m}}}")]


def _chain_add_subs(args):
    out = [sub("There are only additions and subtractions here, so work from left to right, two numbers at a time.")]
    run = int(args[0])
    for a in args[1:]:
        a = int(a)
        new = run + a
        op = f"{run} + {a}" if a >= 0 else f"{run} − {abs(a)}"
        out.append(sub(f"{op} = {new}", rf"{run} {'+' if a >= 0 else '-'} {abs(a)} = {new}"))
        run = new
    return out


def _substeps(node, value):
    args = _signed_args(node)
    dec = _decimal_op(node, args)
    if dec:
        return _decimal_substeps(*dec, value)
    if node.is_Mul and len(args) == 2 and args[1].is_Pow and args[1].exp == -1 \
            and args[0].is_Integer and args[1].base.is_Integer:
        return _division(int(args[0]), int(args[1].base))
    if node.is_Mul and len(args) == 2 and all(a.is_Integer for a in args):
        return _multiplication(int(args[0]), int(args[1]))
    if node.is_Pow and args[0].is_Integer and args[1].is_Integer and 2 <= args[1] <= 12:
        return _power(int(args[0]), int(args[1]))
    if node.func == sp.factorial and args[0].is_Integer and 3 <= args[0] <= 10:
        return _factorial(int(args[0]))
    if node.is_Pow and node.exp == sp.Rational(1, 2) and node.base.is_Integer and node.base > 0:
        return _sqrt_subs(int(node.base))
    if node.is_Add and len(args) >= 3 and all(a.is_Integer for a in args):
        return _chain_add_subs(args)
    if node.is_Mul and any(a.is_Pow and a.exp == -1 for a in args):
        out = _fraction_divide(args, value)
        if out:
            return out
    if all(a.is_Rational for a in args) and any(not a.is_Integer for a in args):
        if node.is_Add:
            return _fraction_add(args, value)
        if node.is_Mul:
            return _fraction_mul(args, value)
    return []


def _flat_fraction_product(node):
    """2/3*3/4 is one flat product (2 · 3 · 1/3 · 1/4) -> (2/3, 3/4); None for anything else."""
    if _DEC.get() or not node.is_Mul:
        return None
    nums = [x for x in node.args if x.is_Integer and x > 0]
    dens = [x.base for x in node.args if x.is_Pow and x.exp == -1 and x.base.is_Integer and x.base > 1]
    if len(dens) != 2 or len(nums) > 2 or len(nums) + len(dens) != len(node.args):
        return None
    nums = sorted(nums) + [sp.Integer(1)] * (2 - len(nums))
    d1, d2 = sorted(dens)
    for n1, n2 in ((nums[0], nums[1]), (nums[1], nums[0])):       # keep both fractions in lowest terms (sympy would reduce 2/4)
        if math.gcd(int(n1), int(d1)) == 1 and math.gcd(int(n2), int(d2)) == 1:
            return sp.Rational(n1, d1), sp.Rational(n2, d2)
    return None


def _walk(node, value):
    """Visual frames (columns / long division) for one operation on whole numbers or decimals -> (title, frames)."""
    try:
        args = _signed_args(node)
        if not _DEC.get() and all(x.is_Rational for x in args) and any(not x.is_Integer for x in args):
            if node.is_Add and len(args) == 2:                 # typed as fractions: bars, not decimal columns
                for x, y in (args, args[::-1]):
                    fr = wt.fraction_addsub(x, y)
                    if fr:
                        return ("Subtract the fractions" if y < 0 else "Add the fractions"), fr
            if node.is_Add and len(args) >= 3:
                return "Add the fractions", many_fractions_walk(args, value)
            if node.is_Mul and len(args) == 2:
                fr = wt.fraction_mul(*args)
                if fr:
                    return "Multiply the fractions", fr
        if node.is_Pow and node.base.is_Integer and node.exp.is_Integer and 2 <= node.exp <= 8 and abs(node.base) < 1000 and node.base != 0:
            return "Evaluate the power", power_walk(int(node.base), int(node.exp), value)
        if node.is_Pow and node.exp == sp.Rational(1, 2) and node.base.is_Integer and node.base > 1:
            frames = root_walk(int(node.base), value)
            if frames:
                return "Simplify the root", frames
        pair = _flat_fraction_product(node)
        if pair:
            fr = wt.fraction_mul(*pair)
            if fr:
                return "Multiply the fractions", fr
        if node.is_Add and len(args) >= 2 and _terminating(args):
            dp, ints = _scaled(args)
            origs = [wt.places_of(a) for a in args]
            if all(i >= 0 for i in ints):
                return "Add the numbers", wt.column_add(ints, "", dp, origs)
            if len(ints) == 2 and all(i <= 0 for i in ints):
                return "Add the numbers", wt.column_add([-i for i in ints], "Both numbers are negative, so the sum is negative.", dp, origs)
            if len(ints) == 2:
                (p, op), (q, oq) = sorted(zip(ints, origs), reverse=True)      # p > 0 > q
                q = -q
                if p >= q:
                    return "Subtract the numbers", wt.column_sub(p, q, "", dp, [op, oq])
                return "Subtract the numbers", wt.column_sub(q, p, "The negative number is bigger, so the answer is negative.", dp, [oq, op], neg=True)
        if node.is_Mul and len(args) == 2 and all(a.is_Integer for a in args):
            a, b = int(args[0]), int(args[1])
            big, small = max(abs(a), abs(b)), min(abs(a), abs(b))
            if small >= 2:
                note = "One number is negative, so the product is negative." if (a < 0) != (b < 0) else ""
                return "Multiply the numbers", wt.column_mul(abs(a), abs(b), note)
        if node.is_Mul and len(args) == 2 and args[1].is_Pow and args[1].exp == -1 \
                and args[0].is_Integer and args[1].base.is_Integer:
            a, b = int(args[0]), int(args[1].base)
            if a != 0 and abs(b) >= 2 and value.is_Integer:
                frames = wt.long_division(abs(a), abs(b))["frames"]
                if a < 0 or b < 0:                     # divide the absolute values, then say what the sign is
                    frames = [wt.sign_frame(str(a), str(b), r"\div ", (a < 0) != (b < 0), "quotient"), *frames]
                return "Divide the numbers", frames
        dec = _decimal_op(node, args)
        if dec and dec[0] == "mul" and all(a != 0 for a in dec[1]):
            return "Multiply the numbers", wt.decimal_mul(*dec[1])
        if dec and dec[0] == "div" and dec[1][0] != 0:
            return "Divide the numbers", wt.decimal_div(*dec[1])
    except SOFT_ERRORS:
        pass
    return "", []


def _alt_forms(v, dec=False):
    if not (v.is_Rational and not v.is_Integer):
        return []
    mixed = []
    if abs(v.p) > v.q:
        w, r = divmod(abs(int(v.p)), int(v.q))
        mixed = [f"Mixed number: {'-' if v < 0 else ''}{w} and {r}/{v.q}"]
    if dec and wt.places_of(v) is not None:       # the answer is already a decimal: offer the fraction
        return [f"Fraction form: {v.p}/{v.q}", *mixed]
    return [f"Decimal form: {float(v):.6g}", *mixed]


_RULE_NAMES = {
    sp.Add: ("add", "Add/subtract"), sp.Mul: ("multiply", "Multiply/divide"), sp.Pow: ("power", "Evaluate the power"),
    sp.factorial: ("factorial", "Evaluate the factorial"),
}


def _decimal_walk(sol, truth, dec=False):
    """A bare fraction like 288/11 has no operations to show; give it a long-division step.
    For any other non-integer result, offer the decimal form as an extra pager. A minus sign is set aside first."""
    if not (truth.is_Rational and not truth.is_Integer):
        return
    if dec and wt.places_of(truth) is not None:      # typed as decimals and the answer ends: the steps above already did the work
        return
    neg = truth < 0
    p, q = abs(int(truth.p)), int(truth.q)
    if not (p >= 10 or q >= 7):
        return
    res = wt.long_division(p, q)
    frames = list(res["frames"])
    text = f"{truth.p}/{truth.q}"
    cont = None
    if not sol.steps and res["int_end"] is not None:      # beginners: stop at "26 remainder 2", decimals are optional
        cont = frames[res["int_end"]:]
        frames = frames[:res["int_end"]] + [res["rem_frame"]]
    if neg:
        frames.insert(0, wt.sign_frame(str(-p), str(q), r"\div ", True, "quotient"))
    ok = (res["value"] == abs(truth)) if res["exact"] else abs(res["value"] - sp.Rational(p, q).__float__()) < 1e-5
    if res["exact"] and "(" in res["plain"]:
        sol.alt_forms.append(f"Repeating decimal: {'-' if neg else ''}{res['plain']}")
    if not sol.steps:
        st = make_step("long_division", f"Divide {p} by {q} with long division to write {text} as a decimal.",
                       text, ("-" if neg else "") + res["plain"], ok, walk=frames, title="Divide the numbers")
        st.before_latex, st.after_latex = rf"\frac{{{truth.p}}}{{{q}}}", ("-" if neg else "") + res["latex"]
        st.before_hl = st.after_hl = ""
        if st.walk[-1]["kind"] == "tex":              # the outro was built from plain text; use the typeset decimal
            st.walk[-1]["latex"] = (rf"{'-' if neg else ''}{p // q}\ \text{{remainder}}\ {p % q}" if cont else st.after_latex)
        sol.steps.append(st)
        if cont:
            sol.alt_walks.append({"title": "Continue with decimals", "frames": cont})
    else:
        sol.alt_walks.append({"title": f"Decimal form of {text}", "frames": frames})


def solve_arithmetic(problem: str) -> Solution:
    """Numbers typed with a decimal point (12.5, 0.12) are parsed as exact Rationals and everything is shown as decimals."""
    dec = has_decimals(problem)
    with decimal_mode(dec):
        return _solve_arithmetic(problem, dec)


def _real_odd_roots(e):
    """(-8)^(1/3) is -2 here, like the cube root in an equation, not SymPy's principal complex value."""
    return e.replace(
        lambda n: n.is_Pow and n.base.is_number and n.base.is_negative and n.exp.is_Rational
        and not n.exp.is_Integer and n.exp.q % 2 == 1,
        lambda n: sp.real_root(n.base, n.exp.q) if n.exp.p == 1 else sp.Pow(sp.real_root(n.base, n.exp.q), n.exp.p, evaluate=False))


def _pure_surd(n) -> bool:
    return not n.free_symbols and all(isinstance(x, sp.Number) for x in n.atoms())


def _has_root(n) -> bool:
    return any(p.exp.is_Rational and not p.exp.is_Integer for p in n.atoms(sp.Pow))


def _sqrt_only(n) -> bool:
    return all(p.exp.is_Integer or p.exp in (sp.S.Half, -sp.S.Half) for p in n.atoms(sp.Pow))


def _par(x) -> str:
    return f"({fmt(x)})" if x.is_Add or x.is_negative else fmt(x)


def _top(x) -> str:
    return f"({fmt(x)})" if x.is_Add else fmt(x)


def _bottom(x) -> str:
    return f"({fmt(x)})" if x.is_Add or x.is_Mul or x.is_negative else fmt(x)


def _rationalize(num, den):
    shown = f"{_top(num)}/{_bottom(den)}"
    rest = den.as_coeff_Mul()[1]
    if rest.is_Pow and rest.exp == sp.S.Half and rest.base.is_Integer:
        bottom = sp.expand(den * rest)
        value = sp.expand(num * rest / bottom)
        return ("rationalize", "Rationalize the denominator", value,
                [sub(f"Multiply the top and the bottom by {fmt(rest)}, so the root leaves the bottom: "
                     f"{_par(den)}·{fmt(rest)} = {fmt(bottom)}."),
                 sub(f"The top becomes {fmt(sp.expand(num * rest))}, so {shown} = {fmt(value)}.")], shown)
    if den.is_Add and len(den.args) == 2:
        conj = den.args[0] - den.args[1]
        bottom = sp.expand(den * conj)
        if bottom.is_Rational and bottom != 0:
            top = sp.expand(num * conj)
            value = sp.expand(top / bottom)
            return ("rationalize", "Rationalize the denominator", value,
                    [sub(f"Multiply the top and the bottom by the conjugate {fmt(conj)} (the same terms with the sign between them changed)."),
                     sub(f"Bottom: {_par(den)}·{_par(conj)} = {fmt(bottom)}, because (a + b)(a − b) = a² − b²."),
                     sub(f"Top: {_par(num)}·{_par(conj)} = {fmt(top)}."),
                     sub(f"Divide: {_top(top)}/{_bottom(bottom)} = {fmt(value)}.")], shown)
    return None


def _expand_subs(node, value):
    if node.is_Pow and node.exp == 2 and len(node.base.args) == 2:
        a, b = node.base.args
        return [sub(f"Square a sum: (a + b)² = a² + 2ab + b², here a = {fmt(a)} and b = {fmt(b)}."),
                sub(f"{_par(a)}² + 2·{_par(a)}·{_par(b)} + {_par(b)}² = {fmt(sp.expand(a ** 2))} + {_par(sp.expand(2 * a * b))} "
                    f"+ {_par(sp.expand(b ** 2))} = {fmt(value)}.")]
    adds = [x for x in node.args if x.is_Add] if node.is_Mul else []
    if len(adds) == 2 and len(node.args) == 2 and all(len(x.args) == 2 for x in adds):
        p, q = adds
        common = set(p.args) & set(q.args)
        if len(common) == 1:
            a = common.pop()
            b = next(t for t in p.args if t != a)
            if sp.expand(b + next(t for t in q.args if t != a)) == 0:
                return [sub(f"These are conjugates, so (a + b)(a − b) = a² − b², here a = {fmt(a)} and b = {fmt(b)}."),
                        sub(f"{_par(a)}² − {_par(b)}² = {fmt(sp.expand(a ** 2))} − {_par(sp.expand(b ** 2))} = {fmt(value)}.")]
        return [sub("Multiply every term of the first bracket by every term of the second: "
                    + " + ".join(f"{_par(x)}·{_par(y)}" for x in p.args for y in q.args) + "."),
                sub(f"Simplify and combine like terms: {fmt(value)}.")]
    return [sub("Multiply out the brackets and combine like terms.")]


def _surd_reduce(node, parent):
    """First thing to do to a number with square roots in it: (rule, label, value, substeps, shown), or None."""
    if node.is_Atom or _is_num(node) or not _pure_surd(node) or not (_has_root(node) and _sqrt_only(node)):
        return None
    if node.is_Pow and node.exp == -1 and parent is not None and parent.is_Mul:
        return None
    if node.is_Mul and len(node.args) == 2:
        for num, recip in (node.args, node.args[::-1]):
            if recip.is_Pow and recip.exp == -1 and _has_root(recip.base):
                found = _rationalize(num, recip.base)
                if found:
                    return found
    big_pow = node.is_Pow and node.exp.is_Integer and 2 <= node.exp <= 4 and node.base.is_Add
    if big_pow or (node.is_Mul and sum(x.is_Add for x in node.args) >= 2):
        value = sp.expand(node)
        if len(fmt(value)) < len(fmt(node)):         # same rule as "simplify": only when strictly shorter
            return "expand", "Expand the brackets", value, _expand_subs(node, value), None
    value = node.doit()
    if fmt(value) != fmt(node):
        if node.is_Mul and any(x.is_Add for x in node.args):
            return "distribute", "Distribute", value, [], None
        rule, label = ("multiply", "Multiply") if node.is_Mul else _RULE_NAMES.get(node.func, ("evaluate", "Evaluate"))
        return rule, label, value, [], None
    return None


def _surd_find(node, parent=None, path=()):
    for i, child in enumerate(node.args):
        hit = _surd_find(child, node, path + (i,))
        if hit:
            return hit
    red = _surd_reduce(node, parent)
    return (path, node, red) if red else None


def _solve_arithmetic(problem: str, dec: bool) -> Solution:
    typed = _norm(parse(problem, evaluate=False, exact=dec))
    real = _norm(_real_odd_roots(typed))
    expr = real if real != typed else typed
    truth = sp.sympify(expr).doit() if real != typed else parse(problem, evaluate=True, exact=dec)
    sol = Solution(problem=problem, type="arithmetic")
    if real != typed:
        sol.steps.append(make_step("real_root", "An odd root of a negative number is negative (the solver works with real numbers), "
                                   "so take the real root first.", typed, real, sp.simplify(real.doit() - truth) == 0, ordered=False))
        sol.alt_forms.append("Odd roots of negative numbers are taken as real: (-8)^(1/3) = -2, not the complex principal value.")
    cur = expr
    for _ in range(200):
        hit = _find(cur)
        if not hit:
            break
        path, node = hit
        rest = ()
        if node.is_Mul and not _DEC.get():
            sa = _signed_args(node)
            if len(sa) >= 3 and all(a.is_Integer for a in sa):
                node, rest = sp.Mul(sa[0], sa[1], evaluate=False), sa[2:]      # 2*3*4: multiply two at a time
        value = node.doit()
        nxt = _norm(_replace(cur, path, sp.Mul(value, *rest, evaluate=False) if rest else value))
        rule, label = _RULE_NAMES.get(node.func, ("evaluate", "Evaluate"))
        if node.is_Mul and any(a.is_Pow and a.exp == -1 for a in node.args):
            sa = _signed_args(node)
            neg_denominator = any(x.is_Pow and x.exp == -1 and x.base.is_Number and x.base < 0 for x in sa)
            plain_div = value.is_Integer or neg_denominator or _decimal_op(node, sa) is not None
            rule, label = "divide", ("Divide" if plain_div else "Simplify the fraction")
        elif node.is_Mul:
            rule, label = "multiply", "Multiply"
        if node.is_Pow and node.exp == sp.Rational(1, 2) and not value.is_Rational:
            k = int(sp.Mul(*(p ** (e // 2) for p, e in sp.factorint(node.base).items()))) if node.base.is_Integer else 1
            rule = "simplify_radical"
            label = (f"Simplify the root: take out the perfect square {k*k} (since {fmt(node.base)} = {k*k}·{node.base // (k*k)})"
                     if k > 1 else "Simplify the root")
        if rule == "add" and not sol.steps and node.is_Add:
            if re.search(r"-\s*\(\s*-", problem):
                label += " (subtracting a negative number is the same as adding it)"
            elif re.search(r"\+\s*\(\s*-", problem):
                label += " (adding a negative number is the same as subtracting it)"
        wtitle, wframes = _walk(node, value)
        pair = _flat_fraction_product(node) if wtitle == "Multiply the fractions" else None
        if pair:                                  # say "2/3 × 3/4", not "2*3/(3*4)"
            p1, p2 = pair
            rule, label = "multiply", "Multiply the fractions"
            text = f"{label}: {p1.p}/{p1.q} × {p2.p}/{p2.q} = {fmt(value)}."
            tex_before = rf"\frac{{{p1.p}}}{{{p1.q}}} \cdot \frac{{{p2.p}}}{{{p2.q}}}"
        elif rule == "factorial" and node.args[0].is_Integer and node.args[0] >= 0:
            text, tex_before = f"{label}: {_factorial_text(int(node.args[0]), fmt(value))}", None
        else:
            text, tex_before = f"{label}: {fmt(node, ordered=False)} = {fmt(value)}. {_sign_note(node)}".rstrip(), None
        st = make_step(
            rule, text, cur, nxt, verified=sp.simplify(nxt.doit() - truth) == 0, ordered=False,
            substeps=_substeps(node, value), walk=wframes, title=wtitle)
        if tex_before:
            st.before_latex, st.before_hl = tex_before, ""
            if st.walk and st.walk[0]["kind"] == "tex":
                st.walk[0]["latex"] = tex_before
        sol.steps.append(st)
        cur = nxt
    final = sp.nsimplify(truth) if truth.is_Float else truth
    if sp.simplify(cur.doit() - truth) == 0 and fmt(cur.doit()) != fmt(final):
        sol.steps.append(make_step("combine_like_terms", "Combine like terms (add the coefficients of the same root).",
                                   cur, final, sp.simplify(cur.doit() - final) == 0, ordered=False))
        cur = final
    if not dec:
        for _ in range(50):
            hit = _surd_find(cur)
            if not hit:
                break
            path, node, (rule, label, value, subs, shown) = hit
            nxt = _norm(_replace(cur, path, value))
            sol.steps.append(make_step(rule, f"{label}: {shown or fmt(node, ordered=False)} = {fmt(value)}.", cur, nxt,
                                       verified=sp.simplify(nxt.doit() - truth) == 0, ordered=False, substeps=subs))
            cur, final = nxt, nxt
    sol.answer, sol.answer_latex = fmt(final), fmt_latex(final)
    sol.alt_forms = (sol.alt_forms or []) + _alt_forms(truth, dec)
    first = _find(expr)
    if first and not dec and len(sol.steps) == 1:
        sol.alt_walks += fraction_alt_walks(first[1], _signed_args(first[1]), truth, _flat_fraction_product(first[1]))
    mixed = None if dec else mixed_number_walk(problem, truth)
    if mixed:
        sol.alt_walks.append({"title": "Mixed numbers: change to fractions", "frames": mixed})
    _decimal_walk(sol, truth, dec)
    sol.verified = all(s.verified for s in sol.steps) and sp.simplify(cur.doit() - truth) == 0
    return sol
