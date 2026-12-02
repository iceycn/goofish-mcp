import json
import subprocess
import textwrap

import pytest

from goofish_mcp import session
from goofish_mcp.bridge import AUTH_REQUIRED_MESSAGE, call_bridge

FAKE_COOKIE = "cookie2=abc; _m_h5_tk=fff_123"


@pytest.fixture
def logged_in(tmp_path, monkeypatch):
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setenv("HOME", str(tmp_path))
    session.save_cookie(FAKE_COOKIE)


@pytest.fixture
def fake_bridge_script(tmp_path):
    script = tmp_path / "fake_bridge.mjs"
    script.write_text(
        textwrap.dedent(
            """
            import { readFileSync } from "node:fs";
            const input = readFileSync(0, "utf8");
            const req = JSON.parse(input.trim());
            const out = {
              id: req.id,
              ok: true,
              data: { cmd: req.cmd, keyword: req.args?.keyword ?? null },
            };
            console.log(JSON.stringify(out));
            """
        ),
        encoding="utf-8",
    )
    return script


def test_call_bridge_requires_login_when_no_session(tmp_path, monkeypatch):
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setenv("HOME", str(tmp_path))

    def forbid_node(*_args, **_kwargs):
        raise AssertionError("must not spawn node when not logged in")

    monkeypatch.setattr(subprocess, "run", forbid_node)

    result = call_bridge("search", {"keyword": "9070XT"})
    assert result == {
        "ok": False,
        "error": "AUTH_REQUIRED",
        "message": AUTH_REQUIRED_MESSAGE,
    }


def test_call_bridge_passes_cmd_and_keyword_via_stdin_not_argv(
    logged_in, fake_bridge_script, monkeypatch
):
    monkeypatch.setenv("GOOFISH_BRIDGE_SCRIPT", str(fake_bridge_script))

    captured: dict = {}

    real_run = subprocess.run

    def spy_run(cmd, *args, **kwargs):
        captured["cmd"] = list(cmd)
        captured["input"] = kwargs.get("input")
        return real_run(cmd, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", spy_run)

    result = call_bridge("search", {"keyword": "9070XT"})

    assert result["ok"] is True
    assert result["data"]["cmd"] == "search"
    assert result["data"]["keyword"] == "9070XT"

    argv = captured["cmd"]
    argv_str = " ".join(argv)
    assert FAKE_COOKIE not in argv_str
    assert "cookie2=" not in argv_str

    payload = json.loads(captured["input"])
    assert payload["cmd"] == "search"
    assert payload["args"]["keyword"] == "9070XT"
    assert payload["cookie"] == FAKE_COOKIE
    assert "id" in payload