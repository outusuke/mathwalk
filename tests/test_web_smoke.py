"""Browser smoke test: real headless Chromium against the real server (skipped if Playwright / Chromium is missing)."""
import json
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

sync_api = pytest.importorskip("playwright.sync_api")
ROOT = Path(__file__).parents[1]


@pytest.fixture(scope="module")
def base():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    proc = subprocess.Popen([sys.executable, "-m", "mathwalk.server", "--port", str(port), "--rate", "0"], cwd=ROOT,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}/"
    for _ in range(50):
        try:
            urllib.request.urlopen(url, timeout=1)
            break
        except Exception:
            time.sleep(0.2)
    else:
        proc.kill()
        pytest.skip("server did not start")
    yield url
    proc.kill()


@pytest.fixture(scope="module")
def browser():
    with sync_api.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception as e:                      # no Chromium installed
            pytest.skip(f"Chromium unavailable: {e}")
        yield b
        b.close()


@pytest.fixture
def page(browser, base):
    ctx = browser.new_context(viewport={"width": 360, "height": 740}, device_scale_factor=1)
    pg = ctx.new_page()
    pg.errors, pg.external = [], []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.on("request", lambda r: pg.external.append(r.url) if not r.url.startswith((base, "data:")) else None)
    pg.base = base
    yield pg
    ctx.close()


def solve(pg, q, show_all=False):
    pg.goto(pg.base)
    pg.fill("#q", q)
    pg.click("#go")
    pg.wait_for_selector(".step")
    if show_all and pg.locator(".alt2").count():
        pg.click(".alt2")


def viewer_state(pg):
    return {"open": pg.locator("#viewer").is_visible(), "title": pg.inner_text("#vtitle"),
            "page": pg.locator("#vbar i.on").count(), "cap": pg.inner_text("#vcap")}


def no_sideways_scroll(pg):
    return not pg.evaluate("document.documentElement.scrollWidth > innerWidth")


def test_division_preview_opens_viewer_at_its_page(page):
    solve(page, "288/11")
    page.wait_for_selector(".step .pv .pvb .g")
    assert "Show how" in page.inner_text(".step .how")
    page.click(".step .pv")
    st = viewer_state(page)
    assert st["open"] and st["page"] == 1 and "smallest number" in st["cap"]      # long division opens straight on the grid
    page.keyboard.press("Escape")
    assert not viewer_state(page)["open"]


def test_preview_click_opens_at_first_visual_page_not_the_text_intro(page):
    solve(page, "3.4/0.8")                                        # page 1 is the "move the decimal point" text page
    page.wait_for_selector(".step .pv .pvb .g")
    page.click(".step .pv")
    st = viewer_state(page)
    assert st["page"] == 2 and "smallest number" in st["cap"]


def test_remainder_page_and_decimal_continuation(page):
    solve(page, "288/11", show_all=True)
    page.click(".step .how")
    for _ in range(7):
        page.keyboard.press("ArrowRight")
    assert "26 remainder 2" in viewer_state(page)["cap"]
    page.keyboard.press("Escape")
    page.wait_for_selector(".answer .pv .pvb .g")                 # "Continue with decimals" preview
    page.click(".answer .pv")
    st = viewer_state(page)
    assert st["title"] == "Continue with decimals" and "decimal point" in st["cap"]


def test_negative_difference_shows_minus_sign(page):
    solve(page, "1.5-2.75")
    page.click(".step .how")
    for _ in range(7):
        page.keyboard.press("ArrowRight")
    cells = page.locator("#vstage .gc").all_inner_texts()
    assert cells.count("−") == 2 and "negative" in viewer_state(page)["cap"]      # operator + the answer's sign


def test_fraction_bars_and_area_model_render(page):
    solve(page, "1/2+1/3")
    page.wait_for_selector(".step .pv svg.fb")
    page.click(".step .pv")
    assert page.locator("#vstage svg.fb rect.fbc.a").count() == 1 and viewer_state(page)["open"]
    solve(page, "2/3*3/4")
    page.wait_for_selector(".step .pv svg.fa")
    assert page.locator(".step .pv svg.fa rect.fac.col").count() > 0


def test_number_line_alt_walk_preview_in_answer_card(page):
    solve(page, "x^2-5x+6>0", show_all=True)
    page.wait_for_selector(".answer .pv svg.nl")
    page.click(".answer .pv")
    assert viewer_state(page)["title"] == "Solution on the number line"


def test_previews_wait_for_their_card_to_be_revealed(page):
    solve(page, "x^2-5x+6>0")
    assert page.locator(".step").count() > 1
    hidden = page.locator(".step:not([hidden]) .pv").count()
    unpainted = page.locator(".step[hidden] .pv .pvb").count()
    assert unpainted == 0 and hidden >= 0                      # hidden cards are not painted (they have no layout)
    page.click(".bar .next")
    assert page.locator(".step:not([hidden])").count() == 2


def test_copy_link_button_sits_below_the_answer(page):
    page.set_viewport_size({"width": 1200, "height": 800})
    solve(page, "e^(i*pi)+1=0", show_all=True)
    page.wait_for_selector(".answer:not([hidden]) .share")
    ans = page.evaluate("(()=>{const m=document.querySelector('.answer > span').getBoundingClientRect(),"
                        "b=document.querySelector('.answer .share').getBoundingClientRect();return b.top>=m.bottom-1})()")
    assert ans


@pytest.mark.parametrize("q", ["288/11", "3.4/0.8", "1.5-2.75", "12.5+0.375", "1/2+1/3", "2/3*3/4", "x^2-5x+6>0", "sin(2x+1)>1/2"])
def test_phone_width_has_no_overflow_errors_or_external_requests(page, q):
    solve(page, q, show_all=True)
    page.wait_for_timeout(200)
    assert no_sideways_scroll(page)
    if page.locator(".step .how").count():
        page.click(".step .how")
        for _ in range(3):
            page.keyboard.press("ArrowRight")
        stage = page.evaluate("(()=>{const s=document.getElementById('vstage'),g=s.querySelector('.g,svg');"
                              "if(!g)return true;const a=g.getBoundingClientRect(),b=s.getBoundingClientRect();"
                              "return a.left>=b.left-1&&a.right<=b.right+1})()")
        assert stage, "frame is clipped by the viewer"
    assert page.errors == [] and page.external == []


def test_exact_answer_shows_verified_and_no_banner(page):
    solve(page, "2x+3=11", show_all=True)
    assert page.text_content(".step .badge") == "verified"
    assert "not a proof" not in page.text_content(".answer") and "not checked" not in page.text_content(".answer")


def test_sampled_answer_is_labelled_as_checked_at_test_points(page):
    solve(page, "x^5-x-1=0", show_all=True)
    assert page.text_content(".step .badge") == "checked at test points"
    assert "not a proof" in page.get_attribute(".step .badge", "title")
    assert "Checked at test points only." in page.text_content(".answer")
    assert page.errors == []


def test_viewer_is_a_modal_dialog_and_returns_focus(page):
    solve(page, "288/11")
    page.wait_for_selector(".step .how")
    page.focus(".step .how")
    page.keyboard.press("Enter")
    assert page.get_attribute("#viewer", "role") == "dialog"
    assert page.evaluate("document.activeElement.id") == "vclose"
    assert page.evaluate("document.querySelector('main').inert")
    page.keyboard.press("Escape")
    assert page.evaluate("document.activeElement.className") == "how"
    assert not page.evaluate("document.querySelector('main').inert")


def test_unexpected_server_response_is_reported_as_such(page):
    page.route(re.compile(r"/api/solve\?q="), lambda r: r.fulfill(status=502, body="bad gateway", content_type="text/plain"))
    page.goto(page.base)
    page.fill("#q", "1+1")
    page.click("#go")
    page.wait_for_function("document.querySelector('#out').textContent.includes('502')")
    assert "unexpected response" in page.inner_text("#out")


def test_a_slow_earlier_answer_does_not_replace_a_newer_one(page):
    held = []
    page.route(re.compile(r"/api/solve\?q=1%2B1$"), lambda r: held.append(r))
    page.goto(page.base)
    page.fill("#q", "1+1")
    page.click("#go")
    page.wait_for_timeout(300)
    page.fill("#q", "2+3")
    page.click("#go")
    page.wait_for_selector(".step")
    assert held
    for r in held:
        try:
            r.fulfill(content_type="application/json", body=json.dumps(
                {"detailed": False, "steps": [], "answer": "OLD", "answer_latex": "OLD", "check": "exact"}))
        except Exception:
            pass
    page.wait_for_timeout(500)
    assert "5" in page.inner_text(".answer") and "OLD" not in page.inner_text("#out")


def test_two_variables_offer_a_choice_and_solving_for_one_works(page):
    page.goto(page.base)
    page.fill("#q", "2x + y = 10")
    page.click("#go")
    page.wait_for_selector("button:has-text('Solve for y')")
    assert page.locator("button:has-text('Solve for x')").count() == 1
    with page.expect_request(lambda r: "var=y" in r.url):
        page.click("button:has-text('Solve for y')")
    page.wait_for_selector(".step")
    assert page.locator("button:has-text('Solve for')").count() == 0
    assert page.locator(".err").count() == 0


# ---- ease of use ------------------------------------------------------------------------------------
def test_only_a_few_examples_show_until_asked(page):
    page.goto(page.base)
    shown = page.locator("#ex button:not(.more)").count()
    assert shown == 8
    page.click(".more")
    assert page.locator("#ex button:not(.more)").count() > shown
    assert page.get_attribute(".more", "aria-expanded") == "true"
    page.click(".more")
    assert page.locator("#ex button:not(.more)").count() == shown


def test_the_first_examples_cover_different_kinds_of_problem(page):
    page.goto(page.base)
    first = page.locator("#ex button:not(.more)").all_text_contents()
    assert any(t.startswith("d/dx") for t in first) and any("lim" in t for t in first) and any(">" in t for t in first)


def test_the_address_keeps_the_problem_and_opens_it_again(page):
    solve(page, "2x+3=11")
    assert page.evaluate("decodeURIComponent(location.hash)") == "#q=2x+3=11"
    page.goto(page.base + "#q=x%5E2-5x%2B6%3D0")
    page.wait_for_selector(".step")
    assert page.input_value("#q") == "x^2-5x+6=0"
    page.click(".alt2")
    assert "x=2orx=3" in page.inner_text(".answer")      # KaTeX keeps the plain source next to the typeset text


def test_back_button_returns_to_the_previous_problem(page):
    solve(page, "2x+3=11")
    page.fill("#q", "x+1=3")
    page.click("#go")
    for _ in range(40):
        if page.evaluate("decodeURIComponent(location.hash)") == "#q=x+1=3":
            break
        page.wait_for_timeout(100)
    page.go_back()
    for _ in range(40):
        if page.input_value("#q") == "2x+3=11":
            break
        page.wait_for_timeout(100)
    assert page.input_value("#q") == "2x+3=11"
    page.wait_for_selector(".step")
    assert "2x+3=11" in page.inner_text("#out")


def test_a_variable_choice_is_kept_in_the_address(page):
    page.goto(page.base + "#q=2x%2By%3D10&var=y")
    page.wait_for_selector(".step")
    page.click(".alt2")
    assert "y=10−2x" in page.inner_text(".answer")


def test_the_answer_has_a_copy_link_button_and_results_are_announced(page):
    solve(page, "2x+3=11", show_all=True)
    assert page.locator(".answer .share").count() == 1
    assert page.get_attribute("#out", "aria-live") == "polite"
    assert page.get_attribute("#q", "aria-label")


def test_symbol_keys_are_hidden_with_a_mouse_and_insert_at_the_cursor_on_touch(browser, base):
    ctx = browser.new_context(viewport={"width": 390, "height": 800}, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    pg.goto(base)
    assert pg.locator("#keys").is_visible()
    pg.fill("#q", "x2=9")
    pg.evaluate("document.querySelector('#q').setSelectionRange(1, 1)")
    pg.click("#keys button:has-text('^')")
    assert pg.input_value("#q") == "x^2=9"
    assert pg.evaluate("document.activeElement.id") == "q"
    assert pg.evaluate("document.querySelector('#q').selectionStart") == 2
    ctx.close()


def test_a_phone_is_not_given_the_keyboard_on_load_but_a_desktop_is(browser, base):
    phone = browser.new_context(viewport={"width": 390, "height": 800}, is_mobile=True, has_touch=True)
    pg = phone.new_page()
    pg.goto(base)
    assert pg.evaluate("document.activeElement.id") != "q"
    phone.close()
    desk = browser.new_context(viewport={"width": 1200, "height": 800})
    pg = desk.new_page()
    pg.goto(base)
    assert pg.evaluate("document.activeElement.id") == "q"
    assert not pg.locator("#keys").is_visible()
    desk.close()


def test_example_buttons_are_big_enough_to_tap(browser, base):
    ctx = browser.new_context(viewport={"width": 390, "height": 800}, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    pg.goto(base)
    heights = pg.evaluate("[...document.querySelectorAll('#ex button, #keys button')].map(b => b.getBoundingClientRect().height)")
    assert min(heights) >= 36
    ctx.close()


# ---- live preview -----------------------------------------------------------------------------------
def preview_tex(pg):
    pg.wait_for_timeout(300)
    loc = pg.locator("#live annotation")
    return loc.first.text_content() if loc.count() else ""


@pytest.mark.parametrize("typed, tex", [
    ("x^2/3+sqrt(x)=1", r"\frac{x^{2}}{3}+\sqrt{x}=1"),
    ("(x+1)/(x-2)=3", r"\frac{x+1}{x-2}=3"),
    ("|x-2|=5", r"\left|x-2\right|=5"),
    ("x<=pi/2", r"x\le \frac{\pi}{2}"),
    ("2^3^2", "2^{3^{2}}"),
    ("d/dx x^2*sin(x)", r"\frac{d}{dx}\,x^{2}\cdot \sin\left(x\right)"),
    ("lim x->0 sin(x)/x", r"\lim_{x\to 0}\,\frac{\sin\left(x\right)}{x}"),
    ("integrate 1/(x^2+1) from 0 to 1", r"\int_{0}^{1}\,\frac{1}{x^{2}+1}"),
])
def test_what_is_typed_is_typeset_below_the_box(page, typed, tex):
    page.goto(page.base)
    page.fill("#q", typed)
    assert preview_tex(page) == tex


def test_the_preview_follows_edits_and_clears_when_the_box_is_emptied(page):
    page.goto(page.base)
    page.fill("#q", "x^2=4")
    assert preview_tex(page) == "x^{2}=4"
    page.fill("#q", "x^3=4")
    assert preview_tex(page) == "x^{3}=4"
    page.fill("#q", "")
    assert preview_tex(page) == ""


@pytest.mark.parametrize("typed", ["(x+1", "x^", "sqrt(", "))", "1/", "@@", "x≠2"])
def test_half_typed_or_odd_input_never_breaks_the_page(page, typed):
    page.goto(page.base)
    page.fill("#q", typed)
    page.wait_for_timeout(300)
    assert page.errors == []
    assert page.locator("#go").is_enabled()


def test_the_preview_is_hidden_from_screen_readers_and_is_shown_for_a_link(page):
    page.goto(page.base + "#q=x%5E2%3D4")
    page.wait_for_selector(".step")
    assert page.get_attribute("#live", "aria-hidden") == "true"
    assert preview_tex(page) == "x^{2}=4"


def test_a_long_expression_scrolls_inside_the_preview_instead_of_widening_the_page(page):
    page.goto(page.base)
    page.fill("#q", "+".join(f"{n}x^{n}" for n in range(2, 30)) + "=0")
    page.wait_for_timeout(300)
    assert not page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")


def recent_buttons(pg):
    return pg.locator("#recent button:not(.clear)").all_inner_texts()


def test_solved_problems_are_listed_as_recent_and_clicking_one_solves_it_again(page):
    solve(page, "2x+3=11")
    solve_again = lambda q: (page.fill("#q", q), page.click("#go"), page.wait_for_selector(".step"))
    solve_again("x^2-5x+6=0")
    assert recent_buttons(page) == ["x^2-5x+6=0", "2x+3=11"]
    solve_again("2x+3=11")
    assert recent_buttons(page) == ["2x+3=11", "x^2-5x+6=0"]
    page.reload()
    assert recent_buttons(page) == ["2x+3=11", "x^2-5x+6=0"]
    page.click("#recent button:has-text('x^2-5x+6=0')")
    page.wait_for_selector(".step")
    assert page.input_value("#q") == "x^2-5x+6=0"
    assert page.errors == []


def test_recent_list_keeps_six_skips_failures_and_can_be_cleared(page):
    page.goto(page.base)
    assert page.locator("#recent").is_hidden()
    for q in ["1+1", "2+2", "3+3", "4+4", "5+5", "6+6", "7+7"]:
        page.fill("#q", q); page.click("#go"); page.wait_for_selector(".answer, .step")
    page.fill("#q", "1/0"); page.click("#go"); page.wait_for_selector(".err")
    assert recent_buttons(page) == ["7+7", "6+6", "5+5", "4+4", "3+3", "2+2"]
    page.click("#recent .clear")
    assert page.locator("#recent").is_hidden()
    page.reload()
    assert page.locator("#recent").is_hidden()


def test_page_still_works_when_browser_storage_is_blocked_or_corrupt(page):
    page.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new Error('blocked')}})")
    solve(page, "2x+3=11")
    assert page.locator("#recent").is_hidden() and page.errors == []
    page.add_init_script("")
    ctx = page.context
    p2 = ctx.new_page(); p2.errors = []
    p2.on("pageerror", lambda e: p2.errors.append(str(e)))
    p2.add_init_script("try{localStorage.setItem('recent','{not json')}catch(e){}")
    p2.goto(page.base)
    assert p2.locator("#recent").is_hidden() and p2.errors == []


def test_quadratic_method_picker_switches_steps(page):
    solve(page, "x^2-5x+6=0")
    titles = page.locator(".meth").all_inner_texts()
    assert titles == ["By factoring", "Using quadratic formula", "Using PQ formula", "By completing the square"]
    assert page.locator(".meth.on").inner_text() == "By factoring"
    page.click(".meth:has-text('By completing the square')")
    page.wait_for_selector(".meth.on:has-text('By completing the square')")
    assert page.locator(".meth").count() == 4
    page.click(".alt2")
    assert "to complete the square" in page.inner_text("#out")
    assert "x=2orx=3" in page.inner_text(".answer")
    assert not page.errors and no_sideways_scroll(page)


def test_no_method_picker_for_a_linear_equation(page):
    solve(page, "2x+3=11")
    assert page.locator(".meth").count() == 0


def test_system_method_picker_switches_steps(page):
    solve(page, "3x+2y=12, 2x-5y=-11")
    assert page.locator(".meth").all_inner_texts() == ["By substitution", "By elimination", "Using Cramer's rule"]
    assert page.locator(".meth.on").inner_text() == "By elimination"
    page.click(".meth:has-text('Cramer')")
    page.wait_for_selector(".meth.on:has-text('Cramer')")
    page.click(".alt2")
    assert "determinant" in page.inner_text("#out")
    assert "x=2,y=3" in page.inner_text(".answer").replace(" ", "").replace("\n", "")
    assert not page.errors and no_sideways_scroll(page)


def test_limit_method_picker_switches_steps(page):
    solve(page, "lim x->2 (x^2-4)/(x-2)")
    assert page.locator(".meth").all_inner_texts() == ["By factoring and cancelling", "Using L'Hôpital's rule"]
    page.click(".meth:has-text('Hôpital')")
    page.wait_for_selector(".meth.on:has-text('Hôpital')")
    page.click(".alt2")
    assert "Differentiate the top and the bottom" in page.inner_text("#out")
    assert page.locator(".how:has-text('Table of values')").count() == 1
    assert not page.errors and no_sideways_scroll(page)


def test_inequality_method_picker_switches_steps(page):
    solve(page, "x^2-5x+6>0")
    assert page.locator(".meth").all_inner_texts() == ["Using a sign table", "Using the parabola graph", "By completing the square"]
    assert page.locator(".meth.on").inner_text() == "Using a sign table"
    page.click(".meth:has-text('parabola')")
    page.wait_for_selector(".meth.on:has-text('parabola')")
    page.click(".alt2")
    assert "opens upward" in page.inner_text("#out")
    page.click(".meth:has-text('completing')")
    page.click(".alt2")
    assert "absolute value" in page.inner_text("#out")
    assert not page.errors and no_sideways_scroll(page)


def test_polynomial_method_picker_switches_steps(page):
    solve(page, "x^4-5x^2+4=0")
    assert page.locator(".meth").all_inner_texts() == ["By factoring", "By substitution"]
    page.click(".meth:has-text('substitution')")
    page.wait_for_selector(".meth.on:has-text('substitution')")
    page.click(".alt2")
    assert "quadratic equation in u" in page.inner_text("#out")
    assert not page.errors and no_sideways_scroll(page)


def test_derivative_method_picker_switches_steps(page):
    solve(page, "d/dx (x+1)(x+2)")
    assert page.locator(".meth").all_inner_texts() == ["Using the product rule", "By expanding first"]
    page.click(".meth:has-text('expanding')")
    page.wait_for_selector(".meth.on:has-text('expanding')")
    page.click(".alt2")
    assert "Multiply out the brackets first" in page.inner_text("#out")
    assert not page.errors and no_sideways_scroll(page)


def test_integral_method_picker_switches_steps(page):
    solve(page, "integrate sin(x)cos(x)")
    assert page.locator(".meth").all_inner_texts() == ["By substitution (u = cos(x))", "By substitution (u = sin(x))"]
    page.click(".meth:has-text('u = sin')")
    page.wait_for_selector(".meth.on:has-text('u = sin')")
    page.click(".alt2")
    assert "Substitute u = sin(x)" in page.inner_text("#out")
    assert not page.errors and no_sideways_scroll(page)


def test_trig_method_picker_switches_steps(page):
    solve(page, "sin(x)=cos(x)")
    assert page.locator(".meth").all_inner_texts() == ["By combining into one sine", "By dividing by cos"]
    page.click(".meth:has-text('dividing by cos')")
    page.wait_for_selector(".meth.on:has-text('dividing by cos')")
    page.click(".alt2")
    assert "never 0 here" in page.inner_text("#out")
    assert not page.errors and no_sideways_scroll(page)


def type_in_editor(pg, keys):
    for _ in range(50):      # a click that lands while the page is still moving does not focus the editor
        pg.locator("math-field").click()
        if pg.evaluate("document.activeElement.tagName") == "MATH-FIELD":
            break
        pg.wait_for_timeout(100)
    pg.keyboard.type(keys)


def test_latex_endpoint_reads_editor_output_and_reports_errors(base):
    ok = json.load(urllib.request.urlopen(base + "api/latex?q=" + urllib.parse.quote(r"\frac{x^2}{x+1}=3")))
    assert ok == {"text": "x^2/(x+1) = 3"}
    with pytest.raises(urllib.error.HTTPError) as err:
        urllib.request.urlopen(base + "api/latex?q=" + urllib.parse.quote(r"x\ne1"))
    assert err.value.code == 400 and "not equal" in json.load(err.value)["error"]
    with pytest.raises(urllib.error.HTTPError) as err:
        urllib.request.urlopen(base + "api/latex?q=" + "x" * 1001)
    assert err.value.code == 400


def test_editor_is_not_loaded_until_it_is_switched_on(page):
    seen = []
    page.on("request", lambda r: seen.append(r.url))
    page.goto(page.base)
    page.wait_for_timeout(300)
    assert not any("mathlive" in u for u in seen) and page.locator("math-field").count() == 0
    page.click("#editor")
    page.wait_for_selector("math-field", state="visible")
    assert not page.is_visible("#q") and not page.errors


def test_editor_builds_a_fraction_and_solves_it(page):
    page.goto(page.base)
    page.click("#editor")
    page.wait_for_selector("math-field", state="visible")
    type_in_editor(page, "x^2/(x+1")
    page.keyboard.press("ArrowRight")
    page.keyboard.press("ArrowRight")
    page.keyboard.type("=3")
    with page.expect_response(lambda r: "/api/solve" in r.url):
        page.keyboard.press("Enter")
    page.wait_for_selector(".step")
    assert page.input_value("#q") == "x^2/(x+1) = 3"
    assert "Read as: x^2/(x+1) = 3" in page.inner_text("#live")
    assert not page.errors


def test_editor_shows_why_a_problem_cannot_be_read(page):
    page.goto(page.base)
    page.click("#editor")
    page.wait_for_selector("math-field", state="visible")
    page.evaluate(r"document.querySelector('math-field').value = 'x+1=3'")
    page.click("#go")
    page.wait_for_selector(".step")
    assert "Read as" in page.inner_text("#live")
    page.evaluate(r"document.querySelector('math-field').value = 'x\\ne 1'")
    page.click("#go")
    page.wait_for_selector(".err")
    assert "not equal" in page.inner_text(".err") and page.locator(".step").count() == 0


def test_an_example_picked_while_the_editor_is_on_shows_in_the_editor(page):
    page.goto(page.base)
    page.click("#editor")
    page.wait_for_selector("math-field", state="visible")
    page.click("#ex button >> nth=0")
    page.wait_for_selector(".step")
    assert page.evaluate("document.querySelector('math-field').value") != ""


def test_switching_the_editor_off_keeps_the_problem_and_the_choice_is_remembered(page):
    page.goto(page.base)
    page.click("#editor")
    page.wait_for_selector("math-field", state="visible")
    page.evaluate(r"document.querySelector('math-field').value = '\\frac{1}{2}x=3'")
    page.click("#editor")
    page.wait_for_selector("#q", state="visible")
    assert page.input_value("#q") == "(1/2)*x = 3" and page.locator("math-field").is_hidden()
    page.click("#editor")
    page.wait_for_selector("math-field", state="visible")
    page.reload()
    page.wait_for_selector("math-field", state="visible")
    assert not page.is_visible("#q")


def test_editor_has_no_menu_button_and_right_click_opens_nothing(page):
    page.goto(page.base)
    page.click("#editor")
    page.wait_for_selector("math-field", state="visible")
    assert page.evaluate("getComputedStyle(document.querySelector('math-field').shadowRoot.querySelector('[part=menu-toggle]')).display") == "none"
    page.locator("math-field").click(button="right")
    page.wait_for_timeout(300)
    assert page.locator("[role=menu]").count() == 0


def test_the_i_is_a_variable_box_changes_the_answer_and_is_kept_in_the_address(page):
    solve(page, "2i+3=11", show_all=True)
    assert "False" in page.inner_text(".answer")
    page.check("#ivar")
    page.wait_for_selector(".alt2")                 # the old answer's buttons are gone, so this is the new render
    page.click(".alt2")
    assert "i=4" in page.inner_text(".answer")
    assert page.evaluate("decodeURIComponent(location.hash)") == "#q=2i+3=11&ivar=1"
    page.goto(page.base + "#q=2i%2B3%3D11&ivar=1")
    page.wait_for_selector(".step")
    assert page.is_checked("#ivar")
    page.click(".alt2")
    assert "i=4" in page.inner_text(".answer")


def test_exponential_method_picker_switches_steps(page):
    solve(page, "4^x=8")
    assert page.locator(".meth").all_inner_texts() == ["By taking logarithms", "By a common base"]
    page.click(".meth:has-text('common base')")
    page.wait_for_selector(".meth.on:has-text('common base')")
    page.click(".alt2")
    assert "Write both sides as powers of 2" in page.inner_text("#out")
    assert not page.errors and no_sideways_scroll(page)


def test_balance_board_shows_every_line_with_red_cancel_and_no_scrollbars(page):
    page.set_viewport_size({"width": 1600, "height": 900})
    solve(page, "3x+3=12", show_all=True)
    second = page.locator(".board").nth(1)
    assert page.locator(".board").count() == 3 and second.locator(".bline").count() == 4
    assert "9 ÷ 3 = 3" in second.locator(".bmargin").inner_text() and not second.locator("button").count()
    stroke = page.evaluate("getComputedStyle(document.querySelector('.board .bd-cancel svg line')).stroke")
    bad = page.evaluate("(()=>{const d=document.createElement('i');d.style.color=getComputedStyle(document.documentElement).getPropertyValue('--bad');"
                        "document.body.appendChild(d);return getComputedStyle(d).color})()")
    assert stroke == bad
    assert page.evaluate("[...document.querySelectorAll('.bmath')].every(m => m.scrollHeight <= m.clientHeight + 1)")
    assert no_sideways_scroll(page)


def test_math_boxes_never_get_their_own_scrollbars(page):
    boxes = ("document.querySelectorAll('.math,.live,.bmath,.vtex')")
    for q in ("x/2+x/3=5", "lim x->0 sin(x)/x"):
        solve(page, q, show_all=True)
        page.locator(".step .how, .board").first.scroll_into_view_if_needed()
        for _ in range(3):
            page.keyboard.press("ArrowRight")
            assert page.evaluate(f"[...{boxes}].every(e => !e.offsetParent || e.scrollHeight <= e.clientHeight + 1)"), q
        if page.locator(".step .how").count():
            page.locator(".step .how").first.click()
            for _ in range(8):
                assert page.evaluate(f"[...{boxes}].every(e => !e.offsetParent || e.scrollHeight <= e.clientHeight + 1)"), q
                page.keyboard.press("ArrowRight")
            page.keyboard.press("Escape")


def test_check_and_elimination_and_cancel_are_boards_with_colours(page):
    for q, cls in (("3x+3=12", ["bd-res"]), ("2x+3y=7, 3x-2y=4", ["bd-op", "bd-cancel", "bd-res"]),
                   ("(x^2-4)/(x-2)", ["bd-cancel", "bd-res"]), ("lim x->2 (x^2-4)/(x-2)", ["bd-cancel", "bd-res"])):
        solve(page, q, show_all=True)
        assert not page.locator(".board button").count(), q
        for c in cls:
            assert page.locator(f".board .{c}").count(), (q, c)
        assert page.evaluate("[...document.querySelectorAll('.bmath')].every(m => m.scrollHeight <= m.clientHeight + 1 && m.scrollWidth <= m.clientWidth + 1)"), q
        assert not page.errors and no_sideways_scroll(page)
    solve(page, "3x+3=12", show_all=True)
    check = page.locator(".board").last
    assert check.locator(".bline").count() == 3 and "12=12" in check.locator(".bline").last.inner_text().replace(" ", "").replace("\n", "")


def test_root_check_factor_solving_and_system_solving_boards_fit_a_phone(page):
    for q in ("sqrt(x)=x-2", "|x-2|=5", "2x^2+7x+3=0", "2x+3y=7, 3x-2y=4", "lim x->oo (3x^2+1)/(x^2-5)", "lim x->oo (2x^3+x)/(5x^3-4x+7)", "x+2y=8, 3x-y=3"):
        solve(page, q, show_all=True)
        assert page.locator(".board").count() and not page.locator(".board button").count(), q
        assert page.evaluate("[...document.querySelectorAll('.bmath')].every(m => m.scrollHeight <= m.clientHeight + 1 && m.scrollWidth <= m.clientWidth + 1)"), q
        assert not page.errors and no_sideways_scroll(page)
