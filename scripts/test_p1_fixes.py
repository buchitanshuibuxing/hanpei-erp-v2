import os
import sys
"""P1 修复验证：订单变更留痕 / 运费入利润 / 索赔 / 提成发放 / 门户确认 / 模板 / 安全库存。用法：python test_p1_fixes.py"""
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
    token = call("/api/auth/login", "POST", {"username": "admin", "password": "admin123"})["access_token"]
    tag = int(time.time()) % 100000

    # 0. 建单
    q = call(
        "/api/quotations",
        "POST",
        {"customer_id": 1, "currency": "SAR",
         "items": [{"product_id": 1, "oe_no": "25100-03011", "name_snapshot": "Water pump", "unit": "pcs", "qty": 10, "unit_price": 100, "cost_snapshot": 60}]},
        token,
    )
    o = call(f"/api/orders/from-quote/{q['id']}", "POST", token=token)

    # 1. 订单变更留痕（运费 + 明细改价）
    item_id = o["items"][0]["id"]
    r = call(
        f"/api/orders/{o['id']}",
        "PUT",
        {"shipping_cost": 350, "other_cost": 50, "items": [{"id": item_id, "unit_price": 120}]},
        token,
    )
    assert r["shipping_cost"] == 350 and r["total"] == 1200, f"total={r['total']}"
    logs = call(f"/api/orders/{o['id']}", token=token)["logs"]
    assert any("订单变更" in (x.get("remark") or x.get("note") or "") or "变更" in json.dumps(x, ensure_ascii=False) for x in logs), "变更应留痕"
    print(f"order edit + audit: total={r['total']} shipping={r['shipping_cost']} ok")

    # 2. 利润含运费/净利
    profits = call("/api/finance/profits", token=token)
    prow = next(p for p in profits if p["order_no"] == o["order_no"])
    assert prow["shipping_cost"] == 400 and prow["net_profit"] == (prow["profit"] - 400)
    print(f"profit: gross={prow['profit']} fees={prow['shipping_cost']} net={prow['net_profit']} ok")

    # 3. 售后索赔
    c = call("/api/finance/claims", "POST", {"order_no": o["order_no"], "customer_name": "WalkThrough Trading", "claim_type": "CLAIM", "amount": 200, "reason": f"P1走查{tag}"}, token)
    call(f"/api/finance/claims/{c['id']}/status", "POST", {"status": "RESOLVED", "resolution": "补货解决"}, token)
    claims = call("/api/finance/claims", token=token)
    hit = next(x for x in claims if x["id"] == c["id"])
    assert hit["status"] == "RESOLVED" and hit["resolution"] == "补货解决"
    print("claims flow: ok")

    # 4. 提成发放
    call(f"/api/orders/{o['id']}/payments", "POST", {"stage": "DEPOSIT", "method": "TT", "amount": 500}, token)
    comm = call("/api/finance/commissions", token=token)
    crow = next(x for x in comm["rows"] if x["order_no"] == o["order_no"])
    assert crow["paid"] is False
    call("/api/finance/commissions/mark-paid", "POST", {"order_nos": [o["order_no"]], "paid": True}, token)
    comm = call("/api/finance/commissions", token=token)
    crow = next(x for x in comm["rows"] if x["order_no"] == o["order_no"])
    assert crow["paid"] is True and crow["paid_at"]
    print("commission mark-paid: ok")

    # 5. 门户确认（portaltest 客户 119 的单）
    t2 = call("/api/portal/login", "POST", {"username": "portaltest", "password": "pw123"})["token"]
    orders = call("/api/portal/orders", token=t2)
    pid = orders[0]["id"]
    r = call(f"/api/portal/orders/{pid}/confirm", "POST", token=t2)
    assert r["ok"] and r["confirmed_at"]
    orders = call("/api/portal/orders", token=t2)
    assert orders[0]["customer_confirmed_at"], "确认时间应回传门户"
    print("portal confirm: ok")

    # 6. 导入模板下载（xlsx）
    for kind in ("products", "customers", "opening-orders", "opening-stock", "customs", "ali"):
        data = call(f"/api/system/import-template/{kind}", token=token, raw=True)
        assert data[:2] == b"PK", kind
    print("import templates: 6 kinds ok")

    # 7. 安全库存
    call("/api/products/1", "PUT", {"code": "HP-0001", "name_cn": "冷却水泵总成", "standard_price": 30.25, "safety_qty": 99999}, token)
    bals = call("/api/stock/balances", token=token)
    hb = next((b for b in bals if b["code"] == "HP-0001"), None)
    if hb:
        assert hb["safety_qty"] == 99999
    call("/api/products/1", "PUT", {"code": "HP-0001", "name_cn": "冷却水泵总成", "standard_price": 30.25, "safety_qty": 0}, token)
    print("safety qty flow: ok")

    print("ALL OK - P1 fixes verified")


if __name__ == "__main__":
    main()
