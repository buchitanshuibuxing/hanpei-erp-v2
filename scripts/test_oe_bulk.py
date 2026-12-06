"""OE 批量匹配基准回归：5000 行不超时、结构完整、精确命中不被改写破坏。

规划验收口径「万行询价单导入 < 30 秒」；这里用 5000 行做 CI 可承受的常态化闸门。
"""
import json
import os
import time
import urllib.error
import urllib.request

BASE = os.environ.get("ERP_BASE_URL", "http://127.0.0.1:8018")
PASSWORD = os.environ.get("BOOTSTRAP_PASSWORD", "admin123")


def call(path, method="GET", body=None, token=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.status, json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()[:400].decode("utf-8", "ignore")


def main():
    status, login = call("/api/auth/login", "POST", {"username": "admin", "password": PASSWORD})
    assert status == 200, f"登录失败 {status}: {login}"
    token = login["access_token"]

    # 精确命中回归（库里有示例产品时验证；无产品则跳过，保持测试自包含）
    st, prods = call("/api/products?size=100", token=token)
    if isinstance(prods, dict):
        prods = prods.get("items") or prods.get("rows") or []
    oe = None
    for p in prods or []:
        for o in p.get("oe_numbers") or []:
            oe = o.get("oe_no")
            if oe:
                break
        if oe:
            break
    if oe:
        st, one = call("/api/quotations/match", "POST", {"lines": [{"oe": oe, "qty": 2}]}, token)
        assert st == 200 and one["rows"][0]["match_status"] == "MATCHED", (st, one)

    # 5000 行批量：全未命中路径（旧实现会逐行 LIKE 全表扫描）
    lines = [{"oe": f"BULK-{i:06d}", "qty": 1} for i in range(5000)]
    t0 = time.perf_counter()
    st, result = call("/api/quotations/match", "POST", {"lines": lines}, token)
    elapsed = time.perf_counter() - t0
    assert st == 200, f"批量匹配失败 {st}: {str(result)[:200]}"
    assert result["total"] == 5000, result.get("total")
    assert len(result["rows"]) == 5000, len(result["rows"])
    row = result["rows"][0]
    for key in ("line_no", "oe_raw", "qty", "match_status", "product_id", "oe_no",
                "name_cn", "name_en", "package_type", "unit", "standard_price",
                "currency", "amount"):
        assert key in row, f"返回结构缺字段 {key}"
    assert elapsed < 5.0, f"5000 行耗时 {elapsed:.2f}s，超过回归闸门 5s"
    print(f"PASS OE 批量匹配：5000 行 {elapsed:.2f}s，结构完整"
          + (f"，精确命中 {oe} 正常" if oe else ""))


if __name__ == "__main__":
    main()
