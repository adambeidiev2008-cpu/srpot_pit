from pydantic import BaseModel
from datetime import datetime


class ProductCreate(BaseModel):
    name: str
    price: float
    stock: int
    category_id: int


class ProductOut(BaseModel):
    id: int
    name: str
    price: float
    stock: int
    category_id: int

    class Config:
        from_attributes = True


class CartAdd(BaseModel):
    product_id: int
    qty: int = 1


class OrderOut(BaseModel):
    id: int
    user_id: int
    date: datetime
    total: float
    status: str