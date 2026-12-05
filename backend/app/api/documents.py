"""单证管理：单据汇总清单 + 商业发票（CI）导出（PI/PL 由订单/批次接口生成）。"""
from datetime import datetime
from types import SimpleNamespace

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.core.deps import get_current_user
from app.database import get_db
from app.models.customer import BankAccount
from app.models.order import SalesOrder, Shipment
from app.models.user import User
from app.services.quote_pdf import build_quote_pdf

router = APIRouter(prefix="/api/documents", tags=["documents"])


def _company(db) -> dict:
    from app.services.company import company_info

    return company_info(db)


@router.get("")
def list_documents(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """汇总所有单据：PI（订单级）/ PL、CI（出运批次级）。"""
    rows = []
    orders = (
        db.query(SalesOrder)
        .options(joinedload(SalesOrder.shipments))
        .order_by(SalesOrder.id.desc())
        .limit(100)
        .all()
    )
    for o in orders:
        rows.append(
            {
                "doc_type": "PI",
                "doc_no": f"PI-{o.order_no}",
                "order_id": o.id,
                "order_no": o.order_no,
                "buyer_name": o.buyer_name,
                "shipment_no": "",
                "amount": o.total,
                "currency": o.currency,
                "status": "已生成",
                "download": f"/api/orders/{o.id}/pi",
            }
        )
        rows.append(
            {
                "doc_type": "CI",
                "doc_no": f"CI-{o.order_no}",
                "order_id": o.id,
                "order_no": o.order_no,
                "buyer_name": o.buyer_name,
                "shipment_no": "",
                "amount": o.total,
                "currency": o.currency,
                "status": "已生成",
                "download": f"/api/documents/ci/{o.id}",
            }
        )
        for s in o.shipments:
            rows.append(
                {
                    "doc_type": "PL",
                    "doc_no": f"PL-{s.shipment_no}",
                    "order_id": o.id,
                    "order_no": o.order_no,
                    "buyer_name": o.buyer_name,
                    "shipment_no": s.shipment_no,
                    "amount": round(sum(i.amount for i in s.items), 2),
                    "currency": o.currency,
                    "status": "已生成",
                    "download": f"/api/shipments/{s.id}/pl-pdf",
                }
            )
    return rows


@router.get("/ci/{order_id}")
def export_ci(
    order_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """商业发票（CI）：与 PI 同数据、标题为 COMMERCIAL INVOICE。"""
    o = (
        db.query(SalesOrder)
        .options(joinedload(SalesOrder.items))
        .filter(SalesOrder.id == order_id)
        .first()
    )
    if not o:
        raise HTTPException(status_code=404, detail="订单不存在")
    bank = db.get(BankAccount, o.bank_account_id) if o.bank_account_id else None
    q = SimpleNamespace(
        quote_no=f"CI-{o.order_no}",
        buyer_name=o.buyer_name,
        buyer_name_ar=o.buyer_name_ar,
        buyer_contact=o.buyer_contact,
        buyer_phone=o.buyer_phone,
        buyer_address=o.buyer_address,
        currency=o.currency,
        exchange_rate=o.exchange_rate,
        trade_terms=o.trade_terms,
        loading_port=o.loading_port,
        destination=o.destination,
        delivery_days=o.delivery_days,
        payment_terms=o.payment_terms,
        discount_pct=o.discount_pct,
        valid_until=o.delivery_date,
        footer_note="",
        created_at=o.created_at,
    )
    pdf = build_quote_pdf(
        q, list(o.items), _company(db), bank,
        doc_title="COMMERCIAL INVOICE", doc_subtitle="",
    )
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="CI-{o.order_no}.pdf"'},
    )
