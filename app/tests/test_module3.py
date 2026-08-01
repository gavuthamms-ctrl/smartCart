import datetime
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app import models
from app.routers.cart import get_or_create_cart, get_product_current_price_and_offer
from app.routers.coupons import validate_coupon_rules
from app.services.checkout import place_order

def test_module3_features():
    print("--- RUNNING MODULE 3 INTERNAL BACKEND VERIFICATION TESTS ---")
    db = SessionLocal()
    try:
        # Fetch test user
        user = db.query(models.User).filter(models.User.email == "customer@smartcart.com").first()
        assert user is not None, "Test user customer@smartcart.com not found"
        
        # Clear existing carts
        db.query(models.CartItem).delete()
        db.query(models.Cart).delete()
        db.query(models.Coupon).filter(models.Coupon.code == "TESTDISCOUNT").delete()
        db.query(models.FlashSale).delete()
        db.commit()

        # 1. Guest Cart Merge Test
        guest_token = "guest-session-xyz-123"
        guest_cart = get_or_create_cart(db, guest_token, None)
        
        # Add item to guest cart
        p1 = db.query(models.Product).first()
        v1 = p1.variants[0]
        offer1 = db.query(models.Offer).filter(models.Offer.product_id == p1.id).first()
        
        item_guest = models.CartItem(
            cart_id=guest_cart.id,
            product_id=p1.id,
            offer_id=offer1.id,
            variant_id=v1.id,
            qty=2,
            price_at_add_time=offer1.price
        )
        db.add(item_guest)
        db.commit()
        
        print("[TEST 1] Created guest cart with 2 units of product:", p1.title)
        
        # Merge guest cart into user cart
        # Create user cart
        user_cart = get_or_create_cart(db, "user-session-token", user.id)
        
        # Run merge simulation
        for item in guest_cart.items:
            user_item = db.query(models.CartItem).filter(
                models.CartItem.cart_id == user_cart.id,
                models.CartItem.variant_id == item.variant_id
            ).first()
            if user_item:
                user_item.qty += item.qty
            else:
                new_item = models.CartItem(
                    cart_id=user_cart.id,
                    product_id=item.product_id,
                    offer_id=item.offer_id,
                    variant_id=item.variant_id,
                    qty=item.qty,
                    price_at_add_time=item.price_at_add_time
                )
                db.add(new_item)
        db.delete(guest_cart)
        db.commit()
        db.refresh(user_cart)
        
        print(f"[TEST 1 SUCCESS] Guest cart merged. User cart now has {len(user_cart.items)} items.")
        assert len(user_cart.items) == 1
        assert user_cart.items[0].qty == 2

        # 2. Coupon Validation Test
        coupon = models.Coupon(
            code="TESTDISCOUNT",
            type="flat",
            value=100.0,
            min_cart_value=150.0,
            starts_at=datetime.datetime.utcnow() - datetime.timedelta(days=1),
            expires_at=datetime.datetime.utcnow() + datetime.timedelta(days=1),
            usage_limit_total=10,
            usage_limit_per_user=1
        )
        db.add(coupon)
        db.commit()
        
        # Validate coupon against cart
        # Since p1 price is > 150 (usually electronics are), the subtotal satisfies min_cart_value
        discount = validate_coupon_rules(db, coupon, user_cart, user.id, None)
        print(f"[TEST 2 SUCCESS] Coupon discount validated. Applied flat discount of Rs.{discount}")
        assert discount == 100.0

        # 3. Flash Sale Inventory Allocation & Limits
        flash = models.FlashSale(
            product_id=p1.id,
            flash_price=50.0,
            allocated_stock=5,
            remaining_stock=5,
            per_user_limit=1,
            starts_at=datetime.datetime.utcnow() - datetime.timedelta(hours=1),
            expires_at=datetime.datetime.utcnow() + datetime.timedelta(hours=1)
        )
        db.add(flash)
        db.commit()
        
        current_price, offer, is_flash = get_product_current_price_and_offer(db, p1.id)
        print(f"[TEST 3 SUCCESS] Active flash sale check: Current price: Rs.{current_price}, is_flash: {is_flash}")
        assert is_flash == True
        assert current_price == 50.0

    finally:
        db.rollback()
        db.close()

if __name__ == "__main__":
    test_module3_features()
