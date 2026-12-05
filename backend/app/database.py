"""数据库引擎与会话。SQLite（开发）/ PostgreSQL（生产）通用。"""
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings

if settings.database_url.startswith("sqlite"):
    os.makedirs("data", exist_ok=True)
    _connect_args = {"check_same_thread": False}
else:
    _connect_args = {}

engine = create_engine(settings.database_url, connect_args=_connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_columns():
    """轻量列迁移（SQLite 开发库兼容；生产 PostgreSQL 由 Alembic 迁移管理）。"""
    if engine.dialect.name != "sqlite":
        return
    additions = {
        "customers": ["owner_name VARCHAR(64) DEFAULT ''", "credit_days INTEGER DEFAULT 0"],
        "shipments": ["pl_file_path VARCHAR(300) DEFAULT ''"],
        "quotations": ["version INTEGER DEFAULT 1", "parent_quotation_id INTEGER"],
        "sales_orders": [
            "owner_name VARCHAR(64) DEFAULT ''",
            "shipping_cost DOUBLE PRECISION DEFAULT 0",
            "other_cost DOUBLE PRECISION DEFAULT 0",
            "commission_paid_at TIMESTAMP",
            "customer_confirmed_at TIMESTAMP",
            "due_date DATE",
        ],
        "products": ["safety_qty DOUBLE PRECISION DEFAULT 0"],
        "leads": [
            "company VARCHAR(128) DEFAULT ''",
            "facebook VARCHAR(200) DEFAULT ''",
            "customer_type VARCHAR(24) DEFAULT 'UNKNOWN'",
        ],
    }
    from sqlalchemy import text

    with engine.connect() as conn:
        for table, cols in additions.items():
            existing = {
                row[1]
                for row in conn.execute(text(f"PRAGMA table_info({table})")).fetchall()
            }
            for ddl in cols:
                col = ddl.split()[0]
                if existing and col not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {ddl}"))
        conn.commit()
