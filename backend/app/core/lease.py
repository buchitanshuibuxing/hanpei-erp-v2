"""跨进程定时任务租约：复用 settings 表，不新增表、不引入消息队列。

多实例 / 多 worker 下只让一个进程执行每小时的自动催办；租约到期自动失效，
进程崩溃也不会永久占用。
"""
from datetime import datetime, timedelta

from sqlalchemy import text
from sqlalchemy.orm import Session


def try_acquire(db: Session, name: str, ttl_seconds: int = 3300) -> bool:
    """原子占位：仅当无租约或租约已过期时写入成功。"""
    now = datetime.utcnow()
    expire = (now + timedelta(seconds=ttl_seconds)).isoformat()
    stmt = text(
        "INSERT INTO settings (key, value, updated_at) VALUES (:k, :v, :now) "
        "ON CONFLICT(key) DO UPDATE SET value = :v, updated_at = :now "
        "WHERE settings.value IS NULL OR settings.value = '' OR settings.value < :now"
    )
    result = db.execute(stmt, {"k": f"lease:{name}", "v": expire, "now": now})
    db.commit()
    return bool(result.rowcount and result.rowcount > 0)


def release(db: Session, name: str) -> None:
    db.execute(text("UPDATE settings SET value = '' WHERE key = :k"),
               {"k": f"lease:{name}"})
    db.commit()
