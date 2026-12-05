import os
import sys
"""采购库存闭环测试：建供应商 -> 采购单 -> 到货入库 -> 库存余额/流水。用法：python test_purchase_flow.py"""
import json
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

    # 记录初始库存（测试可重复运行）
    before = {b["code"]: b["qty"] for b in call("/api/stock/balances", token=token)}
    init_qty = before.get("HP-0001", 0)

    sup = call(
        "/api/suppliers",
        "POST",
        {"name": "广州华配制造厂", "contact_name": "陈生", "phone": "13800000000"},
        token,
    )
    print(f"supplier: {sup['id']} {sup['name']}")

    po = call(
        "/api/purchase-orders",
        "POST",
        {
            "supplier_id": sup["id"],
            "expected_date": "2026-11-25",
            "items": [
                {"product_id": 1, "oe_no": "25100-03011", "name_snapshot": "Water pump", "unit": "pcs", "qty": 100, "price": 18.6},
                {"product_id": 2, "oe_no": "22441-03050", "name_snapshot": "Valve cover gasket", "unit": "pcs", "qty": 200, "price": 3.9},
            ],
        },
        token,
    )
    print(f"po: {po['po_no']} total={po['total']} items={len(po['items'])}")
    assert abs(po["total"] - 2640.0) < 0.01

    recv = call(
        f"/api/purchase-orders/{po['id']}/receive",
        "POST",
        {"items": [{"item_id": po["items"][0]["id"], "qty": 50}, {"item_id": po["items"][1]["id"], "qty": 100}]},
        token,
    )
    print(f"receive 1: status={recv['status_text']}")
    assert recv["status"] == "PARTIAL_RECEIVED"

    recv = call(
        f"/api/purchase-orders/{po['id']}/receive",
        "POST",
        {"items": [{"item_id": po["items"][0]["id"], "qty": 50}, {"item_id": po["items"][1]["id"], "qty": 100}]},
        token,
    )
    print(f"receive 2: status={recv['status_text']}")
    assert recv["status"] == "RECEIVED"

    balances = call("/api/stock/balances", token=token)
    pump = next((b for b in balances if b["code"] == "HP-0001"), None)
    print(f"stock: {len(balances)} rows, HP-0001 qty={pump['qty'] if pump else 'N/A'} cost={pump['avg_cost'] if pump else ''}")
    assert pump and pump["qty"] == init_qty + 100 and abs(pump["avg_cost"] - 18.6) < 0.01

    moves = call("/api/stock/moves", token=token)
    print(f"moves: {len(moves)} rows, latest={moves[0]['move_type']} {moves[0]['qty']}")
    assert len(moves) >= 4

    print("ALL OK - purchase & stock flow passed")


if __name__ == "__main__":
    main()
