"""客户规则价：客户 / 产品 / OE + 数量阶梯 + 币种 + 有效期的轻量价格规则。"""
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Float, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class PriceRule(Base):
    """报价取价优先级：客户协议价 > 客户历史价 > 产品标准价。

    customer_id 为空表示所有客户；product_id 与 oe_norm 都为空表示所有产品。
    max_qty=0 表示不限上限；currency 为空表示不限币种（按报价币种原样套用）。
    """

    __tablename__ = "price_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    customer_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    product_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    oe_norm: Mapped[str] = mapped_column(String(64), default="", index=True)
    brand_grade: Mapped[str] = mapped_column(String(32), default="")
    min_qty: Mapped[float] = mapped_column(Float, default=0)
    max_qty: Mapped[float] = mapped_column(Float, default=0)  # 0 = 不限
    currency: Mapped[str] = mapped_column(String(8), default="")
    price: Mapped[float] = mapped_column(Float, default=0)
    priority: Mapped[int] = mapped_column(Integer, default=0)
    valid_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    valid_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="ACTIVE", index=True)
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
