import json
import datetime
import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from ..database import get_db
from .. import models
from .auth import get_current_user, require_roles

router = APIRouter(tags=["returns"])

class RequestReturnInput(BaseModel):
    order_id: int
    order_item_id: int
    reason_code: str # defective, wrong_item, not_as_described, changed_mind, damaged_transit
    return_type: str # refund / replacement
    photo_urls: Optional[List[str]] = []

class ProcessReturnInput(BaseModel):
    action: str # approve / reject
    admin_note: Optional[str] = None

class RefundReturnInput(BaseModel):
    refund_method: str # original_source / store_credit

@router.post("/api/returns/request")
def request_return(
    req: RequestReturnInput,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401, detail="Please log in to submit a return request.")

    order = db.query(models.Order).filter(models.Order.id == req.order_id, models.Order.user_id == user.id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")

    item = db.query(models.OrderItem).filter(models.OrderItem.id == req.order_item_id, models.OrderItem.order_id == order.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Order item not found.")

    # Check return window
    # Delivery check: order must be delivered
    if order.status != "delivered":
        raise HTTPException(status_code=400, detail="Return is only allowed after order has been delivered.")

    # Category return window calculation
    window_days = 7
    if item.product and item.product.category:
        window_days = item.product.category.return_window_days or 7

    # Mock delivery date as 2 days ago for validation
    delivery_date = order.updated_at or order.placed_at
    if datetime.datetime.utcnow() > (delivery_date + datetime.timedelta(days=window_days)):
        raise HTTPException(status_code=400, detail=f"Return window of {window_days} days has expired for this item category.")

    # If replacement chosen, check if stock exists in Offer/Variant
    if req.return_type == "replacement":
        variant = db.query(models.ProductVariant).filter(models.ProductVariant.id == item.variant_id).first()
        if not variant or variant.stock_qty < item.qty:
            raise HTTPException(status_code=400, detail="Replacement is unavailable because the item is out of stock.")

    # Create return request
    ret = models.ReturnRequest(
        order_id=order.id,
        order_item_id=item.id,
        reason_code=req.reason_code,
        return_type=req.return_type,
        photo_urls_json=json.dumps(req.photo_urls),
        status="requested"
    )
    db.add(ret)
    db.commit()
    db.refresh(ret)
    return ret

@router.get("/api/returns")
def list_user_returns(
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401, detail="Please log in.")
    
    ret_reqs = db.query(models.ReturnRequest).join(models.Order).filter(models.Order.user_id == user.id).all()
    return [{
        "id": r.id,
        "order_id": r.order_id,
        "product_title": r.order_item.product.title if r.order_item.product else "Product",
        "return_type": r.return_type,
        "reason_code": r.reason_code,
        "status": r.status,
        "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S")
    } for r in ret_reqs]

@router.post("/api/returns/{return_id}/process")
def process_return_request(
    return_id: int,
    req: ProcessReturnInput,
    user: models.User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db)
):
    ret = db.query(models.ReturnRequest).filter(models.ReturnRequest.id == return_id).first()
    if not ret:
        raise HTTPException(status_code=404, detail="Return request not found.")

    if req.action == "approve":
        ret.status = "pickup_scheduled"
        # Schedule reverse pickup (mock Shiprocket)
        ret.shiprocket_reverse_pickup_id = f"sr_rev_{uuid.uuid4().hex[:8]}"
    else:
        ret.status = "rejected"
        ret.resolved_at = datetime.datetime.utcnow()

    db.commit()
    return {"status": "success", "return_status": ret.status}

@router.post("/api/returns/{return_id}/receive")
def receive_returned_item(
    return_id: int,
    user: models.User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db)
):
    ret = db.query(models.ReturnRequest).filter(models.ReturnRequest.id == return_id).first()
    if not ret:
        raise HTTPException(status_code=404, detail="Return request not found.")

    ret.status = "received"
    db.commit()
    return {"status": "success", "return_status": ret.status}

@router.post("/api/returns/{return_id}/refund")
def execute_return_refund(
    return_id: int,
    req: RefundReturnInput,
    user: models.User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db)
):
    ret = db.query(models.ReturnRequest).filter(models.ReturnRequest.id == return_id).first()
    if not ret:
        raise HTTPException(status_code=404, detail="Return request not found.")

    if ret.status != "received":
        raise HTTPException(status_code=400, detail="Cannot refund a return request that has not been received yet.")

    order = ret.order
    # Get amount to refund for the single item
    refund_amount = ret.order_item.price_at_purchase * ret.order_item.qty

    if req.refund_method == "original_source":
        # Mock Razorpay Refund API call
        if not order.razorpay_payment_id:
            raise HTTPException(status_code=400, detail="No online payment reference (razorpayPaymentId) found for this order to trigger original source refund.")
        # Success mock refund trigger
        print(f"[Razorpay Refund] Refund of INR {refund_amount} processed for payment id {order.razorpay_payment_id}")
        ret.status = "refunded"
    else:
        # Store Credit
        credit = models.WalletCredit(
            user_id=order.user_id,
            amount=refund_amount,
            source_return_request_id=ret.id
        )
        db.add(credit)
        ret.status = "refunded"

    ret.resolved_at = datetime.datetime.utcnow()
    db.commit()
    return {"status": "success", "return_status": ret.status}
