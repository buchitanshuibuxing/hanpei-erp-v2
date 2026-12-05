"""P2 业务护栏边界回归：幂等 / 编号 CAS / 库存乐观锁 / 权限矩阵 / 门户确认 / 审计。

由 scripts/run_all.py 自动起停服务并注入 ERP_BASE_URL；需要 fixtures.py 已造好
客户 1 的门户账号 portaltest/pw123。测试脚本与后端共用同一个 DATABASE_URL，
因此可以直接用 ORM 校验表内状态（version / 审计字段）。
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE = os.environ.get("ERP_BASE_URL", "http://127.0.0.1:8018")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "backend"))


def call(path, method="GET", body=None, token=None, headers=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()[:300].decode("utf-8", "ignore")


def session():
    from app.database import SessionLocal
    return SessionLocal()


def main():
    tag = int(time.time())
    password = os.environ.get("BOOTSTRAP_PASSWORD", "admin123")
    st, login = call("/api/auth/login", "POST", {"username": "admin", "password": password})
    assert st == 200, login
    tok = login["access_token"]

    # 用专用产品做库存验证，绝不污染其他测试共用的 HP-0001 期初库存/加权成本
    st, p2prod = call("/api/products", "POST", {
        "code": f"P2G{tag}", "name_cn": "P2护栏专用产品", "standard_price": 5,
    }, tok)
    assert st == 200, p2prod
    p2_pid = p2prod["id"]

    # 1) 幂等键：同一个 key 的重复 POST 只产生一条记录
    key = f"p2-idem-{tag}"
    body = {"code": key, "name": "P2幂等供应商"}
    st1, r1 = call("/api/suppliers", "POST", body, tok, {"Idempotency-Key": key})
    st2, r2 = call("/api/suppliers", "POST", body, tok, {"Idempotency-Key": key})
    assert st1 == 200 and st2 == 200, (st1, r1, st2, r2)
    assert r1 == r2, f"重复请求应返回首次响应：{r1} vs {r2}"
    st, sups = call("/api/suppliers", token=tok)
    hits = [x for x in sups if x["code"] == key]
    assert len(hits) == 1, f"幂等失效，重复创建了 {len(hits)} 条"
    supplier_id = hits[0]["id"]
    print("1 幂等键: 重复 POST 只建一条，响应一致")

    # 2) 编号 CAS：单号唯一递增，sequences.version 同步递增
    items = [{
        "product_id": 1, "oe_no": "25100-03011", "name_snapshot": "Water pump",
        "unit": "pcs", "qty": 1, "unit_price": 100, "cost_snapshot": 60,
    }]
    nos, last_order_id = [], None
    for _ in range(3):
        st, o = call("/api/orders", "POST", {
            "customer_id": 1, "currency": "USD",
            "buyer_name": "P2编号", "items": items,
        }, tok)
        assert st == 200, o
        nos.append(o["order_no"])
        last_order_id = o["id"]
    assert len(set(nos)) == 3, f"编号重复：{nos}"
    suffixes = [int(n[-4:]) for n in nos]
    assert suffixes == sorted(suffixes), f"编号未递增：{nos}"
    with session() as db:
        from app.models.guards import Sequence
        seq = db.query(Sequence).filter_by(doc_type="ORDER").first()
        assert seq and (seq.version or 0) >= 3, "sequences.version 应随取号递增"
        assert (seq.next_no or 0) > max(suffixes), "序列游标应领先已发号"
    print(f"2 编号 CAS: {nos} 唯一递增，version 递增")

    # 3) 库存乐观锁：两次入库后 stock_balances.version 继续递增
    st, po = call("/api/purchase-orders", "POST", {
        "supplier_id": supplier_id,
        "items": [{"product_id": p2_pid, "oe_no": "P2-OE", "name_snapshot": "P2件",
                   "qty": 10, "price": 5}],
    }, tok)
    assert st == 200, po
    po_items = po.get("items") or []
    assert po_items, "采购单明细为空"
    item_id = po_items[0]["id"]
    for qty in (6, 4):
        st, rr = call(f"/api/purchase-orders/{po['id']}/receive", "POST",
                      {"items": [{"item_id": item_id, "qty": qty}]}, tok)
        assert st == 200, rr
    with session() as db:
        from app.models.purchase import StockBalance
        bals = db.query(StockBalance).filter_by(product_id=p2_pid).all()
        assert bals, "入库未生成库存余额"
        versions = [b.version or 0 for b in bals]
        assert max(versions) >= 2, f"version 未随两次入库递增：{versions}"
    print(f"3 库存乐观锁: 两次入库 version={versions}")

    # 4) 权限矩阵：管理员可读矩阵，业务员被 require() 拒绝
    st, matrix = call("/api/system/permissions", token=tok)
    assert st == 200 and "by_role" in matrix and "modules" in matrix, (st, matrix)
    assert "业务员" in matrix["by_role"]
    sales_name = f"p2sales{tag}"
    st, u = call("/api/system/users", "POST", {
        "username": sales_name, "password": "pw123",
        "name": "P2业务员", "role": "业务员",
    }, tok)
    assert st == 200, u
    st, sl = call("/api/auth/login", "POST", {"username": sales_name, "password": "pw123"})
    assert st == 200, sl
    st, denied = call("/api/system/permissions", token=sl["access_token"])
    assert st == 403, f"业务员不应读取系统权限矩阵：{st} {denied}"
    print("4 权限矩阵: 管理员可读，业务员 403")

    # 5) 门户令牌隔离：scope=portal 不能访问内部接口
    st, pl = call("/api/portal/login", "POST", {"username": "portaltest", "password": "pw123"})
    assert st == 200, pl
    ptok = pl["token"]
    st, denied = call("/api/portal-confirmations", token=ptok)
    assert st in (401, 403), f"门户令牌越权访问内部接口：{st} {denied}"
    print(f"5 门户令牌隔离: 内部接口返回 {st}")

    # 6) 门户确认独立落库 + 重复计数 + 结构化审计
    st, c1 = call(f"/api/portal/orders/{last_order_id}/confirm", "POST", {}, ptok)
    assert st == 200 and c1.get("confirm_count") == 1, c1
    st, c2 = call(f"/api/portal/orders/{last_order_id}/confirm", "POST", {}, ptok)
    assert st == 200 and c2.get("confirm_count") == 2 and c2.get("already"), c2
    st, rows = call("/api/portal-confirmations", token=tok)
    assert st == 200, rows
    hit = [x for x in rows if x["order_id"] == last_order_id]
    assert len(hit) == 1 and hit[0]["confirm_count"] == 2, hit
    st, od = call(f"/api/orders/{last_order_id}", token=tok)
    assert st == 200 and od["status"] == "PENDING_DEPOSIT", "确认不得改写订单状态"
    with session() as db:
        from app.models.system import AuditLog
        logs = db.query(AuditLog).filter_by(module="portal", actor_type="PORTAL").all()
        assert len(logs) >= 2 and any(x.ip for x in logs), "审计缺 module/actor_type/ip"
    print("6 门户确认: 独立落库、重复计数、订单状态不变、审计结构化")

    print("ALL OK - P2 guards verified")


if __name__ == "__main__":
    main()
