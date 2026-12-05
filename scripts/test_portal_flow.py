import os
import sys
"""客户门户测试：开通/登录/只读隔离/单据下载/对账。用法：python test_portal_flow.py"""
import json
import time
import urllib.error
import urllib.request

BASE = os.environ.get("ERP_BASE_URL", "http://127.0.0.1:8008")


def call(path, method="GET", body=None, token=None, raw=False):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as resp:
        payload = resp.read()
        return payload if raw else json.loads(payload)


def main():
    admin = call("/api/auth/login", "POST", {"username": "admin", "password": "admin123"})["access_token"]
    tag = int(time.time()) % 100000

    # 1. 建客户 + 订单 + 收款（作为门户可见数据）
    cust = call("/api/customers", "POST", {"name": f"门户客户{tag}", "country": "Saudi Arabia"}, admin)
    q = call(
        "/api/quotations",
        "POST",
        {"customer_id": cust["id"], "currency": "SAR",
         "items": [{"product_id": 1, "oe_no": "25100-03011", "name_snapshot": "Water pump", "unit": "pcs", "qty": 10, "unit_price": 30.25}]},
        admin,
    )
    o = call(f"/api/orders/from-quote/{q['id']}", "POST", token=admin)
    call(f"/api/orders/{o['id']}/payments", "POST", {"stage": "DEPOSIT", "method": "TT", "amount": 100}, admin)

    # 2. 开通门户账号
    acc = call(f"/api/customers/{cust['id']}/portal", "POST", {"username": f"portal{tag}", "password": "pw123"}, admin)
    print(f"portal account: {acc['username']}")

    # 3. 登录（错密码拒绝）
    try:
        call("/api/portal/login", "POST", {"username": acc["username"], "password": "WRONG"})
        raise AssertionError("错密码应拒绝")
    except urllib.error.HTTPError as e:
        assert e.code == 401
    r = call("/api/portal/login", "POST", {"username": acc["username"], "password": "pw123"})
    pt = r["token"]
    assert r["customer"]["id"] == cust["id"]
    print("portal login: ok")

    # 4. 只读数据隔离：只见自己的订单
    orders = call("/api/portal/orders", token=pt)
    assert len(orders) == 1 and orders[0]["order_no"] == o["order_no"]
    assert orders[0]["received"] == 100 and "items" in orders[0]
    stmt = call("/api/portal/statements", token=pt)
    assert stmt["total"] == 302.5 and stmt["balance"] == 202.5
    print(f"portal data: 1 order, balance={stmt['balance']}")

    # 5. 单据下载（PI/PL）与越权拦截
    pi = call(f"/api/portal/orders/{o['id']}/pi", token=pt, raw=True)
    assert pi[:5] == b"%PDF-"
    try:
        call("/api/portal/orders/999999/pi", token=pt, raw=True)
        raise AssertionError("他人订单应拦截")
    except urllib.error.HTTPError as e:
        assert e.code == 404
    print("portal docs & 404 isolation: ok")

    # 6. 内部接口拒绝门户令牌
    try:
        call("/api/orders", token=pt)
        raise AssertionError("门户令牌不应访问内部接口")
    except urllib.error.HTTPError as e:
        assert e.code in (401, 403)
    print("portal token cannot access internal api: ok")

    print("ALL OK - portal flow passed")


if __name__ == "__main__":
    main()
