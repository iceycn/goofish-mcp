def normalize_search(payload: dict) -> list[dict]:
    data = payload.get("data") or {}
    result_list = data.get("resultList")
    if not result_list:
        return []

    items: list[dict] = []
    for entry in result_list:
        ex_content = (
            (entry.get("data") or {})
            .get("item", {})
            .get("main", {})
            .get("exContent", {})
        )
        item_id = ex_content.get("itemId") or ""
        price_parts = ex_content.get("price") or []
        price_text = "".join(
            (part.get("text") or "") for part in price_parts if isinstance(part, dict)
        )
        items.append(
            {
                "item_id": str(item_id) if item_id != "" else "",
                "title": ex_content.get("title") or "",
                "price_text": price_text,
                "area": ex_content.get("area") or "",
                "seller_nick": ex_content.get("userNickName") or "",
                "pic_url": ex_content.get("picUrl") or "",
                "want": ex_content.get("want") or "",
                "url": f"https://www.goofish.com/item?id={item_id}" if item_id else "",
            }
        )
    return items