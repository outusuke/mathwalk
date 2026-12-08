"""Turn the LaTeX a math editor produces into the plain text the solver reads."""
from __future__ import annotations

import re

from .parser import ParseError, normalize

_TOKEN = re.compile(r"\\[A-Za-z]+|\\.|\d|[A-Za-z]|\s+|.", re.S)
_SPACES = frozenset(r"\, \; \: \! \  \quad \qquad \limits ~".split())
_GREEK = frozenset("alpha beta gamma delta epsilon zeta eta theta iota kappa mu nu xi rho sigma tau phi chi psi omega".split())
_FUNCS = frozenset("sin cos tan cot sec csc sinh cosh tanh coth arcsin arccos arctan ln log exp lg".split())
_INVERSE = {"sin": "arcsin", "cos": "arccos", "tan": "arctan"}
_OPS = {r"\cdot": "*", r"\times": "*", r"\div": "/", r"\le": "<=", r"\leq": "<=", r"\leqslant": "<=", r"\ge": ">=",
        r"\geq": ">=", r"\geqslant": ">=", r"\lt": "<", r"\gt": ">", r"\ne": "≠", r"\neq": "≠", r"\pm": "±", r"\to": "->",
        r"\rightarrow": "->", "×": "*", "·": "*", "÷": "/", "−": "-", "≤": "<=", "≥": ">=", "≠": "≠", "±": "±"}
_CONSTS = {r"\pi": "pi", "π": "pi", r"\infty": "oo", "∞": "oo", r"\exponentialE": "e", r"\differentialD": "d"}
_OPERAND = frozenset({"num", "atom", "group", "call", "abs", "frac", "pow"})
_LOOSE = frozenset({"+", "-", "=", "<", ">", "<=", ">=", ","})
# what may follow a function's bracket-less argument, as in `sin x + 1`
_ENDS = (frozenset({"+", "-", "*", "/", "=", "<", ">", ",", ")", "}", "|", r"\right", "≤", "≥"}) | set(_OPS)
         | {"\\" + f for f in _FUNCS})
_DIFF = re.compile(r"d(?:\^(\d+))?")
_DIFF_BY = re.compile(r"d([A-Za-z])(?:\^(\d+))?")


def _scan(s: str, chars: str) -> bool:
    """True if one of `chars` appears outside brackets."""
    depth = 0
    for ch in s:
        depth += (ch == "(") - (ch == ")")
        if depth == 0 and ch in chars:
            return True
    return False


def _atomic(s: str) -> bool:
    m = re.match(r"[\w.]+", s)
    i = m.end() if m else 0
    if i == len(s):
        return bool(m)
    if s[i] != "(":
        return False
    depth = 0
    for j in range(i, len(s)):
        depth += (s[j] == "(") - (s[j] == ")")
        if depth == 0:
            return j == len(s) - 1
    return False


def _tight(s: str) -> bool:
    """Safe as a denominator without brackets: no operator and no implicit product at the top level."""
    depth = 0
    for k, ch in enumerate(s):
        depth += (ch == "(") - (ch == ")")
        if depth == 0 and (ch in "+-*/,=<> " or (k and ch.isalpha() and s[k - 1].isdigit()) or (k and ch == "(" and s[k - 1].isdigit())):
            return False
    return True


def _bracket(s: str, ok: bool) -> str:
    return s if ok else f"({s})"


def _times(prev, cur) -> str:
    if prev[0] == "num" and (cur[0] == "group" or (cur[0] == "atom" and len(cur[1]) == 1)):
        return ""       # 2x and 3(x+1) read better without a star
    return "*"


def _join(pieces) -> str:
    out = []
    for n, (kind, text) in enumerate(pieces):
        prev = pieces[n - 1] if n else None
        nxt = pieces[n + 1] if n + 1 < len(pieces) else None
        if kind == "frac" and any(p and not (p[0] == "op" and p[1] in _LOOSE) for p in (prev, nxt)):
            text = f"({text})"
        if prev and prev[0] in _OPERAND and kind in _OPERAND:
            out.append(_times(prev, (kind, text)))
        out.append(f" {text} " if kind == "op" and text in {"=", "<", ">", "<=", ">="} else f"{text} " if text == "," else text)
    return "".join(out).strip()


def _derivative(num, den):
    """('d/dx ' or 'd^2/dx^2 ') for \\frac{d}{dx}, \\frac{\\differentialD^2}{\\differentialD x^2}, else None."""
    flat = lambda toks: "".join(toks).replace(r"\differentialD", "d").replace(r"\mathrm", "").replace("{", "").replace("}", "")
    a, b = _DIFF.fullmatch(flat(num)), _DIFF_BY.fullmatch(flat(den))
    if not (a and b):
        return None
    top, bottom = a.group(1), b.group(2)
    return f"d^{top}/d{b.group(1)}^{bottom} " if top or bottom else f"d/d{b.group(1)} "


def _split_differential(toks):
    """(tokens, variable) with a trailing dx taken off; the d may be d, \\differentialD or \\mathrm{d}."""
    if len(toks) >= 2 and len(toks[-1]) == 1 and toks[-1].isalpha():
        for d in (["d"], [r"\differentialD"], [r"\mathrm", "{", "d", "}"]):
            if toks[-1 - len(d):-1] == d:
                return toks[:-1 - len(d)], toks[-1]
    return toks, None


class _Conv:
    def __init__(self, toks, top=False):
        self.t, self.i, self.top = toks, 0, top

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def eat(self):
        tok = self.peek()
        self.i += 1
        return tok

    def text(self) -> str:
        return _join(self.seq())

    def sub(self, toks) -> str:
        return _Conv(toks).text()

    def exponent(self) -> str:
        """The exponent box; an empty box followed by a bracket group is how typing e^(x) can land, so the group is the exponent."""
        toks = self.braced()
        if self.sub(toks) or self.peek() not in ("(", r"\left"):
            return self.filled(toks, "exponent")
        group = []
        self.piece(self.eat(), group)
        if not group or group[0][0] != "group":
            return self.filled(toks, "exponent")
        return group[0][1][1:-1]

    def filled(self, toks, what) -> str:
        text = self.sub(toks)
        if not text:
            raise ParseError(f"The {what} is empty. Type it inside its box, not after it.")
        return text

    def braced(self):
        """The tokens inside the next {...}, or the next single token."""
        tok = self.eat()
        if tok is None:
            raise ParseError("The expression ends too early.")
        if tok != "{":
            return [tok]
        depth, out = 1, []
        while True:
            tok = self.eat()
            if tok is None:
                raise ParseError("The curly braces don't match.")
            depth += (tok == "{") - (tok == "}")
            if depth == 0:
                return out
            out.append(tok)

    def seq(self, closer=None):
        out = []
        while True:
            tok = self.eat()
            if tok is None:
                if closer:
                    raise ParseError("The brackets don't match.")
                return out
            if tok == closer:
                return out
            self.piece(tok, out)

    def operand(self, out, what):
        if not out or out[-1][0] not in _OPERAND:
            raise ParseError(f"Nothing to put the {what} on.")
        return out.pop()

    def argument(self, name):
        tok = self.eat()
        if tok is None:
            raise ParseError(f"{name} needs an argument.")
        scratch = []
        self.piece(tok, scratch)
        hint = ParseError(f"Put the argument of {name} in brackets, as in {name}(2x).")
        if len(scratch) != 1 or scratch[0][0] not in _OPERAND:
            raise hint
        kind, text = scratch[0]
        if kind != "group" and self.peek() not in _ENDS and self.peek() is not None:
            raise hint
        return kind, text

    def function(self, name, out):
        exp = base = None
        while self.peek() in ("^", "_"):
            mark = self.eat()
            arg = self.filled(self.braced(), "exponent" if mark == "^" else "subscript")
            if mark == "^":
                exp = arg
            else:
                base = arg
        if base is not None and name != "log":
            raise ParseError("Only log can have a subscript, its base.")
        kind, text = self.argument(name)
        inner = text[1:-1] if kind == "group" else text
        if name == "lg":
            name, base = "log", "10"
        if exp == "-1" and name in _INVERSE:
            name, exp = _INVERSE[name], None
        call = f"{name}({inner}, {base})" if base else f"{name}({inner})"
        out.append(("pow", f"{call}^{_bracket(exp, _atomic(exp))}") if exp else ("call", call))

    def head(self, out, what):
        if not (self.top and not out):
            raise ParseError(f"The {what} has to come first, with the expression after it.")

    def integral(self, out):
        self.head(out, "integral")
        lo = hi = None
        while self.peek() in ("^", "_"):
            mark = self.eat()
            arg = self.sub(self.braced())
            if mark == "_":
                lo = arg
            else:
                hi = arg
        if (lo is None) != (hi is None):
            raise ParseError("Give both limits of the integral, or none.")
        body, var = _split_differential(self.t[self.i:])
        self.i = len(self.t)
        text = self.sub(body)
        if not text:
            raise ParseError("Add the expression to integrate.")
        out.append(("head", "∫" + (f"_{{{lo}}}^{{{hi}}}" if lo is not None else "") + f" {text}" + (f" d{var}" if var else "")))

    def limit(self, out):
        self.head(out, "limit")
        if self.eat() != "_":
            raise ParseError("Write the limit as lim with x → a under it.")
        arg = self.braced()
        arrows = [k for k, t in enumerate(arg) if t in (r"\to", r"\rightarrow", "→")]
        if len(arrows) != 1 or arrows[0] != 1 or not arg[0].isalpha():
            raise ParseError("Write the limit as x → a under lim.")
        target, side = arg[2:], ""
        for tail in (["^", "+"], ["^", "-"], ["^", "{", "+", "}"], ["^", "{", "-", "}"]):
            if target[-len(tail):] == tail:
                side, target = "^" + [t for t in tail if t in "+-"][0], target[:-len(tail)]
                break
        point = self.sub(target)
        if re.search(r"[\s()]", point):
            raise ParseError("Write the point the limit approaches simply, such as 0, 2 or ∞.")
        body = self.sub(self.t[self.i:])
        self.i = len(self.t)
        out.append(("head", f"lim {arg[0]}->{point}{side} {body}"))

    def piece(self, tok, out):
        if tok.isdigit() or tok == ".":
            text = tok
            while self.peek() is not None and (self.peek().isdigit() or self.peek() == "."):
                text += self.eat()
            if text.count(".") > 1:
                raise ParseError(f"{text!r} is not a number.")
            out.append(("num", text))
        elif len(tok) == 1 and tok.isalpha() and tok.isascii():
            out.append(("atom", tok))
        elif tok in _CONSTS:
            out.append(("atom", _CONSTS[tok]))
        elif tok in _OPS or tok in "+-*/=<>,":
            op = _OPS.get(tok, tok)
            if op in ("=",) and out and out[-1] in (("op", "<"), ("op", ">")):
                op = out.pop()[1] + "="
            out.append(("op", op))
        elif tok == "(":
            out.append(("group", f"({_join(self.seq(')'))})"))
        elif tok == "{":
            self.i -= 1
            out.append(("group", f"({self.sub(self.braced())})"))
        elif tok in ("|", r"\vert", r"\lvert"):
            out.append(self.bars(self.seq(tok if tok == "|" else r"\rvert")))
        elif tok == r"\left":
            self.left(out)
        elif tok == "^":
            base = self.operand(out, "power")
            text = _bracket(base[1], base[0] in ("num", "atom", "group", "call", "abs"))
            exp = self.exponent()
            out.append(("pow", f"{text}^{_bracket(exp, _atomic(exp))}"))
        elif tok == "!":
            base = self.operand(out, "factorial")
            out.append(("pow", _bracket(base[1], base[0] in ("num", "atom", "group", "call", "abs")) + "!"))
        elif tok in (r"\frac", r"\dfrac", r"\tfrac"):
            num, den = self.braced(), self.braced()
            d = _derivative(num, den)
            if d:
                self.head(out, "derivative")
                out.append(("head", d))
            else:
                n, m = self.filled(num, "numerator"), self.filled(den, "denominator")
                out.append(("frac", f"{_bracket(n, not _scan(n, '+-'))}/{_bracket(m, _tight(m))}"))
        elif tok == r"\sqrt":
            index = None
            if self.peek() == "[":
                self.i += 1
                end = self.t.index("]", self.i) if "]" in self.t[self.i:] else -1
                if end < 0:
                    raise ParseError("The square bracket after the root sign is not closed.")
                index, self.i = self.sub(self.t[self.i:end]), end + 1
            inner = self.filled(self.braced(), "root")
            out.append(("call", f"root({inner}, {index})" if index else f"sqrt({inner})"))
        elif tok in (r"\mathrm", r"\operatorname"):
            self.named(self.braced(), out)
        elif tok[1:] in _FUNCS and tok[0] == "\\":
            self.function(tok[1:], out)
        elif tok[1:] in _GREEK and tok[0] == "\\":
            out.append(("atom", tok[1:]))
        elif tok == r"\int":
            self.integral(out)
        elif tok == r"\lim":
            self.limit(out)
        elif tok == r"\imaginaryI":
            raise ParseError("Complex numbers are not supported. Input is real only.")
        elif tok == r"\text":
            raise ParseError("Type just the maths, not words.")
        elif tok == r"\placeholder":
            raise ParseError("Fill in the empty box first.")
        elif tok in ("[", "]", r"\{", r"\}"):
            raise ParseError("Use round brackets ( ). Square and curly brackets are not supported.")
        elif tok in (")", "}", r"\right", r"\rvert"):
            raise ParseError("The brackets don't match.")
        elif tok == "_":
            raise ParseError("Subscripts are not supported here.")
        else:
            raise ParseError(f"{tok} is not supported.")

    def bars(self, pieces):
        inner = _join(pieces)
        return ("abs", f"abs({inner})" if "|" in inner else f"|{inner}|")

    def left(self, out):
        delim = self.eat()
        if delim == "(":
            inner = self.seq(r"\right")
            if self.eat() != ")":
                raise ParseError("The brackets don't match.")
            out.append(("group", f"({_join(inner)})"))
        elif delim in ("|", r"\vert", r"\lvert"):
            inner = self.seq(r"\right")
            if self.eat() not in ("|", r"\vert", r"\rvert"):
                raise ParseError("The absolute value bars don't match.")
            out.append(self.bars(inner))
        else:
            raise ParseError("Use round brackets ( ). Square and curly brackets are not supported.")

    def named(self, toks, out):
        name = "".join(toks)
        if name in _FUNCS or name == "abs":
            self.function(name, out)
        elif name == "e" or name == "d":
            out.append(("atom", name))
        elif name == "i":
            raise ParseError("Complex numbers are not supported. Input is real only.")
        elif len(name) == 1 and name.isalpha():
            out.append(("atom", name))
        else:
            raise ParseError("Type just the maths, not words.")


def latex_to_text(tex: str) -> str:
    """Read a math editor's LaTeX as plain text such as `x^2/(x+1)=3`. Raises ParseError when it can't."""
    s = re.sub(r"\\placeholder(?:\[[^\]]*\])?\{\}", r"\\placeholder", tex)
    s = re.sub(r"\\placeholder(?:\[[^\]]*\])?\{([^{}]*)\}", r"\1", s)
    s = re.sub(r"\\(?:begin|end)\{(?:cases|aligned|align\*?|array)\}(?:\{[^}]*\})?", " ", s)
    s = s.replace("\\\\", ",").replace("&", " ")        # one equation per line becomes a comma list
    toks = [t for t in _TOKEN.findall(s) if not t.isspace() and t not in _SPACES]
    try:
        out = _Conv(toks, top=True).text()
    except RecursionError:
        raise ParseError("That is nested too deeply.") from None
    out = re.sub(r"^[,\s]+|[,\s]+$", "", out)
    if not out:
        raise ParseError("Type a problem into the math box first.")
    normalize(out)      # raises for ≠ and ±, which the solver refuses
    return out
