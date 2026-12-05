"""通用 Excel 导出：订单 / 库存 / 利润 / 提成 / 客户 / 退税（openpyxl 样式化表头）。"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session, joinedload

from app.core.deps import cost_masked, data_scoped, get_current_user
from app.database import get_db
from app.models.customer import Customer
from app.models.finance import Bill, Rebate, Setting
from app.models.order import SalesOrder
from app.models.purchase import StockBalance
from app.models.user import User

router = APIRouter(prefix="/api/export", tags=["export"])


def _build_xlsx(title: str, headers: list[str], rows: list[list]) -> bytes:
    import io

    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

    wb = Workbook()
    ws = wb.active
    ws.title = title[:30]
    blue = PatternFill("solid", fgColor="2563EB")
    thin = Side(style="thin", color="E5EAF2")
    for col, h in enumerate(headers, 1):
        c = ws.cell(row=1, column=col, value=h)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = blue
        c.alignment = Alignment(horizontal="center")
        c.border = Border(bottom=thin)
    for r, row in enumerate(rows, 2):
        for col, v in enumerate(row, 1):
            ws.cell(row=r, column=col, value=v)
    for col in range(1, len(headers) + 1):
        ws.column_dimensions[ws.cell(row=1, column=col).column_letter].width = 16
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _respond(data: bytes, name: str) -> Response:
    from urllib.parse import quote

    # HTTP 头仅允许 latin-1：中文文件名用 RFC 5987 编码
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(name)}.xlsx"},
    )


@router.get("/{kind}")
def export(kind: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    today = datetime.now().strftime("%Y%m%d")
    masked = cost_masked(user)
    scoped = data_scoped(user)

    if kind == "orders":
        q = db.query(SalesOrder).order_by(SalesOrder.id.desc())
        if scoped:
            q = q.filter(SalesOrder.owner_name == (user.name or user.username))
        rows = [
            [o.order_no, o.buyer_name, o.owner_name, o.currency, o.total, o.received_amount,
             round((o.total or 0) - (o.received_amount or 0), 2), o.status,
             str(o.delivery_date or ""), (o.created_at.strftime("%Y-%m-%d") if o.created_at else "")]
            for o in q.limit(1000).all()
        ]
        return _respond(_build_xlsx("订单", ["订单号", "客户", "业务员", "币种", "金额", "已收", "未收", "状态", "交期", "下单日期"], rows), f"订单明细_{today}")

    if kind == "stock":
        q = db.query(StockBalance).options(joinedload(StockBalance.product), joinedload(StockBalance.warehouse))
        rows = []
        for b in q.all():
            rows.append([
                b.product.code if b.product else "",
                b.product.name_cn if b.product else "",
                b.product.name_en if b.product else "",
                b.warehouse.name if b.warehouse else "",
                b.qty,
                "" if masked else b.avg_cost,
                "" if masked else round((b.qty or 0) * (b.avg_cost or 0), 2),
            ])
        return _respond(_build_xlsx("库存", ["编码", "中文名", "英文名", "仓库", "数量", "加权成本", "库存金额"], rows), f"库存余额_{today}")

    if kind == "profits":
        rows = []
        for o in db.query(SalesOrder).options(joinedload(SalesOrder.items)).order_by(SalesOrder.id.desc()).all():
            cost = sum((i.qty or 0) * (i.cost_snapshot or 0) for i in o.items)
            profit = (o.total or 0) - cost if cost else None
            fees = (o.shipping_cost or 0) + (o.other_cost or 0)
            rows.append([o.order_no, o.buyer_name, o.currency, o.total, "" if masked else cost,
                         "" if masked else round(fees, 2),
                         "" if masked else (round(profit, 2) if profit is not None else ""),
                         "" if masked or profit is None else round(profit - fees, 2),
                         o.status])
        return _respond(_build_xlsx("利润", ["订单号", "客户", "币种", "销售额", "采购成本", "运费/其他", "毛利", "净利", "状态"], rows), f"利润核算_{today}")

    if kind == "commissions":
        rate = 0.015
        row = db.query(Setting).filter(Setting.key == "commission_rate").first()
        if row and row.value:
            try:
                rate = float(row.value)
            except ValueError:
                pass
        rows = [
            [o.order_no, o.buyer_name, o.owner_name or "未分配", o.currency, o.received_amount, rate,
             round((o.received_amount or 0) * rate, 2),
             "已发放" if o.commission_paid_at else "未发放",
             o.commission_paid_at.strftime("%Y-%m-%d") if o.commission_paid_at else ""]
            for o in db.query(SalesOrder).order_by(SalesOrder.id.desc()).limit(1000).all()
        ]
        return _respond(_build_xlsx("提成", ["订单号", "客户", "业务员", "币种", "回款", "比例", "提成", "发放状态", "发放日期"], rows), f"提成报表_{today}")

    if kind == "claims":
        from app.models.finance import Claim

        rows = [
            [c.order_no, c.customer_name, {"REFUND": "退货", "REPLACE": "补货", "CLAIM": "索赔"}.get(c.claim_type, c.claim_type),
             c.amount, {"OPEN": "处理中", "RESOLVED": "已解决", "REJECTED": "已拒"}.get(c.status, c.status),
             c.reason, c.resolution, c.created_at.strftime("%Y-%m-%d") if c.created_at else ""]
            for c in db.query(Claim).order_by(Claim.id.desc()).limit(1000).all()
        ]
        return _respond(_build_xlsx("售后索赔", ["订单号", "客户", "类型", "金额", "状态", "原因", "处理结果", "登记日期"], rows), f"售后索赔_{today}")

    if kind == "customers":
        q = db.query(Customer).filter(Customer.deleted_at.is_(None))
        if scoped:
            q = q.filter(Customer.owner_name == (user.name or user.username))
        rows = [
            [c.code, c.name, c.name_ar, c.country, c.city, c.whatsapp or c.phone, c.email,
             c.owner_name, c.currency, c.credit_limit]
            for c in q.limit(1000).all()
        ]
        return _respond(_build_xlsx("客户", ["编码", "名称", "阿语名", "国家", "城市", "WhatsApp/电话", "邮箱", "业务员", "币种", "信用额度"], rows), f"客户清单_{today}")

    if kind == "rebates":
        rows = [
            [r.order_no, r.customs_doc_no, r.invoice_no, r.rebate_amount, r.status,
             str(r.received_at or ""), r.note]
            for r in db.query(Rebate).order_by(Rebate.id.desc()).limit(1000).all()
        ]
        return _respond(_build_xlsx("退税", ["订单号", "报关单号", "发票号", "退税金额", "状态", "到账日期", "备注"], rows), f"退税台账_{today}")

    if kind == "bills":
        rows = [
            [b.bill_no, b.bill_type, b.payee, b.purpose, b.currency, b.amount, b.status,
             str(b.paid_at or ""), b.ref_no]
            for b in db.query(Bill).order_by(Bill.id.desc()).limit(1000).all()
        ]
        return _respond(_build_xlsx("收付款", ["单号", "类型", "收款方", "用途", "币种", "金额", "状态", "付款日期", "关联单据"], rows), f"付款单_{today}")

    raise HTTPException(status_code=404, detail="未知导出类型")
