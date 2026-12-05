import os
import sys
"""自动采集测试：智能解析真实文本 + 采集入库 + 未配置通道友好提示。用法：python test_autocollect_flow.py"""
import json
import urllib.error
import urllib.request

BASE = os.environ.get("ERP_BASE_URL", "http://127.0.0.1:8008")


def call(path, method="GET", body=None, token=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


def main():
    token = call("/api/auth/login", "POST", {"username": "admin", "password": "admin123"})["access_token"]

    # 1. 智能解析：模拟 FB 评论区/群消息整段粘贴
    text = """Mohammed +966 50 123 4567 wholesale water pump dealer
Name: Ali, WhatsApp +971501112223, facebook.com/ali.parts, 需要刹车片和滤清器
Gulf Auto Parts LLC +965 9988 7766 interested in 25100-03011
random text without contact info
Ahmed (repair workshop) +964 770 111 2233 need brake disc"""
    r = call("/api/growth/smart-parse", "POST", {"text": text}, token)
    rows = r["rows"]
    print(f"smart parse: {len(rows)} rows")
    for x in rows:
        print(f"  - {x['contact_name']} | {x['whatsapp']} | {x['facebook']} | {x['customer_type']} | {x['country']} | {x['interest_products']}")
    assert len(rows) == 4  # 无联系方式行不建档
    m = {x["whatsapp"].replace(" ", ""): x for x in rows if x["whatsapp"]}
    assert "966501234567" in m or "+966501234567".replace(" ", "") in m or any("966" in k for k in m)
    first = rows[0]
    assert first["customer_type"] == "WHOLESALE", "wholesale 关键词应识别为批发商"
    assert first["country"] == "Saudi Arabia", "按 +966 区号猜国家"
    ali = next(x for x in rows if "ali" in x["contact_name"].lower() or "ali" in x["facebook"])
    assert ali["facebook"] and "刹车" in ali["interest_products"], "中文品类识别"
    gulf = next(x for x in rows if "25100-03011" in x["interest_products"])
    assert gulf["customer_type"] == "WHOLESALE", "LLC 启发式判批发商"
    ahmed = next(x for x in rows if x["whatsapp"] and "964" in x["whatsapp"])
    assert ahmed["customer_type"] == "RETAIL", "repair workshop 应判维修/零售类"

    # 2. 一键入库
    r = call("/api/growth/capture", "POST", {"rows": rows}, token)
    assert r["created"] == 4
    leads = call("/api/crm/leads", token=token)
    assert any(l["whatsapp"] and "966" in l["whatsapp"] for l in leads)
    print(f"capture: created={r['created']}")

    # 3. 未配置通道友好提示
    for ep, kw in (("/api/growth/maps-search", "Google"), ("/api/growth/fb-sync", "Facebook")):
        try:
            call(ep, "POST", {"query": "test", "location": ""}, token)
            raise AssertionError(f"{ep} 未配置应报错")
        except urllib.error.HTTPError as e:
            detail = json.loads(e.read())["detail"]
            assert e.code == 400 and kw in detail
            print(f"{ep} not configured -> friendly error ok")

    # 4. 配置保存/读取
    call("/api/growth/collect-config", "POST", {"google_maps_api_key": "TESTKEY"}, token)
    cfg = call("/api/growth/collect-config", token=token)
    assert cfg["google_maps_api_key"] == "TESTKEY"
    call("/api/growth/collect-config", "POST", {"google_maps_api_key": ""}, token)
    print("collect config: ok")

    print("ALL OK - auto collect flow passed")


if __name__ == "__main__":
    main()
