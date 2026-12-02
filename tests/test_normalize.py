def test_normalize_search_joins_price_parts():
    from goofish_mcp.normalize import normalize_search

    payload = {
        "data": {
            "resultList": [
                {
                    "data": {
                        "item": {
                            "main": {
                                "exContent": {
                                    "itemId": "99",
                                    "title": "RTX",
                                    "area": "杭州",
                                    "userNickName": "a***b",
                                    "picUrl": "https://img.example/a.jpg",
                                    "want": "3人想要",
                                    "price": [
                                        {"text": "¥"},
                                        {"text": "100"},
                                        {"text": ".50"},
                                    ],
                                }
                            }
                        }
                    }
                }
            ]
        }
    }
    items = normalize_search(payload)
    assert items == [
        {
            "item_id": "99",
            "title": "RTX",
            "price_text": "¥100.50",
            "area": "杭州",
            "seller_nick": "a***b",
            "pic_url": "https://img.example/a.jpg",
            "want": "3人想要",
            "url": "https://www.goofish.com/item?id=99",
        }
    ]