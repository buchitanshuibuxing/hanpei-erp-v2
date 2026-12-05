"""采购与库存域：suppliers / purchase_orders / warehouses / stock_balances / stock_moves。"""
from datetime import date, datetime

from sqlalchemy import (
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Supplier(Base):
    __tablename__ = "suppliers"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, default="")
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    contact_name: Mapped[str] = mapped_column(String(64), default="")
    phone: Mapped[str] = mapped_column(String(64), default="")
    payment_method: Mapped[str] = mapped_column(String(32), default="PREPAY")  # PREPAY/MONTHLY
    remark: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    po_no: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    supplier_id: Mapped[int | None] = mapped_column(ForeignKey("suppliers.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="ORDERED")  # ORDERED/PARTIAL_RECEIVED/RECEIVED/CLOSED/CANCELLED
    expected_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    total: Mapped[float] = mapped_column(Float, default=0)
    created_by: Mapped[int | None] = mapped_column(Integer, nullable=True)
    remark: Mapped[str] = mapped_column(Text, default="")

    supplier: Mapped[Supplier | None] = relationship()
    items: Mapped[list["PurchaseOrderItem"]] = relationship(
        back_populates="po", cascade="all, delete-orphan"
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class PurchaseOrderItem(Base):
    __tablename__ = "purchase_order_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    po_id: Mapped[int] = mapped_column(
        ForeignKey("purchase_orders.id", ondelete="CASCADE"), index=True, nullable=False
    )
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id"), nullable=True)
    oe_no: Mapped[str] = mapped_column(String(64), default="")
    name_snapshot: Mapped[str] = mapped_column(String(200), default="")
    unit: Mapped[str] = mapped_column(String(16), default="pcs")
    qty: Mapped[float] = mapped_column(Float, default=0)
    qty_received: Mapped[float] = mapped_column(Float, default=0)
    price: Mapped[float] = mapped_column(Float, default=0)
    amount: Mapped[float] = mapped_column(Float, default=0)

    po: Mapped[PurchaseOrder] = relationship(back_populates="items")


class Warehouse(Base):
    __tablename__ = "warehouses"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    type: Mapped[str] = mapped_column(String(16), default="FINISHED")  # FINISHED/SAMPLE/RETURN


class StockBalance(Base):
    __tablename__ = "stock_balances"
    __table_args__ = (UniqueConstraint("product_id", "warehouse_id", name="uq_stock_pw"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True, nullable=False)
    warehouse_id: Mapped[int] = mapped_column(ForeignKey("warehouses.id"), index=True, nullable=False)
    qty: Mapped[float] = mapped_column(Float, default=0)
    avg_cost: Mapped[float] = mapped_column(Float, default=0)  # 移动加权成本
    version: Mapped[int] = mapped_column(Integer, default=0)  # P2：库存乐观锁版本号

    product: Mapped["Product"] = relationship()  # noqa: F821
    warehouse: Mapped[Warehouse] = relationship()


class StockMove(Base):
    __tablename__ = "stock_moves"

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True, nullable=False)
    warehouse_id: Mapped[int] = mapped_column(ForeignKey("warehouses.id"), index=True, nullable=False)
    move_type: Mapped[str] = mapped_column(String(24), default="IN_PURCHASE")
    # IN_PURCHASE / OUT_SALE / IN_RETURN / OUT_RETURN / SAMPLE / ADJUST
    qty: Mapped[float] = mapped_column(Float, default=0)  # 正入负出
    cost: Mapped[float] = mapped_column(Float, default=0)
    ref_no: Mapped[str] = mapped_column(String(64), default="")
    note: Mapped[str] = mapped_column(Text, default="")
    operator_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    product: Mapped["Product"] = relationship()  # noqa: F821
    warehouse: Mapped[Warehouse] = relationship()


class Stocktake(Base):
    """库存盘点单：建单锁定账面快照 → 录实盘 → 确认生成盘盈盘亏调账。"""

    __tablename__ = "stocktakes"

    id: Mapped[int] = mapped_column(primary_key=True)
    take_no: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    warehouse_id: Mapped[int] = mapped_column(ForeignKey("warehouses.id"), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="DRAFT")  # DRAFT/CONFIRMED
    note: Mapped[str] = mapped_column(Text, default="")
    created_by: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    warehouse: Mapped[Warehouse] = relationship()
    items: Mapped[list["StocktakeItem"]] = relationship(back_populates="stocktake", cascade="all, delete-orphan")


class StocktakeItem(Base):
    __tablename__ = "stocktake_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    stocktake_id: Mapped[int] = mapped_column(ForeignKey("stocktakes.id"), index=True, nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True, nullable=False)
    book_qty: Mapped[float] = mapped_column(Float, default=0)  # 账面快照
    real_qty: Mapped[float | None] = mapped_column(Float, nullable=True)  # 实盘（未盘为 null）
    diff_qty: Mapped[float] = mapped_column(Float, default=0)  # 确认时 = 实盘 - 账面
    note: Mapped[str] = mapped_column(String(200), default="")

    stocktake: Mapped[Stocktake] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship()  # noqa: F821


class PurchaseReturn(Base):
    """采购退货单：关联原采购单 → 退货行 → 出库 + 自动生成退款付款单。"""

    __tablename__ = "purchase_returns"

    id: Mapped[int] = mapped_column(primary_key=True)
    return_no: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    purchase_order_id: Mapped[int | None] = mapped_column(ForeignKey("purchase_orders.id"), nullable=True)
    supplier_id: Mapped[int | None] = mapped_column(ForeignKey("suppliers.id"), nullable=True)
    warehouse_id: Mapped[int] = mapped_column(ForeignKey("warehouses.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="DRAFT")  # DRAFT/CONFIRMED
    note: Mapped[str] = mapped_column(Text, default="")
    created_by: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    supplier: Mapped[Supplier | None] = relationship()
    warehouse: Mapped[Warehouse] = relationship()
    purchase_order: Mapped[PurchaseOrder | None] = relationship()
    items: Mapped[list["PurchaseReturnItem"]] = relationship(back_populates="ret", cascade="all, delete-orphan")


class PurchaseReturnItem(Base):
    __tablename__ = "purchase_return_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    purchase_return_id: Mapped[int] = mapped_column(ForeignKey("purchase_returns.id"), index=True, nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True, nullable=False)
    name_snapshot: Mapped[str] = mapped_column(String(200), default="")
    qty: Mapped[float] = mapped_column(Float, default=0)
    price: Mapped[float] = mapped_column(Float, default=0)
    amount: Mapped[float] = mapped_column(Float, default=0)

    ret: Mapped[PurchaseReturn] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship()  # noqa: F821
