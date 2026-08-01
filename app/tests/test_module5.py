import datetime
import json
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app import models
from app.routers.returns import RequestReturnInput, request_return
from app.routers.fraud import run_fraud_checks
from app.routers.reviews import CreateReviewInput, submit_product_review

def test_module5_features():
    print("--- RUNNING MODULE 5 BACKEND VERIFICATION TESTS ---")
    db = SessionLocal()
    try:
        # Mock active user
        user = db.query(models.User).filter(models.User.id == 1).first()
        assert user is not None

        # 1. Category-specific returns window check
        cat = db.query(models.Category).filter(models.Category.id == 1).first()
        cat.return_window_days = 5
        db.commit()

        # Seed delivered order
        old_date = datetime.datetime.utcnow() - datetime.timedelta(days=10)
        order = models.Order(
            user_id=user.id,
            address_id=None,
            status="delivered",
            payment_method="card",
            payment_status="paid",
            subtotal=1000.0,
            discount_total=0.0,
            delivery_fee=0.0,
            total=1000.0,
            placed_at=old_date
        )
        db.add(order)
        db.commit()

        # Overwrite updated_at since it defaults to current time on commit
        order.updated_at = old_date
        db.commit()

        item = models.OrderItem(
            order_id=order.id,
            product_id=1,
            variant_id=1,
            qty=1,
            price_at_purchase=1000.0
        )
        db.add(item)
        db.commit()

        # Refresh item to link products relations
        db.refresh(item)

        # Test request return expired: should raise exception
        try:
            req = RequestReturnInput(
                order_id=order.id,
                order_item_id=item.id,
                reason_code="defective",
                return_type="refund",
                photo_urls=[]
            )
            request_return(req, user, db)
            raise Exception("Return window should have been blocked!")
        except Exception as e:
            print("[TEST 1] Return window check correctly blocked expired return:", str(e))
            assert "expired" in str(e).lower()

        # 2. Fraud Heuristics Verification
        # Let's seed a high value order to trigger address mismatch flag
        mismatch_order = models.Order(
            user_id=user.id,
            address_id=None,
            status="pending",
            payment_method="card",
            payment_status="pending",
            subtotal=6000.0,
            discount_total=0.0,
            delivery_fee=0.0,
            total=6000.0
        )
        db.add(mismatch_order)
        db.commit()

        run_fraud_checks(db, mismatch_order, client_ip="127.0.0.1")
        fraud_flags = db.query(models.FraudFlag).filter(models.FraudFlag.order_id == mismatch_order.id).all()
        print("[TEST 2] Mismatch order flagged with rules:", [f.rule_triggered for f in fraud_flags])
        assert len(fraud_flags) > 0
        assert any(f.rule_triggered == "address_mismatch" for f in fraud_flags)

        # 3. Verified Purchase Review Badging
        # Create review for product 1 (user has delivered order item for product 1)
        # Let's reset order placement date to satisfy window or mock status
        order.status = "delivered"
        db.commit()
        
        rev_req = CreateReviewInput(
            product_id=1,
            rating=5,
            text="Excellent earbud!",
            photo_url=None
        )
        review = submit_product_review(rev_req, user, db)
        print("[TEST 3] Product review verified purchase check:", review.verified_purchase)
        assert review.verified_purchase == True

        # Clean up seeded test records
        db.delete(review)
        db.delete(item)
        for f in fraud_flags:
            db.delete(f)
        db.delete(order)
        db.delete(mismatch_order)
        db.commit()
        print("[TESTS COMPLETED] All Module 5 verification tests passed successfully!")

    finally:
        db.rollback()
        db.close()

if __name__ == "__main__":
    test_module5_features()
