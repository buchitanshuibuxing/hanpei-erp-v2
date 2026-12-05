"""用户模型（MVP：账号/密码/角色；权限细化随模块推进）。"""
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    name: Mapped[str] = mapped_column(String(64), default="")
    role: Mapped[str] = mapped_column(String(32), default="业务员")  # 业务员/采购/财务/跟单/管理员
    status: Mapped[str] = mapped_column(String(16), default="ACTIVE")

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
