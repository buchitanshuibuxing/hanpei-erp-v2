"""产品相关 Pydantic 模型。"""
from datetime import datetime

from pydantic import BaseModel, Field


class OENumberIn(BaseModel):
    oe_no: str
    oe_type: str = "OE"  # OE / CROSS / ALT
    is_primary: bool = True


class ProductBase(BaseModel):
    code: str
    name_cn: str
    name_en: str = ""
    category_id: int | None = None
    brand_grade: str = ""
    spec_params: dict = Field(default_factory=dict)
    unit: str = "pcs"
    package_type: str = ""
    inner_qty: int | None = None
    carton_qty: int | None = None
    net_weight: float | None = None
    gross_weight: float | None = None
    carton_volume: float | None = None
    barcode: str = ""
    standard_price: float = 0
    safety_qty: float = 0
    currency: str = "USD"
    status: str = "在售"
    remark: str = ""


class ProductCreate(ProductBase):
    oe_numbers: list[OENumberIn] = Field(default_factory=list)


class ProductUpdate(ProductCreate):
    pass


class OEOut(BaseModel):
    id: int
    oe_no: str
    oe_norm: str
    oe_type: str
    is_primary: bool

    class Config:
        from_attributes = True


class ProductOut(ProductBase):
    id: int
    oe_numbers: list[OEOut] = Field(default_factory=list)
    stock_qty: float = 0
    created_at: datetime | None = None
    updated_at: datetime | None = None

    class Config:
        from_attributes = True


class PageResponse(BaseModel):
    total: int
    page: int
    size: int
    items: list[ProductOut]


class CategoryOut(BaseModel):
    id: int
    name: str
    parent_id: int | None = None

    class Config:
        from_attributes = True


class CategoryIn(BaseModel):
    name: str
    parent_id: int | None = None
