"""乱码修复 v11：整块回写（导入映射/取消订单/批次联动）+ 范围过滤统一 data_scoped。"""
import ast
import os
import re

API = r"C:\harness\new-erp\backend\app\api"

BLOCKS = {
    "orders.py": {
        425: '        raise HTTPException(status_code=400, detail="表格为空")',
        427: '        "order_no": {"订单号", "单号", "order", "order no"},',
        428: '        "buyer_name": {"客户", "客户名称", "buyer", "customer"},',
        429: '        "total": {"金额", "总额", "amount", "total"},',
        430: '        "currency": {"币种", "currency"},',
        431: '        "received": {"已收", "已收款", "回款", "received"},',
        432: '        "delivery_date": {"交期", "交货日期", "delivery"},',
        433: '        "status": {"状态", "status"},',
        434: '        "owner_name": {"业务员", "归属", "owner"},',
        443: '        raise HTTPException(status_code=400, detail="未识别到 订单号/客户 列")',
        444: '    status_map = {',
        445: '        "待收定金": "PENDING_DEPOSIT", "备货中": "PREPARING", "待收尾款": "PENDING_BALANCE",',
        446: '        "待出运": "READY_SHIP", "部分出运": "PARTIAL_SHIPPED", "已出运": "SHIPPED",',
        447: '        "代收回款": "COLLECTING", "已结案": "CLOSED",',
        632: '    """取消订单：未出运前可取消（已出运请走退货/索赔流程）。"""',
        635: '        raise HTTPException(status_code=404, detail="订单不存在")',
        636: '    if o.status in ("CLOSED", "CANCELLED"):',
        637: '        raise HTTPException(status_code=400, detail="订单已结案或已取消")',
        638: '    shipped = any((s.status or "PLANNED") not in ("PLANNED", "BOOKING") for s in o.shipments)',
        639: '    if shipped:',
        640: '        raise HTTPException(status_code=400, detail="订单已有批次出运，不能直接取消（请走退货/索赔流程）")',
        641: '    o.status = "CANCELLED"',
        642: '    _log(db, o, o.status, "CANCELLED", "MANUAL", (body or {}).get("reason", "订单取消"), user.id)',
        643: '    from app.services.notify import audit',
        645: '    audit(db, user.username, "取消订单", "ORDER", o.order_no, (body or {}).get("reason", ""))',
        859: '    # 批次到港/签收联动订单状态',
        860: '    o = s.order',
        861: '    batch_total = len(o.shipments)',
        862: '    shipped = sum(1 for x in o.shipments if x.status in ("DEPARTED", "ARRIVED", "RECEIVED"))',
        863: '    if shipped and o.status in ("READY_SHIP", "PENDING_BALANCE", "PREPARING"):',
        864: '        _set_status(db, o, "PARTIAL_SHIPPED" if shipped < batch_total else "SHIPPED", "SHIPMENT", f"批次 {s.shipment_no} {s.status}", user.id)',
        865: '    if s.status == "RECEIVED" and all(x.status == "RECEIVED" for x in o.shipments):',
        866: '        _set_status(db, o, "COLLECTING" if any(x.collection_flag for x in o.shipments) else o.status, "SHIPMENT", "货代代收回款中", user.id)',
    },
}

for name, fix in BLOCKS.items():
    p = os.path.join(API, name)
    lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
    for ln in sorted(fix.keys(), reverse=True):
        lines[ln - 1] = fix[ln]
    out = "\n".join(lines) + "\n"
    open(p, "wb").write(out.encode("utf-8"))
    try:
        ast.parse(out)
        print(name, "block OK")
    except SyntaxError as e:
        print(name, "block BAD", e.lineno, str(e.msg)[:50].encode("ascii", "replace").decode())

# 范围过滤统一 data_scoped（下一行是 owner/created 过滤的 cost_masked）
pat = re.compile(r"if cost_masked\(user\):(\s*\n\s+)q = q\.filter\((SalesOrder|Lead|Customer)\.owner_name|if cost_masked\(user\):(\s*\n\s+)owned = ")
for f in os.listdir(API):
    if not f.endswith(".py"):
        continue
    p = os.path.join(API, f)
    src = open(p, encoding="utf-8").read()
    fixed = pat.sub(lambda m: m.group(0).replace("cost_masked(user)", "data_scoped(user)"), src)
    # 兜底：所有紧跟 owner/created 过滤的实例
    fixed = fixed.replace(
        "if cost_masked(user):\n        # 数据权限",
        "if data_scoped(user):\n        # 数据权限",
    )
    if fixed != src:
        open(p, "wb").write(fixed.encode("utf-8"))
        try:
            ast.parse(fixed)
            print(f, "scope swap OK")
        except SyntaxError as e:
            print(f, "scope swap BAD", e.lineno)
