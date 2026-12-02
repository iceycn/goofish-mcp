import json
import os
import subprocess
from pathlib import Path

from goofish_mcp.session import has_login, load_cookie

AUTH_REQUIRED_MESSAGE = (
    "需要登录。请调用 auth_login_browser，在弹出的浏览器里扫码或输入账号密码。"
)


class BridgeError(Exception):
    """Raised when the Node bridge fails or returns non-JSON output."""


def _default_bridge_script() -> Path:
    return Path(__file__).resolve().parents[2] / "bridge" / "index.mjs"


def bridge_script_path() -> Path:
    override = os.environ.get("GOOFISH_BRIDGE_SCRIPT")
    if override:
        return Path(override)
    return _default_bridge_script()


def call_bridge(cmd: str, args: dict | None = None) -> dict:
    if not has_login():
        return {
            "ok": False,
            "error": "AUTH_REQUIRED",
            "message": AUTH_REQUIRED_MESSAGE,
        }

    cookie = load_cookie()
    if not cookie:
        return {
            "ok": False,
            "error": "AUTH_REQUIRED",
            "message": AUTH_REQUIRED_MESSAGE,
        }

    payload = {
        "id": "1",
        "cmd": cmd,
        "cookie": cookie,
        "args": args if args is not None else {},
    }
    line = json.dumps(payload, ensure_ascii=False)

    script = bridge_script_path()
    try:
        proc = subprocess.run(
            ["node", str(script)],
            input=line,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise BridgeError("bridge process timed out") from exc

    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        raise BridgeError(
            f"bridge exited with code {proc.returncode}"
            + (f": {detail}" if detail else "")
        )

    stdout = (proc.stdout or "").strip()
    if not stdout:
        raise BridgeError("bridge produced empty stdout")

    try:
        return json.loads(stdout.splitlines()[-1])
    except json.JSONDecodeError as exc:
        raise BridgeError("bridge stdout is not valid JSON") from exc