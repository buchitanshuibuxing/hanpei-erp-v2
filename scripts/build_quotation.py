import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
"""Build a sample customer quotation (QT style, refined) with live formulas."""
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Border, Side, Alignment

OUT = os.path.join(ROOT, 'output', '报价单样式样张-QT20261117001.xlsx')

BLUE = "2563EB"
DARK = "1F2937"
GRAY = "6B7280"
CARD = "F3F5F9"
ROWALT = "F7F9FC"
LINE = "E5EAF2"

items = [
    ("21020-04002", "BEARING PAIR SET-CRANKSHAFT", "Hyundai", "pcs", 20, 4.40),
    ("21020-2B002", "crankshaft bearing shell", "Hyundai", "pcs", 20, 4.40),
    ("21810-AA000", "Claw pad R", "Hyundai", "pcs", 20, 38.50),
    ("22441-03050", "valve cover gasket", "Hyundai", "pcs", 100, 6.60),
    ("23040-03AA0", "piston ring", "Hyundai", "pcs", 20, 22.00),
    ("23124-2B020", "crankshaft pulley", "Hyundai", "pcs", 10, 35.75),
    ("24355-03011", "Oil control valve - inlet", "Hyundai", "pcs", 30, 22.00),
    ("25100-03011", "water pump", "Hyundai", "pcs", 20, 30.25),
    ("25212-03980", "generator belt", "Hyundai", "pcs", 40, 15.40),
    ("25329-1R200", "Water tank inlet", "Hyundai", "pcs", 20, 6.60),
    ("25500-23010", "thermostat", "Hyundai", "pcs", 50, 8.25),
    ("28113-3X000", "air filter", "Hyundai", "pcs", 50, 5.50),
]

wb = Workbook()
ws = wb.active
ws.title = "Quotation"

for col, w in {"A": 5, "B": 12, "C": 27, "D": 12.5, "E": 7, "F": 8, "G": 10.5, "H": 14}.items():
    ws.column_dimensions[col].width = w

def font(size=10, bold=False, color=DARK, italic=False):
    return Font(name="Calibri", size=size, bold=bold, color=color, italic=italic)

fill = lambda h: PatternFill("solid", fgColor=h)
thin = Side(style="thin", color=LINE)
med = Side(style="medium", color=BLUE)
border_all = Border(left=thin, right=thin, top=thin, bottom=thin)

def style_range(rng, fill_color=None, border=None):
    for row in ws[rng]:
        for c in row:
            if fill_color:
                c.fill = fill(fill_color)
            if border:
                c.border = border

def box(ws, rows, col_span, lines):
    """rows: (r_start, r_end); col_span: (c1_letter, c2_letter)"""
    c1, c2 = col_span
    rng = f"{c1}{rows[0]}:{c2}{rows[1]}"
    style_range(rng, CARD, border_all)
    r = rows[0]
    for text, f in lines:
        ws.merge_cells(f"{c1}{r}:{c2}{r}")
        cell = ws[f"{c1}{r}"]
        cell.value = text
        cell.font = f
        cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        r += 1

# ---- header ----
ws.row_dimensions[1].height = 28
ws.merge_cells("A1:D1")
c = ws["A1"]
c.value = "Beijing Hanpei International Trade Co., Ltd"
c.font = font(14.5, bold=True, color=BLUE)
ws.merge_cells("F1:H1")
c = ws["F1"]
c.value = "QUOTATION"
c.font = font(15, bold=True)
c.alignment = Alignment(horizontal="right", vertical="center")
ws.row_dimensions[2].height = 14
ws.merge_cells("A2:E2")
c = ws["A2"]
c.value = "China   |   Tel: +86 13522862025   |   Email: 1183315960@qq.com"
c.font = font(9, color=GRAY)
ws.merge_cells("F2:H2")
c = ws["F2"]
c.value = "PROFORMA INVOICE"
c.font = font(9, color=GRAY)
c.alignment = Alignment(horizontal="right", vertical="center")

ws.row_dimensions[3].height = 5
for col in "ABCDEFGH":
    ws[f"{col}3"].border = Border(bottom=med)
ws.row_dimensions[4].height = 7

# ---- seller / buyer ----
for r in range(5, 10):
    ws.row_dimensions[r].height = 14
box(ws, (5, 9), ("A", "D"), [
    ("SELLER", font(8.5, bold=True, color=BLUE)),
    ("Beijing Hanpei International Trade Co., Ltd", font(10, bold=True)),
    ("Nick  |  +86 13522862025", font(8.5, color=GRAY)),
    ("1183315960@qq.com", font(8.5, color=GRAY)),
    ("China", font(8.5, color=GRAY)),
])
box(ws, (5, 9), ("E", "H"), [
    ("BUYER", font(8.5, bold=True, color=BLUE)),
    ("Alhamdulillah (الحمد لله)", font(10, bold=True)),
    ("+966 55 263 0078", font(8.5, color=GRAY)),
    ("Riyadh - Al-Aziziyah - Arafat Street", font(8.5, color=GRAY)),
    ("Saudi Arabia", font(8.5, color=GRAY)),
])
ws.row_dimensions[10].height = 8

# ---- meta cards ----
def cards(row1, defs):
    ws.row_dimensions[row1].height = 13
    ws.row_dimensions[row1 + 1].height = 11
    ws.row_dimensions[row1 + 2].height = 11
    for rng_l, rng_v, label, value in defs:
        l1, l2 = rng_l
        v1, v2 = rng_v
        style_range(f"{l1}{row1}:{l2}{row2(row1)}", CARD, border_all)
        ws.merge_cells(f"{l1}{row1}:{l2}{row1}")
        lc = ws[f"{l1}{row1}"]
        lc.value = label
        lc.font = font(8, bold=True, color=GRAY)
        lc.alignment = Alignment(horizontal="center", vertical="center")
        ws.merge_cells(f"{v1}{row1+1}:{v2}{row1+2}")
        vc = ws[f"{v1}{row1+1}"]
        vc.value = value
        vc.font = font(10.5, bold=True)
        vc.alignment = Alignment(horizontal="center", vertical="center")

def row2(r):
    return r + 2

cards(11, [
    (("A", "B"), ("A", "B"), "QUOTE NO.", "QT20261117001"),
    (("C", "D"), ("C", "D"), "DATE", "Nov 17, 2026"),
    (("E", "F"), ("E", "F"), "VALID UNTIL", "Nov 27, 2026"),
    (("G", "H"), ("G", "H"), "CURRENCY", "SAR"),
])
ws.row_dimensions[14].height = 7
cards(15, [
    (("A", "B"), ("A", "B"), "TRADE TERMS", "FOB"),
    (("C", "D"), ("C", "D"), "LOADING PORT", "China, Guangzhou"),
    (("E", "F"), ("E", "F"), "DESTINATION", "Dubai"),
    (("G", "H"), ("G", "H"), "DELIVERY", "45 days"),
])
ws.row_dimensions[18].height = 9

# ---- item table ----
hdr = 19
ws.row_dimensions[hdr].height = 20
headers = ["#", "OE NO.", "PRODUCT NAME", "PACKAGE", "UNIT", "QTY", "UNIT PRICE", "AMOUNT"]
for i, h in enumerate(headers, 1):
    c = ws.cell(row=hdr, column=i)
    c.value = h
    c.font = font(9.5, bold=True, color="FFFFFF")
    c.fill = fill(BLUE)
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

first_item = hdr + 1
r = first_item
for idx, (oe, name, pkg, unit, qty, price) in enumerate(items, 1):
    ws.row_dimensions[r].height = 15.5
    vals = [idx, oe, name, pkg, unit, qty, price, f"=F{r}*G{r}"]
    for i, v in enumerate(vals, 1):
        c = ws.cell(row=r, column=i)
        c.value = v
        c.font = font(9.5)
        c.border = Border(bottom=thin)
        if idx % 2 == 0:
            c.fill = fill(ROWALT)
        if i == 1:
            c.alignment = Alignment(horizontal="center", vertical="center")
        elif i in (2,):
            c.alignment = Alignment(horizontal="left", vertical="center")
            c.font = font(9.5, color=BLUE)
        elif i == 3:
            c.alignment = Alignment(horizontal="left", vertical="center")
        elif i in (5,):
            c.alignment = Alignment(horizontal="center", vertical="center")
        elif i in (6,):
            c.alignment = Alignment(horizontal="right", vertical="center")
            c.number_format = "#,##0"
        elif i in (7, 8):
            c.alignment = Alignment(horizontal="right", vertical="center")
            c.number_format = '"SAR" #,##0.00'
    r += 1
last_item = r - 1

# ---- totals block ----
ws.row_dimensions[r].height = 16
ws.merge_cells(f"E{r}:G{r}")
lc = ws[f"E{r}"]
lc.value = "Subtotal"
lc.font = font(10, color=GRAY)
lc.alignment = Alignment(horizontal="right", vertical="center")
vc = ws[f"H{r}"]
vc.value = f"=SUM(H{first_item}:H{last_item})"
vc.font = font(10)
vc.number_format = '"SAR" #,##0.00'
vc.alignment = Alignment(horizontal="right", vertical="center")
sub_r = r

r += 1
ws.row_dimensions[r].height = 16
ws.merge_cells(f"E{r}:G{r}")
lc = ws[f"E{r}"]
lc.value = "Discount (2%)"
lc.font = font(10, color=GRAY)
lc.alignment = Alignment(horizontal="right", vertical="center")
vc = ws[f"H{r}"]
vc.value = f"=-H{sub_r}*0.02"
vc.font = font(10, color="DC2626")
vc.number_format = '"SAR" #,##0.00'
vc.alignment = Alignment(horizontal="right", vertical="center")
disc_r = r

r += 1
ws.row_dimensions[r].height = 22
ws.merge_cells(f"E{r}:G{r}")
lc = ws[f"E{r}"]
lc.value = "TOTAL"
lc.font = font(12, bold=True)
lc.alignment = Alignment(horizontal="right", vertical="center")
vc = ws[f"H{r}"]
vc.value = f"=H{sub_r}+H{disc_r}"
vc.font = font(12, bold=True)
vc.number_format = '"SAR" #,##0.00'
vc.alignment = Alignment(horizontal="right", vertical="center")
for col in "EFGH":
    ws[f"{col}{r}"].border = Border(top=Side(style="medium", color=DARK))
total_r = r

# ---- payment terms / bank details ----
r += 2
pay_start = r
for i in range(6):
    ws.row_dimensions[r + i].height = 14

# payment box: label row + two amount-split rows + padding
style_range(f"A{pay_start}:D{pay_start+5}", CARD, border_all)
ws.merge_cells(f"A{pay_start}:D{pay_start}")
lc = ws[f"A{pay_start}"]
lc.value = "PAYMENT TERMS"
lc.font = font(9.5, bold=True, color=BLUE)
lc.alignment = Alignment(horizontal="left", vertical="center", indent=1)
for i, (label, pct) in enumerate([("T/T 30% - Deposit", 0.3), ("T/T 70% - Before shipment", 0.7)], start=1):
    ws.merge_cells(f"A{pay_start+i}:C{pay_start+i}")
    lc = ws[f"A{pay_start+i}"]
    lc.value = label
    lc.font = font(9)
    lc.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    vc = ws[f"D{pay_start+i}"]
    vc.value = f"=ROUND(H{total_r}*{pct},2)"
    vc.number_format = '"SAR" #,##0.00'
    vc.font = font(9)
    vc.alignment = Alignment(horizontal="right", vertical="center")
for i in (3, 4, 5):
    ws.merge_cells(f"A{pay_start+i}:D{pay_start+i}")

box(ws, (pay_start, pay_start + 5), ("E", "H"), [
    ("BANK DETAILS", font(9.5, bold=True, color=BLUE)),
    ("Beneficiary: Beijing Hanpei International Trade Limited", font(8.5)),
    ("Bank: Banking Circle Denmark", font(8.5)),
    ("Bank Address: Lautrupsgade 13-15, 2100 Copenhagen", font(8.5)),
    ("SWIFT: SXPYDKKK", font(8.5)),
    ("Account: DK0989000047635128", font(8.5)),
])

# ---- footer ----
r = pay_start + 7
ws.row_dimensions[r].height = 13
ws.merge_cells(f"A{r}:H{r}")
c = ws[f"A{r}"]
c.value = "This quotation is valid until Nov 27, 2026. Prices are subject to change after the expiry date."
c.font = font(8.5, italic=True, color=GRAY)
c.alignment = Alignment(horizontal="center", vertical="center")
r += 1
ws.row_dimensions[r].height = 13
ws.merge_cells(f"A{r}:H{r}")
c = ws[f"A{r}"]
c.value = "Beijing Hanpei International Trade Co., Ltd  |  +86 13522862025  |  1183315960@qq.com"
c.font = font(8.5, color=GRAY)
c.alignment = Alignment(horizontal="center", vertical="center")

# ---- page setup ----
ws.page_setup.paperSize = ws.PAPERSIZE_A4
ws.page_setup.orientation = "portrait"
ws.sheet_properties.pageSetUpPr.fitToPage = True
ws.page_setup.fitToWidth = 1
ws.page_setup.fitToHeight = 1
ws.page_margins.left = ws.page_margins.right = 0.4
ws.page_margins.top = ws.page_margins.bottom = 0.4
ws.print_area = f"A1:H{r}"

wb.save(OUT)
print("saved", OUT)

# ---- verify by reopening (formulas intact) ----
wb_v = load_workbook(OUT)
ws_v = wb_v["Quotation"]
print("title:", ws_v["A1"].value)
print("buyer:", "ok" if ws_v["E6"].value else "EMPTY")
print("item1:", ws_v["B20"].value, ws_v["F20"].value, ws_v["G20"].value, "| formula:", ws_v["H20"].value)
print("subtotal formula:", ws_v[f"H{sub_r}"].value, "| total formula:", ws_v[f"H{total_r}"].value)
print("print area:", ws_v.print_area)
