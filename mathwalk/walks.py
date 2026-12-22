"""Page builders (frames) for quadratics and 2x2 systems. See walkthrough.py for the frame format."""
from __future__ import annotations

import sympy as sp

from .walkthrough import balance_walk, board_frame, check_board, move, paren, result, strike, tex_frame

L = sp.latex


def new(s) -> str:
    return rf"\htmlClass{{hl-new}}{{{s}}}"


def old(s) -> str:
    return rf"\htmlClass{{hl-old}}{{{s}}}"


def par(v) -> str:
    return rf"\left({L(v)}\right)"


def cases(eqs) -> str:
    return r"\begin{cases}" + r" \\ ".join(f"{L(e.lhs)} = {L(e.rhs)}" for e in eqs) + r"\end{cases}"


def mark(ok: bool) -> str:
    return r"\checkmark" if ok else r"\times"


# --------------------------------------------------------------------------- quadratics
def factor_pairs(n: int):
    """All integer pairs (p, q), p <= q, with p*q = n (n != 0)."""
    out = set()
    for d in sp.divisors(abs(n)):
        for p, q in ((d, n // d), (-d, -n // d)):
            out.add((min(p, q), max(p, q)))
    return sorted(out)


def _pair_table(prod: int, total: int):
    pairs = factor_pairs(prod)
    hit = next(((p, q) for p, q in pairs if p + q == total), None)
    if hit is None:
        return None, ""
    shown = pairs[: pairs.index(hit) + 1][-8:]
    row = lambda p, q: rf"{p}\times {q} \;\Rightarrow\; {p + q}\;{mark(p + q == total)}"
    rows = [row(p, q) if (p, q) != hit else result(row(p, q)) for p, q in shown]
    return hit, r"\begin{array}{l}" + r" \\ ".join(rows) + r"\end{array}"


def quad_factor_walk(a, b, c, x, std, factored, zero=True) -> list:
    if not all(v.is_Integer for v in (a, b, c)) or c == 0:
        return []
    a, b, c = int(a), int(b), int(c)
    prod = c if a == 1 else a * c
    hit, table = _pair_table(prod, b)
    if not hit:
        return []
    p, q = hit
    fr = [board_frame(f"{L(std)}{' = 0' if zero else ''}", "We want to write this quadratic as a product of two brackets."),
          board_frame(rf"a = {result(a)},\quad b = {result(b)},\quad c = {result(c)}",
                    "Compare with ax² + bx + c = 0 to read off a, b and c."),
          board_frame(table, f"Find two numbers that multiply to {'c' if a == 1 else 'a·c'} = {prod} and add to b = {b}. "
                           f"Try the pairs of factors of {prod}.")]
    if a == 1:
        fr.append(board_frame(rf"{L(std)} = {result(L(sp.Mul(x + p, x + q, evaluate=False)))}",
                            f"The numbers are {p} and {q}, so the brackets are (x {'+' if p >= 0 else '−'} {abs(p)}) "
                            f"and (x {'+' if q >= 0 else '−'} {abs(q)})."))
    else:
        g1, g2 = sp.factor_terms(a * x**2 + p * x), sp.factor_terms(q * x + c)
        fr.append(board_frame(rf"{L(a * x**2)} {result(f'{p:+d}x {q:+d}x')} {c:+d}",
                            f"Split the middle term: {b}x = {p}x + {q}x."))
        fr.append(board_frame(rf"{L(g1)} + {par(g2) if g2.is_Add else L(g2)}",
                            "Factor each pair of terms. Both now contain the same bracket."))
        fr.append(board_frame(rf"{L(std)} = {result(L(factored))}", "Factor out the common bracket."))
    return fr


def _two_terms(e, x):
    """The two terms of a bracket like x + 2 or 2x - 3, highest power first, or None."""
    if not e.is_Add or len(e.args) != 2 or e.free_symbols != {x} or not e.is_polynomial(x):
        return None
    return sorted(e.args, key=lambda t: -sp.degree(t, x))


def box_expand_walk(cur, nxt) -> list:
    """(x+2)(x+3) or (x+2)^2 as a box of four products, or [] when the brackets are not that simple."""
    if cur.is_Pow and cur.exp == 2:
        left = right = cur.base
    elif cur.is_Mul and len(cur.args) == 2:
        left, right = cur.args
    else:
        return []
    syms = cur.free_symbols
    if len(syms) != 1:
        return []
    x = next(iter(syms))
    top, side = _two_terms(right, x), _two_terms(left, x)
    if not top or not side:
        return []

    def head(t, first):
        return L(t) if first or t.could_extract_minus_sign() else "+" + L(t)

    cells = [[sp.expand(r * c) for c in top] for r in side]
    grid = (r"\begin{array}{c|cc} & " + " & ".join(head(t, i == 0) for i, t in enumerate(top)) + r" \\ \hline "
            + r" \\ ".join(head(r, i == 0) + " & " + " & ".join(move(L(c)) for c in row) for i, (r, row) in enumerate(zip(side, cells)))
            + r"\end{array}")
    flat = [c for row in cells for c in row]
    parts = " ".join(head(c, i == 0) for i, c in enumerate(flat))
    same = " The two middle boxes are equal, so the middle term is twice one of them." if left == right else ""
    return [board_frame(f"{par(left)}{par(right)}" if left != right else f"{par(left)}^{{2}}", "Start from this."),
            board_frame(grid, "Put the terms of one bracket across the top and the terms of the other down the side. "
                              "Each box is its row term times its column term." + same),
            board_frame(parts, "Write down the four boxes."),
            board_frame(f"{parts} = {result(L(nxt))}", "Combine the like terms.")]


def standard_walk(lhs, rhs, std, rel="=") -> list:
    if rhs == 0:
        return [board_frame(f"{L(lhs)} {rel} 0", "Expand and combine like terms."),
                board_frame(f"{result(L(std))} {rel} 0", "Now the left side is in standard form.")]
    neg = rhs.could_extract_minus_sign()
    k = -rhs if neg else rhs
    return balance_walk(f"{L(lhs)} {rel} {L(rhs)}", L(lhs), L(rhs), "+" if neg else "-", paren(L(k), k.is_Add), L(std), "0",
                        "Move every term to one side so the other side is 0.",
                        "The right side cancels to 0, and the left side is expanded and combined.", rel=rel, green="l")


def _both(cur, wrap, new, why, done, between=()) -> list:
    out = [board_frame(f"{L(cur.lhs)} = {L(cur.rhs)}", why),
           board_frame(f"{wrap(L(cur.lhs))} = {wrap(L(cur.rhs))}", "Do the same to both sides so the equation stays balanced.")]
    return out + list(between) + [board_frame(f"{result(L(new.lhs))} = {result(L(new.rhs))}", done)]


def square_walk(cur, new) -> list:
    sq = move("2")
    return _both(cur, lambda s: rf"\left({s}\right)^{{{sq}}}", new, "Square both sides to remove the square root.",
                 "The square undoes the root on the left; the right side is multiplied out.")


def _pow(b, e) -> str:
    return rf"{L(b) if b.is_Integer else par(b)}^{{{e}}}"


def take_log_walk(cur, b, pexp, rhs, new) -> list:
    log = move(r"\log")
    between = [] if b == sp.E else [board_frame(rf"{L(pexp)}\cdot\log {_p(b)} = \log {_p(rhs)}", "The exponent comes down in front of the log.")]
    return _both(cur, lambda s: rf"{log}\left({s}\right)", new, "Take the logarithm of both sides to bring the exponent down.",
                 "Divide by the log to get the exponent alone.", between)


def same_base_walk(cur, b, pexp, n, new) -> list:
    return [board_frame(f"{L(cur.lhs)} = {L(cur.rhs)}", f"Write {L(cur.rhs)} as a power of {L(b)}."),
            board_frame(f"{L(cur.lhs)} = {result(_pow(b, L(n)))}", f"Write {L(cur.rhs)} as a power of {L(b)}."),
            board_frame(f"{strike(L(b))}^{{{L(pexp)}}} = {strike(L(b))}^{{{L(n)}}}", "The bases are equal, so they cancel and the exponents are equal."),
            board_frame(f"{result(L(new.lhs))} = {result(L(new.rhs))}", "Now solve for x.")]


def common_base_walk(cur, p, new) -> list:
    return [board_frame(f"{L(cur.lhs)} = {L(cur.rhs)}", "The bases are equal, so the exponents must be equal."),
            board_frame(f"{strike(L(p))}^{{{L(cur.lhs.exp)}}} = {strike(L(p))}^{{{L(cur.rhs.exp)}}}", "Cancel the equal bases."),
            board_frame(f"{result(L(new.lhs))} = {result(L(new.rhs))}", "The exponents are equal.")]


def exponentiate_walk(arg, c, val) -> list:
    e, gone = move("e"), strike(r"e^{\log}")
    return [board_frame(rf"\log\left({arg}\right) = {c}", "Rewrite in exponential form."),
            board_frame(rf"{e}^{{\log\left({arg}\right)}} = {e}^{{{c}}}", "Do the same to both sides so the equation stays balanced."),
            board_frame(rf"{gone}\left({arg}\right) = e^{{{c}}}", "The e and the log undo each other on the left."),
            board_frame(rf"{arg} = {result(val)}", "The argument equals e to the power c.")]


def zero_product_walk(eq, cases) -> list:
    return [board_frame(sp.latex(eq), "If a product is 0, at least one factor must be 0."),
            board_frame(_or([result(sp.latex(c)) for c in cases]), "Set each factor equal to 0.")]


def split_abs_walk(cur, inner, v, cases) -> list:
    pm = move(r"\pm")
    out = [board_frame(sp.latex(cur), "The distance from 0 is v, so the inside is v or −v." if v != 0 else "Only 0 is 0 away from 0.")]
    if v != 0:
        out.append(board_frame(f"{L(inner)} = {pm}{L(v)}", "Keep both signs."))
    return out + [board_frame(_or([result(sp.latex(c)) for c in cases]), "Split into two equations." if v != 0 else "One equation.")]


def ineq_square_walk(cur, x, p, q, new, rel, half) -> list:
    h2 = L(half**2)
    pair = move(rf"+ {h2}") + move(rf"- {h2}")
    tail = "" if q == 0 else (f" + {L(q)}" if q > 0 else f" - {L(-q)}")
    return [board_frame(f"{L(cur.lhs)} {rel} 0", "Complete the square."),
            board_frame(f"{L(x**2 + p*x)} {pair}{tail} {rel} 0", "Add and subtract the same number, so nothing changes."),
            board_frame(f"{result(L(new.lhs))} {rel} 0", "The first three terms are the square of a bracket.")]


def ineq_shift_walk(split_tex, base, half, s, rel_lo, rel_hi, greater, final_tex) -> list:
    m = move(rf"-\,{L(half)}" if half > 0 else rf"+\,{L(-half)}")
    b = L(base)
    if greater:
        both = f"{b} {m} {rel_lo} {L(-s)} {m}{OR}{b} {m} {rel_hi} {L(s)} {m}"
    else:
        both = f"{L(-s)} {m} {rel_lo} {b} {m} {rel_hi} {L(s)} {m}"
    return [board_frame(split_tex, "Get x alone."),
            board_frame(both, "Do the same to every part so the inequality stays balanced."),
            board_frame(result(final_tex.replace(" and ", r" \;\text{and}\; ")), "Now x is alone.")]


def roots_walk(eq, var, roots) -> list:
    return [board_frame(sp.latex(eq), f"Solve for {var}."),
            board_frame(_or([f"{L(var)} = {result(L(r))}" for r in roots]), "These are the solutions.")]


def put_back_walk(u, xk, roots, finish=None) -> list:
    """finish: optional (symbol, solutions) to end on x = ... instead of the put-back equations."""
    out = []
    for r in roots:
        out += [board_frame(f"{L(u)} = {L(r)}", f"Put {fmt(xk)} back in place of {u}."),
                board_frame(f"{move(L(xk))} = {L(r)}", f"Write {fmt(xk)} where {u} was.")]
    if finish:
        v, sols = finish
        return out + [board_frame(_or([result(f"{L(v)} = {L(q)}") for q in sols]), f"Solve each equation for {L(v)}.")]
    return out + [board_frame(_or([f"{result(L(xk))} = {L(r)}" for r in roots]), f"Now solve each equation for {fmt(xk)}.")]


def cramer_det_walk(name, p, q, r, t, val) -> list:
    col = {"D_x": (0, 2), "D_y": (1, 3)}.get(name, ())
    cell = lambda i, v: move(L(v)) if i in col else L(v)
    table = rf"\begin{{vmatrix}} {cell(0, p)} & {cell(1, q)} \\ {cell(2, r)} & {cell(3, t)} \end{{vmatrix}}"
    why = ("Write the coefficients as a 2×2 table." if not col else
           f"Write the coefficients as a table, but put the constants in the {'x' if name == 'D_x' else 'y'} column.")
    return [board_frame(f"{name} = {table}", why),
            board_frame(rf"{name} = {move(par(p))}\cdot{move(par(t))} - {move(par(q))}\cdot{move(par(r))}",
                        "Top-left × bottom-right, minus top-right × bottom-left."),
            board_frame(f"{name} = {result(L(val))}", "Work it out.")]


def cramer_solve_walk(d, dx, dy, x, y, sx, sy) -> list:
    stack = lambda a, b: rf"\begin{{gathered}}{a} \\ {b}\end{{gathered}}"
    frac = lambda top, bot: rf"\dfrac{{{top}}}{{{bot}}}"
    return [board_frame(stack(f"{L(x)} = {frac('D_x', 'D')}", f"{L(y)} = {frac('D_y', 'D')}"), "Divide each determinant by D."),
            board_frame(stack(f"{L(x)} = {frac(move(L(dx)), move(L(d)))}", f"{L(y)} = {frac(move(L(dy)), move(L(d)))}"), "Put the numbers in."),
            board_frame(stack(f"{L(x)} = {result(L(sx))}", f"{L(y)} = {result(L(sy))}"), "Divide.")]


def back_sub_walk(v, expr, u, uval, vval) -> list:
    put = L(expr, symbol_names={u: move(par(uval))})
    return [board_frame(f"{L(v)} = {L(expr)}", f"Put {u} = {uval} back in."),
            board_frame(f"{L(v)} = {put}", f"Write {uval} in place of {u}."),
            board_frame(f"{L(v)} = {result(L(vval))}", "Work it out.")]


def back_sub_eq_walk(eq, var, val, back) -> list:
    put = L(eq.lhs, symbol_names={var: move(par(val))})
    return [board_frame(f"{L(eq.lhs)} = {L(eq.rhs)}", f"Put {var} = {val} into this equation."),
            board_frame(f"{put} = {L(eq.rhs)}", f"Write {val} in place of {var}."),
            board_frame(f"{result(L(back.lhs))} = {L(back.rhs)}", "Work out the left side.")]


def quad_disc_walk(a, b, c, D) -> list:
    meaning = ("D > 0: two different real solutions." if D > 0 else
               "D = 0: one repeated real solution." if D == 0 else "D < 0: no real solutions (the solutions are complex).")
    return [board_frame(r"D = b^2 - 4ac", "The discriminant D tells us what kind of solutions to expect."),
            board_frame(rf"D = {move(par(b))}^2 - 4\cdot{move(par(a))}\cdot{move(par(c))}", "Put b, a and c in place of the letters."),
            board_frame(rf"D = {L(b**2)} - {par(4*a*c)}", "Square b and multiply out 4ac."),
            board_frame(rf"D = {result(L(D))}", meaning)]


def quad_formula_walk(a, b, c, D) -> list:
    put = lambda g: rf"x = \dfrac{{-{g(par(b))} \pm \sqrt{{{g(L(D))}}}}}{{2\cdot{g(par(a))}}}"
    return [board_frame(r"x = \dfrac{-b \pm \sqrt{D}}{2a}", "The quadratic formula, where D = b² − 4ac."),
            board_frame(put(move), "Put b, D and a in place of the letters."),
            board_frame(put(result), "Every letter now has its number.")]


OR = r"\quad\text{or}\quad "


def _or(parts) -> str:
    """Solutions one under the other, so a phone never has to scroll sideways."""
    return r"\begin{gathered}" + r" \\ \text{or} \\ ".join(parts) + r"\end{gathered}" if len(parts) > 1 else parts[0]


def _sum(n0, s, op, g=str) -> str:
    sign = {"pm": r"\pm", "-": "-", "+": "+"}[op]
    if n0 == 0:
        return {"pm": rf"\pm {g(L(s))}", "-": rf"-{g(L(s))}", "+": g(L(s))}[op]
    return rf"{g(L(n0))} {sign} {g(L(s))}"


def _roots_walk(start, n0, s, den, roots) -> list:
    over = lambda top, d, g=str: top if den is None or d == 1 else rf"\dfrac{{{top}}}{{{g(L(d))}}}"
    out = [board_frame(start, "Start from the formula with the numbers in it."),
           board_frame(rf"x = {over(_sum(n0, s, 'pm', result), den, result)}",
                       "Work out each piece: the sign, the square root and the denominator.")]
    k = 1
    if den is not None and s != 0 and n0.is_Integer and den.is_Integer and s.as_coeff_Mul()[0].is_Integer:
        k = int(sp.igcd(int(n0), int(s.as_coeff_Mul()[0]), abs(int(den))))
    if k > 1:
        n0, s, d1 = n0 / k, s / k, den / k
        bottom = strike(k) if d1 == 1 else rf"{strike(k)}\cdot {par(d1) if d1 < 0 else L(d1)}"
        out.append(board_frame(rf"x = \dfrac{{{strike(k)}\left({_sum(n0, s, 'pm')}\right)}}{{{bottom}}}",
                               f"The top and the bottom are both multiples of {k}: cancel the {k}."))
        den = d1
        out.append(board_frame(rf"x = {result(over(_sum(n0, s, 'pm'), den))}", "What is left."))
    joined = lambda g: _or([f"x = {g(L(r))}" for r in roots])
    if len(roots) == 2:
        split = _or([f"x = {over(_sum(n0, s, op), den)}" for op in "-+"])
        if split != joined(str):
            out.append(board_frame(split, "The ± gives two solutions: one with − and one with +."))
    out.append(board_frame(joined(result), "Simplify each solution."))
    return out


def quad_roots_walk(a, b, D, roots) -> list:
    return _roots_walk(rf"x = \dfrac{{-{par(b)} \pm \sqrt{{{L(D)}}}}}{{2\cdot{par(a)}}}", -b, sp.sqrt(D), 2 * a, roots)


def _p(v) -> str:
    return par(v) if v < 0 else L(v)


def pq_formula_walk(p, q) -> list:
    put = lambda g: rf"x = -\frac{{{g(_p(p))}}}{{2}} \pm \sqrt{{\left(\frac{{{g(_p(p))}}}{{2}}\right)^2 - {g(_p(q))}}}"
    return [board_frame(r"x = -\frac{p}{2} \pm \sqrt{\left(\frac{p}{2}\right)^2 - q}", "The PQ formula."),
            board_frame(put(move), "Put p and q in place of the letters."),
            board_frame(put(result), "Every letter now has its number.")]


def pq_radicand_walk(p, q, half, rad) -> list:
    root = lambda inner: rf"x = -{_p(half)} \pm \sqrt{{{inner}}}"
    return [board_frame(rf"x = -\frac{{{_p(p)}}}{{2}} \pm \sqrt{{\left(\frac{{{_p(p)}}}{{2}}\right)^2 - {_p(q)}}}",
                        "The PQ formula with p and q put in."),
            board_frame(rf"x = -{result(_p(half))} \pm \sqrt{{{result(L(half**2))} - {_p(q)}}}", "Work out p/2 and square it."),
            board_frame(root(result(L(rad))), "Subtract q: this is the number under the root.")]


def pq_roots_walk(half, rad, roots) -> list:
    return _roots_walk(rf"x = -{_p(half)} \pm \sqrt{{{L(rad)}}}", -half, sp.sqrt(rad), None, roots)


def sq_perfect_walk(lhs, rhs_tex, base, rhs) -> list:
    sq = rf"\left({L(base)}\right)^2"
    out = [board_frame(f"{L(lhs)} = {rhs_tex}", "The left side has the shape of a square."),
           board_frame(f"{result(sq)} = {rhs_tex}", f"The left side is the square of ({fmt(base)}).")]
    if rhs_tex != L(rhs):
        out.append(board_frame(f"{sq} = {result(L(rhs))}", "Work out the right side."))
    return out


def sq_root_walk(base, rhs, eqs) -> list:
    sq, pm = rf"\left({L(base)}\right)^2", r"\pm" if rhs != 0 else ""
    root_l, root_r = move(rf"\sqrt{{{sq}}}"), move(rf"\sqrt{{{L(rhs)}}}")
    out = [board_frame(f"{sq} = {L(rhs)}", "Take the square root of both sides."),
           board_frame(f"{root_l} = {pm}{root_r}", "Take the square root of both sides" + (", and keep both signs on the right." if pm else ".")),
           board_frame(rf"{result(L(base))} = {pm}\sqrt{{{L(rhs)}}}", "On the left the root and the square cancel out.")]
    if pm:
        out.append(board_frame(_or([result(sp.latex(e)) for e in eqs]), "Work out the root and split the ±."))
    return out


def approx_check_walk(eq, roots, x) -> list:
    out = []
    for r in roots:
        names = {x: rf"\left({L(r)}\right)"}
        lv, rv = sp.N(eq.lhs.subs(x, r), 4), sp.N(eq.rhs.subs(x, r), 4)
        ok = abs(sp.N(eq.lhs.subs(x, r) - eq.rhs.subs(x, r), 20)) < 1e-9
        out += check_board([(L(eq.lhs, symbol_names=names), L(eq.rhs, symbol_names=names)), (L(lv), L(rv))], ok,
                           f"Check x ≈ {sp.N(r, 4)}: put it in place of x and work out each side.",
                           "Both sides agree, so this solution is correct." if ok else "The sides differ, so this is not a solution.",
                           margin=f"x ≈ {sp.N(r, 4)}")
    return out


def quad_check_walk(eq, roots, x) -> list:
    out = []
    for r in roots:
        sub_l = L(eq.lhs, symbol_names={x: rf"\left({L(r)}\right)"})
        sub_r = L(eq.rhs, symbol_names={x: rf"\left({L(r)}\right)"})
        lv, rv = sp.simplify(sp.expand(eq.lhs.subs(x, r))), sp.simplify(sp.expand(eq.rhs.subs(x, r)))
        ok = sp.simplify(lv - rv) == 0
        out += check_board([(sub_l, sub_r), (L(lv), L(rv))], ok, f"Check x = {r}: put it in place of x in the original equation.",
                           "Both sides are equal, so this solution is correct." if ok else "The sides differ, so this is not a solution.",
                           margin=f"x = {r}")
    return out


# --------------------------------------------------------------------------- systems
def _cross(expr, v) -> str:
    """LaTeX of a sum with the terms that contain v crossed out in red."""
    out = ""
    for i, t in enumerate(expr.as_ordered_terms()):
        neg = t.could_extract_minus_sign()
        body = L(-t if neg else t)
        body = strike(body) if t.has(v) else body
        out += ("-" if neg else "") + body if i == 0 else (" - " if neg else " + ") + body
    return out


def sys_scale_walk(std, m1, m2, scaled, why) -> list:
    mult = [rf"{move(L(m))}\cdot\left({L(e.lhs)}\right) = {move(L(m))}\cdot\left({L(e.rhs)}\right)" for m, e in zip((m1, m2), std)]
    done = [result(f"{L(e.lhs)} = {L(e.rhs)}") for e in scaled]
    return [board_frame(cases(std), why),
            board_frame(r"\begin{cases}" + r" \\ ".join(mult) + r"\end{cases}", "Multiply every term of each equation, on both sides."),
            board_frame(r"\begin{cases}" + r" \\ ".join(done) + r"\end{cases}", "Expand the brackets.")]


def sys_add_walk(s1, s2, added, e_var) -> list:
    arr = lambda rows: r"\begin{array}{rl}" + r" \\ ".join(rows) + r"\end{array}"
    top = [f"{_cross(s1.lhs, e_var)} & {{}}= {L(s1.rhs)}", rf"{move('+')}{_cross(s2.lhs, e_var)} & {{}}= {L(s2.rhs)}"]
    return [board_frame(cases([s1, s2]), f"The {e_var}-terms are now opposites, so adding the equations will remove {e_var}."),
            board_frame(arr(top + [r"\hline " + result(L(added.lhs)) + " & {}= " + result(L(added.rhs))]),
                        f"Add the left sides and add the right sides. The {e_var}-terms cancel.")]


def sys_sub_walk(v, expr, other, subd) -> list:
    names = {v: move(rf"\left({L(expr)}\right)")}
    return [board_frame(f"{L(v)} = {L(expr)}", f"We will replace {v} by this expression."),
            board_frame(f"{L(other.lhs, symbol_names=names)} = {L(other.rhs, symbol_names=names)}",
                        f"In the other equation, write ({L(expr)}) in place of {v}."),
            board_frame(result(f"{L(subd.lhs)} = {L(subd.rhs)}"), "Now there is only one unknown left.")]


def sys_check_walk(std, sx, sy, x, y) -> list:
    out = []
    for i, e in enumerate(std, 1):
        names = {x: rf"\left({L(sx)}\right)", y: rf"\left({L(sy)}\right)"}
        lv, rv = e.lhs.subs({x: sx, y: sy}), e.rhs.subs({x: sx, y: sy})
        out += check_board([(L(e.lhs, symbol_names=names), L(e.rhs, symbol_names=names)), (L(lv), L(rv))],
                           sp.simplify(lv - rv) == 0, f"Equation {i}: put {x} = {sx} and {y} = {sy} in.", f"Equation {i} holds.",
                           margin=f"equation {i}")
    return out


# --------------------------------------------------------------------------- inequalities (number line)
from .models import fmt  # noqa: E402
from .walkthrough import numline_frame  # noqa: E402

_OPSYM = {"<": "<", "<=": "≤", ">": ">", ">=": "≥"}


def _lab(v) -> str:
    return fmt(v).replace("sqrt(", "√(").replace("**", "^")


def answer_marks(ans):
    """(marks, intervals) of a real set, for the final shaded number line."""
    pts = set()
    for p in (ans.args if isinstance(ans, sp.Union) else [ans]):
        if isinstance(p, sp.Interval):
            pts |= {e for e in (p.start, p.end) if e not in (sp.oo, -sp.oo)}
        elif isinstance(p, sp.FiniteSet):
            pts |= set(p)
    pts = sorted(pts, key=lambda v: float(sp.N(v)))
    bounds = [-sp.oo] + pts + [sp.oo]
    ivs = []
    for lo, hi in zip(bounds, bounds[1:]):
        t = (hi - 1 if lo == -sp.oo and hi != sp.oo else lo + 1 if hi == sp.oo and lo != -sp.oo
             else 0 if lo == -sp.oo else (lo + hi) / 2)
        ivs.append({"sign": "", "state": "good" if ans.contains(t) == sp.true else "plain", "test": None})
    marks = [{"label": _lab(p), "style": "closed" if ans.contains(p) == sp.true else "open"} for p in pts]
    return marks, ivs


def ineq_answer_frame(ans, caption) -> dict:
    marks, ivs = answer_marks(ans)
    return numline_frame(marks, ivs, caption)


def ineq_sign_walk(lead_latex, op, x, pts, holes, tests, want, ans) -> list:
    """Pager for the sign-table step. `tests`: [(test_value, value_of_expression, sign)] one per interval."""
    n = len(pts)
    base = [{"label": _lab(p), "style": "hole" if p in holes else "open"} for p in pts]
    plain = lambda: [{"sign": "", "state": "plain", "test": None} for _ in range(n + 1)]
    word = "positive (> 0)" if want > 0 else "negative (< 0)"
    fr = [tex_frame(lead_latex, f"We want to know where the expression is {word}. It can only change sign at the critical points."),
          numline_frame(base, plain(), f"Mark the critical points on a number line. They cut it into {n + 1} intervals.")]
    ivs = plain()
    for i, (t, val, sg) in enumerate(tests):
        for j in range(n + 1):
            if ivs[j]["state"] == "active":
                ivs[j]["state"] = "plain"
        ivs[i] = {"sign": "", "state": "active", "test": {"label": _lab(t)}}
        fr.append(numline_frame(base, [dict(v) for v in ivs],
                                f"Pick a number in this interval, {x} = {_lab(t)}, and put it in the expression.",
                                focus=i))
        ivs[i] = {"sign": "+" if sg > 0 else "−", "state": "active", "test": {"label": _lab(t)}}
        fr.append(numline_frame(base, [dict(v) for v in ivs],
                                f"The value is {_lab(val)}, which is {'positive' if sg > 0 else 'negative'}, so the sign here is "
                                f"{'+' if sg > 0 else '−'}.", callout=f"{x} = {_lab(t)}  →  {_lab(val)}", focus=i))
    done = [{"sign": "+" if sg > 0 else "−", "state": "good" if sg == want else "bad", "test": None} for _, _, sg in tests]
    fr.append(numline_frame(base, done, f"We need {word.split()[0]} values (the expression {_OPSYM[op]} 0), "
                                        f"so we keep the intervals marked in colour."))
    closed = any(m["style"] == "closed" for m in answer_marks(ans)[0])
    cap = ("Because of the ‘=’, the zeros of the top are included: a filled circle means the point is included, an empty circle means it is not."
           if closed else "The inequality is strict, so every circle stays empty: the critical points themselves are not included.")
    if holes:
        cap += " A point where the denominator is 0 is never included."
    fr.append(ineq_answer_frame(ans, cap))
    return fr


def ineq_const_walk(lead_latex, op, x, val, sg, keep) -> list:
    """No critical points: one interval, one test."""
    one = lambda sign, state, test: [{"sign": sign, "state": state, "test": test}]
    v = fmt(sp.nsimplify(sp.simplify(val)))
    word = "positive" if sg > 0 else "negative"
    return [tex_frame(lead_latex, "The expression never equals 0, so it cannot change sign: it has the same sign for every x."),
            numline_frame([], one("", "active", {"label": "0"}), f"So one test is enough. Put {x} = 0 in the expression."),
            numline_frame([], one("+" if sg > 0 else "−", "active", {"label": "0"}), f"The value is {v}, which is {word}.",
                          callout=f"{x} = 0  →  {v}"),
            numline_frame([], one("+" if sg > 0 else "−", "good" if keep else "bad", None),
                          f"The expression is {word} everywhere, so the inequality is true for "
                          f"{'every real number' if keep else 'no real number'}.")]


def i_squared_walk(before_tex, top, bottom, after_tex):
    """Put -1 (red) in place of each power of i, then the tidied result (green). bottom is None for a plain sum."""
    unit = sp.Symbol("i")
    names = {}

    def swap(e):
        v = [1, unit, -1, -unit][int(e.exp) % 4]
        s = sp.Symbol(f"_p{len(names)}")
        names[s] = move(paren(L(v)))
        return s

    def sub(e):
        return L(e.replace(lambda t: t.is_Pow and t.base == unit and t.exp.is_Integer and t.exp > 1, swap), symbol_names=names)

    shown = sub(top) if bottom is None else rf"\dfrac{{{sub(top)}}}{{{sub(bottom)}}}"
    return [board_frame(before_tex, "Start from this."),
            board_frame(shown, "Every i² is −1, every i³ is −i."),
            board_frame(result(after_tex), "Collect the parts.")]


def _stack(lines):
    return r"\begin{gathered}" + r" \\ ".join(lines) + r"\end{gathered}"


def forbidden_walk(x, dens, bad):
    """Each denominator set to 0 (red), then the forbidden values (green)."""
    zero = [rf"{L(d)} = {move('0')}" for d in dict.fromkeys(dens)]
    return [board_frame(_stack(zero), "A denominator can't be 0."),
            board_frame(result(_stack([rf"{L(x)} \neq {L(b)}" for b in bad])), "Remember these for the end.")]


def domain_walk(x, args, parts, dom_tex):
    """Each logarithm argument > 0 (red) with the x it allows (green), then where all of them hold."""
    rows = [rf"{L(a)} > {move('0')} \;\Rightarrow\; {result(p)}" for a, p in zip(args, parts)]
    frames = [board_frame(_stack(rows), "Every argument must be positive.")]
    if len(args) > 1:
        frames.append(board_frame(result(dom_tex), "All of them must hold."))
    return frames


def keep_walk(x, cands, good, why):
    """Every candidate, the rejected ones crossed out in red and the kept ones green."""
    def line(r):   # a long exact root would not fit a phone, so show its size instead
        return rf"{L(x)} = {L(r)}" if len(L(r)) < 18 else rf"{L(x)} \approx {L(sp.N(r, 4))}"
    rows = [result(line(r)) if r in good else strike(line(r)) + r"\;" for r in cands]
    return [board_frame(_stack(rows), why)]


def combine_logs_walk(before_tex, powered, after_tex):
    """powered: (c, a) pairs with c != 1. Power rule rows (green), then the single logarithm (green)."""
    frames = [board_frame(before_tex, "Start from this.")]
    if powered:
        rows = [rf"{L(c)}\log {paren(L(a), a.is_Add)} = {result(rf'\log {paren(L(sp.Pow(a, c, evaluate=False)), True)}')}" for c, a in powered]
        frames.append(board_frame(_stack(rows), "A number in front goes up as a power."))
    frames.append(board_frame(result(after_tex), "Add logs by multiplying, subtract them by dividing."))
    return frames


def collect_walk(l, r, mid, x, rel):
    """x-terms to the left, numbers to the right: what is taken from both sides (red), then the result (green)."""
    gone = [t for t in (r.coeff(x) * x, l.subs(x, 0)) if t != 0]
    cut = "".join(move(rf"- {paren(L(t), t.is_Add or t.could_extract_minus_sign())}") for t in gone)
    return [board_frame(rf"{L(l)} {rel} {L(r)}", "Start from this."),
            board_frame(rf"{L(l)} {cut} {rel} {L(r)} {cut}", "Take the same thing from both sides."),
            board_frame(result(rf"{L(mid.lhs)} {rel} {L(mid.rhs)}"), "Collect the like terms.")]


def let_walk(before_tex, u, expr, after_tex):
    """Name a repeated expression u (red), then the equation written in u (green)."""
    return [board_frame(before_tex, "Start from this."),
            board_frame(rf"\text{{let }} {L(u)} = {move(L(expr))}", f"Give {fmt(expr)} a short name."),
            board_frame(result(after_tex), f"Write the equation in {L(u)}.")]


def pair_check_walk(eqs, syms, pairs):
    """Each solution put into every equation (red), then both sides worked out and ticked (green)."""
    out = []
    for m in pairs:
        names = {s: move(par(v)) for s, v in zip(syms, m)}
        put = [rf"{L(e.lhs, symbol_names=names)} = {L(e.rhs, symbol_names=names)}" for e in eqs]
        done = [result(rf"{L(sp.simplify(e.lhs.subs(dict(zip(syms, m)))))} = {L(sp.simplify(e.rhs.subs(dict(zip(syms, m)))))} \;\checkmark")
                for e in eqs]
        who = ", ".join(f"{s} = {v}" for s, v in zip(syms, m))
        out += [board_frame(_stack(put), f"Put {who} into both equations."), board_frame(_stack(done), "Both sides match.")]
    return out


def conjugate_walk(before_tex, top, bottom, conj):
    """Multiply top and bottom by the conjugate (red). top, bottom and conj are LaTeX, brackets included."""
    times = move(rf"\cdot {conj}")
    return [board_frame(before_tex, "Start from this."),
            board_frame(rf"\dfrac{{{top}\,{times}}}{{{bottom}\,{times}}}", "Multiply the top and the bottom by the same thing: the conjugate of the bottom.")]
