"""询价匹配引擎：OE 号规范化精确命中 → 模糊回退 → 名称兜底；支持文本行与 Excel 导入。

性能口径（2026-12-06）：旧实现逐行查库，未命中还会 `LIKE '%…%'` 全表扫描，
且每行懒加载 `product.oe_numbers`。这里改为「一次载入 OE 索引 + 一次取产品快照
+ 纯内存匹配」，查询次数与行数无关，返回结构保持完全一致。
"""
from openpyxl import load_workbook
from sqlalchemy.orm import Session

from app.core.normalize import normalize_oe
from app.models.product import Product, ProductOENumber

_OE_HEADERS = {"oe", "oe号", "oe no", "oe no.", "oe号码", "型号", "编号"}
_QTY_HEADERS = {"qty", "quantity", "数量", "数量(pcs)", "pcs", "需求量"}
_NAME_HEADERS = {"name", "product name", "品名", "名称", "产品名称"}

_PRODUCT_COLS = (
    Product.id, Product.name_cn, Product.name_en, Product.package_type,
    Product.unit, Product.standard_price, Product.currency,
)


def _build_result(line_no: int, oe_raw: str, qty: float, name_hint: str,
                  product: dict | None, primary_oe: str, status: str = "MATCHED"):
    if product:
        return {
            "line_no": line_no,
            "oe_raw": oe_raw,
            "qty": qty,
            "name_hint": name_hint,
            "match_status": status,
            "product_id": product["id"],
            "oe_no": primary_oe or oe_raw,
            "name_cn": product["name_cn"],
            "name_en": product["name_en"],
            "package_type": product["package_type"],
            "unit": product["unit"] or "pcs",
            "standard_price": product["standard_price"],
            "currency": product["currency"],
            "amount": round((qty or 0) * (product["standard_price"] or 0), 2),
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


def _oe_index(db: Session):
    """一次载入 OE 目录：精确索引、模糊候选、每个产品的主 OE / 任一 OE。"""
    exact: dict[str, int] = {}
    fuzzy: list[tuple[str, int]] = []
    primary: dict[int, str] = {}
    any_oe: dict[int, str] = {}
    rows = db.query(
        ProductOENumber.oe_norm, ProductOENumber.oe_no,
        ProductOENumber.product_id, ProductOENumber.is_primary,
    ).all()
    for oe_norm, oe_no, product_id, is_primary in rows:
        norm = normalize_oe(oe_norm or oe_no or "")
        if not norm or not product_id:
            continue
        exact.setdefault(norm, product_id)
        fuzzy.append((norm, product_id))
        any_oe.setdefault(product_id, oe_no or "")
        if is_primary and product_id not in primary:
            primary[product_id] = oe_no or ""
    fuzzy.sort(key=lambda x: (x[1], x[0]))
    return exact, fuzzy, primary, any_oe


def _name_index(db: Session):
    return [
        (pid, cn or "", en or "")
        for pid, cn, en in db.query(Product.id, Product.name_cn, Product.name_en)
        .filter(Product.deleted_at.is_(None))
        .order_by(Product.id)
        .all()
    ]


def match_lines(db: Session, lines: list[dict]) -> list[dict]:
    """lines: [{oe, qty?, name?}]，返回匹配结果（含自动带价）。"""
    parsed = []
    for i, line in enumerate(lines, start=1):
        oe_raw = str(line.get("oe") or "").strip()
        qty = float(line.get("qty") or 0)
        name_hint = str(line.get("name") or "").strip()
        if not oe_raw and not name_hint:
            continue
        parsed.append((i, oe_raw, qty, name_hint, normalize_oe(oe_raw) if oe_raw else ""))

    exact, fuzzy, primary, any_oe = _oe_index(db)
    need_name = any(item[3] for item in parsed)
    names = _name_index(db) if need_name else []

    resolved = []
    matched_ids: set[int] = set()
    for line_no, oe_raw, qty, name_hint, norm in parsed:
        pid, status = None, "UNMATCHED"
        if norm:
            pid = exact.get(norm)
            if pid:
                status = "MATCHED"
            else:
                for oe_norm, candidate in fuzzy:
                    if norm in oe_norm:
                        pid, status = candidate, "SUBSTITUTED"
                        break
        if not pid and name_hint:
            hint = name_hint.lower()
            for candidate, cn, en in names:
                if hint in cn.lower() or hint in en.lower():
                    pid, status = candidate, "SUBSTITUTED"
                    break
        if pid:
            matched_ids.add(pid)
        resolved.append((line_no, oe_raw, qty, name_hint, pid, status))

    products: dict[int, dict] = {}
    if matched_ids:
        for row in db.query(*_PRODUCT_COLS).filter(
            Product.id.in_(matched_ids), Product.deleted_at.is_(None)
        ).all():
            products[row.id] = {
                "id": row.id, "name_cn": row.name_cn, "name_en": row.name_en,
                "package_type": row.package_type, "unit": row.unit,
                "standard_price": row.standard_price, "currency": row.currency,
            }

    results = []
    for line_no, oe_raw, qty, name_hint, pid, status in resolved:
        product = products.get(pid) if pid else None
        oe_no = (primary.get(pid) or any_oe.get(pid) or oe_raw) if pid else oe_raw
        results.append(_build_result(line_no, oe_raw, qty, name_hint, product, oe_no, status))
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
