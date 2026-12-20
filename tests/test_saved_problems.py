from test_web_smoke import base, browser, no_sideways_scroll, page, solve  # noqa: F401


def test_a_saved_problem_stays_after_a_reload_and_can_be_removed(page):
    solve(page, "x^2-5x+6=0", show_all=True)
    page.locator("button.savebtn", has_text="Save this problem").click()
    assert page.locator("#saved").is_visible()
    page.reload()
    assert page.locator("#saved button", has_text="x^2-5x+6=0").count() == 1
    page.locator("#saved button", has_text="x^2-5x+6=0").click()
    page.wait_for_selector(".step")
    page.click(".alt2")
    page.locator("button.savebtn", has_text="Saved").click()
    assert page.locator("#saved").is_hidden()


def test_clearing_recent_keeps_the_saved_ones(page):
    solve(page, "2x+3=11", show_all=True)
    page.locator("button.savebtn", has_text="Save this problem").click()
    page.locator("#recent .clear").click()
    assert page.locator("#saved button", has_text="2x+3=11").count() == 1
