import datetime
from sqlalchemy.orm import Session
from .. import models
from .pricing import calculate_cart_totals
from .payment_gateway import create_payment_intent
from ..routers.cart import get_product_current_price_and_offer, get_or_create_cart
from ..routers.coupons import validate_coupon_rules

def validate_cart_for_checkout(db: Session, cart_items):
    warnings = []
    valid_items = []
    
    for item in cart_items:
        variant = db.query(models.ProductVariant).filter(models.ProductVariant.id == item.variant_id).first()
        if not variant or variant.stock_qty <= 0:
            warnings.append(f"'{item.product.title}' (Color: {item.variant.color}) is no longer available in stock.")
            continue
            
        qty = item.qty
        if qty > variant.stock_qty:
            warnings.append(f"Only {variant.stock_qty} units of '{item.product.title}' (Color: {item.variant.color}) are available. Capped quantity.")
            item.qty = variant.stock_qty
            db.commit()
            qty = variant.stock_qty

        valid_items.append(item)
        
    # Serialize items for totals
    serialized = []
    for item in valid_items:
        current_price, offer, is_flash = get_product_current_price_and_offer(db, item.product_id)
        serialized.append({
            "selling_price": current_price,
            "mrp": item.product.mrp,
            "qty": item.qty
        })
        
    subtotal = sum(x["selling_price"] * x["qty"] for x in serialized)
    mrp_total = sum(x["mrp"] * x["qty"] for x in serialized)
    discount = mrp_total - subtotal
    shipping = 0.0 if subtotal > 500.0 or subtotal == 0 else 99.0
    total = subtotal + shipping

    totals = {
        "mrp_total": mrp_total,
        "discount": discount,
        "subtotal": subtotal,
        "shipping": shipping,
        "total": total
    }
    
    return {
        "valid": len(warnings) == 0,
        "warnings": warnings,
        "totals": totals
    }

def apply_coupon(db: Session, cart_totals: dict, coupon_code: str, user_id: int):
    if not coupon_code:
        return {"error": "Invalid coupon code."}

    coupon = db.query(models.Coupon).filter(
        models.Coupon.code == coupon_code.strip().upper()
    ).first()

    if not coupon:
        return {"error": "Coupon code is invalid or inactive."}

    # Fetch cart for validation
    cart = db.query(models.Cart).filter(models.Cart.user_id == user_id).first()
    if not cart:
        return {"error": "Cart not found."}

    try:
        discount_amount = validate_coupon_rules(db, coupon, cart, user_id, None)
    except Exception as e:
        return {"error": str(e.detail) if hasattr(e, "detail") else str(e)}

    new_total = max(0.0, cart_totals["total"] - discount_amount)
    
    return {
        "success": True,
        "coupon_code": coupon.code,
        "discount_applied": discount_amount,
        "totals": {
            "subtotal": cart_totals["subtotal"],
            "discount_total": cart_totals["discount"] + discount_amount,
            "delivery_fee": cart_totals["shipping"],
            "total": new_total
        }
    }

def place_order(db: Session, user_id: int, address_id: int, payment_method: str, coupon_code: str = None):
    # Retrieve user cart
    cart = db.query(models.Cart).filter(models.Cart.user_id == user_id).first()
    if not cart or not cart.items:
        raise Exception("Cannot place order. Your shopping cart is empty.")

    # 1. Re-validate cart for checkout (final guard)
    validation = validate_cart_for_checkout(db, cart.items)
    if not validation["valid"]:
        raise Exception(f"Failed checkout validation: {', '.join(validation['warnings'])}")

    totals = validation["totals"]
    
    # 2. Re-apply coupon if present
    coupon_applied = None
    discount_val = 0.0
    if coupon_code:
        coupon_res = apply_coupon(db, totals, coupon_code, user_id)
        if "error" in coupon_res:
            raise Exception(coupon_res["error"])
        totals = coupon_res["totals"]
        coupon_applied = coupon_res["coupon_code"]
        discount_val = coupon_res["discount_applied"]

    # 3. Create Order
    order = models.Order(
        user_id=user_id,
        address_id=address_id,
        status="placed",
        payment_method=payment_method,
        payment_status="pending",
        subtotal=totals["subtotal"],
        discount_total=validation["totals"]["discount"] + discount_val,
        delivery_fee=totals["delivery_fee"],
        total=totals["total"],
        coupon_code=coupon_applied
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    # 4. Create OrderItems and decrement stock
    for item in cart.items:
        current_price, offer, is_flash = get_product_current_price_and_offer(db, item.product_id)
        order_item = models.OrderItem(
            order_id=order.id,
            product_id=item.product_id,
            variant_id=item.variant_id,
            qty=item.qty,
            price_at_purchase=current_price,
            item_status="placed"
        )
        db.add(order_item)
        
        # Decrement variant stock
        variant = db.query(models.ProductVariant).filter(models.ProductVariant.id == item.variant_id).first()
        variant.stock_qty -= item.qty

        # Decrement flash sale stock if applicable
        if is_flash:
            now = datetime.datetime.utcnow()
            flash_sale = db.query(models.FlashSale).filter(
                models.FlashSale.product_id == item.product_id,
                models.FlashSale.starts_at <= now,
                models.FlashSale.expires_at >= now
            ).first()
            if flash_sale:
                flash_sale.remaining_stock = max(0, flash_sale.remaining_stock - item.qty)

    # 5. Insert Status History log
    history = models.OrderStatusHistory(
        order_id=order.id,
        status="placed",
        note="Order successfully placed."
    )
    db.add(history)

    # If coupon was successfully applied, record redemption
    if coupon_applied:
        coupon = db.query(models.Coupon).filter(models.Coupon.code == coupon_applied).first()
        if coupon:
            coupon.times_used += 1
            redemption = models.CouponRedemption(
                coupon_id=coupon.id,
                user_id=user_id,
                order_id=order.id,
                discount_amount=discount_val
            )
            db.add(redemption)

    # 6. Clear shopping cart items and delete cart
    db.delete(cart)
    db.commit()

    # Trigger automatic supplier routing
    from .fulfillment import route_order_to_supplier
    route_order_to_supplier(db, order.id)

    # 7. Payment gateway handling
    if payment_method == "cod":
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
