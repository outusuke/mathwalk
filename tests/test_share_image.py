from test_web_smoke import base, browser, no_sideways_scroll, page, solve  # noqa: F401

PNG = b"\x89PNG\r\n\x1a\n"


def test_share_button_downloads_a_png_of_the_solution(page):
    solve(page, "x^2-5x+6=0", show_all=True)
    with page.expect_download(timeout=20000) as dl:
        page.locator("button.shareimg").click()
    path = dl.value.path()
    data = open(path, "rb").read()
    assert dl.value.suggested_filename == "mathwalk-solution.png"
    assert data.startswith(PNG) and len(data) > 8000


def test_android_shell_gets_the_image_and_no_copy_link(page):
    page.add_init_script("window.MathWalkApp = {shareImage: b => { window.__shared = b; }}")
    solve(page, "2x+3=11", show_all=True)
    assert page.locator("button.share", has_text="Copy link").count() == 0
    page.locator("button.shareimg").click()
    for _ in range(60):
        if page.evaluate("!!window.__shared"):
            break
        page.wait_for_timeout(200)
    assert page.evaluate("window.__shared").startswith("iVBORw0KGgo")      # base64 of a PNG header
