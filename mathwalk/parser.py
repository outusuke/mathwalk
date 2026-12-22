"""Turn user text (what OCR gives you) into SymPy objects."""
from __future__ import annotations

import contextvars
import re
import unicodedata
from contextlib import contextmanager

import sympy as sp
from .models import _DEC
from sympy.parsing.sympy_parser import (
    parse_expr, standard_transformations,
    implicit_multiplication_application, convert_xor, rationalize,
)

_T = standard_transformations + (implicit_multiplication_application, convert_xor)

_T_EXACT = _T + (rationalize,)       # decimal literals become exact Rationals (12.5 -> 25/2), never binary floats
_DECIMAL = re.compile(r"(?<![\w.])(?:\d+\.\d*|\.\d+)")

_NAMES = (
    "Symbol Function Integer Float Rational Add Mul Pow factorial factorial2 E I pi oo Abs sqrt cbrt root exp log ln "
    "sin cos tan cot sec csc asin acos atan acot asec acsc atan2 sinh cosh tanh coth sech csch asinh acosh atanh "
    "sign floor ceiling Min Max Heaviside"
).split()
# parse_expr evals its input, so it only gets these names and no builtins
_NAMESPACE = {"__builtins__": {}, **{n: getattr(sp, n) for n in _NAMES}, "abs": sp.Abs, "max": sp.Max, "min": sp.Min,
              "log10": lambda a: sp.log(a, 10), "log2": lambda a: sp.log(a, 2),
              **{"arc" + n: getattr(sp, "a" + n) for n in "sin cos tan cot sec csc sinh cosh tanh".split()}}
_WORD = re.compile(r"[A-Za-z]+")
_STOPWORDS = frozenset("is of to or in at by if on and the for are ans let set use mod sum div gcd lcm inf".split())
_FORBIDDEN = re.compile(r"__|[\"'`\[\]{}:;@\\]|\.\s*[A-Za-z_]|\blambda\b")

_REPLACE = {"−": "-", "–": "-", "×": "*", "·": "*", "÷": "/", "²": "^2", "³": "^3", "π": " pi "}


class ParseError(ValueError):
    pass


_UNIT_I = contextvars.ContextVar("mathwalk_i_is_unit", default=False)


@contextmanager
def i_as_unit(on: bool = True):
    """Inside the block the letter i parses as the imaginary unit."""
    tok = _UNIT_I.set(on)
    try:
        yield
    finally:
        _UNIT_I.reset(tok)


def imaginary_unit_active() -> bool:
    return _UNIT_I.get()


def reads_i_as_unit(text: str) -> bool:
    """True for e^(i*pi)-style input, and when i is the only letter besides e, pi and sqrt, like (4+3i)(2-i) or e^(i*2)."""
    try:
        s = normalize(text)
    except ParseError:
        return False
    if re.search(r"(?<![A-Za-z])i(?![A-Za-z])", s) and re.search(r"(?<![A-Za-z])pi(?![A-Za-z])", s) \
            and re.search(r"(?<![A-Za-z])(?:[eE]\s*\^|exp\s*\()", s):
        return True
    words = set(re.findall(r"[A-Za-z]+", s))
    return "i" in words and words <= {"i", "e", "E", "exp", "pi", "sqrt"}


def _read_unit(out):
    i = sp.Symbol("i")
    if i not in out.free_symbols:
        return out
    out = out.subs(i, sp.I)
    flat = {t: sp.expand_complex(t) for t in out.atoms(sp.exp) if t.has(sp.I) and not t.free_symbols}
    return out.xreplace(flat) if flat else out


def normalize(text: str) -> str:
    if "≠" in text or "!=" in text:
        raise ParseError("'not equal' is not supported. Solve the equation, then exclude that value yourself.")
    if "±" in text:
        raise ParseError("± stands for two equations. Solve the + case and the − case separately.")
    text = re.sub(r"÷\s*(\d+)\s*/\s*(\d+)", r"÷(\1/\2)", text)      # 2/3 ÷ 4/5 divides by the fraction 4/5
    text = re.sub(r"(?<=[\d)])\s+of\s+(?=[\d(])", "*", text, flags=re.I)         # "3/4 of 80" multiplies
    text = re.sub(r"(\d+(?:\.\d+)?)\s*°", r"(\1*pi/180)", text)
    for k, v in _REPLACE.items():
        text = text.replace(k, v)
    text = re.sub(r"(?<![\w.^/])(\d+)\s+(\d+)\s*/\s*(\d+)(?![\w.])", r"(\1+\2/\3)", text)      # 1 1/2 is one and a half
    text = re.sub(r"√\s*\(", "sqrt(", text)
    text = re.sub(r"√\s*([A-Za-z0-9_.]+)", r"sqrt(\1)", text)
    text = re.sub(r"\\left|\\right", "", text)
    text = re.sub(r"\|([^|]+)\|", r"Abs(\1)", text)
    text = re.sub(r"(?<![\w.])0([xXbBoO])", r"0*\1", text)     # Python would read 0x as a hex prefix
    return text.strip()


def has_decimals(text: str) -> bool:
    """True if the text contains a decimal literal such as 12.5, 0.12 or .5"""
    return bool(_DECIMAL.search(normalize(text)))


def _is_greek(name: str) -> bool:
    try:
        unicodedata.lookup("GREEK SMALL LETTER " + name)
        return True
    except KeyError:
        return False


def _reject_words(src: str) -> None:
    """Short runs of letters are products (xy = x*y). Longer ones and common English words are not maths."""
    for w in _WORD.findall(src):
        if len(w) > 1 and w not in _NAMESPACE and not _is_greek(w) and (len(w) >= 4 or w.lower() in _STOPWORDS):
            raise ParseError(f"I don't recognise the word {w!r}. Type just the maths, like x+1=3, with single-letter "
                             "variables and functions such as sin(x). Write a product of letters with *, e.g. a*b*c*d.")


def _unreadable(text: str) -> str:
    """A plain-language reason for input sympy cannot read, instead of Python's own syntax error."""
    t = text.strip()
    if not t:
        return ("Part of the input is empty. Type something on both sides of the sign, "
                "or after d/dx or integrate, like x=3 or d/dx x^2.")
    if t.count("(") != t.count(")"):
        return f"The brackets in {text!r} do not match. Check that every ( has a ) to close it."
    if t[-1] in "+-*/^=<>,":
        return f"{text!r} looks unfinished: it ends with {t[-1]!r}. Add what comes next."
    return f"Could not read {text!r} as maths. Check for a missing operator, number or bracket."


def parse(text: str, evaluate: bool = True, exact: bool = False) -> sp.Basic:
    src = normalize(text)
    _reject_words(src)
    exact = exact or _DEC.get()     # inside decimal_mode, 0.1 is the exact 1/10
    if _FORBIDDEN.search(src):
        raise ParseError(f"Could not parse {text!r}: that input uses characters or names that are not allowed")
    names = dict(_NAMESPACE)
    if not evaluate:
        names["factorial"] = lambda n: sp.factorial(n, evaluate=False)      # else 5! is 120 before any step runs
    try:
        out = parse_expr(src, transformations=_T_EXACT if exact else _T, evaluate=evaluate,
                         global_dict=names, local_dict={"e": sp.E})
    except Exception as exc:  # SyntaxError, TokenError, TypeError...
        raise ParseError(_unreadable(text)) from exc
    if isinstance(out, (tuple, sp.Tuple)):
        raise ParseError(f"Could not parse {text!r}: write decimals with a point (2.5), not a comma")
    if _UNIT_I.get():
        out = _read_unit(out)
    odd = [s.name for s in out.free_symbols if not any(c.isalnum() for c in s.name)]
    if odd:
        raise ParseError(f"Could not parse {text!r}: unexpected {odd[0]!r}. Only equations and inequalities with "
                         "=, <, >, <= and >= are supported.")
    if evaluate and out.has(sp.zoo, sp.nan):
        raise ParseError(f"{text.strip()!r} is undefined (for example a division by zero, ln(0) or ∞ − ∞).")
    return out


def parse_latex(text: str) -> sp.Basic:
    """Optional: needs `pip install antlr4-python3-runtime==4.11`."""
    try:
        from sympy.parsing.latex import parse_latex as _pl
        return _pl(text)
    except Exception as exc:
        raise ParseError(f"LaTeX parsing unavailable/failed: {exc}") from exc


def parse_equation(text: str) -> sp.Equality:
    left, right = normalize(text).split("=", 1)
    return sp.Eq(parse(left), parse(right), evaluate=False)
