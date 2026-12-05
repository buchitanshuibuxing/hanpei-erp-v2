import os
import sys
"""客户价格记忆验证：同客户同 OE 报价后，新报价自动带出上次价格。用法：python test_price_memory.py"""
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


import urllib.error  # noqa: E402

_orig_call = call


def call(path, method="GET", body=None, token=None):  # noqa: F811
    try:
        return _orig_call(path, method, body, token)
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, path)
        print(e.read().decode("utf-8")[:500])
        raise


token = call("/api/auth/login", "POST", {"username": "admin", "password": "admin123"})["access_token"]
custs = call("/api/customers", token=token)
cust = next((c for c in custs if c["name"] == "WalkThrough Customer"), custs[0])

oe = f"99999-{int(time.time()) % 100000:05d}"  # 唯一 OE，避免历史干扰
uid = int(time.time()) % 100000

# 第一次报价：单价 66.6
q1 = call(
    "/api/quotations",
    "POST",
    {
        "customer_id": cust["id"],
        "buyer_name": cust["name"],
        "currency": "USD",
        "valid_days": 30,
        "items": [{"oe_no": oe, "name_snapshot": "Memory test item", "qty": 10, "unit_price": 66.6, "unit": "pcs"}],
    },
    token,
)
m1 = call(f"/api/quotations/price-memory?customer_id={cust['id']}&oe={oe}", token=token)
assert m1["last"] and abs(m1["last"]["price"] - 66.6) < 1e-6, f"应记忆 66.6，得到 {m1}"
assert m1["last"]["quote_no"] == q1["quote_no"]

# 归一化互认：带分隔符不同写法同样命中
from urllib.parse import quote_plus  # noqa: E402

m2 = call(f"/api/quotations/price-memory?customer_id={cust['id']}&oe={quote_plus(oe.replace('-', ' '))}", token=token)
assert m2["last"] and abs(m2["last"]["price"] - 66.6) < 1e-6

# 第二次报价 88.8 → memory 应更新为最新价
call(
    "/api/quotations",
    "POST",
    {
        "customer_id": cust["id"],
        "buyer_name": cust["name"],
        "currency": "USD",
        "valid_days": 30,
        "items": [{"oe_no": oe, "name_snapshot": "Memory test item", "qty": 5, "unit_price": 88.8, "unit": "pcs"}],
    },
    token,
)
m3 = call(f"/api/quotations/price-memory?customer_id={cust['id']}&oe={oe}", token=token)
assert abs(m3["last"]["price"] - 88.8) < 1e-6, "最新价应优先"
assert len(m3["history"]) >= 2, "历史应保留多条"

# 其他客户不串价
m4 = call(f"/api/quotations/price-memory?customer_id={cust['id'] + 999999}&oe={oe}", token=token)
assert not m4["last"], "不同客户不应串价"

print("ALL OK - price memory verified")
