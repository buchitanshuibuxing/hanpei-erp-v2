import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
"""询价单识别与阿里询盘导入测试。用法：python test_recognize_flow.py"""
import json
import time
import urllib.error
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


def upload(path, file_path, token, filename):
    boundary = "----recogB"
    with open(file_path, "rb") as f:
        fb = f.read()
    parts = [
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{filename}\"\r\nContent-Type: application/octet-stream\r\n\r\n".encode(),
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

    # 1. 生成文本型询价单 PDF → 识别
    from reportlab.pdfgen import canvas

    p = rf"{OUT}\inquiry_test.pdf"
    c = canvas.Canvas(p)
    c.setFont("Helvetica", 11)
    lines = [
        "Customer Inquiry Sheet",
        "Water pump 25100-03011 x 30",
        "Valve cover gasket 22441-03050 40 pcs",
        "25212-03980 x 15",
        "Best regards",
    ]
    for i, line in enumerate(lines):
        c.drawString(60, 750 - i * 22, line)
    c.save()
    r = upload("/api/inquiry/recognize", p, token, "inquiry.pdf")
    rows = r["rows"]
    print(f"recognize: {len(rows)} rows -> {[(x['oe_no'], x['qty']) for x in rows]}")
    assert len(rows) == 3
    m = {x["oe_no"]: x["qty"] for x in rows}
    assert m["25100-03011"] == 30 and m["22441-03050"] == 40 and m["25212-03980"] == 15

    # 2. 图片无 OCR 配置 → 友好报错
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (400, 200), (255, 255, 255))
    ImageDraw.Draw(img).text((20, 80), "25100-03011 x 10", fill=(0, 0, 0))
    pi = rf"{OUT}\inquiry_test_img.png"
    img.save(pi)
    try:
        upload("/api/inquiry/recognize", pi, token, "inquiry.png")
        raise AssertionError("无 OCR 配置应报错")
    except urllib.error.HTTPError as e:
        assert e.code == 400 and "OCR" in json.loads(e.read())["detail"]
    print("image without OCR -> friendly error ok")

    # 3. 阿里询盘导入
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.append(["买家", "国家", "邮箱", "产品", "OE", "数量", "内容", "时间"])
    ws.append([f"Gulf Parts {tag}", "Kuwait", "buyer@example.com", "Water pump", "25100-03011", 20, "Please quote CIF Kuwait", "2026-11-01"])
    pa = rf"{OUT}\ali_test.xlsx"
    wb.save(pa)
    r = upload("/api/growth/ali-import", pa, token, "ali.xlsx")
    print(f"ali import: {r['created']}")
    assert r["created"] == 1
    leads = call("/api/crm/leads", token=token)
    hit = next((l for l in leads if l.get("contact_name", "").startswith(f"Gulf Parts {tag}")), None)
    assert hit and hit["channel"] == "ALIBABA" and "25100-03011" in hit["interest_products"]
    print("ali lead: channel=ALIBABA with OE interest ok")

    print("ALL OK - recognize & ali flow passed")


if __name__ == "__main__":
    main()
