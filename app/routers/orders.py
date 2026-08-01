import json
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from ..database import get_db
from .. import models
from ..routers.auth import get_current_user

router = APIRouter(tags=["orders"])

@router.get("/api/orders")
def get_order_history(
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401, detail="Please log in to view your orders.")

    orders = db.query(models.Order).filter(models.Order.user_id == user.id).order_by(models.Order.placed_at.desc()).all()
    
    serialized_orders = []
    for order in orders:
        # Get thumbnail from first item
        thumb = "/static/images/placeholder.jpg"
        if order.items:
            first_item_variant = db.query(models.ProductVariant).filter(models.ProductVariant.id == order.items[0].variant_id).first()
            if first_item_variant and first_item_variant.image_urls_json:
                try:
                    urls = json.loads(first_item_variant.image_urls_json)
                    if urls and len(urls) > 0:
                        thumb = urls[0]
                except Exception:
                    pass

        serialized_orders.append({
            "id": order.id,
            "placed_at": order.placed_at.strftime("%Y-%m-%d %H:%M:%S"),
            "status": order.status,
            "total": order.total,
            "payment_method": order.payment_method,
            "payment_status": order.payment_status,
            "thumbnail": thumb
        })

    return serialized_orders

@router.get("/api/orders/{order_id}")
def get_order_detail(
    order_id: int,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")

    order = db.query(models.Order).filter(
        models.Order.id == order_id,
        models.Order.user_id == user.id
    ).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    # Map Items
    items_list = []
    for item in order.items:
        # Fetch thumbnail
        thumb = "/static/images/placeholder.jpg"
        color_val = "Unknown"
        if item.variant:
            color_val = item.variant.color
            if item.variant.image_urls_json:
                try:
                    urls = json.loads(item.variant.image_urls_json)
                    if urls and len(urls) > 0:
                        thumb = urls[0]
                except Exception:
                    pass

        items_list.append({
            "id": item.id,
            "product_id": item.product_id,
            "variant_id": item.variant_id,
            "qty": item.qty,
            "price_at_purchase": item.price_at_purchase,
            "title": item.product.title if item.product else "Deleted Product",
            "color": color_val,
            "image": thumb,
            "tracking_id": item.tracking_id,
            "item_status": item.item_status
        })

    # Map Timeline history
    history_list = [{
        "status": h.status,
        "changed_at": h.changed_at.strftime("%Y-%m-%d %H:%M:%S"),
        "note": h.note
    } for h in order.history]

    # Map Address
    address_data = None
    if order.address:
        address_data = {
            "name": order.address.name,
            "phone": order.address.phone,
            "pincode": order.address.pincode,
            "line1": order.address.line1,
            "city": order.address.city,
            "state": order.address.state
        }

    return {
        "id": order.id,
        "status": order.status,
        "payment_method": order.payment_method,
        "payment_status": order.payment_status,
        "placed_at": order.placed_at.strftime("%Y-%m-%d %H:%M:%S"),
        "subtotal": order.subtotal,
        "discount_total": order.discount_total,
        "delivery_fee": order.delivery_fee,
        "total": order.total,
        "coupon_code": order.coupon_code,
        "address": address_data,
        "items": items_list,
        "history": history_list
    }

@router.get("/api/orders/{order_id}/invoice")
def get_order_invoice(
    order_id: int,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")

    order = db.query(models.Order).filter(models.Order.id == order_id, models.Order.user_id == user.id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    invoice_record = db.query(models.Invoice).filter(models.Invoice.order_id == order_id).first()
    if not invoice_record:
        raise HTTPException(status_code=404, detail="Invoice not generated for this order yet.")

    return {
        "invoice_number": invoice_record.invoice_number,
        "gstin": invoice_record.gstin,
        "tax_breakdown": json.loads(invoice_record.tax_breakdown) if invoice_record.tax_breakdown else {},
        "generated_at": invoice_record.generated_at.strftime("%Y-%m-%d %H:%M:%S"),
        "billing_address": {
            "name": order.address.name,
            "line1": order.address.line1,
            "city": order.address.city,
            "state": order.address.state,
            "pincode": order.address.pincode
        }
    }
