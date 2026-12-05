import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
"""获客工具测试：海关数据导入/转线索、地图采集、归因统计。用法：python test_growth_flow.py"""
import json
import time
import urllib.request

BASE = os.environ.get("ERP_BASE_URL", "http://127.0.0.1:8008")
OUT = os.path.join(ROOT, 'output')


def call(path, method="GET", body=None, token=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


def upload(path, file_path, token):
    boundary = "----growthB"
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

    # 1. 海关数据导入
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.append(["日期", "采购商", "国家", "供应商", "品名", "HS编码", "金额"])
    ws.append(["2026-09-12", f"Al-Noor Trading {tag}", "Saudi Arabia", "Ningbo Parts Co", "Water pump", "841391", 88000])
    ws.append(["2026-10-03", f"Gulf Auto {tag}", "UAE", "Wenzhou Export", "Brake pads", "870830", 45000])
    p = rf"{OUT}\customs_test.xlsx"
    wb.save(p)
    r = upload("/api/growth/customs/import", p, token)
    print(f"customs import: {r['created']}")
    assert r["created"] == 2
    rows = call("/api/growth/customs?keyword=" + str(tag), token=token)
    assert len(rows) == 2

    # 2. 海关记录转线索
    rr = call(f"/api/growth/customs/{rows[0]['id']}/to-lead", "POST", token=token)
    assert rr["lead_id"] > 0
    rows2 = call("/api/growth/customs?keyword=" + str(tag), token=token)
    assert any(x["lead_id"] for x in rows2)
    print("customs -> lead: ok")

    # 3. 地图采集（URL 自动识别商户名）
    r = call("/api/growth/map-to-lead", "POST", {"url": "https://maps.google.com/place/Al+Fahad+Auto+Parts/Jeddah", "country": "Saudi Arabia"}, token)
    print(f"map to lead: {r['name']}")
    assert "Al Fahad Auto Parts" in r["name"]

    # 4. 归因统计
    s = call("/api/growth/summary", token=token)
    print(f"summary: leads={s['leads_total']} customs={s['customs_converted']}/{s['customs_total']} channels={list(s['by_channel'])}")
    assert s["leads_total"] >= 2 and s["customs_converted"] >= 1

    print("ALL OK - growth flow passed")


if __name__ == "__main__":
    main()
