from __future__ import annotations

from typing import Any

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:
    from mcp.server.mcpserver import MCPServer as FastMCP

from goofish_mcp.bridge import BridgeError, call_bridge
from goofish_mcp.browser_login import login_with_browser
from goofish_mcp.normalize import normalize_search
from goofish_mcp.session import (
    clear_cookie,
    has_login,
    save_cookie,
    session_path,
)

SORT_FIELDS = frozenset({"price", "create", "reduce", "pos", "modify", "credit"})
SORT_VALUES = frozenset({"desc", "asc", "credit_desc"})
PUBLISH_DAYS = frozenset({"1", "3", "7", "14"})
FAVOR_KINDS = frozenset({"all", "reduce", "valid", "invalid"})
ORDER_STATUSES = frozenset(
    {"all", "not_pay", "not_ship", "shipped", "not_rate", "refund"}
)
QUICK_FILTERS = frozenset(
    {
        "filterPersonal",
        "filterAppraise",
        "gameAccountInsurance",
        "filterFreePostage",
        "filterHighLevelYxpSeller",
        "filterNew",
        "inspectedPhone",
        "filterOneKeyResell",
    }
)

mcp = FastMCP("goofish")


def _bad_request(message: str) -> dict:
    return {"ok": False, "error": "BAD_REQUEST", "message": message}


def _call_bridge_safe(cmd: str, args: dict | None = None) -> dict:
    try:
        return call_bridge(cmd, args)
    except BridgeError as exc:
        return {"ok": False, "error": "BRIDGE_ERROR", "message": str(exc)}


def _bridge_data(cmd: str, args: dict | None = None) -> dict:
    result = _call_bridge_safe(cmd, args)
    if not result.get("ok"):
        return result
    return {"ok": True, "data": result.get("data")}


@mcp.tool(
    name="auth_status",
    description="查询当前是否已登录闲鱼，以及会话文件路径。不会在结果中返回 Cookie。",
)
def auth_status() -> dict:
    return {
        "logged_in": has_login(),
        "session_path": str(session_path()),
    }


@mcp.tool(
    name="auth_login_browser",
    description="打开可见 Chromium 浏览器，供用户扫码或输入账号密码登录。超时可再次调用。",
)
def auth_login_browser(timeout_sec: int = 180) -> dict:
    return login_with_browser(timeout_sec)


@mcp.tool(
    name="auth_import_cookie",
    description="将已有闲鱼 Cookie 保存到本机会话文件，便于已登录环境复用。成功时不回显 Cookie。",
)
def auth_import_cookie(cookie: str) -> dict:
    save_cookie(cookie)
    return {"ok": True}


@mcp.tool(
    name="auth_logout",
    description="清除本机保存的闲鱼会话 Cookie，相当于退出登录。",
)
def auth_logout() -> dict:
    clear_cookie()
    return {"ok": True}


@mcp.tool(
    name="search_items",
    description="按关键词搜索闲鱼商品，可分页、排序、价格与地区筛选。需已登录。",
)
def search_items(
    keyword: str,
    page_number: int = 1,
    rows_per_page: int = 30,
    sort_field: str = "price",
    sort_value: str = "asc",
    price_from: float | None = None,
    price_to: float | None = None,
    publish_days: str | None = None,
    quick_filters: list[str] | None = None,
    latitude: float | None = None,
    longitude: float | None = None,
    custom_distance: str | None = None,
    province: str | None = None,
    city: str | None = None,
    area: str | None = None,
    exclude_multi_places: bool = False,
) -> dict:
    if sort_field not in SORT_FIELDS:
        return _bad_request(f"无效的 sort_field: {sort_field}")
    if sort_value not in SORT_VALUES:
        return _bad_request(f"无效的 sort_value: {sort_value}")
    if publish_days is not None and publish_days not in PUBLISH_DAYS:
        return _bad_request(f"无效的 publish_days: {publish_days}")
    if quick_filters:
        invalid = [f for f in quick_filters if f not in QUICK_FILTERS]
        if invalid:
            return _bad_request(f"无效的 quick_filters: {', '.join(invalid)}")

    bridge_args: dict[str, Any] = {
        "keyword": keyword,
        "pageNumber": page_number,
        "rowsPerPage": rows_per_page,
        "sortField": sort_field,
        "sortValue": sort_value,
    }
    if custom_distance is not None:
        bridge_args["customDistance"] = custom_distance
    if latitude is not None and longitude is not None:
        bridge_args["gps"] = {"latitude": latitude, "longitude": longitude}

    filter_obj: dict[str, Any] = {}
    price_range: dict[str, Any] = {}
    if price_from is not None:
        price_range["from"] = price_from
    if price_to is not None:
        price_range["to"] = price_to
    if price_range:
        filter_obj["priceRange"] = price_range
    if publish_days is not None:
        filter_obj["publishDays"] = publish_days
    if quick_filters:
        filter_obj["quickFilters"] = quick_filters
    if filter_obj:
        bridge_args["filter"] = filter_obj

    if province or city or area or exclude_multi_places:
        location_filter: dict[str, Any] = {}
        if province or city or area:
            location_filter["divisionList"] = [
                {
                    "province": province or "",
                    "city": city or "",
                    "area": area or "",
                }
            ]
        if exclude_multi_places:
            location_filter["excludeMultiPlacesSellers"] = True
        bridge_args["locationFilter"] = location_filter

    result = _call_bridge_safe("search", bridge_args)
    if not result.get("ok"):
        return result
    data = result.get("data") or {}
    return {
        "ok": True,
        "items": normalize_search(data),
        "data": data,
    }


@mcp.tool(
    name="get_item_detail",
    description="根据商品 ID 获取闲鱼商品详情。需已登录。",
)
def get_item_detail(item_id: str) -> dict:
    return _bridge_data("item.detail", {"itemId": item_id})


@mcp.tool(
    name="get_home_feed",
    description="获取闲鱼首页推荐流。需已登录。",
)
def get_home_feed(
    page_number: int = 1,
    page_size: int = 30,
    item_id: str | None = None,
    mach_id: str | None = None,
) -> dict:
    args: dict[str, Any] = {"pageNumber": page_number, "pageSize": page_size}
    if item_id is not None:
        args["itemId"] = item_id
    if mach_id is not None:
        args["machId"] = mach_id
    return _bridge_data("home.feed", args)


@mcp.tool(
    name="get_user_nav",
    description="获取当前登录用户的导航/菜单信息。需已登录。",
)
def get_user_nav() -> dict:
    return _bridge_data("user.nav")


@mcp.tool(
    name="get_user_head",
    description="获取用户头像与头部资料；默认查询自己。需已登录。",
)
def get_user_head(self: bool = True) -> dict:
    return _bridge_data("user.head", {"self": self})


@mcp.tool(
    name="query_user",
    description="根据会话 ID 查询用户信息（如聊天对方资料）。需已登录。",
)
def query_user(
    session_id: str,
    session_type: int = 1,
    query_type: int = 0,
    is_owner: bool = False,
) -> dict:
    return _bridge_data(
        "user.query",
        {
            "sessionId": session_id,
            "type": query_type,
            "sessionType": session_type,
            "isOwner": is_owner,
        },
    )


@mcp.tool(
    name="list_favorites",
    description="列出收藏夹中的商品，可按 kind 筛选。需已登录。",
)
def list_favorites(
    kind: str = "all",
    page_number: int = 1,
    rows_per_page: int = 20,
) -> dict:
    if kind not in FAVOR_KINDS:
        return _bad_request(f"无效的 kind: {kind}")
    return _bridge_data(
        "favor.list",
        {"kind": kind, "pageNumber": page_number, "rowsPerPage": rows_per_page},
    )


@mcp.tool(
    name="list_bought_orders",
    description="列出买到的订单，可按订单状态筛选。需已登录。",
)
def list_bought_orders(status: str = "all", page_number: int = 1) -> dict:
    if status not in ORDER_STATUSES:
        return _bad_request(f"无效的 status: {status}")
    return _bridge_data("order.bought", {"status": status, "pageNumber": page_number})


@mcp.tool(
    name="im_list_conversations",
    description="分页列出 IM 会话列表。需已登录并已完成 IM 注册。",
)
def im_list_conversations(start_timestamp: int = 0, limit_num: int = 20) -> dict:
    return _bridge_data(
        "im.conversations",
        {"startTimeStamp": start_timestamp, "limitNum": limit_num},
    )


@mcp.tool(
    name="im_create_item_conversation",
    description="围绕指定商品创建与对方的 IM 会话。需已登录。",
)
def im_create_item_conversation(
    self_user_id: str,
    peer_user_id: str,
    item_id: str,
    order_id: str = "",
    source: str = "",
) -> dict:
    args: dict[str, Any] = {
        "selfUserId": self_user_id,
        "peerUserId": peer_user_id,
        "itemId": item_id,
    }
    if order_id:
        args["orderId"] = order_id
    if source:
        args["source"] = source
    return _bridge_data("im.createItemConversation", args)


@mcp.tool(
    name="im_send_text",
    description="在指定会话中发送文本消息。需已登录。",
)
def im_send_text(
    conversation_id: str,
    conversation_type: int,
    text: str,
    receivers: list[str],
) -> dict:
    return _bridge_data(
        "im.sendText",
        {
            "conversationId": conversation_id,
            "conversationType": conversation_type,
            "text": text,
            "receivers": receivers,
        },
    )


@mcp.tool(
    name="im_listen",
    description="在指定秒数内监听并收集格式化 IM 消息，超时返回已收到的列表。需已登录。",
)
def im_listen(timeout_sec: int = 10) -> dict:
    return _bridge_data("im.listen", {"timeoutSec": timeout_sec})


def main() -> None:
    mcp.run(transport="stdio")