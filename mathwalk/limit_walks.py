"""Page builders for limits. Frames are tex frames (see walkthrough.py)."""
from __future__ import annotations

import sympy as sp
from .errors import SOFT_ERRORS

from .highlight import highlight
from .walks import new, par
from .walkthrough import board_frame, move, result, strike, tex_frame

L = sp.latex


def _w(e):
    """Bracket a sum or product so it can sit inside a fraction/power."""
    return par(e) if (e.is_Add or e.is_Mul) and not e.is_Number else L(e)


def _sum(parts):
    out = parts[0]
    for s in parts[1:]:
        out += (" - " + s[1:]) if s.startswith("-") else (" + " + s)
    return out


def _frac(n, d) -> str:
    return rf"\frac{{{n}}}{{{d}}}"


def _intro(bl, why):
    return tex_frame(bl, why)


def _outro(bl, al, text="So we get:"):
    bh, ah = highlight(bl, al) if bl and al else (bl, al)
    return tex_frame(ah or al, text)


def direct_walk(cur, x, a, v, bl, al, why):
    sh = L(cur, symbol_names={x: move(par(a))})
    return [board_frame(bl, why), board_frame(sh, f"Write {a} in place of {x}."), board_frame(result(L(v)), "Work it out.")]


def zero_zero_walk(num, den, x, a, bl, why):
    nv, dv = sp.simplify(num.subs(x, a)), sp.simplify(den.subs(x, a))
    return [board_frame(bl, why),
            board_frame(rf"\text{{top: }}{L(num, symbol_names={x: move(par(a))})} = {result(L(nv))}", f"Put {x} = {a} in the top."),
            board_frame(rf"\text{{bottom: }}{L(den, symbol_names={x: move(par(a))})} = {result(L(dv))}", f"Put {x} = {a} in the bottom."),
            board_frame(result(rf"\frac{{{L(nv)}}}{{{L(dv)}}}"), "0/0 has no value. It tells us to simplify first, not that the limit fails.")]


def cancel_lines(num, den, x):
    """num/den factored, then with the common factor crossed out in red; also returns that factor."""
    g = sp.gcd(sp.Poly(num, x), sp.Poly(den, x)).as_expr()
    q1, q2 = sp.cancel(num / g), sp.cancel(den / g)
    G = strike(_w(sp.factor(g)))
    top = G if q1 == 1 else G + r"\cdot " + _w(sp.factor(q1))
    bot = G if q2 == 1 else G + r"\cdot " + _w(sp.factor(q2))
    return _frac(L(sp.factor(num)), L(sp.factor(den))), _frac(top, bot), g


def cancel_walk(num, den, x, a, red, bl, why):
    factored, struck, g = cancel_lines(num, den, x)
    return [board_frame(bl, why),
            board_frame(factored, "Factor the top and the bottom."),
            board_frame(struck, f"Both contain the factor {L(sp.factor(g))}: cancel it. (This is allowed because we only look at x near {a}, not at {a} itself.)"),
            board_frame(rf"\lim_{{{L(x)}\to {L(a)}}} {result(L(red))}", "What is left. Now the limit is easy.")]


def divide_walk(num, den, x, n, top, bot, bl, al, why):
    terms = lambda e: _sum([_frac(L(t), f"{L(x)}^{{{n}}}") for t in sp.Add.make_args(sp.expand(e))])
    xn = f"{L(x)}^{{{n}}}"
    return [board_frame(bl, why),
            board_frame(_frac(_frac(L(num), move(xn)), _frac(L(den), move(xn))), f"Divide the top and the bottom by {x}^{n}."),
            board_frame(_frac(terms(num), terms(den)), "Divide every term separately."),
            board_frame(result(_outro_latex(top, bot)), "Simplify each term.")]


def _outro_latex(top, bot):
    return _frac(L(top), L(bot))


def reciprocal_walk(top, bot, x, val, bl, al):
    small = [t for e in (top, bot) for t in sp.Add.make_args(e) if t.has(x)]
    zeroed = lambda e: _sum([result("0") if t.has(x) else L(t) for t in sp.Add.make_args(e)])
    fr = [board_frame(bl, "Now let x grow without bound.")]
    if small:
        fr.append(board_frame(r",\;".join(rf"{L(t)} \to 0" for t in dict.fromkeys(small)),
                              f"As {x} gets huge, each term with {x} in the bottom gets closer and closer to 0."))
    fr.append(board_frame(_frac(zeroed(top), zeroed(bot)), "Replace those terms by 0."))
    fr.append(board_frame(result(rf"{L(val)}"), "Only the numbers are left."))
    return fr


def lhopital_walk(num, den, n2, d2, x, bl, al, why):
    return [_intro(bl, why),
            tex_frame(r"\lim \frac{f}{g} = \lim \frac{f'}{g'}", "L'Hôpital's rule: differentiate the top and the bottom separately (not the quotient rule)."),
            tex_frame(r"\begin{array}{rcl}" + rf"f' &=& \frac{{d}}{{d{L(x)}}}\left[{L(num)}\right] = {new(L(n2))} \\ "
                      + rf"g' &=& \frac{{d}}{{d{L(x)}}}\left[{L(den)}\right] = {new(L(d2))}" + r"\end{array}", "Differentiate each part."),
            _outro(bl, al, "Put f′ over g′. Now try the limit again.")]


def blowup_walk(num, den, x, a, r, l, d, bl, why):
    n0 = sp.simplify(num.subs(x, a))
    side = lambda v: "+∞" if v == sp.oo else "−∞" if v == -sp.oo else str(v)
    fr = [_intro(bl, why),
          tex_frame(rf"\text{{top}} \to {L(n0)} \ne 0,\qquad \text{{bottom}} \to 0", f"As {x} → {a}, the top settles on a nonzero number but the bottom shrinks to 0."),
          tex_frame(rf"\lim_{{{L(x)}\to {L(a)}^+}} = {new(L(r))}", f"From the right ({x} slightly bigger than {a}) the bottom is a tiny number of one sign, so the value is {side(r)}."),
          tex_frame(rf"\lim_{{{L(x)}\to {L(a)}^-}} = {new(L(l))}", f"From the left ({x} slightly smaller than {a}) the value is {side(l)}.")]
    if d == "+-":
        same = sp.simplify(r - l) == 0
        rel = "=" if same else r"\ne"
        fr.append(tex_frame(rf"{L(r)} \;{rel}\; {L(l)}",
                            "Both sides agree, so the two-sided limit exists." if same else
                            "The two sides disagree, so the two-sided limit does not exist."))
    return fr


# ------------------------------------------------------------------ table of values
def _num(v, nd=6) -> str:
    try:
        v = complex(sp.N(v))
    except SOFT_ERRORS:
        return r"\text{undefined}"
    if v != v or abs(v) == float("inf") or abs(v.imag) > 1e-12:
        return r"\text{undefined}"
    s = f"{v.real:.{nd}g}"
    if "e" in s:
        m, e = s.split("e")
        s = rf"{m}\times 10^{{{int(e)}}}"
    return s


def table_frames(f, x, a, d, val) -> list:
    """Numbers that approach the limit point from each side (or grow, for x → ∞)."""
    arr = lambda rows, head: r"\begin{array}{r|r}" + head + r" \\ \hline " + r" \\ ".join(rows) + r"\end{array}"
    ev = lambda p: _num(f.subs(x, sp.Float(p, 30)))
    if a in (sp.oo, -sp.oo):
        sg = 1 if a == sp.oo else -1
        pts = [sg * 10 ** k for k in (1, 2, 3, 4, 5)]
        rows = [f"{_num(p)} & {ev(p)}" for p in pts]
        fr = [tex_frame(arr(rows, rf"{L(x)} & f({L(x)})"), f"Let {x} grow {'larger and larger' if sg > 0 else 'more and more negative'} and watch f({x}).")]
    else:
        af = float(sp.N(a))
        hs = [0.1, 0.01, 0.001, 0.0001]
        left = [f"{_num(af - h)} & {ev(af - h)}" for h in hs]
        right = [f"{_num(af + h)} & {ev(af + h)}" for h in hs]
        mid = rf"{L(a)} & {_num(sp.S.NaN) if _undef(f, x, a) else _num(f.subs(x, a))}"
        head = rf"{L(x)} & f({L(x)})"
        fr = []
        if d in ("-", "+-"):
            fr.append(tex_frame(arr(left, head), f"Approach {a} from the left: {x} = {_num(af - 0.1)}, {_num(af - 0.01)}, …"))
        if d in ("+", "+-"):
            fr.append(tex_frame(arr(right, head), f"Approach {a} from the right: {x} = {_num(af + 0.1)}, {_num(af + 0.01)}, …"))
        if d == "+-":
            fr.append(tex_frame(arr(left + [mid] + right[::-1], head), f"Both sides together. At {x} = {a} itself f may be undefined; the limit only asks what happens near it."))
    if val is None:
        cap = "The two sides do not approach the same number, so the limit does not exist."
    elif val in (sp.oo, -sp.oo):
        cap = "The values grow without bound, so the limit is " + ("+∞." if val == sp.oo else "−∞.")
    else:
        cap = f"The values get closer and closer to {val}, so the limit is {val}."
    shown = L(val) if val is not None else r"\text{does not exist}"
    fr.append(tex_frame(rf"\lim = {shown}", cap))
    return fr


def _undef(f, x, a) -> bool:
    try:
        v = sp.simplify(f.subs(x, a))
        return v.has(sp.nan) or v.has(sp.zoo) or v.has(sp.oo) or v.has(-sp.oo)
    except SOFT_ERRORS:
        return True
