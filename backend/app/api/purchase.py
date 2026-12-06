from app.core.numbering import next_no
"""采购与库存接口：供应商/采购单/到货入库/仓库/库存余额与流水/期初导入。"""
import re
from datetime import date, datetime

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from app.core.uploads import validate_upload
from sqlalchemy import case, or_
from sqlalchemy.orm import Session, joinedload

from app.core.deps import cost_masked, get_current_user
from app.core.normalize import normalize_oe
from app.database import get_db
from app.models.product import Product, ProductOENumber
from app.models.purchase import (
    PurchaseOrder,
    PurchaseOrderItem,
    StockBalance,
    StockMove,
    Supplier,
    Warehouse,
)
from app.models.user import User

router = APIRouter(prefix="/api", tags=["purchase"])


def _ensure_warehouse(db: Session) -> Warehouse:
    wh = db.query(Warehouse).first()
    if not wh:
        wh = Warehouse(name="成品仓", type="FINISHED")
        db.add(wh)
        db.flush()
    return wh


def _next_po_no(db: Session) -> str:
    """P2：改用 sequences 的 version CAS 取号，避免并发撞号/删除后复用号。"""
    return next_no(db, "PURCHASE")


def _add_stock(db: Session, product_id: int, warehouse_id: int, qty: float, cost: float):
    """库存增减 + 移动加权成本；P2 用 version CAS 防并发覆盖。

    不再直接对 ORM 对象赋值后由 flush 全量 UPDATE，避免两个事务同时读到同一
    qty 时后写覆盖先写（少记一次出入库）。
    """
    from sqlalchemy import update

    bal = (
        db.query(StockBalance)
        .filter(StockBalance.product_id == product_id, StockBalance.warehouse_id == warehouse_id)
        .first()
    )
    if not bal:
        bal = StockBalance(
            product_id=product_id, warehouse_id=warehouse_id,
            qty=0, avg_cost=cost, version=0,
        )
        db.add(bal)
        db.flush()
    old_qty = bal.qty or 0
    new_qty = old_qty + qty
    if qty > 0 and cost > 0:  # 移动加权成本
        new_cost = round((old_qty * (bal.avg_cost or 0) + qty * cost) / new_qty, 4) if new_qty else cost
    else:
        new_cost = bal.avg_cost or 0
    old_version = bal.version or 0
    res = db.execute(
        update(StockBalance)
        .where(StockBalance.id == bal.id, StockBalance.version == old_version)
        .values(qty=new_qty, avg_cost=new_cost, version=old_version + 1)
    )
    if res.rowcount != 1:
        raise HTTPException(409, "库存更新并发冲突，请重试")
    db.expire(bal)
    return bal


# ---------------- 供应商 ----------------
@router.get("/suppliers")
def list_suppliers(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return [
        {
            "id": s.id, "code": s.code, "name": s.name, "contact_name": s.contact_name,
            "phone": s.phone, "payment_method": s.payment_method,
        }
        for s in db.query(Supplier).filter(Supplier.deleted_at.is_(None)).order_by(Supplier.id.desc()).limit(100)
    ]


@router.post("/suppliers")
def create_supplier(body: dict, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    code = body.get("code") or f"S-{datetime.now().strftime('%y%m%d%H%M%S')}"
    if db.query(Supplier).filter(Supplier.code == code).first():
        code = f"{code}-{db.query(Supplier).count() + 1}"
    s = Supplier(
        code=code,
        name=body.get("name", ""),
        contact_name=body.get("contact_name", ""),
        phone=body.get("phone", ""),
        payment_method=body.get("payment_method", "PREPAY"),
        remark=body.get("remark", ""),
    )
    db.add(s)
    db.commit()
    db.refresh(s)
    return {"id": s.id, "code": s.code, "name": s.name}


# ---------------- 仓库 ----------------
@router.get("/warehouses")
def list_warehouses(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    _ensure_warehouse(db)
    db.commit()
    return [
        {"id": w.id, "name": w.name, "type": w.type}
        for w in db.query(Warehouse).order_by(Warehouse.id).all()
    ]


@router.post("/warehouses")
def create_warehouse(body: dict, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    name = (body.get("name") or "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="仓库名称不能为空")
    if db.query(Warehouse).filter(Warehouse.name == name).first():
        raise HTTPException(status_code=400, detail="仓库已存在")
    w = Warehouse(name=name, type=body.get("type", "FINISHED"))
    db.add(w)
    db.commit()
    return {"id": w.id, "name": w.name, "type": w.type}


@router.put("/warehouses/{wh_id}")
def update_warehouse(
    wh_id: int,
    body: dict,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """自定义仓库名称/类型（重命名）。"""
    w = db.get(Warehouse, wh_id)
    if not w:
        raise HTTPException(status_code=404, detail="仓库不存在")
    name = (body.get("name") or "").strip()
    if name:
        dup = db.query(Warehouse).filter(Warehouse.name == name, Warehouse.id != wh_id).first()
        if dup:
            raise HTTPException(status_code=400, detail="仓库名称已存在")
        w.name = name
    if body.get("type"):
        w.type = body["type"]
    db.commit()
    return {"id": w.id, "name": w.name, "type": w.type}


@router.delete("/warehouses/{wh_id}")
def delete_warehouse(
    wh_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """删除仓库：仍有库存时拒绝，并提示转移。"""
    w = db.get(Warehouse, wh_id)
    if not w:
        raise HTTPException(status_code=404, detail="仓库不存在")
    rows = (
        db.query(StockBalance)
        .filter(StockBalance.warehouse_id == wh_id, StockBalance.qty != 0)
        .all()
    )
    if rows:
        total_qty = sum(r.qty or 0 for r in rows)
        raise HTTPException(
            status_code=400,
            detail=f"该仓库仍有库存（{len(rows)} 个产品 / 共 {total_qty:g} 件），请先转移到其他仓库",
        )
    db.query(StockBalance).filter(StockBalance.warehouse_id == wh_id).delete()
    db.delete(w)
    from app.services.notify import audit

    audit(db, user.username, "删除仓库", "WAREHOUSE", wh_id, w.name)
    db.commit()
    return {"ok": True}


@router.post("/warehouses/{wh_id}/transfer")
def transfer_warehouse(
    wh_id: int,
    body: dict,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """整仓库存转移到目标仓库（删除仓库前用）。"""
    target_id = body.get("target_warehouse_id")
    target = db.get(Warehouse, target_id) if target_id else None
    if not target:
        raise HTTPException(status_code=400, detail="请选择目标仓库")
    if target.id == wh_id:
        raise HTTPException(status_code=400, detail="目标仓库不能是当前仓库")
    rows = (
        db.query(StockBalance)
        .filter(StockBalance.warehouse_id == wh_id, StockBalance.qty != 0)
        .all()
    )
    moved = 0
    for b in rows:
        _add_stock(db, b.product_id, target.id, b.qty or 0, b.avg_cost or 0)
        db.add(
            StockMove(
                product_id=b.product_id,
                warehouse_id=target.id,
                move_type="ADJUST",
                qty=b.qty or 0,
                cost=b.avg_cost or 0,
                ref_no="仓库转移",
                note=f"由仓库转移（源仓 ID {wh_id}）",
                operator_id=user.id,
            )
        )
        b.qty = 0
        moved += 1
    db.commit()
    return {"moved": moved, "target": target.name}


# ---------------- 采购单 ----------------
@router.get("/purchase-orders")
def list_pos(keyword: str = "", status: str = "", db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    q = db.query(PurchaseOrder).options(
        joinedload(PurchaseOrder.items), joinedload(PurchaseOrder.supplier)
    )
    if keyword:
        kw = f"%{keyword}%"
        q = q.filter(or_(PurchaseOrder.po_no.ilike(kw), PurchaseOrder.supplier.has(Supplier.name.ilike(kw))))
    if status:
        q = q.filter(PurchaseOrder.status == status)
    return [_po_out(po) for po in q.order_by(PurchaseOrder.id.desc()).limit(50).all()]


def _po_out(po: PurchaseOrder) -> dict:
    return {
        "id": po.id,
        "po_no": po.po_no,
        "supplier_name": po.supplier.name if po.supplier else "—",
        "status": po.status,
        "status_text": {"ORDERED": "已下单", "PARTIAL_RECEIVED": "部分到货", "RECEIVED": "全部到货", "CLOSED": "已结案", "CANCELLED": "已取消"}[po.status],
        "expected_date": str(po.expected_date) if po.expected_date else None,
        "total": po.total,
        "remark": po.remark,
        "created_at": po.created_at.isoformat() if po.created_at else None,
        "items": [
            {
                "id": i.id,
                "product_id": i.product_id,
                "oe_no": i.oe_no,
                "name_snapshot": i.name_snapshot,
                "unit": i.unit,
                "qty": i.qty,
                "qty_received": i.qty_received,
                "price": i.price,
                "amount": i.amount,
            }
            for i in po.items
        ],
    }


@router.post("/purchase-orders")
def create_po(body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    po = PurchaseOrder(
        po_no=_next_po_no(db),
        supplier_id=body.get("supplier_id"),
        expected_date=date.fromisoformat(body["expected_date"]) if body.get("expected_date") else None,
        remark=body.get("remark", ""),
        created_by=user.id,
    )
    db.add(po)
    db.flush()
    total = 0
    for it in body.get("items", []):
        if not (it.get("oe_no") or it.get("name_snapshot")):
            continue
        amount = round((it.get("qty", 0) or 0) * (it.get("price", 0) or 0), 2)
        total += amount
        po.items.append(
            PurchaseOrderItem(
                product_id=it.get("product_id"),
                oe_no=it.get("oe_no", ""),
                name_snapshot=it.get("name_snapshot", ""),
                unit=it.get("unit", "pcs"),
                qty=it.get("qty", 0),
                price=it.get("price", 0),
                amount=amount,
            )
        )
    po.total = round(total, 2)
    db.commit()
    return _po_out(db.get(PurchaseOrder, po.id))


@router.post("/purchase-orders/{po_id}/receive")
def receive_po(
    po_id: int,
    body: dict,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """到货入库：items=[{item_id, qty}]，自动更新库存与移动加权成本；warehouse_id 可指定目标仓库。"""
    po = (
        db.query(PurchaseOrder)
        .options(joinedload(PurchaseOrder.items))
        .filter(PurchaseOrder.id == po_id)
        .first()
    )
    if not po:
        raise HTTPException(status_code=404, detail="采购单不存在")
    wh = db.get(Warehouse, body.get("warehouse_id")) if body.get("warehouse_id") else _ensure_warehouse(db)
    recv_map = {x.get("item_id"): float(x.get("qty", 0)) for x in body.get("items", [])}
    for item in po.items:
        qty = recv_map.get(item.id, 0)
        if qty <= 0:
            continue
        item.qty_received = (item.qty_received or 0) + qty
        _add_stock(db, item.product_id or 0, wh.id, qty, item.price or 0)
        db.add(
            StockMove(
                product_id=item.product_id or 0,
                warehouse_id=wh.id,
                move_type="IN_PURCHASE",
                qty=qty,
                cost=item.price or 0,
                ref_no=po.po_no,
                note=f"采购到货：{item.name_snapshot}",
                operator_id=user.id,
            )
        )
    done = all((i.qty_received or 0) >= (i.qty or 0) for i in po.items)
    po.status = "RECEIVED" if done else "PARTIAL_RECEIVED"
    db.commit()
    return _po_out(db.get(PurchaseOrder, po.id))


# ---------------- 库存 ----------------
@router.get("/stock/balances")
def stock_balances(
    warehouse_id: int | None = None,
    keyword: str = "",
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    _ensure_warehouse(db)
    db.commit()
    q = db.query(StockBalance).options(
        joinedload(StockBalance.product), joinedload(StockBalance.warehouse)
    )
    if warehouse_id:
        q = q.filter(StockBalance.warehouse_id == warehouse_id)
    if keyword and keyword.strip():
        kw = f"%{keyword.strip()}%"
        kw_start = f"{keyword.strip()}%"
        q = q.join(Product, Product.id == StockBalance.product_id).filter(
            or_(
                Product.code.ilike(kw),
                Product.name_cn.ilike(kw),
                Product.name_en.ilike(kw),
                Product.id.in_(
                    db.query(ProductOENumber.product_id).filter(
                        ProductOENumber.oe_no.ilike(kw)
                    )
                ),
            )
        )
        # 相关度排序：OE 号开头 > 名称开头 > 编码开头 > 包含命中
        oe_prefix = (
            db.query(ProductOENumber.id)
            .filter(
                ProductOENumber.product_id == Product.id,
                ProductOENumber.oe_no.ilike(kw_start),
            )
            .exists()
        )
        rank = case(
            (oe_prefix, 1),
            (or_(Product.name_cn.ilike(kw_start), Product.name_en.ilike(kw_start)), 2),
            (Product.code.ilike(kw_start), 3),
            else_=4,
        )
        q = q.order_by(rank, Product.id.desc())
    rows = q.all()
    # 主 OE 号映射（实际使用按 OE/品名搜索为主）
    prod_ids = {b.product_id for b in rows}
    oe_map: dict[int, str] = {}
    if prod_ids:
        for link in (
            db.query(ProductOENumber)
            .filter(ProductOENumber.product_id.in_(prod_ids))
            .order_by(ProductOENumber.id)
            .all()
        ):
            if link.product_id not in oe_map or link.is_primary:
                oe_map[link.product_id] = link.oe_no
    return [
        {
            "product_id": b.product_id,
            "code": b.product.code if b.product else "—",
            "oe_no": oe_map.get(b.product_id, ""),
            "name_cn": b.product.name_cn if b.product else "—",
            "name_en": b.product.name_en if b.product else "",
            "warehouse": b.warehouse.name if b.warehouse else "—",
            "warehouse_id": b.warehouse_id,
            "qty": b.qty,
            "avg_cost": None if cost_masked(user) else b.avg_cost,
            "value": None if cost_masked(user) else round((b.qty or 0) * (b.avg_cost or 0), 2),
            "safety_qty": getattr(b.product, "safety_qty", 0) or 0 if b.product else 0,
        }
        for b in rows
    ]


@router.post("/stock/moves")
def stock_move(body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """手工出入库（样品领用/退货入库/报损/调账）：qty 正入负出；warehouse_id 可指定仓库。"""
    wh = db.get(Warehouse, body.get("warehouse_id")) if body.get("warehouse_id") else _ensure_warehouse(db)
    product_id = body.get("product_id")
    if not product_id:
        raise HTTPException(status_code=400, detail="缺少产品")
    qty = float(body.get("qty", 0))
    if not qty:
        raise HTTPException(status_code=400, detail="数量不能为 0")
    product = db.get(Product, product_id)
    _add_stock(db, product_id, wh.id, qty, body.get("cost", 0) or (product.standard_price if product else 0))
    db.add(
        StockMove(
            product_id=product_id,
            warehouse_id=wh.id,
            move_type=body.get("move_type", "ADJUST"),
            qty=qty,
            cost=body.get("cost", 0),
            ref_no=body.get("ref_no", ""),
            note=body.get("note", ""),
            operator_id=user.id,
        )
    )
    db.commit()
    return {"ok": True}


@router.get("/stock/moves")
def stock_moves(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = (
        db.query(StockMove)
        .options(joinedload(StockMove.product), joinedload(StockMove.warehouse))
        .order_by(StockMove.id.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": m.id,
            "product": f"{m.product.code} {m.product.name_cn}" if m.product else "—",
            "warehouse": m.warehouse.name if m.warehouse else "—",
            "move_type": m.move_type,
            "qty": m.qty,
            "cost": m.cost,
            "ref_no": m.ref_no,
            "note": m.note,
            "at": m.created_at.isoformat() if m.created_at else "",
        }
        for m in rows
    ]


_OPEN_HEADERS = {
    "code": {"编码", "产品编码", "货号", "code"},
    "oe": {"oe", "oe号", "oe no", "oe no.", "型号"},
    "qty": {"数量", "期初数量", "qty", "quantity", "库存"},
    "cost": {"成本", "成本价", "单价", "cost", "price", "unit cost"},
    "wh": {"仓库", "仓库名", "warehouse"},
}


@router.post("/stock/import-opening")
def import_opening(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """期初库存导入：Excel 列支持 编码/OE号 + 数量 + 成本 + 仓库（可选）。重复导入累加。"""
    validate_upload(file)
    from openpyxl import load_workbook

    if not (file.filename or "").lower().endswith((".xlsx", ".xlsm")):
        raise HTTPException(status_code=400, detail="仅支持 .xlsx 文件")
    wb = load_workbook(file.file, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    rows_iter = ws.iter_rows(values_only=True)
    header = next(rows_iter, None)
    if not header:
        raise HTTPException(status_code=400, detail="表格为空")
    colmap: dict[str, int] = {}
    for idx, h in enumerate(header):
        key = str(h or "").strip().lower().replace("\n", " ")
        for target, names in _OPEN_HEADERS.items():
            if key in names and target not in colmap:
                colmap[target] = idx
    if "qty" not in colmap or ("code" not in colmap and "oe" not in colmap):
        raise HTTPException(status_code=400, detail="未识别到 数量 列或 编码/OE号 列")

    created = updated = errors = 0
    for row_no, row in enumerate(rows_iter, start=2):
        def cell(target):
            i = colmap.get(target)
            if i is None or i >= len(row):
                return None
            v = row[i]
            return v.strip() if isinstance(v, str) else v

        qty = cell("qty")
        if qty in (None, ""):
            continue
        try:
            qty = float(qty)
        except (TypeError, ValueError):
            errors += 1
            continue
        product = None
        code = cell("code")
        if code:
            product = (
                db.query(Product)
                .filter(Product.code == str(code).strip(), Product.deleted_at.is_(None))
                .first()
            )
        if not product and cell("oe"):
            link = (
                db.query(ProductOENumber)
                .join(Product, Product.id == ProductOENumber.product_id)
                .filter(ProductOENumber.oe_norm == normalize_oe(str(cell("oe"))), Product.deleted_at.is_(None))
                .first()
            )
            if link:
                product = db.get(Product, link.product_id)
        if not product:
            errors += 1
            continue
        cost = float(cell("cost") or 0) or product.standard_price or 0
        wh_name = str(cell("wh") or "").strip() or "成品仓"
        wh = db.query(Warehouse).filter(Warehouse.name == wh_name).first()
        if not wh:
            wh = Warehouse(name=wh_name, type="FINISHED")
            db.add(wh)
            db.flush()
        bal = _add_stock(db, product.id, wh.id, qty, cost)
        if bal:
            updated += 1
        db.add(
            StockMove(
                product_id=product.id,
                warehouse_id=wh.id,
                move_type="OPENING",
                qty=qty,
                cost=cost,
                ref_no="期初导入",
                note=f"期初库存导入（{file.filename} 第 {row_no} 行）",
                operator_id=user.id,
            )
        )
    db.commit()
    return {"updated": updated, "errors": errors}
