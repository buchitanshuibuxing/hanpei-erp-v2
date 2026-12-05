import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
"""装箱单持久化/覆盖测试：生成后 GET 一致；导入国内 PL 后 GET 显示导入版本。用法：python test_pl_flow.py"""
import json
import os
import urllib.request

BASE = os.environ.get("ERP_BASE_URL", "http://127.0.0.1:8008")
OUT_DIR = os.path.join(ROOT, 'output')
XLSX = os.path.join(OUT_DIR, "domestic_pl_test.xlsx")


def call(path, method="GET", body=None, token=None, raw=False):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as resp:
        payload = resp.read()
        return payload if raw else json.loads(payload)


def upload(path, file_path, token):
    boundary = "----plBoundary9a2c"
    with open(file_path, "rb") as f:
        fb = f.read()
    parts = [
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"pl.xlsx\"\r\nContent-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet\r\n\r\n".encode(),
        fb,
        f"\r\n--{boundary}--\r\n".encode(),
    ]
    req = urllib.request.Request(BASE + path, data=b"".join(parts), method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as resp:
        return resp.read()


def main():
    token = call("/api/auth/login", "POST", {"username": "admin", "password": "admin123"})["access_token"]

    # 建报价 → 订单 → 批次（最小闭环）
    q = call(
        "/api/quotations",
        "POST",
        {
            "customer_id": 1,
            "currency": "SAR",
            "items": [
                {"product_id": 1, "oe_no": "25100-03011", "name_snapshot": "Water pump", "unit": "pcs", "qty": 30, "unit_price": 30.25},
                {"product_id": 2, "oe_no": "22441-03050", "name_snapshot": "Valve cover gasket", "unit": "pcs", "qty": 40, "unit_price": 6.60},
            ],
        },
        token,
    )
    o = call(f"/api/orders/from-quote/{q['id']}", "POST", token=token)
    items = [{"order_item_id": it["id"], "qty": it["qty"], "ctn_no": "1"} for it in o["items"]]
    o = call(f"/api/orders/{o['id']}/shipments", "POST", {"items": items, "total_ctn": 1, "total_weight": 400}, token)
    s = o["shipments"][0]

    # 1. POST 重新生成 → GET 返回同一版本（持久化）
    pl_post = call(f"/api/shipments/{s['id']}/pl-pdf", "POST", {"ctn": 1, "weight": 400}, token, raw=True)
    pl_get1 = call(f"/api/shipments/{s['id']}/pl-pdf", token=token, raw=True)
    pl_get2 = call(f"/api/shipments/{s['id']}/pl-pdf", token=token, raw=True)
    assert pl_get1 == pl_post and pl_get1 == pl_get2, "GET 应返回已生成版本且稳定"
    print(f"persist: ok ({len(pl_get1)} bytes, GET == POST)")

    # 2. 导入国内 PL → 覆盖：GET 显示导入版本
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.append(["NO.", "名称", "OE", "数量"])
    ws.append([1, "水泵", "25100-03011", 30])
    ws.append([2, "气门室盖垫", "22441-03050", 40])
    wb.save(XLSX)
    pl_import = upload("/api/shipments/{0}/pl-import".format(s["id"]), XLSX, token)
    pl_get3 = call(f"/api/shipments/{s['id']}/pl-pdf", token=token, raw=True)
    assert pl_get3 == pl_import, "导入后 GET 应返回导入版本（覆盖）"
    assert pl_get3 != pl_get1, "导入版本应与之前不同"
    print(f"import overwrite: ok ({len(pl_get3)} bytes, GET == imported)")

    # 3. 国内箱单箱规回写批次
    o = call(f"/api/orders/{o['id']}", token=token)
    bb = o["shipments"][0]
    print(f"batch fields: total_ctn={bb['total_ctn']} weight={bb['total_weight']} cbm={bb['total_cbm']}")

    print("ALL OK - PL persistence & overwrite passed")


if __name__ == "__main__":
    main()
