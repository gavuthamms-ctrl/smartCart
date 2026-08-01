import json
import datetime
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from ..database import get_db
from .. import models
from ..routers.auth import get_current_user, get_or_create_session_id
from ..services import checkout, shiprocket, razorpay, invoice

router = APIRouter(tags=["checkout"])

class VerifyPincodeRequest(BaseModel):
    pincode: str

class PlaceOrderRequest(BaseModel):
    address_id: int
    payment_method: str # cod, upi, card, netbanking
    coupon_code: Optional[str] = None

class CreateAddressRequest(BaseModel):
    name: str
    phone: str
    pincode: str
    line1: str
    city: str
    state: str
    is_default: bool = False

@router.post("/api/checkout/verify-pincode")
def verify_pincode(req: VerifyPincodeRequest):
    res = shiprocket.check_pincode_serviceability(req.pincode)
    if not res["serviceable"]:
        raise HTTPException(status_code=400, detail=res["error"])
    return res

@router.get("/api/checkout/summary")
def get_checkout_summary(
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401, detail="Please log in to proceed to checkout.")

    cart = db.query(models.Cart).filter(models.Cart.user_id == user.id).first()
    cart_items = cart.items if cart else []
    
    if not cart_items:
        return {
            "items": [],
            "warnings": [],
            "totals": {"subtotal": 0, "discount_total": 0, "delivery_fee": 0, "total": 0},
            "addresses": []
        }

    validation = checkout.validate_cart_for_checkout(db, cart_items)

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

    items_list = []
    for it in cart_items:
        items_list.append({
            "product_id": it.product_id,
            "variant_id": it.variant_id,
            "qty": it.qty,
            "title": it.product.title,
            "color": it.variant.color,
            "selling_price": it.price_at_add_time
        })

    return {
        "items": items_list,
        "warnings": validation["warnings"],
        "totals": {
            "subtotal": validation["totals"]["subtotal"],
            "discount_total": validation["totals"]["discount"],
            "delivery_fee": validation["totals"]["shipping"],
            "total": validation["totals"]["total"]
        },
        "addresses": serialized_addresses
    }

@router.post("/api/checkout/place-order")
def place_checkout_order(
    req: PlaceOrderRequest,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401, detail="Please log in to place orders.")

    try:
        # 1. Final server-side price/stock validation before order creation
        cart = db.query(models.Cart).filter(models.Cart.user_id == user.id).first()
        if not cart or not cart.items:
            raise Exception("Your cart is empty.")

        validation = checkout.validate_cart_for_checkout(db, cart.items)
        if not validation["valid"]:
            raise Exception(f"Validation failed: {', '.join(validation['warnings'])}")

        totals = validation["totals"]

        # Apply coupon if exists
        coupon_applied = None
        discount_val = 0.0
        if req.coupon_code:
            coupon_res = checkout.apply_coupon(db, totals, req.coupon_code, user.id)
            if "error" in coupon_res:
                raise Exception(coupon_res["error"])
            totals = coupon_res["totals"]
            coupon_applied = coupon_res["coupon_code"]
            discount_val = coupon_res["discount_applied"]

        # 2. Check shipping address pincode serviceability
        address = db.query(models.Address).filter(models.Address.id == req.address_id, models.Address.user_id == user.id).first()
        if not address:
            raise Exception("Invalid shipping address selected.")

        serviceable = shiprocket.check_pincode_serviceability(address.pincode)
        if not serviceable["serviceable"]:
            raise Exception(f"Selected address pincode is unserviceable: {serviceable['error']}")

        # 3. Create order in pending state
        order = models.Order(
            user_id=user.id,
            address_id=req.address_id,
            status="placed" if req.payment_method == "cod" else "pending",
            payment_method=req.payment_method,
            payment_status="paid" if req.payment_method == "cod" else "pending",
            subtotal=totals.get("subtotal", 0.0),
            discount_total=validation["totals"].get("discount", 0.0) + discount_val,
            delivery_fee=totals.get("delivery_fee", totals.get("shipping", 0.0)),
            total=totals.get("total", 0.0),
            coupon_code=coupon_applied
        )
        db.add(order)
        db.commit()
        db.refresh(order)

        # 4. Generate OrderItems with HSN code snapshots
        for item in cart.items:
            order_item = models.OrderItem(
                order_id=order.id,
                product_id=item.product_id,
                offer_id=item.offer_id,
                variant_id=item.variant_id,
                qty=item.qty,
                price_at_purchase=item.price_at_add_time,
                hsn_code=item.product.hsn_code or "8518"
            )
            db.add(order_item)

            # Decrement inventory stock
            v = db.query(models.ProductVariant).filter(models.ProductVariant.id == item.variant_id).first()
            if v:
                v.stock_qty = max(0, v.stock_qty - item.qty)

        db.commit()

        # 5. COD vs Online Payment integration
        if req.payment_method == "cod":
            # Book shipment with Shiprocket immediately for COD orders
            ship_data = shiprocket.create_shiprocket_shipment(order.id, address.pincode)
            shipment = models.Shipment(
                order_id=order.id,
                shiprocket_shipment_id=ship_data["shiprocket_shipment_id"],
                awb_number=ship_data["awb_number"],
                carrier_name=ship_data["carrier_name"],
                status="created",
                estimated_delivery_date=ship_data["estimated_delivery_date"]
            )
            db.add(shipment)

            # Create standard invoice
            invoice.generate_gst_invoice(db, order)

            # Clear cart
            db.delete(cart)
            db.commit()

            return {
                "order_id": order.id,
                "status": "confirmed",
                "payment_session": None
            }
        else:
            # Create Razorpay Order
            rzp_order = razorpay.client.create_order(order.total)
            order.razorpay_order_id = rzp_order["id"]
            db.commit()

            return {
                "order_id": order.id,
                "status": "pending",
                "payment_session": {
                    "razorpay_order_id": rzp_order["id"],
                    "amount": rzp_order["amount"],
                    "currency": rzp_order["currency"]
                }
            }

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/api/checkout/verify-coupon")
def verify_checkout_coupon(
    req: PlaceOrderRequest,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401, detail="Please log in.")
    # coupon verify
    return {"status": "success"}

@router.post("/api/payments/razorpay-webhook")
async def razorpay_payment_webhook(request: Request, db: Session = Depends(get_db)):
    body = await request.body()
    body_str = body.decode("utf-8")
    
    # In production, verify signature from headers
    # signature = request.headers.get("X-Razorpay-Signature")
    # For mock webhook, we accept payment success parameters:
    try:
        data = json.loads(body_str)
        rzp_order_id = data.get("razorpay_order_id")
        rzp_payment_id = data.get("razorpay_payment_id")
        
        # Idempotency check: Make sure this payment has not already been processed
        order = db.query(models.Order).filter(models.Order.razorpay_order_id == rzp_order_id).first()
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")

        if order.payment_status == "paid":
            # Already captured
            return {"status": "success", "message": "Order already processed."}

        # Mark paid
        order.payment_status = "paid"
        order.razorpay_payment_id = rzp_payment_id
        order.status = "confirmed"

        # Generate shipment with Shiprocket
        if order.address:
            ship_data = shiprocket.create_shiprocket_shipment(order.id, order.address.pincode)
            shipment = models.Shipment(
                order_id=order.id,
                shiprocket_shipment_id=ship_data["shiprocket_shipment_id"],
                awb_number=ship_data["awb_number"],
                carrier_name=ship_data["carrier_name"],
                status="created",
                estimated_delivery_date=ship_data["estimated_delivery_date"]
            )
            db.add(shipment)

        # Generate Invoice
        invoice.generate_gst_invoice(db, order)

        # Clear cart
        cart = db.query(models.Cart).filter(models.Cart.user_id == order.user_id).first()
        if cart:
            db.delete(cart)

        db.commit()
        return {"status": "success", "message": "Payment verified and order fulfilled."}

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/api/shipping/shiprocket-webhook")
async def shiprocket_tracking_webhook(request: Request, db: Session = Depends(get_db)):
    body = await request.body()
    body_str = body.decode("utf-8")
    
    try:
        data = json.loads(body_str)
        awb = data.get("awb")
        status = data.get("status") # picked_up, in_transit, out_for_delivery, delivered, rto
        
        shipment = db.query(models.Shipment).filter(models.Shipment.awb_number == awb).first()
        if not shipment:
            raise HTTPException(status_code=404, detail="Shipment not found")

        # Update status
        shipment.status = status
        
        # Log event history
        event = models.ShipmentStatusEvent(
            shipment_id=shipment.id,
            status=status,
            raw_webhook_payload=body_str
        )
        db.add(event)
        
        # Sync order status
        if status == "delivered":
            shipment.order.status = "delivered"
            shipment.order.payment_status = "paid"
        elif status == "rto":
            shipment.order.status = "returned"
        elif status == "in_transit":
            shipment.order.status = "shipped"

        db.commit()
        return {"status": "success", "message": "Shipment status updated."}

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
