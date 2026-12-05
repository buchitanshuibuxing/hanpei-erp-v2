import os

p = os.path.join(r"C:\harness\new-erp\backend\app\api", "orders.py")
lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
out = open(r"C:\harness\new-erp\output\lines_full.txt", "w", encoding="utf-8")
for i in (611, 749, 863, 802, 859, 1106):
    out.write(f"{i}: {ascii(lines[i-1])}\n")
out.close()
print("done")
