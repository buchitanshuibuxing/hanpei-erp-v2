import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
"""P2 验证：品牌设置 / 角色权限开关 / 经营健康 / 个人目标 / 分页数据源。用法：python test_p2_fixes.py"""
import json
import os
import time
import urllib.request

BASE = os.environ.get("ERP_BASE_URL", "http://127.0.0.1:8008")
OUT = os.path.join(ROOT, 'output')


def call(path, method="GET", body=None, token=None, raw=False, headers=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    with urllib.request.urlopen(req) as resp:
        payload = resp.read()
        return payload if raw else json.loads(payload)


def main():
    token = call("/api/auth/login", "POST", {"username": "admin", "password": "admin123"})["access_token"]
    # 复位角色权限（防上次中断残留）
    call("/api/system/settings", "POST", {"role_permissions": "{}"}, token)

    # 1. 品牌：公开读 + 设置名称 + 上传 LOGO
    b = call("/api/system/brand")
    assert b["brand_name"]
    boundary = "----brandB"
    from PIL import Image, ImageDraw

    p = rf"{OUT}\brand_logo_test.png"
    img = Image.new("RGB", (128, 128), (37, 99, 235))
    ImageDraw.Draw(img).ellipse([20, 20, 108, 108], fill=(255, 255, 255))
    img.save(p)
    with open(p, "rb") as f:
        fb = f.read()
    parts = [
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"logo.png\"\r\nContent-Type: image/png\r\n\r\n".encode(),
        fb,
        f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"brand_name\"\r\n\r\n瀚沛汽配ERP\r\n".encode(),
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"brand_sub\"\r\n\r\n测试副标题\r\n".encode(),
        f"\r\n--{boundary}--\r\n".encode(),
    ]
    req = urllib.request.Request(BASE + "/api/system/brand", data=b"".join(parts), method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as resp:
        b = json.loads(resp.read())
    assert b["brand_name"] == "瀚沛汽配ERP" and b["has_logo"]
    logo = call("/api/system/brand-logo", token=token, raw=True)
    assert logo[:4] == b"\x89PNG"
    pub = call("/api/system/brand")
    assert pub["brand_name"] == "瀚沛汽配ERP"
    print("brand: name + logo upload + public read ok")

    # 2. 角色权限开关：业务员 see_cost 开 → 可见成本
    un = f"permuser{int(time.time()) % 10000}"
    call("/api/system/users", "POST", {"username": un, "password": "pw123", "name": "权限测试", "role": "业务员"}, token)
    t2 = call("/api/auth/login", "POST", {"username": un, "password": "pw123"})["access_token"]
    prof = call("/api/finance/profits", token=t2)
    assert all(r["cost"] is None for r in prof), "默认业务员应脱敏"
    call("/api/system/settings", "POST", {"role_permissions": json.dumps({"业务员": {"see_cost": True, "see_all": False}})}, token)
    prof = call("/api/finance/profits", token=t2)
    assert any(r["cost"] is not None for r in prof), "开启 see_cost 后应可见成本"
    sc = call("/api/orders", token=t2)
    assert all(x["owner_name"] in ("权限测试", "", None) for x in sc) or len(sc) == 0, "see_all=False 应仍限定本人"
    call("/api/system/settings", "POST", {"role_permissions": json.dumps({"业务员": {"see_cost": False, "see_all": False}})}, token)
    print("role permissions switch: ok")

    # 3. 经营健康 + 目标
    h = call("/api/reports/health", token=token)
    assert "lost_customers" in h and "replenish" in h and "top_margin" in h
    call("/api/system/settings", "POST", {"user_targets": json.dumps({"李明": 50000})}, token)
    st = call("/api/system/settings", token=token)
    assert json.loads(st["user_targets"])["李明"] == 50000
    print(f"health: lost={len(h['lost_customers'])} replenish={len(h['replenish'])} targets ok")

    # 4. 系统列表数据源（分页用）：审计/通知/用户均可取
    assert isinstance(call("/api/system/audit", token=token), list)
    assert isinstance(call("/api/system/notifications", token=token), list)
    assert isinstance(call("/api/system/users", token=token), list)
    print("system lists: ok")

    # 恢复品牌默认（不干扰走查）
    print("ALL OK - P2 fixes verified")


if __name__ == "__main__":
    main()
