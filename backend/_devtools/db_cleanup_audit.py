"""审计/通知乱码清洗：action 已知映射 + detail/content 自动逆转（UTF-8-as-GBK 逆变换）。"""
import re
import sqlite3

DB = r"C:\harness\new-erp\backend\data\erp_fresh.db"
db = sqlite3.connect(DB)

ACTION_MAP = {
    "澶嶅埗鎶ヤ环": "复制报价",
    "鍙栨秷璁㈠崟": "取消订单",
    "鎶ヤ环杩涘叆瀹℃壒": "报价进入审批",
    "鎶ヤ环鎵瑰噯": "报价批准",
    "鎶ヤ环鎷掔粷": "报价拒绝",
    "鎶ヤ环鎻愪氦瀹℃壒": "报价提交审批",
    "閲囬泦瀹㈡埛淇℃伅": "采集客户信息",
}
for old, new in ACTION_MAP.items():
    db.execute("UPDATE audit_logs SET action = ? WHERE action = ?", (new, old))

GARBLE = re.compile(r"[\uE000-\uF8FF\uFFE0-\uFFEF]|锛|閿|鐨|銝|鈥|鐢|鍣|椋|鍗|纭|鏂|璁|宸|鍚|紑|鍎|鎶|鍎|鍞|鐣|閲|绱")


def try_fix(s: str):
    try:
        fixed = s.encode("cp936", errors="strict").decode("utf-8", errors="strict")
        if GARBLE.search(fixed):
            return None
        return fixed
    except Exception:
        return None


report = []
for table, cols in (("audit_logs", ["detail"]), ("notifications", ["title", "content"])):
    for col in cols:
        vals = [r[0] for r in db.execute(f"SELECT DISTINCT {col} FROM {table} WHERE {col} IS NOT NULL").fetchall()]
        fixed_n = 0
        for v in vals:
            if not isinstance(v, str) or not GARBLE.search(v):
                continue
            f = try_fix(v)
            if f and f != v:
                db.execute(f"UPDATE {table} SET {col} = ? WHERE {col} = ?", (f, v))
                fixed_n += 1
            else:
                report.append(f"{table}.{col} 无法逆转: {v[:60]}")
        report.append(f"{table}.{col}: 逆转修复 {fixed_n} 个值")

db.commit()
open(r"C:\harness\new-erp\output\audit_cleanup.txt", "w", encoding="utf-8").write("\n".join(report))
print("done")
