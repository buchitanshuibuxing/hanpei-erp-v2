"""邮件域：mail_messages（收发归档，按客户关联）。"""
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class MailMessage(Base):
    __tablename__ = "mail_messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    direction: Mapped[str] = mapped_column(String(8), default="OUT")  # OUT/IN
    subject: Mapped[str] = mapped_column(String(300), default="")
    from_addr: Mapped[str] = mapped_column(String(200), default="")
    to_addr: Mapped[str] = mapped_column(String(200), default="")
    cc_addr: Mapped[str] = mapped_column(String(200), default="")
    body_text: Mapped[str] = mapped_column(Text, default="")
    customer_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    ref_no: Mapped[str] = mapped_column(String(64), default="")  # 关联单号
    message_id: Mapped[str] = mapped_column(String(200), default="")
    status: Mapped[str] = mapped_column(String(16), default="SENT")  # SENT/RECEIVED/FAILED
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
