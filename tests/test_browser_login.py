from unittest.mock import MagicMock


def test_login_with_browser_saves_cookie_and_uses_visible_browser(tmp_path, monkeypatch):
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setenv("HOME", str(tmp_path))

    class FakeCookies:
        def __init__(self):
            self.n = 0

        def __call__(self):
            self.n += 1
            if self.n == 1:
                return []
            return [
                {"name": "cookie2", "value": "abc"},
                {"name": "_m_h5_tk", "value": "fff_123"},
            ]

    fake_cookies = FakeCookies()

    fake_page = MagicMock()
    fake_page.url = "https://www.goofish.com/login"
    fake_page.content.return_value = "<html>login</html>"

    fake_context = MagicMock()
    fake_context.cookies = fake_cookies
    fake_context.new_page.return_value = fake_page

    fake_browser = MagicMock()
    fake_browser.new_context.return_value = fake_context

    launch_kwargs = {}

    def launch(**kwargs):
        launch_kwargs.update(kwargs)
        return fake_browser

    fake_chromium = MagicMock()
    fake_chromium.launch = launch

    fake_playwright = MagicMock()
    fake_playwright.chromium = fake_chromium

    fake_manager = MagicMock()
    fake_manager.start.return_value = fake_playwright

    monkeypatch.setattr(
        "goofish_mcp.browser_login._playwright_manager", lambda: fake_manager
    )
    monkeypatch.setattr("goofish_mcp.browser_login.time.sleep", lambda _s: None)

    from goofish_mcp.browser_login import login_with_browser
    from goofish_mcp.session import has_login, load_cookie

    result = login_with_browser(5)

    assert result == {"ok": True, "logged_in": True}
    assert launch_kwargs.get("headless") is False
    assert has_login()
    assert "cookie2=abc" in load_cookie()
    assert "_m_h5_tk=fff_123" in load_cookie()
    fake_browser.close.assert_called()
    fake_playwright.stop.assert_called()
    assert "abc" not in result
    assert "fff_123" not in result