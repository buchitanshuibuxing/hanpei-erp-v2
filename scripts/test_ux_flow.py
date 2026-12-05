import os
import sys
"""便利性三件套测试：全局搜索 / 客户360时间线 / 数据备份。用法：python test_ux_flow.py"""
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

    # 1. 全局搜索（多类型分组，OE 归一化）
    r = call("/api/search/global?q=25100", token=token)
    assert "products" in r and r["products"], "OE 号应搜到产品"
    r2 = call("/api/search/global?q=SO", token=token)
    assert r2["orders"], "订单号应搜到订单"
    r3 = call("/api/search/global?q=", token=token)
    assert r3["orders"] == [] and r3["customers"] == []
    print(f"global search: products={len(r['products'])} orders={len(r2['orders'])} empty-ok")

    # 2. 客户 360 时间线（事件聚合）
    custs = call("/api/customers?keyword=", token=token)
    cid = custs[0]["id"]
    tl = call(f"/api/crm/customers/{cid}/timeline", token=token)
    types = {e["type"] for e in tl["events"]}
    print(f"timeline: {len(tl['events'])} events types={sorted(types)}")
    assert isinstance(tl["events"], list)

    # 3. 备份：创建/列表/下载
    b = call("/api/system/backup", "POST", token=token)
    assert b["file"].endswith(".db") and b["size"] > 1000
    lst = call("/api/system/backups", token=token)
    assert any(x["file"] == b["file"] for x in lst)
    raw = call(f"/api/system/backups/{b['file']}/download", token=token, raw=True)
    assert raw[:16].startswith(b"SQLite format 3"), "下载应是有效 SQLite 文件"
    print(f"backup: {b['file']} ({b['size']} bytes) download-ok")

    print("ALL OK - ux convenience flow passed")


if __name__ == "__main__":
    main()
