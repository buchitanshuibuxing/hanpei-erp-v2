import sqlite3

db = sqlite3.connect(r"C:\harness\new-erp\backend\data\erp_fresh.db")
for t in ("customers", "sales_orders", "leads"):
    db.execute(f"UPDATE {t} SET owner_name = '业务员A' WHERE owner_name LIKE '业务A%' OR owner_name LIKE '业务员A%'")
    db.execute(f"UPDATE {t} SET owner_name = '业务员B' WHERE owner_name LIKE '业务B%' OR owner_name LIKE '业务员B%'")
    db.execute(f"UPDATE {t} SET owner_name = '未分配' WHERE owner_name = '业务员C'")
db.commit()

out = open(r"C:\harness\new-erp\output\db_state.txt", "w", encoding="utf-8")
for t in ("customers", "sales_orders", "leads"):
    rows = db.execute(f"SELECT owner_name, COUNT(*) FROM {t} GROUP BY owner_name ORDER BY owner_name").fetchall()
    out.write(f"== {t}\n")
    for name, n in rows:
        out.write(f"  {name} : {n}\n")
out.close()
print("merged")
