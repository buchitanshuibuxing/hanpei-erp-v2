"""诊断：定位语法错误真正行（对可疑行做 ASCII 替换试探）。"""
import ast
import os

API = r"C:\harness\new-erp\backend\app\api"

for f in ["crm.py", "customers.py", "export.py", "quotations.py", "orders.py"]:
    p = os.path.join(API, f)
    lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
    try:
        ast.parse("\n".join(lines) + "\n")
        print(f, "OK")
        continue
    except SyntaxError as e:
        base_line = e.lineno
        print(f, "ERR at", base_line)
    # 二分：逐行替换为 ASCII 占位，找引发错误的行
    lo = max(0, base_line - 6)
    hi = min(len(lines), base_line + 6)
    for i in range(lo, hi):
        t2 = list(lines)
        stripped = t2[i]
        if stripped.strip().startswith("#") or '"""' in stripped or '"' in stripped or "'" in stripped:
            t2[i] = "X = 1"
            try:
                ast.parse("\n".join(t2) + "\n")
                print("  -> fixing line", i + 1, "resolves parse")
            except SyntaxError as e2:
                if e2.lineno != base_line:
                    print("  -> line", i + 1, "changes error to line", e2.lineno)
