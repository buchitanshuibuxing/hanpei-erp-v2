import re
import sqlite3

GARBLE = re.compile(r"[\uE000-\uF8FF\uFFE0-\uFFEF]|锛|閿|鐨|銝|鈥|鐢|鍣|椋|鍗|纭|鏂|璁|宸|鍚|紑|鍎|鎶|鍎|鍞|鐣|閲|绱")
db = sqlite3.connect(r"C:\harness\new-erp\backend\data\erp_fresh.db")
out = open(r"C:\harness\new-erp\output\audit_state.txt", "w", encoding="utf-8")
bad = 0
for table, cols in (("audit_logs", ["action", "detail"]), ("notifications", ["title", "content"])):
    for col in cols:
        for (v,) in db.execute(f"SELECT {col} FROM {table} WHERE {col} IS NOT NULL").fetchall():
            if isinstance(v, str) and GARBLE.search(v):
                bad += 1
                out.write(f"{table}.{col}: {v[:80]}\n")
out.write(f"\nremaining garble rows: {bad}\n")
out.close()
print("scan done, bad =", bad)
