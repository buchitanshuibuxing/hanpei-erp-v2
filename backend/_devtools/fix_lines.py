"""乱码行级修复表：(文件, 行号) -> 正确的完整源码行（含缩进）。按行号倒序应用。"""
import ast
import os

API = r"C:\harness\new-erp\backend\app\api"

FIX = {
    "crm.py": {
        1: '"""CRM 接口：客户详情（联系人/跟进/报价历史）、线索池、商机管道、客户交接。"""',
        21: '    """商机管道与线索概览。"""',
        109: '    """客户 360 时间线：跟进/邮件/订单/收款 聚合，倒序。"""',
        131: '            "title": f"邮件{\'发出\' if m.direction == \'OUT\' else \'收到\'}：{m.subject}",',
        147: '            "title": f"收款 {p.currency} {p.amount:,.2f}（{p.stage}）",',
        285: '    """客户交接：一键转给其他业务员，跟进/报价历史全保留。"""',
        296: '        content=f"客户交接：{old} → {c.owner_name}（历史记录保留）",',
        363: '    """批量采集客户画像（一行一个：姓名/WhatsApp/Facebook/类型/意向产品）。"""',
        394: '    """编辑客户画像（WhatsApp/Facebook/类型/意向产品等）。"""',
        420: '    """线索转客户（转报价在报价编辑选客户即可）。"""',
        428: '        name=l.contact_name or l.whatsapp or "未命名客户",',
        434: '        remark=f"由线索转入（渠道：{l.channel} {l.channel_ref}）",',
        445: '        content=f"线索转客户（渠道：{l.channel} {l.channel_ref}）",',
    },
    "customers.py": {
        25: '        # 数据权限：业务员只看自己名下客户',
        60: '    """客户期初导入：列支持 名称/阿语名/国家/城市/地址/联系人/电话/WhatsApp/邮箱/币种/业务员/信用额度。"""',
        74: '        "name": {"名称", "客户名称", "name", "公司名称"},',
        75: '        "name_ar": {"阿语名", "阿拉伯语", "name_ar"},',
        76: '        "country": {"国家", "country"},',
        80: '        "phone": {"电话", "手机", "phone", "tel"},',
        81: '        "whatsapp": {"whatsapp", "whats app", "微信"},',
        82: '        "email": {"邮箱", "email"},',
        83: '        "currency": {"币种", "currency"},',
        94: '        raise HTTPException(status_code=400, detail="未识别到『名称』列")',
        128: '    audit(db, user.username, "客户期初导入", "CUSTOMER", file.filename, f"新增 {created} 跳过 {skipped}")',
        140: '    """为客户开通门户账号（客户自助查单）。已存在则重置密码。"""',
    },
    "search.py": {
        1: '"""全局搜索（命令面板数据源）：客户/订单/报价/产品/线索 分组返回。"""',
    },
    "export.py": {
        1: '"""通用 Excel 导出：订单 / 库存 / 利润 / 提成 / 客户 / 退税（openpyxl 样式化表头）。"""',
        49: '    # HTTP 头仅允许 latin-1：中文文件名用 RFC 5987 编码',
        73: '        return _respond(_build_xlsx("订单", ["订单号", "客户", "业务员", "币种", "金额", "已收", "未收", "状态", "交期", "下单日期"], rows), f"订单明细_{today}")',
        88: '        return _respond(_build_xlsx("库存", ["编码", "中文名", "英文名", "仓库", "数量", "加权成本", "库存金额"], rows), f"库存余额_{today}")',
        101: '        return _respond(_build_xlsx("利润", ["订单号", "客户", "币种", "销售额", "采购成本", "运费/其他", "毛利", "净利", "状态"], rows), f"利润核算_{today}")',
        112: '            [o.order_no, o.buyer_name, o.owner_name or "未分配", o.currency, o.received_amount, rate,',
        114: '             "已发放" if o.commission_paid_at else "未发放",',
        118: '        return _respond(_build_xlsx("提成", ["订单号", "客户", "业务员", "币种", "回款", "比例", "提成", "发放状态", "发放日期"], rows), f"提成报表_{today}")',
        129: '        return _respond(_build_xlsx("售后索赔", ["订单号", "客户", "类型", "金额", "状态", "原因", "处理结果", "登记日期"], rows), f"售后索赔_{today}")',
        140: '        return _respond(_build_xlsx("客户", ["编码", "名称", "阿语名", "国家", "城市", "WhatsApp/电话", "邮箱", "业务员", "币种", "信用额度"], rows), f"客户清单_{today}")',
        148: '        return _respond(_build_xlsx("退税", ["订单号", "报关单号", "发票号", "退税金额", "状态", "到账日期", "备注"], rows), f"退税台账_{today}")',
        156: '        return _respond(_build_xlsx("收付款", ["单号", "类型", "收款方", "用途", "币种", "金额", "状态", "付款日期", "关联单据"], rows), f"付款单_{today}")',
        158: '    raise HTTPException(status_code=404, detail="未知导出类型")',
    },
    "quotations.py": {
        1: '"""报价接口：询价匹配 → 报价 CRUD → 发送打点 → QT PDF 导出。"""',
        48: '    """折扣超阈值 → 自动进待审批并通知；恢复草稿后方可发送。"""',
        57: '        notify(db, f"报价 {q.quote_no} 待审批", f"折扣 {q.discount_pct}% 超过 {limit}% 阈值，请主管审批", "")',
        77: '    """粘贴 OE 号匹配（换行/空格/逗号由前端拆分后传入）。"""',
        96: '    """客户询价 Excel 自动匹配（OE/数量/品名列自动识别）。"""',
        192: '        raise HTTPException(status_code=404, detail="报价单不存在")',
        213: '        raise HTTPException(status_code=404, detail="报价单不存在")',
        249: '    """复制报价（砍价来回/翻单场景）：全部明细复制为新草稿。"""',
        257: '        raise HTTPException(status_code=404, detail="报价单不存在")',
        314: '        raise HTTPException(status_code=404, detail="报价单不存在")',
        319: '    notify(db, f"报价 {q.quote_no} 待审批", f"{q.buyer_name} · 折扣 {q.discount_pct}% · 请主管审批", "")',
        332: '    """审批报价：approve 回到草稿（可发送），reject 标记拒绝。"""',
        335: '        raise HTTPException(status_code=404, detail="报价单不存在")',
        355: '    """发送打点：记录渠道与时间，驱动有效期倒计时与超期回访。"""',
        358: '        raise HTTPException(status_code=404, detail="报价单不存在")',
        360: '        raise HTTPException(status_code=400, detail="报价待审批，请先完成审批再发送")',
        386: '        raise HTTPException(status_code=404, detail="报价单不存在")',
    },
}

MERGED = {
    # 文件: {行号: [多行内容]}（注释吞并了代码行，需拆回）
    "orders.py": {
        127: [
            "        # 数据权限：业务员只看自己的订单",
            "        q = q.filter(SalesOrder.owner_name == (user.name or user.username))",
        ],
        801: [
            "    # 分箱明细 + 箱规：有分箱则按箱汇总，否则取显式箱规",
            "    cartons = body.get(\"cartons\") or []",
        ],
        858: [
            "    # 批次到港/签收联动订单状态",
            "    o = s.order",
        ],
        1105: [
            "    # 导入即覆盖：持久化 PDF + 国内箱单箱规回写批次（后续预览显示本版本）",
            "    s.pl_file_path = _save_pl(s.shipment_no, pdf)",
        ],
    },
    "quotations.py": {
        120: [
            "    if cost_masked(user):",
            "        # 数据权限：业务员看自己创建的报价 或 自己名下客户的报价",
            "        from app.models.customer import Customer",
        ],
    },
}


def apply_file(name: str):
    p = os.path.join(API, name)
    lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
    fix = FIX.get(name, {})
    merged = MERGED.get(name, {})
    for ln in sorted(set(list(fix.keys()) + list(merged.keys())), reverse=True):
        idx = ln - 1
        if ln in merged:
            lines[idx : idx + 1] = merged[ln]
        else:
            lines[idx] = fix[ln]
    out = "\n".join(lines) + "\n"
    open(p, "wb").write(out.encode("utf-8"))
    try:
        ast.parse(out)
        print(name, "FIXED + syntax OK")
    except SyntaxError as e:
        print(name, "syntax issue at line", e.lineno, str(e)[:60].encode("ascii", "replace").decode())


if __name__ == "__main__":
    for f in ("crm.py", "customers.py", "search.py", "export.py", "quotations.py"):
        apply_file(f)
