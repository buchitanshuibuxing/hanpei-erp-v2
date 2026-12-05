"""报价相关 Pydantic 模型。"""
from datetime import date, datetime

from pydantic import BaseModel, Field


class QuoteItemIn(BaseModel):
    product_id: int | None = None
    oe_no: str = ""
    name_snapshot: str = ""
    package_snapshot: str = ""
    unit: str = "pcs"
    qty: float = 0
    unit_price: float = 0
    cost_snapshot: float = 0
    match_status: str = "MATCHED"


class QuoteCreate(BaseModel):
    customer_id: int | None = None
    buyer_name: str = ""
    buyer_name_ar: str = ""
    buyer_contact: str = ""
    buyer_phone: str = ""
    buyer_address: str = ""
    currency: str = "USD"
    exchange_rate: float = 1
    trade_terms: str = "FOB"
    loading_port: str = "China, Guangzhou"
    destination: str = ""
    delivery_days: int = 30
    payment_terms: list[dict] = Field(
        default_factory=lambda: [
            {"pct": 30, "label": "Deposit"},
            {"pct": 70, "label": "Before shipment"},
        ]
    )
    bank_account_id: int | None = None
    discount_pct: float = 0
    valid_until: date | None = None
    footer_note: str = ""
    items: list[QuoteItemIn] = Field(default_factory=list)


class QuoteItemOut(QuoteItemIn):
    id: int
    line_no: int
    amount: float

    class Config:
        from_attributes = True


class QuoteOut(BaseModel):
    id: int
    quote_no: str
    customer_id: int | None = None
    buyer_name: str
    buyer_name_ar: str
    buyer_contact: str
    buyer_phone: str
    buyer_address: str
    currency: str
    exchange_rate: float
    trade_terms: str
    loading_port: str
    destination: str
    delivery_days: int
    payment_terms: list[dict] | None = None
    bank_account_id: int | None = None
    discount_pct: float
    subtotal: float
    total: float
    valid_until: date | None = None
    status: str
    footer_note: str
    version: int = 1
    parent_quotation_id: int | None = None
    sent_at: datetime | None = None
    sent_channel: str
    created_at: datetime | None = None
    items: list[QuoteItemOut] = Field(default_factory=list)

    class Config:
        from_attributes = True


class MatchLineIn(BaseModel):
    oe: str = ""
    qty: float = 0
    name: str = ""


class MatchRequest(BaseModel):
    lines: list[MatchLineIn]


class CustomerIn(BaseModel):
    code: str = ""
    name: str
    name_ar: str = ""
    country: str = ""
    city: str = ""
    address: str = ""
    contact_name: str = ""
    phone: str = ""
    whatsapp: str = ""
    email: str = ""
    currency: str = "USD"
    owner_name: str = ""
    payment_policy: str = "NEW_DEPOSIT"
    credit_limit: float = 0
    credit_days: int = 0  # 账期天数（应收账龄起算）
    remark: str = ""


class CustomerOut(CustomerIn):
    id: int
    status: str

    class Config:
        from_attributes = True


class BankAccountIn(BaseModel):
    name: str
    beneficiary: str = ""
    bank_name: str = ""
    bank_address: str = ""
    swift: str = ""
    account_no: str = ""
    account_type: str = ""
    memo_requirements: str = ""


class BankAccountOut(BankAccountIn):
    id: int
    is_active: bool

    class Config:
        from_attributes = True
