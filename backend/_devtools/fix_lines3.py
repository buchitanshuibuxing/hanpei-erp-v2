"""乱码修复 v3：收尾 orders 合并行拆分 / quotations 重复 if 清理。"""
import ast
import os

API = r"C:\harness\new-erp\backend\app\api"


def fix(name, edits):
    p = os.path.join(API, name)
    lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
    for ln, val in sorted(edits.items(), reverse=True):
        if val is None:
            del lines[ln - 1]
        elif isinstance(val, list):
            lines[ln - 1 : ln] = val
        else:
            lines[ln - 1] = val
    out = "\n".join(lines) + "\n"
    open(p, "wb").write(out.encode("utf-8"))
    try:
        ast.parse(out)
        print(name, "FINAL syntax OK")
    except SyntaxError as e:
        print(name, "STILL BAD", e.lineno, str(e.msg)[:60].encode("ascii", "replace").decode())


fix(
    "orders.py",
    {
        127: [
            "        # 数据权限：业务员只看自己的订单",
            "        q = q.filter(SalesOrder.owner_name == (user.name or user.username))",
        ],
    },
)
fix(
    "quotations.py",
    {
        120: None,  # 删除多余的重复 if
    },
)
