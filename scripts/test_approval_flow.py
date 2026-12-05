import os
import sys
"""审批与催办测试：折扣审批流 / 信用额度放行 / 自动催办。用法：python test_approval_flow.py"""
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
    admin = call("/api/auth/login", "POST", {"username": "admin", "password": "admin123"})["access_token"]
    tag = int(time.time()) % 100000

    # 1. 折扣审批流：超阈值自动进待审批 → 发送被拦 → 批准后可发
    q = call(
        "/api/quotations",
        "POST",
        {"customer_id": 1, "currency": "SAR", "discount_pct": 10,
         "items": [{"product_id": 1, "oe_no": "25100-03011", "name_snapshot": "Water pump", "unit": "pcs", "qty": 10, "unit_price": 30.25}]},
        admin,
    )
    print(f"discount quote: {q['quote_no']} status={q['status']}")
    assert q["status"] == "PENDING_APPROVAL", "折扣 10% > 5% 应自动进审批"
    try:
        call(f"/api/quotations/{q['id']}/send?channel=EMAIL", "POST", token=admin)
        raise AssertionError("待审批报价不应允许发送")
    except urllib.error.HTTPError as e:
        assert e.code == 400
    r = call(f"/api/quotations/{q['id']}/approve", "POST", {"action": "approve"}, admin)
    assert r["status"] == "DRAFT"
    r = call(f"/api/quotations/{q['id']}/send?channel=EMAIL", "POST", token=admin)
    assert r["status"] == "SENT"
    print("discount approval flow: ok")

    # 2. 手动提交审批
    q2 = call(
        "/api/quotations",
        "POST",
        {"customer_id": 1, "currency": "SAR", "discount_pct": 0,
         "items": [{"product_id": 1, "oe_no": "25100-03011", "name_snapshot": "Water pump", "unit": "pcs", "qty": 1, "unit_price": 30.25}]},
        admin,
    )
    r = call(f"/api/quotations/{q2['id']}/submit-approval", "POST", token=admin)
    assert r["status"] == "PENDING_APPROVAL"
    call(f"/api/quotations/{q2['id']}/approve", "POST", {"action": "reject"}, admin)
    print("manual submit+reject: ok")

    # 3. 信用额度：小额额度客户下大单 → 超信用标记 → 放行
    cust = call("/api/customers", "POST", {"name": f"信用客户{tag}", "credit_limit": 100, "owner_name": "李明"}, admin)
    q3 = call(
        "/api/quotations",
        "POST",
        {"customer_id": cust["id"], "currency": "SAR",
         "items": [{"product_id": 1, "oe_no": "25100-03011", "name_snapshot": "Water pump", "unit": "pcs", "qty": 50, "unit_price": 30.25}]},
        admin,
    )
    o = call(f"/api/orders/from-quote/{q3['id']}", "POST", token=admin)
    d = call(f"/api/orders/{o['id']}", token=admin)
    print(f"credit order: {o['order_no']} credit_exceeded={d['credit_exceeded']}")
    assert d["credit_exceeded"] is True, "超过信用额度应标记"
    call(f"/api/orders/{o['id']}/approve-credit", "POST", token=admin)
    print("credit approve: ok")

    # 4. 自动催办（把报价回访阈值调 0 → 已发送报价即催）
    call("/api/system/settings", "POST", {"remind_days_quote": "0"}, admin)
    r = call("/api/system/run-reminders", "POST", token=admin)
    print(f"reminders: sent={len(r['sent'])} first={r['sent'][0] if r['sent'] else '—'}")
    assert len(r["sent"]) >= 1
    r2 = call("/api/system/run-reminders", "POST", token=admin)
    assert len(r2["sent"]) == 0, "同一天重复催办应去重"
    call("/api/system/settings", "POST", {"remind_days_quote": "3"}, admin)
    print("reminder dedupe: ok")

    print("ALL OK - approval & reminders flow passed")


if __name__ == "__main__":
    main()
