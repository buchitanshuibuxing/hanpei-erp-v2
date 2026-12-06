"""QT 报价单 PDF 生成：复刻现有报价单版式（报告级 A4，纯 reportlab，无外部依赖）。"""
import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

BLUE = colors.HexColor("#2563EB")
DARK = colors.HexColor("#1F2937")
GRAY = colors.HexColor("#6B7280")
CARD = colors.HexColor("#F3F5F9")
LINE = colors.HexColor("#E5EAF2")
ROWALT = colors.HexColor("#F7F9FC")
RED = colors.HexColor("#DC2626")

MARGIN = 32
PAGE_W, PAGE_H = A4

# CJK 字体：优先系统字体（Windows 微软雅黑 / Linux Noto CJK），缺失时中文退化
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
    """含非拉丁字符时使用 CJK 字体（加粗由同字体承担）。"""
    if CJK_FONT and any(ord(ch) > 127 for ch in str(text or "")):
        return CJK_FONT
    return "Helvetica-Bold" if bold else "Helvetica"


def _fit(text, max_chars: int) -> str:
    s = str(text or "")
    return s if len(s) <= max_chars else s[: max_chars - 1] + "…"


def _money(currency: str, value: float) -> str:
    return f"{currency} {value:,.2f}"


def build_quote_pdf(q, items, company: dict, bank=None, doc_title=None, doc_subtitle=None) -> bytes:
    """q: Quotation ORM；items: QuotationItem 列表；company/bank: 抬头与银行信息字典。

    未显式传标题时从单证模板配置读取；显式传值（如商业发票 CI）保持调用方口径。
    """
    doc_title = doc_title if doc_title is not None else (company.get("doc_quote_title") or "QUOTATION")
    doc_subtitle = doc_subtitle if doc_subtitle is not None else (company.get("doc_quote_subtitle") or "PROFORMA INVOICE")
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setTitle(q.quote_no)

    currency = q.currency or "USD"
    subtotal = round(sum(i.amount or 0 for i in items), 2)
    discount = round(subtotal * (q.discount_pct or 0) / 100, 2)
    total = round(subtotal - discount, 2)

    def header():
        y = PAGE_H - MARGIN - 14
        c.setFillColor(BLUE)
        c.setFont("Helvetica-Bold", 14.5)
        c.drawString(MARGIN, y, company.get("name", ""))
        c.setFillColor(DARK)
        c.setFont("Helvetica-Bold", 15)
        c.drawRightString(PAGE_W - MARGIN, y, doc_title)
        c.setFillColor(GRAY)
        c.setFont("Helvetica", 8.5)
        c.drawRightString(PAGE_W - MARGIN, y - 11, doc_subtitle)
        c.setFont("Helvetica", 8.5)
        extra = ""
        if company.get("company_address"):
            extra += f'   |   {company.get("company_address")}'
        if company.get("company_website"):
            extra += f'   |   Web: {company.get("company_website")}'
        c.drawString(
            MARGIN,
            y - 12,
            f'{company.get("country", "")}   |   Tel: {company.get("tel", "")}   |   Email: {company.get("email", "")}{extra}',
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
        first = True
        for text, bold in lines:
            c.setFillColor(DARK if bold else GRAY)
            c.setFont(_font(text, bold), 9 if bold else 7.5)
            c.drawString(x + 8, ty, _fit(text, 60))
            ty -= 12
            first = False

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
            c.setFont("Helvetica-Bold", 9.5)
            c.drawCentredString(x + w / 2, y - 26, _fit(value, 22))
        return y - 42

    def table_header(y):
        cols = [
            ("#", 22, "center"),
            ("OE NO.", 78, "left"),
            ("PRODUCT NAME", 170, "left"),
            ("PACKAGE", 58, "left"),
            ("UNIT", 30, "center"),
            ("QTY", 36, "right"),
            ("UNIT PRICE", 62, "right"),
            ("AMOUNT", 70, "right"),
        ]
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
        return y - 18, cols

    # ---- 页面 1 ----
    y = header()

    half = (PAGE_W - 2 * MARGIN - 10) / 2
    card_box(
        MARGIN,
        y,
        half,
        62,
        "SELLER",
        [
            (company.get("name", ""), True),
            (f'{company.get("contact", "")}  |  {company.get("tel", "")}', False),
            (company.get("email", ""), False),
            (company.get("country", ""), False),
        ],
    )
    buyer_lines = [
        (q.buyer_name or "", True),  # 阿拉伯文暂无内置字形，PDF 先显示拉丁名（UI 全量保留）
        (q.buyer_contact or q.buyer_phone, False),
        (q.buyer_address, False),
    ]
    card_box(MARGIN + half + 10, y, half, 62, "BUYER", buyer_lines)
    y -= 74

    y = meta_cards(
        y,
        [
            ("QUOTE NO.", q.quote_no),
            ("DATE", (q.created_at or "").strftime("%b %d, %Y") if q.created_at else ""),
            ("VALID UNTIL", q.valid_until.strftime("%b %d, %Y") if q.valid_until else ""),
            ("CURRENCY", currency),
        ],
    )
    y = meta_cards(
        y,
        [
            ("TRADE TERMS", q.trade_terms),
            ("LOADING PORT", q.loading_port),
            ("DESTINATION", q.destination),
            ("DELIVERY", f"{q.delivery_days} days"),
        ],
    )
    y -= 6

    # ---- 明细表（超长自动分页，表头重复） ----
    y, cols = table_header(y)
    row_h = 14.5
    for idx, item in enumerate(items, start=1):
        if y - row_h < 150:  # 空间不足换页
            c.showPage()
            y = header() - 6
            y, cols = table_header(y)
        if idx % 2 == 0:
            c.setFillColor(ROWALT)
            c.rect(MARGIN, y - row_h, PAGE_W - 2 * MARGIN, row_h, fill=1, stroke=0)
        c.setStrokeColor(LINE)
        c.setLineWidth(0.4)
        c.line(MARGIN, y - row_h, PAGE_W - MARGIN, y - row_h)
        values = [
            (str(idx), "center"),
            (item.oe_no, "left"),
            (_fit(item.name_snapshot, 30), "left"),
            (_fit(item.package_snapshot, 11), "left"),
            (item.unit, "center"),
            (f"{item.qty:g}", "right"),
            (_money(currency, item.unit_price), "right"),
            (_money(currency, item.amount), "right"),
        ]
        x = MARGIN
        for (val, align), (_, w, _) in zip(values, cols):
            c.setFillColor(BLUE if align == "left" and val == item.oe_no else DARK)
            c.setFont(_font(val), 8)
            if align == "center":
                c.drawCentredString(x + w / 2, y - 10, _fit(val, 14))
            elif align == "right":
                c.drawRightString(x + w - 6, y - 10, val)
            else:
                c.drawString(x + 6, y - 10, val)
            x += w
        y -= row_h

    # ---- 合计 ----
    y -= 8
    c.setFillColor(GRAY)
    c.setFont("Helvetica", 9)
    c.drawRightString(PAGE_W - MARGIN - 132, y, "Subtotal")
    c.setFillColor(DARK)
    c.drawRightString(PAGE_W - MARGIN, y, _money(currency, subtotal))
    y -= 15
    c.setFillColor(GRAY)
    c.drawRightString(PAGE_W - MARGIN - 132, y, f"Discount ({q.discount_pct:g}%)")
    c.setFillColor(RED)
    c.drawRightString(PAGE_W - MARGIN, y, "-" + _money(currency, discount))
    y -= 20
    c.setStrokeColor(DARK)
    c.setLineWidth(1)
    c.line(PAGE_W - MARGIN - 170, y + 12, PAGE_W - MARGIN, y + 12)
    c.setFillColor(DARK)
    c.setFont("Helvetica-Bold", 11.5)
    c.drawRightString(PAGE_W - MARGIN - 132, y, "TOTAL")
    c.drawRightString(PAGE_W - MARGIN, y, _money(currency, total))
    y -= 30

    # ---- 付款条款 / 银行信息 ----
    if y < 130:
        c.showPage()
        y = header() - 6
    pay_lines = [
        (
            f"{term.get('pct', 0):g}% ({_money(currency, round(total * (term.get('pct', 0) or 0) / 100, 2))}) - {term.get('label', '')}",
            False,
        )
        for term in (q.payment_terms or [])
    ] or [(company.get("doc_payment_default") or "100% Before shipment", False)]
    bank_lines = []
    if bank:
        bank_lines = [
            (f"Beneficiary: {bank.beneficiary}", False),
            (f"Bank: {bank.bank_name}", False),
            (f"Bank Address: {bank.bank_address}", False),
            (f"SWIFT: {bank.swift}", False),
            (f"Account: {bank.account_no}", False),
        ]
    box_h = 26 + max(len(pay_lines), len(bank_lines)) * 12
    card_box(MARGIN, y, half, box_h, "PAYMENT TERMS", pay_lines)
    card_box(MARGIN + half + 10, y, half, box_h, "BANK DETAILS", bank_lines)
    y -= box_h + 26

    # ---- 页脚 ----
    c.setFillColor(GRAY)
    c.setFont("Helvetica-Oblique", 7.5)
    valid_until = q.valid_until.strftime("%b %d, %Y") if q.valid_until else "the expiry date"
    note = q.footer_note or (
        company.get("doc_footer_note_en")
        or "This quotation is valid until {valid_until}. Prices are subject to change after the expiry date."
    ).replace("{valid_until}", valid_until)
    c.drawCentredString(PAGE_W / 2, y, _fit(note, 110))
    c.setFont("Helvetica", 7.5)
    c.drawCentredString(
        PAGE_W / 2,
        y - 11,
        f'{company.get("name", "")}  |  {company.get("tel", "")}  |  {company.get("email", "")}',
    )

    # 电子签章（合成在输出副本，右下）
    from app.services.company import draw_seal

    draw_seal(c, company, PAGE_W - MARGIN - 92, 52, 88)

    c.save()
    return buf.getvalue()


# ================= 阿拉伯语报价单（RTL） =================
def _ensure_ar_font() -> str:
    import os

    for p in (
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\arialuni.ttf",
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if os.path.exists(p):
            name = "ArabicFont"
            if name not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(name, p))
            return name
    return "Helvetica"


def _ar(text: str) -> str:
    """阿语字形整形 + 双向（reportlab 不做 shaping，需预处理）。"""
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display

        return get_display(arabic_reshaper.reshape(str(text)))
    except Exception:
        return str(text)


def _split_runs(text: str):
    """按文字体系分段：ar=阿语 / cjk=中文 / lat=拉丁数字其他。"""
    import re as _re

    runs = []
    for ch in str(text):
        o = ord(ch)
        if 0x0600 <= o <= 0x06FF or 0x0750 <= o <= 0x077F or 0xFB50 <= o <= 0xFDFF or 0xFE70 <= o <= 0xFEFF:
            kind = "ar"
        elif 0x4E00 <= o <= 0x9FFF or 0x3000 <= o <= 0x303F or 0xFF00 <= o <= 0xFFEF:
            kind = "cjk"
        else:
            kind = "lat"
        if runs and runs[-1][0] == kind:
            runs[-1][1] += ch
        else:
            runs.append([kind, ch])
    return [(k, s) for k, s in runs]


def _draw_rtl(c, x_right, y, text, size=9, color=None, ar_font="ArabicFont"):
    """RTL 混排绘制：阿语段整形、中文段用 CJK、拉丁段原样；整体从右往左排，段内 LTR 不反转。"""
    from reportlab.lib import colors as _colors
    from reportlab.pdfbase import pdfmetrics as _pm

    if color is not None:
        c.setFillColor(color)
    x = x_right
    prev_kind = None
    for kind, seg in _split_runs(text):
        if kind == "ar":
            t, f = _ar(seg), ar_font
        elif kind == "cjk":
            t = seg
            f = "CJK" if "CJK" in _pm.getRegisteredFontNames() else "Helvetica"
        else:
            t, f = seg, "Helvetica"
        w = _pm.stringWidth(t, f, size)
        x -= w
        if prev_kind is not None and kind != prev_kind:
            x -= 1.5  # 段间留呼吸缝
        c.setFont(f, size)
        c.drawString(x, y, t)
        prev_kind = kind


def build_quote_pdf_ar(q, items, company, bank) -> bytes:
    """阿拉伯语版报价单：RTL 表头/条款，数字与 OE 号保持 LTR。"""
    import io

    from reportlab.lib import colors

    font = _ensure_ar_font()
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    W, H = A4
    M = 30

    DARK = colors.HexColor("#0F172A")
    BLUE = colors.HexColor("#2563EB")
    GRAY = colors.HexColor("#64748B")
    LINE = colors.HexColor("#E5EAF2")

    def ar(x_right, y, text, size=10, color=DARK, f=None):
        _draw_rtl(c, x_right, y, text, size, color, ar_font=font)

    # 抬头
    ar(W - M, H - 50, company.get("name_ar") or company.get("name", ""), 15, DARK)
    ar(W - M, H - 66, f'{company.get("tel", "")} | {company.get("email", "")}', 8, GRAY)
    c.setFillColor(BLUE)
    c.rect(M, H - 100, W - 2 * M, 2.5, fill=1, stroke=0)
    ar(W - M, H - 128, "عرض سعر", 20, BLUE)

    ar(W - M, H - 152, f"العميل: {q.buyer_name_ar or q.buyer_name}", 10)
    ar(W - M, H - 168, f"التاريخ: {q.created_at.strftime('%Y-%m-%d') if q.created_at else ''}", 10)
    if q.valid_until:
        ar(W - M, H - 184, f"صالح حتى: {q.valid_until.strftime('%Y-%m-%d')}", 10)
    c.setFillColor(GRAY)
    c.setFont(font, 9)
    c.drawString(M, H - 128, f"No. {q.quote_no}")
    c.drawString(M, H - 144, f"CUR: {q.currency}")

    # 明细表（RTL：从右往左列）
    y = H - 210
    cols = {
        "amount": M + 20,
        "price": M + 100,
        "qty": M + 175,
        "oe": M + 255,
        "desc": W - M - 100,
        "no": W - M - 10,
    }
    c.setFillColor(BLUE)
    c.rect(M, y - 16, W - 2 * M, 18, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont(font, 8.5)
    for key, label in (("no", "م"), ("desc", "البيان"), ("oe", "رقم القطعة"), ("qty", "الكمية"), ("price", "السعر"), ("amount", "الإجمالي")):
        if key in ("qty", "price", "amount"):
            c.drawRightString(cols[key] + 55, y - 11, _ar(label))
        elif key == "desc":
            c.drawRightString(cols[key] + 75, y - 11, _ar(label))
        else:
            c.drawRightString(cols[key], y - 11, _ar(label))
    y -= 18

    for idx, it in enumerate(items, start=1):
        if y < 120:
            c.showPage()
            y = H - 60
        c.setFillColor(DARK)
        c.setFont(font, 8.5)
        c.drawRightString(cols["no"], y - 11, str(idx))
        ar(cols["desc"] + 75, y - 11, (it.name_snapshot or "")[:42], 8.5, DARK)
        c.setFont("Helvetica", 8.5)  # OE/数字 LTR
        c.drawRightString(cols["oe"] + 55, y - 11, it.oe_no or "")
        c.drawRightString(cols["qty"] + 55, y - 11, f"{it.qty:g}")
        c.drawRightString(cols["price"] + 55, y - 11, f"{it.unit_price:,.2f}")
        c.drawRightString(cols["amount"] + 55, y - 11, f"{it.amount:,.2f}")
        c.setStrokeColor(LINE)
        c.setLineWidth(0.4)
        c.line(M, y - 2, W - M, y - 2)
        y -= 16

    # 合计
    y -= 12
    for label, val in (
        ("الإجمالي", q.subtotal),
        ("الخصم %", q.discount_pct),
        ("الصافي", q.total),
    ):
        ar(W - M - 200, y, label, 9.5, DARK)
        c.setFillColor(BLUE if label == "الصافي" else DARK)
        c.setFont("Helvetica", 10 if label == "الصافي" else 9.5)
        c.drawRightString(W - M, y, f"{val:,.2f}")
        y -= 17

    # 条款（禁止二次整形：terms 原文传入混排）
    y -= 10
    terms_txt = " / ".join(
        f"{t.get('pct', '')}% {t.get('label', '')}".strip()
        for t in (q.payment_terms or [])
        if isinstance(t, dict)
    ) or (company.get("doc_terms_default") or "T/T 30% deposit, 70% before shipment")
    ar(W - M, y, f"شروط الدفع: {terms_txt}", 9)
    ar(W - M, y - 16, f"مواعيد التسليم: {q.delivery_days or ''}", 9)
    ar(W - M, y - 32, f"ميناء التحميل: {q.loading_port or ''}", 9)

    # 页脚 + 签章
    ar(W - M, 52, company.get("doc_footer_note_ar") or "الأسعار بالريال السعودي ما لم يُذكر خلاف ذلك · الأسعار قابلة للتغيير بعد انتهاء الصلاحية", 7.5, GRAY)
    from app.services.company import draw_seal

    draw_seal(c, company, M + 10, 44, 88)

    c.save()
    return buf.getvalue()
