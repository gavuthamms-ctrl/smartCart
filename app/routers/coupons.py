import datetime
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from ..database import get_db
from .. import models
from ..routers.auth import get_or_create_session_id
from .cart import get_or_create_cart, get_product_current_price_and_offer

router = APIRouter(prefix="/api/coupons", tags=["coupons"])

class ApplyCouponRequest(BaseModel):
    code: str
    payment_method: Optional[str] = None # e.g. "HDFC", "SBI"

class CreateCouponRequest(BaseModel):
    code: str
    type: str # flat, percent, free_shipping
    value: float
    max_discount_cap: Optional[float] = None
    min_cart_value: float = 0.0
    category_restriction: Optional[str] = None
    payment_method_restriction: Optional[str] = None
    starts_at: datetime.datetime
    expires_at: datetime.datetime
    usage_limit_total: int
    usage_limit_per_user: int = 1

def validate_coupon_rules(db: Session, coupon: models.Coupon, cart: models.Cart, user_id: Optional[int], payment_method: Optional[str]):
    now = datetime.datetime.utcnow()

    if not coupon.active:
        raise HTTPException(status_code=400, detail="Coupon code is invalid or inactive.")

    # Time window validation
    if now < coupon.starts_at or now > coupon.expires_at:
        raise HTTPException(status_code=400, detail="Coupon code is expired or not active yet.")

    # Total usage limit
    if coupon.times_used >= coupon.usage_limit_total:
        raise HTTPException(status_code=400, detail="Coupon usage limit has been reached.")

    # Per-user limit
    if user_id:
        redemptions = db.query(models.CouponRedemption).filter(
            models.CouponRedemption.coupon_id == coupon.id,
            models.CouponRedemption.user_id == user_id
        ).count()
        if redemptions >= coupon.usage_limit_per_user:
            raise HTTPException(status_code=400, detail="You have exceeded the usage limit for this coupon.")

    # Calculate cart total and filter out flash items
    cart_value_valid_for_discount = 0.0
    category_matched = False
    has_flash_items = False

    for item in cart.items:
        current_price, offer, is_flash = get_product_current_price_and_offer(db, item.product_id)
        
        # Stacking constraint: Coupon cannot apply to flash items
        if is_flash:
            has_flash_items = True
            continue

        item_subtotal = current_price * item.qty
        
        # Check category restriction
        if coupon.category_restriction:
            cat_slug = coupon.category_restriction.lower()
            if item.product.category and (cat_slug in item.product.category.slug.lower() or cat_slug in item.product.category.name.lower()):
                cart_value_valid_for_discount += item_subtotal
                category_matched = True
        else:
            cart_value_valid_for_discount += item_subtotal

    # Stacking rules check
    if has_flash_items and cart_value_valid_for_discount == 0.0:
        raise HTTPException(status_code=400, detail="Coupons cannot be applied to active flash sale items.")

    if coupon.category_restriction and not category_matched:
        raise HTTPException(status_code=400, detail=f"Coupon only valid for products in category: {coupon.category_restriction}")

    # Minimum cart value threshold
    if cart_value_valid_for_discount < coupon.min_cart_value:
        raise HTTPException(status_code=400, detail=f"Minimum cart value of ₹{coupon.min_cart_value} required for this coupon.")

    # Payment method restriction (instant bank discounts)
    if coupon.payment_method_restriction:
        if not payment_method or coupon.payment_method_restriction.lower() not in payment_method.lower():
            raise HTTPException(status_code=400, detail=f"Coupon is only valid when paying with {coupon.payment_method_restriction}.")

    # Calculate discount value
    discount_amount = 0.0
    if coupon.type == "flat":
        discount_amount = min(coupon.value, cart_value_valid_for_discount)
    elif coupon.type == "percent":
        calc = cart_value_valid_for_discount * (coupon.value / 100.0)
        if coupon.max_discount_cap:
            discount_amount = min(calc, coupon.max_discount_cap)
        else:
            discount_amount = calc
    elif coupon.type == "free_shipping":
        discount_amount = 0.0 # Handled in shipping calculations

    return discount_amount

@router.post("/apply")
def apply_coupon(
    req: ApplyCouponRequest,
    db: Session = Depends(get_db),
    session_token: str = Depends(get_or_create_session_id)
):
    db_session = db.query(models.Session).filter(models.Session.session_token == session_token).first()
    user_id = db_session.user_id if db_session else None
    cart = get_or_create_cart(db, session_token, user_id)

    if not cart.items:
        raise HTTPException(status_code=400, detail="Cart is empty.")

    coupon = db.query(models.Coupon).filter(models.Coupon.code == req.code).first()
    if not coupon:
        raise HTTPException(status_code=404, detail="Invalid coupon code.")

    discount = validate_coupon_rules(db, coupon, cart, user_id, req.payment_method)

    return {
        "status": "applied",
        "code": coupon.code,
        "type": coupon.type,
        "discount_amount": discount,
        "free_shipping": coupon.type == "free_shipping"
    }

@router.post("/admin/create")
def create_coupon(
    req: CreateCouponRequest,
    db: Session = Depends(get_db)
):
    existing = db.query(models.Coupon).filter(models.Coupon.code == req.code).first()
    if existing:
        raise HTTPException(status_code=400, detail="Coupon code already exists.")

    new_coupon = models.Coupon(
        code=req.code.upper(),
        type=req.type,
        value=req.value,
        max_discount_cap=req.max_discount_cap,
        min_cart_value=req.min_cart_value,
        category_restriction=req.category_restriction,
        payment_method_restriction=req.payment_method_restriction,
        starts_at=req.starts_at,
        expires_at=req.expires_at,
        usage_limit_total=req.usage_limit_total,
        usage_limit_per_user=req.usage_limit_per_user
    )
    db.add(new_coupon)
    db.commit()
    db.refresh(new_coupon)
    return {"status": "created", "coupon_id": new_coupon.id}
