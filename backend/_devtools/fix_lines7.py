"""乱码修复 v7：618 _log 行。"""
import ast
import os

p = os.path.join(r"C:\harness\new-erp\backend\app\api", "orders.py")
lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
lines[617] = '        _log(db, o, o.status, o.status, "MANUAL", "订单变更：" + "；".join(changes)[:500], user.id)'
out = "\n".join(lines) + "\n"
open(p, "wb").write(out.encode("utf-8"))
try:
    ast.parse(out)
    print("orders.py FINAL syntax OK")
except SyntaxError as e:
    ln = (e.lineno or 1) - 1
    s = "".join(ch if (ord(ch) < 128 or 0x4E00 <= ord(ch) <= 0x9FFF) else "[X]" for ch in out.splitlines()[ln])
    print("NEXT BAD", e.lineno, str(e.msg)[:60].encode("ascii", "replace").decode())
    print("line:", s[:150])
