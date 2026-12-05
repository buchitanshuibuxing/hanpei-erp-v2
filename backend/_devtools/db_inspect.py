import sqlite3

db = sqlite3.connect(r"C:\harness\new-erp\backend\data\erp_fresh.db")
out = open(r"C:\harness\new-erp\output\db_state.txt", "w", encoding="utf-8")
for t in ("customers", "sales_orders", "leads"):
    rows = db.execute(f"SELECT owner_name, COUNT(*) FROM {t} GROUP BY owner_name ORDER BY owner_name").fetchall()
    out.write(f"== {t}\n")
    for name, n in rows:
        out.write(f"  {name!r} : {n}\n")
out.close()
print("written")
