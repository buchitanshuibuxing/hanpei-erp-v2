from app.core.numbering import next_no
"""报价接口：询价匹配 → 报价 CRUD → 发送打点 → QT PDF 导出。"""
from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.core.deps import cost_masked, data_scoped, get_current_user
from app.database import get_db
from app.models.customer import BankAccount, Customer
from app.models.quotation import Quotation, QuotationItem
from app.models.user import User
from app.schemas.quotation import (
    MatchRequest,
    QuoteCreate,
    QuoteOut,
)
from app.services.inquiry_match import match_lines, match_workbook
from app.services.quote_pdf import build_quote_pdf, build_quote_pdf_ar

router = APIRouter(prefix="/api/quotations", tags=["quotations"])


def _company_dict(db) -> dict:
    from app.services.company import company_info

    return company_info(db)


def _next_quote_no(db: Session) -> str:
    """P2：改用 sequences 的 version CAS 取号，避免并发撞号/删除后复用号。"""
    return next_no(db, "QUOTATION")


def _recalc(q: Quotation):
    for idx, item in enumerate(q.items, start=1):
        item.line_no = idx
        item.amount = round((item.qty or 0) * (item.unit_price or 0), 2)
    q.subtotal = round(sum(i.amount for i in q.items), 2)
    q.total = round(q.subtotal - q.subtotal * (q.discount_pct or 0) / 100, 2)


def _check_discount_approval(db: Session, q: Quotation, user: User):
    """折扣超阈值 → 自动进待审批并通知；恢复草稿后方可发送。"""
    from app.models.finance import Setting
    from app.services.notify import audit, notify

    row = db.query(Setting).filter(Setting.key == "discount_approve_pct").first()
    limit = float(row.value) if row and row.value else 5.0
    if (q.discount_pct or 0) > limit and q.status not in ("PENDING_APPROVAL", "CONFIRMED", "CONVERTED"):
        q.status = "PENDING_APPROVAL"
        audit(db, user.username, "鎶ヤ环杩涘叆瀹℃壒", "QUOTATION", q.quote_no, f"鎶樻墸 {q.discount_pct}% 瓒呴檺 {limit}%")
        notify(db, f"报价 {q.quote_no} 待审批", f"折扣 {q.discount_pct}% 超过 {limit}% 阈值，请主管审批", "")


def _fill_buyer_from_customer(q: Quotation, db: Session):
    if q.customer_id and not q.buyer_name:
        cust = db.get(Customer, q.customer_id)
        if cust:
            q.buyer_name = cust.name
            q.buyer_name_ar = cust.name_ar
            q.buyer_contact = cust.contact_name
            q.buyer_phone = cust.phone or cust.whatsapp
            q.buyer_address = f"{cust.address}, {cust.city}, {cust.country}".strip(", ")


@router.post("/match")
def match_inquiry(
    body: MatchRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """粘贴 OE 号匹配（换行/空格/逗号由前端拆分后传入）。"""
    rows = match_lines(db, [line.model_dump() for line in body.lines])
    matched = sum(1 for r in rows if r["match_status"] == "MATCHED")
    substituted = sum(1 for r in rows if r["match_status"] == "SUBSTITUTED")
    return {
        "total": len(rows),
        "matched": matched,
        "substituted": substituted,
        "unmatched": len(rows) - matched - substituted,
        "rows": rows,
    }


@router.post("/match-file")
def match_inquiry_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """客户询价 Excel 自动匹配（OE/数量/品名列自动识别）。"""
    rows = match_workbook(db, file.file)
    matched = sum(1 for r in rows if r["match_status"] == "MATCHED")
    substituted = sum(1 for r in rows if r["match_status"] == "SUBSTITUTED")
    return {
        "total": len(rows),
        "matched": matched,
        "substituted": substituted,
        "unmatched": len(rows) - matched - substituted,
        "rows": rows,
    }


@router.get("", response_model=list[QuoteOut])
def list_quotes(
    keyword: str = "",
    status: str = "",
    page: int = 1,
    size: int = 20,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = db.query(Quotation).options(joinedload(Quotation.items))
    if data_scoped(user):
        # 数据权限：业务员看自己创建的报价 或 自己名下客户的报价
        from app.models.customer import Customer

        owned = db.query(Customer.id).filter(Customer.owner_name == (user.name or user.username))
        q = q.filter(
            or_(Quotation.created_by == user.id, Quotation.customer_id.in_(owned))
        )
    if keyword:
        kw = f"%{keyword}%"
        q = q.filter(or_(Quotation.quote_no.ilike(kw), Quotation.buyer_name.ilike(kw)))
    if status:
        q = q.filter(Quotation.status == status)
    rows = q.order_by(Quotation.id.desc()).offset((page - 1) * size).limit(size).all()
    if cost_masked(user):
        for r in rows:
            for i in r.items:
                i.cost_snapshot = 0
    return rows


@router.post("", response_model=QuoteOut)
def create_quote(
    body: QuoteCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    data = body.model_dump(exclude={"items"})
    q = Quotation(**data)
    q.quote_no = _next_quote_no(db)
    q.status = "DRAFT"
    q.created_by = user.id
    if not q.valid_until:
        q.valid_until = date.today() + timedelta(days=10)
    db.add(q)
    db.flush()
    for idx, item in enumerate(body.items, start=1):
        db.add(
            QuotationItem(
                quotation_id=q.id,
                line_no=idx,
                product_id=item.product_id,
                oe_no=item.oe_no,
                name_snapshot=item.name_snapshot,
                package_snapshot=item.package_snapshot,
                unit=item.unit,
                qty=item.qty,
                unit_price=item.unit_price,
                cost_snapshot=item.cost_snapshot,
                match_status=item.match_status,
            )
        )
    db.flush()
    _fill_buyer_from_customer(q, db)
    _recalc(q)
    _check_discount_approval(db, q, user)
    db.commit()
    db.refresh(q)
    return q


@router.get("/price-memory")
def price_memory(
    customer_id: int,
    oe: str = "",
    product_id: int | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """客户价格记忆：该客户历史报价中同 OE/产品的最近价格（新报价自动带出）。"""
    from app.core.normalize import normalize_oe

    oe_norm = normalize_oe(oe) if oe else ""
    qs = (
        db.query(Quotation)
        .filter(Quotation.customer_id == customer_id)
        .order_by(Quotation.id.desc())
        .limit(100)
        .all()
    )
    history = []
    for q in qs:
        for it in q.items:
            hit = (oe_norm and it.oe_no and normalize_oe(it.oe_no) == oe_norm) or (
                product_id and it.product_id == product_id
            )
            if hit and it.unit_price:
                history.append(
                    {
                        "price": it.unit_price,
                        "currency": q.currency,
                        "quote_no": q.quote_no,
                        "date": q.created_at.strftime("%Y-%m-%d") if q.created_at else "",
                        "qty": it.qty,
                    }
                )
        if len(history) >= 5:
            break
    return {"last": history[0] if history else None, "history": history[:5]}


@router.get("/{quote_id}", response_model=QuoteOut)
def get_quote(
    quote_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = (
        db.query(Quotation)
        .options(joinedload(Quotation.items))
        .filter(Quotation.id == quote_id)
        .first()
    )
    if not q:
        raise HTTPException(status_code=404, detail="报价单不存在")
    if cost_masked(user):
        for i in q.items:
            i.cost_snapshot = 0
    return q


@router.put("/{quote_id}", response_model=QuoteOut)
def update_quote(
    quote_id: int,
    body: QuoteCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = (
        db.query(Quotation)
        .options(joinedload(Quotation.items))
        .filter(Quotation.id == quote_id)
        .first()
    )
    if not q:
        raise HTTPException(status_code=404, detail="报价单不存在")
    for k, v in body.model_dump(exclude={"items"}).items():
        setattr(q, k, v)
    q.items.clear()
    db.flush()
    for idx, item in enumerate(body.items, start=1):
        db.add(
            QuotationItem(
                quotation_id=q.id,
                line_no=idx,
                product_id=item.product_id,
                oe_no=item.oe_no,
                name_snapshot=item.name_snapshot,
                package_snapshot=item.package_snapshot,
                unit=item.unit,
                qty=item.qty,
                unit_price=item.unit_price,
                cost_snapshot=item.cost_snapshot,
                match_status=item.match_status,
            )
        )
    db.flush()
    _fill_buyer_from_customer(q, db)
    _recalc(q)
    _check_discount_approval(db, q, user)
    db.commit()
    db.refresh(q)
    return q


@router.post("/{quote_id}/duplicate", response_model=QuoteOut)
def duplicate_quote(
    quote_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """复制报价（砍价来回/翻单场景）：全部明细复制为新草稿。"""
    q = (
        db.query(Quotation)
        .options(joinedload(Quotation.items))
        .filter(Quotation.id == quote_id)
        .first()
    )
    if not q:
        raise HTTPException(status_code=404, detail="报价单不存在")
    from app.api.quotations import _next_quote_no

    nq = Quotation(
        quote_no=_next_quote_no(db),
        customer_id=q.customer_id,
        buyer_name=q.buyer_name,
        buyer_name_ar=q.buyer_name_ar,
        buyer_contact=q.buyer_contact,
        buyer_phone=q.buyer_phone,
        buyer_address=q.buyer_address,
        currency=q.currency,
        exchange_rate=q.exchange_rate,
        trade_terms=q.trade_terms,
        loading_port=q.loading_port,
        destination=q.destination,
        delivery_days=q.delivery_days,
        payment_terms=q.payment_terms,
        bank_account_id=q.bank_account_id,
        discount_pct=q.discount_pct,
        footer_note=q.footer_note,
        parent_quotation_id=q.id,
        created_by=user.id,
    )
    db.add(nq)
    db.flush()
    for idx, it in enumerate(q.items, start=1):
        nq.items.append(
            QuotationItem(
                line_no=idx,
                product_id=it.product_id,
                oe_no=it.oe_no,
                name_snapshot=it.name_snapshot,
                package_snapshot=it.package_snapshot,
                unit=it.unit,
                qty=it.qty,
                unit_price=it.unit_price,
                cost_snapshot=it.cost_snapshot,
                match_status=it.match_status,
            )
        )
    _recalc(nq)
    from app.services.notify import audit

    audit(db, user.username, "澶嶅埗鎶ヤ环", "QUOTATION", nq.quote_no, f"鏉ユ簮 {q.quote_no}")
    db.commit()
    db.refresh(nq)
    return nq
@router.post("/{quote_id}/submit-approval", response_model=QuoteOut)
def submit_approval(
    quote_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """手动提交审批（低毛利/特批场景）。"""
    q = db.get(Quotation, quote_id)
    if not q:
        raise HTTPException(status_code=404, detail="报价单不存在")
    q.status = "PENDING_APPROVAL"
    from app.services.notify import audit, notify

    audit(db, user.username, "鎶ヤ环鎻愪氦瀹℃壒", "QUOTATION", q.quote_no, "鎵嬪姩鎻愪氦")
    notify(db, f"报价 {q.quote_no} 待审批", f"{q.buyer_name} · 折扣 {q.discount_pct}% · 请主管审批", "")
    db.commit()
    db.refresh(q)
    return q


@router.post("/{quote_id}/approve", response_model=QuoteOut)
def approve_quote(
    quote_id: int,
    body: dict,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """审批报价：approve 回到草稿（可发送），reject 标记拒绝。"""
    q = db.get(Quotation, quote_id)
    if not q:
        raise HTTPException(status_code=404, detail="报价单不存在")
    from app.services.notify import audit

    if body.get("action") == "reject":
        q.status = "REJECTED"
    else:
        q.status = "DRAFT"
    audit(db, user.username, f"鎶ヤ环{'鎷掔粷' if body.get('action') == 'reject' else '鎵瑰噯'}", "QUOTATION", q.quote_no, f"鎶樻墸 {q.discount_pct}%")
    db.commit()
    db.refresh(q)
    return q


@router.post("/{quote_id}/send", response_model=QuoteOut)
def send_quote(
    quote_id: int,
    channel: str = "WHATSAPP",
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """发送打点：记录渠道与时间，驱动有效期倒计时与超期回访。"""
    q = db.get(Quotation, quote_id)
    if not q:
        raise HTTPException(status_code=404, detail="报价单不存在")
    if q.status == "PENDING_APPROVAL":
        raise HTTPException(status_code=400, detail="报价待审批，请先完成审批再发送")
    q.status = "SENT"
    q.sent_at = datetime.utcnow()
    q.sent_channel = channel
    from app.services.notify import audit

    audit(db, user.username, "发送报价", "QUOTATION", q.quote_no, f"渠道：{channel}")
    db.commit()
    db.refresh(q)
    return q


@router.get("/{quote_id}/pdf")
def export_pdf(
    quote_id: int,
    lang: str = "en",
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = (
        db.query(Quotation)
        .options(joinedload(Quotation.items))
        .filter(Quotation.id == quote_id)
        .first()
    )
    if not q:
        raise HTTPException(status_code=404, detail="报价单不存在")
    bank = db.get(BankAccount, q.bank_account_id) if q.bank_account_id else None
    company = _company_dict(db)
    if lang == "ar":
        pdf = build_quote_pdf_ar(q, list(q.items), company, bank)
    else:
        pdf = build_quote_pdf(q, list(q.items), company, bank)
    filename = f"{q.quote_no}.pdf"
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
