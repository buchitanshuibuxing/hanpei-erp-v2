"""询价匹配引擎：OE 号规范化精确命中 → 再模糊回退；支持文本行与 Excel 导入。"""
import re

from openpyxl import load_workbook
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.normalize import normalize_oe
from app.models.product import Product, ProductOENumber

_OE_HEADERS = {"oe", "oe号", "oe no", "oe no.", "oe号码", "型号", "编号"}
_QTY_HEADERS = {"qty", "quantity", "数量", "数量(pcs)", "pcs", "需求量"}
_NAME_HEADERS = {"name", "product name", "品名", "名称", "产品名称"}


def _build_result(line_no: int, oe_raw: str, qty: float, name_hint: str, product: Product | None, status: str = "MATCHED"):
    if product:
        primary_oe = next((o.oe_no for o in product.oe_numbers if o.is_primary), None)
        if not primary_oe and product.oe_numbers:
            primary_oe = product.oe_numbers[0].oe_no
        return {
            "line_no": line_no,
            "oe_raw": oe_raw,
            "qty": qty,
            "name_hint": name_hint,
            "match_status": status,
            "product_id": product.id,
            "oe_no": primary_oe or oe_raw,
            "name_cn": product.name_cn,
            "name_en": product.name_en,
            "package_type": product.package_type,
            "unit": product.unit or "pcs",
            "standard_price": product.standard_price,
            "currency": product.currency,
            "amount": round((qty or 0) * (product.standard_price or 0), 2),
        }
    return {
        "line_no": line_no,
        "oe_raw": oe_raw,
        "qty": qty,
        "name_hint": name_hint,
        "match_status": "UNMATCHED",
        "product_id": None,
        "oe_no": oe_raw,
        "name_cn": name_hint or "",
        "name_en": "",
        "package_type": "",
        "unit": "pcs",
        "standard_price": 0,
        "currency": "",
        "amount": 0,
    }


def _find_product(db: Session, oe_raw: str) -> tuple[Product | None, str]:
    """返回 (产品, 匹配级别)：精确规范化命中=MATCHED，模糊命中=SUBSTITUTED（待确认）。"""
    norm = normalize_oe(oe_raw)
    if not norm:
        return None, "UNMATCHED"
    # 1) OE 规范化精确命中
    link = (
        db.query(ProductOENumber)
        .join(Product, Product.id == ProductOENumber.product_id)
        .filter(ProductOENumber.oe_norm == norm, Product.deleted_at.is_(None))
        .first()
    )
    if link:
        return db.get(Product, link.product_id), "MATCHED"
    # 2) 模糊回退（输入片段包含于 OE 号）→ 待确认
    link = (
        db.query(ProductOENumber)
        .join(Product, Product.id == ProductOENumber.product_id)
        .filter(ProductOENumber.oe_norm.like(f"%{norm}%"), Product.deleted_at.is_(None))
        .first()
    )
    if link:
        return db.get(Product, link.product_id), "SUBSTITUTED"
    return None, "UNMATCHED"


def match_lines(db: Session, lines: list[dict]) -> list[dict]:
    """lines: [{oe, qty?, name?}]，返回匹配结果（含自动带价）。"""
    results = []
    for i, line in enumerate(lines, start=1):
        oe_raw = str(line.get("oe") or "").strip()
        qty = float(line.get("qty") or 0)
        name_hint = str(line.get("name") or "").strip()
        if not oe_raw and not name_hint:
            continue
        product, status = _find_product(db, oe_raw) if oe_raw else (None, "UNMATCHED")
        if not product and name_hint:
            # 名称模糊兜底 → 待确认
            product = (
                db.query(Product)
                .filter(
                    or_(
                        Product.name_cn.ilike(f"%{name_hint}%"),
                        Product.name_en.ilike(f"%{name_hint}%"),
                    ),
                    Product.deleted_at.is_(None),
                )
                .first()
            )
            if product:
                status = "SUBSTITUTED"
        results.append(_build_result(i, oe_raw, qty, name_hint, product, status))
    return results


def match_workbook(db: Session, file_obj) -> list[dict]:
    """从客户询价 Excel 匹配：自动识别 OE/数量/品名列。"""
    wb = load_workbook(file_obj, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    rows = ws.iter_rows(values_only=True)
    header = next(rows, None)
    colmap: dict[str, int] = {}
    if header:
        for idx, h in enumerate(header):
            key = str(h or "").strip().lower().replace("\n", " ")
            if key in _OE_HEADERS and "oe" not in colmap:
                colmap["oe"] = idx
            elif key in _QTY_HEADERS and "qty" not in colmap:
                colmap["qty"] = idx
            elif key in _NAME_HEADERS and "name" not in colmap:
                colmap["name"] = idx
    if "oe" not in colmap:
        colmap["oe"] = 0  # 容错：没有表头时第一列当 OE
    if "qty" not in colmap:
        colmap["qty"] = 1 if (header and len(header) > 1) else None

    lines = []
    for row in rows:
        def cell(key):
            i = colmap.get(key)
            if i is None or i >= len(row):
                return None
            v = row[i]
            return v.strip() if isinstance(v, str) else v

        oe = cell("oe")
        qty = cell("qty")
        name = cell("name")
        if not oe and not name:
            continue
        try:
            qty = float(qty or 0)
        except (TypeError, ValueError):
            qty = 0
        lines.append({"oe": str(oe or ""), "qty": qty, "name": str(name or "")})
    return match_lines(db, lines)
