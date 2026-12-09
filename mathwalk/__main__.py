import argparse
import signal
import sys

from . import solve, UnsupportedProblem, ParseError


def main() -> int:
    ap = argparse.ArgumentParser(prog="mathwalk", description="Step-by-step math solver")
    ap.add_argument("problem", help='e.g. "2x+3=11", "x^2-5x+6=0", "d/dx x^2*sin(x)", "3+4*(2-1)"')
    ap.add_argument("--var", help="variable to solve/differentiate for")
    ap.add_argument("--i-var", action="store_true", help="read i as an ordinary letter, not the imaginary unit")
    ap.add_argument("--walk", action="store_true", help="also print every 'Show how' page as text")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    ap.add_argument("--timeout", type=float, default=30, metavar="SECONDS", help="give up after this long (0 means no limit)")
    args = ap.parse_args()
    if args.timeout > 0 and hasattr(signal, "setitimer"):
        def give_up(*_):
            raise TimeoutError
        signal.signal(signal.SIGALRM, give_up)
        signal.setitimer(signal.ITIMER_REAL, args.timeout)
    try:
        sol = solve(args.problem, var=args.var, i_is_var=args.i_var)
    except TimeoutError:
        print(f"error: This took longer than {args.timeout:g}s, so it was stopped. Try a simpler problem.", file=sys.stderr)
        return 2
    except (UnsupportedProblem, ParseError) as exc:
        print(f"error: {exc}" + (" Use --var, e.g. --var " + exc.variables[0] + "." if getattr(exc, "variables", None) else ""),
              file=sys.stderr)
        return 2
    if hasattr(signal, "setitimer"):
        signal.setitimer(signal.ITIMER_REAL, 0)
    print(sol.to_json(indent=2) if args.json else sol.pretty())
    if args.walk and not args.json:
        from .walkthrough import ascii_frame
        for i, st in enumerate(sol.steps, 1):
            print(f"\n=== Step {i}: {st.title} ({len(st.walk)} pages) ===")
            for j, f in enumerate(st.walk, 1):
                print(f"--- page {j}/{len(st.walk)}\n{ascii_frame(f)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
