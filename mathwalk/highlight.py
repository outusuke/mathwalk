"""Mark what changed between a step's `before` and `after` LaTeX.

The two strings are parsed into small unit trees (brace groups, commands with their
arguments, \\left...\\right pairs, base^script) and diffed unit by unit, so a mark never
cuts a construct in half (``\\frac{1}{2}`` is marked whole or recursed into, never split).
Changed units are wrapped in ``\\htmlClass{hl-old}{...}`` (before) and
``\\htmlClass{hl-new}{...}`` (after). KaTeX renders that only when ``trust`` allows
``\\htmlClass``; the web page does so for that one command.

If nothing is shared between the two sides (e.g. ``1/2 + 1/3  ->  5/6``), marking everything
would be noise, so no marks are produced. Any parse problem also falls back to no marks.
"""
from __future__ import annotations

import re
from difflib import SequenceMatcher

OLD, NEW = "hl-old", "hl-new"

# commands whose arguments are plain text (spaces matter) or whose args we keep raw
_RAW_ARG = {"\\text", "\\textbf", "\\textit", "\\mathrm", "\\operatorname", "\\mathbf"}
_ARGS = {"\\frac": 2, "\\dfrac": 2, "\\tfrac": 2, "\\sqrt": 1, "\\overline": 1,
         "\\underline": 1, "\\hat": 1, "\\vec": 1, "\\bar": 1, "\\binom": 2,
         "\\mathbb": 1, "\\mathcal": 1, "\\boxed": 1, **{c: 1 for c in _RAW_ARG}}

_TOKEN = re.compile(r"\\[A-Za-z]+|\\.|\d+(?:\.\d+)?|\s+|.", re.S)


class _Unit:
    __slots__ = ("kind", "head", "kids", "key")

    def __init__(self, kind, head="", kids=()):
        self.kind, self.head, self.kids = kind, head, list(kids)
        self.key = ser([self])


def ser(units) -> str:
    out = []
    for u in units:
        k = u.kind
        if k == "leaf":
            out.append(u.head)
        elif k == "group":
            out.append("{" + ser(u.kids[0]) + "}")
        elif k == "raw":                       # \text{...}: keep text untouched
            out.append(u.head + "{" + u.kids[0] + "}")
        elif k == "cmd":
            out.append(u.head + "".join("{" + ser(a) + "}" for a in u.kids))
        elif k == "opt":                       # \sqrt[3]{x}
            out.append(u.head + "[" + u.kids[0] + "]" + "".join("{" + ser(a) + "}" for a in u.kids[1:]))
        elif k == "lr":                        # \left( ... \right)
            l, r = u.head
            out.append(l + " " + ser(u.kids[0]) + " " + r)
        elif k == "env":                       # \begin{cases} a & b \\ c & d \end{cases}
            body = " \\\\ ".join(" & ".join(ser(c) for c in row) for row in u.kids)
            out.append("\\begin{" + u.head + "} " + body + " \\end{" + u.head + "}")
        elif k == "script":                    # base ^ {..} _ {..}
            out.append(ser([u.kids[0]]) + "".join(op + ser([s]) for op, s in zip(u.head, u.kids[1:])))
    return " ".join(out)


class _Bad(Exception):
    pass


def _tokens(s: str):
    """Non-space tokens as (text, start, end) so raw arguments can be sliced from `s`."""
    return [(m.group(), m.start(), m.end()) for m in _TOKEN.finditer(s) if not m.group().isspace()]


def parse(s: str) -> list[_Unit]:
    full = _tokens(s)
    toks = [t[0] for t in full]
    pos = 0

    def parse_seq(stop: set[str]) -> list[_Unit]:
        nonlocal pos
        out: list[_Unit] = []
        while pos < len(toks):
            t = toks[pos]
            if t in stop:
                break
            out.append(parse_unit())
        return out

    def parse_group() -> list[_Unit]:
        nonlocal pos
        if pos >= len(toks) or toks[pos] != "{":
            raise _Bad
        pos += 1
        inner = parse_seq({"}"})
        if pos >= len(toks) or toks[pos] != "}":
            raise _Bad
        pos += 1
        return inner

    def raw_group() -> str:
        """Collect the tokens of a {...} argument back into text (for \\text and friends)."""
        nonlocal pos
        if pos >= len(toks) or toks[pos] != "{":
            raise _Bad
        depth, start = 0, pos
        while pos < len(toks):
            t = toks[pos]
            if t == "{":
                depth += 1
            elif t == "}":
                depth -= 1
                if depth == 0:
                    inner = s[full[start][2]:full[pos][1]]
                    pos += 1
                    return inner
            pos += 1
        raise _Bad

    def parse_atom() -> _Unit:
        nonlocal pos
        if pos >= len(toks):
            raise _Bad
        t = toks[pos]
        if t == "{":
            return _Unit("group", kids=[parse_group()])
        if t in ("}", "^", "_"):
            raise _Bad
        pos += 1
        if t == "\\left":
            if pos >= len(toks):
                raise _Bad
            ldel = toks[pos]
            pos += 1
            inner = []
            depth = 1
            while pos < len(toks):
                if toks[pos] == "\\right":
                    depth -= 1
                    if depth == 0:
                        break
                elif toks[pos] == "\\left":
                    depth += 1
                inner_unit = parse_unit()
                inner.append(inner_unit)
            if pos >= len(toks) or toks[pos] != "\\right" or pos + 1 >= len(toks):
                raise _Bad
            rdel = toks[pos + 1]
            pos += 2
            return _Unit("lr", head=("\\left" + ldel, "\\right" + rdel), kids=[inner])
        if t == "\\begin":
            name = raw_group()
            rows, row = [], []
            while True:
                row.append(parse_seq({"&", "\\\\", "\\end"}))
                if pos >= len(toks):
                    raise _Bad
                sep = toks[pos]
                pos += 1
                if sep == "&":
                    continue
                rows.append(row)
                row = []
                if sep == "\\end":
                    if raw_group() != name:
                        raise _Bad
                    break
            return _Unit("env", head=name, kids=rows)
        if t in _RAW_ARG:
            return _Unit("raw", head=t, kids=[raw_group()])
        if t == "\\sqrt" and pos < len(toks) and toks[pos] == "[":
            j = pos + 1
            while j < len(toks) and toks[j] != "]":
                j += 1
            if j >= len(toks):
                raise _Bad
            opt = s[full[pos][2]:full[j][1]]
            pos = j + 1
            return _Unit("opt", head=t, kids=[opt, parse_group()])
        if t in _ARGS:
            return _Unit("cmd", head=t, kids=[parse_group() for _ in range(_ARGS[t])])
        return _Unit("leaf", head=t)

    def parse_unit() -> _Unit:
        nonlocal pos
        if pos < len(toks) and toks[pos] in ("^", "_"):   # script with empty base
            base = _Unit("group", kids=[[]])
        else:
            base = parse_atom()
        ops, subs = [], []
        while pos < len(toks) and toks[pos] in ("^", "_"):
            ops.append(toks[pos])
            pos += 1
            if pos >= len(toks) or toks[pos] in ("}", "^", "_"):
                raise _Bad
            subs.append(parse_atom())
        if not ops:
            return base
        return _Unit("script", head=ops, kids=[base] + subs)

    out = parse_seq(set())
    if pos != len(toks):
        raise _Bad
    return out


def _wrap(cls: str, units) -> str:
    return "\\htmlClass{" + cls + "}{" + ser(units) + "}"


def _same_shape(a: _Unit, b: _Unit) -> bool:
    if a.kind != b.kind:
        return False
    if a.kind in ("cmd", "opt"):
        return a.head == b.head and len(a.kids) == len(b.kids) and (a.kind == "cmd" or a.kids[0] == b.kids[0])
    if a.kind == "lr":
        return a.head == b.head
    if a.kind == "env":
        return (a.head == b.head and len(a.kids) == len(b.kids)
                and all(len(r) == len(q) for r, q in zip(a.kids, b.kids)))
    if a.kind == "script":
        return a.head == b.head and a.kids[0].key == b.kids[0].key
    return a.kind == "group"


def _recurse(a: _Unit, b: _Unit, st: list) -> tuple[str, str]:
    """Both units have the same shape but different contents: diff inside them."""
    if a.kind == "group":
        x, y = _diff(a.kids[0], b.kids[0], st)
        return "{" + x + "}", "{" + y + "}"
    if a.kind == "lr":
        x, y = _diff(a.kids[0], b.kids[0], st)
        (l, r) = a.head
        return l + " " + x + " " + r, l + " " + y + " " + r
    if a.kind == "cmd":
        xs, ys = [], []
        for ka, kb in zip(a.kids, b.kids):
            x, y = _diff(ka, kb, st)
            xs.append("{" + x + "}")
            ys.append("{" + y + "}")
        return a.head + "".join(xs), b.head + "".join(ys)
    if a.kind == "opt":
        xs, ys = [], []
        for ka, kb in zip(a.kids[1:], b.kids[1:]):
            x, y = _diff(ka, kb, st)
            xs.append("{" + x + "}")
            ys.append("{" + y + "}")
        o = "[" + a.kids[0] + "]"
        return a.head + o + "".join(xs), b.head + o + "".join(ys)
    if a.kind == "env":
        ra, rb = [], []
        for rowa, rowb in zip(a.kids, b.kids):
            pa, pb = [], []
            for ca, cb in zip(rowa, rowb):
                x, y = _diff(ca, cb, st)
                pa.append(x)
                pb.append(y)
            ra.append(" & ".join(pa))
            rb.append(" & ".join(pb))
        wrap = lambda rows: "\\begin{" + a.head + "} " + " \\\\ ".join(rows) + " \\end{" + a.head + "}"
        return wrap(ra), wrap(rb)
    if a.kind == "script":
        base = ser([a.kids[0]])
        xs, ys = [], []
        for op, sa, sb in zip(a.head, a.kids[1:], b.kids[1:]):
            if sa.key == sb.key:
                st[0] += len(_tokens(sa.key))
                xs.append(op + sa.key)
                ys.append(op + sb.key)
            else:
                x, y = _diff([sa], [sb], st)
                xs.append(op + x)
                ys.append(op + y)
        return base + "".join(xs), base + "".join(ys)
    raise _Bad


def _diff(A: list[_Unit], B: list[_Unit], st: list) -> tuple[str, str]:
    sm = SequenceMatcher(None, [u.key for u in A], [u.key for u in B], autojunk=False)
    xs, ys = [], []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            st[0] += len(_tokens(ser(A[i1:i2])))
            xs.append(ser(A[i1:i2]))
            ys.append(ser(B[j1:j2]))
            continue
        if op == "replace" and i2 - i1 == 1 and j2 - j1 == 1 and _same_shape(A[i1], B[j1]):
            x, y = _recurse(A[i1], B[j1], st)
            xs.append(x)
            ys.append(y)
            continue
        if i2 > i1:
            xs.append(_wrap(OLD, A[i1:i2]))
        if j2 > j1:
            ys.append(_wrap(NEW, B[j1:j2]))
    return " ".join(p for p in xs if p), " ".join(p for p in ys if p)


def highlight(before: str, after: str) -> tuple[str, str]:
    """Return (before_hl, after_hl); ("", "") when there is nothing useful to mark."""
    if not before or not after or before == after:
        return "", ""
    try:
        A, B = parse(before), parse(after)
        if not A or not B:
            return "", ""
        st = [0]
        x, y = _diff(A, B, st)
        return (x, y) if st[0] else ("", "")
    except (_Bad, RecursionError, IndexError):
        return "", ""
