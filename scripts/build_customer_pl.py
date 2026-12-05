import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
"""Build a customer-facing packing list (quotation style) from the domestic PL."""
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
from openpyxl.utils import get_column_letter

SRC = r"C:\Users\buchi\Downloads\NSK\HP-NSK-D-PL.xlsx"
OUT = os.path.join(ROOT, 'output', '客户版装箱单-HP-NSK-D-PL.xlsx')

BLUE = "2563EB"
DARK = "1F2937"
GRAY = "6B7280"
CARD = "F3F5F9"
ROWALT = "F7F9FC"
LINE = "E5EAF2"

# English names keyed by OE (in the ERP these come from the product master)
EN_NAME = {
    "25329-1R400": "Water tank inlet",
    "25100-03011": "Water pump",
    "31111-1R000": "Fuel pump assembly",
    "39210-2B310": "Oxygen sensor",
    "39210-03755": "Oxygen sensor",
    "21830-AA200": "Transmission mounting bracket",
    "48148-02200": "AVM module assembly",
    "48148-02230": "AVM module assembly",
    "54610-3X200": "Strut mount insulator assembly",
    "54612-3S050": "Strut bearing",
    "25212-03980": "Generator belt (V-belt)",
    "93490-3S110": "Clock spring connector assembly",
    "21950-1R000": "Roll stopper bracket",
    "21810-F2000": "Engine mounting bracket",
    "29010-2B000": "Intake manifold solenoid valve",
    "25600-2B003": "Thermostat assembly",
    "25620-2B003": "Thermostat housing assembly",
    "25631-2B002": "Upper cover of thermostat",
    "98510-1C000": "Washer pump assembly",
}

# ---- read domestic data ----
wb_src = load_workbook(SRC, data_only=True)
ws_src = wb_src["Sheet1"]
items = []
for r in range(3, 22):
    items.append({
        "no": ws_src[f"A{r}"].value,
        "cn": ws_src[f"B{r}"].value,
        "oe": ws_src[f"C{r}"].value,
        "qty": ws_src[f"D{r}"].value,
    })
ctn = ws_src["E3"].value
length, width, height = ws_src["F3"].value, ws_src["G3"].value, ws_src["H3"].value
cbm = ws_src["I3"].value or (length * width * height)
weight = ws_src["J3"].value
total_qty = sum(i["qty"] for i in items)

# ---- build workbook ----
wb = Workbook()
ws = wb.active
ws.title = "Packing List"

widths = {"A": 6, "B": 30, "C": 17, "D": 11, "E": 11}
for col, w in widths.items():
    ws.column_dimensions[col].width = w

def font(size=10, bold=False, color=DARK, italic=False, name="Calibri"):
    return Font(name=name, size=size, bold=bold, color=color, italic=italic)

fill = lambda hexcolor: PatternFill("solid", fgColor=hexcolor)
thin = Side(style="thin", color=LINE)
med = Side(style="medium", color=BLUE)
border_all = Border(left=thin, right=thin, top=thin, bottom=thin)

def set_row(ws, row, height):
    ws.row_dimensions[row].height = height

# Row 1: title
set_row(ws, 1, 28)
ws.merge_cells("A1:C1")
c = ws["A1"]
c.value = "Beijing Hanpei International Trade Co., Ltd"
c.font = font(14.5, bold=True, color=BLUE)
c.alignment = Alignment(horizontal="left", vertical="center")
ws.merge_cells("D1:E1")
c = ws["D1"]
c.value = "PACKING LIST"
c.font = font(15, bold=True, color=DARK)
c.alignment = Alignment(horizontal="right", vertical="center")

# Row 2: contact line
set_row(ws, 2, 14)
ws.merge_cells("A2:E2")
c = ws["A2"]
c.value = "China   |   Tel: +86 13522862025   |   Email: 1183315960@qq.com"
c.font = font(9, color=GRAY)
c.alignment = Alignment(horizontal="left", vertical="center")

# Row 3: blue rule
set_row(ws, 3, 5)
for col in "ABCDE":
    ws[f"{col}3"].border = Border(bottom=med)

# Row 4 spacer
set_row(ws, 4, 7)

# Rows 5-9: SELLER / BUYER boxes
for r in range(5, 10):
    set_row(ws, r, 14)
for rng in ("A5:B9", "C5:E9"):
    for row in ws[rng]:
        for cell in row:
            cell.fill = fill(CARD)
            cell.border = border_all
ws.merge_cells("A5:B5"); ws.merge_cells("A6:B6"); ws.merge_cells("A7:B7"); ws.merge_cells("A8:B8"); ws.merge_cells("A9:B9")
ws["A5"].value = "SELLER"; ws["A5"].font = font(8.5, bold=True, color=BLUE)
ws["A6"].value = "Beijing Hanpei International Trade Co., Ltd"; ws["A6"].font = font(10, bold=True)
ws["A7"].value = "Nick  |  +86 13522862025"; ws["A7"].font = font(8.5, color=GRAY)
ws["A8"].value = "1183315960@qq.com"; ws["A8"].font = font(8.5, color=GRAY)
ws["A9"].value = "China"; ws["A9"].font = font(8.5, color=GRAY)
ws.merge_cells("C5:E5"); ws.merge_cells("C6:E6"); ws.merge_cells("C7:E7"); ws.merge_cells("C8:E8"); ws.merge_cells("C9:E9")
ws["C5"].value = "BUYER"; ws["C5"].font = font(8.5, bold=True, color=BLUE)
ws["C6"].value = "Customer name"; ws["C6"].font = font(10, bold=True, italic=True, color=GRAY)
ws["C7"].value = "Contact / Tel"; ws["C7"].font = font(8.5, italic=True, color=GRAY)
ws["C8"].value = "Email"; ws["C8"].font = font(8.5, italic=True, color=GRAY)
ws["C9"].value = "Address"; ws["C9"].font = font(8.5, italic=True, color=GRAY)
for cell in ("A5", "A6", "A7", "A8", "A9", "C5", "C6", "C7", "C8", "C9"):
    ws[cell].alignment = Alignment(horizontal="left", vertical="center", indent=1)

# Row 10 spacer
set_row(ws, 10, 8)

# Rows 11-13: info cards
cards = [
    ("A11:B11", "A12:B13", "PL NO.", "HP-NSK-D-PL"),
    ("C11:C11", "C12:C13", "DATE", ""),
    ("D11:D11", "D12:D13", "TOTAL QTY", f"{total_qty:,} PCS"),
    ("E11:E11", "E12:E13", "TOTAL CTN.", f"{ctn}"),
]
set_row(ws, 11, 13)
set_row(ws, 12, 11)
set_row(ws, 13, 11)
for label_rng, value_rng, label, value in cards:
    # fill whole card block
    first_col = label_rng.split(":")[0][0]
    last_col = label_rng.split(":")[1][0]
    for col in range(ord(first_col) - 64, ord(last_col) - 64 + 1):
        for r in (11, 12, 13):
            ws.cell(row=r, column=col).fill = fill(CARD)
            ws.cell(row=r, column=col).border = border_all
    ws.merge_cells(label_rng)
    lc = ws[label_rng.split(":")[0]]
    lc.value = label
    lc.font = font(8, bold=True, color=GRAY)
    lc.alignment = Alignment(horizontal="center", vertical="center")
    ws.merge_cells(value_rng)
    vc = ws[value_rng.split(":")[0]]
    vc.value = value
    vc.font = font(11, bold=True, color=DARK)
    vc.alignment = Alignment(horizontal="center", vertical="center")

# Row 14 spacer
set_row(ws, 14, 9)

# Row 15: table header
set_row(ws, 15, 20)
headers = ["NO.", "PART NAME", "OE NO.", "QTY", "CTN."]
for idx, h in enumerate(headers, start=1):
    c = ws.cell(row=15, column=idx)
    c.value = h
    c.font = font(10, bold=True, color="FFFFFF")
    c.fill = fill(BLUE)
    c.alignment = Alignment(horizontal="center", vertical="center")

# Rows 16+: items
row = 16
for it in items:
    set_row(ws, row, 15.5)
    vals = [it["no"], EN_NAME.get(it["oe"], it["cn"]), it["oe"], it["qty"], ctn]
    for idx, v in enumerate(vals, start=1):
        c = ws.cell(row=row, column=idx)
        c.value = v
        c.font = font(10)
        if idx == 1:
            c.alignment = Alignment(horizontal="center", vertical="center")
        elif idx in (4, 5):
            c.alignment = Alignment(horizontal="right", vertical="center")
            if idx == 4:
                c.number_format = "#,##0"
        else:
            c.alignment = Alignment(horizontal="left", vertical="center")
        c.border = Border(bottom=thin)
        if (row - 16) % 2 == 1:
            c.fill = fill(ROWALT)
    row += 1

# totals row inside table
tr = row
set_row(ws, tr, 17)
ws.merge_cells(f"A{tr}:C{tr}")
c = ws[f"A{tr}"]
c.value = f"TOTAL ({len(items)} items)"
c.font = font(10, bold=True)
c.alignment = Alignment(horizontal="right", vertical="center")
for col in range(1, 6):
    ws.cell(row=tr, column=col).border = Border(top=Side(style="medium", color=DARK))
c = ws.cell(row=tr, column=4)
c.value = total_qty
c.font = font(10, bold=True)
c.number_format = "#,##0"
c.alignment = Alignment(horizontal="right", vertical="center")
c = ws.cell(row=tr, column=5)
c.value = ctn
c.font = font(10, bold=True)
c.alignment = Alignment(horizontal="right", vertical="center")

# summary block (quotation-style totals)
row = tr + 2
summary = [
    ("Total quantity", f"{total_qty:,} PCS"),
    ("Total cartons", f"{ctn} CTN."),
    ("Measurement (L×W×H)", f"{length} × {width} × {height} M"),
    ("Total CBM", f"{cbm:.3f}"),
]
for label, value in summary:
    set_row(ws, row, 15)
    ws.merge_cells(f"B{row}:C{row}")
    lc = ws[f"B{row}"]
    lc.value = label
    lc.font = font(9.5, color=GRAY)
    lc.alignment = Alignment(horizontal="right", vertical="center")
    ws.merge_cells(f"D{row}:E{row}")
    vc = ws[f"D{row}"]
    vc.value = value
    vc.font = font(10, color=DARK)
    vc.alignment = Alignment(horizontal="right", vertical="center")
    row += 1
set_row(ws, row, 18)
ws.merge_cells(f"B{row}:C{row}")
lc = ws[f"B{row}"]
lc.value = "TOTAL WEIGHT"
lc.font = font(11, bold=True, color=DARK)
lc.alignment = Alignment(horizontal="right", vertical="center")
ws.merge_cells(f"D{row}:E{row}")
vc = ws[f"D{row}"]
vc.value = f"{weight} KG"
vc.font = font(11, bold=True, color=DARK)
vc.alignment = Alignment(horizontal="right", vertical="center")
for col in range(2, 6):
    ws.cell(row=row, column=col).border = Border(top=Side(style="medium", color=DARK))

# footer
row += 2
set_row(ws, row, 13)
ws.merge_cells(f"A{row}:E{row}")
c = ws[f"A{row}"]
c.value = "This packing list is generated from shipment data. Please report any discrepancy within 7 days after receipt."
c.font = font(8.5, italic=True, color=GRAY)
c.alignment = Alignment(horizontal="center", vertical="center")
row += 1
set_row(ws, row, 13)
ws.merge_cells(f"A{row}:E{row}")
c = ws[f"A{row}"]
c.value = "Beijing Hanpei International Trade Co., Ltd  |  +86 13522862025  |  1183315960@qq.com"
c.font = font(8.5, color=GRAY)
c.alignment = Alignment(horizontal="center", vertical="center")

# page setup
ws.page_setup.paperSize = ws.PAPERSIZE_A4
ws.page_setup.orientation = "portrait"
ws.sheet_properties.pageSetUpPr.fitToPage = True
ws.page_setup.fitToWidth = 1
ws.page_setup.fitToHeight = 1
ws.page_margins.left = ws.page_margins.right = 0.45
ws.page_margins.top = ws.page_margins.bottom = 0.45
ws.print_area = f"A1:E{row}"

wb.save(OUT)
print("saved", OUT)

# ---- verify by reopening ----
wb_v = load_workbook(OUT)
ws_v = wb_v["Packing List"]
print("check title:", ws_v["A1"].value)
print("check items:", ws_v["B16"].value, "|", ws_v["C16"].value, "|", ws_v["D16"].value)
print("check last item:", ws_v[f"B{tr-1}"].value, "|", ws_v[f"C{tr-1}"].value)
print("check total qty:", ws_v.cell(row=tr, column=4).value, "== expected", total_qty)
print("check print area:", ws_v.print_area)
