from test_web_smoke import base, browser, no_sideways_scroll, page, solve  # noqa: F401

FITS = "[...document.querySelectorAll('.bmath')].every(m => m.scrollWidth <= m.clientWidth + 1)"


def test_a_very_long_board_line_is_scaled_to_fit_a_phone(page):
    solve(page, "sqrt(2x^2+7x+3)=x+1", show_all=True)
    assert page.locator(".bmath").count()
    for _ in range(30):                         # fonts can finish loading a moment after the click
        if page.evaluate(FITS):
            break
        page.wait_for_timeout(100)
    assert page.evaluate(FITS)
    assert no_sideways_scroll(page)
