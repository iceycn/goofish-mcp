from __future__ import annotations

import time

from goofish_mcp.session import save_cookie


def _playwright_manager():
    from playwright.sync_api import sync_playwright

    return sync_playwright()

LOGIN_URL = "https://www.goofish.com/login"
POLL_INTERVAL_SEC = 2

# Do not treat normal login hosts (passport.goofish.com) as challenges.
_CHALLENGE_URL_FRAGMENTS = ("captcha", "punish", "_____tmd_____", "x5secdata")
_CHALLENGE_CONTENT_MARKERS = (
    "nc-container",
    "baxia-dialog",
    "slide verify",
    "请完成安全验证",
)

_retained_sessions: list[tuple[object, object]] = []


def _cookies_to_header(cookies: list[dict]) -> str:
    return "; ".join(f"{c['name']}={c['value']}" for c in cookies)


def _has_required_cookies(cookie_header: str) -> bool:
    return "cookie2=" in cookie_header and "_m_h5_tk=" in cookie_header


def _page_has_challenge(page) -> bool:
    try:
        url = page.url.lower()
        if any(fragment in url for fragment in _CHALLENGE_URL_FRAGMENTS):
            return True
        content = page.content()
        return any(marker in content for marker in _CHALLENGE_CONTENT_MARKERS)
    except Exception:
        return False


def _retain_browser_session(playwright, browser) -> None:
    _retained_sessions.append((playwright, browser))


def login_with_browser(timeout_sec: int = 180) -> dict:
    playwright = _playwright_manager().start()
    browser = None
    try:
        # Prefer installed Chrome so first-time login need not download Chromium.
        try:
            browser = playwright.chromium.launch(headless=False, channel="chrome")
        except Exception:
            browser = playwright.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()
        page.goto(LOGIN_URL, wait_until="domcontentloaded")

        deadline = time.monotonic() + timeout_sec
        while time.monotonic() < deadline:
            if _page_has_challenge(page):
                _retain_browser_session(playwright, browser)
                return {
                    "ok": False,
                    "error": "AUTH_CHALLENGE",
                    "message": (
                        "检测到验证码或风控页面，请在已打开的浏览器窗口中完成验证后，"
                        "再次调用 auth_login_browser。"
                    ),
                }

            cookie_header = _cookies_to_header(context.cookies())
            if _has_required_cookies(cookie_header):
                save_cookie(cookie_header)
                browser.close()
                playwright.stop()
                return {"ok": True, "logged_in": True}

            time.sleep(POLL_INTERVAL_SEC)

        browser.close()
        playwright.stop()
        return {
            "ok": False,
            "error": "AUTH_TIMEOUT",
            "message": "登录超时，请重新调用 auth_login_browser。",
        }
    except Exception:
        if browser is not None:
            try:
                browser.close()
            except Exception:
                pass
        try:
            playwright.stop()
        except Exception:
            pass
        raise