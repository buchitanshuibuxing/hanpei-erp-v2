"""乱码修复 v5：orders 期初导入映射块收尾。"""
import ast
import os

p = os.path.join(r"C:\harness\new-erp\backend\app\api", "orders.py")
lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
fix = {
    443: '        raise HTTPException(status_code=400, detail="未识别到 订单号/客户 列")',
    445: '        "待收定金": "PENDING_DEPOSIT", "备货中": "PREPARING", "待收尾款": "PENDING_BALANCE",',
    446: '        "待出运": "READY_SHIP", "部分出运": "PARTIAL_SHIPPED", "已出运": "SHIPPED",',
    447: '        "代收回款": "COLLECTING", "已结案": "CLOSED",',
}
for ln, val in sorted(fix.items(), reverse=True):
    lines[ln - 1] = val
out = "\n".join(lines) + "\n"
open(p, "wb").write(out.encode("utf-8"))
try:
    ast.parse(out)
    print("orders.py FINAL syntax OK")
except SyntaxError as e:
    print("STILL BAD", e.lineno, str(e.msg)[:70].encode("ascii", "replace").decode())
    print("line:", ascii(out.splitlines()[(e.lineno or 1) - 1])[:160])
