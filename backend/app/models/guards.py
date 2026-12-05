"""P2 业务护栏：编号序列 / 幂等键 / 门户确认留痕。

从 hanpei-erp v1.0.4 的 P0 护栏移植，按 new-erp 的 SQLAlchemy 2.0 风格重写。
新增模型必须同步注册到 app.models.__init__，否则 Alembic autogenerate 会漏表。
"""
from datetime import datetime

from sqlalchemy import JSON, DateTime, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Sequence(Base):
    """单据编号序列：按日归零 + version CAS 防并发撞号（不再用 count()+1）。"""

    __tablename__ = "sequences"

    id: Mapped[int] = mapped_column(primary_key=True)
    doc_type: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    prefix: Mapped[str] = mapped_column(String(8), default="")
    date_pattern: Mapped[str] = mapped_column(String(16), default="%Y%m%d")
    current_date: Mapped[str] = mapped_column(String(8), default="")
    next_no: Mapped[int] = mapped_column(Integer, default=1)
    version: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class IdempotencyKey(Base):
    """写接口幂等：同一个 Idempotency-Key 只执行一次，重试返回首次响应。"""

    __tablename__ = "idempotency_keys"

    id: Mapped[int] = mapped_column(primary_key=True)
    idempotency_key: Mapped[str] = mapped_column(
        String(128), unique=True, nullable=False, index=True
    )
    endpoint: Mapped[str] = mapped_column(String(128), default="")
    user_name: Mapped[str] = mapped_column(String(64), default="")
    response_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class PortalConfirmation(Base):
    """客户门户确认留痕：独立于订单状态，重复确认只累加次数。"""

    __tablename__ = "portal_confirmations"
    __table_args__ = (
        UniqueConstraint("order_id", "customer_id", name="uq_portal_confirmation_order_customer"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    customer_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    portal_user: Mapped[str] = mapped_column(String(64), default="")
    confirmed_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    confirm_count: Mapped[int] = mapped_column(Integer, default=1)
    ip: Mapped[str] = mapped_column(String(64), default="")
    note: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(16), default="CONFIRMED")
