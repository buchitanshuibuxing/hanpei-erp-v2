import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
"""Verify recalculated quotation workbook (ASCII-safe output)."""
from openpyxl import load_workbook

P = os.path.join(ROOT, 'output', '报价单样式样张-QT20261117001-calc.xlsx')
wb_f = load_workbook(P, data_only=False)
wb_v = load_workbook(P, data_only=True)
wf, wv = wb_f["Quotation"], wb_v["Quotation"]

checks = []
checks.append(("row1 amount formula", wf["H20"].value, "=F20*G20"))
checks.append(("row1 amount value", wv["H20"].value, 88.0))

# locate totals rows by scanning column E labels
sub_r = disc_r = total_r = None
for r in range(19, 60):
    v = wf.cell(row=r, column=5).value
    if v == "Subtotal":
        sub_r = r
    elif v == "Discount (2%)":
        disc_r = r
    elif v == "TOTAL":
        total_r = r
checks.append(("subtotal", wv.cell(row=sub_r, column=8).value, 5104.0))
checks.append(("discount", round(wv.cell(row=disc_r, column=8).value, 2), -102.08))
checks.append(("total", wv.cell(row=total_r, column=8).value, 5001.92))

# payment split cells
pay30 = pay70 = None
for r in range(total_r, total_r + 12):
    a = wf.cell(row=r, column=1).value
    if a and "30%" in str(a):
        pay30 = wv.cell(row=r, column=4).value
    if a and "70%" in str(a):
        pay70 = wv.cell(row=r, column=4).value
checks.append(("pay 30%", pay30, 1500.58))
checks.append(("pay 70%", pay70, 3501.34))

ok = True
for name, got, want in checks:
    match = (got == want) or (isinstance(got, float) and isinstance(want, float) and abs(got - want) < 0.005)
    status = "PASS" if match else "FAIL"
    if not match:
        ok = False
    print(f"{status} {name}: got={got!r} want={want!r}")

print("ALL OK" if ok else "SOME CHECKS FAILED")
print("buyer len:", len(str(wv["E6"].value)))
print("print area:", wf.print_area)
