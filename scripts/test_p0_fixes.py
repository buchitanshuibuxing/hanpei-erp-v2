import os
import sys
"""P0 修复验证：订单取消 / 报价复制 / 分页 / 状态筛选。用法：python test_p0_fixes.py"""
import json
import time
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
    tag = int(time.time()) % 100000

    # 1. 报价复制（明细全量复制为新草稿）
    q = call(
        "/api/quotations",
        "POST",
        {"customer_id": 1, "currency": "SAR", "discount_pct": 3,
         "items": [{"product_id": 1, "oe_no": "25100-03011", "name_snapshot": "Water pump", "unit": "pcs", "qty": 7, "unit_price": 31.5}]},
        token,
    )
    nq = call(f"/api/quotations/{q['id']}/duplicate", "POST", token=token)
    assert nq["id"] != q["id"] and nq["status"] == "DRAFT" and nq["parent_quotation_id"] == q["id"]
    detail = call(f"/api/quotations/{nq['id']}", token=token)
    assert detail["items"][0]["qty"] == 7 and abs(detail["items"][0]["unit_price"] - 31.5) < 0.01
    assert detail["discount_pct"] == 3 and abs(detail["total"] - q["total"]) < 0.01
    print(f"duplicate: {q['quote_no']} -> {nq['quote_no']} items copied ok")

    # 2. 订单取消（含防护）
    o = call(f"/api/orders/from-quote/{nq['id']}", "POST", token=token)
    r = call(f"/api/orders/{o['id']}/cancel", "POST", {"reason": "P0 走查测试取消"}, token)
    assert r["status"] == "CANCELLED"
    d = call(f"/api/orders/{o['id']}", token=token)
    assert d["status"] == "CANCELLED"
    try:
        call(f"/api/orders/{o['id']}/cancel", "POST", {"reason": "重复取消"}, token)
        raise AssertionError("重复取消应拒绝")
    except urllib.error.HTTPError as e:
        assert e.code == 400
    print("cancel order + double-cancel guard: ok")

    # 3. 状态筛选
    rows = call("/api/orders?status=CANCELLED&page=1&size=50", token=token)
    assert rows and all(x["status"] == "CANCELLED" for x in rows)
    print(f"status filter: {len(rows)} cancelled rows ok")

    # 4. 分页（第 2 页与第 1 页内容不同）
    p1 = call("/api/orders?page=1&size=10", token=token)
    p2 = call("/api/orders?page=2&size=10", token=token)
    assert len(p1) == 10 and len(p2) > 0 and p1[0]["order_no"] != p2[0]["order_no"]
    print(f"pagination: page1={len(p1)} page2={len(p2)} ok")

    print("ALL OK - P0 fixes verified")


if __name__ == "__main__":
    main()
