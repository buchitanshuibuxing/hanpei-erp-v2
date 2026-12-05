"""乱码修复 v4：orders 转订单段落 6 行整体回写。"""
import ast
import os

p = os.path.join(r"C:\harness\new-erp\backend\app\api", "orders.py")
lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
correct = [
    '    _set_status(db, o, "PENDING_DEPOSIT", "SYSTEM", f"由报价 {q.quote_no} 转入", user.id)',
    '    audit(db, user.username, "报价转订单", "ORDER", o.order_no, f"来源报价 {q.quote_no}")',
    "    if _credit_flag(db, o):",
    '        audit(db, user.username, "订单超信用额度", "ORDER", o.order_no, f"客户 {o.buyer_name}")',
    '        notify(db, f"订单 {o.order_no} 超信用额度", f"{o.buyer_name} · {o.currency} {o.total:,.2f} · 需主管审批放行", "")',
    '    notify(db, f"新订单 {o.order_no}", f"{o.buyer_name} · {o.currency} {o.total:,.2f} · 待收定金", user.username)',
]
lines[357:363] = correct
out = "\n".join(lines) + "\n"
open(p, "wb").write(out.encode("utf-8"))
try:
    ast.parse(out)
    print("orders.py FINAL syntax OK")
except SyntaxError as e:
    print("orders.py STILL BAD", e.lineno, str(e.msg)[:70].encode("ascii", "replace").decode())
    ln = (e.lineno or 1) - 1
    print("line:", ascii(out.splitlines()[ln])[:160])
