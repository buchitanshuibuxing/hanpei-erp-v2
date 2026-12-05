"""获客域：海关数据（CustomsRecord）。地图采集直接转线索。"""
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Float, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class CustomsRecord(Base):
    """海关交易记录（获客线索来源：谁在买汽配、买什么、从谁买）。"""

    __tablename__ = "customs_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    trade_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    buyer_name: Mapped[str] = mapped_column(String(200), default="")
    buyer_country: Mapped[str] = mapped_column(String(64), default="")
    supplier_name: Mapped[str] = mapped_column(String(200), default="")
    product_desc: Mapped[str] = mapped_column(Text, default="")
    hs_code: Mapped[str] = mapped_column(String(32), default="")
    amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(String(64), default="")  # 数据来源标识
    lead_id: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 已转线索
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
