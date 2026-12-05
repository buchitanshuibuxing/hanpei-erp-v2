import ast
import os

p = os.path.join(r"C:\harness\new-erp\backend\app\api", "customers.py")
lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
try:
    ast.parse("\n".join(lines) + "\n")
    print("OK")
except SyntaxError as e:
    print("msg:", e.msg)
    print("lineno:", e.lineno, "offset:", e.offset)
    ln = lines[e.lineno - 1] if e.lineno else ""
    print("line repr:", ascii(ln)[:200])
    print("char at offset:", ascii(ln[e.offset - 1]) if e.offset and e.offset <= len(ln) else "n/a")
