from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

# ---------- Auth / User ----------


class UserCreate(BaseModel):
    email: str
    password: str = Field(min_length=6)
    full_name: Optional[str] = None
    role: str = "customer"


class UserLogin(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: Optional[str] = None
    role: str
    is_active: bool = True
    created_at: Optional[datetime] = None


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class RoleUpdate(BaseModel):
    role: str


# ---------- Category ----------


class CategoryCreate(BaseModel):
    name: str
    description: Optional[str] = None


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: Optional[str] = None


# ---------- Shop ----------


class ShopCreate(BaseModel):
    name: str
    description: Optional[str] = None


class ShopOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: Optional[str] = None
    owner_id: int
    created_at: Optional[datetime] = None


# ---------- Product ----------


class ProductCreate(BaseModel):
    name: str
    description: Optional[str] = None
    price: float = Field(ge=0)
    stock: int = Field(default=0, ge=0)
    category_id: Optional[int] = None
    shop_id: Optional[int] = None
    image_url: Optional[str] = None


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = Field(default=None, ge=0)
    stock: Optional[int] = Field(default=None, ge=0)
    category_id: Optional[int] = None
    shop_id: Optional[int] = None
    image_url: Optional[str] = None
    rating: Optional[float] = None


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: Optional[str] = None
    price: float
    stock: int
    category_id: Optional[int] = None
    shop_id: Optional[int] = None
    image_url: Optional[str] = None
    rating: float = 0.0
    created_at: Optional[datetime] = None


# ---------- Cart ----------


class CartItemCreate(BaseModel):
    product_id: int
    quantity: int = Field(default=1, ge=1)


class CartItemUpdate(BaseModel):
    quantity: int = Field(ge=1)


class CartItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    product_id: int
    quantity: int
    product: Optional[ProductOut] = None


# ---------- Order ----------


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_id: int
    product_id: int
    quantity: int
    price: float
    product: Optional[ProductOut] = None


class OrderCreate(BaseModel):
    shipping_address: str
    payment_method: str = "card"


class OrderStatusUpdate(BaseModel):
    status: str


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_number: str
    user_id: int
    total_amount: float
    status: str
    shipping_address: Optional[str] = None
    payment_method: Optional[str] = None
    payment_status: str
    created_at: Optional[datetime] = None
    items: list[OrderItemOut] = []
