import os

p = os.path.join(r"C:\harness\new-erp\backend\app\api", "customers.py")
lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
print("line60 len:", len(lines[59]))
print("tail:", ascii(lines[59][-30:]))
