"""Turn user text (what OCR gives you) into SymPy objects."""
from __future__ import annotations

import re
import sympy as sp
from sympy.parsing.sympy_parser import (
    parse_expr, standard_transformations,
    implicit_multiplication_application, convert_xor, rationalize,
)

_T = standard_transformations + (implicit_multiplication_application, convert_xor)

_T_EXACT = _T + (rationalize,)       # decimal literals become exact Rationals (12.5 -> 25/2), never binary floats
_DECIMAL = re.compile(r"(?<![\w.])(?:\d+\.\d*|\.\d+)")

_REPLACE = {"−": "-", "–": "-", "×": "*", "·": "*", "÷": "/", "²": "^2", "³": "^3", "π": " pi "}


class ParseError(ValueError):
    pass


def normalize(text: str) -> str:
    if "±" in text:
        raise ParseError("± stands for two equations. Solve the + case and the − case separately.")
    for k, v in _REPLACE.items():
        text = text.replace(k, v)
    text = re.sub(r"√\s*\(", "sqrt(", text)
    text = re.sub(r"√\s*([A-Za-z0-9_.]+)", r"sqrt(\1)", text)
    text = re.sub(r"\\left|\\right", "", text)
    text = re.sub(r"\|([^|]+)\|", r"Abs(\1)", text)
    return text.strip()


def has_decimals(text: str) -> bool:
    """True if the text contains a decimal literal such as 12.5, 0.12 or .5"""
    return bool(_DECIMAL.search(normalize(text)))


def parse(text: str, evaluate: bool = True, exact: bool = False) -> sp.Basic:
    try:
        return parse_expr(normalize(text), transformations=_T_EXACT if exact else _T, evaluate=evaluate,
                          local_dict={"e": sp.E})
    except Exception as exc:  # SyntaxError, TokenError, TypeError...
        raise ParseError(f"Could not parse {text!r}: {exc}") from exc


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
