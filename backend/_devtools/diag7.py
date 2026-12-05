import os

for f in ["customers.py", "crm.py", "export.py", "quotations.py", "orders.py"]:
    p = os.path.join(r"C:\harness\new-erp\backend\app\api", f)
    lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
    print("==", f)
    for i, ln in enumerate(lines):
        if ln.lstrip().startswith("#"):
            continue
        n = ln.count('"') - ln.count('\\"')
        m = ln.count("'") - ln.count("\\'")
        if n % 2 == 1 or m % 2 == 1:
            print("  odd-quote line", i + 1, ascii(ln)[:120])
