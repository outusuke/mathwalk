"""gcd, lcm, prime factors and factors of whole numbers, drawn as boards for beginners."""
from __future__ import annotations

import re
from functools import reduce
from math import gcd, lcm

import sympy as sp

from .models import Solution, make_step
from .walkthrough import board_frame, move, result

_N = r"(\d{1,6})"
_LIST = rf"{_N}(?:\s*(?:,|and|&)\s*{_N}){{1,2}}"
_PAIR = re.compile(rf"^\s*(gcd|gcf|hcf|lcm)\s*\(\s*{_N}(?:\s*,\s*{_N}){{1,2}}\s*\)\s*$|^\s*(gcd|gcf|hcf|lcm)\s+of\s+{_LIST}\s*$", re.I)
_ONE = re.compile(rf"^\s*(prime\s+factors|factors)\s+of\s+{_N}\s*$", re.I)


def _power(p, e) -> str:
    return f"{p}^{{{e}}}" if e > 1 else str(p)


def _product(f: dict) -> str:
    return r" \cdot ".join(_power(p, e) for p, e in sorted(f.items())) or "1"


def _rows(lines) -> str:
    return r"\begin{gathered}" + r" \\ ".join(lines) + r"\end{gathered}"


def _gcd_lcm(kind, nums, problem, text):
    facs = [sp.factorint(n) for n in nums]
    primes = sorted(set().union(*facs))
    pick = min if kind == "gcd" else max
    chosen = {p: pick(f.get(p, 0) for f in facs) for p in primes}
    chosen = {p: e for p, e in chosen.items() if e}
    value = 1
    for p, e in chosen.items():
        value *= p ** e
    expected = reduce(gcd, nums) if kind == "gcd" else reduce(lcm, nums)
    name = "greatest common divisor" if kind == "gcd" else "least common multiple"
    rule = ("Keep only the primes that every number has, each with the smallest power." if kind == "gcd"
            else "Take every prime that shows up, each with the biggest power.")
    frames = [
        board_frame(rf"\text{{{kind}}}({', '.join(map(str, nums))})", f"The {name}, found from the prime factors."),
        board_frame(_rows([rf"{n} = {_product(f) if f else 1}" for n, f in zip(nums, facs)]), "Write each number as a product of primes."),
        board_frame(rf"\text{{{kind}}} = {move(_product(chosen))}", rule),
        board_frame(rf"{_product(chosen)} = {result(str(value))}", "Multiply it out."),
    ]
    sol = Solution(problem=problem, type="divisors")
    sol.steps.append(make_step(kind, f"The {name} of {', '.join(map(str, nums))} is {value}.", text.strip(), value, value == expected,
                               walk=frames, title=f"Find the {name}"))
    sol.answer, sol.answer_latex = str(value), str(value)
    return sol


def _prime_factors(n, problem, text):
    fac = sp.factorint(n)
    steps, rest = [], n
    for p, e in sorted(fac.items()):
        for _ in range(e):
            steps.append(rf"{rest} \div {move(p)} = {rest // p}")
            rest //= p
    shown = r" \cdot ".join(str(p) for p, e in sorted(fac.items()) for _ in range(e))
    frames = [board_frame(rf"\text{{prime factors of }} {n}", "Divide by the smallest prime that fits, again and again, until you reach 1."),
              board_frame(_rows(steps), "Each line divides by a prime."),
              board_frame(rf"{n} = {shown} = {result(_product(fac))}", "The primes you divided by are the prime factors.")]
    if n < 2:
        return None
    if len(steps) == 1:
        frames = [frames[0], board_frame(rf"{n} = {result(str(n))} \text{{ (a prime)}}", f"No smaller prime divides {n}, so {n} is a prime number.")]
    sol = Solution(problem=problem, type="divisors")
    ok = sp.prod(p ** e for p, e in fac.items()) == n
    sol.steps.append(make_step("prime_factors", f"The prime factors of {n}.", text.strip(), shown.replace(r"\cdot", "×"), ok,
                               walk=frames, title="Find the prime factors"))
    sol.answer = f"{n} is prime" if len(steps) == 1 else " × ".join(f"{p}^{e}" if e > 1 else str(p) for p, e in sorted(fac.items()))
    sol.answer_latex = rf"{n} \text{{ is prime}}" if len(steps) == 1 else _product(fac)
    return sol


def _factors(n, problem, text):
    divs = sp.divisors(n)
    pairs = [(d, n // d) for d in divs if d * d <= n]
    frames = [board_frame(rf"\text{{factors of }} {n}", "A factor is a whole number that divides it with nothing left over."),
              board_frame(_rows([rf"{a} \cdot {b} = {n}" if a != b else rf"{a} \cdot {a} = {n}" for a, b in pairs]),
                          "Try 1, 2, 3, ... and write down each pair that multiplies to the number."),
              board_frame(result(", ".join(map(str, divs))), "List them from smallest to biggest.")]
    sol = Solution(problem=problem, type="divisors")
    sol.steps.append(make_step("factors", f"The factors of {n}.", text.strip(), ", ".join(map(str, divs)),
                               all(n % d == 0 for d in divs) and len(divs) == sum(1 for k in range(1, n + 1) if n % k == 0),
                               walk=frames, title="Find the factors"))
    sol.answer = ", ".join(map(str, divs))
    sol.answer_latex = ", ".join(map(str, divs))
    return sol


def divisor_problem(text, problem):
    """gcd / lcm / prime factors / factors, or None."""
    if (m := _PAIR.match(text)):
        kind = re.match(r"\s*(gcd|gcf|hcf|lcm)", text, re.I).group(1).lower()
        nums = [int(t) for t in re.findall(r"\d+", text)]
        if min(nums) < 1:
            return None
        return _gcd_lcm("lcm" if kind == "lcm" else "gcd", nums, problem, text)
    if (m := _ONE.match(text)):
        n = int(m.group(2))
        if n < 1:
            return None
        return _factors(n, problem, text) if m.group(1).lower() == "factors" else _prime_factors(n, problem, text)
    return None
