import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
"""导出与期初导入/退税测试。用法：python test_export_import.py"""
import json
import time
import urllib.request

BASE = os.environ.get("ERP_BASE_URL", "http://127.0.0.1:8008")
OUT = os.path.join(ROOT, 'output')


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
    boundary = "----impBoundary7c1"
    with open(file_path, "rb") as f:
        fb = f.read()
    parts = [
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"import.xlsx\"\r\nContent-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet\r\n\r\n".encode(),
        fb,
        f"\r\n--{boundary}--\r\n".encode(),
    ]
    req = urllib.request.Request(BASE + path, data=b"".join(parts), method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


def main():
    token = call("/api/auth/login", "POST", {"username": "admin", "password": "admin123"})["access_token"]
    tag = int(time.time()) % 100000

    # 1. 导出七类 Excel（PK 头 = xlsx）
    for kind in ["orders", "stock", "profits", "commissions", "customers", "rebates", "bills"]:
        data = call(f"/api/export/{kind}", token=token, raw=True)
        assert data[:2] == b"PK", f"{kind} 应为 xlsx 文件"
        print(f"export {kind}: {len(data)} bytes")

    # 2. 客户期初导入
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.append(["名称", "国家", "城市", "电话", "业务员", "信用额度"])
    ws.append([f"期初客户A{tag}", "Saudi Arabia", "Jeddah", "+96650000001", "李明", 5000])
    ws.append([f"期初客户B{tag}", "UAE", "Dubai", "+97150000002", "王芳", 0])
    ws.append(["", "", "", "", "", ""])
    p1 = rf"{OUT}\cust_import_test.xlsx"
    wb.save(p1)
    r = upload("/api/customers/import", p1, token)
    print(f"customer import: created={r['created']} skipped={r['skipped']}")
    assert r["created"] == 2 and r["skipped"] == 1

    # 3. 未结订单期初导入
    wb2 = Workbook()
    ws2 = wb2.active
    ws2.append(["订单号", "客户", "金额", "币种", "已收", "状态", "业务员"])
    ws2.append([f"HP-OPEN-{tag}", f"期初客户A{tag}", 9000, "USD", 3000, "备货中", "李明"])
    ws2.append([f"HP-OPEN-{tag}-2", f"期初客户B{tag}", 5000, "SAR", 0, "待收定金", "王芳"])
    p2 = rf"{OUT}\order_import_test.xlsx"
    wb2.save(p2)
    r = upload("/api/orders/import-opening", p2, token)
    print(f"order opening import: created={r['created']} skipped={r['skipped']}")
    assert r["created"] == 2
    orders = call("/api/orders?keyword=HP-OPEN", token=token)
    assert len(orders) >= 2
    o = next(x for x in orders if x["order_no"] == f"HP-OPEN-{tag}")
    assert o["status"] == "PREPARING" and o["received_amount"] == 3000 and o["owner_name"] == "李明"
    print(f"opening order: status={o['status_text']} received={o['received_amount']} owner={o['owner_name']}")

    # 4. 退税登记与状态推进
    rb = call("/api/finance/rebates", "POST", {"order_no": f"HP-OPEN-{tag}", "customs_doc_no": f"CK{tag}", "rebate_amount": 1200}, token)
    r = call(f"/api/finance/rebates/{rb['id']}/status", "POST", {"status": "RECEIVED", "received_at": "2026-11-18"}, token)
    assert r["status"] == "RECEIVED"
    rebates = call("/api/finance/rebates", token=token)
    assert any(x["id"] == rb["id"] and x["status_text"] == "已到账" for x in rebates)
    print("rebate flow: ok")

    print("ALL OK - export & import flow passed")


if __name__ == "__main__":
    main()
