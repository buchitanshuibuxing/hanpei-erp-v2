"""产品中心接口：搜索（OE/编码/名称模糊）、CRUD、Excel 导入。"""
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from app.core.uploads import validate_upload
from sqlalchemy import case, func, or_
from sqlalchemy.orm import Session, joinedload

from app.core.deps import get_current_user
from app.core.normalize import normalize_oe
from app.database import get_db
from app.models.product import Product, ProductOENumber
from app.models.purchase import StockBalance
from app.models.user import User
from app.schemas.product import (
    OENumberIn,
    PageResponse,
    ProductCreate,
    ProductOut,
    ProductUpdate,
)
from app.services.product_import import import_products

router = APIRouter(prefix="/api/products", tags=["products"])


def _apply_oes(product: Product, oes: list[OENumberIn]):
    """替换产品的 OE 列表（规范化去重）。"""
    product.oe_numbers.clear()
    seen = set()
    for item in oes:
        norm = normalize_oe(item.oe_no)
        if not norm or norm in seen:
            continue
        seen.add(norm)
        product.oe_numbers.append(
            ProductOENumber(
                oe_no=item.oe_no.strip(),
                oe_norm=norm,
                oe_type=item.oe_type or "OE",
                is_primary=item.is_primary,
            )
        )


@router.get("", response_model=PageResponse)
def list_products(
    keyword: str = "",
    status: str = "",
    warehouse_id: int | None = None,
    page: int = 1,
    size: int = 20,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = (
        db.query(Product)
        .options(joinedload(Product.oe_numbers))
        .filter(Product.deleted_at.is_(None))
    )
    if status:
        q = q.filter(Product.status == status)
    if keyword and keyword.strip():
        kw = f"%{keyword.strip()}%"
        kw_start = f"{keyword.strip()}%"
        conditions = [
            Product.code.ilike(kw),
            Product.name_cn.ilike(kw),
            Product.name_en.ilike(kw),
            Product.barcode.ilike(kw),
        ]
        norm = normalize_oe(keyword)
        if norm:
            oe_exists = (
                db.query(ProductOENumber.id)
                .filter(
                    ProductOENumber.product_id == Product.id,
                    or_(
                        ProductOENumber.oe_no.ilike(kw),
                        ProductOENumber.oe_norm.like(f"%{norm}%"),
                    ),
                )
                .exists()
            )
            conditions.append(oe_exists)
        q = q.filter(or_(*conditions))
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
    else:
        q = q.order_by(Product.id.desc())
    total = q.count()
    items = (
        q.offset((page - 1) * size).limit(size).all()
    )
    # 汇总库存（可按仓库过滤），供产品列表联动显示
    sq = db.query(
        StockBalance.product_id, func.sum(StockBalance.qty)
    ).group_by(StockBalance.product_id)
    if warehouse_id:
        sq = sq.filter(StockBalance.warehouse_id == warehouse_id)
    stock_map = {row[0]: float(row[1] or 0) for row in sq.all()}
    out_items = []
    for p in items:
        item = ProductOut.model_validate(p)
        item.stock_qty = stock_map.get(p.id, 0)
        out_items.append(item)
    return PageResponse(
        total=total,
        page=page,
        size=size,
        items=out_items,
    )


@router.post("", response_model=ProductOut)
def create_product(
    body: ProductCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    exists = (
        db.query(Product)
        .filter(Product.code == body.code, Product.deleted_at.is_(None))
        .first()
    )
    if exists:
        raise HTTPException(status_code=400, detail=f"产品编码已存在：{body.code}")
    product = Product(**body.model_dump(exclude={"oe_numbers"}))
    db.add(product)
    db.flush()
    _apply_oes(product, body.oe_numbers)
    db.commit()
    db.refresh(product)
    return product


@router.get("/{product_id}", response_model=ProductOut)
def get_product(
    product_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    product = (
        db.query(Product)
        .options(joinedload(Product.oe_numbers))
        .filter(Product.id == product_id, Product.deleted_at.is_(None))
        .first()
    )
    if not product:
        raise HTTPException(status_code=404, detail="产品不存在")
    return product


@router.put("/{product_id}", response_model=ProductOut)
def update_product(
    product_id: int,
    body: ProductUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    product = (
        db.query(Product)
        .filter(Product.id == product_id, Product.deleted_at.is_(None))
        .first()
    )
    if not product:
        raise HTTPException(status_code=404, detail="产品不存在")
    dup = (
        db.query(Product)
        .filter(
            Product.code == body.code,
            Product.id != product_id,
            Product.deleted_at.is_(None),
        )
        .first()
    )
    if dup:
        raise HTTPException(status_code=400, detail=f"产品编码已被占用：{body.code}")
    # 仅更新提交的字段（exclude_unset）：防止部分更新把未传字段清空
    for k, v in body.model_dump(exclude={"oe_numbers"}, exclude_unset=True).items():
        setattr(product, k, v)
    if "oe_numbers" in body.model_fields_set:
        _apply_oes(product, body.oe_numbers or [])
    db.commit()
    db.refresh(product)
    return product


@router.delete("/{product_id}")
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    from datetime import datetime

    product = (
        db.query(Product)
        .filter(Product.id == product_id, Product.deleted_at.is_(None))
        .first()
    )
    if not product:
        raise HTTPException(status_code=404, detail="产品不存在")
    product.deleted_at = datetime.utcnow()  # 软删除
    db.commit()
    return {"ok": True}


@router.post("/import")
def import_excel(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    validate_upload(file)
    if not (file.filename or "").lower().endswith((".xlsx", ".xlsm")):
        raise HTTPException(status_code=400, detail="仅支持 .xlsx 文件")
    result = import_products(db, file.file)
    return result
