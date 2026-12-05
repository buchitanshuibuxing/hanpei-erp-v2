import os

p = os.path.join(r"C:\harness\new-erp\backend\app\api", "customers.py")
lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
for i in range(52, 63):
    print(i + 1, ascii(lines[i])[:220])
