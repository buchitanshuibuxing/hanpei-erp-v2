"""客户与银行账户（报价单 BUYER / BANK DETAILS 数据源）。"""
from datetime import date, datetime

from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, index=True, default="")
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    name_ar: Mapped[str] = mapped_column(String(200), default="")  # 阿拉伯语名
    country: Mapped[str] = mapped_column(String(64), default="")
    city: Mapped[str] = mapped_column(String(64), default="")
    address: Mapped[str] = mapped_column(String(300), default="")
    contact_name: Mapped[str] = mapped_column(String(64), default="")
    phone: Mapped[str] = mapped_column(String(64), default="")
    whatsapp: Mapped[str] = mapped_column(String(64), default="")
    email: Mapped[str] = mapped_column(String(128), default="")
    currency: Mapped[str] = mapped_column(String(8), default="USD")
    payment_policy: Mapped[str] = mapped_column(String(32), default="NEW_DEPOSIT")
    credit_limit: Mapped[float] = mapped_column(Float, default=0)
    credit_days: Mapped[int] = mapped_column(Integer, default=0)  # 账期天数（0=无账期，应收账龄起算用）
    owner_name: Mapped[str] = mapped_column(String(64), default="")  # 所属业务员（客户交接）
    status: Mapped[str] = mapped_column(String(16), default="ACTIVE")
    remark: Mapped[str] = mapped_column(Text, default="")

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class BankAccount(Base):
    __tablename__ = "bank_accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)  # 显示名
    beneficiary: Mapped[str] = mapped_column(String(200), default="")
    bank_name: Mapped[str] = mapped_column(String(200), default="")
    bank_address: Mapped[str] = mapped_column(String(300), default="")
    swift: Mapped[str] = mapped_column(String(32), default="")
    account_no: Mapped[str] = mapped_column(String(64), default="")
    account_type: Mapped[str] = mapped_column(String(64), default="")
    memo_requirements: Mapped[str] = mapped_column(String(300), default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
