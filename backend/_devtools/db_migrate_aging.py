"""应收账龄迁移：customers.credit_days + sales_orders.due_date（SQLite 幂等可重跑）。"""
import sqlite3

DB = r"C:\harness\new-erp\backend\data\erp_fresh.db"


def cols(db, table):
    return [c[1] for c in db.execute(f"PRAGMA table_info({table})").fetchall()]


db = sqlite3.connect(DB)
added = []
if "credit_days" not in cols(db, "customers"):
    db.execute("ALTER TABLE customers ADD COLUMN credit_days INTEGER DEFAULT 0")
    added.append("customers.credit_days")
if "due_date" not in cols(db, "sales_orders"):
    db.execute("ALTER TABLE sales_orders ADD COLUMN due_date DATE")
    added.append("sales_orders.due_date")
db.commit()
print("migration done, added:", added or "(already up to date)")
