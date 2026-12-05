"""报表看板：销售/利润/产品/渠道分析（数据全部来自真实单据）。"""
from collections import defaultdict

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app.core.deps import cost_masked, data_scoped, get_current_user
from app.database import get_db
from app.models.crm import Lead
from app.models.customer import Customer
from app.models.order import SalesOrder, SalesOrderItem
from app.models.user import User

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/sales")
def sales_report(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    orders = db.query(SalesOrder).order_by(SalesOrder.id).all()
    monthly: dict[str, dict] = defaultdict(lambda: {"count": 0, "amount": 0.0, "received": 0.0})
    top_customers: dict[str, dict] = defaultdict(lambda: {"count": 0, "amount": 0.0, "received": 0.0})
    total_amount = total_received = 0.0
    for o in orders:
        key = o.created_at.strftime("%Y-%m") if o.created_at else "—"
        monthly[key]["count"] += 1
        monthly[key]["amount"] += o.total or 0
        monthly[key]["received"] += o.received_amount or 0
        c = o.buyer_name or "—"
        top_customers[c]["count"] += 1
        top_customers[c]["amount"] += o.total or 0
        top_customers[c]["received"] += o.received_amount or 0
        total_amount += o.total or 0
        total_received += o.received_amount or 0
    return {
        "total_orders": len(orders),
        "total_amount": round(total_amount, 2),
        "total_received": round(total_received, 2),
        "outstanding": round(total_amount - total_received, 2),
        "monthly": [
            {"month": k, **{kk: round(vv, 2) if isinstance(vv, float) else vv for kk, vv in v.items()}}
            for k, v in sorted(monthly.items())
        ],
        "top_customers": [
            {"customer": k, **{kk: round(vv, 2) if isinstance(vv, float) else vv for kk, vv in v.items()}}
            for k, v in sorted(top_customers.items(), key=lambda x: -x[1]["amount"])[:10]
        ],
    }


@router.get("/products")
def products_report(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = (
        db.query(SalesOrderItem)
        .options(joinedload(SalesOrderItem.order))
        .all()
    )
    agg: dict[str, dict] = defaultdict(lambda: {"qty": 0.0, "amount": 0.0, "orders": set()})
    for i in rows:
        key = f"{i.oe_no} {i.name_snapshot}".strip()
        agg[key]["qty"] += i.qty or 0
        agg[key]["amount"] += i.amount or 0
        agg[key]["orders"].add(i.order_id)
    out = sorted(
        (
            {
                "item": k,
                "qty": round(v["qty"], 1),
                "amount": round(v["amount"], 2),
                "orders": len(v["orders"]),
            }
            for k, v in agg.items()
        ),
        key=lambda x: -x["amount"],
    )[:20]
    return {"top_products": out}


@router.get("/channels")
def channels_report(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    leads = db.query(Lead).all()
    agg: dict[str, dict] = defaultdict(lambda: {"total": 0, "converted": 0, "lost": 0})
    for l in leads:
        agg[l.channel]["total"] += 1
        if l.status == "CONVERTED":
            agg[l.channel]["converted"] += 1
        if l.status == "LOST":
            agg[l.channel]["lost"] += 1
    owners: dict[str, int] = defaultdict(int)
    for c in db.query(Customer).filter(Customer.deleted_at.is_(None)).all():
        owners[c.owner_name or "未分配"] += 1
    return {
        "channels": [
            {
                "channel": k,
                "total": v["total"],
                "converted": v["converted"],
                "rate": round(v["converted"] / v["total"] * 100, 1) if v["total"] else 0,
            }
            for k, v in sorted(agg.items(), key=lambda x: -x[1]["total"])
        ],
        "owners": dict(owners),
    }


@router.get("/health")
def health(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """经营健康：客户流失预警 / 产品毛利 TOP-FLOP / 补货建议。"""
    from datetime import datetime, timedelta

    from app.models.product import Product

    cutoff = datetime.utcnow() - timedelta(days=90)
    # 流失预警：历史下过单、近 90 天无单
    lost = []
    seen: dict[str, dict] = {}
    for o in db.query(SalesOrder).order_by(SalesOrder.id).all():
        key = o.buyer_name or "—"
        s = seen.setdefault(key, {"last": None, "count": 0, "total": 0.0})
        s["count"] += 1
        s["total"] += o.total or 0
        if o.created_at and (s["last"] is None or o.created_at > s["last"]):
            s["last"] = o.created_at
    for name, s in seen.items():
        if s["last"] and s["last"] < cutoff:
            lost.append({"name": name, "last_order": s["last"].strftime("%Y-%m-%d"), "count": s["count"], "total": round(s["total"], 2)})
    lost.sort(key=lambda x: -x["total"])

    # 产品毛利 TOP / FLOP（按订单行毛利率）
    prod_margin: dict[str, dict] = {}
    for o in db.query(SalesOrder).options(joinedload(SalesOrder.items)).all():
        for i in o.items:
            if not i.oe_no:
                continue
            p = prod_margin.setdefault(i.oe_no, {"oe": i.oe_no, "name": i.name_snapshot, "margin_sum": 0.0, "n": 0, "amount": 0.0})
            if i.unit_price and i.cost_snapshot is not None and i.cost_snapshot > 0:
                p["margin_sum"] += (i.unit_price - i.cost_snapshot) / i.unit_price * 100
                p["n"] += 1
            p["amount"] += i.amount or 0
    ranked = [dict(x, margin=round(x["margin_sum"] / x["n"], 1)) for x in prod_margin.values() if x["n"]]
    ranked.sort(key=lambda x: -x["margin"])

    # 补货建议：低于安全库存 → 建议补到 2 倍安全线
    from app.models.purchase import StockBalance

    replenish = []
    for p in db.query(Product).filter(Product.deleted_at.is_(None), Product.safety_qty > 0).all():
        stock = sum(b.qty or 0 for b in db.query(StockBalance).filter(StockBalance.product_id == p.id).all())
        if stock < (p.safety_qty or 0):
            replenish.append({
                "code": p.code, "name": p.name_cn, "stock": stock,
                "safety": p.safety_qty, "suggest": round(p.safety_qty * 2 - stock),
            })
    return {
        "lost_customers": lost[:10],
        "top_margin": ranked[:5],
        "low_margin": list(reversed(ranked[-5:])) if len(ranked) >= 5 else [],
        "replenish": replenish[:20],
    }


@router.get("/aging")
def aging_report(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """应收账龄分析：起算日=应收到期日（提单日+客户账期）；无到期日按出运日/下单日兜底并标注口径。"""
    from datetime import date

    q = db.query(SalesOrder).filter(SalesOrder.status != "CANCELLED")
    if data_scoped(user):
        q = q.filter(SalesOrder.owner_name == (user.name or user.username))
    today = date.today()
    buckets = {k: {"count": 0, "amount": 0.0} for k in ("未到期", "0-30", "31-60", "61-90", "90+")}
    rows = []
    total_unpaid = 0.0
    for o in q.order_by(SalesOrder.id.desc()).all():
        unpaid = round((o.total or 0) - (o.received_amount or 0), 2)
        if unpaid <= 0.01:
            continue
        if o.due_date:
            basis = "到期日"
            anchor = o.due_date
        else:
            departed = [s.created_at.date() for s in (o.shipments or []) if s.status in ("DEPARTED", "ARRIVED", "RECEIVED") and s.created_at]
            if departed:
                basis = "出运日"
                anchor = min(departed)
            else:
                basis = "下单日"
                anchor = o.created_at.date() if o.created_at else today
        aging_days = max(0, (today - anchor).days) if o.due_date else max(0, (today - anchor).days)
        if o.due_date and today <= o.due_date:
            aging_days = 0
            bucket = "未到期"
        else:
            if aging_days <= 30:
                bucket = "0-30"
            elif aging_days <= 60:
                bucket = "31-60"
            elif aging_days < 90:
                bucket = "61-90"
            else:
                bucket = "90+"
            if aging_days == 0:
                bucket = "未到期"
        buckets[bucket]["count"] += 1
        buckets[bucket]["amount"] = round(buckets[bucket]["amount"] + unpaid, 2)
        total_unpaid += unpaid
        rows.append(
            {
                "order_no": o.order_no,
                "buyer_name": o.buyer_name,
                "owner_name": o.owner_name or "未分配",
                "currency": o.currency,
                "unpaid": unpaid,
                "due_date": str(o.due_date) if o.due_date else None,
                "basis": basis,
                "aging_days": aging_days if bucket != "未到期" else max(0, (today - anchor).days if o.due_date else 0),
                "bucket": bucket,
            }
        )
    return {"rows": rows, "buckets": buckets, "total_unpaid": round(total_unpaid, 2)}


@router.get("/profits")
def profits_report(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    orders = (
        db.query(SalesOrder)
        .options(joinedload(SalesOrder.items))
        .order_by(SalesOrder.id.desc())
        .all()
    )
    masked = cost_masked(user)
    rows = []
    total_revenue = total_cost = total_profit = 0.0
    for o in orders:
        cost = sum((i.qty or 0) * (i.cost_snapshot or 0) for i in o.items)
        revenue = o.total or 0
        profit = revenue - cost if cost else None
        fees = (o.shipping_cost or 0) + (o.other_cost or 0)
        rows.append(
            {
                "order_no": o.order_no,
                "buyer_name": o.buyer_name,
                "revenue": round(revenue, 2),
                "cost": None if masked else round(cost, 2),
                "shipping_cost": None if masked else round(fees, 2),
                "profit": None if masked else (round(profit, 2) if profit is not None else None),
                "net_profit": None if masked or profit is None else round(profit - fees, 2),
                "margin": None if masked else (round(profit / revenue * 100, 2) if profit is not None and revenue else None),
                "currency": o.currency,
            }
        )
        total_revenue += revenue
        total_cost += cost
        if profit is not None:
            total_profit += profit
    return {
        "rows": rows[:30],
        "total_revenue": round(total_revenue, 2),
        "total_cost": None if masked else round(total_cost, 2),
        "total_profit": None if masked else round(total_profit, 2),
    }
