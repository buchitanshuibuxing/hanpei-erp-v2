import os

p = os.path.join(r"C:\harness\new-erp\backend\app\api", "orders.py")
lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
out = open(r"C:\harness\new-erp\output\lines_full.txt", "w", encoding="utf-8")
for i in range(482, 496):
    s = "".join(ch if (ord(ch) < 128 or 0x4E00 <= ord(ch) <= 0x9FFF) else "[X]" for ch in lines[i])
    out.write(f"{i+1}: {s}\n")
out.close()
print("done")
