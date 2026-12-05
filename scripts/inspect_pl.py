"""Inspect the domestic packing list workbook structure and data."""
from openpyxl import load_workbook

SRC = r"C:\Users\buchi\Downloads\NSK\HP-NSK-D-PL.xlsx"
wb = load_workbook(SRC, data_only=False)
print("sheets:", wb.sheetnames)
for ws in wb.worksheets:
    print("=" * 60)
    print(f"SHEET: {ws.title!r} dims={ws.dimensions} max_row={ws.max_row} max_col={ws.max_column}")
    print("merged:", [str(r) for r in ws.merged_cells.ranges])
    for row in ws.iter_rows(min_row=1, max_row=min(ws.max_row, 80)):
        vals = []
        for c in row:
            if c.value is not None:
                vals.append(f"{c.coordinate}={c.value!r}")
        if vals:
            print(" | ".join(vals))
    # column widths for layout understanding
    widths = {k: v.width for k, v in ws.column_dimensions.items()}
    print("col widths:", widths)
