import datetime
import json
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, and_, not_
from pydantic import BaseModel, Field
from typing import Optional, List
from ..database import get_db
from .. import models, schemas
from .auth import require_roles

router = APIRouter(prefix="/api/admin", tags=["admin"])

# Enforce admin role dependency
admin_user_dep = Depends(require_roles(["admin"]))

# Pydantic schemas for CRUD inputs
class ProductCreate(BaseModel):
    title: str
    description: str
    slug: str
    price: int
    selling_price: int
    category_id: int
    brand: Optional[str] = None
    rating: Optional[float] = 5.0
    active: Optional[bool] = True

class ProductVariantCreate(BaseModel):
    color: str
    stock_qty: int
    sku: str
    image_urls_json: Optional[str] = "[]"

class HomepageSlideCreate(BaseModel):
    type: str # hero, promo
    image_url: str
    title: Optional[str] = None
    subtitle: Optional[str] = None
    link: Optional[str] = None
    active: Optional[bool] = True

class CouponCreate(BaseModel):
    code: str
    discount_type: str
    discount_value: int
    min_cart_value: Optional[int] = 0
    active: Optional[bool] = True
    expires_in_days: Optional[int] = 30

class SupplierCreate(BaseModel):
    name: str
    contact_email: str
    contact_phone: str
    dispatch_pincode: str
    avg_dispatch_days: Optional[int] = 3
    active: Optional[bool] = True

class SupplierProductCreate(BaseModel):
    product_id: int
    cost_price: int

class OrderStatusUpdate(BaseModel):
    status: str
    tracking_id: Optional[str] = None
    note: Optional[str] = None

# ==========================================
# 1. CATALOG MANAGEMENT CRUD (Products/Variants)
# ==========================================
@router.get("/products")
def admin_get_products(db: Session = Depends(get_db), current_user=admin_user_dep):
    products = db.query(models.Product).all()
    res = []
    for p in products:
        # Check if supplier assigned
        has_supplier = db.query(models.SupplierProduct).filter(models.SupplierProduct.product_id == p.id).first() is not None
        res.append({
            "id": p.id,
            "title": p.title,
            "slug": p.slug or p.title.lower().replace(" ", "-"),
            "price": p.mrp,
            "selling_price": p.selling_price,
            "brand": p.brand,
            "active": p.active,
            "has_supplier": has_supplier,
            "variants": [{
                "id": v.id,
                "color": v.color,
                "stock_qty": v.stock_qty,
                "sku": v.sku
            } for v in p.variants]
        })
    return res

@router.post("/products")
def admin_create_product(req: ProductCreate, db: Session = Depends(get_db), current_user=admin_user_dep):
    # Check duplicate title
    existing = db.query(models.Product).filter(models.Product.title == req.title).first()
    if existing:
        raise HTTPException(status_code=400, detail="Product title already exists.")

    new_prod = models.Product(
        title=req.title,
        description=req.description,
        price=req.price,
        selling_price=req.selling_price,
        category_id=req.category_id,
        brand=req.brand,
        rating=req.rating,
        active=req.active
    )
    db.add(new_prod)

    db.commit()
    db.refresh(new_prod)
    return new_prod

@router.patch("/products/{product_id}")
def admin_update_product(product_id: int, req: ProductCreate, db: Session = Depends(get_db), current_user=admin_user_dep):
    p = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")
    
    p.title = req.title
    p.description = req.description
    p.mrp = req.price
    p.selling_price = req.selling_price
    p.category_id = req.category_id
    p.brand = req.brand
    p.active = req.active
    
    db.commit()
    return p

@router.delete("/products/{product_id}")
def admin_delete_product(product_id: int, db: Session = Depends(get_db), current_user=admin_user_dep):
    p = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")
    db.delete(p)
    db.commit()
    return {"message": "Product successfully deleted."}

# Product Variant Creation under product
@router.post("/products/{product_id}/variants")
def admin_create_variant(product_id: int, req: ProductVariantCreate, db: Session = Depends(get_db), current_user=admin_user_dep):
    v = models.ProductVariant(
        product_id=product_id,
        color=req.color,
        stock_qty=req.stock_qty,
        sku=req.sku,
        image_urls_json=req.image_urls_json
    )
    db.add(v)
    db.commit()
    db.refresh(v)
    return v

@router.patch("/variants/{variant_id}")
def admin_update_variant_stock(variant_id: int, req: ProductVariantCreate, db: Session = Depends(get_db), current_user=admin_user_dep):
    v = db.query(models.ProductVariant).filter(models.ProductVariant.id == variant_id).first()
    if not v:
         raise HTTPException(status_code=404, detail="Variant not found")
    v.stock_qty = req.stock_qty
    db.commit()
    return v

# ==========================================
# 2. HOMEPAGE SLIDES CRUD
# ==========================================
@router.get("/homepage-slides")
def admin_get_slides(db: Session = Depends(get_db), current_user=admin_user_dep):
    return db.query(models.HomepageSlide).all()

@router.post("/homepage-slides")
def admin_create_slide(req: HomepageSlideCreate, db: Session = Depends(get_db), current_user=admin_user_dep):
    slide = models.HomepageSlide(
        type=req.type,
        image_url=req.image_url,
        title=req.title,
        subtitle=req.subtitle,
        link=req.link,
        active=req.active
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

# ==========================================
# 3. COUPONS CRUD
# ==========================================
@router.get("/coupons")
def admin_get_coupons(db: Session = Depends(get_db), current_user=admin_user_dep):
    return db.query(models.Coupon).all()

@router.post("/coupons")
def admin_create_coupon(req: CouponCreate, db: Session = Depends(get_db), current_user=admin_user_dep):
    expires = datetime.datetime.utcnow() + datetime.timedelta(days=req.expires_in_days)
    c = models.Coupon(
        code=req.code.upper(),
        discount_type=req.discount_type,
        discount_value=req.discount_value,
        min_cart_value=req.min_cart_value,
        active=req.active,
        expires_at=expires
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

# ==========================================
# 4. SUPPLIERS CRUD & ASSIGNMENTS
# ==========================================
@router.get("/suppliers")
def admin_get_suppliers(db: Session = Depends(get_db), current_user=admin_user_dep):
    return db.query(models.Supplier).all()

@router.post("/suppliers")
def admin_create_supplier(req: SupplierCreate, db: Session = Depends(get_db), current_user=admin_user_dep):
    s = models.Supplier(
        name=req.name,
        contact_email=req.contact_email,
        contact_phone=req.contact_phone,
        dispatch_pincode=req.dispatch_pincode,
        avg_dispatch_days=req.avg_dispatch_days,
        active=req.active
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
def admin_assign_supplier_product(supplier_id: int, req: SupplierProductCreate, db: Session = Depends(get_db), current_user=admin_user_dep):
    # Check if duplicate mapping exists
    existing = db.query(models.SupplierProduct).filter(
        models.SupplierProduct.supplier_id == supplier_id,
        models.SupplierProduct.product_id == req.product_id
    ).first()
    
    if existing:
        existing.cost_price = req.cost_price
        db.commit()
        return existing

    mapping = models.SupplierProduct(
        supplier_id=supplier_id,
        product_id=req.product_id,
        cost_price=req.cost_price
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

@router.get("/products/unassigned")
def admin_get_unassigned_products(db: Session = Depends(get_db), current_user=admin_user_dep):
    """
    Lists active products with no SupplierProduct rows (surfaces fulfillment gaps).
    """
    mapped_product_ids = db.query(models.SupplierProduct.product_id).distinct()
    unassigned = db.query(models.Product).filter(
        models.Product.active == True,
        not_(models.Product.id.in_(mapped_product_ids))
    ).all()
    
    return [{
        "id": p.id,
        "title": p.title,
        "slug": p.slug or p.title.lower().replace(" ", "-")
    } for p in unassigned]


# ==========================================
# 5. ORDER DASHBOARD & FULFILLMENT ACTIONS
# ==========================================
@router.get("/orders")
def admin_get_orders(
    status: Optional[str] = None,
    page: int = 1,
    db: Session = Depends(get_db),
    current_user=admin_user_dep
):
    limit = 15
    offset = (page - 1) * limit
    
    q = db.query(models.Order)
    if status:
        q = q.filter(models.Order.status == status)

    orders = q.order_by(models.Order.placed_at.desc()).offset(offset).limit(limit).all()
    
    res = []
    for o in orders:
        res.append({
            "id": o.id,
            "customer_name": o.user.name,
            "total": o.total,
            "status": o.status,
            "placed_at": o.placed_at.strftime("%Y-%m-%d %H:%M:%S")
        })
    return res

@router.get("/orders/{order_id}")
def admin_get_order_details(order_id: int, db: Session = Depends(get_db), current_user=admin_user_dep):
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    items_list = []
    for item in order.items:
        # Check if supplier assigned
        supplier_name = "Not Assigned"
        if item.supplier_id:
            supplier = db.query(models.Supplier).filter(models.Supplier.id == item.supplier_id).first()
            if supplier:
                 supplier_name = supplier.name

        items_list.append({
            "id": item.id,
            "product_id": item.product_id,
            "title": item.product.title if item.product else "Deleted Product",
            "qty": item.qty,
            "price_at_purchase": item.price_at_purchase,
            "supplier_id": item.supplier_id,
            "supplier_name": supplier_name,
            "tracking_id": item.tracking_id,
            "item_status": item.item_status
        })

    history_list = [{
        "status": h.status,
        "changed_at": h.changed_at.strftime("%Y-%m-%d %H:%M:%S"),
        "note": h.note
    } for h in order.history]

    return {
        "id": order.id,
        "customer_name": order.user.name,
        "status": order.status,
        "payment_method": order.payment_method,
        "payment_status": order.payment_status,
        "subtotal": order.subtotal,
        "discount_total": order.discount_total,
        "delivery_fee": order.delivery_fee,
        "total": order.total,
        "placed_at": order.placed_at.strftime("%Y-%m-%d %H:%M:%S"),
        "items": items_list,
        "history": history_list
    }

@router.post("/orders/{order_id}/route-to-supplier")
def admin_trigger_routing(order_id: int, db: Session = Depends(get_db), current_user=admin_user_dep):
    from ..services.fulfillment import route_order_to_supplier
    success = route_order_to_supplier(db, order_id)
    if not success:
         raise HTTPException(status_code=400, detail="Fulfillment gap: Some items have no active supplier assigned.")
    return {"message": "Order items routed to suppliers successfully."}

@router.patch("/orders/{order_id}/status")
def admin_update_order_status(
    order_id: int,
    req: OrderStatusUpdate,
    db: Session = Depends(get_db),
    current_user=admin_user_dep
):
    from ..services.fulfillment import update_order_status
    try:
        updated_order = update_order_status(
            db=db,
            order_id=order_id,
            new_status=req.status,
            tracking_id=req.tracking_id,
            note=req.note
        )
        return {"message": f"Order status updated to '{req.status}' successfully."}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# ==========================================
# 6. ANALYTICS QUERIES (Aggregate computations)
# ==========================================
@router.get("/analytics/overview")
def admin_get_analytics_overview(db: Session = Depends(get_db), current_user=admin_user_dep):
    # Time boundaries
    seven_days_ago = datetime.datetime.utcnow() - datetime.timedelta(days=7)
    fourteen_days_ago = datetime.datetime.utcnow() - datetime.timedelta(days=14)

    # 1. Best sellers (top 5 products by units sold in last 7 days)
    best_sellers_query = db.query(
        models.Product.title,
        func.sum(models.OrderItem.qty).label("units_sold")
    ).join(models.OrderItem, models.Product.id == models.OrderItem.product_id)\
     .join(models.Order, models.OrderItem.order_id == models.Order.id)\
     .filter(models.Order.placed_at >= seven_days_ago)\
     .filter(models.Order.status != "cancelled")\
     .group_by(models.Product.title)\
     .order_by(desc("units_sold"))\
     .limit(5).all()

    best_sellers = [{"title": r[0], "units_sold": r[1]} for r in best_sellers_query]

    # 2. Low Stock Warning (variants with stock_qty < 5)
    low_stock_query = db.query(
        models.Product.title,
        models.ProductVariant.color,
        models.ProductVariant.stock_qty
    ).join(models.ProductVariant, models.Product.id == models.ProductVariant.product_id)\
     .filter(models.ProductVariant.stock_qty < 5).all()

    low_stock = [{"title": f"{r[0]} ({r[1]})", "stock_qty": r[2]} for r in low_stock_query]

    # 3. 14 Days daily orders and revenue
    daily_revenue_query = db.query(
        func.strftime("%Y-%m-%d", models.Order.placed_at).label("day"),
        func.count(models.Order.id).label("order_count"),
        func.sum(models.Order.total).label("revenue")
    ).filter(models.Order.placed_at >= fourteen_days_ago)\
     .filter(models.Order.status != "cancelled")\
     .group_by("day")\
     .order_by("day").all()

    daily_orders_revenue = [{"date": r[0], "order_count": r[1], "revenue": r[2]} for r in daily_revenue_query]

    # 4. Unassigned products count
    mapped_ids = db.query(models.SupplierProduct.product_id).distinct()
    unassigned_count = db.query(models.Product).filter(
        models.Product.active == True,
        not_(models.Product.id.in_(mapped_ids))
    ).count()

    # 5. Cart Abandonment Rate
    # Rate = (distinct sessions in last 7 days with CartItem but NO matching Order) / (distinct sessions with CartItem)
    active_cart_sessions = db.query(models.CartItem.session_id).filter(
        models.CartItem.created_at >= seven_days_ago
    ).distinct().all()
    
    abandoned_count = 0
    total_sessions = len(active_cart_sessions)
    
    if total_sessions > 0:
         session_ids = [s[0] for s in active_cart_sessions]
         # Find sessions that placed an order in the last 7 days
         ordered_sessions_query = db.query(models.Session.session_token).join(
             models.Order, models.Session.user_id == models.Order.user_id
         ).filter(
             models.Session.session_token.in_(session_ids),
             models.Order.placed_at >= seven_days_ago
         ).distinct().all()
         
         ordered_sessions = [o[0] for o in ordered_sessions_query]
         abandoned_count = total_sessions - len(ordered_sessions)

    abandonment_rate = 0.0
    if total_sessions > 0:
        abandonment_rate = round((abandoned_count / total_sessions) * 100, 1)

    return {
        "best_sellers": best_sellers,
        "low_stock": low_stock,
        "daily_orders_revenue": daily_orders_revenue,
        "cart_abandonment_rate": abandonment_rate,
        "unassigned_products_count": unassigned_count
    }
