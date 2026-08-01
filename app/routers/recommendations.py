import json
from fastapi import APIRouter, Depends, Query, Request, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from ..database import get_db
from .. import models
from .auth import get_or_create_session_id, get_current_user

router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])

def get_product_image_and_stock(product):
    image_url = "/static/images/placeholder.jpg"
    in_stock = False
    
    if product.variants:
        in_stock = any(v.stock_qty > 0 for v in product.variants)
        for v in product.variants:
            if v.image_urls_json:
                try:
                    urls = json.loads(v.image_urls_json)
                    if urls and isinstance(urls, list) and len(urls) > 0:
                        image_url = urls[0]
                        break
                except Exception:
                    pass
    return image_url, in_stock

@router.post("/view")
def record_product_view(
    product_id: int,
    db: Session = Depends(get_db),
    user = Depends(get_current_user),
    session_id: str = Depends(get_or_create_session_id)
):
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    view = models.ProductView(
        user_id=user.id if user else None,
        session_id=session_id,
        product_id=product_id
    )
    db.add(view)
    db.commit()
    return {"status": "success"}

@router.get("/homepage")
def get_homepage_recommendations(
    db: Session = Depends(get_db),
    user = Depends(get_current_user),
    session_id: str = Depends(get_or_create_session_id)
):
    # Fetch Recently Viewed
    if user:
        view_query = db.query(models.ProductView).filter(
            (models.ProductView.user_id == user.id) | (models.ProductView.session_id == session_id)
        )
    else:
        view_query = db.query(models.ProductView).filter(models.ProductView.session_id == session_id)
    
    views = view_query.order_by(models.ProductView.viewed_at.desc()).limit(10).all()
    
    viewed_product_ids = []
    seen = set()
    for v in views:
        if v.product_id not in seen:
            seen.add(v.product_id)
            viewed_product_ids.append(v.product_id)

    recently_viewed = []
    if viewed_product_ids:
        products = db.query(models.Product).filter(models.Product.id.in_(viewed_product_ids)).all()
        product_map = {p.id: p for p in products}
        for pid in viewed_product_ids:
            if pid in product_map and product_map[pid].active:
                p = product_map[pid]
                image_url, _ = get_product_image_and_stock(p)
                recently_viewed.append({
                    "id": p.id,
                    "slug": p.slug,
                    "title": p.title,
                    "selling_price": p.selling_price,
                    "discount_percent": p.discount_percent,
                    "image_url": image_url
                })

    if not recently_viewed:
        new_arrivals = db.query(models.Product).filter(models.Product.active == True).join(models.ProductVariant).filter(models.ProductVariant.stock_qty > 0).distinct().order_by(models.Product.created_at.desc()).limit(4).all()
        for p in new_arrivals:
            image_url, _ = get_product_image_and_stock(p)
            recently_viewed.append({
                "id": p.id,
                "slug": p.slug,
                "title": p.title,
                "selling_price": p.selling_price,
                "discount_percent": p.discount_percent,
                "image_url": image_url
            })

    # Recommended ("Because you viewed X" / Category similarity)
    recommended = []
    if viewed_product_ids:
        viewed_products = db.query(models.Product).filter(models.Product.id.in_(viewed_product_ids)).all()
        category_ids = {p.category_id for p in viewed_products if p.category_id}
        
        if category_ids:
            similar_products = db.query(models.Product).filter(
                models.Product.active == True,
                models.Product.category_id.in_(list(category_ids)),
                ~models.Product.id.in_(viewed_product_ids)
            ).join(models.ProductVariant).filter(models.ProductVariant.stock_qty > 0).distinct().order_by(models.Product.rating_avg.desc()).limit(4).all()
            
            for p in similar_products:
                image_url, _ = get_product_image_and_stock(p)
                recommended.append({
                    "id": p.id,
                    "slug": p.slug,
                    "title": p.title,
                    "selling_price": p.selling_price,
                    "discount_percent": p.discount_percent,
                    "image_url": image_url
                })

    if not recommended:
        top_sellers = db.query(models.Product).filter(models.Product.active == True).join(models.ProductVariant).filter(models.ProductVariant.stock_qty > 0).distinct().order_by(models.Product.units_sold_7d.desc()).limit(4).all()
        for p in top_sellers:
            image_url, _ = get_product_image_and_stock(p)
            recommended.append({
                "id": p.id,
                "slug": p.slug,
                "title": p.title,
                "selling_price": p.selling_price,
                "discount_percent": p.discount_percent,
                "image_url": image_url
            })

    return {
        "recently_viewed": recently_viewed[:4],
        "recommended": recommended[:4]
    }

@router.get("/frequently-bought")
def get_frequently_bought_together(
    product_id: int,
    db: Session = Depends(get_db)
):
    sql = text("""
        SELECT item2.product_id, COUNT(*) as cnt
        FROM order_items item1
        JOIN order_items item2 ON item1.order_id = item2.order_id
        WHERE item1.product_id = :pid AND item2.product_id != :pid
        GROUP BY item2.product_id
        ORDER BY cnt DESC
        LIMIT 3
    """)
    results = db.execute(sql, {"pid": product_id}).fetchall()
    co_occur_ids = [row[0] for row in results]
    
    bundle_products = []
    if co_occur_ids:
        db_products = db.query(models.Product).filter(
            models.Product.id.in_(co_occur_ids),
            models.Product.active == True
        ).all()
        for p in db_products:
            image_url, _ = get_product_image_and_stock(p)
            bundle_products.append({
                "id": p.id,
                "title": p.title,
                "selling_price": p.selling_price,
                "image_url": image_url
            })

    # Fallback complementaries
    if not bundle_products:
        target_product = db.query(models.Product).filter(models.Product.id == product_id).first()
        if target_product:
            accessories_cat = db.query(models.Category).filter(models.Category.slug.like("%accessories%")).first()
            comp_query = db.query(models.Product).filter(models.Product.active == True, models.Product.id != product_id)
            if accessories_cat and target_product.category_id != accessories_cat.id:
                comp_query = comp_query.filter(models.Product.category_id == accessories_cat.id)
            else:
                if accessories_cat:
                    comp_query = comp_query.filter(models.Product.category_id != accessories_cat.id)
            
            fallback_items = comp_query.order_by(models.Product.units_sold_7d.desc()).limit(2).all()
            for p in fallback_items:
                image_url, _ = get_product_image_and_stock(p)
                bundle_products.append({
                    "id": p.id,
                    "title": p.title,
                    "selling_price": p.selling_price,
                    "image_url": image_url
                })

    return bundle_products
