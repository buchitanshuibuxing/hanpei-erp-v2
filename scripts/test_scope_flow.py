import os
import sys
"""归属与数据权限测试：业务员只见自己的客户/订单/报价；提成按人汇总。用法：python test_scope_flow.py"""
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
    name_a = f"业务A{tag}"
    name_b = f"业务B{tag}"

    # 1. 建两个业务员账号（初始密码 pw123）
    for n in (name_a, name_b):
        call("/api/system/users", "POST", {"username": n, "password": "pw123", "name": n, "role": "业务员"}, admin)
    ta = call("/api/auth/login", "POST", {"username": name_a, "password": "pw123"})["access_token"]
    tb = call("/api/auth/login", "POST", {"username": name_b, "password": "pw123"})["access_token"]
    print(f"users: {name_a} / {name_b}")

    # 2. 各自名下客户 + 报价转订单
    order_ids = {}
    for token, owner in ((ta, name_a), (tb, name_b)):
        cust = call("/api/customers", "POST", {"name": f"客户-{owner}", "country": "Saudi Arabia", "owner_name": owner}, admin)
        q = call(
            "/api/quotations",
            "POST",
            {"customer_id": cust["id"], "currency": "SAR",
             "items": [{"product_id": 1, "oe_no": "25100-03011", "name_snapshot": "Water pump", "unit": "pcs", "qty": 10, "unit_price": 30.25}]},
            token,
        )
        o = call(f"/api/orders/from-quote/{q['id']}", "POST", token=token)
        order_ids[owner] = o["id"]
        assert o["owner_name"] == owner, f"订单归属应继承客户归属，得到 {o['owner_name']}"
    print("order ownership: inherited from customer ok")

    # 3. 数据权限：A 只能看见自己的
    orders_a = call("/api/orders", token=ta)
    assert all(x["owner_name"] == name_a for x in orders_a) and any(x["id"] == order_ids[name_a] for x in orders_a)
    assert not any(x["id"] == order_ids[name_b] for x in orders_a), "业务A 不应看到业务B 的订单"
    custs_a = call("/api/crm/customers", token=ta)
    assert all(x["owner_name"] == name_a for x in custs_a), "业务A 只能看自己客户"
    try:
        call(f"/api/orders/{order_ids[name_b]}", token=ta)
        raise AssertionError("业务A 不应能打开业务B 的订单")
    except urllib.error.HTTPError as e:
        assert e.code in (403, 404)
    print("data scope: 业务员只见自己的客户/订单 ok")

    # 4. 管理员可见全部
    orders_all = call("/api/orders", token=admin)
    assert any(x["id"] == order_ids[name_a] for x in orders_all) and any(x["id"] == order_ids[name_b] for x in orders_all)
    print("admin sees all: ok")

    # 5. 提成按人汇总（先收一笔款才有提成）
    call(f"/api/orders/{order_ids[name_a]}/payments", "POST", {"stage": "DEPOSIT", "method": "TT", "amount": 302.5}, token=admin)
    comm = call("/api/finance/commissions", token=admin)
    owners = {x["owner_name"]: x for x in comm["by_owner"]}
    assert name_a in owners and name_b in owners, f"提成应按业务员汇总，得到 {list(owners)}"
    assert owners[name_a]["orders"] >= 1 and owners[name_a]["commission"] > 0
    print(f"commission by owner: ok ({len(owners)} owners)")

    print("ALL OK - scope & ownership flow passed")


if __name__ == "__main__":
    main()
