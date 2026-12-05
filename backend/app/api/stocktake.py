from app.core.numbering import next_no
"""盘点与采购退货接口：库存盘点单（账面快照→实盘→盘盈盘亏调账）/ 采购退货单（出库+退款付款单）。"""
from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.purchase import _add_stock, _ensure_warehouse
from app.core.deps import get_current_user
from app.database import get_db
from app.models.finance import Bill
from app.models.product import Product
from app.models.purchase import (
    PurchaseOrder,
    PurchaseReturn,
    PurchaseReturnItem,
    StockBalance,
    StockMove,
    Stocktake,
    StocktakeItem,
    Supplier,
    Warehouse,
)
from app.models.user import User
from app.services.notify import audit

router = APIRouter(prefix="/api", tags=["stocktake"])


def _next_take_no(db: Session) -> str:
    """P2：改用 sequences 的 version CAS 取号，避免并发撞号/删除后复用号。"""
    return next_no(db, "STOCKTAKE")


def _next_return_no(db: Session) -> str:
    """P2：改用 sequences 的 version CAS 取号，避免并发撞号/删除后复用号。"""
    return next_no(db, "PURCHASE_RETURN")


def _next_refund_bill_no(db: Session) -> str:
    """P2：改用 sequences 的 version CAS 取号，避免并发撞号/删除后复用号。"""
    return next_no(db, "REFUND_BILL")


# ==================== 库存盘点单 ====================
@router.post("/stocktakes")
def create_stocktake(body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """建盘点单：按仓库当前库存生成账面快照（账面数锁定在建单时刻）。"""
    wh = db.get(Warehouse, body.get("warehouse_id")) if body.get("warehouse_id") else _ensure_warehouse(db)
    st = Stocktake(take_no=_next_take_no(db), warehouse_id=wh.id, note=body.get("note", ""), created_by=user.id)
    db.add(st)
    db.flush()
    rows = db.query(StockBalance).filter(StockBalance.warehouse_id == wh.id).all()
    for b in rows:
        db.add(StocktakeItem(stocktake_id=st.id, product_id=b.product_id, book_qty=b.qty))
    db.commit()
    audit(db, user.username, "创建盘点单", "STOCKTAKE", st.take_no, f"仓库 {wh.name} · 快照 {len(rows)} 项")
    return _take_out(db, st.id)


@router.get("/stocktakes")
def list_stocktakes(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(Stocktake).order_by(Stocktake.id.desc()).limit(50).all()
    out = []
    for s in rows:
        items = db.query(StocktakeItem).filter(StocktakeItem.stocktake_id == s.id).all()
        out.append(
            {
                "id": s.id,
                "take_no": s.take_no,
                "warehouse": s.warehouse.name if s.warehouse else "—",
                "status": s.status,
                "status_text": {"DRAFT": "盘点中", "CONFIRMED": "已确认"}.get(s.status, s.status),
                "item_count": len(items),
                "diff_count": sum(1 for i in items if i.real_qty is not None and abs((i.real_qty or 0) - i.book_qty) > 1e-9),
                "note": s.note,
                "created_at": s.created_at.isoformat() if s.created_at else "",
            }
        )
    return out


@router.get("/stocktakes/{take_id}")
def get_stocktake(take_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return _take_out(db, take_id)


def _take_out(db: Session, take_id: int) -> dict:
    s = db.get(Stocktake, take_id)
    if not s:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="盘点单不存在")
    items = (
        db.query(StocktakeItem)
        .filter(StocktakeItem.stocktake_id == take_id)
        .all()
    )
    rows = []
    for i in items:
        p = db.get(Product, i.product_id)
        diff = (i.real_qty - i.book_qty) if i.real_qty is not None else 0
        rows.append(
            {
                "id": i.id,
                "product_id": i.product_id,
                "code": p.code if p else "—",
                "name": f"{p.name_cn} / {p.name_en}" if p else "—",
                "book_qty": i.book_qty,
                "real_qty": i.real_qty,
                "diff_qty": diff,
                "note": i.note,
            }
        )
    return {
        "id": s.id,
        "take_no": s.take_no,
        "warehouse_id": s.warehouse_id,
        "warehouse": s.warehouse.name if s.warehouse else "—",
        "status": s.status,
        "status_text": {"DRAFT": "盘点中", "CONFIRMED": "已确认"}.get(s.status, s.status),
        "note": s.note,
        "items": rows,
        "diff_total": sum(r["diff_qty"] for r in rows),
    }


@router.put("/stocktakes/{take_id}/count")
def save_counts(take_id: int, body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """录实盘数（草稿态）：items=[{item_id, real_qty, note}]，留空项视为未盘。"""
    from fastapi import HTTPException

    s = db.get(Stocktake, take_id)
    if not s:
        raise HTTPException(status_code=404, detail="盘点单不存在")
    if s.status != "DRAFT":
        raise HTTPException(status_code=400, detail="盘点单已确认，不能修改")
    for row in body.get("items", []):
        it = db.get(StocktakeItem, int(row["item_id"]))
        if it and it.stocktake_id == take_id:
            rq = row.get("real_qty")
            it.real_qty = float(rq) if rq is not None and rq != "" else None
            it.note = row.get("note", it.note)
    db.commit()
    return _take_out(db, take_id)


@router.get("/stocktakes/{take_id}/export")
def export_stocktake(take_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """导出盘点表 Excel：编码/OE/品名/账面/实盘/差异（实盘列供线下填写）。"""
    import io

    from openpyxl import Workbook

    from fastapi.responses import Response

    out = _take_out(db, take_id)
    wb = Workbook()
    ws = wb.active
    ws.title = "盘点表"
    ws.append(["产品编码", "品名", "账面数", "实盘数", "差异数", "备注"])
    for r in out["items"]:
        ws.append([r["code"], r["name"], r["book_qty"], r["real_qty"] if r["real_qty"] is not None else "", r["diff_qty"], r["note"]])
    for col, w in zip("ABCDEF", (12, 34, 10, 10, 10, 16)):
        ws.column_dimensions[col].width = w
    buf = io.BytesIO()
    wb.save(buf)
    from urllib.parse import quote

    fname = f"盘点表_{out['take_no']}.xlsx"
    return Response(
        buf.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(fname)}"},
    )


@router.post("/stocktakes/{take_id}/confirm")
def confirm_stocktake(take_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """确认盘点：逐行 diff=实盘-账面，非零生成 ADJUST 调账流水（盘盈入库/盘亏出库）。"""
    from fastapi import HTTPException

    s = db.get(Stocktake, take_id)
    if not s:
        raise HTTPException(status_code=404, detail="盘点单不存在")
    if s.status != "DRAFT":
        raise HTTPException(status_code=400, detail="盘点单已确认")
    items = db.query(StocktakeItem).filter(StocktakeItem.stocktake_id == take_id).all()
    diff_n = 0
    for it in items:
        real = it.real_qty if it.real_qty is not None else it.book_qty  # 未盘按账面（无差异）
        diff = real - it.book_qty
        it.real_qty = real
        it.diff_qty = diff
        if abs(diff) > 1e-9:
            diff_n += 1
            bal = (
                db.query(StockBalance)
                .filter(StockBalance.product_id == it.product_id, StockBalance.warehouse_id == s.warehouse_id)
                .first()
            )
            _add_stock(db, it.product_id, s.warehouse_id, diff, bal.avg_cost if bal else 0)
            db.add(
                StockMove(
                    product_id=it.product_id,
                    warehouse_id=s.warehouse_id,
                    move_type="ADJUST",
                    qty=diff,
                    cost=bal.avg_cost if bal else 0,
                    ref_no=s.take_no,
                    note=f"盘点调整（{'盘盈' if diff > 0 else '盘亏'} {abs(diff):g}）",
                    operator_id=user.id,
                )
            )
    s.status = "CONFIRMED"
    s.confirmed_at = datetime.now()
    db.commit()
    audit(db, user.username, "确认盘点单", "STOCKTAKE", s.take_no, f"差异 {diff_n} 项")
    return _take_out(db, take_id)


# ==================== 采购退货单 ====================
@router.post("/purchase-returns")
def create_purchase_return(body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """采购退货单：关联采购单可自动带明细；确认时出库并生成退款付款单。"""
    from fastapi import HTTPException

    po = db.get(PurchaseOrder, body.get("purchase_order_id")) if body.get("purchase_order_id") else None
    wh = db.get(Warehouse, body.get("warehouse_id")) if body.get("warehouse_id") else _ensure_warehouse(db)
    supplier_id = body.get("supplier_id") or (po.supplier_id if po else None)
    if not supplier_id:
        raise HTTPException(status_code=400, detail="缺少供应商")
    ret = PurchaseReturn(
        return_no=_next_return_no(db),
        purchase_order_id=po.id if po else None,
        supplier_id=supplier_id,
        warehouse_id=wh.id,
        note=body.get("note", ""),
        created_by=user.id,
    )
    db.add(ret)
    db.flush()
    items = body.get("items") or []
    if not items and po:
        items = [
            {"product_id": it.product_id, "qty": it.qty, "price": it.price, "name_snapshot": it.name_snapshot}
            for it in po.items
        ]
    if not items:
        raise HTTPException(status_code=400, detail="缺少退货明细")
    total = 0
    for row in items:
        qty = float(row.get("qty", 0))
        price = float(row.get("price", 0))
        if qty <= 0:
            continue
        p = db.get(Product, row.get("product_id"))
        amount = round(qty * price, 2)
        total += amount
        db.add(
            PurchaseReturnItem(
                purchase_return_id=ret.id,
                product_id=row.get("product_id"),
                name_snapshot=row.get("name_snapshot") or (f"{p.name_cn} / {p.name_en}" if p else ""),
                qty=qty,
                price=price,
                amount=amount,
            )
        )
    db.commit()
    audit(db, user.username, "创建采购退货单", "PURCHASE_RETURN", ret.return_no, f"金额 {total:,.2f}")
    return _return_out(db, ret.id)


@router.get("/purchase-returns")
def list_purchase_returns(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(PurchaseReturn).order_by(PurchaseReturn.id.desc()).limit(50).all()
    return [
        {
            "id": r.id,
            "return_no": r.return_no,
            "supplier": r.supplier.name if r.supplier else "—",
            "warehouse": r.warehouse.name if r.warehouse else "—",
            "po_no": r.purchase_order.po_no if r.purchase_order else "—",
            "status": r.status,
            "status_text": {"DRAFT": "草稿", "CONFIRMED": "已出库"}.get(r.status, r.status),
            "amount": sum(i.amount for i in r.items),
            "note": r.note,
            "created_at": r.created_at.isoformat() if r.created_at else "",
        }
        for r in rows
    ]


@router.get("/purchase-returns/{ret_id}")
def get_purchase_return(ret_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return _return_out(db, ret_id)


def _return_out(db: Session, ret_id: int) -> dict:
    from fastapi import HTTPException

    r = db.get(PurchaseReturn, ret_id)
    if not r:
        raise HTTPException(status_code=404, detail="采购退货单不存在")
    return {
        "id": r.id,
        "return_no": r.return_no,
        "supplier": r.supplier.name if r.supplier else "—",
        "supplier_id": r.supplier_id,
        "warehouse": r.warehouse.name if r.warehouse else "—",
        "po_no": r.purchase_order.po_no if getattr(r, "purchase_order", None) else "—",
        "status": r.status,
        "status_text": {"DRAFT": "草稿", "CONFIRMED": "已出库"}.get(r.status, r.status),
        "note": r.note,
        "items": [
            {
                "id": i.id,
                "product_id": i.product_id,
                "name": i.name_snapshot,
                "qty": i.qty,
                "price": i.price,
                "amount": i.amount,
            }
            for i in r.items
        ],
        "amount": sum(i.amount for i in r.items),
    }


@router.post("/purchase-returns/{ret_id}/confirm")
def confirm_purchase_return(ret_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """确认退货：OUT_RETURN 出库 + 生成退货退款付款单（进入付款审批流）。"""
    from fastapi import HTTPException

    r = db.get(PurchaseReturn, ret_id)
    if not r:
        raise HTTPException(status_code=404, detail="采购退货单不存在")
    if r.status != "DRAFT":
        raise HTTPException(status_code=400, detail="退货单已确认")
    if not r.items:
        raise HTTPException(status_code=400, detail="退货单无明细")
    total = 0
    for it in r.items:
        _add_stock(db, it.product_id, r.warehouse_id, -it.qty, it.price)
        total += it.amount
        db.add(
            StockMove(
                product_id=it.product_id,
                warehouse_id=r.warehouse_id,
                move_type="OUT_RETURN",
                qty=-it.qty,
                cost=it.price,
                ref_no=r.return_no,
                note="采购退货出库",
                operator_id=user.id,
            )
        )
    from app.api.finance import _next_bill_no  # 复用付款单编号

    bill = Bill(
        bill_no=_next_bill_no(db),
        bill_type="REFUND",
        payee=r.supplier.name if r.supplier else "",
        amount=round(total, 2),
        currency="CNY",
        purpose=f"采购退货退款（{r.return_no}）",
        ref_no=r.return_no,
        status="PENDING",
        created_by=user.id,
    )
    db.add(bill)
    r.status = "CONFIRMED"
    db.commit()
    audit(db, user.username, "采购退货出库", "PURCHASE_RETURN", r.return_no, f"退款单 {bill.bill_no} · {total:,.2f}")
    out = _return_out(db, ret_id)
    out["refund_bill_no"] = bill.bill_no
    return out
