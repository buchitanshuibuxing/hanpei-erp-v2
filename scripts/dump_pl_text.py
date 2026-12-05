import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
"""Dump packing list cell text to a UTF-8 file to avoid console encoding issues."""
from openpyxl import load_workbook

SRC = r"C:\Users\buchi\Downloads\NSK\HP-NSK-D-PL.xlsx"
OUT = os.path.join(ROOT, 'scripts', 'pl_dump.txt')
wb = load_workbook(SRC, data_only=False)
ws = wb["Sheet1"]
lines = []
for row in ws.iter_rows(min_row=1, max_row=ws.max_row):
    for c in row:
        if c.value is not None:
            lines.append(f"{c.coordinate} = {c.value!r}")
# also cached formula values
wb2 = load_workbook(SRC, data_only=True)
ws2 = wb2["Sheet1"]
lines.append("--- data_only cached values ---")
for coord in ["I3", "I22", "J22", "F3", "G3", "H3", "E3", "J3"]:
    lines.append(f"{coord} = {ws2[coord].value!r}")
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("written", OUT)
