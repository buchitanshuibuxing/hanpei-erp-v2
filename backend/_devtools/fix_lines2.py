"""乱码行级修复 v2：覆盖全部奇数引号行（引号被吞）。按行号倒序应用。"""
import ast
import os

API = r"C:\harness\new-erp\backend\app\api"

FIX2 = {
    "customers.py": {
        1: '"""客户与银行账户接口（MVP 简版；完整 CRM 随二期扩展）。"""',
        79: '        "contact_name": {"联系人", "contact"},',
        84: '        "owner_name": {"业务员", "归属", "owner"},',
        146: '        raise HTTPException(status_code=404, detail="客户不存在")',
        158: '    audit(db, user.username, "开通门户账号", "PORTAL", c.name, username)',
        172: '        raise HTTPException(status_code=404, detail="客户不存在")',
    },
    "crm.py": {
        112: '        raise HTTPException(status_code=404, detail="客户不存在")',
        123: '            "title": f"跟进（{f.ftype}）",',
        139: '            "title": f"订单 {o.order_no}（{o.currency} {o.total:,.2f}）",',
        157: '        raise HTTPException(status_code=404, detail="客户不存在")',
        288: '        raise HTTPException(status_code=404, detail="客户不存在")',
        289: '    old = c.owner_name or "未分配"',
        387: '    audit(db, user.username, "批量采集客户", "LEAD", "", f"{created} 条")',
        397: '        raise HTTPException(status_code=404, detail="线索不存在")',
        412: '        raise HTTPException(status_code=404, detail="线索不存在")',
        423: '        raise HTTPException(status_code=404, detail="线索不存在")',
    },
    "export.py": {
        124: '            [c.order_no, c.customer_name, {"REFUND": "退货", "REPLACE": "补货", "CLAIM": "索赔"}.get(c.claim_type, c.claim_type),',
        125: '             c.amount, {"OPEN": "处理中", "RESOLVED": "已解决", "REJECTED": "已拒"}.get(c.status, c.status),',
    },
    "quotations.py": {
        313: '    """手动提交审批（低毛利/特批场景）。"""',
        368: '    audit(db, user.username, "发送报价", "QUOTATION", q.quote_no, f"渠道：{channel}")',
    },
    "orders.py": {
        1: '"""订单接口：创建/转订单/状态机/分批出运/收款登记/PI 导出。"""',
        36: '    "PREPARING": "备货中",',
        38: '    "READY_SHIP": "待出运",',
        40: '    "SHIPPED": "已出运",',
        42: '    "CLOSED": "已结案",',
        43: '    "CANCELLED": "已取消",',
        48: '    """写入状态流转日志。"""',
        295: '        audit(db, user.username, "订单超信用额度", "ORDER", o.order_no, f"客户 {o.buyer_name}")',
        296: '        notify(db, f"订单 {o.order_no} 超信用额度", f"{o.buyer_name} · 需主管审批放行", "")',
        307: '    """报价一键转订单（快照复制，报价标记 CONVERTED）。"""',
        358: '    _set_status(db, o, "PENDING_DEPOSIT", "SYSTEM", f"由报价 {q.quote_no} 转入", user.id)',
        360: '    audit(db, user.username, "报价转订单", "ORDER", o.order_no, f"来源报价 {q.quote_no}")',
        361: '        audit(db, user.username, "订单超信用额度", "ORDER", o.order_no, f"客户 {o.buyer_name}")',
        362: '        notify(db, f"订单 {o.order_no} 超信用额度", f"{o.buyer_name} · {o.currency} {o.total:,.2f} · 需主管审批放行", "")',
        368: '    """超信用额度标记：客户信用额度>0 且（本单+未收余额）超过额度。"""',
        393: '    """超信用额度订单放行（主管审批）。"""',
        396: '        raise HTTPException(status_code=404, detail="订单不存在")',
        397: '    _log(db, o, o.status, o.status, "MANUAL", "超信用额度订单放行", user.id)',
        401: '    notify(db, f"订单 {o.order_no} 信用额度已放行", f"{o.buyer_name} · {o.currency} {o.total:,.2f} · 批准人：{user.username}")',
        412: '    """未结订单期初导入：列支持 订单号/客户/金额/币种/已收/交期/状态/业务员。"""',
        426: '        "order_no": {"订单号", "单号", "order", "order no"},',
        430: '        "received": {"已收", "已收款", "回款", "received"},',
        432: '        "status": {"状态", "status"},',
        433: '        "owner_name": {"业务员", "归属", "owner"},',
        442: '        raise HTTPException(status_code=400, detail="未识别到 订单号/客户 列")',
        444: '        "待收定金": "PENDING_DEPOSIT", "备货中": "PREPARING", "待收尾款": "PENDING_BALANCE",',
        446: '        "代收回款": "COLLECTING", "已结案": "CLOSED",',
        488: '                name_snapshot="期初结转（无明细）",',
        505: '    """装柜自动计算：输入箱规×箱数 → 体积/重量/柜型建议/装载率。"""',
        544: '    """唛头生成：收货人/订单/批次/箱号/港口/MARK 文本。"""',
        552: '        raise HTTPException(status_code=404, detail="批次不存在")',
        575: '    """订单变更（留痕）：交期/运费/其他费用/备注/明细数量与单价，自动重算金额并记录差异。"""',
        583: '        raise HTTPException(status_code=404, detail="订单不存在")',
        585: '        raise HTTPException(status_code=400, detail="已结案/已取消订单不能修改")',
        620: '        audit(db, user.username, "订单变更", "ORDER", o.order_no, "；".join(changes)[:300])',
        632: '    """取消订单：未出运前可取消（已出运请走退货/索赔流程）。"""',
        635: '        raise HTTPException(status_code=404, detail="订单不存在")',
        637: '        raise HTTPException(status_code=400, detail="订单已结案或已取消")',
        640: '        raise HTTPException(status_code=400, detail="订单已有批次出运，不能直接取消（请走退货/索赔流程）")',
        667: '        raise HTTPException(status_code=404, detail="订单不存在")',
        698: '    """手动推进到下一状态（收款/出运事件也会自动推进）。"""',
        701: '        raise HTTPException(status_code=404, detail="订单不存在")',
        718: '    """登记收款（定金/尾款/货代代收），自动驱动订单状态。"""',
        721: '        raise HTTPException(status_code=404, detail="订单不存在")',
        760: '    """新增出运批次：items=[{order_item_id, qty, ctn_no}]。"""',
        768: '        raise HTTPException(status_code=404, detail="订单不存在")',
        826: '    _set_status(db, o, "PREPARING" if o.status == "PENDING_DEPOSIT" else o.status, "SHIPMENT", f"新增第 {seq} 批出运", user.id)',
        838: '    """更新批次（状态推进/提单/ETD/ETA/货代/箱数体积重量）。"""',
        846: '        raise HTTPException(status_code=404, detail="批次不存在")',
        864: '        _set_status(db, o, "COLLECTING", "SHIPMENT", "货代代收回款中", user.id)',
        875: '    """订单 PI 导出（与报价单同一 QT 模板——已确认 PI 与报价单同模板）。"""',
        883: '        raise HTTPException(status_code=404, detail="订单不存在")',
        971: '    """客户版装箱单：GET 优先返回已生成/已导入版本；POST 重新生成（可带箱规）并覆盖保存。"""',
        983: '        raise HTTPException(status_code=404, detail="批次不存在")',
        1012: '    """国内装箱单行 → 产品库英文名匹配（OE 规范化）。"""',
        1040: '    """国内装箱单解析预览（不落库）：返回行内容 + 产品库匹配结果 + 整票箱规，供确认后再导入。"""',
        1043: '        raise HTTPException(status_code=404, detail="批次不存在")',
        1065: '    """导入国内装箱单 Excel → 自动匹配产品库英文名 → 生成客户版装箱单 PDF。"""',
        1073: '        raise HTTPException(status_code=404, detail="批次不存在")',
    },
}


def apply_file(name: str):
    p = os.path.join(API, name)
    lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
    fix = FIX2.get(name, {})
    for ln in sorted(fix.keys(), reverse=True):
        lines[ln - 1] = fix[ln]
    out = "\n".join(lines) + "\n"
    open(p, "wb").write(out.encode("utf-8"))
    try:
        ast.parse(out)
        print(name, "FIXED + syntax OK")
    except SyntaxError as e:
        print(name, "STILL BAD line", e.lineno, str(e.msg)[:60].encode("ascii", "replace").decode())


if __name__ == "__main__":
    for f in ("customers.py", "crm.py", "export.py", "quotations.py", "orders.py"):
        apply_file(f)
