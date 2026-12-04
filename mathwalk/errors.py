"""Failures SymPy raises when it cannot decide or evaluate something. Anything else is a bug and should surface."""
from sympy.polys.polyerrors import BasePolynomialError

SOFT_ERRORS = (ArithmeticError, AttributeError, IndexError, KeyError, NotImplementedError, RecursionError,
               TypeError, ValueError, BasePolynomialError)
