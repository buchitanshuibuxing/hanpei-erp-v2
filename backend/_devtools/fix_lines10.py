"""乱码修复 v10：删除重复 name_snapshot 行。"""
import os

p = os.path.join(r"C:\harness\new-erp\backend\app\api", "orders.py")
lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
del lines[488]  # 删除重复行（原 489）
open(p, "wb").write(("\n".join(lines) + "\n").encode("utf-8"))
print("dedup done")
