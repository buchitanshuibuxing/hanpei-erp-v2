"""CRM 接口：客户详情（联系人/跟进/报价历史）、线索池、商机管道、客户交接。"""
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.core.deps import cost_masked, data_scoped, get_current_user
from app.database import get_db
from app.models.crm import Contact, FollowUp, Lead
from app.models.customer import Customer
from app.models.quotation import Quotation
from app.models.order import SalesOrder
from app.models.user import User

router = APIRouter(prefix="/api/crm", tags=["crm"])


@router.get("/overview")
def overview(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """商机管道与线索概览。"""
    quotes_total = db.query(Quotation).count()
    quotes_sent = db.query(Quotation).filter(Quotation.status == "SENT").count()
    orders_total = db.query(SalesOrder).count()
    orders_won = db.query(SalesOrder).filter(SalesOrder.status == "CLOSED").count()
    lead_stats = dict(
        db.query(Lead.status, func.count(Lead.id)).group_by(Lead.status).all()
    )
    todo = (
        db.query(FollowUp)
        .filter(FollowUp.next_follow_at != None, FollowUp.next_follow_at <= date.today())  # noqa: E711
        .order_by(FollowUp.next_follow_at)
        .limit(10)
        .all()
    )
    return {
        "funnel": {
            "inquiry": quotes_total,
            "quoted": quotes_total,
            "talking": quotes_sent,
            "won": orders_total,
            "closed": orders_won,
        },
        "lead_stats": lead_stats,
        "followup_todos": [
            {
                "id": f.id,
                "customer_id": f.customer_id,
                "lead_id": f.lead_id,
                "content": f.content,
                "next_follow_at": str(f.next_follow_at),
                "user_name": f.user_name,
            }
            for f in todo
        ],
    }


@router.get("/customers")
def list_customers(keyword: str = "", db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(Customer).filter(Customer.deleted_at.is_(None))
    if data_scoped(user):
        q = q.filter(Customer.owner_name == (user.name or user.username))
    if keyword:
        kw = f"%{keyword}%"
        q = q.filter(
            or_(
                Customer.name.ilike(kw),
                Customer.name_ar.ilike(kw),
                Customer.country.ilike(kw),
                Customer.whatsapp.ilike(kw),
            )
        )
    rows = q.order_by(Customer.id.desc()).limit(200).all()
    out = []
    for c in rows:
        follow_count = db.query(FollowUp).filter(FollowUp.customer_id == c.id).count()
        contact_count = db.query(Contact).filter(Contact.customer_id == c.id).count()
        last_follow = (
            db.query(FollowUp)
            .filter(FollowUp.customer_id == c.id)
            .order_by(FollowUp.id.desc())
            .first()
        )
        quote_count = db.query(Quotation).filter(Quotation.customer_id == c.id).count()
        out.append(
            {
                "id": c.id,
                "name": c.name,
                "name_ar": c.name_ar,
                "country": c.country,
                "city": c.city,
                "whatsapp": c.whatsapp,
                "phone": c.phone,
                "email": c.email,
                "owner_name": c.owner_name,
                "status": c.status,
                "follow_count": follow_count,
                "contact_count": contact_count,
                "quote_count": quote_count,
                "last_follow": str(last_follow.created_at.date()) if last_follow and last_follow.created_at else "",
            }
        )
    return out


@router.get("/customers/{customer_id}/timeline")
def customer_timeline(customer_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """客户 360 时间线：跟进/邮件/订单/收款 聚合，倒序。"""
    c = db.get(Customer, customer_id)
    if not c:
        raise HTTPException(status_code=404, detail="客户不存在")
    if data_scoped(user) and c.owner_name and c.owner_name != (user.name or user.username):
        raise HTTPException(status_code=403, detail="鏃犳潈鏌ョ湅浠栦汉瀹㈡埛")
    events = []
    from app.models.mail import MailMessage
    from app.models.order import Payment, SalesOrder

    for f in db.query(FollowUp).filter(FollowUp.customer_id == customer_id).all():
        events.append({
            "time": f.created_at.isoformat() if f.created_at else "",
            "type": "FOLLOW",
            "title": f"跟进（{f.ftype}）",
            "detail": f.content,
            "user": f.user_name,
        })
    for m in db.query(MailMessage).filter(MailMessage.customer_id == customer_id).all():
        events.append({
            "time": m.created_at.isoformat() if m.created_at else "",
            "type": "MAIL",
            "title": f"邮件{'发出' if m.direction == 'OUT' else '收到'}：{m.subject}",
            "detail": m.body_text[:120],
            "user": "",
        })
    for o in db.query(SalesOrder).filter(SalesOrder.customer_id == customer_id).all():
        events.append({
            "time": o.created_at.isoformat() if o.created_at else "",
            "type": "ORDER",
            "title": f"订单 {o.order_no}（{o.currency} {o.total:,.2f}）",
            "detail": f"状态 {o.status}",
            "user": o.owner_name,
        })
        for p in o.payments:
            events.append({
                "time": p.created_at.isoformat() if p.created_at else "",
                "type": "PAYMENT",
            "title": f"收款 {p.currency} {p.amount:,.2f}（{p.stage}）",
                "detail": f"订单 {o.order_no} · {p.method}",
                "user": "",
            })
    events.sort(key=lambda x: x["time"], reverse=True)
    return {"events": events[:100]}
@router.get("/customers/{customer_id}")
def customer_detail(customer_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    c = db.get(Customer, customer_id)
    if not c:
        raise HTTPException(status_code=404, detail="客户不存在")
    if data_scoped(user) and c.owner_name and c.owner_name != (user.name or user.username):
        raise HTTPException(status_code=403, detail="鏃犳潈鏌ョ湅浠栦汉瀹㈡埛")
    contacts = db.query(Contact).filter(Contact.customer_id == customer_id).all()
    followups = (
        db.query(FollowUp)
        .filter(FollowUp.customer_id == customer_id)
        .order_by(FollowUp.id.desc())
        .limit(50)
        .all()
    )
    quotes = (
        db.query(Quotation)
        .options(joinedload(Quotation.items))
        .filter(Quotation.customer_id == customer_id)
        .order_by(Quotation.id.desc())
        .limit(20)
        .all()
    )
    from app.models.mail import MailMessage

    mails = (
        db.query(MailMessage)
        .filter(MailMessage.customer_id == customer_id)
        .order_by(MailMessage.id.desc())
        .limit(20)
        .all()
    )
    return {
        "customer": {
            "id": c.id,
            "name": c.name,
            "name_ar": c.name_ar,
            "country": c.country,
            "city": c.city,
            "address": c.address,
            "whatsapp": c.whatsapp,
            "phone": c.phone,
            "email": c.email,
            "currency": c.currency,
            "owner_name": c.owner_name,
            "payment_policy": c.payment_policy,
            "credit_limit": c.credit_limit,
            "credit_days": getattr(c, "credit_days", 0) or 0,
            "status": c.status,
            "remark": c.remark,
        },
        "contacts": [
            {
                "id": x.id,
                "name": x.name,
                "title": x.title,
                "phone": x.phone,
                "whatsapp": x.whatsapp,
                "email": x.email,
                "is_primary": x.is_primary,
            }
            for x in contacts
        ],
        "followups": [
            {
                "id": f.id,
                "ftype": f.ftype,
                "content": f.content,
                "user_name": f.user_name,
                "next_follow_at": str(f.next_follow_at) if f.next_follow_at else "",
                "created_at": f.created_at.isoformat() if f.created_at else "",
            }
            for f in followups
        ],
        "mails": [
            {
                "id": m.id,
                "direction": m.direction,
                "subject": m.subject,
                "from_addr": m.from_addr,
                "to_addr": m.to_addr,
                "created_at": m.created_at.isoformat() if m.created_at else "",
            }
            for m in mails
        ],
        "quotes": [
            {
                "id": q.id,
                "quote_no": q.quote_no,
                "total": q.total,
                "currency": q.currency,
                "status": q.status,
                "created_at": q.created_at.isoformat() if q.created_at else "",
            }
            for q in quotes
        ],
    }


@router.post("/customers/{customer_id}/contacts")
def add_contact(customer_id: int, body: dict, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    x = Contact(customer_id=customer_id, **{k: body.get(k, "") for k in ("name", "title", "phone", "whatsapp", "email")})
    x.is_primary = bool(body.get("is_primary"))
    db.add(x)
    db.commit()
    return {"id": x.id}


@router.delete("/contacts/{contact_id}")
def delete_contact(contact_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    x = db.get(Contact, contact_id)
    if x:
        db.delete(x)
        db.commit()
    return {"ok": True}


@router.post("/customers/{customer_id}/followups")
def add_followup(customer_id: int, body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    f = FollowUp(
        customer_id=customer_id,
        user_name=user.name or user.username,
        ftype=body.get("ftype", "WHATSAPP"),
        content=body.get("content", ""),
        next_follow_at=date.fromisoformat(body["next_follow_at"]) if body.get("next_follow_at") else None,
    )
    db.add(f)
    db.commit()
    return {"id": f.id}


@router.post("/customers/{customer_id}/transfer")
def transfer_customer(customer_id: int, body: dict, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """客户交接：一键转给其他业务员，跟进/报价历史全保留。"""
    c = db.get(Customer, customer_id)
    if not c:
        raise HTTPException(status_code=404, detail="客户不存在")
    old = c.owner_name or "未分配"
    c.owner_name = body.get("owner_name", "")
    db.add(
        FollowUp(
            customer_id=customer_id,
            user_name="绯荤粺",
            ftype="MEETING",
        content=f"客户交接：{old} → {c.owner_name}（历史记录保留）",
        )
    )
    db.commit()
    return {"ok": True, "owner_name": c.owner_name}


# ---------------- 绾跨储 ----------------
@router.get("/leads")
def list_leads(status: str = "", db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(Lead)
    if data_scoped(user):
        q = q.filter(Lead.owner_name == (user.name or user.username))
    if status:
        q = q.filter(Lead.status == status)
    return [
        {
            "id": l.id,
            "channel": l.channel,
            "channel_ref": l.channel_ref,
            "contact_name": l.contact_name,
            "company": l.company,
            "whatsapp": l.whatsapp,
            "phone": l.phone,
            "facebook": l.facebook,
            "email": l.email,
            "country": l.country,
            "customer_type": l.customer_type,
            "interest_products": l.interest_products,
            "owner_name": l.owner_name,
            "status": l.status,
            "score": l.score,
            "note": l.note,
            "created_at": l.created_at.isoformat() if l.created_at else "",
        }
        for l in q.order_by(Lead.id.desc()).limit(200).all()
    ]


@router.post("/leads")
def create_lead(body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    l = Lead(
        channel=body.get("channel", "WHATSAPP"),
        channel_ref=body.get("channel_ref", ""),
        contact_name=body.get("contact_name", ""),
        company=body.get("company", ""),
        phone=body.get("phone", ""),
        whatsapp=body.get("whatsapp", ""),
        facebook=body.get("facebook", ""),
        email=body.get("email", ""),
        country=body.get("country", ""),
        customer_type=body.get("customer_type", "UNKNOWN"),
        interest_products=body.get("interest_products", ""),
        owner_name=body.get("owner_name", user.name or user.username),
        score=int(body.get("score", 0)),
        note=body.get("note", ""),
    )
    db.add(l)
    from app.services.notify import audit

    audit(db, user.username, "閲囬泦瀹㈡埛淇℃伅", "LEAD", l.contact_name or l.whatsapp or l.facebook, l.customer_type)
    db.commit()
    return {"id": l.id}


@router.post("/leads/batch")
def create_leads_batch(body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """批量采集客户画像（一行一个：姓名/WhatsApp/Facebook/类型/意向产品）。"""
    items = body.get("items") or []
    created = 0
    for it in items:
        if not (it.get("whatsapp") or it.get("facebook") or it.get("contact_name")):
            continue
        db.add(
            Lead(
                channel=it.get("channel", "MANUAL"),
                contact_name=it.get("contact_name", ""),
                company=it.get("company", ""),
                phone=it.get("phone", ""),
                whatsapp=it.get("whatsapp", ""),
                facebook=it.get("facebook", ""),
                country=it.get("country", ""),
                customer_type=it.get("customer_type", "UNKNOWN"),
                interest_products=it.get("interest_products", ""),
                owner_name=it.get("owner_name", user.name or user.username),
                note=it.get("note", ""),
            )
        )
        created += 1
    from app.services.notify import audit

    audit(db, user.username, "批量采集客户", "LEAD", "", f"{created} 条")
    db.commit()
    return {"created": created}


@router.put("/leads/{lead_id}")
def update_lead(lead_id: int, body: dict, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """编辑客户画像（WhatsApp/Facebook/类型/意向产品等）。"""
    l = db.get(Lead, lead_id)
    if not l:
        raise HTTPException(status_code=404, detail="线索不存在")
    for k in ("contact_name", "company", "phone", "whatsapp", "facebook", "email", "country",
              "customer_type", "interest_products", "owner_name", "note", "status", "channel"):
        if k in body:
            setattr(l, k, body[k])
    if "score" in body:
        l.score = int(body["score"])
    db.commit()
    return {"id": l.id}


@router.post("/leads/{lead_id}/status")
def lead_status(lead_id: int, body: dict, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    l = db.get(Lead, lead_id)
    if not l:
        raise HTTPException(status_code=404, detail="线索不存在")
    l.status = body.get("status", l.status)
    db.commit()
    return {"id": l.id, "status": l.status}


@router.post("/leads/{lead_id}/convert")
def convert_lead(lead_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """线索转客户（转报价在报价编辑选客户即可）。"""
    l = db.get(Lead, lead_id)
    if not l:
        raise HTTPException(status_code=404, detail="线索不存在")
    import time

    c = Customer(
        code=f"C-{int(time.time()) % 10000000}",
        name=l.contact_name or l.whatsapp or "未命名客户",
        country=l.country,
        phone=l.phone,
        whatsapp=l.whatsapp,
        email=l.email,
        owner_name=l.owner_name,
        remark=f"由线索转入（渠道：{l.channel} {l.channel_ref}）",
    )
    db.add(c)
    db.flush()
    l.status = "CONVERTED"
    l.converted_customer_id = c.id
    db.add(
        FollowUp(
            customer_id=c.id,
            user_name="绯荤粺",
            ftype="MEETING",
        content=f"线索转客户（渠道：{l.channel} {l.channel_ref}）",
        )
    )
    db.commit()
    return {"customer_id": c.id, "name": c.name}
