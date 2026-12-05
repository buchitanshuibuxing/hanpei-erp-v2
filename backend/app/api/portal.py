"""客户门户接口（只读）：登录 / 我的订单 / 单据预览下载 / 对账。"""
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from sqlalchemy.orm import Session, joinedload

from app.core.security import create_portal_token, decode_token, verify_password
from app.database import get_db
from app.models.customer import Customer
from app.models.order import Payment, SalesOrder, Shipment
from app.models.portal import PortalAccount

router = APIRouter(prefix="/api/portal", tags=["portal"])


def portal_auth(request: Request, db: Session) -> PortalAccount:
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="请登录客户门户")
    try:
        payload = decode_token(auth.split(" ", 1)[1])
    except Exception:
        raise HTTPException(status_code=401, detail="登录已失效")
    if payload.get("scope") != "portal":
        raise HTTPException(status_code=403, detail="请使用客户门户账号")
    acc = db.query(PortalAccount).filter(PortalAccount.id == payload.get("cid")).first()
    if not acc or not acc.is_active:
        raise HTTPException(status_code=401, detail="账号不存在或已停用")
    return acc


@router.post("/login")
def login(body: dict, db: Session = Depends(get_db)):
    acc = (
        db.query(PortalAccount)
        .filter(PortalAccount.username == (body.get("username") or "").strip())
        .first()
    )
    if not acc or not acc.is_active or not verify_password(body.get("password") or "", acc.password_hash):
        raise HTTPException(status_code=401, detail="账号或密码错误")
    token = create_portal_token(acc.id, acc.username)
    c = db.get(Customer, acc.customer_id)
    return {"token": token, "customer": {"id": c.id, "name": c.name, "country": c.country}}


@router.get("/me")
def me(request: Request, db: Session = Depends(get_db)):
    acc = portal_auth(request, db)
    c = db.get(Customer, acc.customer_id)
    return {
        "id": c.id,
        "name": c.name,
        "name_ar": c.name_ar,
        "country": c.country,
        "city": c.city,
        "owner_name": c.owner_name,
        "currency": c.currency,
    }


def _orders_query(db: Session, customer_id: int):
    return (
        db.query(SalesOrder)
        .options(joinedload(SalesOrder.items), joinedload(SalesOrder.shipments), joinedload(SalesOrder.payments))
        .filter(SalesOrder.customer_id == customer_id)
        .order_by(SalesOrder.id.desc())
    )


@router.get("/orders")
def list_orders(request: Request, db: Session = Depends(get_db)):
    acc = portal_auth(request, db)
    out = []
    for o in _orders_query(db, acc.customer_id).limit(100).all():
        out.append(
            {
                "id": o.id,
                "order_no": o.order_no,
                "currency": o.currency,
                "total": o.total,
                "received": o.received_amount,
                "balance": round((o.total or 0) - (o.received_amount or 0), 2),
                "status": o.status,
                "delivery_date": str(o.delivery_date) if o.delivery_date else "",
                "customer_confirmed_at": o.customer_confirmed_at.isoformat() if o.customer_confirmed_at else "",
                "created_at": o.created_at.isoformat() if o.created_at else "",
                "items": [
                    {"oe_no": i.oe_no, "name": i.name_snapshot, "qty": i.qty, "unit_price": i.unit_price, "amount": i.amount}
                    for i in o.items
                ],
                "shipments": [
                    {"id": s.id, "shipment_no": s.shipment_no, "status": s.status, "bl_no": s.bl_no}
                    for s in o.shipments
                ],
            }
        )
    return out


def _own_order(db: Session, acc: PortalAccount, order_id: int) -> SalesOrder:
    o = db.get(SalesOrder, order_id)
    if not o or o.customer_id != acc.customer_id:
        raise HTTPException(status_code=404, detail="订单不存在")
    return o


@router.get("/orders/{order_id}/pi")
def order_pi(order_id: int, request: Request, db: Session = Depends(get_db)):
    acc = portal_auth(request, db)
    o = _own_order(db, acc, order_id)
    from types import SimpleNamespace

    from app.models.customer import BankAccount
    from app.services.company import company_info
    from app.services.quote_pdf import build_quote_pdf

    q = SimpleNamespace(
        quote_no=o.order_no,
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
    bank = db.get(BankAccount, o.bank_account_id) if o.bank_account_id else None
    pdf = build_quote_pdf(q, list(o.items), company_info(db), bank, doc_title="PROFORMA INVOICE")
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="PI-{o.order_no}.pdf"'})


@router.get("/shipments/{shipment_id}/pl")
def shipment_pl(shipment_id: int, request: Request, db: Session = Depends(get_db)):
    acc = portal_auth(request, db)
    s = (
        db.query(Shipment)
        .options(joinedload(Shipment.order), joinedload(Shipment.items), joinedload(Shipment.cartons))
        .filter(Shipment.id == shipment_id)
        .first()
    )
    if not s or s.order.customer_id != acc.customer_id:
        raise HTTPException(status_code=404, detail="批次不存在")
    import os

    if s.pl_file_path and os.path.exists(s.pl_file_path):
        with open(s.pl_file_path, "rb") as f:
            return Response(f.read(), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{s.shipment_no}.pdf"'})
    from app.api.orders import _pl_payload_from_batch
    from app.services.company import company_info
    from app.services.pl_pdf import build_pl_pdf

    data = _pl_payload_from_batch(s)
    pdf = build_pl_pdf(data, company_info(db))
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{s.shipment_no}.pdf"'})


@router.post("/orders/{order_id}/confirm")
def confirm_order(order_id: int, request: Request, db: Session = Depends(get_db)):
    """客户确认订单：独立落库 + 重复确认累加次数，不改写订单状态/金额。"""
    from datetime import datetime

    from app.core.audit import log
    from app.models.guards import PortalConfirmation
    from app.services.notify import notify

    acc = portal_auth(request, db)
    o = _own_order(db, acc, order_id)
    now = datetime.utcnow()
    ip = request.client.host if request.client else ""

    row = (
        db.query(PortalConfirmation)
        .filter_by(order_id=o.id, customer_id=acc.customer_id)
        .first()
    )
    if row:
        row.confirm_count = (row.confirm_count or 1) + 1
        row.confirmed_at = now
        row.portal_user = acc.username
        row.ip = ip
        count = row.confirm_count
    else:
        count = 1
        db.add(PortalConfirmation(
            order_id=o.id,
            customer_id=acc.customer_id,
            portal_user=acc.username,
            confirmed_at=now,
            confirm_count=1,
            ip=ip,
            status="CONFIRMED",
        ))

    # 门户界面仍用这个字段显示「已确认」，但不改订单状态/金额
    if not o.customer_confirmed_at:
        o.customer_confirmed_at = now

    log(db, actor=f"门户:{acc.username}", action="客户确认订单", module="portal",
        ref_type="ORDER", ref_id=o.order_no, detail=f"第 {count} 次确认",
        actor_type="PORTAL", ip=ip)
    notify(db, f"客户已确认订单 {o.order_no}",
           f"{o.buyer_name} 通过门户确认了订单（第 {count} 次）",
           o.owner_name or "")
    db.commit()
    return {"ok": True, "confirmed_at": now.isoformat(),
            "confirm_count": count, "already": count > 1}


@router.get("/statements")
def statements(request: Request, db: Session = Depends(get_db)):
    acc = portal_auth(request, db)
    rows = []
    total = received = 0.0
    for o in _orders_query(db, acc.customer_id).limit(100).all():
        payments = [
            {"stage": p.stage, "method": p.method, "amount": p.amount, "paid_at": p.created_at.strftime("%Y-%m-%d") if p.created_at else ""}
            for p in o.payments
        ]
        rows.append(
            {
                "order_no": o.order_no,
                "currency": o.currency,
                "total": o.total,
                "received": o.received_amount,
                "balance": round((o.total or 0) - (o.received_amount or 0), 2),
                "payments": payments,
            }
        )
        total += o.total or 0
        received += o.received_amount or 0
    return {"rows": rows, "total": round(total, 2), "received": round(received, 2), "balance": round(total - received, 2)}
