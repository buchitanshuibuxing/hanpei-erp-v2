"""乱码修复 v6：逐行收尾循环（修当前报错行 -> 重新解析 -> 打印下一处）。"""
import ast
import os

p = os.path.join(r"C:\harness\new-erp\backend\app\api", "orders.py")

REPAIRS = {
    # 行号: 正确内容（按发现顺序追加）
    601: '            changes.append(f"交期: {old or chr(8212)} → {new or chr(8212)}")'.replace("chr(8212)", "'—'"),
    620: '        audit(db, user.username, "订单变更", "ORDER", o.order_no, "；".join(changes)[:300])',
    637: '        raise HTTPException(status_code=400, detail="订单已结案或已取消")',
    826: '    _set_status(db, o, "PREPARING" if o.status == "PENDING_DEPOSIT" else o.status, "SHIPMENT", f"新增第 {seq} 批出运", user.id)',
    864: '        _set_status(db, o, "COLLECTING", "SHIPMENT", "货代代收回款中", user.id)',
    488: '                name_snapshot="期初结转（无明细）",',
}

lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
for ln, val in REPAIRS.items():
    lines[ln - 1] = val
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
