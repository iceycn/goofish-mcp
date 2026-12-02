import json
import os
from pathlib import Path


def session_path() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("USERPROFILE", Path.home()))
    else:
        base = Path(os.environ.get("HOME", Path.home()))
    return base / ".goofish-mcp" / "session.json"


def load_cookie() -> str | None:
    path = session_path()
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    cookie = data.get("cookie")
    if not isinstance(cookie, str):
        return None
    return cookie


def save_cookie(cookie: str) -> None:
    path = session_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"cookie": cookie}), encoding="utf-8")
    if os.name != "nt":
        os.chmod(path, 0o600)


def clear_cookie() -> None:
    path = session_path()
    if path.is_file():
        path.unlink()


def has_login() -> bool:
    cookie = load_cookie()
    if not cookie:
        return False
    return "cookie2=" in cookie and "_m_h5_tk=" in cookie