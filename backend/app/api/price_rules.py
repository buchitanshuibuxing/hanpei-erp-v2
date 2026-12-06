"""客户规则价：轻量 Pricing Rule（客户专属优先 / 数量阶梯 / 有效期 / 币种）。

报价取价优先级：客户规则价 > 客户历史价 > 产品标准价。
跨币种规则不自动套用，只在界面展示。
"""
from datetime import date, datetime

from fastapi import APIRouter, Body, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.normalize import normalize_oe
from app.database import get_db
from app.models.price_rule import PriceRule
from app.models.user import User

router = APIRouter(prefix="/api/price-rules", tags=["price-rules"])


def _parse_date(value):
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        raise HTTPException(status_code=422, detail="日期格式应为 YYYY-MM-DD")


def _out(r: PriceRule) -> dict:
    return {
        "id": r.id,
        "name": r.name,
        "customer_id": r.customer_id,
        "product_id": r.product_id,
        "oe_norm": r.oe_norm,
        "brand_grade": r.brand_grade,
        "min_qty": r.min_qty,
        "max_qty": r.max_qty,
        "currency": r.currency,
        "price": r.price,
        "priority": r.priority,
        "valid_from": str(r.valid_from) if r.valid_from else "",
        "valid_to": str(r.valid_to) if r.valid_to else "",
        "status": r.status,
        "note": r.note,
    }


def _apply(body: dict, rule: PriceRule):
    rule.name = str(body.get("name") or rule.name or "").strip()
    if not rule.name:
        raise HTTPException(status_code=422, detail="规则名称必填")
    try:
        price = float(body.get("price") or 0)
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail="单价必须是数字")
    if price <= 0:
        raise HTTPException(status_code=422, detail="单价必须大于 0")
    rule.price = price
    rule.customer_id = body.get("customer_id") or None
    rule.product_id = body.get("product_id") or None
    rule.oe_norm = normalize_oe(body.get("oe") or body.get("oe_norm") or "")
    rule.brand_grade = str(body.get("brand_grade") or "")
    rule.min_qty = float(body.get("min_qty") or 0)
    rule.max_qty = float(body.get("max_qty") or 0)
    rule.currency = str(body.get("currency") or "").upper()
    rule.priority = int(body.get("priority") or 0)
    rule.valid_from = _parse_date(body.get("valid_from"))
    rule.valid_to = _parse_date(body.get("valid_to"))
    rule.status = str(body.get("status") or "ACTIVE")
    rule.note = str(body.get("note") or "")
    if rule.customer_id:
        rule.customer_id = int(rule.customer_id)
    if rule.product_id:
        rule.product_id = int(rule.product_id)


@router.get("")
def list_rules(
    keyword: str = "",
    status: str = "",
    page: int = 1,
    size: int = 100,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = db.query(PriceRule)
    if keyword:
        like = f"%{keyword}%"
        q = q.filter(or_(PriceRule.name.like(like), PriceRule.oe_norm.like(like)))
    if status:
        q = q.filter(PriceRule.status == status)
    rows = q.order_by(PriceRule.priority.desc(), PriceRule.id.desc()).offset(
        max(0, page - 1) * size
    ).limit(size).all()
    return [_out(r) for r in rows]


@router.post("")
def create_rule(body: dict = Body(...), db: Session = Depends(get_db),
                _: User = Depends(get_current_user)):
    rule = PriceRule(name="")
    _apply(body, rule)
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return _out(rule)


@router.put("/{rule_id}")
def update_rule(rule_id: int, body: dict = Body(...), db: Session = Depends(get_db),
                _: User = Depends(get_current_user)):
    rule = db.get(PriceRule, rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail="规则不存在")
    _apply(body, rule)
    db.commit()
    db.refresh(rule)
    return _out(rule)


@router.post("/{rule_id}/toggle")
def toggle_rule(rule_id: int, db: Session = Depends(get_db),
                _: User = Depends(get_current_user)):
    rule = db.get(PriceRule, rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail="规则不存在")
    rule.status = "INACTIVE" if rule.status == "ACTIVE" else "ACTIVE"
    db.commit()
    return _out(rule)


@router.delete("/{rule_id}")
def delete_rule(rule_id: int, db: Session = Depends(get_db),
                _: User = Depends(get_current_user)):
    rule = db.get(PriceRule, rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail="规则不存在")
    db.delete(rule)
    db.commit()
    return {"ok": True}


@router.post("/resolve")
def resolve_api(body: dict = Body(...), db: Session = Depends(get_db),
                _: User = Depends(get_current_user)):
    """供外部/调试调用：给定客户、OE、数量、币种返回命中的规则价。"""
    rule = resolve_rule(
        db,
        customer_id=int(body.get("customer_id") or 0),
        oe_norm=normalize_oe(body.get("oe") or ""),
        product_id=body.get("product_id") or None,
        qty=float(body.get("qty") or 0),
        currency=str(body.get("currency") or ""),
        brand_grade=str(body.get("brand_grade") or ""),
    )
    return {"rule": rule}


def resolve_rule(db: Session, customer_id: int, oe_norm: str,
                 product_id: int | None = None, qty: float = 0,
                 currency: str = "", brand_grade: str = "") -> dict | None:
    """取最高优先级命中规则。客户专属 > 全局；同专属层级按 priority、id 倒序。"""
    today = date.today()
    rules = (
        db.query(PriceRule)
        .filter(PriceRule.status == "ACTIVE", PriceRule.price > 0)
        .filter(or_(PriceRule.valid_from.is_(None), PriceRule.valid_from <= today))
        .filter(or_(PriceRule.valid_to.is_(None), PriceRule.valid_to >= today))
        .all()
    )
    rules.sort(key=lambda r: (0 if r.customer_id else 1, -(r.priority or 0), -r.id))
    for r in rules:
        if r.customer_id and (not customer_id or r.customer_id != customer_id):
            continue
        if r.oe_norm and r.oe_norm != oe_norm:
            continue
        if r.product_id and (not product_id or r.product_id != product_id):
            continue
        if r.brand_grade and r.brand_grade != brand_grade:
            continue
        if qty and (qty < (r.min_qty or 0) or (r.max_qty and qty > r.max_qty)):
            continue
        if r.currency and currency and r.currency.upper() != currency.upper():
            continue
        return {
            "id": r.id,
            "name": r.name,
            "price": r.price,
            "currency": r.currency or "",
            "min_qty": r.min_qty,
            "max_qty": r.max_qty,
            "priority": r.priority,
            "scope": "客户专属" if r.customer_id else "全局",
            "same_currency": (not r.currency) or (not currency)
            or r.currency.upper() == currency.upper(),
        }
    return None
