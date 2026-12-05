from app.core.numbering import next_no
"""财务接口：付款/报销审批、对账、利润核算、提成。"""
from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.core.deps import cost_masked, get_current_user
from app.database import get_db
from app.models.finance import Bill, Claim, Rebate, Setting
from app.models.order import Payment, SalesOrder, SalesOrderItem
from app.models.purchase import PurchaseOrder
from app.models.quotation import Quotation
from app.models.user import User

router = APIRouter(prefix="/api/finance", tags=["finance"])

APPROVE_LIMIT = 5000  # 超过该金额需审批（可由 settings 覆盖）


def _get_setting(db: Session, key: str, default: str = "") -> str:
    row = db.query(Setting).filter(Setting.key == key).first()
    return row.value if row else default


def _next_bill_no(db: Session) -> str:
    """P2：改用 sequences 的 version CAS 取号，避免并发撞号/删除后复用号。"""
    return next_no(db, "BILL")


# ---------------- 付款/报销单 ----------------
@router.get("/bills")
def list_bills(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return [
        {
            "id": b.id,
            "bill_no": b.bill_no,
            "bill_type": b.bill_type,
            "payee": b.payee,
            "amount": b.amount,
            "currency": b.currency,
            "purpose": b.purpose,
            "ref_no": b.ref_no,
            "status": b.status,
            "need_approve": b.need_approve,
            "approved_by": b.approved_by,
            "paid_at": str(b.paid_at) if b.paid_at else None,
            "created_at": b.created_at.isoformat() if b.created_at else None,
        }
        for b in db.query(Bill).order_by(Bill.id.desc()).limit(100).all()
    ]


@router.post("/bills")
def create_bill(body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    limit = float(_get_setting(db, "approve_limit", str(APPROVE_LIMIT)))
    amount = float(body.get("amount", 0))
    need_approve = amount >= limit
    b = Bill(
        bill_no=_next_bill_no(db),
        bill_type=body.get("bill_type", "PURCHASE"),
        payee=body.get("payee", ""),
        amount=amount,
        currency=body.get("currency", "CNY"),
        purpose=body.get("purpose", ""),
        ref_no=body.get("ref_no", ""),
        need_approve=need_approve,
        status="PENDING" if need_approve else "APPROVED",
        created_by=user.id,
    )
    db.add(b)
    from app.services.notify import audit, notify

    audit(db, user.username, "创建付款单", "BILL", b.bill_no, f"{b.payee} {b.currency} {b.amount}")
    if need_approve:
        notify(db, f"付款单 {b.bill_no} 待审批", f"{b.payee} · {b.currency} {b.amount:,.2f} · {b.purpose}", "")
    db.commit()
    return {"id": b.id, "bill_no": b.bill_no, "status": b.status, "need_approve": need_approve}


@router.post("/bills/{bill_id}/approve")
def approve_bill(
    bill_id: int,
    body: dict,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    b = db.get(Bill, bill_id)
    if not b:
        raise HTTPException(status_code=404, detail="付款单不存在")
    action = body.get("action", "approve")
    if action == "reject":
        b.status = "REJECTED"
    else:
        b.status = "APPROVED"
        b.approved_by = user.username
    from app.services.notify import audit

    audit(db, user.username, f"付款单{'拒绝' if action == 'reject' else '批准'}", "BILL", b.bill_no, f"{b.payee} {b.amount}")
    db.commit()
    return {"id": b.id, "status": b.status}


@router.post("/bills/{bill_id}/pay")
def pay_bill(bill_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    b = db.get(Bill, bill_id)
    if not b:
        raise HTTPException(status_code=404, detail="付款单不存在")
    if b.status not in ("APPROVED",):
        raise HTTPException(status_code=400, detail="需先审批通过")
    b.status = "PAID"
    b.paid_at = date.today()
    db.commit()
    return {"id": b.id, "status": b.status}


# ---------------- 出口退税 ----------------
@router.get("/rebates")
def list_rebates(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return [
        {
            "id": r.id,
            "order_id": r.order_id,
            "order_no": r.order_no,
            "customs_doc_no": r.customs_doc_no,
            "invoice_no": r.invoice_no,
            "rebate_amount": r.rebate_amount,
            "status": r.status,
            "status_text": {"PENDING": "未申报", "APPLIED": "已申报", "RECEIVED": "已到账"}[r.status],
            "received_at": str(r.received_at) if r.received_at else "",
            "note": r.note,
        }
        for r in db.query(Rebate).order_by(Rebate.id.desc()).limit(200).all()
    ]


@router.post("/rebates")
def create_rebate(body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    r = Rebate(
        order_id=body.get("order_id"),
        order_no=body.get("order_no", ""),
        customs_doc_no=body.get("customs_doc_no", ""),
        invoice_no=body.get("invoice_no", ""),
        rebate_amount=float(body.get("rebate_amount", 0)),
        status=body.get("status", "PENDING"),
        received_at=date.fromisoformat(body["received_at"]) if body.get("received_at") else None,
        note=body.get("note", ""),
    )
    db.add(r)
    from app.services.notify import audit

    audit(db, user.username, "登记退税", "REBATE", r.order_no, f"{r.rebate_amount}")
    db.commit()
    return {"id": r.id}


@router.post("/rebates/{rebate_id}/status")
def rebate_status(rebate_id: int, body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    r = db.get(Rebate, rebate_id)
    if not r:
        raise HTTPException(status_code=404, detail="退税记录不存在")
    r.status = body.get("status", r.status)
    if body.get("received_at"):
        r.received_at = date.fromisoformat(body["received_at"])
    from app.services.notify import audit

    audit(db, user.username, f"退税状态变更", "REBATE", r.order_no, r.status)
    db.commit()
    return {"id": r.id, "status": r.status}
@router.get("/reconcile")
def reconcile(
    type: str = "customer",
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """对账数据：customer=订单+收款 / supplier=采购+付款 / forwarder=代收记录。"""
    if type == "customer":
        rows = []
        for o in db.query(SalesOrder).order_by(SalesOrder.id.desc()).limit(200).all():
            rows.append(
                {
                    "ref": o.order_no,
                    "party": o.buyer_name,
                    "amount": o.total,
                    "received": o.received_amount,
                    "balance": round(o.total - o.received_amount, 2),
                    "currency": o.currency,
                    "date": o.created_at.strftime("%Y-%m-%d") if o.created_at else "",
                }
            )
        return rows
    if type == "supplier":
        rows = []
        paid_by_ref: dict[str, float] = {}
        for b in db.query(Bill).filter(Bill.status == "PAID").all():
            paid_by_ref[b.ref_no] = paid_by_ref.get(b.ref_no, 0) + b.amount
        for po in db.query(PurchaseOrder).order_by(PurchaseOrder.id.desc()).limit(200).all():
            rows.append(
                {
                    "ref": po.po_no,
                    "party": po.supplier.name if po.supplier else "—",
                    "amount": po.total,
                    "received": paid_by_ref.get(po.po_no, 0),
                    "balance": round(po.total - paid_by_ref.get(po.po_no, 0), 2),
                    "currency": "CNY",
                    "date": po.created_at.strftime("%Y-%m-%d") if po.created_at else "",
                }
            )
        return rows
    # forwarder：货代代收（收款 method=COLLECTION）
    rows = []
    for p in (
        db.query(Payment)
        .options(joinedload(Payment.order))
        .filter(Payment.method == "COLLECTION")
        .order_by(Payment.id.desc())
        .limit(200)
        .all()
    ):
        rows.append(
            {
                "ref": p.order.order_no if p.order else "—",
                "party": p.forwarder or "货代",
                "amount": p.amount,
                "received": round((p.amount or 0) - (p.fee_amount or 0), 2),
                "balance": p.fee_amount or 0,
                "currency": p.currency,
                "date": str(p.received_at or ""),
            }
        )
    return rows


# ---------------- 利润与提成 ----------------
@router.get("/profits")
def profits(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """按订单核算利润：售价 − 采购成本（成本快照/移动加权） − 折扣 + 退税(P2)。业务员脱敏。"""
    rows = []
    masked = cost_masked(user)
    for o in (
        db.query(SalesOrder)
        .options(joinedload(SalesOrder.items))
        .order_by(SalesOrder.id.desc())
        .limit(200)
        .all()
    ):
        cost = sum((i.qty or 0) * (i.cost_snapshot or 0) for i in o.items)
        revenue = o.total
        profit = round(revenue - cost, 2) if cost else None
        fees = (o.shipping_cost or 0) + (o.other_cost or 0)
        rows.append(
            {
                "order_no": o.order_no,
                "buyer_name": o.buyer_name,
                "revenue": revenue,
                "cost": None if masked else round(cost, 2),
                "shipping_cost": None if masked else round(fees, 2),
                "discount": round(o.subtotal - o.total, 2),
                "profit": None if masked else profit,
                "net_profit": None if masked or profit is None else round(profit - fees, 2),
                "margin": None if masked else (round(profit / revenue * 100, 2) if profit is not None and revenue else None),
                "currency": o.currency,
                "received": o.received_amount,
                "status": o.status,
            }
        )
    return rows


@router.get("/commissions")
def commissions(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """提成 = 最终回款 × 比例（默认 1.5%，settings 可配）；按订单列出并按业务员汇总。"""
    rate = float(_get_setting(db, "commission_rate", "0.015"))
    rows = []
    by_owner: dict[str, dict] = {}
    for o in db.query(SalesOrder).order_by(SalesOrder.id.desc()).limit(200).all():
        amount = round((o.received_amount or 0) * rate, 2)
        owner = o.owner_name or "未分配"
        rows.append(
            {
                "order_no": o.order_no,
                "buyer_name": o.buyer_name,
                "received": o.received_amount,
                "rate": rate,
                "commission": amount,
                "currency": o.currency,
                "status": o.status,
                "owner_name": owner,
            }
        )
        agg = by_owner.setdefault(owner, {"commission": 0.0, "orders": 0, "received": 0.0, "paid": 0.0, "unpaid": 0.0})
        agg["commission"] += amount
        agg["orders"] += 1
        agg["received"] += o.received_amount or 0
        agg["paid" if o.commission_paid_at else "unpaid"] += amount
        rows[-1]["paid"] = bool(o.commission_paid_at)
        rows[-1]["paid_at"] = o.commission_paid_at.strftime("%Y-%m-%d") if o.commission_paid_at else ""
    total = round(sum(r["commission"] for r in rows), 2)
    return {
        "rate": rate,
        "rows": rows,
        "total": total,
        "by_owner": [
            {
                "owner_name": k,
                "orders": v["orders"],
                "received": round(v["received"], 2),
                "commission": round(v["commission"], 2),
                "paid": round(v["paid"], 2),
                "unpaid": round(v["unpaid"], 2),
            }
            for k, v in sorted(by_owner.items(), key=lambda x: -x[1]["commission"])
        ],
    }


@router.post("/commissions/mark-paid")
def commissions_mark_paid(body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """提成发放：按订单号批量标记已发放/撤销（记账留痕）。"""
    from app.services.notify import audit

    paid = bool(body.get("paid", True))
    n = 0
    for o in db.query(SalesOrder).filter(SalesOrder.order_no.in_(body.get("order_nos") or [])):
        o.commission_paid_at = datetime.utcnow() if paid else None
        n += 1
    audit(db, user.username, f"提成{'发放' if paid else '撤销发放'}", "COMMISSION", "", f"{n} 单")
    db.commit()
    return {"updated": n}


# ---------------- 售后索赔（v1） ----------------
@router.get("/claims")
def list_claims(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return [
        {
            "id": c.id,
            "order_no": c.order_no,
            "customer_name": c.customer_name,
            "claim_type": c.claim_type,
            "claim_type_text": {"REFUND": "退货", "REPLACE": "补货", "CLAIM": "索赔"}.get(c.claim_type, c.claim_type),
            "amount": c.amount,
            "status": c.status,
            "status_text": {"OPEN": "处理中", "RESOLVED": "已解决", "REJECTED": "已拒"}.get(c.status, c.status),
            "reason": c.reason,
            "resolution": c.resolution,
            "created_at": c.created_at.strftime("%Y-%m-%d") if c.created_at else "",
        }
        for c in db.query(Claim).order_by(Claim.id.desc()).limit(200).all()
    ]


@router.post("/claims")
def create_claim(body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    c = Claim(
        order_id=body.get("order_id"),
        order_no=body.get("order_no", ""),
        customer_name=body.get("customer_name", ""),
        claim_type=body.get("claim_type", "REFUND"),
        amount=float(body.get("amount", 0)),
        reason=body.get("reason", ""),
    )
    db.add(c)
    from app.services.notify import audit, notify

    audit(db, user.username, "登记售后", "CLAIM", c.order_no, f"{c.claim_type_text if hasattr(c, 'claim_type_text') else c.claim_type} {c.amount}")
    notify(db, f"售后登记：{c.order_no or '无单号'}", f"{c.customer_name} · {c.claim_type} · {c.amount}", "")
    db.commit()
    return {"id": c.id}


@router.post("/claims/{claim_id}/status")
def claim_status(claim_id: int, body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    c = db.get(Claim, claim_id)
    if not c:
        raise HTTPException(status_code=404, detail="售后记录不存在")
    c.status = body.get("status", c.status)
    if body.get("resolution"):
        c.resolution = body["resolution"]
    from app.services.notify import audit

    audit(db, user.username, "售后状态变更", "CLAIM", c.order_no, c.status)
    db.commit()
    return {"id": c.id, "status": c.status}
