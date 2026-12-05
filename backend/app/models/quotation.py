"""报价单域：quotations / quotation_items。"""
from datetime import date, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Quotation(Base):
    __tablename__ = "quotations"

    id: Mapped[int] = mapped_column(primary_key=True)
    quote_no: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("customers.id"), nullable=True)
    # BUYER 快照（生成单据时固化，客户档案后续修改不影响历史单据）
    buyer_name: Mapped[str] = mapped_column(String(200), default="")
    buyer_name_ar: Mapped[str] = mapped_column(String(200), default="")
    buyer_contact: Mapped[str] = mapped_column(String(128), default="")
    buyer_phone: Mapped[str] = mapped_column(String(64), default="")
    buyer_address: Mapped[str] = mapped_column(String(300), default="")

    currency: Mapped[str] = mapped_column(String(8), default="USD")
    exchange_rate: Mapped[float] = mapped_column(Float, default=1)
    trade_terms: Mapped[str] = mapped_column(String(32), default="FOB")
    loading_port: Mapped[str] = mapped_column(String(64), default="China, Guangzhou")
    destination: Mapped[str] = mapped_column(String(64), default="")
    delivery_days: Mapped[int] = mapped_column(Integer, default=30)

    payment_terms: Mapped[list | None] = mapped_column(JSON, default=list)  # [{pct,label}]
    bank_account_id: Mapped[int | None] = mapped_column(ForeignKey("bank_accounts.id"), nullable=True)

    discount_pct: Mapped[float] = mapped_column(Float, default=0)
    subtotal: Mapped[float] = mapped_column(Float, default=0)
    total: Mapped[float] = mapped_column(Float, default=0)

    valid_until: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="DRAFT")  # DRAFT/SENT/CONFIRMED/REJECTED/EXPIRED/CONVERTED
    footer_note: Mapped[str] = mapped_column(Text, default="")
    sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    sent_channel: Mapped[str] = mapped_column(String(24), default="")
    created_by: Mapped[int | None] = mapped_column(Integer, nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1)  # 版本链（砍价来回留痕）
    parent_quotation_id: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 复制/版本来源

    items: Mapped[list["QuotationItem"]] = relationship(
        back_populates="quotation", cascade="all, delete-orphan", order_by="QuotationItem.line_no"
    )

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class QuotationItem(Base):
    __tablename__ = "quotation_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    quotation_id: Mapped[int] = mapped_column(
        ForeignKey("quotations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    line_no: Mapped[int] = mapped_column(Integer, default=1)
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id"), nullable=True)
    # 快照字段：产品改名改价不影响历史报价
    oe_no: Mapped[str] = mapped_column(String(64), default="")
    name_snapshot: Mapped[str] = mapped_column(String(200), default="")
    package_snapshot: Mapped[str] = mapped_column(String(64), default="")
    unit: Mapped[str] = mapped_column(String(16), default="pcs")
    qty: Mapped[float] = mapped_column(Float, default=0)
    unit_price: Mapped[float] = mapped_column(Float, default=0)
    amount: Mapped[float] = mapped_column(Float, default=0)
    cost_snapshot: Mapped[float] = mapped_column(Float, default=0)
    match_status: Mapped[str] = mapped_column(String(16), default="MATCHED")  # MATCHED/SUBSTITUTED/UNMATCHED
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)

    quotation: Mapped[Quotation] = relationship(back_populates="items")
