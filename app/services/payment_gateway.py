import uuid
from sqlalchemy.orm import Session
from .. import models

def create_payment_intent(order_id: int, amount: int):
    """
    Creates a mock payment session intent for local development.
    Replace this stub with Razorpay Orders API / Stripe Sessions integration.
    """
    txn_id = f"TXN-{uuid.uuid4().hex[:12].upper()}"
    return {
        "transaction_id": txn_id,
        "amount": amount,
        "redirect_url": f"/api/payments/stub-redirect?txn_id={txn_id}&order_id={order_id}"
    }

def verify_webhook(db: Session, payload: dict, signature: str = None) -> bool:
    """
    Stubs payment transaction webhook processing.
    Verify HMAC signatures in production.
    """
    # 1. Resolve Transaction ID and status from payload
    txn_id = payload.get("transaction_id")
    order_id = payload.get("order_id")
    success = payload.get("success", False)

    # Find the corresponding transaction
    txn = db.query(models.PaymentTransaction).filter(
        models.PaymentTransaction.gateway_ref == txn_id
    ).first()
    
    if not txn:
        # Fallback query by order_id
        txn = db.query(models.PaymentTransaction).filter(
            models.PaymentTransaction.order_id == order_id
        ).order_by(models.PaymentTransaction.created_at.desc()).first()

    if not txn:
        return False

    order = db.query(models.Order).filter(models.Order.id == txn.order_id).first()
    if not order:
        return False

    if success:
        # Mark payment successful
        txn.status = "success"
        order.payment_status = "paid"
        order.status = "confirmed"
        
        # Add order confirmation timeline log
        history = models.OrderStatusHistory(
            order_id=order.id,
            status="confirmed",
            note="Payment verified. Order confirmed."
        )
        db.add(history)
    else:
        # Mark transaction failed
        txn.status = "failed"
        order.payment_status = "failed"
        order.status = "cancelled"
        
        # ROLLBACK stock decrements
        for item in order.items:
            variant = db.query(models.ProductVariant).filter(models.ProductVariant.id == item.variant_id).first()
            if variant:
                variant.stock_qty += item.qty # Restore stock count

        # Add failed status timeline log
        history = models.OrderStatusHistory(
            order_id=order.id,
            status="cancelled",
            note="Payment failed. Order automatically cancelled."
        )
        db.add(history)

    db.commit()
    return True
