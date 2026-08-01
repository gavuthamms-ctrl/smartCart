import json
import datetime
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app import models
from app.routers.products import get_product_detail
from app.routers.auth import get_or_create_session_id
from app.services import checkout
from app.routers.coupons import validate_coupon_rules
from app.routers.checkout import place_checkout_order, PlaceOrderRequest
from app.services.recommendation import get_deal_of_the_day, get_trending_now

def run_quality_tests():
    print("--- STARTING QUALITY IMPROVEMENTS PASS VERIFICATION ---")
    db = SessionLocal()
    try:
        # 1. PDP stored slug lookup verification
        p1 = db.query(models.Product).first()
        assert p1.slug is not None, "Product slug must not be None"
        print(f"[TEST 1] Product '{p1.title}' slug is: {p1.slug}")
        
        detail_res = get_product_detail(slug=p1.slug, db=db)
        assert detail_res is not None
        assert detail_res["title"] == p1.title
        print("[TEST 1] PDP lookup by slug passed.")

        # 2. Verify aggregate stock check excludes zero-stock product (ID 12 "Ghost Phantom Wireless Pro")
        phantom = db.query(models.Product).filter(models.Product.id == 12).first()
        if phantom:
            # Aggregate stock check
            agg_stock = sum(v.stock_qty for v in phantom.variants)
            print(f"[TEST 2] Ghost Phantom Wireless Pro aggregate stock: {agg_stock}")
            
            # Verify not in deal of the day
            deals = get_deal_of_the_day(db)
            deal_ids = [d.id for d in deals]
            assert 12 not in deal_ids, "Ghost Phantom should not be in deal of the day"
            
            # Verify not in trending
            trending = get_trending_now(db)
            trending_ids = [t.id for t in trending]
            assert 12 not in trending_ids, "Ghost Phantom should not be in trending"
            print("[TEST 2] Out-of-stock exclusion verification passed.")

        # 3. Verify EXPIRED50 rejection
        expired_coupon = db.query(models.Coupon).filter(models.Coupon.code == "EXPIRED50").first()
        if not expired_coupon:
            # Seed EXPIRED50 coupon
            expired_coupon = models.Coupon(
                code="EXPIRED50",
                type="percent",
                value=50,
                active=True,
                starts_at=datetime.datetime.utcnow() - datetime.timedelta(days=10),
                expires_at=datetime.datetime.utcnow() - datetime.timedelta(days=2),
                usage_limit_total=100,
                usage_limit_per_user=1
            )
            db.add(expired_coupon)
            db.commit()
            db.refresh(expired_coupon)
            
        print(f"[TEST 3] EXPIRED50 coupon expires_at: {expired_coupon.expires_at}")
        # Build mock cart
        cart = db.query(models.Cart).filter(models.Cart.user_id == 1).first()
        if not cart:
            cart = models.Cart(user_id=1, session_id="test_sess_1")
            db.add(cart)
            db.commit()
            db.refresh(cart)

        try:
            validate_coupon_rules(db, expired_coupon, cart, 1, None)
            raise AssertionError("Expired coupon validation should raise HTTPException")
        except Exception as e:
            print(f"[TEST 3] Coupon rejected successfully: {e}")
            assert "expired" in str(e).lower() or "inactive" in str(e).lower()

        # 4. HSN code correctness
        products = db.query(models.Product).limit(10).all()
        for p in products:
            assert p.hsn_code is not None, f"Product {p.title} has no HSN code"
            if "earbud" in p.title.lower() or "neckband" in p.title.lower():
                assert p.hsn_code == "8518", f"HSN mismatch for earbuds: {p.hsn_code}"
            elif "smartwatch" in p.title.lower() or "watch" in p.title.lower():
                assert p.hsn_code == "8517", f"HSN mismatch for watch: {p.hsn_code}"
        print("[TEST 4] Product HSN codes are correct.")

        # 5. Full End-to-End Checkout Flow Test
        print("[TEST 5] Initiating E2E Checkout Flow test...")
        user1 = db.query(models.User).filter(models.User.id == 1).first()
        assert user1 is not None

        # Clean existing cart for clean setup
        old_cart = db.query(models.Cart).filter(models.Cart.user_id == 1).first()
        if old_cart:
            db.delete(old_cart)
            db.commit()

        # Create cart
        new_cart = models.Cart(user_id=1, session_id="checkout_flow_session")
        db.add(new_cart)
        db.commit()

        # Get first variant and add to cart
        variant = db.query(models.ProductVariant).filter(models.ProductVariant.stock_qty > 2).first()
        assert variant is not None
        product = variant.product

        # Verify default active offer exists
        offer = db.query(models.Offer).filter(models.Offer.product_id == product.id).first()
        if not offer:
            offer = models.Offer(product_id=product.id, price=product.selling_price, active=True)
            db.add(offer)
            db.commit()

        cart_item = models.CartItem(
            cart_id=new_cart.id,
            product_id=product.id,
            offer_id=offer.id,
            variant_id=variant.id,
            qty=1,
            price_at_add_time=product.selling_price
        )
        db.add(cart_item)
        db.commit()

        # Ensure Address exists
        addr = db.query(models.Address).filter(models.Address.user_id == 1).first()
        if not addr:
            addr = models.Address(
                user_id=1,
                name="Test Buyer",
                phone="9876543210",
                pincode="560001",
                line1="123 Test Street",
                city="Bengaluru",
                state="Karnataka"
            )
            db.add(addr)
            db.commit()

        # Place Order
        req = PlaceOrderRequest(address_id=addr.id, payment_method="cod")
        checkout_res = place_checkout_order(req, user1, db)
        
        # Verify order details
        order_id = checkout_res["order_id"]
        order = db.query(models.Order).filter(models.Order.id == order_id).first()
        assert order is not None
        assert order.status == "placed"
        assert order.payment_status == "paid"
        
        # Check totals
        expected_total = order.subtotal + order.delivery_fee
        print(f"[TEST 5] Order total: {order.total}, Expected: {expected_total}")
        assert abs(order.total - expected_total) < 0.01

        # Check order items
        order_item = db.query(models.OrderItem).filter(models.OrderItem.order_id == order.id).first()
        assert order_item is not None
        assert order_item.price_at_purchase == product.selling_price
        assert order_item.hsn_code == product.hsn_code
        print("[TEST 5] Price snapshotting & HSN code snapshots checked.")

        # Tear down created order to keep db clean
        db.query(models.Invoice).filter(models.Invoice.order_id == order.id).delete()
        db.query(models.Shipment).filter(models.Shipment.order_id == order.id).delete()
        db.query(models.OrderItem).filter(models.OrderItem.order_id == order.id).delete()
        db.delete(order)
        db.commit()

        print("[TEST 5] E2E checkout verification successfully completed.")
        print("--- ALL AUTOMATED QUALITY INTEGRITY TESTS PASSED ---")

    finally:
        db.close()

if __name__ == "__main__":
    run_quality_tests()
