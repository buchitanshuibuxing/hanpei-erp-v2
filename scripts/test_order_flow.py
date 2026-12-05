import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
"""订单闭环端到端测试：转订单 -> 收款驱动状态 -> 分批出运 -> PI/装箱单 PDF。用法：python test_order_flow.py"""
import json
import os
import urllib.request

BASE = os.environ.get("ERP_BASE_URL", "http://127.0.0.1:8008")
OUT_DIR = os.path.join(ROOT, 'output')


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
    print("login: ok")

    q = call(
        "/api/quotations",
        "POST",
        {
            "customer_id": 1,
            "currency": "SAR",
            "items": [
                {"product_id": 1, "oe_no": "25100-03011", "name_snapshot": "Water pump", "unit": "pcs", "qty": 50, "unit_price": 30.25},
                {"product_id": 2, "oe_no": "22441-03050", "name_snapshot": "Valve cover gasket", "unit": "pcs", "qty": 100, "unit_price": 6.60},
            ],
        },
        token,
    )
    o = call(f"/api/orders/from-quote/{q['id']}", "POST", token=token)
    print(f"convert: {q['quote_no']} -> {o['order_no']} total={o['total']}")
    assert o["status"] == "PENDING_DEPOSIT" and abs(o["total"] - 2172.5) < 0.01

    o = call(
        f"/api/orders/{o['id']}/payments",
        "POST",
        {"stage": "DEPOSIT", "method": "TT", "amount": 651.75, "water_bill_no": "T/T-001"},
        token,
    )
    print(f"deposit: status={o['status_text']} received={o['received_amount']}")
    assert o["status"] == "PREPARING"

    items = [{"order_item_id": it["id"], "qty": it["qty"], "ctn_no": "1"} for it in o["items"]]
    o = call(
        f"/api/orders/{o['id']}/shipments",
        "POST",
        {"items": items, "total_ctn": 1, "total_cbm": 1.909, "total_weight": 432},
        token,
    )
    s = o["shipments"][0]
    print(f"batch: {s['shipment_no']} items={len(s['items'])}")
    assert len(s["items"]) == 2

    o = call(f"/api/shipments/{s['id']}", "PUT", {"status": "DEPARTED", "bl_no": "COSU628100"}, token)
    print(f"departed: order status={o['status_text']}")
    assert o["status"] in ("PARTIAL_SHIPPED", "SHIPPED")

    o = call(
        f"/api/orders/{o['id']}/payments",
        "POST",
        {"stage": "COLLECTION", "method": "COLLECTION", "amount": 720, "fee_amount": 20, "forwarder": "Swift"},
        token,
    )
    print(f"collection: status={o['status_text']}")
    assert o["status"] == "CLOSED"

    pi = call(f"/api/orders/{o['id']}/pi", token=token, raw=True)
    pl = call(
        f"/api/shipments/{s['id']}/pl-pdf",
        "POST",
        {"ctn": 1, "length": 1.26, "width": 1.09, "height": 1.39, "weight": 432},
        token,
        raw=True,
    )
    assert pi[:5] == b"%PDF-" and pl[:5] == b"%PDF-"
    os.makedirs(OUT_DIR, exist_ok=True)
    for name, data in ((f"{o['order_no']}-PI-test.pdf", pi), (f"{o['order_no']}-PL-test.pdf", pl)):
        with open(os.path.join(OUT_DIR, name), "wb") as f:
            f.write(data)
    print(f"pi pdf: {len(pi)} bytes | pl pdf: {len(pl)} bytes")
    print("ALL OK - order flow passed")


if __name__ == "__main__":
    main()
