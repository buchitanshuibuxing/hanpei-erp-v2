import os

TARGETS = {
    r"C:\harness\new-erp\frontend\src\views\Orders.vue": [51],
    r"C:\harness\new-erp\frontend\src\views\Quotes.vue": [35],
    r"C:\harness\new-erp\frontend\src\views\Purchase.vue": [33],
    r"C:\harness\new-erp\frontend\src\views\CRM.vue": [28, 60],
    r"C:\harness\new-erp\frontend\src\views\Material.vue": [20],
    r"C:\harness\new-erp\frontend\src\views\Documents.vue": [],
}
for p, lines_ in TARGETS.items():
    lines = open(p, encoding="utf-8").read().splitlines()
    for ln in lines_:
        idx = ln - 1
        if '<div class="card">' in lines[idx]:
            lines[idx] = lines[idx].replace('<div class="card">', '<div class="card fill">')
        else:
            print("SKIP (pattern mismatch)", os.path.basename(p), ln, lines[idx].strip()[:60])
    open(p, "wb").write(("\n".join(lines) + "\n").encode("utf-8"))
    print("filled", os.path.basename(p), lines_)
