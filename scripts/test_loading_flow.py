import os
import sys
"""装柜计算/分箱明细/唛头测试。用法：python test_loading_flow.py"""
import json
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

    # 1. 装柜自动计算
    r = call("/api/shipments/loading-calc", "POST", {"carton_l": 0.5, "carton_w": 0.4, "carton_h": 0.3, "carton_weight": 20, "carton_count": 40}, token)
    print(f"loading calc: each={r['cbm_each']} total={r['total_cbm']} cbm / {r['total_weight']} kg -> {r['suggestion']}")
    assert abs(r["cbm_each"] - 0.06) < 0.001 and abs(r["total_cbm"] - 2.4) < 0.01
    assert r["suggestion"].endswith("20GP"), "40 箱小件应建议一个 20GP"

    # 2. 建报价→订单→带分箱明细的批次
    q = call(
        "/api/quotations",
        "POST",
        {"customer_id": 1, "currency": "SAR",
         "items": [{"product_id": 1, "oe_no": "25100-03011", "name_snapshot": "Water pump", "unit": "pcs", "qty": 60, "unit_price": 30.25}]},
        token,
    )
    o = call(f"/api/orders/from-quote/{q['id']}", "POST", token=token)
    items = [{"order_item_id": o["items"][0]["id"], "qty": 60, "ctn_no": "1-3"}]
    cartons = [
        {"ctn_no": "1", "length": 0.5, "width": 0.4, "height": 0.3, "weight": 20, "note": "易碎"},
        {"ctn_no": "2", "length": 0.5, "width": 0.4, "height": 0.3, "weight": 20, "note": ""},
        {"ctn_no": "3", "length": 0.5, "width": 0.4, "height": 0.3, "weight": 21, "note": ""},
    ]
    o = call(f"/api/orders/{o['id']}/shipments", "POST", {"items": items, "cartons": cartons}, token)
    s = o["shipments"][0]
    print(f"batch: {s['shipment_no']} ctn={s['total_ctn']} weight={s['total_weight']} cbm={s['total_cbm']} cartons={len(s['cartons'])}")
    assert s["total_ctn"] == 3 and abs(s["total_weight"] - 61) < 0.01 and abs(s["total_cbm"] - 0.18) < 0.01
    assert len(s["cartons"]) == 3 and s["cartons"][0]["note"] == "易碎"

    # 3. 唛头
    m = call(f"/api/shipments/{s['id']}/mark", "POST", token=token)
    print("mark:\n" + m["mark"])
    assert o["order_no"] in m["mark"] and "MADE IN CHINA" in m["mark"] and "C/NO.: 1-3" in m["mark"]

    # 4. 装箱单含 CARTON DETAILS（PDF 有效）
    pl = call(f"/api/shipments/{s['id']}/pl-pdf", "POST", {}, token, raw=True)
    assert pl[:5] == b"%PDF-" and len(pl) > 3000, "含分箱表的装箱单应更完整"
    print(f"pl with carton details: {len(pl)} bytes")

    print("ALL OK - loading & carton flow passed")


if __name__ == "__main__":
    main()
