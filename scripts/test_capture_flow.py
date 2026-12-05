import os
import sys
"""客户画像采集测试：单条/批量/编辑/字段完整。用法：python test_capture_flow.py"""
import json
import time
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
    tag = int(time.time()) % 100000

    # 1. 单条采集完整画像
    r = call("/api/crm/leads", "POST", {
        "contact_name": f"客户画像{tag}",
        "company": "Al-Noor Auto Parts",
        "whatsapp": "+966500000111",
        "facebook": "facebook.com/alnoor",
        "customer_type": "WHOLESALE",
        "country": "Saudi Arabia",
        "channel": "FB_POST",
        "interest_products": "25100-03011 水泵, 刹车片",
        "note": "月采购 2 个柜",
    }, token)
    leads = call("/api/crm/leads", token=token)
    me = next(l for l in leads if l["id"] == r["id"])
    assert me["whatsapp"] == "+966500000111" and me["facebook"] == "facebook.com/alnoor"
    assert me["customer_type"] == "WHOLESALE" and "水泵" in me["interest_products"]
    print("single capture: whatsapp/facebook/type/interest ok")

    # 2. 批量采集（中文类型别名）
    r = call("/api/crm/leads/batch", "POST", {"items": [
        {"contact_name": f"批量A{tag}", "whatsapp": "+966500000222", "customer_type": "WHOLESALE", "interest_products": "滤清器"},
        {"contact_name": f"批量B{tag}", "facebook": "facebook.com/bB", "customer_type": "REPAIR", "interest_products": "刹车盘"},
        {"contact_name": "", "whatsapp": "", "facebook": ""},  # 空行跳过
    ]}, token)
    print(f"batch capture: created={r['created']}")
    assert r["created"] == 2

    # 3. 编辑画像
    call(f"/api/crm/leads/{r and me['id']}", "PUT", {"customer_type": "TRADE", "whatsapp": "+966500000999"}, token)
    leads = call("/api/crm/leads", token=token)
    me2 = next(l for l in leads if l["id"] == me["id"])
    assert me2["customer_type"] == "TRADE" and me2["whatsapp"] == "+966500000999"
    print("edit profile: ok")

    # 4. 名录筛批发商（API 全量返回后前端过滤，此处验证字段可用于过滤）
    wholesale = [l for l in leads if l["customer_type"] == "WHOLESALE" and f"批量A{tag}" in l["contact_name"]]
    assert wholesale and wholesale[0]["interest_products"] == "滤清器"
    print("directory filter data: ok")

    print("ALL OK - customer capture flow passed")


if __name__ == "__main__":
    main()
