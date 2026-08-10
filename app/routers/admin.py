import os
import json
import datetime
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, and_, not_
from pydantic import BaseModel, Field
from typing import Optional, List
from io import BytesIO

from ..database import get_db
from .. import models, schemas
from .auth import require_roles

import cloudinary
import cloudinary.uploader

router = APIRouter(prefix="/api/admin", tags=["admin"])

# Enforce admin role dependency
admin_user_dep = Depends(require_roles(["admin"]))

# Configure Cloudinary SDK once
CLOUDINARY_CLOUD_NAME = os.environ.get("CLOUDINARY_CLOUD_NAME", "e74byjpw")
CLOUDINARY_API_KEY = os.environ.get("CLOUDINARY_API_KEY", "1828686995977")
CLOUDINARY_API_SECRET = os.environ.get("CLOUDINARY_API_SECRET", "4ebbm1v2PxHg-uRM_PcF0uu9Rtc")

cloudinary.config(
    cloud_name=CLOUDINARY_CLOUD_NAME,
    api_key=CLOUDINARY_API_KEY,
    api_secret=CLOUDINARY_API_SECRET,
    secure=True,
)

# Helpers to destroy Cloudinary assets
def destroy_cloudinary_image(public_id: Optional[str]):
    if public_id:
        try:
            cloudinary.uploader.destroy(public_id)
        except Exception as e:
            print(f"[CLOUDINARY DELETE ERROR] Failed to delete image {public_id}: {e}")

def cleanup_cloudinary_images(old_images_json: str, new_images: List[dict]):
    try:
        old_images = json.loads(old_images_json)
    except:
        old_images = []
    
    new_public_ids = {img.get("public_id") for img in new_images if img.get("public_id")}
    for img in old_images:
        pub_id = img.get("public_id")
        if pub_id and pub_id not in new_public_ids:
            destroy_cloudinary_image(pub_id)

# Pydantic schemas for product / variant input
class VariantInput(BaseModel):
    id: Optional[int] = None
    color: str
    sku: str
    stock_qty: int
    images: List[dict] # list of {"url": "...", "public_id": "..."}

class ProductInput(BaseModel):
    title: str
    brand: str
    category_id: int
    description: Optional[str] = None
    specs_json: str # serialised JSON dictionary from key-value repeater
    mrp: int
    selling_price: int
    hsn_code: str
    is_deal: bool
    deal_end_time: Optional[datetime.datetime] = None
    active: bool
    slug: str
    variants: List[VariantInput]

class BulkStatusInput(BaseModel):
    product_ids: List[int]
    active: bool

class OrderItemStatusUpdate(BaseModel):
    item_status: str
    tracking_id: Optional[str] = None
    note: Optional[str] = None

# ==========================================
# 1. IMAGE UPLOAD (Cloudinary)
# ==========================================
@router.post("/upload-image")
def upload_image(
    file: UploadFile = File(...),
    product_id: Optional[int] = None,
    variant_id: Optional[int] = None,
    current_user = admin_user_dep
):
    # Validate extension
    filename = file.filename.lower()
    if not (filename.endswith(".jpg") or filename.endswith(".jpeg") or filename.endswith(".png") or filename.endswith(".webp")):
        raise HTTPException(status_code=400, detail="Invalid file type. Only JPG, PNG, and WebP images are allowed.")
    
    if file.content_type not in ["image/jpeg", "image/png", "image/webp"]:
        raise HTTPException(status_code=400, detail="Invalid content type. Only JPG, PNG, and WebP are allowed.")

    # Validate size (8MB)
    max_size = 8 * 1024 * 1024
    contents = file.file.read()
    if len(contents) > max_size:
        raise HTTPException(status_code=400, detail="File too large. Maximum size is 8MB.")
    
    file_stream = BytesIO(contents)

    # Folder path
    folder_path = "smart-cart/products/"
    if product_id is not None:
        if variant_id is not None:
            folder_path = f"smart-cart/products/{product_id}/{variant_id}/"
        else:
            folder_path = f"smart-cart/products/{product_id}/"
    else:
        folder_path = "smart-cart/products/temp/"

    try:
        upload_result = cloudinary.uploader.upload(
            file_stream,
            folder=folder_path,
            transformation=[
                {"width": 2000, "height": 2000, "crop": "limit"},
                {"quality": "auto", "fetch_format": "auto"}
            ]
        )
        return {
            "url": upload_result.get("secure_url"),
            "public_id": upload_result.get("public_id")
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Cloudinary upload failed: {str(e)}")

# ==========================================
# 2. CATALOG CRUD & BULK ACTIONS
# ==========================================
@router.get("/products")
def admin_get_products(
    search: Optional[str] = None,
    category_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user = admin_user_dep
):
    q = db.query(models.Product)
    if search:
        q = q.filter(models.Product.title.like(f"%{search}%"))
    if category_id:
        q = q.filter(models.Product.category_id == category_id)
        
    products = q.all()
    res = []
    for p in products:
        total_stock = sum(v.stock_qty for v in p.variants)
        category_name = p.category.name if p.category else "Uncategorized"
        res.append({
            "id": p.id,
            "title": p.title,
            "slug": p.slug,
            "mrp": p.mrp,
            "selling_price": p.selling_price,
            "brand": p.brand,
            "active": p.active,
            "total_stock": total_stock,
            "category_name": category_name,
            "variants": [{
                "id": v.id,
                "color": v.color,
                "sku": v.sku,
                "stock_qty": v.stock_qty,
                "images": json.loads(v.image_urls_json) if v.image_urls_json else []
            } for v in p.variants]
        })
    return res

@router.get("/products/{product_id}")
def admin_get_product_detail(product_id: int, db: Session = Depends(get_db), current_user = admin_user_dep):
    p = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Product not found.")
    
    return {
        "id": p.id,
        "title": p.title,
        "brand": p.brand,
        "category_id": p.category_id,
        "description": p.description,
        "specs_json": p.specs_json,
        "mrp": p.mrp,
        "selling_price": p.selling_price,
        "hsn_code": p.hsn_code,
        "is_deal": p.is_deal,
        "deal_end_time": p.deal_end_time.isoformat() if p.deal_end_time else None,
        "active": p.active,
        "slug": p.slug,
        "variants": [{
            "id": v.id,
            "color": v.color,
            "sku": v.sku,
            "stock_qty": v.stock_qty,
            "images": json.loads(v.image_urls_json) if v.image_urls_json else []
        } for v in p.variants]
    }

@router.post("/products")
def admin_create_product(req: ProductInput, db: Session = Depends(get_db), current_user = admin_user_dep):
    # Verify slug uniqueness
    existing_slug = db.query(models.Product).filter(models.Product.slug == req.slug).first()
    if existing_slug:
        raise HTTPException(status_code=400, detail=f"Slug '{req.slug}' is already in use.")

    # Verify SKU uniqueness
    for v in req.variants:
        existing_sku = db.query(models.ProductVariant).filter(models.ProductVariant.sku == v.sku).first()
        if existing_sku:
            raise HTTPException(status_code=400, detail=f"SKU '{v.sku}' is already in use.")

    # Create product
    new_prod = models.Product(
        title=req.title,
        brand=req.brand,
        category_id=req.category_id,
        description=req.description,
        specs_json=req.specs_json,
        mrp=req.mrp,
        selling_price=req.selling_price,
        hsn_code=req.hsn_code,
        is_deal=req.is_deal,
        deal_end_time=req.deal_end_time,
        active=req.active,
        slug=req.slug
    )
    db.add(new_prod)
    db.commit()
    db.refresh(new_prod)

    # Create variants
    total_stock = 0
    for v in req.variants:
        v_model = models.ProductVariant(
            product_id=new_prod.id,
            color=v.color,
            sku=v.sku,
            stock_qty=v.stock_qty,
            image_urls_json=json.dumps(v.images)
        )
        db.add(v_model)
        total_stock += v.stock_qty
    db.commit()

    # Create default smart cart offer
    offer_model = models.Offer(
        product_id=new_prod.id,
        seller_id=1,
        price=new_prod.selling_price,
        stock=total_stock,
        fulfillment_speed_days=2
    )
    db.add(offer_model)
    db.commit()

    return {"message": "Product created successfully.", "product_id": new_prod.id}

@router.put("/products/{product_id}")
def admin_update_product(product_id: int, req: ProductInput, db: Session = Depends(get_db), current_user = admin_user_dep):
    p = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Product not found.")

    # Verify slug uniqueness
    existing_slug = db.query(models.Product).filter(
        models.Product.slug == req.slug,
        models.Product.id != product_id
    ).first()
    if existing_slug:
        raise HTTPException(status_code=400, detail=f"Slug '{req.slug}' is already in use.")

    # Verify SKU uniqueness
    for v in req.variants:
        existing_sku = db.query(models.ProductVariant).filter(
            models.ProductVariant.sku == v.sku,
            models.ProductVariant.product_id != product_id
        ).first()
        if existing_sku:
            raise HTTPException(status_code=400, detail=f"SKU '{v.sku}' is already in use by another product.")

    # Update product fields
    p.title = req.title
    p.brand = req.brand
    p.category_id = req.category_id
    p.description = req.description
    p.specs_json = req.specs_json
    p.mrp = req.mrp
    p.selling_price = req.selling_price
    p.hsn_code = req.hsn_code
    p.is_deal = req.is_deal
    p.deal_end_time = req.deal_end_time
    p.active = req.active
    p.slug = req.slug

    # Update variants
    current_variant_ids = [v.id for v in req.variants if v.id is not None]
    
    # 1. Delete removed variants & destroy their images
    removed_variants = db.query(models.ProductVariant).filter(
        models.ProductVariant.product_id == product_id,
        not_(models.ProductVariant.id.in_(current_variant_ids))
    ).all()
    for rv in removed_variants:
        try:
            imgs = json.loads(rv.image_urls_json)
            for img in imgs:
                destroy_cloudinary_image(img.get("public_id"))
        except:
            pass
        db.delete(rv)

    # 2. Add or update current variants
    total_stock = 0
    for v in req.variants:
        if v.id:
            v_model = db.query(models.ProductVariant).filter(models.ProductVariant.id == v.id).first()
            if v_model:
                # Clean up images that were removed
                cleanup_cloudinary_images(v_model.image_urls_json, v.images)
                v_model.color = v.color
                v_model.sku = v.sku
                v_model.stock_qty = v.stock_qty
                v_model.image_urls_json = json.dumps(v.images)
                total_stock += v.stock_qty
        else:
            v_model = models.ProductVariant(
                product_id=product_id,
                color=v.color,
                sku=v.sku,
                stock_qty=v.stock_qty,
                image_urls_json=json.dumps(v.images)
            )
            db.add(v_model)
            total_stock += v.stock_qty

    # Sync default offer price and stock
    offer = db.query(models.Offer).filter(models.Offer.product_id == product_id, models.Offer.seller_id == 1).first()
    if offer:
        offer.price = p.selling_price
        offer.stock = total_stock
    else:
        new_offer = models.Offer(
            product_id=product_id,
            seller_id=1,
            price=p.selling_price,
            stock=total_stock,
            fulfillment_speed_days=2
        )
        db.add(new_offer)

    db.commit()
    return {"message": "Product updated successfully."}

@router.delete("/products/{product_id}")
def admin_delete_product(product_id: int, db: Session = Depends(get_db), current_user = admin_user_dep):
    p = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Product not found.")

    # Destroy all images from Cloudinary
    for v in p.variants:
        try:
            imgs = json.loads(v.image_urls_json)
            for img in imgs:
                destroy_cloudinary_image(img.get("public_id"))
        except:
            pass

    db.delete(p)
    db.commit()
    return {"message": "Product deleted successfully from storefront and Cloudinary."}

@router.patch("/products/bulk-status")
def admin_bulk_status(req: BulkStatusInput, db: Session = Depends(get_db), current_user = admin_user_dep):
    db.query(models.Product).filter(models.Product.id.in_(req.product_ids)).update(
        {models.Product.active: req.active}, synchronize_session=False
    )
    db.commit()
    return {"message": f"Successfully updated status for {len(req.product_ids)} products."}

# ==========================================
# 3. REAL-SQL SALES & AUDIT ANALYTICS
# ==========================================
@router.get("/analytics/overview")
def admin_get_analytics_overview(db: Session = Depends(get_db), current_user = admin_user_dep):
    now = datetime.datetime.utcnow()
    seven_days_ago = now - datetime.timedelta(days=7)
    fourteen_days_ago = now - datetime.timedelta(days=14)
    thirty_days_ago = now - datetime.timedelta(days=30)

    # 1. Total Revenue (sum of orders.total where payment_status = paid)
    total_revenue = db.query(func.sum(models.Order.total)).filter(
        models.Order.payment_status == "paid"
    ).scalar() or 0.0

    # Period-over-period comparison (this week vs last week)
    rev_this_week = db.query(func.sum(models.Order.total)).filter(
        models.Order.payment_status == "paid",
        models.Order.placed_at >= seven_days_ago
    ).scalar() or 0.0

    rev_last_week = db.query(func.sum(models.Order.total)).filter(
        models.Order.payment_status == "paid",
        models.Order.placed_at >= fourteen_days_ago,
        models.Order.placed_at < seven_days_ago
    ).scalar() or 0.0

    # 2. Total items sold (sum of order_items.qty across paid orders)
    total_items_sold = db.query(func.sum(models.OrderItem.qty)).join(models.Order).filter(
        models.Order.payment_status == "paid"
    ).scalar() or 0

    # 3. Total orders delivered (count of order_items where item_status = 'delivered')
    total_orders_delivered = db.query(func.count(models.OrderItem.id)).join(models.Order).filter(
        models.Order.payment_status == "paid",
        models.OrderItem.item_status == "delivered"
    ).scalar() or 0

    # 4. Orders currently in transit/processing (count by status in transit)
    orders_in_transit = db.query(func.count(models.Order.id)).filter(
        models.Order.payment_status == "paid",
        models.Order.status.in_(["placed", "confirmed", "packed", "shipped", "out_for_delivery"])
    ).scalar() or 0

    # 5. Average order value (total revenue / count of paid orders)
    paid_orders_count = db.query(func.count(models.Order.id)).filter(
        models.Order.payment_status == "paid"
    ).scalar() or 0
    average_order_value = total_revenue / paid_orders_count if paid_orders_count > 0 else 0.0

    # 6. Sales Trend Chart: Daily revenue for the last 30 days
    trend_query = db.query(
        func.strftime("%Y-%m-%d", models.Order.placed_at).label("day"),
        func.sum(models.Order.total).label("revenue")
    ).filter(
        models.Order.payment_status == "paid",
        models.Order.placed_at >= thirty_days_ago
    ).group_by("day").order_by("day").all()

    daily_orders_revenue = [{"date": r[0], "revenue": r[1]} for r in trend_query]

    # Fill empty dates to ensure continuous 30 days
    trend_map = {r[0]: r[1] for r in trend_query}
    full_trend = []
    for i in range(30):
        day_date = (now - datetime.timedelta(days=29 - i)).strftime("%Y-%m-%d")
        full_trend.append({
            "date": day_date,
            "revenue": trend_map.get(day_date, 0.0)
        })

    # 7. Best-selling products (top 5 by units sold, joined for title/thumbnail)
    best_sellers_query = db.query(
        models.Product.id,
        models.Product.title,
        func.sum(models.OrderItem.qty).label("units_sold"),
        func.sum(models.OrderItem.qty * models.OrderItem.price_at_purchase).label("revenue")
    ).join(models.OrderItem, models.Product.id == models.OrderItem.product_id)\
     .join(models.Order, models.OrderItem.order_id == models.Order.id)\
     .filter(models.Order.payment_status == "paid")\
     .group_by(models.Product.id, models.Product.title)\
     .order_by(desc("units_sold"))\
     .limit(5).all()

    best_sellers = []
    for row in best_sellers_query:
        # Get thumbnail from first variant
        variant = db.query(models.ProductVariant).filter(models.ProductVariant.product_id == row[0]).first()
        thumb = ""
        if variant and variant.image_urls_json:
            try:
                imgs = json.loads(variant.image_urls_json)
                if imgs and len(imgs) > 0:
                    thumb = imgs[0].get("url")
            except:
                pass
        best_sellers.append({
            "id": row[0],
            "title": row[1],
            "units_sold": row[2],
            "revenue": row[3],
            "thumbnail": thumb
        })

    # 8. Category performance: Parent category rollup logic
    cat_sales = db.query(
        models.Product.category_id,
        func.sum(models.OrderItem.qty).label("units_sold"),
        func.sum(models.OrderItem.qty * models.OrderItem.price_at_purchase).label("revenue")
    ).join(models.OrderItem, models.Product.id == models.OrderItem.product_id)\
     .join(models.Order, models.OrderItem.order_id == models.Order.id)\
     .filter(models.Order.payment_status == "paid")\
     .group_by(models.Product.category_id).all()

    all_cats = db.query(models.Category).all()
    cat_by_id = {c.id: c for c in all_cats}
    parent_rollups = {}

    for cat_id, units, revenue in cat_sales:
        cat = cat_by_id.get(cat_id)
        if not cat:
            continue
        parent = cat
        while parent.parent_id is not None:
            parent = cat_by_id.get(parent.parent_id)
            if not parent:
                break
        
        parent_name = parent.name if parent else "Uncategorized"
        if parent_name not in parent_rollups:
            parent_rollups[parent_name] = {"revenue": 0.0, "units": 0}
        parent_rollups[parent_name]["revenue"] += revenue
        parent_rollups[parent_name]["units"] += units

    category_performance = [
        {"category": name, "revenue": data["revenue"], "units": data["units"]}
        for name, data in parent_rollups.items()
    ]

    # 9. Low-stock alert panel (variants with stock_qty < 10, lowest first)
    low_stock_query = db.query(
        models.Product.id,
        models.Product.title,
        models.ProductVariant.color,
        models.ProductVariant.stock_qty,
        models.ProductVariant.sku
    ).join(models.ProductVariant, models.Product.id == models.ProductVariant.product_id)\
     .filter(models.ProductVariant.stock_qty < 10)\
     .order_by(models.ProductVariant.stock_qty.asc()).all()

    low_stock = [{
        "product_id": r[0],
        "title": f"{r[1]} ({r[2]})",
        "sku": r[4],
        "stock_qty": r[3]
    } for r in low_stock_query]

    # 10. Coupon performance (computed from coupon_redemptions)
    coupon_perf_query = db.query(
        models.Coupon.code,
        func.count(models.CouponRedemption.id).label("redemptions"),
        func.sum(models.CouponRedemption.discount_amount).label("total_discount")
    ).join(models.CouponRedemption, models.Coupon.id == models.CouponRedemption.coupon_id)\
     .group_by(models.Coupon.code).all()

    coupon_performance = [{
        "code": c[0],
        "redemptions": c[1],
        "total_discount": c[2]
    } for c in coupon_perf_query]

    # 11. Cart abandonment rate (Level-1 statistic helper)
    # Rate = (distinct sessions in last 7 days with CartItem but NO matching Order) / (distinct sessions with CartItem)
    active_cart_sessions = db.query(models.CartItem.session_id).filter(
        models.CartItem.created_at >= seven_days_ago
    ).distinct().all()
    
    abandoned_count = 0
    total_sessions = len(active_cart_sessions)
    if total_sessions > 0:
         session_ids = [s[0] for s in active_cart_sessions]
         ordered_sessions_query = db.query(models.Session.session_token).join(
             models.Order, models.Session.user_id == models.Order.user_id
         ).filter(
             models.Session.session_token.in_(session_ids),
             models.Order.placed_at >= seven_days_ago
         ).distinct().all()
         ordered_sessions = [o[0] for o in ordered_sessions_query]
         abandoned_count = total_sessions - len(ordered_sessions)

    abandonment_rate = round((abandoned_count / total_sessions) * 100, 1) if total_sessions > 0 else 0.0

    return {
        "totals": {
            "total_revenue": total_revenue,
            "revenue_change_percent": round(((rev_this_week - rev_last_week) / rev_last_week * 100), 1) if rev_last_week > 0 else 0.0,
            "total_items_sold": total_items_sold,
            "total_orders_delivered": total_orders_delivered,
            "orders_in_transit": orders_in_transit,
            "average_order_value": round(average_order_value, 2),
            "cart_abandonment_rate": abandonment_rate
        },
        "daily_orders_revenue": full_trend,
        "best_sellers": best_sellers,
        "category_performance": category_performance,
        "low_stock": low_stock,
        "coupon_performance": coupon_performance
    }

# ==========================================
# 4. ORDER & DELIVERY MANAGEMENT
# ==========================================
@router.get("/orders")
def admin_get_orders(
    status: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user = admin_user_dep
):
    q = db.query(models.Order).join(models.User)
    if status:
        q = q.filter(models.Order.status == status)
    if search:
        # Search by order id or customer name/email
        if search.isdigit():
            q = q.filter(models.Order.id == int(search))
        else:
            q = q.filter(and_(
                not_(models.User.email == None),
                (models.User.name.like(f"%{search}%") | models.User.email.like(f"%{search}%"))
            ))

    orders = q.order_by(models.Order.placed_at.desc()).all()
    res = []
    for o in orders:
        res.append({
            "id": o.id,
            "customer_name": o.user.name,
            "customer_email": o.user.email,
            "total": o.total,
            "status": o.status,
            "placed_at": o.placed_at.strftime("%Y-%m-%d %H:%M:%S")
        })
    return res

@router.get("/orders/{order_id}")
def admin_get_order_detail(order_id: int, db: Session = Depends(get_db), current_user = admin_user_dep):
    o = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not o:
        raise HTTPException(status_code=404, detail="Order not found")

    items = []
    for item in o.items:
        # Extract thumbnail
        thumb = ""
        if item.variant and item.variant.image_urls_json:
            try:
                imgs = json.loads(item.variant.image_urls_json)
                if imgs and len(imgs) > 0:
                    thumb = imgs[0].get("url")
            except:
                pass

        items.append({
            "id": item.id,
            "title": item.product.title if item.product else "Deleted Product",
            "variant_color": item.variant.color if item.variant else "Default",
            "variant_sku": item.variant.sku if item.variant else "N/A",
            "qty": item.qty,
            "price": item.price_at_purchase,
            "thumbnail": thumb,
            "tracking_id": item.tracking_id,
            "item_status": item.item_status
        })

    history = [{
        "status": h.status,
        "changed_at": h.changed_at.strftime("%Y-%m-%d %H:%M:%S"),
        "note": h.note
    } for h in o.history]

    shipping_address = ""
    if o.address:
        shipping_address = f"{o.address.name}, {o.address.phone}, {o.address.line1}, {o.address.city}, {o.address.state} - {o.address.pincode}"

    return {
        "id": o.id,
        "customer_name": o.user.name,
        "customer_email": o.user.email,
        "shipping_address": shipping_address,
        "payment_method": o.payment_method,
        "payment_status": o.payment_status,
        "subtotal": o.subtotal,
        "discount_total": o.discount_total,
        "delivery_fee": o.delivery_fee,
        "total": o.total,
        "status": o.status,
        "placed_at": o.placed_at.strftime("%Y-%m-%d %H:%M:%S"),
        "items": items,
        "history": history
    }

@router.patch("/orders/{order_id}/items/{item_id}/status")
def admin_update_order_item_status(
    order_id: int,
    item_id: int,
    req: OrderItemStatusUpdate,
    db: Session = Depends(get_db),
    current_user = admin_user_dep
):
    item = db.query(models.OrderItem).filter(
        models.OrderItem.id == item_id,
        models.OrderItem.order_id == order_id
    ).first()
    
    if not item:
        raise HTTPException(status_code=404, detail="Order item not found")

    old_status = item.item_status
    if old_status != req.item_status:
        # Update tracking id and item status
        item.item_status = req.item_status
        if req.tracking_id is not None:
            item.tracking_id = req.tracking_id
        
        # Append status change to order_status_history
        history = models.OrderStatusHistory(
            order_id=order_id,
            status=f"Item {item.id} -> {req.item_status}",
            note=req.note or f"Updated via Admin Panel. Tracking: {item.tracking_id}"
        )
        db.add(history)

        # Check if all items in the order now share the same status (to sync the parent order status)
        all_items = db.query(models.OrderItem).filter(models.OrderItem.order_id == order_id).all()
        statuses = [i.item_status for i in all_items]
        
        # If all item statuses match, sync parent order status
        if len(set(statuses)) == 1:
            parent_status = statuses[0]
            # Ensure it is a valid order status before updating
            if parent_status in ["placed", "confirmed", "packed", "shipped", "out_for_delivery", "delivered", "cancelled", "returned", "refunded"]:
                item.order.status = parent_status

        db.commit()

    return {"message": "Order item status updated successfully."}

# ==========================================
# 5. HOMEPAGE SLIDES, COUPONS, SUPPLIERS CRUD
# ==========================================
@router.get("/homepage-slides")
def admin_get_slides(db: Session = Depends(get_db), current_user=admin_user_dep):
    return db.query(models.HomepageSlide).all()

@router.post("/homepage-slides")
def admin_create_slide(req: schemas.HomepageSlideCreate if hasattr(schemas, "HomepageSlideCreate") else schemas.BaseModel, db: Session = Depends(get_db), current_user=admin_user_dep):
    # Fallback to direct fields if Pydantic model doesn't match
    slide = models.HomepageSlide(
        type=getattr(req, "type", "hero"),
        image_url=getattr(req, "image_url", ""),
        headline=getattr(req, "title", getattr(req, "headline", "")),
        subheadline=getattr(req, "subtitle", getattr(req, "subheadline", "")),
        link_target=getattr(req, "link", getattr(req, "link_target", "")),
        active=getattr(req, "active", True)
    )
    db.add(slide)
    db.commit()
    db.refresh(slide)
    return slide

@router.delete("/homepage-slides/{slide_id}")
def admin_delete_slide(slide_id: int, db: Session = Depends(get_db), current_user=admin_user_dep):
    slide = db.query(models.HomepageSlide).filter(models.HomepageSlide.id == slide_id).first()
    if not slide:
        raise HTTPException(status_code=404, detail="Slide not found")
    db.delete(slide)
    db.commit()
    return {"message": "Slide successfully deleted."}

@router.get("/coupons")
def admin_get_coupons(db: Session = Depends(get_db), current_user=admin_user_dep):
    return db.query(models.Coupon).all()

@router.post("/coupons")
def admin_create_coupon(req: schemas.CouponCreate if hasattr(schemas, "CouponCreate") else schemas.BaseModel, db: Session = Depends(get_db), current_user=admin_user_dep):
    expires = datetime.datetime.utcnow() + datetime.timedelta(days=getattr(req, "expires_in_days", 30))
    c = models.Coupon(
        code=getattr(req, "code", "").upper(),
        type=getattr(req, "discount_type", "percent"),
        value=getattr(req, "discount_value", 10.0),
        min_cart_value=getattr(req, "min_cart_value", 0.0),
        starts_at=datetime.datetime.utcnow(),
        expires_at=expires,
        usage_limit_total=1000,
        active=getattr(req, "active", True)
    )
    db.add(c)
    db.commit()
    db.refresh(c)
    return c

@router.delete("/coupons/{coupon_id}")
def admin_delete_coupon(coupon_id: int, db: Session = Depends(get_db), current_user=admin_user_dep):
    c = db.query(models.Coupon).filter(models.Coupon.id == coupon_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Coupon not found")
    db.delete(c)
    db.commit()
    return {"message": "Coupon successfully deleted."}

@router.get("/suppliers")
def admin_get_suppliers(db: Session = Depends(get_db), current_user=admin_user_dep):
    return db.query(models.Supplier).all()

@router.post("/suppliers")
def admin_create_supplier(req: schemas.SupplierCreate if hasattr(schemas, "SupplierCreate") else schemas.BaseModel, db: Session = Depends(get_db), current_user=admin_user_dep):
    s = models.Supplier(
        name=getattr(req, "name", ""),
        contact_email=getattr(req, "contact_email", ""),
        contact_phone=getattr(req, "contact_phone", ""),
        dispatch_pincode=getattr(req, "dispatch_pincode", ""),
        avg_dispatch_days=getattr(req, "avg_dispatch_days", 3),
        active=getattr(req, "active", True)
    )
    db.add(s)
    db.commit()
    db.refresh(s)
    return s

@router.get("/suppliers/{supplier_id}/products")
def admin_get_supplier_products(supplier_id: int, db: Session = Depends(get_db), current_user=admin_user_dep):
    mappings = db.query(models.SupplierProduct).filter(models.SupplierProduct.supplier_id == supplier_id).all()
    return [{
        "id": m.id,
        "product_id": m.product_id,
        "title": m.product.title if m.product else "Deleted Product",
        "cost_price": m.cost_price
    } for m in mappings]

@router.post("/suppliers/{supplier_id}/products")
def admin_assign_supplier_product(supplier_id: int, req: schemas.SupplierProductCreate if hasattr(schemas, "SupplierProductCreate") else schemas.BaseModel, db: Session = Depends(get_db), current_user=admin_user_dep):
    pid = getattr(req, "product_id", None)
    cost = getattr(req, "cost_price", None)
    
    existing = db.query(models.SupplierProduct).filter(
        models.SupplierProduct.supplier_id == supplier_id,
        models.SupplierProduct.product_id == pid
    ).first()
    
    if existing:
        existing.cost_price = cost
        db.commit()
        return existing

    mapping = models.SupplierProduct(
        supplier_id=supplier_id,
        product_id=pid,
        cost_price=cost
    )
    db.add(mapping)
    db.commit()
    db.refresh(mapping)
    return mapping

@router.delete("/suppliers/products/{mapping_id}")
def admin_remove_supplier_product(mapping_id: int, db: Session = Depends(get_db), current_user=admin_user_dep):
    m = db.query(models.SupplierProduct).filter(models.SupplierProduct.id == mapping_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Mapping not found")
    db.delete(m)
    db.commit()
    return {"message": "Mapping successfully deleted."}
