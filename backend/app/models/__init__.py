"""全部模型注册入口：create_all 与 Alembic autogenerate 的唯一事实源。

修复（2026-12-05，从 hanpei-erp v1.0.4 移植）：旧版只注册 14 个类，其余表依赖
API 模块被 import 时「顺带」注册，导致迁移生成只能看到一半表，且建表结果
依赖 import 顺序。这里显式注册全部 40 个模型类。
"""
from app.models.asset import SocialPost, WatermarkTemplate
from app.models.crm import Contact, FollowUp, Lead
from app.models.customer import BankAccount, Customer
from app.models.finance import Bill, Claim, Rebate, Setting
from app.models.growth import CustomsRecord
from app.models.guards import IdempotencyKey, PortalConfirmation, Sequence
from app.models.price_rule import PriceRule
from app.models.mail import MailMessage
from app.models.order import (
    OrderStatusLog,
    Payment,
    SalesOrder,
    SalesOrderItem,
    Shipment,
    ShipmentCarton,
    ShipmentItem,
)
from app.models.portal import PortalAccount
from app.models.product import Category, Product, ProductImage, ProductOENumber
from app.models.purchase import (
    PurchaseOrder,
    PurchaseOrderItem,
    PurchaseReturn,
    PurchaseReturnItem,
    StockBalance,
    StockMove,
    Stocktake,
    StocktakeItem,
    Supplier,
    Warehouse,
)
from app.models.quotation import Quotation, QuotationItem
from app.models.system import AuditLog, Notification
from app.models.user import User

__all__ = [
    "AuditLog",
    "BankAccount",
    "Bill",
    "Category",
    "Claim",
    "Contact",
    "CustomsRecord",
    "Customer",
    "FollowUp",
    "IdempotencyKey",
    "Lead",
    "MailMessage",
    "Notification",
    "OrderStatusLog",
    "Payment",
    "PortalAccount",
    "PortalConfirmation",
    "PriceRule",
    "Product",
    "ProductImage",
    "ProductOENumber",
    "PurchaseOrder",
    "PurchaseOrderItem",
    "PurchaseReturn",
    "PurchaseReturnItem",
    "Quotation",
    "QuotationItem",
    "Rebate",
    "SalesOrder",
    "SalesOrderItem",
    "Setting",
    "Sequence",
    "Shipment",
    "ShipmentCarton",
    "ShipmentItem",
    "SocialPost",
    "StockBalance",
    "StockMove",
    "Stocktake",
    "StocktakeItem",
    "Supplier",
    "User",
    "Warehouse",
    "WatermarkTemplate",
]
