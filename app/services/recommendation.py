import datetime
import json
from sqlalchemy import func
from sqlalchemy.orm import Session
from .. import models, schemas

# Helper to filter products that have at least one variant in stock
def get_in_stock_products_query(db: Session):
    return db.query(models.Product).filter(models.Product.active == True).join(models.ProductVariant).filter(models.ProductVariant.stock_qty > 0).distinct()

# Helper to construct ProductCard from Product model
def build_product_card(product: models.Product, seconds_remaining: int = None, social_proof_label: str = None) -> schemas.ProductCard:
    # Extract first image of first variant
    first_image = "/static/images/placeholder.jpg"
    if product.variants:
        try:
            urls = json.loads(product.variants[0].image_urls_json)
            if urls and len(urls) > 0:
                if isinstance(urls[0], dict) and "url" in urls[0]:
                    first_image = urls[0]["url"]
                else:
                    first_image = urls[0]
        except Exception:
            pass

    # Check if in stock
    is_in_stock = any(v.stock_qty > 0 for v in product.variants)

    # Slug helper
    slug = product.slug or product.title.lower().replace(" ", "-").replace("/", "-")

    return schemas.ProductCard(
        id=product.id,
        slug=slug,
        title=product.title,
        image=first_image,
        mrp=product.mrp,
        selling_price=product.selling_price,
        discount_percent=product.discount_percent,
        rating_avg=product.rating_avg,
        rating_count=product.rating_count,
        is_in_stock=is_in_stock,
        seconds_remaining=seconds_remaining,
        social_proof_label=social_proof_label
    )

def get_hero_slides(db: Session):
    return db.query(models.HomepageSlide).filter(
        models.HomepageSlide.type == "hero",
        models.HomepageSlide.active == True
    ).order_by(models.HomepageSlide.sort_order.asc()).all()

def get_feature_slide(db: Session):
    return db.query(models.HomepageSlide).filter(
        models.HomepageSlide.type == "feature",
        models.HomepageSlide.active == True
    ).order_by(models.HomepageSlide.sort_order.desc()).first()

def get_deal_of_the_day(db: Session, limit: int = 8):
    now = datetime.datetime.utcnow()
    # If a deal has expired, dynamically extend it so the countdown timer remains active
    expired_deals = db.query(models.Product).filter(
        models.Product.is_deal == True,
        models.Product.deal_end_time <= now
    ).all()
    if expired_deals:
        for deal in expired_deals:
            deal.deal_end_time = now + datetime.timedelta(hours=6)
        db.commit()

    deals = get_in_stock_products_query(db).filter(
        models.Product.is_deal == True,
        models.Product.deal_end_time > now
    ).order_by(models.Product.discount_percent.desc()).limit(limit).all()

    result = []
    for d in deals:
        seconds = int((d.deal_end_time - now).total_seconds())
        result.append(build_product_card(d, seconds_remaining=max(0, seconds)))
    return result


def get_trending_now(db: Session, limit: int = 8):
    products = get_in_stock_products_query(db).order_by(
        models.Product.units_sold_7d.desc()
    ).limit(limit).all()

    result = []
    for p in products:
        # Compute social proof label based on units sold
        sold = p.units_sold_7d
        label = None
        if sold >= 500:
            label = "500+ bought this week"
        elif sold >= 200:
            label = "200+ bought this week"
        elif sold >= 100:
            label = "100+ bought this week"
        elif sold >= 50:
            label = "50+ bought this week"
            
        result.append(build_product_card(p, social_proof_label=label))
    return result

def get_top_picks(db: Session, user_id: int = None, limit: int = 8):
    # Fallback/default logic: order by rating_avg * rating_count (popularity index)
    products = get_in_stock_products_query(db).order_by(
        (models.Product.rating_avg * models.Product.rating_count).desc()
    ).limit(limit).all()
    
    return [build_product_card(p) for p in products]

def get_trust_reviews(db: Session, limit: int = 6):
    reviews = db.query(models.Review).filter(
        models.Review.rating >= 4,
        models.Review.photo_url != None
    ).order_by(models.Review.created_at.desc()).limit(limit).all()

    result = []
    for r in reviews:
        reviewer_name = r.user.name if r.user else "Verified Customer"
        product_title = r.product.title if r.product else "Electronics Item"
        result.append(schemas.ReviewCard(
            id=r.id,
            rating=r.rating,
            text=r.text,
            photo_url=r.photo_url,
            verified_purchase=r.verified_purchase,
            reviewer_name=reviewer_name,
            product_title=product_title
        ))
    return result
