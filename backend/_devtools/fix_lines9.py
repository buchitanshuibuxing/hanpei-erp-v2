"""乱码修复 v9：api 层残余文案乱码 + 注释吞代码拆行。"""
import ast
import os

API = r"C:\harness\new-erp\backend\app\api"

FIX = {
    "crm.py": {
        140: '            "detail": f"状态 {o.status}",',
    },
    "customers.py": {
        66: '        raise HTTPException(status_code=400, detail="仅支持 .xlsx 文件")',
    },
    "growth.py": {
        492: '        m = _re.search(r"https?://[^\\s,，]+", website)',
    },
    "orders.py": {
        37: '    "PENDING_BALANCE": "待收尾款",',
        41: '    "COLLECTING": "代收回款",',
        316: '        raise HTTPException(status_code=404, detail="订单不存在")',
        401: '    audit(db, user.username, "信用额度放行", "ORDER", o.order_no, f"客户 {o.buyer_name}")',
        419: '        raise HTTPException(status_code=400, detail="仅支持 .xlsx 文件")',
        429: '        "total": {"金额", "总额", "amount", "total"},',
        430: '        "currency": {"币种", "currency"},',
        481: '            remark="期初导入（未结订单）",',
        499: '    audit(db, user.username, "未结订单期初导入", "ORDER", file.filename, f"新增 {created} 跳过 {skipped}")',
        515: '    # 常用柜型（可用容积/载重，保守值）',
        611: '            changes.append(f"{oi.oe_no or oi.name_snapshot} 单价: {oi.unit_price} → {it[\'unit_price\']}")',
        739: '    # 收款驱动状态：收定金→备货中；收尾款→待出运；代收回款→已结案',
        743: '        _set_status(db, o, "READY_SHIP", "PAYMENT", f"收到尾款 {p.amount}", user.id)',
        745: '        _set_status(db, o, "CLOSED", "PAYMENT", f"代收回款到账 {p.amount}", user.id)',
        747: '        _set_status(db, o, "CLOSED", "SYSTEM", "样品单免收款结案", user.id)',
        748: '    audit(db, user.username, "登记收款", "PAYMENT", o.order_no, f"{p.stage} {p.currency} {p.amount}")',
        749: '    notify(db, f"收款到账 {o.order_no}", f"{p.stage} {p.currency} {p.amount:,.2f} · 当前状态：{STATUS_TEXT.get(o.status)}", user.username)',
        802: [
            '    # 分箱明细 + 箱规：有分箱则按箱汇总，否则取显式箱规',
            '    cartons = body.get("cartons") or []',
        ],
        859: [
            '    # 批次到港/签收联动订单状态',
            '    o = s.order',
        ],
        863: '        _set_status(db, o, "PARTIAL_SHIPPED" if shipped < batch_total else "SHIPPED", "SHIPMENT", f"批次 {s.shipment_no} {s.status}", user.id)',
        1106: [
            '    # 导入即覆盖：持久化 PDF + 国内箱单箱规回写批次（后续预览显示本版本）',
            '    s.pl_file_path = _save_pl(s.shipment_no, pdf)',
        ],
    },
}

for name, fix in FIX.items():
    p = os.path.join(API, name)
    lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
    for ln in sorted(fix.keys(), reverse=True):
        val = fix[ln]
        if isinstance(val, list):
            lines[ln - 1 : ln] = val
        else:
            lines[ln - 1] = val
    out = "\n".join(lines) + "\n"
    open(p, "wb").write(out.encode("utf-8"))
    try:
        ast.parse(out)
        print(name, "OK")
    except SyntaxError as e:
        print(name, "BAD", e.lineno, str(e.msg)[:50].encode("ascii", "replace").decode())
