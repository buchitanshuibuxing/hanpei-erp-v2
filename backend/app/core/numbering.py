"""单据编号：sequences 驱动，按日归零，进程锁 + version CAS 防并发撞号。

替换原先 7 处 `count() + 1`：那种写法在并发下会撞号，删除单据后还会复用旧号。
复用调用方事务（不另开 session），否则 SQLite 单写者下会与业务写锁互锁。
"""
import re
import threading
from datetime import datetime

from sqlalchemy import text, update

from app.database import SessionLocal
from app.models.guards import Sequence

_LOCK = threading.Lock()

PREFIX = {
    "QUOTATION": ("QT", "%Y%m%d"),
    "ORDER": ("SO", "%Y%m%d"),
    "PURCHASE": ("PO", "%Y%m%d"),
    "BILL": ("BL", "%Y%m%d"),
    "REFUND_BILL": ("RF", "%Y%m%d"),
    "STOCKTAKE": ("PD", "%Y%m%d"),
    "PURCHASE_RETURN": ("TH", "%Y%m%d"),
}

# 启动时把序列与已有单据对齐（表名 / 编号列 / 前缀），避免切换到 sequences 后撞号
SOURCES = [
    ("QUOTATION", "quotations", "quote_no", "QT"),
    ("ORDER", "sales_orders", "order_no", "SO"),
    ("PURCHASE", "purchase_orders", "po_no", "PO"),
    ("BILL", "bills", "bill_no", "BL"),
    ("REFUND_BILL", "bills", "bill_no", "RF"),
    ("STOCKTAKE", "stocktakes", "take_no", "PD"),
    ("PURCHASE_RETURN", "purchase_returns", "return_no", "TH"),
]


def next_no(db, doc_type: str) -> str:
    """在调用方事务内取号；CAS 冲突时重试，仍失败则抛错由上层回滚。"""
    key = doc_type.upper()
    prefix, pattern = PREFIX.get(key, (key[:2].upper(), "%Y%m%d"))
    today = datetime.now().strftime("%Y%m%d")
    stamp = datetime.now().strftime(pattern) if pattern else ""
    with _LOCK:
        for _ in range(8):
            seq = db.query(Sequence).filter_by(doc_type=key).first()
            if seq is None:
                db.add(Sequence(
                    doc_type=key, prefix=prefix, date_pattern=pattern,
                    current_date=today, next_no=1, version=0,
                ))
                db.flush()
                continue
            old_version = seq.version or 0
            if seq.current_date != today:
                new_next, new_date = 1, today
            else:
                new_next, new_date = (seq.next_no or 1), (seq.current_date or today)
            number = f"{prefix}{stamp}{new_next:04d}"
            res = db.execute(
                update(Sequence)
                .where(Sequence.doc_type == key, Sequence.version == old_version)
                .values(next_no=new_next + 1, current_date=new_date,
                        version=old_version + 1, updated_at=datetime.utcnow())
            )
            if res.rowcount == 1:
                db.expire(seq)
                return number
            db.expire_all()
    raise RuntimeError(f"单据编号 {key} 并发冲突，请重试")


def reconcile_sequences(db=None):
    """启动时按当日已有单据的最大序号校准，保证老库平滑切换。"""
    own_session = db is None
    s = db if db is not None else SessionLocal()
    today = datetime.now().strftime("%Y%m%d")
    try:
        for doc_type, table, col, prefix in SOURCES:
            try:
                rows = s.execute(
                    text(f"SELECT {col} FROM {table} WHERE {col} LIKE :p"),
                    {"p": f"{prefix}{today}%"},
                ).fetchall()
            except Exception:
                continue  # 表不存在（极老的库）时跳过，不影响启动
            nums = []
            for (code,) in rows:
                m = re.search(r"(\d{4})$", str(code or ""))
                if m:
                    nums.append(int(m.group(1)))
            floor = max(nums) + 1 if nums else 1
            seq = s.query(Sequence).filter_by(doc_type=doc_type).first()
            p, pattern = PREFIX[doc_type]
            if seq is None:
                s.add(Sequence(doc_type=doc_type, prefix=p, date_pattern=pattern,
                               current_date=today, next_no=floor, version=0))
            elif (seq.current_date or "") == today and (seq.next_no or 1) < floor:
                seq.next_no = floor
                seq.version = (seq.version or 0) + 1
        if own_session:
            s.commit()
    finally:
        if own_session:
            s.close()
