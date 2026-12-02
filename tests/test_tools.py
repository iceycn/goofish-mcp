def _registered_tool_names(mcp) -> set[str]:
    if hasattr(mcp, "_tool_manager"):
        return {t.name for t in mcp._tool_manager.list_tools()}
    raise AssertionError("无法列举已注册的 MCP 工具")


def test_all_client_tools_are_registered():
    from goofish_mcp.server import mcp

    names = _registered_tool_names(mcp)
    expected = {
        "auth_status",
        "auth_login_browser",
        "auth_import_cookie",
        "auth_logout",
        "search_items",
        "get_item_detail",
        "get_home_feed",
        "get_user_nav",
        "get_user_head",
        "query_user",
        "list_favorites",
        "list_bought_orders",
        "im_list_conversations",
        "im_create_item_conversation",
        "im_send_text",
        "im_listen",
    }
    assert expected <= names


def test_search_items_rejects_invalid_sort_field():
    from goofish_mcp.server import search_items

    result = search_items("键盘", sort_field="not_a_sort")
    assert result["ok"] is False
    assert result["error"] == "BAD_REQUEST"


def test_auth_import_cookie_does_not_echo_cookie(tmp_path, monkeypatch):
    from goofish_mcp.server import auth_import_cookie

    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setenv("HOME", str(tmp_path))

    secret = "cookie2=abc; _m_h5_tk=fff_123"
    result = auth_import_cookie(secret)
    assert result == {"ok": True}
    assert secret not in str(result)