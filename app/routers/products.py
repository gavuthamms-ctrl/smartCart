import json
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel, EmailStr
from ..database import get_db
from .. import models
from ..services import delivery, catalog_search
from ..services.recommendation import build_product_card

router = APIRouter(tags=["products"])

class NotifyMeRequest(BaseModel):
    email: EmailStr
    variant_id: int

@router.get("/api/products/{slug}")
def get_product_detail(
    slug: str,
    pincode: Optional[str] = None,
    db: Session = Depends(get_db)
):
    product = db.query(models.Product).filter(models.Product.title.like(slug.replace("-", " "))).first()
    if not product:
        # Fallback search by slug directly
        product = db.query(models.Product).filter(models.Product.title.like(f"%{slug}%")).first()
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")

    # Parse Specs JSON
    specs = []
    if product.specs_json:
        try:
            specs_dict = json.loads(product.specs_json)
            specs = [{"key": k, "value": v} for k, v in specs_dict.items()]
        except Exception:
            pass

    # Map Variants
    variants_list = []
    for v in product.variants:
        img_urls = []
        if v.image_urls_json:
            try:
                img_urls = json.loads(v.image_urls_json)
            except Exception:
                pass
        variants_list.append({
            "id": v.id,
            "color": v.color,
            "sku": v.sku,
            "stock_qty": v.stock_qty,
            "image_urls": img_urls,
            "is_in_stock": v.stock_qty > 0
        })

    # Map Reviews
    reviews_list = []
    for r in product.reviews:
        reviews_list.append({
            "id": r.id,
            "reviewer_name": r.user.name if r.user else "Anonymous",
            "rating": r.rating,
            "text": r.text,
            "photo_url": r.photo_url,
            "verified_purchase": r.verified_purchase,
            "created_at": r.created_at.strftime("%Y-%m-%d")
        })

    # Related Products (4 from same category, excluding current product and out-of-stock)
    related_items = []
    if product.category_id:
        related_products = db.query(models.Product).filter(
            models.Product.category_id == product.category_id,
            models.Product.id != product.id
        ).join(models.ProductVariant).filter(
            models.ProductVariant.stock_qty > 0
        ).distinct().limit(4).all()
        related_items = [build_product_card(p) for p in related_products]

    delivery_estimate = None
    if pincode:
        delivery_estimate = delivery.estimate_delivery(pincode, product.id)

    # Product detail response payload
    # Create descriptive slug if missing
    p_slug = product.title.lower().replace(" ", "-").replace("/", "-")
    
    first_img = "/static/images/placeholder.jpg"
    if len(variants_list) > 0 and len(variants_list[0]["image_urls"]) > 0:
        first_img = variants_list[0]["image_urls"][0]

    return {
        "id": product.id,
        "slug": p_slug,
        "title": product.title,
        "brand": product.brand,
        "category": {
            "name": product.category.name if product.category else "Electronics",
            "slug": product.category.slug if product.category else "electronics"
        },
        "description": product.description,
        "image": first_img,
        "specs": specs,
        "mrp": product.mrp,
        "selling_price": product.selling_price,
        "discount_percent": product.discount_percent,
        "rating_avg": product.rating_avg,
        "rating_count": product.rating_count,
        "variants": variants_list,
        "reviews": reviews_list,
        "related_products": related_items,
        "delivery_estimate": delivery_estimate
    }

@router.get("/api/products/{slug}/reviews")
def get_product_reviews(
    slug: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(5, ge=1),
    db: Session = Depends(get_db)
):
    product = db.query(models.Product).filter(models.Product.title.like(slug.replace("-", " "))).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    offset = (page - 1) * page_size
    reviews = db.query(models.Review).filter(models.Review.product_id == product.id).offset(offset).limit(page_size).all()
    
    return [{
        "id": r.id,
        "reviewer_name": r.user.name if r.user else "Anonymous",
        "rating": r.rating,
        "text": r.text,
        "photo_url": r.photo_url,
        "verified_purchase": r.verified_purchase,
        "created_at": r.created_at.strftime("%Y-%m-%d")
    } for r in reviews]

@router.post("/api/products/{id}/notify-me")
def post_stock_notification(
    id: int,
    req: NotifyMeRequest,
    db: Session = Depends(get_db)
):
    # Verify product variant exists
    variant = db.query(models.ProductVariant).filter(
        models.ProductVariant.id == req.variant_id,
        models.ProductVariant.product_id == id
    ).first()
    if not variant:
        raise HTTPException(status_code=404, detail="Product variant not found")

    # Check if notification already exists
    existing = db.query(models.StockNotification).filter(
        models.StockNotification.variant_id == req.variant_id,
        models.StockNotification.email == req.email
    ).first()
    
    if not existing:
        notif = models.StockNotification(
            product_id=id,
            variant_id=req.variant_id,
            email=req.email
        )
        db.add(notif)
        db.commit()

    return {"message": "Success! We will notify you when this variant is back in stock."}
