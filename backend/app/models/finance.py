"""财务与系统：bill（付款/报销单含审批）/ setting（系统参数）。"""
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Float, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Bill(Base):
    """付款/报销单：采购付款、费用报销，金额分级审批。"""

    __tablename__ = "bills"

    id: Mapped[int] = mapped_column(primary_key=True)
    bill_no: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    bill_type: Mapped[str] = mapped_column(String(24), default="PURCHASE")  # PURCHASE/EXPENSE/REFUND
    payee: Mapped[str] = mapped_column(String(200), default="")  # 供应商/收款方
    amount: Mapped[float] = mapped_column(Float, default=0)
    currency: Mapped[str] = mapped_column(String(8), default="CNY")
    purpose: Mapped[str] = mapped_column(String(300), default="")
    ref_no: Mapped[str] = mapped_column(String(64), default="")  # 关联采购单号/订单号
    status: Mapped[str] = mapped_column(String(16), default="PENDING")  # PENDING/APPROVED/PAID/REJECTED
    need_approve: Mapped[bool] = mapped_column(default=False)  # 超额度需审批
    approved_by: Mapped[str] = mapped_column(String(64), default="")
    paid_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_by: Mapped[int | None] = mapped_column(Integer, nullable=True)
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Setting(Base):
    """系统参数（key-value）：提成比例、公司抬头、审批额度等。"""

    __tablename__ = "settings"

    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    value: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class Rebate(Base):
    """出口退税登记与跟踪。"""

    __tablename__ = "rebates"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    order_no: Mapped[str] = mapped_column(String(32), default="")
    customs_doc_no: Mapped[str] = mapped_column(String(64), default="")
    invoice_no: Mapped[str] = mapped_column(String(64), default="")
    rebate_amount: Mapped[float] = mapped_column(Float, default=0)
    status: Mapped[str] = mapped_column(String(16), default="PENDING")  # PENDING/APPLIED/RECEIVED
    received_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Claim(Base):
    """售后索赔/退货登记（v1）。"""

    __tablename__ = "claims"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    order_no: Mapped[str] = mapped_column(String(32), default="")
    customer_name: Mapped[str] = mapped_column(String(128), default="")
    claim_type: Mapped[str] = mapped_column(String(16), default="REFUND")  # REFUND 退货 / REPLACE 补货 / CLAIM 索赔
    amount: Mapped[float] = mapped_column(Float, default=0)
    status: Mapped[str] = mapped_column(String(16), default="OPEN")  # OPEN 处理中 / RESOLVED 已解决 / REJECTED 已拒
    reason: Mapped[str] = mapped_column(Text, default="")
    resolution: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
