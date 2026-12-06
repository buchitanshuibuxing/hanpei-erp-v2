"""报表看板：销售/利润/产品/渠道分析（数据全部来自真实单据）。

P0 性能加固：返回结构完全不变，只做三件事——
1) 列裁剪：不再构造全量 ORM 实体，只 select 聚合真正需要的列；
2) 消除 N+1：aging 预加载 shipments、health 补货改一次 GROUP BY；
3) sales 增加可选时间范围，便于大数据量时收窄扫描。
"""
from collections import defaultdict
from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.deps import cost_masked, data_scoped, get_current_user
from app.database import get_db
from app.models.crm import Lead
from app.models.customer import Customer
from app.models.order import SalesOrder, SalesOrderItem
from app.models.user import User

router = APIRouter(prefix="/api/reports", tags=["reports"])


def _parse_date(value: str | None):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


@router.get("/sales")
def sales_report(
    from_date: str | None = None,
    to_date: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = db.query(
        SalesOrder.created_at, SalesOrder.total,
        SalesOrder.received_amount, SalesOrder.buyer_name,
    )
    start, end = _parse_date(from_date), _parse_date(to_date)
    if start:
        q = q.filter(SalesOrder.created_at >= start)
    if end:
        q = q.filter(SalesOrder.created_at <= end)
    rows = q.order_by(SalesOrder.id).all()

    monthly: dict[str, dict] = defaultdict(lambda: {"count": 0, "amount": 0.0, "received": 0.0})
    top_customers: dict[str, dict] = defaultdict(lambda: {"count": 0, "amount": 0.0, "received": 0.0})
    total_amount = total_received = 0.0
    for created_at, total, received, buyer in rows:
        total, received = total or 0, received or 0
        key = created_at.strftime("%Y-%m") if created_at else "—"
        monthly[key]["count"] += 1
        monthly[key]["amount"] += total
        monthly[key]["received"] += received
        c = buyer or "—"
        top_customers[c]["count"] += 1
        top_customers[c]["amount"] += total
        top_customers[c]["received"] += received
        total_amount += total
        total_received += received
    return {
        "total_orders": len(rows),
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
    # 原实现 joinedload(order) 但循环里只用 order_id，属于纯多余 JOIN
    rows = db.query(
        SalesOrderItem.oe_no, SalesOrderItem.name_snapshot,
        SalesOrderItem.qty, SalesOrderItem.amount, SalesOrderItem.order_id,
    ).all()
    agg: dict[str, dict] = defaultdict(lambda: {"qty": 0.0, "amount": 0.0, "orders": set()})
    for oe_no, name, qty, amount, order_id in rows:
        key = f"{oe_no} {name}".strip()
        agg[key]["qty"] += qty or 0
        agg[key]["amount"] += amount or 0
        agg[key]["orders"].add(order_id)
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
    agg: dict[str, dict] = defaultdict(lambda: {"total": 0, "converted": 0, "lost": 0})
    for channel, status in db.query(Lead.channel, Lead.status).all():
        agg[channel]["total"] += 1
        if status == "CONVERTED":
            agg[channel]["converted"] += 1
        if status == "LOST":
            agg[channel]["lost"] += 1
    owners: dict[str, int] = defaultdict(int)
    for (owner,) in db.query(Customer.owner_name).filter(Customer.deleted_at.is_(None)).all():
        owners[owner or "未分配"] += 1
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
    from datetime import timedelta

    from app.models.product import Product
    from app.models.purchase import StockBalance

    cutoff = datetime.utcnow() - timedelta(days=90)
    # 流失预警：历史下过单、近 90 天无单
    lost = []
    seen: dict[str, dict] = {}
    for buyer, created_at, total in db.query(
        SalesOrder.buyer_name, SalesOrder.created_at, SalesOrder.total
    ).order_by(SalesOrder.id).all():
        key = buyer or "—"
        s = seen.setdefault(key, {"last": None, "count": 0, "total": 0.0})
        s["count"] += 1
        s["total"] += total or 0
        if created_at and (s["last"] is None or created_at > s["last"]):
            s["last"] = created_at
    for name, s in seen.items():
        if s["last"] and s["last"] < cutoff:
            lost.append({"name": name, "last_order": s["last"].strftime("%Y-%m-%d"), "count": s["count"], "total": round(s["total"], 2)})
    lost.sort(key=lambda x: -x["total"])

    # 产品毛利 TOP / FLOP：直接查订单行，不再加载全部订单实体
    prod_margin: dict[str, dict] = {}
    for oe_no, name, unit_price, cost_snapshot, amount in db.query(
        SalesOrderItem.oe_no, SalesOrderItem.name_snapshot,
        SalesOrderItem.unit_price, SalesOrderItem.cost_snapshot, SalesOrderItem.amount,
    ).all():
        if not oe_no:
            continue
        p = prod_margin.setdefault(oe_no, {"oe": oe_no, "name": name, "margin_sum": 0.0, "n": 0, "amount": 0.0})
        if unit_price and cost_snapshot is not None and cost_snapshot > 0:
            p["margin_sum"] += (unit_price - cost_snapshot) / unit_price * 100
            p["n"] += 1
        p["amount"] += amount or 0
    ranked = [dict(x, margin=round(x["margin_sum"] / x["n"], 1)) for x in prod_margin.values() if x["n"]]
    ranked.sort(key=lambda x: -x["margin"])

    # 补货建议：一次 GROUP BY 取代「每个产品查一次库存」的 N+1
    stock_by_product = dict(
        db.query(StockBalance.product_id, func.sum(StockBalance.qty))
        .group_by(StockBalance.product_id)
        .all()
    )
    replenish = []
    for pid, code, name, safety in db.query(
        Product.id, Product.code, Product.name_cn, Product.safety_qty
    ).filter(Product.deleted_at.is_(None), Product.safety_qty > 0).all():
        stock = stock_by_product.get(pid) or 0
        if stock < (safety or 0):
            replenish.append({
                "code": code, "name": name, "stock": stock,
                "safety": safety, "suggest": round(safety * 2 - stock),
            })
    return {
        "lost_customers": lost[:10],
        "top_margin": ranked[:5],
        "low_margin": list(reversed(ranked[-5:])) if len(ranked) >= 5 else [],
        "replenish": replenish[:20],
    }


@router.get("/aging")
def aging_report(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """SQL 化原型：列裁剪 + 一次 GROUP BY 取出运日，无 ORM 实体、无懒加载；返回结构不变。"""
    from datetime import date
    from datetime import datetime as _dt

    from app.models.order import Shipment

    def _as_date(v):
        if isinstance(v, _dt):
            return v.date()
        if isinstance(v, date):
            return v
        return _dt.fromisoformat(str(v)[:19]).date()

    cols = (
        SalesOrder.id, SalesOrder.order_no, SalesOrder.buyer_name,
        SalesOrder.owner_name, SalesOrder.currency, SalesOrder.total,
        SalesOrder.received_amount, SalesOrder.due_date, SalesOrder.created_at,
    )
    q = db.query(*cols).filter(SalesOrder.status != "CANCELLED")
    if data_scoped(user):
        q = q.filter(SalesOrder.owner_name == (user.name or user.username))
    raw = q.order_by(SalesOrder.id.desc()).all()

    departed = dict(
        db.query(Shipment.order_id, func.min(Shipment.created_at))
        .filter(Shipment.status.in_(("DEPARTED", "ARRIVED", "RECEIVED")))
        .group_by(Shipment.order_id)
        .all()
    )
    today = date.today()
    buckets = {k: {"count": 0, "amount": 0.0} for k in ("未到期", "0-30", "31-60", "61-90", "90+")}
    rows = []
    total_unpaid = 0.0
    for oid, order_no, buyer, owner, currency, total, received, due_date, created_at in raw:
        unpaid = round((total or 0) - (received or 0), 2)
        if unpaid <= 0.01:
            continue
        if due_date:
            basis, anchor = "到期日", due_date
        elif oid in departed:
            basis, anchor = "出运日", _as_date(departed[oid])
        else:
            basis = "下单日"
            anchor = _as_date(created_at) if created_at else today
        aging_days = max(0, (today - anchor).days)
        if due_date and today <= due_date:
            aging_days, bucket = 0, "未到期"
        elif aging_days <= 30:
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
        rows.append({
            "order_no": order_no, "buyer_name": buyer,
            "owner_name": owner or "未分配", "currency": currency,
            "unpaid": unpaid, "due_date": str(due_date) if due_date else None,
            "basis": basis,
            "aging_days": aging_days if bucket != "未到期" else max(0, (today - anchor).days if due_date else 0),
            "bucket": bucket,
        })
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
