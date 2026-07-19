import datetime
from sqlalchemy.orm import Session
from .. import models
from .pricing import calculate_cart_totals
from .payment_gateway import create_payment_intent

def validate_cart_for_checkout(db: Session, cart_items):
    warnings = []
    valid_items = []
    
    for item in cart_items:
        # Re-fetch variant directly from database
        variant = db.query(models.ProductVariant).filter(models.ProductVariant.id == item.variant_id).first()
        if not variant or variant.stock_qty <= 0:
            warnings.append(f"'{item.product.title}' (Color: {item.variant.color}) is no longer available in stock.")
            continue
            
        qty = item.qty
        if qty > variant.stock_qty:
            warnings.append(f"Only {variant.stock_qty} units of '{item.product.title}' (Color: {item.variant.color}) are available. Capped quantity.")
            item.qty = variant.stock_qty
            db.commit() # Update qty in cart database
            qty = variant.stock_qty

        valid_items.append(item)
        
    totals = calculate_cart_totals(valid_items)
    return {
        "valid": len(warnings) == 0,
        "warnings": warnings,
        "totals": totals
    }

def apply_coupon(db: Session, cart_totals: dict, coupon_code: str):
    if not coupon_code:
        return {"error": "Invalid coupon code."}

    coupon = db.query(models.Coupon).filter(
        models.Coupon.code == coupon_code.strip().upper(),
        models.Coupon.active == True
    ).first()

    if not coupon:
        return {"error": "Coupon code is invalid or inactive."}

    if coupon.expires_at and coupon.expires_at < datetime.datetime.utcnow():
        return {"error": "Coupon code has expired."}

    subtotal = cart_totals["subtotal"] - cart_totals["discount_total"] # This is actual selling price sum
    if subtotal < coupon.min_cart_value:
        return {"error": f"Minimum cart value of ₹{coupon.min_cart_value} is required to apply this coupon."}

    # Compute discount
    discount_val = 0
    if coupon.discount_type == "percent":
        discount_val = int((subtotal * coupon.discount_value) / 100)
    elif coupon.discount_type == "flat":
        discount_val = coupon.discount_value

    # Update totals
    new_discount_total = cart_totals["discount_total"] + discount_val
    new_total = max(0, cart_totals["total"] - discount_val)

    return {
        "success": True,
        "coupon_code": coupon.code,
        "discount_applied": discount_val,
        "totals": {
            "subtotal": cart_totals["subtotal"],
            "discount_total": new_discount_total,
            "delivery_fee": cart_totals["delivery_fee"],
            "total": new_total
        }
    }

def place_order(db: Session, user_id: int, address_id: int, payment_method: str, coupon_code: str = None):
    # Retrieve user cart items
    cart_items = db.query(models.CartItem).filter(models.CartItem.user_id == user_id).all()
    if not cart_items:
        raise Exception("Cannot place order. Your shopping cart is empty.")

    # 1. Re-validate cart for checkout (final guard)
    validation = validate_cart_for_checkout(db, cart_items)
    if not validation["valid"]:
        raise Exception(f"Failed checkout validation: {', '.join(validation['warnings'])}")

    totals = validation["totals"]
    
    # 2. Re-apply coupon if present
    coupon_applied = None
    if coupon_code:
        coupon_res = apply_coupon(db, totals, coupon_code)
        if "error" in coupon_res:
            raise Exception(coupon_res["error"])
        totals = coupon_res["totals"]
        coupon_applied = coupon_res["coupon_code"]

    # 3. Create Order
    order = models.Order(
        user_id=user_id,
        address_id=address_id,
        status="placed",
        payment_method=payment_method,
        payment_status="pending",
        subtotal=totals["subtotal"],
        discount_total=totals["discount_total"],
        delivery_fee=totals["delivery_fee"],
        total=totals["total"],
        coupon_code=coupon_applied
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    # 4. Create OrderItems and decrement stock
    for item in cart_items:
        order_item = models.OrderItem(
            order_id=order.id,
            product_id=item.product_id,
            variant_id=item.variant_id,
            qty=item.qty,
            price_at_purchase=item.product.selling_price,
            item_status="placed"
        )
        db.add(order_item)
        
        # Decrement stock
        variant = db.query(models.ProductVariant).filter(models.ProductVariant.id == item.variant_id).first()
        variant.stock_qty -= item.qty
        
    # 5. Insert Status History log
    history = models.OrderStatusHistory(
        order_id=order.id,
        status="placed",
        note="Order successfully placed."
    )
    db.add(history)

    # 6. Clear shopping cart
    for item in cart_items:
        db.delete(item)

    db.commit()

    # Trigger automatic supplier routing
    from .fulfillment import route_order_to_supplier
    route_order_to_supplier(db, order.id)


    # 7. Payment gateway handling
    if payment_method == "cod":
        # Create PaymentTransaction immediately as success for COD
        trans = models.PaymentTransaction(
            order_id=order.id,
            gateway_ref=None,
            amount=order.total,
            status="success"
        )
        db.add(trans)
        db.commit()
        return {"order_id": order.id, "status": "confirmed", "payment_session": None}
    else:
        # Create gateway intent session payload
        session_data = create_payment_intent(order.id, order.total)
        
        trans = models.PaymentTransaction(
            order_id=order.id,
            gateway_ref=session_data["transaction_id"],
            amount=order.total,
            status="initiated"
        )
        db.add(trans)
        db.commit()
        return {"order_id": order.id, "status": "placed", "payment_session": session_data}
