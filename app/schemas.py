from pydantic import BaseModel, EmailStr
from typing import List, Optional
import datetime

# ==========================================
# CATEGORY SCHEMAS
# ==========================================
class CategoryBase(BaseModel):
    name: str
    slug: str
    parent_id: Optional[int] = None

class CategoryCreate(CategoryBase):
    pass

class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    parent_id: Optional[int] = None

class CategoryResponse(CategoryBase):
    id: int
    children: List["CategoryResponse"] = []

    class Config:
        from_attributes = True

# ==========================================
# USER SCHEMAS
# ==========================================
class UserBase(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = None

class UserRegister(UserBase):
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(UserBase):
    id: int
    role: str
    created_at: datetime.datetime

    class Config:
        from_attributes = True

# ==========================================
# ADDRESS SCHEMAS
# ==========================================
class AddressBase(BaseModel):
    name: str
    phone: str
    pincode: str
    line1: str
    city: str
    state: str
    is_default: Optional[bool] = False

class AddressCreate(AddressBase):
    pass

class AddressResponse(AddressBase):
    id: int
    user_id: int

    class Config:
        from_attributes = True

# ==========================================
# SESSION SCHEMAS
# ==========================================
class SessionResponse(BaseModel):
    session_token: str
    user_id: Optional[int]
    expires_at: datetime.datetime

    class Config:
        from_attributes = True

# ==========================================
# PRODUCT CARD & RECOMMENDED SCHEMAS
# ==========================================
class ProductCard(BaseModel):
    id: int
    slug: str
    title: str
    image: str
    mrp: int
    selling_price: int
    discount_percent: int
    rating_avg: float
    rating_count: int
    is_in_stock: bool
    seconds_remaining: Optional[int] = None
    social_proof_label: Optional[str] = None

    class Config:
        from_attributes = True

class HeroSlide(BaseModel):
    id: int
    image_url: str
    headline: str
    subheadline: Optional[str]
    discount_label: Optional[str]
    link_target: str

    class Config:
        from_attributes = True

class FeatureSlide(BaseModel):
    id: int
    image_url: str
    headline: str
    subheadline: Optional[str]
    discount_label: Optional[str]
    link_target: str

    class Config:
        from_attributes = True

class ReviewCard(BaseModel):
    id: int
    rating: int
    text: str
    photo_url: Optional[str]
    verified_purchase: bool
    reviewer_name: str
    product_title: str

    class Config:
        from_attributes = True

