import os
import sys
"""进销存补全验证：库存盘点单 + 采购退货单。用法：python test_stocktake_return.py"""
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


token = call("/api/auth/login", "POST", {"username": "admin", "password": "admin123"})["access_token"]

# ---------- 1. 库存盘点全流程 ----------
prods = call("/api/products?page=1&size=5", token=token)["items"]
pid = prods[0]["id"]
call("/api/stock/moves", "POST", {"product_id": pid, "qty": 50, "note": "盘点测试备货"}, token)

st = call("/api/stocktakes", "POST", {"note": "季度盘点测试"}, token)
assert st["items"], "盘点快照应有明细"
book0 = st["items"][0]["book_qty"]
print(f"stocktake {st['take_no']}: {len(st['items'])} 项账面快照")

# 录实盘：第一项 +7，第二项 -2（若有）
rows = [{"item_id": st["items"][0]["id"], "real_qty": book0 + 7}]
if len(st["items"]) > 1:
    rows.append({"item_id": st["items"][1]["id"], "real_qty": st["items"][1]["book_qty"] - 2})
st2 = call(f"/api/stocktakes/{st['id']}/count", "PUT", {"items": rows}, token)
assert st2["items"][0]["real_qty"] == book0 + 7
st3 = call(f"/api/stocktakes/{st['id']}/confirm", "POST", {}, token)
assert st3["status"] == "CONFIRMED"
assert abs(st3["items"][0]["diff_qty"] - 7) < 1e-6
moves = call("/api/stock/moves", token=token)
adj = [m for m in moves if m["move_type"] == "ADJUST" and m["ref_no"] == st["take_no"]]
assert len(adj) >= 2, f"应生成 {len(rows)} 条调账流水，实际 {len(adj)}"
xls = call(f"/api/stocktakes/{st['id']}/export", token=token, raw=True)
assert xls[:2] == b"PK", "盘点表应为 xlsx"
print(f"盘点确认：差异 2 项 · 调账流水 {len(adj)} 条 · 盘点表导出 ok")

# ---------- 2. 采购退货全流程 ----------
pos = call("/api/purchase-orders", token=token)
assert pos, "需要已有采购单"
po = pos[0]
ret = call("/api/purchase-returns", "POST", {"purchase_order_id": po["id"]}, token)
assert ret["items"], "关联采购单应自动带明细"
total_before = sum(i["qty"] for i in ret["items"])
print(f"return {ret['return_no']}: 自动带出 {len(ret['items'])} 行 · 合计 {ret['amount']:,.2f}")

ret2 = call(f"/api/purchase-returns/{ret['id']}/confirm", "POST", {}, token)
assert ret2["status"] == "CONFIRMED"
assert ret2.get("refund_bill_no"), "应生成退款付款单"
moves = call("/api/stock/moves", token=token)
out_ret = [m for m in moves if m["move_type"] == "OUT_RETURN" and m["ref_no"] == ret["return_no"]]
assert len(out_ret) == len(ret["items"]), "每行应生成退货出库流水"
bills = call("/api/finance/bills", token=token)
refund = [b for b in bills if b.get("ref_no") == ret["return_no"]]
assert refund and refund[0]["bill_type"] == "REFUND", "退款付款单应存在（REFUND）"
print(f"退货确认：出库流水 {len(out_ret)} 条 · 退款单 {ret2['refund_bill_no']} ({refund[0]['amount']:,.2f})")

print("ALL OK - stocktake & purchase return verified")
