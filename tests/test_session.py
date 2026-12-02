def test_roundtrip_cookie(tmp_path, monkeypatch):
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setenv("HOME", str(tmp_path))
    from goofish_mcp.session import load_cookie, save_cookie, clear_cookie, has_login

    assert load_cookie() is None
    assert has_login() is False
    save_cookie("cookie2=abc; _m_h5_tk=fff_123")
    assert has_login() is True
    assert "cookie2=abc" in load_cookie()
    clear_cookie()
    assert load_cookie() is None