"""产品域模型：products / product_oe_numbers / product_images。"""
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"), nullable=True)

    products: Mapped[list["Product"]] = relationship(back_populates="category")


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name_cn: Mapped[str] = mapped_column(String(200), nullable=False)
    name_en: Mapped[str] = mapped_column(String(200), default="")
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"), nullable=True)
    brand_grade: Mapped[str] = mapped_column(String(32), default="")  # 原厂/品牌/副厂
    spec_params: Mapped[dict | None] = mapped_column(JSON, default=dict)
    unit: Mapped[str] = mapped_column(String(16), default="pcs")
    package_type: Mapped[str] = mapped_column(String(64), default="")  # 包装方式（报价单 PACKAGE 列）
    inner_qty: Mapped[int | None] = mapped_column(Integer, nullable=True)
    carton_qty: Mapped[int | None] = mapped_column(Integer, nullable=True)
    net_weight: Mapped[float | None] = mapped_column(Float, nullable=True)
    gross_weight: Mapped[float | None] = mapped_column(Float, nullable=True)
    carton_volume: Mapped[float | None] = mapped_column(Float, nullable=True)
    barcode: Mapped[str] = mapped_column(String(64), default="")
    standard_price: Mapped[float] = mapped_column(Float, default=0)
    safety_qty: Mapped[float] = mapped_column(Float, default=0)  # 安全库存线（低库存预警）
    currency: Mapped[str] = mapped_column(String(8), default="USD")
    status: Mapped[str] = mapped_column(String(16), default="在售")  # 在售/停售/待开发
    remark: Mapped[str] = mapped_column(Text, default="")

    category: Mapped[Category | None] = relationship(back_populates="products")
    oe_numbers: Mapped[list["ProductOENumber"]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )
    images: Mapped[list["ProductImage"]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class ProductOENumber(Base):
    __tablename__ = "product_oe_numbers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True, nullable=False
    )
    oe_no: Mapped[str] = mapped_column(String(64), nullable=False)  # 原样
    oe_norm: Mapped[str] = mapped_column(String(64), index=True, nullable=False)  # 规范化：去空格横杠大写
    oe_type: Mapped[str] = mapped_column(String(16), default="OE")  # OE/CROSS/ALT
    is_primary: Mapped[bool] = mapped_column(Boolean, default=True)

    product: Mapped[Product] = relationship(back_populates="oe_numbers")


class ProductImage(Base):
    __tablename__ = "product_images"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True, nullable=False
    )
    source: Mapped[str] = mapped_column(String(16), default="LOCAL")  # LOCAL / MATERIAL
    material_image_id: Mapped[str] = mapped_column(String(64), default="")
    file_path: Mapped[str] = mapped_column(String(500), default="")
    thumb_path: Mapped[str] = mapped_column(String(500), default="")
    is_main: Mapped[bool] = mapped_column(Boolean, default=False)
    filename: Mapped[str] = mapped_column(String(255), default="")

    product: Mapped[Product] = relationship(back_populates="images")
