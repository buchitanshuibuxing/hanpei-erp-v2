from app.core.numbering import next_no
"""订单接口：创建/转订单/状态机/分批出运/收款登记/PI 导出。"""
from datetime import date, datetime
from types import SimpleNamespace

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from app.core.uploads import validate_upload
from fastapi.responses import Response
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.core.deps import cost_masked, data_scoped, get_current_user
from app.core.normalize import normalize_oe
from app.database import get_db
from app.models.customer import BankAccount
from app.models.order import (
    ORDER_FLOW,
    OrderStatusLog,
    Payment,
    SalesOrder,
    SalesOrderItem,
    Shipment,
    ShipmentCarton,
    ShipmentItem,
)
from app.models.product import Product, ProductOENumber
from app.models.quotation import Quotation
from app.models.user import User
from app.services.pl_pdf import build_pl_pdf, parse_domestic_pl
from app.services.quote_pdf import build_quote_pdf
from app.services.notify import audit, notify

router = APIRouter(prefix="/api", tags=["orders"])

STATUS_TEXT = {
    "PENDING_DEPOSIT": "寰呮敹瀹氶噾",
    "PREPARING": "备货中",
    "PENDING_BALANCE": "待收尾款",
    "READY_SHIP": "待出运",
    "PARTIAL_SHIPPED": "閮ㄥ垎鍑鸿繍",
    "SHIPPED": "已出运",
    "COLLECTING": "代收回款",
    "CLOSED": "已结案",
    "CANCELLED": "已取消",
}


def _owner_for(db: Session, customer_id, user) -> str:
    """写入状态流转日志。"""
    if customer_id:
        from app.models.customer import Customer

        c = db.get(Customer, customer_id)
        if c and c.owner_name:
            return c.owner_name
    return user.name or user.username


def _next_order_no(db: Session) -> str:
    """P2：改用 sequences 的 version CAS 取号，避免并发撞号/删除后复用号。"""
    return next_no(db, "ORDER")


def _recalc(o: SalesOrder):
    for idx, item in enumerate(o.items, start=1):
        item.line_no = idx
        item.amount = round((item.qty or 0) * (item.unit_price or 0), 2)
    o.subtotal = round(sum(i.amount for i in o.items), 2)
    o.total = round(o.subtotal - o.subtotal * (o.discount_pct or 0) / 100, 2)
    o.received_amount = round(sum((p.amount or 0) for p in o.payments), 2)


def _log(db: Session, o: SalesOrder, frm: str, to: str, trigger: str, note: str, user_id: int | None):
    db.add(
        OrderStatusLog(
            order_id=o.id, from_status=frm, to_status=to,
            trigger=trigger, note=note, operator_id=user_id,
        )
    )


def _set_status(db: Session, o: SalesOrder, to: str, trigger: str, note: str, user_id: int | None):
    if o.status != to:
        _log(db, o, o.status, to, trigger, note, user_id)
        o.status = to


def _items_from_payload(o: SalesOrder, items: list[dict]):
    o.items.clear()
    for idx, it in enumerate(items, start=1):
        if not (it.get("oe_no") or it.get("name_snapshot")):
            continue
        o.items.append(
            SalesOrderItem(
                line_no=idx,
                product_id=it.get("product_id"),
                oe_no=it.get("oe_no", ""),
                name_snapshot=it.get("name_snapshot", ""),
                package_snapshot=it.get("package_snapshot", ""),
                unit=it.get("unit", "pcs"),
                qty=it.get("qty", 0),
                unit_price=it.get("unit_price", 0),
                cost_snapshot=it.get("cost_snapshot", 0),
            )
        )


@router.get("/orders")
def list_orders(
    keyword: str = "",
    status: str = "",
    owner: str = "",
    page: int = 1,
    size: int = 50,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = (
        db.query(SalesOrder)
        .options(
            joinedload(SalesOrder.items),
            joinedload(SalesOrder.shipments).joinedload(Shipment.items),
            joinedload(SalesOrder.payments),
        )
    )
    if data_scoped(user):
        # 数据权限：业务员只看自己的订单
        q = q.filter(SalesOrder.owner_name == (user.name or user.username))
    if owner:
        q = q.filter(SalesOrder.owner_name == owner)
    if keyword:
        kw = f"%{keyword}%"
        q = q.filter(or_(SalesOrder.order_no.ilike(kw), SalesOrder.buyer_name.ilike(kw)))
    if status:
        q = q.filter(SalesOrder.status == status)
    orders = q.order_by(SalesOrder.id.desc()).offset((page - 1) * size).limit(size).all()
    out = [_order_out(o) for o in orders]
    if cost_masked(user):
        for row in out:
            for i in row["items"]:
                i["cost_snapshot"] = 0
    for row in out:
        row["credit_exceeded"] = _credit_flag(db, db.get(SalesOrder, row["id"]))
    return out


def _order_out(o: SalesOrder) -> dict:
    batch_total = len(o.shipments)
    shipped = sum(
        1 for s in o.shipments if s.status in ("DEPARTED", "ARRIVED", "RECEIVED")
    )
    return {
        "id": o.id,
        "order_no": o.order_no,
        "customer_id": o.customer_id,
        "buyer_name": o.buyer_name,
        "buyer_name_ar": o.buyer_name_ar,
        "buyer_contact": o.buyer_contact,
        "buyer_phone": o.buyer_phone,
        "buyer_address": o.buyer_address,
        "currency": o.currency,
        "exchange_rate": o.exchange_rate,
        "trade_terms": o.trade_terms,
        "loading_port": o.loading_port,
        "destination": o.destination,
        "delivery_days": o.delivery_days,
        "delivery_date": str(o.delivery_date) if o.delivery_date else None,
        "due_date": str(o.due_date) if o.due_date else None,
        "payment_terms": o.payment_terms,
        "bank_account_id": o.bank_account_id,
        "discount_pct": o.discount_pct,
        "subtotal": o.subtotal,
        "total": o.total,
        "received_amount": o.received_amount,
        "status": o.status,
        "status_text": STATUS_TEXT.get(o.status, o.status),
        "is_sample": o.is_sample,
        "sample_free": o.sample_free,
        "owner_name": o.owner_name,
        "shipping_cost": o.shipping_cost or 0,
        "other_cost": o.other_cost or 0,
        "commission_paid_at": o.commission_paid_at.isoformat() if o.commission_paid_at else "",
        "customer_confirmed_at": o.customer_confirmed_at.isoformat() if o.customer_confirmed_at else "",
        "remark": o.remark,
        "batch_total": batch_total,
        "batch_shipped": shipped,
        "created_at": o.created_at.isoformat() if o.created_at else None,
        "items": [
            {
                "id": i.id,
                "line_no": i.line_no,
                "product_id": i.product_id,
                "oe_no": i.oe_no,
                "name_snapshot": i.name_snapshot,
                "package_snapshot": i.package_snapshot,
                "unit": i.unit,
                "qty": i.qty,
                "qty_shipped": i.qty_shipped,
                "unit_price": i.unit_price,
                "amount": i.amount,
                "cost_snapshot": i.cost_snapshot,
            }
            for i in o.items
        ],
        "shipments": [
            {
                "id": s.id,
                "shipment_no": s.shipment_no,
                "batch_seq": s.batch_seq,
                "status": s.status,
                "etd": str(s.etd) if s.etd else None,
                "eta": str(s.eta) if s.eta else None,
                "bl_no": s.bl_no,
                "forwarder": s.forwarder,
                "total_ctn": s.total_ctn,
                "total_weight": s.total_weight,
                "total_cbm": s.total_cbm,
                "collection_flag": s.collection_flag,
                "amount": round(sum(i.amount for i in s.items), 2),
                "cartons": [
                    {
                        "ctn_no": c.ctn_no,
                        "length": c.length,
                        "width": c.width,
                        "height": c.height,
                        "weight": c.weight,
                        "note": c.note,
                    }
                    for c in s.cartons
                ],
                "items": [
                    {
                        "id": i.id,
                        "order_item_id": i.order_item_id,
                        "product_id": i.product_id,
                        "oe_no": i.oe_no,
                        "name_snapshot": i.name_snapshot,
                        "name_en": i.name_en,
                        "unit": i.unit,
                        "qty": i.qty,
                        "ctn_no": i.ctn_no,
                        "amount": i.amount,
                    }
                    for i in s.items
                ],
            }
            for s in o.shipments
        ],
        "payments": [
            {
                "id": p.id,
                "stage": p.stage,
                "method": p.method,
                "amount": p.amount,
                "fee_amount": p.fee_amount,
                "currency": p.currency,
                "water_bill_no": p.water_bill_no,
                "forwarder": p.forwarder,
                "received_at": str(p.received_at) if p.received_at else None,
                "note": p.note,
            }
            for p in o.payments
        ],
    }


@router.post("/orders")
def create_order(body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    o = SalesOrder(
        order_no=_next_order_no(db),
        customer_id=body.get("customer_id"),
        buyer_name=body.get("buyer_name", ""),
        buyer_name_ar=body.get("buyer_name_ar", ""),
        buyer_contact=body.get("buyer_contact", ""),
        buyer_phone=body.get("buyer_phone", ""),
        buyer_address=body.get("buyer_address", ""),
        currency=body.get("currency", "USD"),
        exchange_rate=body.get("exchange_rate", 1),
        trade_terms=body.get("trade_terms", "FOB"),
        loading_port=body.get("loading_port", "China, Guangzhou"),
        destination=body.get("destination", ""),
        delivery_days=body.get("delivery_days", 30),
        payment_terms=body.get("payment_terms", []),
        bank_account_id=body.get("bank_account_id"),
        discount_pct=body.get("discount_pct", 0),
        is_sample=bool(body.get("is_sample")),
        sample_free=bool(body.get("sample_free")),
        owner_name=body.get("owner_name") or _owner_for(db, body.get("customer_id"), user),
        created_by=user.id,
    )
    db.add(o)
    db.flush()
    _items_from_payload(o, body.get("items", []))
    _recalc(o)
    _set_status(db, o, "PENDING_DEPOSIT", "SYSTEM", "订单创建", user.id)
    if _credit_flag(db, o):
        audit(db, user.username, "订单超信用额度", "ORDER", o.order_no, f"客户 {o.buyer_name}")
        notify(db, f"订单 {o.order_no} 超信用额度", f"{o.buyer_name} · 需主管审批放行", "")
    db.commit()
    return _order_out(db.get(SalesOrder, o.id))


@router.post("/orders/from-quote/{quote_id}")
def order_from_quote(
    quote_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """报价一键转订单（快照复制，报价标记 CONVERTED）。"""
    q = (
        db.query(Quotation)
        .options(joinedload(Quotation.items))
        .filter(Quotation.id == quote_id)
        .first()
    )
    if not q:
        raise HTTPException(status_code=404, detail="订单不存在")
    o = SalesOrder(
        order_no=_next_order_no(db),
        quotation_id=q.id,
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
        owner_name=_owner_for(db, q.customer_id, user),
        created_by=user.id,
    )
    db.add(o)
    db.flush()
    _items_from_payload(
        o,
        [
            {
                "product_id": i.product_id,
                "oe_no": i.oe_no,
                "name_snapshot": i.name_snapshot,
                "package_snapshot": i.package_snapshot,
                "unit": i.unit,
                "qty": i.qty,
                "unit_price": i.unit_price,
                "cost_snapshot": i.cost_snapshot,
            }
            for i in q.items
        ],
    )
    _recalc(o)
    q.status = "CONVERTED"
    _set_status(db, o, "PENDING_DEPOSIT", "SYSTEM", f"由报价 {q.quote_no} 转入", user.id)
    audit(db, user.username, "报价转订单", "ORDER", o.order_no, f"来源报价 {q.quote_no}")
    if _credit_flag(db, o):
        audit(db, user.username, "订单超信用额度", "ORDER", o.order_no, f"客户 {o.buyer_name}")
        notify(db, f"订单 {o.order_no} 超信用额度", f"{o.buyer_name} · {o.currency} {o.total:,.2f} · 需主管审批放行", "")
    notify(db, f"新订单 {o.order_no}", f"{o.buyer_name} · {o.currency} {o.total:,.2f} · 待收定金", user.username)
    db.commit()
    return _order_out(db.get(SalesOrder, o.id))


def _credit_flag(db: Session, o: SalesOrder) -> bool:
    """超信用额度标记：客户信用额度>0 且（本单+未收余额）超过额度。"""
    if not o.customer_id:
        return False
    from app.models.customer import Customer

    c = db.get(Customer, o.customer_id)
    if not c or not (c.credit_limit or 0):
        return False
    outstanding = sum(
        (x.total or 0) - (x.received_amount or 0)
        for x in db.query(SalesOrder).filter(
            SalesOrder.customer_id == o.customer_id,
            SalesOrder.id != o.id,
            SalesOrder.status.notin_(["CLOSED", "CANCELLED"]),
        )
    )
    return (outstanding + (o.total or 0)) > c.credit_limit


@router.post("/orders/{order_id}/approve-credit")
def approve_credit(
    order_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """超信用额度订单放行（主管审批）。"""
    o = db.get(SalesOrder, order_id)
    if not o:
        raise HTTPException(status_code=404, detail="订单不存在")
    _log(db, o, o.status, o.status, "MANUAL", "超信用额度订单放行", user.id)
    from app.services.notify import audit, notify

    audit(db, user.username, "信用额度放行", "ORDER", o.order_no, f"客户 {o.buyer_name}")
    notify(db, f"订单 {o.order_no} 信用额度已放行", f"{o.buyer_name} · {o.currency} {o.total:,.2f} · 批准人：{user.username}")
    db.commit()
    return {"ok": True}


@router.post("/orders/import-opening")
def import_opening_orders(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """未结订单期初导入：列支持 订单号/客户/金额/币种/已收/交期/状态/业务员。"""
    validate_upload(file)
    from datetime import date as _date

    from openpyxl import load_workbook

    if not (file.filename or "").lower().endswith((".xlsx", ".xlsm")):
        raise HTTPException(status_code=400, detail="仅支持 .xlsx 文件")
    wb = load_workbook(file.file, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    rows_iter = ws.iter_rows(values_only=True)
    header = next(rows_iter, None)
    if not header:
        raise HTTPException(status_code=400, detail="表格为空")
    aliases = {
        "order_no": {"订单号", "单号", "order", "order no"},
        "buyer_name": {"客户", "客户名称", "buyer", "customer"},
        "total": {"金额", "总额", "amount", "total"},
        "currency": {"币种", "currency"},
        "received": {"已收", "已收款", "回款", "received"},
        "delivery_date": {"交期", "交货日期", "delivery"},
        "status": {"状态", "status"},
        "owner_name": {"业务员", "归属", "owner"},
    }
    colmap = {}
    for idx, h in enumerate(header):
        key = str(h or "").strip().lower().replace("\n", " ")
        for target, names in aliases.items():
            if key in names and target not in colmap:
                colmap[target] = idx
    if "buyer_name" not in colmap and "order_no" not in colmap:
        raise HTTPException(status_code=400, detail="未识别到 订单号/客户 列")
    status_map = {
        "待收定金": "PENDING_DEPOSIT", "备货中": "PREPARING", "待收尾款": "PENDING_BALANCE",
        "待出运": "READY_SHIP", "部分出运": "PARTIAL_SHIPPED", "已出运": "SHIPPED",
        "代收回款": "COLLECTING", "已结案": "CLOSED",
    }
    created = skipped = 0
    for row_no, row in enumerate(rows_iter, start=2):
        def cell(k):
            i = colmap.get(k)
            if i is None or i >= len(row):
                return None
            v = row[i]
            return v.strip() if isinstance(v, str) else v

        buyer = cell("buyer_name")
        total = cell("total")
        if not buyer or total in (None, ""):
            skipped += 1
            continue
        order_no = str(cell("order_no") or "") or _next_order_no(db)
        status_text = str(cell("status") or "")
        status = status_map.get(status_text, "PENDING_DEPOSIT")
        o = SalesOrder(
            order_no=order_no,
            buyer_name=str(buyer),
            currency=str(cell("currency") or "USD"),
            total=float(total),
            subtotal=float(total),
            received_amount=float(cell("received") or 0),
            status=status,
            owner_name=str(cell("owner_name") or ""),
            delivery_date=(
                _date.fromisoformat(str(cell("delivery_date")))
                if cell("delivery_date") not in (None, "")
                else None
            ),
            created_by=user.id,
            remark="期初导入（未结订单）",
        )
        db.add(o)
        db.flush()
        o.items.append(
            SalesOrderItem(
                line_no=1,
                name_snapshot="期初结转（无明细）",
                unit="pcs",
                qty=1,
                unit_price=float(total),
                amount=float(total),
            )
        )
        created += 1
    from app.services.notify import audit

    audit(db, user.username, "未结订单期初导入", "ORDER", file.filename, f"新增 {created} 跳过 {skipped}")
    db.commit()
    return {"created": created, "skipped": skipped}


@router.post("/shipments/loading-calc")
def loading_calc(body: dict, _: User = Depends(get_current_user)):
    """装柜自动计算：输入箱规×箱数 → 体积/重量/柜型建议/装载率。"""
    l = float(body.get("carton_l") or 0)
    w = float(body.get("carton_w") or 0)
    h = float(body.get("carton_h") or 0)
    cw = float(body.get("carton_weight") or 0)
    n = int(body.get("carton_count") or 0)
    cbm_each = round(l * w * h, 4)
    total_cbm = round(cbm_each * n, 3)
    total_weight = round(cw * n, 2)
    # 常用柜型（可用容积/载重，保守值）
    containers = [("20GP", 28.0, 22000), ("40GP", 58.0, 26000), ("40HQ", 68.0, 26000)]
    suggestions = []
    for name, vol, payload in containers:
        fit_vol = int(vol // cbm_each) if cbm_each > 0 else 0
        fit_w = int(payload // cw) if cw > 0 else 0
        fit = min(fit_vol, fit_w, n) if n else min(fit_vol, fit_w)
        suggestions.append({
            "container": name,
            "fit_cartons": fit,
            "need": (n + fit - 1) // fit if fit and n else 0,
            "utilization": round(total_cbm / vol * 100, 1) if vol else 0,
        })
    best = next((x for x in suggestions if x["need"] == 1), suggestions[0])
    return {
        "cbm_each": cbm_each,
        "total_cbm": total_cbm,
        "total_weight": total_weight,
        "suggestion": f"{best['need']}脳{best['container']}",
        "details": suggestions,
    }


@router.post("/shipments/{shipment_id}/mark")
def shipping_mark(
    shipment_id: int,
    body: dict | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """唛头生成：收货人/订单/批次/箱号/港口/MARK 文本。"""
    s = (
        db.query(Shipment)
        .options(joinedload(Shipment.order), joinedload(Shipment.cartons))
        .filter(Shipment.id == shipment_id)
        .first()
    )
    if not s:
        raise HTTPException(status_code=404, detail="批次不存在")
    o = s.order
    ctn_count = s.total_ctn or len(s.cartons) or 1
    lines = [
        f"CONSIGNEE: {o.buyer_name}",
        f"ORDER NO.: {o.order_no}",
        f"BATCH: {s.batch_seq}",
        f"C/NO.: 1-{ctn_count}",
        f"PORT: {o.loading_port} -> {o.destination}",
        "MADE IN CHINA",
    ]
    if body and body.get("extra"):
        lines.insert(-1, str(body["extra"]))
    return {"mark": "\n".join(lines)}


@router.put("/orders/{order_id}")
def update_order(
    order_id: int,
    body: dict,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """订单变更（留痕）：交期/运费/其他费用/备注/明细数量与单价，自动重算金额并记录差异。"""
    o = (
        db.query(SalesOrder)
        .options(joinedload(SalesOrder.items))
        .filter(SalesOrder.id == order_id)
        .first()
    )
    if not o:
        raise HTTPException(status_code=404, detail="订单不存在")
    if o.status in ("CLOSED", "CANCELLED"):
        raise HTTPException(status_code=400, detail="已结案/已取消订单不能修改")
    changes = []
    for k in ("shipping_cost", "other_cost", "remark"):
        if k in body and body[k] is not None:
            old = getattr(o, k)
            new = body[k] if k == "remark" else float(body[k])
            if str(old) != str(new):
                changes.append(f"{k}: {old} → {new}")
                setattr(o, k, new)
    if "delivery_date" in body:
        from datetime import date as _date

        old = str(o.delivery_date or "")
        new = str(body["delivery_date"] or "")
        if old != new:
            changes.append(f"交期: {old or '—'} → {new or '—'}")
            o.delivery_date = _date.fromisoformat(new) if new else None
    if "due_date" in body:
        from datetime import date as _date2

        old = str(o.due_date or "")
        new = str(body["due_date"] or "")
        if old != new:
            changes.append(f"到期日: {old or '—'} → {new or '—'}")
            o.due_date = _date2.fromisoformat(new) if new else None
    for it in body.get("items") or []:
        oi = next((x for x in o.items if x.id == it.get("id")), None)
        if not oi:
            continue
        if "qty" in it and float(it["qty"]) != (oi.qty or 0):
            changes.append(f"{oi.oe_no or oi.name_snapshot} 数量: {oi.qty} → {it['qty']}")
            oi.qty = float(it["qty"])
        if "unit_price" in it and float(it["unit_price"]) != (oi.unit_price or 0):
            changes.append(f"{oi.oe_no or oi.name_snapshot} 单价: {oi.unit_price} → {it['unit_price']}")
            oi.unit_price = float(it["unit_price"])
        oi.amount = round((oi.qty or 0) * (oi.unit_price or 0), 2)
    if body.get("items") or any(k in body for k in ("shipping_cost", "other_cost")):
        o.subtotal = round(sum(i.amount for i in o.items), 2)
        o.total = round(o.subtotal - o.subtotal * (o.discount_pct or 0) / 100, 2)
    if changes:
        _log(db, o, o.status, o.status, "MANUAL", "订单变更：" + "；".join(changes)[:500], user.id)
        from app.services.notify import audit
        audit(db, user.username, "订单变更", "ORDER", o.order_no, "；".join(changes)[:300])
        audit(db, user.username, "订单变更", "ORDER", o.order_no, "；".join(changes)[:300])
    db.commit()
    return _order_out(db.get(SalesOrder, order_id))


@router.post("/orders/{order_id}/cancel")
def cancel_order(
    order_id: int,
    body: dict | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """取消订单：未出运前可取消（已出运请走退货/索赔流程）。"""
    o = db.get(SalesOrder, order_id)
    if not o:
        raise HTTPException(status_code=404, detail="订单不存在")
    if o.status in ("CLOSED", "CANCELLED"):
        raise HTTPException(status_code=400, detail="订单已结案或已取消")
    shipped = any((s.status or "PLANNED") not in ("PLANNED", "BOOKING") for s in o.shipments)
    if shipped:
        raise HTTPException(status_code=400, detail="订单已有批次出运，不能直接取消（请走退货/索赔流程）")
    o.status = "CANCELLED"
    _log(db, o, o.status, "CANCELLED", "MANUAL", (body or {}).get("reason", "订单取消"), user.id)
    from app.services.notify import audit

    audit(db, user.username, "取消订单", "ORDER", o.order_no, (body or {}).get("reason", ""))
    db.commit()
    return {"id": o.id, "status": o.status}


@router.get("/orders/{order_id}")
def get_order(
    order_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    o = (
        db.query(SalesOrder)
        .options(
            joinedload(SalesOrder.items),
            joinedload(SalesOrder.shipments).joinedload(Shipment.items),
            joinedload(SalesOrder.payments),
        )
        .filter(SalesOrder.id == order_id)
        .first()
    )
    if not o:
        raise HTTPException(status_code=404, detail="订单不存在")
    if data_scoped(user) and o.owner_name and o.owner_name != (user.name or user.username):
        raise HTTPException(status_code=403, detail="无权查看他人订单")
    out = _order_out(o)
    out["credit_exceeded"] = _credit_flag(db, o)
    logs = (
        db.query(OrderStatusLog)
        .filter(OrderStatusLog.order_id == order_id)
        .order_by(OrderStatusLog.id.desc())
        .limit(20)
        .all()
    )
    out["logs"] = [
        {
            "from": lg.from_status,
            "to": lg.to_status,
            "trigger": lg.trigger,
            "note": lg.note,
            "at": lg.created_at.isoformat() if lg.created_at else "",
        }
        for lg in logs
    ]
    return out


@router.post("/orders/{order_id}/advance")
def advance_order(
    order_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """手动推进到下一状态（收款/出运事件也会自动推进）。"""
    o = db.get(SalesOrder, order_id)
    if not o:
        raise HTTPException(status_code=404, detail="订单不存在")
    if o.status in ("CLOSED", "CANCELLED"):
        raise HTTPException(status_code=400, detail="订单已结案/已取消")
    idx = ORDER_FLOW.index(o.status) if o.status in ORDER_FLOW else 0
    nxt = ORDER_FLOW[min(idx + 1, len(ORDER_FLOW) - 1)]
    _set_status(db, o, nxt, "MANUAL", "鎵嬪姩鎺ㄨ繘", user.id)
    db.commit()
    return _order_out(db.get(SalesOrder, order_id))


@router.post("/orders/{order_id}/payments")
def register_payment(
    order_id: int,
    body: dict,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """登记收款（定金/尾款/货代代收），自动驱动订单状态。"""
    o = db.get(SalesOrder, order_id)
    if not o:
        raise HTTPException(status_code=404, detail="订单不存在")
    p = Payment(
        order_id=o.id,
        stage=body.get("stage", "BALANCE"),
        method=body.get("method", "TT"),
        amount=body.get("amount", 0),
        fee_amount=body.get("fee_amount", 0),
        currency=body.get("currency", o.currency),
        water_bill_no=body.get("water_bill_no", ""),
        forwarder=body.get("forwarder", ""),
        received_at=body.get("received_at") or date.today(),
        note=body.get("note", ""),
        created_by=user.id,
    )
    o.payments.append(p)
    db.flush()
    _recalc(o)
    # 收款驱动状态：收定金→备货中；收尾款→待出运；代收回款→已结案
    if p.stage == "DEPOSIT" and o.status == "PENDING_DEPOSIT":
        _set_status(db, o, "PREPARING", "PAYMENT", f"鏀跺埌瀹氶噾 {p.amount}", user.id)
    elif p.stage == "BALANCE" and o.status in ("PENDING_DEPOSIT", "PREPARING", "PENDING_BALANCE"):
        _set_status(db, o, "READY_SHIP", "PAYMENT", f"收到尾款 {p.amount}", user.id)
    elif p.stage == "COLLECTION":
        _set_status(db, o, "CLOSED", "PAYMENT", f"代收回款到账 {p.amount}", user.id)
    if o.sample_free and o.status != "CLOSED":
        _set_status(db, o, "CLOSED", "SYSTEM", "样品单免收款结案", user.id)
    audit(db, user.username, "登记收款", "PAYMENT", o.order_no, f"{p.stage} {p.currency} {p.amount}")
    notify(db, f"收款到账 {o.order_no}", f"{p.stage} {p.currency} {p.amount:,.2f} · 当前状态：{STATUS_TEXT.get(o.status)}", user.username)
    db.commit()
    return _order_out(db.get(SalesOrder, order_id))


@router.post("/orders/{order_id}/shipments")
def create_batch(
    order_id: int,
    body: dict,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """新增出运批次：items=[{order_item_id, qty, ctn_no}]。"""
    o = (
        db.query(SalesOrder)
        .options(joinedload(SalesOrder.items), joinedload(SalesOrder.shipments))
        .filter(SalesOrder.id == order_id)
        .first()
    )
    if not o:
        raise HTTPException(status_code=404, detail="订单不存在")
    seq = len(o.shipments) + 1
    s = Shipment(
        order_id=o.id,
        batch_seq=seq,
        shipment_no=f"{o.order_no}-B{seq}",
        status="PLANNED",
        collection_flag=bool(body.get("collection_flag")),
        remark=body.get("remark", ""),
    )
    o.shipments.append(s)
    db.flush()
    item_map = {i.id: i for i in o.items}
    for it in body.get("items", []):
        oi = item_map.get(it.get("order_item_id"))
        if not oi:
            continue
        qty = float(it.get("qty", 0))
        oi.qty_shipped = (oi.qty_shipped or 0) + qty
        db.add(
            ShipmentItem(
                shipment_id=s.id,
                order_item_id=oi.id,
                product_id=oi.product_id,
                oe_no=oi.oe_no,
                name_snapshot=oi.name_snapshot,
                name_en=oi.name_snapshot,
                unit=oi.unit,
                qty=qty,
                ctn_no=str(it.get("ctn_no", "")),
                amount=round(qty * (oi.unit_price or 0), 2),
            )
        )
    # 分箱明细 + 箱规：有分箱则按箱汇总，否则取显式箱规
    cartons = body.get("cartons") or []
    for c in cartons:
        s.cartons.append(
            ShipmentCarton(
                ctn_no=str(c.get("ctn_no", "")),
                length=c.get("length"),
                width=c.get("width"),
                height=c.get("height"),
                weight=c.get("weight"),
                note=c.get("note", ""),
            )
        )
    if cartons:
        s.total_ctn = len(cartons)
        s.total_weight = round(sum(float(c.get("weight") or 0) for c in cartons), 2)
        s.total_cbm = round(
            sum(float(c.get("length") or 0) * float(c.get("width") or 0) * float(c.get("height") or 0) for c in cartons), 3
        )
    else:
        if body.get("total_ctn") is not None:
            s.total_ctn = body["total_ctn"]
        if body.get("total_weight") is not None:
            s.total_weight = body["total_weight"]
        if body.get("total_cbm") is not None:
            s.total_cbm = body["total_cbm"]
    _set_status(db, o, "PREPARING" if o.status == "PENDING_DEPOSIT" else o.status, "SHIPMENT", f"新增第 {seq} 批出运", user.id)
    db.commit()
    return _order_out(db.get(SalesOrder, order_id))


@router.put("/shipments/{shipment_id}")
def update_batch(
    shipment_id: int,
    body: dict,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """更新批次（状态推进/提单/ETD/ETA/货代/箱数体积重量）。"""
    s = (
        db.query(Shipment)
        .options(joinedload(Shipment.order).joinedload(SalesOrder.shipments))
        .filter(Shipment.id == shipment_id)
        .first()
    )
    if not s:
        raise HTTPException(status_code=404, detail="批次不存在")
    for k in ("status", "bl_no", "forwarder", "remark"):
        if k in body:
            setattr(s, k, body[k])
    for k in ("etd", "eta"):
        if body.get(k):
            setattr(s, k, date.fromisoformat(body[k]))
    for k in ("total_ctn", "total_weight", "total_cbm"):
        if body.get(k) is not None:
            setattr(s, k, body[k])
    if "collection_flag" in body:
        s.collection_flag = bool(body["collection_flag"])
    # 批次到港/签收联动订单状态
    o = s.order
    if s.status in ("DEPARTED", "ARRIVED", "RECEIVED") and not o.due_date:
        # 账龄起算日：提单/出运当日 + 客户账期天数（0=无账期，出运日起算）
        from datetime import timedelta

        from app.models.customer import Customer

        cust = db.get(Customer, o.customer_id) if o.customer_id else None
        credit_days = int(cust.credit_days or 0) if cust else 0
        o.due_date = date.today() + timedelta(days=credit_days)
    batch_total = len(o.shipments)
    shipped = sum(1 for x in o.shipments if x.status in ("DEPARTED", "ARRIVED", "RECEIVED"))
    if shipped and o.status in ("READY_SHIP", "PENDING_BALANCE", "PREPARING"):
        _set_status(db, o, "PARTIAL_SHIPPED" if shipped < batch_total else "SHIPPED", "SHIPMENT", f"批次 {s.shipment_no} {s.status}", user.id)
    if s.status == "RECEIVED" and all(x.status == "RECEIVED" for x in o.shipments):
        _set_status(db, o, "COLLECTING" if any(x.collection_flag for x in o.shipments) else o.status, "SHIPMENT", "货代代收回款中", user.id)
    db.commit()
    return _order_out(db.get(SalesOrder, o.id))


@router.get("/orders/{order_id}/pi")
def export_pi(
    order_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """订单 PI 导出（与报价单同一 QT 模板——已确认 PI 与报价单同模板）。"""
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
    from app.services.company import company_info

    company = company_info(db)
    pdf = build_quote_pdf(q, list(o.items), company, bank)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{o.order_no}.pdf"'},
    )


def _pl_payload_from_batch(s: Shipment) -> dict:
    o = s.order
    return {
        "pl_no": f"PL-{s.shipment_no}",
        "buyer_name": o.buyer_name,
        "buyer_contact": o.buyer_contact or o.buyer_phone,
        "buyer_address": o.buyer_address,
        "items": [
            {
                "no": i + 1,
                "name_en": it.name_en or it.name_snapshot,
                "oe_no": it.oe_no,
                "qty": it.qty,
                "ctn_no": it.ctn_no or str(s.total_ctn or 1),
            }
            for i, it in enumerate(s.items)
        ],
        "ctn": s.total_ctn or len(s.cartons) or 1,
        "length": None,
        "width": None,
        "height": None,
        "cbm": s.total_cbm,
        "weight": s.total_weight,
        "cartons": [
            {
                "ctn_no": c.ctn_no,
                "length": c.length,
                "width": c.width,
                "height": c.height,
                "weight": c.weight,
                "note": c.note,
            }
            for c in s.cartons
        ],
    }


def _save_pl(shipment_no: str, pdf_bytes: bytes) -> str:
    import os

    d = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "pl")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, f"{shipment_no}.pdf")
    with open(path, "wb") as f:
        f.write(pdf_bytes)
    return path


@router.get("/shipments/{shipment_id}/pl-pdf")
@router.post("/shipments/{shipment_id}/pl-pdf")
def export_pl(
    shipment_id: int,
    body: dict | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """客户版装箱单：GET 优先返回已生成/已导入版本；POST 重新生成（可带箱规）并覆盖保存。"""
    import os

    from fastapi.responses import FileResponse

    s = (
        db.query(Shipment)
        .options(joinedload(Shipment.order), joinedload(Shipment.items))
        .filter(Shipment.id == shipment_id)
        .first()
    )
    if not s:
        raise HTTPException(status_code=404, detail="批次不存在")
    if not body and s.pl_file_path and os.path.exists(s.pl_file_path):
        return FileResponse(
            s.pl_file_path,
            media_type="application/pdf",
            filename=f"{s.shipment_no}.pdf",
        )
    data = _pl_payload_from_batch(s)
    if body:
        for k in ("ctn", "length", "width", "height", "cbm", "weight", "footer_note", "pl_no"):
            if body.get(k) is not None:
                data[k] = body[k]
    if data.get("length") and not data.get("cbm"):
        data["cbm"] = round(data["length"] * data["width"] * data["height"], 3)
    from app.services.company import company_info

    company = company_info(db)
    data.setdefault("date", datetime.now().strftime("%b %d, %Y"))
    pdf = build_pl_pdf(data, company)
    s.pl_file_path = _save_pl(s.shipment_no, pdf)
    db.commit()
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{data["pl_no"]}.pdf"'},
    )


def _match_pl_rows(db: Session, parsed_items: list[dict]) -> list[dict]:
    """国内装箱单行 → 产品库英文名匹配（OE 规范化）。"""
    oe_map: dict[str, str] = {}
    for p in db.query(Product).filter(Product.deleted_at.is_(None)).all():
        for link in db.query(ProductOENumber).filter(ProductOENumber.product_id == p.id):
            oe_map[link.oe_norm] = p.name_en or p.name_cn
    rows = []
    for i, it in enumerate(parsed_items, start=1):
        norm = normalize_oe(it["oe_no"])
        rows.append(
            {
                "no": i,
                "name_cn": it["name_cn"],
                "name_en": oe_map.get(norm, ""),
                "matched": norm in oe_map,
                "oe_no": it["oe_no"],
                "qty": it["qty"],
            }
        )
    return rows


@router.post("/shipments/{shipment_id}/pl-parse")
def pl_parse(
    shipment_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """国内装箱单解析预览（不落库）：返回行内容 + 产品库匹配结果 + 整票箱规，供确认后再导入。"""
    validate_upload(file)
    s = db.get(Shipment, shipment_id)
    if not s:
        raise HTTPException(status_code=404, detail="批次不存在")
    parsed = parse_domestic_pl(file.file)
    rows = _match_pl_rows(db, parsed["items"])
    return {
        "items": rows,
        "ctn": parsed["ctn"],
        "length": parsed["length"],
        "width": parsed["width"],
        "height": parsed["height"],
        "cbm": parsed["cbm"],
        "weight": parsed["weight"],
        "total_qty": sum(r["qty"] for r in rows),
    }


@router.post("/shipments/{shipment_id}/pl-import")
def pl_import(
    shipment_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """导入国内装箱单 Excel → 自动匹配产品库英文名 → 生成客户版装箱单 PDF。"""
    validate_upload(file)
    s = (
        db.query(Shipment)
        .options(joinedload(Shipment.order), joinedload(Shipment.items))
        .filter(Shipment.id == shipment_id)
        .first()
    )
    if not s:
        raise HTTPException(status_code=404, detail="批次不存在")
    parsed = parse_domestic_pl(file.file)
    rows = _match_pl_rows(db, parsed["items"])
    items = [
        {
            "no": r["no"],
            "name_en": r["name_en"] or r["name_cn"],
            "oe_no": r["oe_no"],
            "qty": r["qty"],
            "ctn_no": str(parsed["ctn"] or 1),
        }
        for r in rows
    ]
    o = s.order
    data = {
        "pl_no": f"PL-{s.shipment_no}",
        "buyer_name": o.buyer_name,
        "buyer_contact": o.buyer_contact or o.buyer_phone,
        "buyer_address": o.buyer_address,
        "items": items,
        "ctn": parsed["ctn"] or 1,
        "length": parsed["length"],
        "width": parsed["width"],
        "height": parsed["height"],
        "cbm": parsed["cbm"],
        "weight": parsed["weight"],
        "date": datetime.now().strftime("%b %d, %Y"),
    }
    from app.services.company import company_info

    company = company_info(db)
    pdf = build_pl_pdf(data, company)
    # 导入即覆盖：持久化 PDF + 国内箱单箱规回写批次（后续预览显示本版本）
    s.pl_file_path = _save_pl(s.shipment_no, pdf)
    if parsed.get("ctn"):
        s.total_ctn = parsed["ctn"]
    if parsed.get("weight"):
        s.total_weight = parsed["weight"]
    if parsed.get("cbm"):
        s.total_cbm = parsed["cbm"]
    db.commit()
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{data["pl_no"]}.pdf"'},
    )
