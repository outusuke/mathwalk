from mathwalk import solve
from mathwalk.engine import LOG_NOTE


def test_pretty_prints_the_extra_forms_after_the_answer():
    lines = solve("1/3+1/6").pretty().splitlines()
    i = next(n for n, l in enumerate(lines) if l.startswith("Answer:"))
    assert lines[i + 1].startswith("Decimal form")


def test_pretty_prints_the_log_note():
    assert LOG_NOTE in solve("log(x)=2").pretty().splitlines()


def test_notes_come_before_the_not_proven_warning():
    text = solve("x^5-x+1=0").pretty()
    assert text.index("complex (non-real) roots") < text.index("Not proven")


def test_fallback_answer_is_written_like_every_other_answer():
    assert solve("x^5-x+1=0").answer == "x = CRootOf(x^5 - x + 1, 0)"
