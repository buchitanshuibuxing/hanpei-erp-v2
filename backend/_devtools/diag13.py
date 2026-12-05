import os

t1 = open(r"C:\harness\new-erp\scripts\test_order_flow.py", encoding="utf-8").read().splitlines()
t2 = open(r"C:\harness\new-erp\scripts\test_export_import.py", encoding="utf-8").read().splitlines()
print("order_flow 60-66:")
for i in range(59, 66):
    print(i + 1, t1[i][:110])
print("export_import 68-74:")
for i in range(67, 74):
    print(i + 1, t2[i][:110])
print("== cancel_order region ==")
o = open(r"C:\harness\new-erp\backend\app\api\orders.py", encoding="utf-8", errors="replace").read().splitlines()
for i, ln in enumerate(o):
    if "def cancel_order" in ln:
        for j in range(i, i + 22):
            s = "".join(ch if (ord(ch) < 128 or 0x4E00 <= ord(ch) <= 0x9FFF) else "[X]" for ch in o[j])
            print(j + 1, s[:110])
        break
print("== cost_masked as scope check ==")
for d, _, fs in os.walk(r"C:\harness\new-erp\backend\app\api"):
    for f in fs:
        if f.endswith(".py"):
            p = os.path.join(d, f)
            lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
            for i, ln in enumerate(lines):
                if "cost_masked(user)" in ln:
                    nxt = lines[i + 1] if i + 1 < len(lines) else ""
                    if "filter" in nxt or "owner_name" in nxt or "q.filter" in nxt:
                        print(f, i + 1, "|", ln.strip()[:60], "||", nxt.strip()[:60])
