import re
import json
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session
from ..database import get_db
from .. import models
from .auth import get_or_create_session_id, get_current_user

router = APIRouter(prefix="/api/search", tags=["search"])

SYNONYMS = {
    "earphone": ["earbud", "buds", "tws", "wireless", "audio"],
    "earphones": ["earbuds", "buds", "tws", "wireless", "audio"],
    "earbud": ["earphone", "buds", "tws", "wireless", "audio"],
    "earbuds": ["earphone", "buds", "tws", "wireless", "audio"],
    "buds": ["earbud", "earphone", "tws", "wireless", "audio"],
    "tws": ["earbud", "earphone", "buds", "wireless", "audio"],
    "smartwatch": ["smart watch", "watch", "wearable"],
    "smart watch": ["smartwatch", "watch", "wearable"],
    "watch": ["smartwatch", "smart watch", "wearable"],
}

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

def parse_price_intent(query_text: str):
    pattern = r'(?:under|below|less\s+than|below|underneath|<)\s*(?:rs\.?|inr|₹)?\s*(\d+)'
    match = re.search(pattern, query_text, re.IGNORECASE)
    if match:
        price_limit = int(match.group(1))
        clean_query = re.sub(pattern, '', query_text, flags=re.IGNORECASE).strip()
        return clean_query, price_limit
    return query_text, None

def get_expanded_terms(query_text: str):
    words = query_text.lower().split()
    expanded = set(words)
    for w in words:
        if w in SYNONYMS:
            expanded.update(SYNONYMS[w])
    return expanded

def compute_trigram_similarity(s1, s2):
    if not s1 or not s2:
        return 0.0
    s1, s2 = str(s1).lower(), str(s2).lower()
    def get_trigrams(s):
        s_padded = f"  {s}  "
        return {s_padded[i:i+3] for i in range(len(s_padded) - 2)}
    t1 = get_trigrams(s1)
    t2 = get_trigrams(s2)
    union_len = len(t1.union(t2))
    if union_len == 0:
        return 0.0
    return len(t1.intersection(t2)) / union_len

@router.get("")
def search_products(
    q: str = Query("", description="Search query string"),
    brand: str = Query(None),
    price_min: int = Query(None),
    price_max: int = Query(None),
    color: str = Query(None),
    sort: str = Query("relevance"),
    db: Session = Depends(get_db),
    user = Depends(get_current_user),
    session_id: str = Depends(get_or_create_session_id)
):
    clean_query, parsed_price_max = parse_price_intent(q)
    effective_price_max = price_max if price_max is not None else parsed_price_max

    query = db.query(models.Product).filter(models.Product.active == True)
    
    if brand:
        brand_list = [b.strip() for b in brand.split(",") if b.strip()]
        if brand_list:
            query = query.filter(models.Product.brand.in_(brand_list))

    products = query.all()
    expanded_terms = get_expanded_terms(clean_query) if clean_query else set()
    scored_products = []

    for p in products:
        if color:
            color_lower = color.lower()
            specs = p.specs_json or ""
            if color_lower not in specs.lower() and color_lower not in p.title.lower():
                continue

        if price_min is not None and p.selling_price < price_min:
            continue
        if effective_price_max is not None and p.selling_price > effective_price_max:
            continue

        match_score = 0.0
        if clean_query:
            title_score = compute_trigram_similarity(clean_query, p.title)
            brand_score = compute_trigram_similarity(clean_query, p.brand)
            category_score = 0.0
            if p.category:
                category_score = compute_trigram_similarity(clean_query, p.category.name)

            term_matches = sum(1 for term in expanded_terms if term in p.title.lower() or term in p.brand.lower() or (p.category and term in p.category.name.lower()))
            synonym_bonus = min(0.3, term_matches * 0.1)
            match_score = max(title_score * 0.7 + brand_score * 0.2 + category_score * 0.1, synonym_bonus)
            
            if match_score < 0.15:
                continue
        else:
            match_score = 1.0

        image_url, has_stock = get_product_image_and_stock(p)
        in_stock_bonus = 0.1 if has_stock else -0.3
        total_score = match_score + in_stock_bonus + (p.units_sold_7d * 0.001)
        scored_products.append((p, total_score))

    if sort == "relevance":
        scored_products.sort(key=lambda item: item[1], reverse=True)
    elif sort == "price_low":
        scored_products.sort(key=lambda item: item[0].selling_price)
    elif sort == "price_high":
        scored_products.sort(key=lambda item: item[0].selling_price, reverse=True)
    elif sort == "popularity":
        scored_products.sort(key=lambda item: item[0].units_sold_7d, reverse=True)

    results = []
    for p, score in scored_products:
        image_url, has_stock = get_product_image_and_stock(p)
        results.append({
            "id": p.id,
            "title": p.title,
            "brand": p.brand,
            "mrp": p.mrp,
            "selling_price": p.selling_price,
            "discount_percent": p.discount_percent,
            "rating_avg": p.rating_avg,
            "rating_count": p.rating_count,
            "image_url": image_url,
            "in_stock": has_stock,
            "score": score
        })

    log_entry = models.SearchQuery(
        user_id=user.id if user else None,
        session_id=session_id,
        query_text=q,
        result_count=len(results)
    )
    db.add(log_entry)
    db.commit()

    return results

@router.get("/suggestions")
def search_suggestions(
    q: str = Query("", description="Autocomplete prefix query"),
    db: Session = Depends(get_db)
):
    if not q or len(q.strip()) < 2:
        return {"products": [], "categories": [], "brands": []}

    q_clean = q.strip().lower()
    all_products = db.query(models.Product).filter(models.Product.active == True).all()
    
    matching_products = []
    matching_brands = set()
    matching_categories = set()

    for p in all_products:
        title_score = compute_trigram_similarity(q_clean, p.title)
        brand_score = compute_trigram_similarity(q_clean, p.brand)
        category_score = 0.0
        if p.category:
            category_score = compute_trigram_similarity(q_clean, p.category.name)

        max_score = max(title_score, brand_score, category_score)

        if max_score > 0.15:
            image_url, _ = get_product_image_and_stock(p)
            matching_products.append({
                "id": p.id,
                "title": p.title,
                "selling_price": p.selling_price,
                "image_url": image_url,
                "score": max_score
            })
            if q_clean in p.brand.lower():
                matching_brands.add(p.brand)
            if p.category and q_clean in p.category.name.lower():
                matching_categories.add(p.category.name)

    matching_products.sort(key=lambda x: x["score"], reverse=True)

    if not matching_products and not matching_brands and not matching_categories:
        popular_products = db.query(models.Product).filter(models.Product.active == True).order_by(models.Product.units_sold_7d.desc()).limit(3).all()
        fallback_products = []
        for p in popular_products:
            image_url, _ = get_product_image_and_stock(p)
            fallback_products.append({
                "id": p.id,
                "title": p.title,
                "selling_price": p.selling_price,
                "image_url": image_url,
                "score": 0.0
            })
        return {
            "products": fallback_products,
            "categories": ["Earbuds", "Smartwatches"],
            "brands": ["Aura", "Titan"],
            "is_fallback": True
        }

    return {
        "products": matching_products[:5],
        "categories": list(matching_categories)[:3],
        "brands": list(matching_brands)[:3],
        "is_fallback": False
    }
