"""乱码修复 v8：create_batch 箱规块 + _set_status 去重。"""
import ast
import os

p = os.path.join(r"C:\harness\new-erp\backend\app\api", "orders.py")
lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
lines[824:827] = [
    '        if body.get("total_cbm") is not None:',
    '            s.total_cbm = body["total_cbm"]',
    '    _set_status(db, o, "PREPARING" if o.status == "PENDING_DEPOSIT" else o.status, "SHIPMENT", f"新增第 {seq} 批出运", user.id)',
]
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
