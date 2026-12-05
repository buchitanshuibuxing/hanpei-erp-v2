import os
import sys
"""应收账龄验证：账期→到期日自动计算→改到期日→90+ 分桶。用法：python test_aging.py"""
import json
import urllib.request
from datetime import date, timedelta

BASE = os.environ.get("ERP_BASE_URL", "http://127.0.0.1:8008")


def call(path, method="GET", body=None, token=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


token = call("/api/auth/login", "POST", {"username": "admin", "password": "admin123"})["access_token"]

# 1. 建客户（账期 30 天）
c = call(
    "/api/customers",
    "POST",
    {"name": "账龄测试客户A", "country": "UAE", "currency": "USD", "credit_days": 30, "credit_limit": 0},
    token,
)
assert c["credit_days"] == 30
print("customer credit_days=30 ok")

# 2. 报价 → 转订单
q = call(
    "/api/quotations",
    "POST",
    {
        "customer_id": c["id"],
        "buyer_name": "账龄测试客户A",
        "currency": "USD",
        "valid_days": 30,
        "items": [{"oe_no": "88888-00001", "name_snapshot": "aging test", "qty": 5, "unit_price": 100, "unit": "pcs"}],
    },
    token,
)
o = call(f"/api/orders/from-quote/{q['id']}", "POST", token=token)
assert o["due_date"] is None
print(f"order {o['order_no']} created, due_date empty before shipment")

# 3. 批次推进到 DEPARTED → due_date = 今天 + 30 天
s = call(
    f"/api/orders/{o['id']}/shipments",
    "POST",
    {"items": [{"order_item_id": o["items"][0]["id"], "qty": 5}]},
    token,
)
s = s["shipments"][-1]
call(f"/api/shipments/{s['id']}", "PUT", {"status": "DEPARTED", "bl_no": "AGING-BL-1"}, token)
o2 = call(f"/api/orders/{o['id']}", token=token)
expect = (date.today() + timedelta(days=30)).isoformat()
assert o2["due_date"] == expect, f"due_date 应为 {expect}，实际 {o2['due_date']}"
print(f"due_date auto = {o2['due_date']} (=出运日+30天) ok")

# 4. 改到期日为 90 天前 → 留痕
old_due = (date.today() - timedelta(days=90)).isoformat()
call(f"/api/orders/{o['id']}", "PUT", {"due_date": old_due}, token)
o3 = call(f"/api/orders/{o['id']}", token=token)
assert o3["due_date"] == old_due
print(f"due_date edited to {old_due} ok")

# 5. 账龄报表：该单应在 90+ 桶，金额 = 未收 500
ag = call("/api/reports/aging", token=token)
row = next((r for r in ag["rows"] if r["order_no"] == o["order_no"]), None)
assert row, "账龄报表应包含该订单"
assert row["bucket"] == "90+", f"应落在 90+ 桶，实际 {row['bucket']}"
assert abs(row["unpaid"] - 500) < 0.01
assert row["basis"] == "到期日"
assert ag["buckets"]["90+"]["count"] >= 1
print(f"aging bucket=90+ days={row['aging_days']} unpaid={row['unpaid']} ok")

print("ALL OK - aging verified")
