# mathwalk

Solves math problems and shows the work one step at a time. Every step is checked before it is returned. The output is plain JSON, so any front end can draw it. A small web page is included.

It covers arithmetic, linear and quadratic equations, inequalities, 2×2 linear systems, derivatives, integrals, limits, trig and log equations, and rational and radical expressions. Anything else gets a SymPy answer with no steps (`detailed: false`).

```
$ python -m mathwalk "2x+3=11"
Problem: 2x+3=11   [linear_equation]

Step 1: Subtract 3 from both sides to isolate the x term.
    2*x + 3 = 11
  → 2*x = 8

Step 2: Divide both sides by 2.
    2*x = 8
  → x = 4

Step 3: Check the answer: substitute it back into the original equation.
    2*(4) + 3 = 11
  → 11 = 11  ✓

Answer: x = 4
```

## Install

```bash
pip install -r requirements.txt
```

LaTeX input also needs `antlr4-python3-runtime==4.11`.

## Usage

From the command line:

```bash
python -m mathwalk "d/dx x^2*sin(x)" --json
python -m mathwalk "288/11" --walk     # every walkthrough page as text
python -m mathwalk "x^2+y^2=1, y=x^3" --timeout 5   # stop after 5 seconds (default 30, 0 = no limit)
```

From Python:

```python
from mathwalk import solve

sol = solve("3(x-1)+2=5x-7")
print(sol.pretty())     # text
print(sol.to_json())    # JSON
```

Every step in the JSON has `rule`, `explain`, `before`, `after`, LaTeX versions of both, `check` and `verified`. It also has `walk`, a list of frames for the "Show how" pager. Frames are plain JSON, so a client can draw them itself. Tex frames with `board: true` (the balance steps) are drawn as one stacked board in the web page instead of pages; `margin` is a short side sum shown beside the line. The same frames still work as pages for a client that wants a pager.

A quadratic equation, a 2×2 linear system with one solution, a limit that can be done two ways, a quadratic inequality, an equation in x^2k and x^k, a first derivative done two ways, an integral with more than one starting rule, a trig equation that can be done two ways, or an exponential equation a^f(x) = c also has `methods`: a list of the ways to solve it (quadratics: `factoring` when it factors over the rationals, `formula`, `pq`, `square`; systems: `substitution`, `elimination`, `cramer`; limits: `factor` or `highest_power`, and `lhopital`; quadratic inequalities: `sign_table`, `parabola`, `square`; x⁴-type equations: `factoring`, `substitution`; derivatives: `quotient`/`product`, or `product`/`chain` and `expand`; integrals: `method1`, `method2`, … one per way SymPy's rule tree can start; trig equations: `first`, `second`; exponential equations: `same_base` or `common_base`, and `logarithm`). Each entry has `key`, `title`, `default`, its own `steps`, `answer`, `answer_latex` and `check`. The top-level `steps` are the default method's. Other problems have an empty list. The web page shows a picker when there is more than one.

`check` says how the step was checked:

- `"exact"`: an exact check ran and passed.
- `"sampled"`: the answer agrees at test points only. It is not proven.
- `"none"`: no check ran, or the check could not decide.

`verified` is true only when `check` is `"exact"`. `Solution` has the same two fields. Its `check` is the weakest of its steps and of the solver's own check of the answer, in the order exact, sampled, none.

Don't show a step or an answer to a learner as proven unless `verified` is true. For `"sampled"` and `"none"`, show a warning. The web page shows "verified", "checked at test points" or "not checked", each with a tooltip, and a banner under the answer. The text output says "sampled, not proven" and "NOT CHECKED". The checks are in `verify.py`. See the limits below for what `verified: true` means.

`verified` covers the maths in `before` and `after`. It does not cover the wording of `explain`, with one exception: the "Add, Subtract, Multiply or Divide ... both sides" steps build the sentence and the exact check from the same number, so they can't disagree. Tests scan the other sentences for numbers that don't appear in the step.

`before_hl` and `after_hl` are the LaTeX with changed parts wrapped in `\htmlClass{hl-old}{…}` and `\htmlClass{hl-new}{…}`. They are empty when nothing can be marked, so fall back to `before_latex` and `after_latex`. To render the marks, KaTeX needs `trust` set to allow `\htmlClass`. Allow only that command.

### Web page

```bash
podman build -t mathwalk -f Containerfile .
podman run -d --init --restart=always --replace --name mathwalk -p 127.0.0.1:8000:8000 mathwalk
```

Then open http://127.0.0.1:8000.

Tick "Math editor" under the examples to type with [MathLive](https://cortexjs.io/mathlive/) instead: fraction, root and power templates, and an on-screen keyboard on phones. It loads only when switched on, and the choice is remembered. When you press Solve, `GET /api/latex?q=<LaTeX>` turns the editor's LaTeX into the plain text the solver reads, and the page shows it as "Read as: …". That conversion is plain Python (`latex_input.py`), so the optional `antlr4` package is not needed. It reads fractions, roots, powers, `|x|`, trig and log functions, `\frac{d}{dx}`, `\int` and `\lim`, and systems written with `\\` or `cases`. A function argument without brackets is only accepted when it is a single letter or number (`\sin x`); `\sin 2x` asks for brackets instead of guessing. MathLive 0.111.4 is bundled in `mathwalk/web/vendor/mathlive` (MIT) and uses the KaTeX fonts already there.

Each solve runs in its own child process with a 10 s timeout and a 1 GiB memory cap, so a bad input can't take the server down. The children come from a fork server, not from the threaded web process. At most 4 solves run at once (the rest get a 503), and each client address gets 60 solves a minute and 2 at a time (then a 429); change the rate with `--rate N`, or `--rate 0` to switch it off. Behind a reverse proxy every request arrives from the proxy's address, so raise or disable the rate and limit per client at the proxy. KaTeX is bundled and served from `/vendor/*`, with a path-traversal check. Nothing loads from a CDN.

## Develop and test

```bash
pytest
```

`tests/test_web_smoke.py` runs the real server in headless Chromium through Playwright. It is skipped if Chromium isn't installed.

To add a problem type, write a module with `solve_xxx(...) -> Solution` that pushes one verified `Step` per rule. Then classify it in `engine.solve` and add tests that assert `sol.check`. A sampled check goes in as `check=V.sampled(ok)`. Exact comes only from `verified=`. For a visual, build frames in `walkthrough.py` and pass `walk=` to `make_step`.

## Known limits

- Log equations: `log` and `ln` both mean the natural log, and the answer says so whenever `log(` is used. `log10(x)`, `log2(x)` and `log(x, b)` use that base, but only get a SymPy answer with no steps.
- Trig equations: one function (sin, cos or tan) of a linear argument, alone or as a polynomial in it. Also `a sin θ + b cos θ = c` with number `a`, `b`, `c` and the same linear `θ`, such as `sin x = cos x`. It is written as one sine, `R sin(θ + φ) = c`, and the identity is checked exactly. Other mixed forms fall back to SymPy.
- Limits of 0·∞, ∞−∞ and 1^∞ fall back to SymPy.
- Grid pages cover whole-number and decimal arithmetic. Other types use the tex pager.
- Decimals in any problem are read as exact fractions (`0.1` is 1/10), so `0.1x + 0.2y = 0.3, x + y = 1.5` gives exactly `x = 0, y = 1.5`. Answers that terminate print as decimals; the rest stay fractions (`22/7`).
- A "simplify" step only appears when the result is strictly shorter.
- Input: `²`, `³`, `√`, `π`, `·`, `×` and `÷` are read. `±` is refused, so write the two cases. `E` is Euler's number, not a letter. Input is real only, except that `i` is the imaginary unit when it is the only letter besides `e`, `pi` and `sqrt` (`(4+3i)(2-i)`, `e^(i*2)=e^(i*2)`), or when `i`, `pi` and a power of `e` appear together, even with an unknown (`e^(i*pi)+1=0`, `x+e^(i*pi/3)=1`). In any other mix with letters, `i` is an ordinary letter. Tick "i is a variable" on the page (`ivar=1` on the API, `--i-var` on the command line, `i_is_var=True` in `solve`) to read `i` as an ordinary letter everywhere. Then a constant equation is checked as complex numbers, and an equation in one unknown that is polynomial in it lists every complex root. An unknown inside the exponent, an inequality between non-real numbers and a system with non-real numbers are refused. In answers and step maths the unknown keeps its own name, but the wording of `explain` still says "x" in places.
- Type just the maths. Words like `solve`, `plus` or `squared` are refused, not read as letters multiplied together. Up to three letters in a row are a product (`xy` is x·y; longer needs `*`), and Greek names such as `theta` are single variables.
- Polynomial equations list every complex root, written `I` in plain text, as the input also spells it (`x^2 + 1 = 0` gives `x = I` or `x = -I`); the formatted answer shows `i`. Every other equation type and all inequalities are real only. A polynomial whose roots have no short closed form falls back to SymPy's real roots and says that complex roots exist.
- Variables other than the one being solved for must be numbers, except in an equation linear in `x` whose `x` coefficient is a nonzero number, such as `x + y = 3` with `var="x"`. That gives `x = 3 - y`, proved for every value of `y`. With two or more letters the page shows a "Solve for" button per letter; the server takes `?var=x` and the command line takes `--var x`. Other equations with extra letters fall back to SymPy, where the answer is sampled and may not hold for every value of the letters. If one of those letters is `i`, the equation is refused instead (`i*x=6`).
- All checks use SymPy, so they are only as good as SymPy. A check that can't decide counts as a failure.
- Steps are checked exactly where possible: equations by solution set, linear systems by row reduction, integral steps by identities on the integrand, and limits against SymPy's limit. Integral answers are also differentiated back.
- Trig equation answers are proved with exact arithmetic, as trig inequalities are: the roots in one period must match the answer's angles modulo the period, and every shift by a period is proved from `f(u + period) = f(u)`. The proof relies on sin and cos being monotone on two arcs per period, and tan between poles. If it can't decide, the answer is `"sampled"`: it is tested for a range of `n` and against SymPy on [0, 2π).
- SymPy 1.14 simplifies `tan(-pi/3 + pi*n)` for a symbolic integer `n` to the wrong value. For that reason `n` is never substituted into a check.
- The "solved by SymPy" fallbacks (`detailed: false`) for equations, inequalities and limits are `"sampled"`. They are checked at many points, and a sampled check can miss a root between points.
- Log equation answers are checked by exact substitution and an exact domain test. If the exact test can't decide, that step is `"sampled"`. The answer is also compared with SymPy's solutions as floats, and a mismatch makes it unverified.
- A generic system (`detailed: false`) has two steps. Each answer is substituted back exactly. Then a Groebner basis counts the solutions with multiplicity, and the count must equal the number of different solutions found, which proves none is missing. This works for polynomial systems with rational coefficients and finitely many solutions. Otherwise, for two unknowns, a Newton search from 81 starting points looks for real solutions the answer lacks. If it finds none the answer is `"sampled"`, and if it finds one the problem is refused, because the answer would be incomplete. The answer lists every complex solution, so a system with no real solution can still show an answer.
- Trig inequalities: one `sin`, `cos` or `tan` of a linear argument compared with a number, such as `sin(x) > 1/2` or `2cos(3x-1) <= 1`. The answer is one period plus `n` periods. Other shapes, such as `sin(x)^2 > 1/4` or `sin(x) > cos(x)`, raise `UnsupportedProblem`.
- Those answers are proved with exact arithmetic: the roots in one period, one exactly evaluated point per arc, and the period identity. The proof relies on sin and cos being monotone on two arcs per period, and tan between poles. SymPy's own solver gives one period only, and is wrong for tan even there, so it is not used. If a check can't decide, the problem is refused.
- Other inequalities use SymPy. If SymPy can't solve one, or a sample point contradicts its answer, the problem raises `UnsupportedProblem`.
- Inequalities with `ln` or `sqrt` get a `domain` step. The domain edges come from SymPy's `continuous_domain`. Each piece between them and each edge is checked by exact evaluation at one point, and the sign table assumes the expression keeps one sign between zeros and edges. The answer must also equal SymPy's solution set.
- Fraction bars need a common denominator of 12 or less.
- Inequalities and systems with `|...|`: the line is cut where each inside changes sign, each piece is solved without bars, and the answers that don't fit their piece are dropped. For inequalities the bars must wrap something linear in x. These answers are `"sampled"`, because the pieces' solution lists are not proved complete.
- Exponential equations that are quadratic in a power (`4^x - 3*2^x + 2 = 0`) use `u = 2^x`, keep only `u > 0`, and are proved. Unrelated bases (`2^x + 3^x = 5`) are refused.
- Linear systems with free letters, or with no solution, are proved from the rank of the equations. Systems with `|...|` are the exception above.
- A denominator that cancels while parsing (`x/x`, `(x+4)/(x+4)`) still keeps its zero out of the domain, and the answer says so. A simplified answer that exists on more x than the original says where the original is defined.
- Simplification assumes real x, so `ln(e^x)` is `x` and `sqrt(x^2)` is `Abs(x)`. Odd roots of negative numbers are real: `(-8)^(1/3)` is `-2`.
- Undefined input (`1/0`, `ln(0)`, `tan(pi/2)`) and `≠` are refused. Euler's number is written `e` in plain-text answers.
- An equation in one letter with no closed form (`x*e^x = 1`, `x = cos(x)`, `2^x + 3^x = 5`) gets decimal roots from a search for sign changes between -50 and 50. Each root is narrowed by bisection to a gap under 1e-12 and the signs at both ends are checked exactly. A root that is a simple fraction is shown exactly. The answer is `"exact"` only when the slope never changes sign, the expression is continuous everywhere and one root is found. Otherwise it is `"sampled"`, because a root outside the window or a touching root could be missed. If nothing is found the problem is refused.

## License

GPL-3.0-or-later. See [LICENSE](LICENSE). The bundled KaTeX in `mathwalk/web/vendor/katex` and html2canvas in `mathwalk/web/vendor/html2canvas` are MIT-licensed and keep their own license files.
