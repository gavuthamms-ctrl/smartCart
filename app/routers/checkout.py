from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional
from ..database import get_db
from .. import models
from ..routers.auth import get_current_user
from ..services import checkout, pricing, payment_gateway

router = APIRouter(tags=["checkout"])

class ApplyCouponRequest(BaseModel):
    code: str

class PlaceOrderRequest(BaseModel):
    address_id: int
    payment_method: str # cod, upi, card, netbanking
    coupon_code: Optional[str] = None

class AddressCreateRequest(BaseModel):
    name: str
    phone: str
    pincode: str
    line1: str
    city: str
    state: str
    is_default: Optional[bool] = False

class WebhookRequest(BaseModel):
    transaction_id: str
    order_id: int
    success: bool

@router.get("/api/checkout/summary")
def get_checkout_summary(
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401, detail="Please log in to proceed to checkout.")

    cart_items = db.query(models.CartItem).filter(models.CartItem.user_id == user.id).all()
    if not cart_items:
        return {
            "items": [],
            "warnings": [],
            "totals": {"subtotal": 0, "discount_total": 0, "delivery_fee": 0, "total": 0},
            "addresses": []
        }

    # Validate stock
    validation = checkout.validate_cart_for_checkout(db, cart_items)

    # Saved addresses
    addresses = db.query(models.Address).filter(models.Address.user_id == user.id).all()
    
    serialized_addresses = [{
        "id": addr.id,
        "name": addr.name,
        "phone": addr.phone,
        "pincode": addr.pincode,
        "line1": addr.line1,
        "city": addr.city,
        "state": addr.state,
        "is_default": addr.is_default
    } for addr in addresses]

    # Map items
    items_list = [{
        "product_id": it.product_id,
        "variant_id": it.variant_id,
        "qty": it.qty,
        "title": it.product.title,
        "color": it.variant.color,
        "selling_price": it.product.selling_price
    } for it in cart_items]

    return {
        "items": items_list,
        "warnings": validation["warnings"],
        "totals": validation["totals"],
        "addresses": serialized_addresses
    }

@router.post("/api/checkout/apply-coupon")
def apply_checkout_coupon(
    req: ApplyCouponRequest,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")

    cart_items = db.query(models.CartItem).filter(models.CartItem.user_id == user.id).all()
    if not cart_items:
        raise HTTPException(status_code=400, detail="Shopping cart is empty.")

    totals = pricing.calculate_cart_totals(cart_items)
    res = checkout.apply_coupon(db, totals, req.code)
    
    if "error" in res:
        raise HTTPException(status_code=400, detail=res["error"])

    return res

@router.post("/api/checkout/place-order")
def place_checkout_order(
    req: PlaceOrderRequest,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401, detail="Please log in to place orders.")

    try:
        res = checkout.place_order(
            db=db,
            user_id=user.id,
            address_id=req.address_id,
            payment_method=req.payment_method,
            coupon_code=req.coupon_code
        )
        return res
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/api/addresses")
def create_address(
    req: AddressCreateRequest,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")

    # If is_default is true, unset other addresses default flag
    if req.is_default:
        db.query(models.Address).filter(models.Address.user_id == user.id).update({models.Address.is_default: False})

    new_addr = models.Address(
        user_id=user.id,
        name=req.name,
        phone=req.phone,
        pincode=req.pincode,
        line1=req.line1,
        city=req.city,
        state=req.state,
        is_default=req.is_default
    )
    db.add(new_addr)
    db.commit()
    db.refresh(new_addr)

    return {
        "id": new_addr.id,
        "name": new_addr.name,
        "phone": new_addr.phone,
        "pincode": new_addr.pincode,
        "line1": new_addr.line1,
        "city": new_addr.city,
        "state": new_addr.state,
        "is_default": new_addr.is_default
    }

@router.post("/api/payments/webhook")
def payment_gateway_webhook(req: WebhookRequest, db: Session = Depends(get_db)):
    payload = {
        "transaction_id": req.transaction_id,
        "order_id": req.order_id,
        "success": req.success
    }
    success = payment_gateway.verify_webhook(db, payload)
    if not success:
        raise HTTPException(status_code=400, detail="Transaction lookup failed.")
    return {"message": "Webhook processed successfully."}

@router.get("/api/payments/stub-redirect")
def payment_gateway_stub_redirect(txn_id: str, order_id: int):
    # Simulated mock gateway success/failure interface
    return {
        "transaction_id": txn_id,
        "order_id": order_id,
        "gateway_simulation_info": "Send a POST to /api/payments/webhook with transaction_id and success=True/False to confirm/cancel this order."
    }
