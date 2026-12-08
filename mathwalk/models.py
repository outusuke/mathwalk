"""Data model + formatting helpers shared by every solver module."""
from __future__ import annotations

import contextvars
import json
import re
from contextlib import contextmanager
from dataclasses import dataclass, field, asdict
from typing import Any

import sympy as sp
from .errors import SOFT_ERRORS
from sympy.printing.latex import LatexPrinter
from sympy.printing.str import StrPrinter

from .highlight import highlight
from .walkthrough import default_walk, wrap_specialized, title_for, dec_str


class _StepPrinter(StrPrinter):
    """Readable plain-text printer (d/dx[...] instead of Derivative(...))."""

    def _print_Derivative(self, expr):
        var = self._print(expr.variables[0])
        return f"d/d{var}[{self._print(expr.expr)}]"

    def _print_Exp1(self, expr):
        return "e"      # the parser reads a bare e as Euler's number, so the text still round-trips

    def _print_factorial(self, expr):
        arg = expr.args[0]
        text = self._print(arg)
        return f"{text}!" if arg.is_Symbol or (arg.is_Integer and arg >= 0) else f"({text})!"


# ---- decimal mode: numbers that were typed as decimals stay decimals (exact Rationals underneath) ----------------
_DEC = contextvars.ContextVar("mathwalk_decimal_mode", default=False)


@contextmanager
def decimal_mode(on: bool = True):
    """Inside the block fmt()/fmt_latex() print terminating Rationals as decimals (25/2 -> 12.5) and write
    multiplication/division of plain numbers as 12.5·2 and 12.5 ÷ 2.5, instead of fractions."""
    tok = _DEC.set(on)
    try:
        yield
    finally:
        _DEC.reset(tok)


def _factors(expr):
    """[(is_division, number)] if every factor of the product is a number or 1/number, else None."""
    out = []
    for a in expr.args:
        if a.is_Number:
            out.append((False, a))
        elif a.is_Pow and a.exp == -1 and a.base.is_Number:
            out.append((True, a.base))
        else:
            return None
    return out


def _join_factors(parts, mul: str, div: str, show):
    """Join numbers with `mul` / `div`; negative or fractional operands after the first get brackets."""
    sign = ""
    if parts and not parts[0][0] and parts[0][1] == -1 and len(parts) > 1:
        sign, parts = "-", parts[1:]
    out = ""
    for i, (is_div, n) in enumerate(parts):
        t = show(n)
        lead = i == 0 and not is_div
        if not lead and (t.startswith("-") or "/" in t or "frac" in t):
            t = f"({t})"
        if i == 0:
            out = ("1" + div if is_div else "") + t
        else:
            out += (div if is_div else mul) + t
    return sign + out


class _DecStr(_StepPrinter):
    def _print_Rational(self, e):
        t = dec_str(e)
        return t if t is not None else super()._print_Rational(e)

    def _print_Mul(self, expr):
        parts = _factors(expr)
        if parts is None:
            return super()._print_Mul(expr)
        return _join_factors(parts, "*", "/", self._print)


class _DecLatex(LatexPrinter):
    def _print_Rational(self, e):
        t = dec_str(e)
        return t if t is not None else super()._print_Rational(e)

    def _print_Mul(self, expr):
        parts = _factors(expr)
        if parts is None:
            return super()._print_Mul(expr)
        return _join_factors(parts, r" \cdot ", r" \div ", self._print)


class Ratio:
    """A fraction n/d kept un-simplified for display (e.g. (x-2)(x+2)/(x-2) before cancelling)."""

    def __init__(self, n, d):
        self.n, self.d = n, d

    @property
    def expr(self):
        return self.n / self.d


def _wrap(e):
    t = fmt(e)
    return f"({t})" if (e.is_Add or e.is_Mul) and not e.is_Number else t


def fmt(obj: Any, ordered: bool = True) -> str:
    """Plain-text rendering of an expression, equation, or list of equations."""
    if isinstance(obj, str):
        return obj
    if isinstance(obj, Ratio):
        return fmt(obj.n) if obj.d == 1 else f"{_wrap(obj.n)}/{_wrap(obj.d)}"
    if isinstance(obj, (list, tuple)):
        return "   or   ".join(fmt(o, ordered) for o in obj)
    if isinstance(obj, sp.Equality):
        return f"{fmt(obj.lhs, ordered)} = {fmt(obj.rhs, ordered)}"
    settings = {} if ordered else {"order": "none"}
    return (_DecStr if _DEC.get() else _StepPrinter)(settings).doprint(obj).replace("**", "^")


_PLAIN_OK = re.compile(r"^[\w\s\^\*\+\-/\(\).=<>≠≤≥]+$")
_CHECK = re.compile(r"^([^:]*?):\s*(-?[\d./]+)\s*=\s*(-?[\d./]+)\s*(✓|✗)\s*$")
_APPROX = re.compile(r"\s*≈\s*(-?[\d.]+)\s*$")          # optional trailing '≈ 3.729' on a piece
_REL = re.compile(r"(≠|≤|≥|<=|>=|=|<|>)")
_REL_TEX = {"=": "=", "≠": r"\neq", "≤": r"\le", "≥": r"\ge", "<=": r"\le", ">=": r"\ge", "<": "<", ">": ">"}
_SYM_TEX = {"≠": r"\neq", "≈": r"\approx", "≤": r"\le", "≥": r"\ge", "∪": r"\cup", "∞": r"\infty", "✓": r"\checkmark",
            "→": r"\to", "−": "-", "π": r"\pi", "θ": r"\theta", "·": r"\cdot", "×": r"\times", "±": r"\pm", "²": "^{2}", "³": "^{3}"}


def _as_text(s: str) -> str:
    """\\text{} for words, real math commands for symbols (KaTeX rejects e.g. ≠ inside \\text)."""
    s = s.replace("*", "·").replace("{", "(").replace("}", ")").replace("%", r"\%").replace("_", " ").replace("#", " ").replace("&", " ")
    out, run = [], ""
    for ch in s:
        if ch in _SYM_TEX:
            if run:
                out.append(rf"\text{{{run}}}")
                run = ""
            out.append(_SYM_TEX[ch] + " ")
        else:
            run += ch
    if run:
        out.append(rf"\text{{{run}}}")
    return "".join(out)


def _endpoint_tex(t: str) -> str:
    t = t.strip().replace("−", "-")
    neg = t.startswith("-")
    core = t[1:].strip() if neg else t
    if core == "∞":
        return (r"-\infty" if neg else r"\infty")
    from .parser import parse
    return sp.latex(parse(t))


def _intervals_tex(s: str):
    """'(-∞, -sqrt(2)) ∪ (sqrt(2), ∞)' -> LaTeX, or None if s is not a union of intervals."""
    out = []
    for piece in re.split(r"\s*∪\s*", s.strip()):
        piece = piece.strip()
        if len(piece) < 5 or piece[0] not in "([" or piece[-1] not in ")]":
            return None
        inner, depth, cut = piece[1:-1], 0, None
        for i, ch in enumerate(inner):
            depth += (ch == "(") - (ch == ")")
            if ch == "," and depth == 0:
                cut = i
                break
        if cut is None:
            return None
        try:
            out.append(f"{piece[0]}{_endpoint_tex(inner[:cut])}, {_endpoint_tex(inner[cut + 1:])}{piece[-1]}")
        except SOFT_ERRORS:
            return None
    return r" \cup ".join(out)


def plain_to_latex(s: str) -> str:
    """Steps sometimes hand over plain text such as 'x = 3/2 - sqrt(5)   or   x = 1'. Raw text would show up in
    LaTeX as italic letters with literal * and sqrt(, so: parse each 'lhs = rhs' piece, else fall back to \\text."""
    if "\\" in s or not s.strip():
        return s
    if "," in s and re.match(r"^\s*[\(\[]", s) and re.search(r"[\)\]]\s*$", s) and "=" not in s:
        iv = _intervals_tex(s)
        if iv:
            return iv
    if re.search(r"\s+and\s+", s) or _CHECK.search(s):       # numeric checks: 'x = r ≈ 3.7: 1.000 = 1.000 ✓'
        segs, ok = [], True
        for seg in re.split(r"\s+and\s+", s.strip()):
            m = _CHECK.match(seg)
            if not m:
                ok = False
                break
            segs.append(plain_to_latex(m.group(1)) + rf":\; {m.group(2)} = {m.group(3)}\;" + (r"\checkmark" if m.group(4) == "✓" else r"\times"))
        if ok and segs:
            return r" \quad\text{and}\quad ".join(segs)
    sep = r",\s+(?=[A-Za-z]\s*(?:=|≠|≤|≥|<|>))"
    comma = bool(re.search(sep, s))
    pieces = re.split(sep if comma else r"\s+or\s+", s.strip())
    out, names = [], []
    for p in pieces:
        approx = ""
        m = _APPROX.search(p)
        if m:
            p, approx = p[:m.start()], rf" \approx {m.group(1)}"
        p = p.strip()
        parts = _REL.split(p)
        ok = (_PLAIN_OK.match(p) and len(parts) == 3 and not re.search(r"[A-Za-z]{2,}\s+[A-Za-z]{2,}", p))
        if ok:
            try:
                from .parser import parse
                out.append(f"{sp.latex(parse(parts[0]))} {_REL_TEX[parts[1]]} {sp.latex(parse(parts[2]))}{approx}")
                names.append(parts[0].strip())
                continue
            except SOFT_ERRORS:
                pass
        out = None
        break
    if out:
        # 'x = 2, y = 3' is one answer with several unknowns (comma); 'x = 2, x = 3' lists alternatives (or)
        joiner = r" \quad\text{or}\quad " if (not comma or len(set(names)) < len(names)) else r",\;\; "
        return joiner.join(out)
    return _as_text(s)


def fmt_latex(obj: Any, ordered: bool = True) -> str:
    if isinstance(obj, str):
        return plain_to_latex(obj)
    if isinstance(obj, Ratio):
        return fmt_latex(obj.n) if obj.d == 1 else rf"\frac{{{sp.latex(obj.n)}}}{{{sp.latex(obj.d)}}}"
    if isinstance(obj, (list, tuple)):
        return r" \quad\text{or}\quad ".join(fmt_latex(o, ordered) for o in obj)
    if isinstance(obj, sp.Equality):
        return f"{fmt_latex(obj.lhs, ordered)} = {fmt_latex(obj.rhs, ordered)}"
    if _DEC.get():
        return _DecLatex({"order": None if ordered else "none"}).doprint(obj)
    return sp.latex(obj, order=None if ordered else "none")


CHECKS = ("none", "sampled", "exact")     # weakest first


def weakest(*levels: str) -> str:
    return min(levels, key=CHECKS.index)


@dataclass
class Step:
    rule: str            # machine-readable rule name, e.g. "subtract_both_sides"
    explain: str         # human-readable reason
    before: str
    after: str
    before_latex: str
    after_latex: str
    verified: bool = False  # True if the checker proved this step is valid
    substeps: list = field(default_factory=list)  # [{'text':..., 'latex':...}] shown under "Show how"
    # before/after LaTeX with changed parts wrapped in \htmlClass{hl-old} / {hl-new};
    # "" when nothing useful can be marked (then the UI shows the plain *_latex).
    before_hl: str = ""
    after_hl: str = ""
    # Photomath-style pager shown by "Show how": a list of frames (see walkthrough.py).
    # Solvers may pass specialised frames (long division, columns, balance method);
    # every other step gets a default pager built from its explanation and sub-steps.
    walk: list = field(default_factory=list)
    title: str = ""
    check: str = "none"     # exact, sampled or none; verified is check == "exact"

    def fail(self):
        if self.check == "exact":
            self.check = "none"
        self.verified = False

    def __post_init__(self):
        if self.check not in ("sampled", "none"):
            raise ValueError(f"check must be 'sampled' or 'none', not {self.check!r}; exact comes from verified=")
        if self.verified:
            self.check = "exact"
        self.verified = self.check == "exact"
        if not (self.before_hl or self.after_hl):
            self.before_hl, self.after_hl = highlight(self.before_latex, self.after_latex)
        if self.walk and (self.walk[0]["kind"] == "grid" or self.walk[0].get("wrap")):   # visual frames: add intro + outro
            self.walk = wrap_specialized(self.walk, self.explain, self.before_latex, self.after_latex,
                                         self.before_hl, self.after_hl)
        elif not self.walk:
            self.walk = default_walk(self.explain, self.before_latex, self.after_latex,
                                     self.before_hl, self.after_hl, self.substeps)
        if not self.title:
            self.title = title_for(self.rule, self.explain)


@dataclass
class Solution:
    problem: str
    type: str
    steps: list[Step] = field(default_factory=list)
    answer: str = ""
    answer_latex: str = ""
    verified: bool = True   # all steps verified AND answer matches CAS
    check: str = "exact"    # a solver lowers this when its own check of the answer is only sampled
    detailed: bool = True   # False => no real step-by-step support for this type
    alt_forms: list = field(default_factory=list)  # e.g. decimal / mixed number
    alt_walks: list = field(default_factory=list)  # [{'title':..., 'frames': [...]}] extra pagers, e.g. decimal form
    methods: list = field(default_factory=list)    # quadratics: each way to solve, with its own steps and answer

    def finalize(self) -> "Solution":
        level = weakest(self.check, *(st.check for st in self.steps))
        if level == "exact" and not self.verified:
            level = "none"
        self.check, self.verified = level, level == "exact"
        return self

    def to_dict(self) -> dict:
        return asdict(self.finalize())

    def to_json(self, **kw) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, **kw)

    def pretty(self) -> str:
        self.finalize()
        marks = {"exact": "", "sampled": "  (sampled, not proven)", "none": "  (NOT CHECKED)"}
        lines = [f"Problem: {self.problem}   [{self.type}]", ""]
        for i, s in enumerate(self.steps, 1):
            mark = marks[s.check]
            lines += [f"Step {i}: {s.explain}{mark}", f"    {s.before}", f"  → {s.after}", ""]
        lines.append(f"Answer: {self.answer}")
        lines += self.alt_forms
        if self.check == "sampled":
            lines.append("Not proven. The answer agrees at test points only.")
        elif self.check == "none":
            lines.append("(!) Warning: at least one step was not checked.")
        return "\n".join(lines)


def make_step(rule: str, explain: str, before: Any, after: Any,
              verified: bool = False, ordered: bool = True, substeps=None, walk=None, title: str = "",
              check: str = "none") -> Step:
    return Step(rule, explain, fmt(before, ordered), fmt(after, ordered),
                fmt_latex(before, ordered), fmt_latex(after, ordered), verified, substeps or [],
                walk=walk or [], title=title, check=check)


def sub(text: str, latex: str = "") -> dict:
    return {"text": text, "latex": latex}
