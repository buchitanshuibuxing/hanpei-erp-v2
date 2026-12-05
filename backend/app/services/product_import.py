"""产品 Excel 批量导入：表头容错（中英文），按编码 upsert，OE 号规范化去重。"""
import re

from openpyxl import load_workbook
from sqlalchemy.orm import Session

from app.core.normalize import normalize_oe
from app.models.product import Category, Product, ProductOENumber

HEADER_MAP = {
    "code": "code", "编码": "code", "产品编码": "code", "货号": "code",
    "name_cn": "name_cn", "中文名": "name_cn", "品名": "name_cn", "名称": "name_cn", "产品名称": "name_cn",
    "name_en": "name_en", "英文名": "name_en", "english name": "name_en",
    "oe": "oe", "oe号": "oe", "oe no": "oe", "oe no.": "oe", "oe号码": "oe",
    "package_type": "package_type", "包装": "package_type", "包装方式": "package_type", "package": "package_type",
    "unit": "unit", "单位": "unit",
    "standard_price": "standard_price", "标准价": "standard_price", "价格": "standard_price", "price": "standard_price",
    "单价": "standard_price", "售价": "standard_price", "报价": "standard_price", "unit price": "standard_price",
    "unit_price": "standard_price", "price(sar)": "standard_price", "price(usd)": "standard_price", "usd": "standard_price",
    "inner_qty": "inner_qty", "内盒数": "inner_qty",
    "carton_qty": "carton_qty", "每箱数": "carton_qty", "装箱数": "carton_qty",
    "net_weight": "net_weight", "净重": "net_weight",
    "gross_weight": "gross_weight", "毛重": "gross_weight",
    "carton_volume": "carton_volume", "体积": "carton_volume", "箱体积": "carton_volume",
    "category": "category", "分类": "category",
    "brand_grade": "brand_grade", "品牌": "brand_grade", "等级": "brand_grade", "品质": "brand_grade",
    "remark": "remark", "备注": "remark",
}


def _norm_header(h) -> str:
    return str(h or "").strip().lower().replace("\n", " ").replace("　", " ")


def _to_float(v):
    try:
        return float(v) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _to_int(v):
    try:
        return int(float(v)) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None


def import_products(db: Session, file_obj) -> dict:
    """从 Excel 第一个工作表导入产品。返回统计与错误信息。"""
    wb = load_workbook(file_obj, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    rows = ws.iter_rows(values_only=True)
    header = next(rows, None)
    if not header:
        return {"created": 0, "updated": 0, "oe_added": 0, "errors": ["表格为空"]}

    colmap: dict[str, int] = {}
    for idx, h in enumerate(header):
        key = HEADER_MAP.get(_norm_header(h))
        if key and key not in colmap:
            colmap[key] = idx
    if "code" not in colmap and "name_cn" not in colmap:
        return {"created": 0, "updated": 0, "oe_added": 0,
                "errors": ["未识别到『编码/品名』列，请使用标准模板下载后填写"]}

    created = updated = oe_added = 0
    errors: list[str] = []

    def cell(row, key):
        i = colmap.get(key)
        if i is None or i >= len(row):
            return None
        v = row[i]
        return v.strip() if isinstance(v, str) else v

    for row_no, row in enumerate(rows, start=2):
        code = cell(row, "code")
        name_cn = cell(row, "name_cn")
        if not code and not name_cn:
            continue
        code = str(code or "").strip() or f"AUTO-{row_no}"
        try:
            product = (
                db.query(Product)
                .filter(Product.code == code, Product.deleted_at.is_(None))
                .first()
            )
            fields = {
                "name_cn": str(name_cn or code),
                "name_en": str(cell(row, "name_en") or ""),
                "brand_grade": str(cell(row, "brand_grade") or ""),
                "unit": str(cell(row, "unit") or "pcs"),
                "package_type": str(cell(row, "package_type") or ""),
                "inner_qty": _to_int(cell(row, "inner_qty")),
                "carton_qty": _to_int(cell(row, "carton_qty")),
                "net_weight": _to_float(cell(row, "net_weight")),
                "gross_weight": _to_float(cell(row, "gross_weight")),
                "carton_volume": _to_float(cell(row, "carton_volume")),
                "standard_price": _to_float(cell(row, "standard_price")) or 0,
                "remark": str(cell(row, "remark") or ""),
            }
            if product:
                for k, v in fields.items():
                    setattr(product, k, v)
                updated += 1
            else:
                product = Product(code=code, **fields)
                db.add(product)
                db.flush()
                created += 1

            # 分类（按名称挂接/新建）
            cat_name = cell(row, "category")
            if cat_name:
                cat_name = str(cat_name).strip()
                cat = db.query(Category).filter(Category.name == cat_name).first()
                if not cat:
                    cat = Category(name=cat_name)
                    db.add(cat)
                    db.flush()
                product.category_id = cat.id

            # OE 号（支持逗号/空格分隔多个），规范化去重
            oe_val = cell(row, "oe")
            if oe_val:
                for oe_raw in re.split(r"[,，;；/|]+|\s+", str(oe_val)):
                    oe_raw = oe_raw.strip()
                    if not oe_raw:
                        continue
                    norm = normalize_oe(oe_raw)
                    if not norm:
                        continue
                    exists = (
                        db.query(ProductOENumber)
                        .filter(
                            ProductOENumber.product_id == product.id,
                            ProductOENumber.oe_norm == norm,
                        )
                        .first()
                    )
                    if not exists:
                        db.add(
                            ProductOENumber(
                                product_id=product.id,
                                oe_no=oe_raw,
                                oe_norm=norm,
                                oe_type="OE",
                                is_primary=True,
                            )
                        )
                        oe_added += 1
        except Exception as exc:  # 单行错误不中断整体导入
            errors.append(f"第 {row_no} 行导入失败：{exc}")

    db.commit()
    return {"created": created, "updated": updated, "oe_added": oe_added, "errors": errors}
