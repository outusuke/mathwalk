import pytest

from test_web_smoke import base, browser, no_sideways_scroll, page, solve  # noqa: F401

FITS = "[...document.querySelectorAll('.math')].every(m => !m.clientWidth || m.scrollWidth <= m.clientWidth + 1)"


@pytest.mark.parametrize("q", ["integrate x^2*sin(x)", "d/dx (x^2+1)^5*sin(3x)"])
def test_long_formula_lines_have_no_scrollbar_on_a_phone(page, q):
    solve(page, q, show_all=True)
    for _ in range(30):
        if page.evaluate(FITS):
            break
        page.wait_for_timeout(100)
    assert page.evaluate(FITS)
    assert no_sideways_scroll(page)


def test_a_long_answer_stays_inside_its_card(page):
    solve(page, "d/dx (x^2+1)^5*sin(3x)*e^(2x)", show_all=True)
    inside = "(() => { const a = document.querySelector('.answer'), m = a.querySelector('.ans'); return m.getBoundingClientRect().right <= a.getBoundingClientRect().right + 1 })()"
    for _ in range(30):
        if page.evaluate(inside):
            break
        page.wait_for_timeout(100)
    assert page.evaluate(inside)
