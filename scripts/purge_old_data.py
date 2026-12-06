"""历史数据保留：按天数清理高频增长表。默认 dry-run，只有 --apply 才删除。

用法：
  python scripts/purge_old_data.py                  # 只看会清理多少，不删
  python scripts/purge_old_data.py --days 90 --apply
  DATABASE_URL=postgresql+psycopg://... python scripts/purge_old_data.py --apply

建议挂在 cron 前先执行 deploy/backup.sh，并在测试实例演练过恢复。
业务凭证（订单 / 报价 / 状态日志 / 库存余额）不在清理范围内。
"""
import argparse
import os
from datetime import datetime, timedelta

from sqlalchemy import create_engine, text

TABLES = {
    "audit_logs": "created_at",
    "idempotency_keys": "created_at",
    "notifications": "created_at",
    "stock_moves": "created_at",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=180, help="保留最近 N 天，默认 180")
    ap.add_argument("--apply", action="store_true", help="真正删除；不加则只统计")
    args = ap.parse_args()

    url = os.getenv("DATABASE_URL", "sqlite:///data/erp.db")
    cutoff = datetime.utcnow() - timedelta(days=args.days)
    engine = create_engine(url)
    total = 0
    print(f"数据库：{'sqlite' if url.startswith('sqlite') else 'postgresql'}")
    print(f"保留策略：删除 {cutoff:%Y-%m-%d %H:%M:%S} 之前的记录")
    with engine.begin() as conn:
        for table, col in TABLES.items():
            n = conn.execute(
                text(f"SELECT COUNT(*) FROM {table} WHERE {col} < :cut"), {"cut": cutoff}
            ).scalar() or 0
            total += n
            print(f"  {table:20s} 待清理 {n:8d} 行")
            if args.apply and n:
                conn.execute(
                    text(f"DELETE FROM {table} WHERE {col} < :cut"), {"cut": cutoff}
                )
    engine.dispose()
    print(f"合计 {total} 行 · " + ("已删除（--apply）" if args.apply else "DRY-RUN，未删除任何数据"))
    if not args.apply:
        print("确认无误后加 --apply；执行前请先跑 deploy/backup.sh")


if __name__ == "__main__":
    main()
