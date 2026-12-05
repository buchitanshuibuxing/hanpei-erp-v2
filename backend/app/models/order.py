"""销售订单域：sales_orders / sales_order_items / shipments（分批）/ shipment_items / payments / order_status_logs。"""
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

# 订单状态机：待收定金 → 备货中 → 待收尾款 → 待出运 → 部分出运/已出运 → 代收回款 → 已结案
ORDER_FLOW = [
    "PENDING_DEPOSIT",
    "PREPARING",
    "PENDING_BALANCE",
    "READY_SHIP",
    "PARTIAL_SHIPPED",
    "SHIPPED",
    "COLLECTING",
    "CLOSED",
]


class SalesOrder(Base):
    __tablename__ = "sales_orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_no: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    quotation_id: Mapped[int | None] = mapped_column(ForeignKey("quotations.id"), nullable=True)
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("customers.id"), nullable=True)
    # BUYER 快照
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
    delivery_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)  # 应收到期日（提单日+账期，应收账龄起算日）

    payment_terms: Mapped[list | None] = mapped_column(JSON, default=list)
    bank_account_id: Mapped[int | None] = mapped_column(ForeignKey("bank_accounts.id"), nullable=True)

    discount_pct: Mapped[float] = mapped_column(Float, default=0)
    subtotal: Mapped[float] = mapped_column(Float, default=0)
    total: Mapped[float] = mapped_column(Float, default=0)
    received_amount: Mapped[float] = mapped_column(Float, default=0)

    status: Mapped[str] = mapped_column(String(24), default="PENDING_DEPOSIT")
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)
    sample_free: Mapped[bool] = mapped_column(Boolean, default=False)
    owner_name: Mapped[str] = mapped_column(String(64), default="")  # 所属业务员（数据权限/提成归属）
    shipping_cost: Mapped[float] = mapped_column(Float, default=0)  # 运费/港杂（利润核算用）
    other_cost: Mapped[float] = mapped_column(Float, default=0)  # 其他费用
    commission_paid_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)  # 提成发放标记
    customer_confirmed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)  # 门户客户确认
    source_channel: Mapped[str] = mapped_column(String(64), default="")
    created_by: Mapped[int | None] = mapped_column(Integer, nullable=True)
    remark: Mapped[str] = mapped_column(Text, default="")

    items: Mapped[list["SalesOrderItem"]] = relationship(
        back_populates="order", cascade="all, delete-orphan", order_by="SalesOrderItem.line_no"
    )
    shipments: Mapped[list["Shipment"]] = relationship(
        back_populates="order", cascade="all, delete-orphan", order_by="Shipment.batch_seq"
    )
    payments: Mapped[list["Payment"]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class SalesOrderItem(Base):
    __tablename__ = "sales_order_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(
        ForeignKey("sales_orders.id", ondelete="CASCADE"), index=True, nullable=False
    )
    line_no: Mapped[int] = mapped_column(Integer, default=1)
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id"), nullable=True)
    oe_no: Mapped[str] = mapped_column(String(64), default="")
    name_snapshot: Mapped[str] = mapped_column(String(200), default="")
    package_snapshot: Mapped[str] = mapped_column(String(64), default="")
    unit: Mapped[str] = mapped_column(String(16), default="pcs")
    qty: Mapped[float] = mapped_column(Float, default=0)
    qty_shipped: Mapped[float] = mapped_column(Float, default=0)
    unit_price: Mapped[float] = mapped_column(Float, default=0)
    amount: Mapped[float] = mapped_column(Float, default=0)
    cost_snapshot: Mapped[float] = mapped_column(Float, default=0)

    order: Mapped[SalesOrder] = relationship(back_populates="items")


class Shipment(Base):
    """出运批次：一张订单可拆多批。"""

    __tablename__ = "shipments"

    id: Mapped[int] = mapped_column(primary_key=True)
    shipment_no: Mapped[str] = mapped_column(String(40), unique=True, index=True, default="")
    order_id: Mapped[int] = mapped_column(
        ForeignKey("sales_orders.id", ondelete="CASCADE"), index=True, nullable=False
    )
    batch_seq: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(24), default="PLANNED")
    # PLANNED/BOOKING/LOADED/CLEARED/DEPARTED/ARRIVED/RECEIVED
    etd: Mapped[date | None] = mapped_column(Date, nullable=True)
    eta: Mapped[date | None] = mapped_column(Date, nullable=True)
    bl_no: Mapped[str] = mapped_column(String(64), default="")
    forwarder: Mapped[str] = mapped_column(String(128), default="")
    total_ctn: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_weight: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_cbm: Mapped[float | None] = mapped_column(Float, nullable=True)
    pl_file_path: Mapped[str] = mapped_column(String(300), default="")  # 最新装箱单 PDF（生成/导入后持久化）
    collection_flag: Mapped[bool] = mapped_column(Boolean, default=False)
    remark: Mapped[str] = mapped_column(Text, default="")

    order: Mapped[SalesOrder] = relationship(back_populates="shipments")
    items: Mapped[list["ShipmentItem"]] = relationship(
        back_populates="shipment", cascade="all, delete-orphan"
    )
    cartons: Mapped[list["ShipmentCarton"]] = relationship(
        back_populates="shipment", cascade="all, delete-orphan"
    )

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class ShipmentItem(Base):
    __tablename__ = "shipment_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    shipment_id: Mapped[int] = mapped_column(
        ForeignKey("shipments.id", ondelete="CASCADE"), index=True, nullable=False
    )
    order_item_id: Mapped[int | None] = mapped_column(
        ForeignKey("sales_order_items.id"), nullable=True
    )
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id"), nullable=True)
    oe_no: Mapped[str] = mapped_column(String(64), default="")
    name_snapshot: Mapped[str] = mapped_column(String(200), default="")
    name_en: Mapped[str] = mapped_column(String(200), default="")
    unit: Mapped[str] = mapped_column(String(16), default="pcs")
    qty: Mapped[float] = mapped_column(Float, default=0)
    ctn_no: Mapped[str] = mapped_column(String(32), default="")
    amount: Mapped[float] = mapped_column(Float, default=0)

    shipment: Mapped[Shipment] = relationship(back_populates="items")


class ShipmentCarton(Base):
    """分箱明细：每箱一行（箱号/尺寸/重量/备注），供装箱单分箱表与唛头。"""

    __tablename__ = "shipment_cartons"

    id: Mapped[int] = mapped_column(primary_key=True)
    shipment_id: Mapped[int] = mapped_column(
        ForeignKey("shipments.id", ondelete="CASCADE"), index=True, nullable=False
    )
    ctn_no: Mapped[str] = mapped_column(String(16), default="1")
    length: Mapped[float | None] = mapped_column(Float, nullable=True)
    width: Mapped[float | None] = mapped_column(Float, nullable=True)
    height: Mapped[float | None] = mapped_column(Float, nullable=True)
    weight: Mapped[float | None] = mapped_column(Float, nullable=True)
    note: Mapped[str] = mapped_column(String(200), default="")

    shipment: Mapped[Shipment] = relationship(back_populates="cartons")


class Payment(Base):
    """收款登记（定金/尾款/货代代收）；登记后自动驱动订单状态。"""

    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(
        ForeignKey("sales_orders.id", ondelete="CASCADE"), index=True, nullable=False
    )
    stage: Mapped[str] = mapped_column(String(16), default="BALANCE")  # DEPOSIT/BALANCE/COLLECTION
    method: Mapped[str] = mapped_column(String(16), default="TT")  # TT/COLLECTION/CASH
    amount: Mapped[float] = mapped_column(Float, default=0)
    fee_amount: Mapped[float] = mapped_column(Float, default=0)  # 代收手续费
    currency: Mapped[str] = mapped_column(String(8), default="USD")
    water_bill_no: Mapped[str] = mapped_column(String(64), default="")
    forwarder: Mapped[str] = mapped_column(String(128), default="")
    received_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    note: Mapped[str] = mapped_column(Text, default="")
    created_by: Mapped[int | None] = mapped_column(Integer, nullable=True)

    order: Mapped[SalesOrder] = relationship(back_populates="payments")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class OrderStatusLog(Base):
    __tablename__ = "order_status_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(
        ForeignKey("sales_orders.id", ondelete="CASCADE"), index=True, nullable=False
    )
    from_status: Mapped[str] = mapped_column(String(24), default="")
    to_status: Mapped[str] = mapped_column(String(24), default="")
    trigger: Mapped[str] = mapped_column(String(24), default="MANUAL")  # MANUAL/PAYMENT/SHIPMENT/SYSTEM
    note: Mapped[str] = mapped_column(Text, default="")
    operator_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
