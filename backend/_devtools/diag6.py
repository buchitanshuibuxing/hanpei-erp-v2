import ast
import os

p = os.path.join(r"C:\harness\new-erp\backend\app\api", "customers.py")
lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
block = "\n".join(lines[53:61]) + "\n"
open(r"C:\harness\new-erp\output\block_test.py", "wb").write(
    ("import fastapi\nfrom fastapi import Depends, UploadFile, File\nfrom sqlalchemy.orm import Session\n" + block).encode("utf-8")
)
try:
    ast.parse(block)
    print("block parse OK standalone")
except SyntaxError as e:
    print("block parse FAIL", e.msg, "line", e.lineno, "offset", e.offset)
    print("in block:", ascii((block.splitlines() or [''])[max(0, (e.lineno or 1) - 1)])[:150])
