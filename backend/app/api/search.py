"""全局搜索（命令面板数据源）：客户/订单/报价/产品/线索 分组返回。"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import cost_masked, data_scoped, get_current_user
from app.core.normalize import normalize_oe
from app.database import get_db
from app.models.crm import Lead
from app.models.customer import Customer
from app.models.order import SalesOrder
from app.models.product import Product, ProductOENumber
from app.models.quotation import Quotation
from app.models.user import User

router = APIRouter(prefix="/api/search", tags=["search"])


@router.get("/global")
def global_search(
    q: str = Query(""),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    kw = (q or "").strip()
    if not kw:
        return {"customers": [], "orders": [], "quotes": [], "products": [], "leads": []}
    like = f"%{kw}%"
    masked = data_scoped(user)
    me = user.name or user.username

    cust_q = db.query(Customer).filter(Customer.deleted_at.is_(None))
    if masked:
        cust_q = cust_q.filter(Customer.owner_name == me)
    customers = [
        {"id": c.id, "label": c.name, "sub": f"{c.country} {c.whatsapp}", "type": "customer"}
        for c in cust_q.filter((Customer.name.ilike(like)) | (Customer.whatsapp.ilike(like)) | (Customer.code.ilike(like))).limit(5)
    ]

    ord_q = db.query(SalesOrder)
    if masked:
        ord_q = ord_q.filter(SalesOrder.owner_name == me)
    orders = [
        {"id": o.id, "label": o.order_no, "sub": f"{o.buyer_name} 路 {o.status}", "type": "order"}
        for o in ord_q.filter((SalesOrder.order_no.ilike(like)) | (SalesOrder.buyer_name.ilike(like))).limit(5)
    ]

    q_q = db.query(Quotation)
    quotes = [
        {"id": s.id, "label": s.quote_no, "sub": f"{s.buyer_name} 路 {s.status}", "type": "quote"}
        for s in q_q.filter((Quotation.quote_no.ilike(like)) | (Quotation.buyer_name.ilike(like))).limit(5)
    ]

    norm = normalize_oe(kw)
    product_ids = []
    if norm:
        product_ids = [x.product_id for x in db.query(ProductOENumber).filter(ProductOENumber.oe_norm.contains(norm)).limit(8)]
    prod_q = db.query(Product).filter(Product.deleted_at.is_(None))
    if product_ids:
        products = [
            {"id": p.id, "label": f"{p.code} {p.name_cn}", "sub": f"{p.oe_numbers[0].oe_no + ' · ' if p.oe_numbers else ''}{p.name_en or ''}", "type": "product"}
            for p in prod_q.filter(Product.id.in_(product_ids)).limit(5)
        ]
    else:
        products = [
            {"id": p.id, "label": f"{p.code} {p.name_cn}", "sub": f"{p.oe_numbers[0].oe_no + ' · ' if p.oe_numbers else ''}{p.name_en or ''}", "type": "product"}
            for p in prod_q.filter((Product.name_cn.ilike(like)) | (Product.name_en.ilike(like)) | (Product.code.ilike(like))).limit(5)
        ]

    lead_q = db.query(Lead)
    if masked:
        lead_q = lead_q.filter(Lead.owner_name == me)
    leads = [
        {"id": l.id, "label": l.contact_name or l.whatsapp or l.facebook, "sub": f"{l.whatsapp} {l.customer_type}", "type": "lead"}
        for l in lead_q.filter((Lead.contact_name.ilike(like)) | (Lead.whatsapp.ilike(like)) | (Lead.interest_products.ilike(like))).limit(5)
    ]
    return {"customers": customers, "orders": orders, "quotes": quotes, "products": products, "leads": leads}
