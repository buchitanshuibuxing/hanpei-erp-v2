"""CRM 域：contacts（联系人）/ leads（线索）/ follow_ups（跟进记录）。"""
from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Contact(Base):
    __tablename__ = "customer_contacts"

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(64), default="")
    title: Mapped[str] = mapped_column(String(64), default="")
    phone: Mapped[str] = mapped_column(String(64), default="")
    whatsapp: Mapped[str] = mapped_column(String(64), default="")
    email: Mapped[str] = mapped_column(String(128), default="")
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)
    preference_lang: Mapped[str] = mapped_column(String(32), default="")


class FollowUp(Base):
    __tablename__ = "follow_ups"

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int | None] = mapped_column(index=True, nullable=True)
    lead_id: Mapped[int | None] = mapped_column(index=True, nullable=True)
    user_name: Mapped[str] = mapped_column(String(64), default="")
    ftype: Mapped[str] = mapped_column(String(24), default="WHATSAPP")  # WHATSAPP/CALL/EMAIL/MEETING
    content: Mapped[str] = mapped_column(Text, default="")
    next_follow_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Lead(Base):
    __tablename__ = "leads"

    id: Mapped[int] = mapped_column(primary_key=True)
    channel: Mapped[str] = mapped_column(String(32), default="WHATSAPP")
    # FB_POST / FB_AD / WHATSAPP / EXHIBITION / ALIBABA / REFERRAL / MANUAL
    channel_ref: Mapped[str] = mapped_column(String(200), default="")  # 帖子/广告标识
    contact_name: Mapped[str] = mapped_column(String(64), default="")
    company: Mapped[str] = mapped_column(String(128), default="")  # 公司/店名
    phone: Mapped[str] = mapped_column(String(64), default="")
    whatsapp: Mapped[str] = mapped_column(String(64), default="")
    facebook: Mapped[str] = mapped_column(String(200), default="")  # FB 主页/账号
    email: Mapped[str] = mapped_column(String(128), default="")
    country: Mapped[str] = mapped_column(String(64), default="")
    customer_type: Mapped[str] = mapped_column(String(24), default="UNKNOWN")  # WHOLESALE/RETAIL/REPAIR/TRADE/SHOP/UNKNOWN
    interest_products: Mapped[str] = mapped_column(Text, default="")  # 意向型号（逗号分隔）
    owner_name: Mapped[str] = mapped_column(String(64), default="")
    status: Mapped[str] = mapped_column(String(16), default="NEW")  # NEW/CONTACTED/QUOTED/CONVERTED/LOST
    score: Mapped[int] = mapped_column(Integer, default=0)
    converted_customer_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
