"""客户版装箱单：国内 PL Excel 解析 → 产品库英文名映射 → QT 同风格 PDF（reportlab）。"""
import io
import re

from openpyxl import load_workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from app.core.normalize import normalize_oe

BLUE = colors.HexColor("#2563EB")
DARK = colors.HexColor("#1F2937")
GRAY = colors.HexColor("#6B7280")
CARD = colors.HexColor("#F3F5F9")
LINE = colors.HexColor("#E5EAF2")
ROWALT = colors.HexColor("#F7F9FC")

MARGIN = 32
PAGE_W, PAGE_H = A4

# CJK 字体（与 quote_pdf 相同策略）
import os

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

CJK_FONT = None
for _path in (
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simsun.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
):
    if os.path.exists(_path):
        try:
            pdfmetrics.registerFont(TTFont("CJK", _path, subfontIndex=0))
            CJK_FONT = "CJK"
            break
        except Exception:
            continue


def _font(text: str, bold: bool = False) -> str:
    if CJK_FONT and any(ord(ch) > 127 for ch in str(text or "")):
        return CJK_FONT
    return "Helvetica-Bold" if bold else "Helvetica"


def _fit(text, n):
    s = str(text or "")
    return s if len(s) <= n else s[: n - 1] + "…"


def parse_domestic_pl(file_obj) -> dict:
    """解析国内装箱单 Excel：明细行 + 整票箱数/尺寸/重量。"""
    wb = load_workbook(file_obj, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    items = []
    ctn = length = width = height = weight = None
    for row in rows:
        if not row:
            continue
        a = row[0] if len(row) > 0 else None
        if isinstance(a, (int, float)) and not isinstance(a, bool):
            items.append(
                {
                    "no": int(a),
                    "name_cn": str(row[1] or "").strip(),
                    "oe_no": str(row[2] or "").strip(),
                    "qty": float(row[3] or 0),
                }
            )
        else:
            # 整票信息（合并单元格取首个非空值）
            for idx, val in enumerate(row):
                if val is None:
                    continue
                if idx == 4 and ctn is None:
                    ctn = int(val) if isinstance(val, (int, float)) else None
                elif idx == 5 and length is None:
                    length = float(val) if isinstance(val, (int, float)) else None
                elif idx == 6 and width is None:
                    width = float(val) if isinstance(val, (int, float)) else None
                elif idx == 7 and height is None:
                    height = float(val) if isinstance(val, (int, float)) else None
                elif idx == 9 and weight is None and isinstance(val, (int, float)):
                    weight = float(val)
    cbm = round((length or 0) * (width or 0) * (height or 0), 3) if length else None
    return {
        "items": items,
        "ctn": ctn or 1,
        "length": length,
        "width": width,
        "height": height,
        "cbm": cbm,
        "weight": weight,
    }


def build_pl_pdf(data: dict, company: dict) -> bytes:
    """data: {pl_no, date, buyer_name, buyer_contact, buyer_address,
    items:[{no,name_en,oe_no,qty,ctn_no}], ctn, length,width,height,cbm,weight, footer_note}"""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setTitle(data.get("pl_no", "PACKING LIST"))

    items = data.get("items", [])
    total_qty = sum(i.get("qty", 0) or 0 for i in items)

    def header():
        y = PAGE_H - MARGIN - 14
        c.setFillColor(BLUE)
        c.setFont("Helvetica-Bold", 14.5)
        c.drawString(MARGIN, y, company.get("name", ""))
        c.setFillColor(DARK)
        c.setFont("Helvetica-Bold", 15)
        c.drawRightString(PAGE_W - MARGIN, y, "PACKING LIST")
        c.setFillColor(GRAY)
        c.setFont("Helvetica", 8.5)
        c.drawString(
            MARGIN,
            y - 12,
            f'{company.get("country", "")}   |   Tel: {company.get("tel", "")}   |   Email: {company.get("email", "")}',
        )
        c.setStrokeColor(BLUE)
        c.setLineWidth(2)
        c.line(MARGIN, y - 22, PAGE_W - MARGIN, y - 22)
        return y - 40

    def card_box(x, y, w, h, title, lines):
        c.setFillColor(CARD)
        c.setStrokeColor(LINE)
        c.setLineWidth(0.6)
        c.rect(x, y - h, w, h, fill=1, stroke=1)
        c.setFillColor(BLUE)
        c.setFont("Helvetica-Bold", 7.5)
        c.drawString(x + 8, y - 12, title)
        ty = y - 26
        for text, bold in lines:
            c.setFillColor(DARK if bold else GRAY)
            c.setFont(_font(text, bold), 9 if bold else 7.5)
            c.drawString(x + 8, ty, _fit(text, 52))
            ty -= 12

    def meta_cards(y, defs):
        gap = 6
        n = len(defs)
        w = (PAGE_W - 2 * MARGIN - gap * (n - 1)) / n
        for i, (label, value) in enumerate(defs):
            x = MARGIN + i * (w + gap)
            c.setFillColor(CARD)
            c.setStrokeColor(LINE)
            c.rect(x, y - 34, w, 34, fill=1, stroke=1)
            c.setFillColor(GRAY)
            c.setFont("Helvetica-Bold", 7)
            c.drawCentredString(x + w / 2, y - 12, label)
            c.setFillColor(DARK)
            c.setFont(_font(value, True), 10)
            c.drawCentredString(x + w / 2, y - 26, _fit(value, 22))
        return y - 42

    y = header()
    half = (PAGE_W - 2 * MARGIN - 10) / 2
    card_box(
        MARGIN, y, half, 50, "SELLER",
        [(company.get("name", ""), True), (f'{company.get("contact", "")}  |  {company.get("tel", "")}', False), (company.get("email", ""), False)],
    )
    card_box(
        MARGIN + half + 10, y, half, 50, "BUYER",
        [(data.get("buyer_name", ""), True), (data.get("buyer_contact", ""), False), (data.get("buyer_address", ""), False)],
    )
    y -= 62

    y = meta_cards(
        y,
        [
            ("PL NO.", data.get("pl_no", "")),
            ("DATE", data.get("date", "")),
            ("TOTAL QTY", f"{total_qty:,.0f} PCS"),
            ("TOTAL CTN.", f'{data.get("ctn", 1)}'),
        ],
    )
    y -= 4

    cols = [("#", 30, "center"), ("PART NAME", 230, "left"), ("OE NO.", 110, "left"), ("QTY", 80, "right"), ("CTN.", 80, "center")]
    c.setFillColor(BLUE)
    c.rect(MARGIN, y - 18, PAGE_W - 2 * MARGIN, 18, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 8)
    x = MARGIN
    for label, w, align in cols:
        if align == "center":
            c.drawCentredString(x + w / 2, y - 12.5, label)
        elif align == "right":
            c.drawRightString(x + w - 6, y - 12.5, label)
        else:
            c.drawString(x + 6, y - 12.5, label)
        x += w
    y -= 18

    row_h = 14.5
    for idx, it in enumerate(items, start=1):
        if y - row_h < 170:
            c.showPage()
            y = header() - 6
            c.setFillColor(BLUE)
            c.rect(MARGIN, y - 18, PAGE_W - 2 * MARGIN, 18, fill=1, stroke=0)
            y -= 18
        if idx % 2 == 0:
            c.setFillColor(ROWALT)
            c.rect(MARGIN, y - row_h, PAGE_W - 2 * MARGIN, row_h, fill=1, stroke=0)
        c.setStrokeColor(LINE)
        c.setLineWidth(0.4)
        c.line(MARGIN, y - row_h, PAGE_W - MARGIN, y - row_h)
        values = [
            (str(it.get("no", idx)), "center"),
            (_fit(it.get("name_en") or it.get("name_cn"), 36), "left"),
            (it.get("oe_no", ""), "left"),
            (f'{it.get("qty", 0):g}', "right"),
            (str(it.get("ctn_no", data.get("ctn", 1))), "center"),
        ]
        x = MARGIN
        for (val, align), (_, w, _) in zip(values, cols):
            c.setFillColor(DARK)
            c.setFont(_font(val), 8)
            if align == "center":
                c.drawCentredString(x + w / 2, y - 10, _fit(val, 16))
            elif align == "right":
                c.drawRightString(x + w - 6, y - 10, val)
            else:
                c.drawString(x + 6, y - 10, val)
            x += w
        y -= row_h

    # 表内合计行
    c.setStrokeColor(DARK)
    c.setLineWidth(1)
    c.line(MARGIN, y - 16, PAGE_W - MARGIN, y - 16)
    c.setFillColor(DARK)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawRightString(MARGIN + 260, y - 11, f"TOTAL ({len(items)} items)")
    c.drawRightString(MARGIN + 340, y - 11, f"{total_qty:,.0f}")
    c.drawCentredString(MARGIN + 445, y - 11, str(data.get("ctn", 1)))
    y -= 30

    # 汇总块
    summary = [
        ("Total quantity", f"{total_qty:,.0f} PCS"),
        ("Total cartons", f'{data.get("ctn", 1)} CTN.'),
        ("Measurement (L×W×H)", f'{data.get("length")} × {data.get("width")} × {data.get("height")} M'),
        ("Total CBM", f'{data.get("cbm") or 0:.3f}'),
    ]
    for label, value in summary:
        c.setFillColor(GRAY)
        c.setFont("Helvetica", 9)
        c.drawRightString(PAGE_W - MARGIN - 130, y, label)
        c.setFillColor(DARK)
        c.drawRightString(PAGE_W - MARGIN, y, value)
        y -= 15
    c.setStrokeColor(DARK)
    c.line(PAGE_W - MARGIN - 170, y + 12, PAGE_W - MARGIN, y + 12)
    c.setFont("Helvetica-Bold", 11)
    c.setFillColor(DARK)
    c.drawRightString(PAGE_W - MARGIN - 130, y, "TOTAL WEIGHT")
    c.drawRightString(PAGE_W - MARGIN, y, f'{data.get("weight") or 0:g} KG')

    y -= 30
    c.setFillColor(GRAY)
    c.setFont("Helvetica-Oblique", 7.5)
    note = data.get("footer_note") or company.get("doc_pl_footer_note") or "This packing list is generated from shipment data. Please report any discrepancy within 7 days after receipt."
    c.drawCentredString(PAGE_W / 2, y, _fit(note, 110))
    c.setFont("Helvetica", 7.5)
    c.drawCentredString(
        PAGE_W / 2,
        y - 11,
        f'{company.get("name", "")}  |  {company.get("tel", "")}  |  {company.get("email", "")}',
    )

    # ---- 分箱明细（多箱时输出） ----
    cartons = data.get("cartons") or []
    if len(cartons) > 1:
        y -= 30
        if y < 120:
            c.showPage()
            y = header() - 6
        c.setFillColor(DARK)
        c.setFont("Helvetica-Bold", 9.5)
        c.drawString(MARGIN, y, "CARTON DETAILS")
        y -= 14
        c.setFillColor(BLUE)
        c.rect(MARGIN, y - 15, PAGE_W - 2 * MARGIN, 15, fill=1, stroke=0)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 7.5)
        for label, x in (("C/NO.", MARGIN + 8), ("SIZE (L×W×H M)", MARGIN + 70), ("G.W. (KG)", MARGIN + 220), ("NOTE", MARGIN + 300)):
            c.drawString(x, y - 10.5, label)
        y -= 15
        for ct in cartons:
            c.setFillColor(DARK)
            c.setFont(_font(ct.get("ctn_no"), False), 7.5)
            c.drawString(MARGIN + 8, y - 10, str(ct.get("ctn_no", "")))
            size = " × ".join(f"{ct.get(k, 0):g}" for k in ("length", "width", "height"))
            c.drawString(MARGIN + 70, y - 10, size)
            c.drawString(MARGIN + 220, y - 10, f"{ct.get('weight') or 0:g}")
            c.drawString(MARGIN + 300, y - 10, _fit(ct.get("note", ""), 30))
            c.setStrokeColor(LINE)
            c.setLineWidth(0.4)
            c.line(MARGIN, y, PAGE_W - MARGIN, y)
            y -= 13

    # 电子签章（右下）
    from app.services.company import draw_seal

    draw_seal(c, company, PAGE_W - MARGIN - 92, 46, 88)

    c.save()
    return buf.getvalue()
