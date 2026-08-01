import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List
from ..database import get_db
from .. import models
from .auth import require_roles

router = APIRouter(tags=["admin_dashboard"])

class LowStockConfigInput(BaseModel):
    product_id: int
    low_stock_threshold: int

class BulkFulfillInput(BaseModel):
    order_ids: List[int]

@router.get("/api/admin/dashboard/analytics")
def get_dashboard_analytics(
    user: models.User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db)
):
    orders = db.query(models.Order).filter(models.Order.payment_status == "paid").all()
    
    total_rev = sum(o.total for o in orders)
    aov = total_rev / len(orders) if orders else 0.0

    # Best selling products
    items = db.query(models.OrderItem).join(models.Order).filter(models.Order.payment_status == "paid").all()
    prod_counts = {}
    for item in items:
        prod_title = item.product.title if item.product else f"Product #{item.product_id}"
        prod_counts[prod_title] = prod_counts.get(prod_title, 0) + item.qty

    best_sellers = sorted(prod_counts.items(), key=lambda x: x[1], reverse=True)[:5]

    # Coupon performance
    coupons = db.query(models.Order.coupon_code).filter(
        models.Order.payment_status == "paid",
        models.Order.coupon_code != None
    ).all()
    coupon_counts = {}
    for c in coupons:
        coupon_counts[c[0]] = coupon_counts.get(c[0], 0) + 1

    return {
        "sales_analytics": {
            "total_revenue": total_rev,
            "average_order_value": round(aov, 2),
            "order_count": len(orders)
        },
        "best_selling_products": [{"title": name, "quantity": qty} for name, qty in best_sellers],
        "coupon_performance": [{"coupon_code": code, "redemption_count": count} for code, count in coupon_counts.items()]
    }

@router.get("/api/admin/dashboard/low-stock-offers")
def get_low_stock_offers(
    user: models.User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db)
):
    # Retrieve all variants with low stock (e.g. stock_qty <= 10)
    variants = db.query(models.ProductVariant).filter(models.ProductVariant.stock_qty <= 10).all()
    return [{
        "id": v.id,
        "product_title": v.product.title,
        "color": v.color,
        "sku": v.sku,
        "stock_qty": v.stock_qty
    } for v in variants]

@router.post("/api/admin/dashboard/bulk-fulfill")
def bulk_shipment_fulfillment(
    req: BulkFulfillInput,
    user: models.User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db)
):
    from ..services import shiprocket
    fulfilled_count = 0
    
    for oid in req.order_ids:
        order = db.query(models.Order).filter(models.Order.id == oid).first()
        if order and order.payment_status == "paid" and order.status != "fulfilled":
            # Book shipment
            if order.address:
                try:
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
                    order.status = "fulfilled"
                    fulfilled_count += 1
                except Exception:
                    pass
    db.commit()
    return {"status": "success", "fulfilled_orders_count": fulfilled_count}
