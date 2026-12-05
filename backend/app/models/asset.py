"""素材域：watermark_templates（水印模板）/ social_posts（发帖记录）/ 图片批量上传匹配。"""
import os
import re
import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "uploads")


class WatermarkTemplate(Base):
    __tablename__ = "watermark_templates"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    owner_name: Mapped[str] = mapped_column(String(64), default="")  # 空=公司模板
    content_text: Mapped[str] = mapped_column(String(300), default="")
    logo_path: Mapped[str] = mapped_column(String(300), default="")
    position: Mapped[str] = mapped_column(String(24), default="TILED")  # TILED/CENTER/BOTTOM_RIGHT/BAR
    opacity: Mapped[int] = mapped_column(Integer, default=85)
    font_size: Mapped[int] = mapped_column(Integer, default=12)
    color: Mapped[str] = mapped_column(String(16), default="#FFFFFF")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class SocialPost(Base):
    __tablename__ = "social_posts"

    id: Mapped[int] = mapped_column(primary_key=True)
    channel: Mapped[str] = mapped_column(String(24), default="FACEBOOK")
    post_url: Mapped[str] = mapped_column(String(500), default="")
    content: Mapped[str] = mapped_column(Text, default="")
    image_refs: Mapped[str] = mapped_column(Text, default="")  # 逗号分隔的图片/型号引用
    user_name: Mapped[str] = mapped_column(String(64), default="")
    posted_at: Mapped[DateTime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


def parse_oe_from_filename(filename: str) -> str:
    """从文件名提取 OE 号：数字-数字/字母段（如 25100-03011_main.jpg → 25100-03011）。"""
    m = re.search(r"(?<![0-9A-Z])(\d{4,6}[-_ ]?[0-9A-Z]{3,7})(?![0-9A-Z])", filename.upper())
    return m.group(1) if m else ""


def save_upload(file_bytes: bytes, filename: str) -> str:
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    ext = os.path.splitext(filename)[1] or ".jpg"
    path = os.path.join(UPLOAD_DIR, f"{uuid.uuid4().hex}{ext}")
    with open(path, "wb") as f:
        f.write(file_bytes)
    return path
