"""回归夹具：在干净临时库上补齐历史测试脚本隐含依赖的前置业务数据。

原测试套件是在「已有真实数据的库」上跑的，换到干净库后 4 套会因缺
供应商 / 采购单 / 足够订单 / 门户账号而失败。这里统一用业务 API 造数据，
保持测试自包含，不依赖任何预置 db 快照。

由 scripts/run_all.py 在 seed 之后、测试之前自动调用。
"""
import json
import os
import urllib.error
import urllib.request

BASE = os.environ.get("ERP_BASE_URL", "http://127.0.0.1:8018")


def call(path, method="GET", body=None, token=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"{method} {path} -> {exc.code}: {exc.read()[:300].decode('utf-8', 'ignore')}")


def main():
    password = os.environ.get("BOOTSTRAP_PASSWORD", "admin123")
    token = call("/api/auth/login", "POST", {"username": "admin", "password": password})["access_token"]

    supplier = call("/api/suppliers", "POST",
                    {"code": "FIX-SUP-1", "name": "回归夹具供应商"}, token)
    call("/api/purchase-orders", "POST", {
        "supplier_id": supplier["id"],
        "items": [{"oe_no": "FIX-OE-1", "name_snapshot": "夹具件", "qty": 10, "price": 5}],
    }, token)

    items = [{
        "product_id": 1,
        "oe_no": "25100-03011",
        "name_snapshot": "Water pump",
        "unit": "pcs",
        "qty": 2,
        "unit_price": 100,
        "cost_snapshot": 60,
    }]
    for _ in range(12):
        call("/api/orders", "POST", {
            "customer_id": 1,
            "currency": "USD",
            "buyer_name": "Fixture Buyer",
            "items": items,
        }, token)

    call("/api/customers/1/portal", "POST",
         {"username": "portaltest", "password": "pw123"}, token)
    print("fixtures ok: 1 supplier, 1 PO, 12 orders, portal portaltest")


if __name__ == "__main__":
    main()
