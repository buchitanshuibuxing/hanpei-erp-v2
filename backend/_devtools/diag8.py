import os

for f, a, b in [("orders.py", 122, 132), ("quotations.py", 115, 125)]:
    p = os.path.join(r"C:\harness\new-erp\backend\app\api", f)
    lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
    print("==", f)
    for i in range(a - 1, b):
        print(i + 1, ascii(lines[i])[:130])
