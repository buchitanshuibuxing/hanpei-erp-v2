import os
import sys
"""素材本地功能测试：水印模板 CRUD / 发帖记录 / 图片批量上传 OE 匹配。用法：python test_asset_flow.py"""
import io
import json
import time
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


def upload_images(files, token):
    boundary = "----hanpeiAssetBoundary2f8a"
    parts = []
    for name, content in files:
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"files\"; filename=\"{name}\"\r\nContent-Type: image/jpeg\r\n\r\n".encode())
        parts.append(content)
        parts.append(b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    req = urllib.request.Request(BASE + "/api/assets/images/upload", data=b"".join(parts), method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


def main():
    token = call("/api/auth/login", "POST", {"username": "admin", "password": "admin123"})["access_token"]
    tag = int(time.time()) % 100000

    # 1. 水印模板 CRUD（非破坏性，只存模板）
    t = call("/api/assets/watermark-templates", "POST", {"name": f"FB模板{tag}", "content_text": "Hanpei Auto Parts · WhatsApp +86", "position": "TILED", "opacity": 88}, token)
    call(f"/api/assets/watermark-templates/{t['id']}", "PUT", {"opacity": 90}, token)
    tpls = call("/api/assets/watermark-templates", token=token)
    tt = next(x for x in tpls if x["id"] == t["id"])
    assert tt["opacity"] == 90
    call(f"/api/assets/watermark-templates/{t['id']}", "DELETE", token=token)
    print(f"watermark template CRUD: ok ({len(tpls)} templates)")

    # 2. 发帖记录
    p = call("/api/assets/posts", "POST", {"channel": "FACEBOOK", "post_url": "https://facebook.com/posts/demo", "content": "25100-03011 Water pump · SAR 30.25", "image_refs": "25100-03011"}, token)
    posts = call("/api/assets/posts", token=token)
    assert any(x["id"] == p["id"] for x in posts)
    print(f"social post: ok ({len(posts)} posts)")

    # 3. 图片批量上传：文件名含 OE 自动匹配
    files = [
        (f"25100-03011_main_{tag}.jpg", b"\xff\xd8\xff\xe0fakejpeg"),
        (f"22441-03050_detail_{tag}.jpg", b"\xff\xd8\xff\xe0fakejpeg"),
        (f"unknown_image_{tag}.jpg", b"\xff\xd8\xff\xe0fakejpeg"),
    ]
    r = upload_images(files, token)
    print(f"image upload: matched={len(r['matched'])} unmatched={len(r['unmatched'])}")
    assert len(r["matched"]) == 2 and len(r["unmatched"]) == 1
    assert any(m["product"] == "HP-0001" for m in r["matched"])

    imgs = call("/api/assets/images/1", token=token)
    assert len(imgs) >= 1
    print(f"product images: {len(imgs)} for product 1")

    print("ALL OK - asset local features passed")


if __name__ == "__main__":
    main()
