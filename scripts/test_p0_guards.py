"""P0 护栏边界回归：集中式鉴权 / 门户 scope 隔离 / 登录锁定 / 报表一致性。

由 scripts/run_all.py 自动起停服务；依赖 fixtures.py 已造好的 portaltest/pw123。
"""
import json
import os
import time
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
            raw = resp.read()
            try:
                return resp.status, json.loads(raw)
            except Exception:
                return resp.status, raw
    except urllib.error.HTTPError as exc:
        raw = exc.read()[:300]
        try:
            return exc.code, json.loads(raw)
        except Exception:
            return exc.code, raw.decode("utf-8", "ignore")


def main():
    tag = int(time.time())
    admin_pass = os.environ.get("BOOTSTRAP_PASSWORD", "admin123")
    st, login = call("/api/auth/login", "POST", {"username": "admin", "password": admin_pass})
    assert st == 200, login
    tok = login["access_token"]

    # 1) 集中式鉴权：越权写接口 403，脱敏只读报表仍可按原业务口径访问
    sales = f"p0sales{tag}"
    st, _ = call("/api/system/users", "POST", {
        "username": sales, "password": "pw123", "name": "P0业务员", "role": "业务员",
    }, tok)
    assert st == 200
    st, sl = call("/api/auth/login", "POST", {"username": sales, "password": "pw123"})
    assert st == 200
    stok = sl["access_token"]
    for path, method in (
        ("/api/system/users", "POST"),
        ("/api/finance/bills", "POST"),
        ("/api/finance/reconcile?type=customer", "GET"),
        ("/api/products", "POST"),
    ):
        st, body = call(path, method, {} if method == "POST" else None, stok)
        assert st == 403, f"业务员越权未被拦截：{method} {path} -> {st} {body}"
    st, prof = call("/api/finance/profits", token=stok)
    assert st == 200 and all(x["cost"] is None for x in prof), "利润报表应仍可读且成本脱敏"
    st, bals = call("/api/stock/balances", token=stok)
    assert st == 200 and all(x["avg_cost"] is None for x in bals), "库存余额应仍可读且成本脱敏"
    print("1 集中式鉴权: 越权 403，脱敏报表不受影响")

    # 2) 门户 scope 隔离（双向）
    st, pl = call("/api/portal/login", "POST", {"username": "portaltest", "password": "pw123"})
    assert st == 200, pl
    ptok = pl["token"]
    st, _ = call("/api/products", token=ptok)
    assert st == 403, f"门户令牌不应访问内部接口：{st}"
    st, orders = call("/api/portal/orders", token=ptok)
    assert st == 200 and isinstance(orders, list)
    st, _ = call("/api/portal/orders", token=tok)
    assert st == 403, "内部令牌不应访问门户业务接口"
    print("2 门户 scope 隔离: 双向拒绝")

    # 3) 登录失败锁定（只统计失败，不误伤正常登录）
    locked = f"p0lock{tag}"
    st, _ = call("/api/system/users", "POST", {
        "username": locked, "password": "pw123", "name": "锁定测试", "role": "业务员",
    }, tok)
    assert st == 200
    for _ in range(5):
        st, _ = call("/api/auth/login", "POST", {"username": locked, "password": "wrong"})
        assert st == 400, f"失败登录应返回 400，实际 {st}"
    st, body = call("/api/auth/login", "POST", {"username": locked, "password": "pw123"})
    assert st == 423, f"第 6 次应被锁定 423，实际 {st} {body}"
    st, _ = call("/api/auth/login", "POST", {"username": "admin", "password": admin_pass})
    assert st == 200, "锁定单个账号不应影响其他账号登录"
    print("3 登录失败锁定: 5 次失败 -> 423，其他账号正常")

    # 4) 报表返回结构不变 + 可选时间范围生效
    expected = {
        "/api/reports/sales": ("total_orders", "total_amount", "total_received", "outstanding", "monthly", "top_customers"),
        "/api/reports/products": ("top_products",),
        "/api/reports/channels": ("channels", "owners"),
        "/api/reports/health": ("lost_customers", "top_margin", "low_margin", "replenish"),
        "/api/reports/aging": ("rows", "buckets", "total_unpaid"),
        "/api/reports/profits": ("rows", "total_revenue", "total_cost", "total_profit"),
    }
    for path, keys in expected.items():
        st, body = call(path, token=tok)
        assert st == 200, f"{path} -> {st}"
        assert isinstance(body, dict) and all(k in body for k in keys), f"{path} 返回结构变化：{list(body)}"
    st, future = call("/api/reports/sales?from_date=2099-01-01", token=tok)
    assert st == 200 and future["total_orders"] == 0, "时间范围参数应生效"
    print("4 报表: 6 个接口结构不变，from_date 生效")

    print("ALL OK - P0 guards verified")


if __name__ == "__main__":
    main()
