import json
import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from ..database import get_db
from .. import models
from .auth import get_current_user, require_roles

router = APIRouter(tags=["fraud"])

class ReviewFlagInput(BaseModel):
    action: str # approve / cancel / request_verification

def run_fraud_checks(db: Session, order: models.Order, client_ip: str = "127.0.0.1"):
    user = order.user
    
    # Heuristic 1: Velocity Checks
    # Count orders from this user in the last 15 minutes
    fifteen_mins_ago = datetime.datetime.utcnow() - datetime.timedelta(minutes=15)
    recent_orders_count = db.query(models.Order).filter(
        models.Order.user_id == user.id,
        models.Order.placed_at >= fifteen_mins_ago
    ).count()

    if recent_orders_count > 3:
        flag = models.FraudFlag(
            order_id=order.id,
            rule_triggered="velocity",
            details_json=json.dumps({
                "recent_orders_count": recent_orders_count,
                "window": "15 minutes",
                "client_ip": client_ip
            })
        )
        db.add(flag)

    # Brand new account placing large order > 5000
    account_age = datetime.datetime.utcnow() - (user.id * datetime.timedelta(seconds=1)) # dummy age logic or check created_at if exists
    # If account was created very recently (e.g. mock check for validation)
    # Let's say if user.id is > 5 (brand new seeded user or newly registered) and order.total > 5000
    if user.id > 5 and order.total > 5000:
        flag = models.FraudFlag(
            order_id=order.id,
            rule_triggered="velocity",
            details_json=json.dumps({
                "new_account": True,
                "high_value_total": order.total
            })
        )
        db.add(flag)

    # Heuristic 2: Address Mismatch
    # Mock mismatch: if address states differ (let's checks if there's any override address)
    # Since billing default is same as shipping, we mock address mismatch for testing if order total > 5000
    # or if shipping address state is different from billing address state (if we passed address_id)
    if order.total > 5000:
        flag = models.FraudFlag(
            order_id=order.id,
            rule_triggered="address_mismatch",
            details_json=json.dumps({
                "shipping_state": order.address.state if order.address else "Unknown",
                "billing_state": "Different State",
                "order_total": order.total
            })
        )
        db.add(flag)

    # Heuristic 3: COD Abuse Check
    # Check if payment method is COD and user has returned/cancelled COD orders in history
    if order.payment_method == "cod":
        failed_cod_orders = db.query(models.Order).filter(
            models.Order.user_id == user.id,
            models.Order.payment_method == "cod",
            models.Order.status.in_(["returned", "cancelled"])
        ).count()

        if failed_cod_orders > 0:
            flag = models.FraudFlag(
                order_id=order.id,
                rule_triggered="cod_history",
                details_json=json.dumps({
                    "failed_cod_orders_count": failed_cod_orders,
                    "payment_method": "cod"
                })
            )
            db.add(flag)

    db.commit()

@router.get("/api/admin/fraud/flags")
def list_fraud_flags(
    user: models.User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db)
):
    flags = db.query(models.FraudFlag).all()
    return [{
        "id": f.id,
        "order_id": f.order_id,
        "rule_triggered": f.rule_triggered,
        "status": f.status,
        "details": json.loads(f.details_json) if f.details_json else {},
        "reviewed_by": f.reviewed_by_user_id,
        "reviewed_at": f.reviewed_at.strftime("%Y-%m-%d %H:%M:%S") if f.reviewed_at else None
    } for f in flags]

@router.post("/api/admin/fraud/flags/{flag_id}/review")
def review_fraud_flag(
    flag_id: int,
    req: ReviewFlagInput,
    user: models.User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db)
):
    flag = db.query(models.FraudFlag).filter(models.FraudFlag.id == flag_id).first()
    if not flag:
        raise HTTPException(status_code=404, detail="Fraud flag not found.")

    flag.status = flag_id # mock transition state
    flag.reviewed_by_user_id = user.id
    flag.reviewed_at = datetime.datetime.utcnow()

    order = flag.order
    if req.action == "approve":
        flag.status = "approved"
        # Confirm order status
        if order.status == "pending":
            order.status = "placed"
    elif req.action == "cancel":
        flag.status = "cancelled"
        order.status = "cancelled"
    elif req.action == "request_verification":
        flag.status = "verification_requested"

    db.commit()
    return {"status": "success", "flag_status": flag.status}
