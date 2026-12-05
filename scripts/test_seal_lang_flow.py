import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
"""电子签章与阿语报价单测试。用法：python test_seal_lang_flow.py"""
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


def upload(path, file_path, token, field="file"):
    boundary = "----sealB"
    with open(file_path, "rb") as f:
        fb = f.read()
    parts = [
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"{field}\"; filename=\"seal.png\"\r\nContent-Type: image/png\r\n\r\n".encode(),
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

    # 1. 生成并上传签章图
    from PIL import Image, ImageDraw

    img = Image.new("RGBA", (300, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([10, 10, 290, 290], outline=(220, 30, 30, 255), width=12)
    d.ellipse([50, 50, 250, 250], outline=(220, 30, 30, 255), width=4)
    p = rf"{OUT}\seal_test.png"
    img.save(p)
    upload("/api/system/seal", p, token)
    seal = call("/api/system/seal-file", token=token, raw=True)
    assert seal[:4] == b"\x89PNG"
    print(f"seal uploaded & served: {len(seal)} bytes")

    # 2. 建报价 → 英文 PDF 带签章（PDF 含 Image XObject）
    tag = int(time.time()) % 100000
    q = call(
        "/api/quotations",
        "POST",
        {"customer_id": 1, "currency": "SAR",
         "items": [{"product_id": 1, "oe_no": "25100-03011", "name_snapshot": "Water pump", "unit": "pcs", "qty": 10, "unit_price": 30.25}]},
        token,
    )
    pdf = call(f"/api/quotations/{q['id']}/pdf", token=token, raw=True)
    assert pdf[:5] == b"%PDF-" and b"/Subtype /Image" in pdf, "英文报价单应嵌入签章图"
    print(f"en pdf with seal: {len(pdf)} bytes, has image XObject")

    # 3. 阿拉伯语报价单
    ar = call(f"/api/quotations/{q['id']}/pdf?lang=ar", token=token, raw=True)
    assert ar[:5] == b"%PDF-" and len(ar) > 2500
    print(f"ar pdf: {len(ar)} bytes")

    # 4. 关闭签章后不再嵌图
    call("/api/system/settings", "POST", {"seal_enabled": "0"}, token)
    pdf2 = call(f"/api/quotations/{q['id']}/pdf", token=token, raw=True)
    assert b"/Subtype /Image" not in pdf2
    call("/api/system/settings", "POST", {"seal_enabled": "1"}, token)
    print("seal toggle: ok")

    print("ALL OK - seal & arabic flow passed")


if __name__ == "__main__":
    main()
