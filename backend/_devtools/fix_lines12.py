"""乱码修复 v12：漏网的引号平衡乱码 4 处。"""
import ast
import os

FIX = {
    r"C:\harness\new-erp\backend\app\api\crm.py": {
        148: '                "detail": f"订单 {o.order_no} · {p.method}",',
    },
    r"C:\harness\new-erp\backend\app\api\orders.py": {
        294: '    _set_status(db, o, "PENDING_DEPOSIT", "SYSTEM", "订单创建", user.id)',
        669: '        raise HTTPException(status_code=403, detail="无权查看他人订单")',
        703: '        raise HTTPException(status_code=400, detail="订单已结案/已取消")',
    },
}

for p, fix in FIX.items():
    lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
    for ln, val in sorted(fix.items(), reverse=True):
        lines[ln - 1] = val
    out = "\n".join(lines) + "\n"
    open(p, "wb").write(out.encode("utf-8"))
    ast.parse(out)
    print(os.path.basename(p), "OK")
