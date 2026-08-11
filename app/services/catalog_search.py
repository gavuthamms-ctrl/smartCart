import json
from sqlalchemy import func, or_, and_
from sqlalchemy.orm import Session
from .. import models
from .recommendation import build_product_card

def get_base_search_query(db: Session, include_out_of_stock: bool = False):
    query = db.query(models.Product).filter(models.Product.active == True)
    if not include_out_of_stock:
        query = query.join(models.ProductVariant).filter(models.ProductVariant.stock_qty > 0).distinct()
    return query

def apply_catalog_filters(db: Session, query, filters: dict, exclude_facet: str = None):
    """
    Applies filters to the query.
    Allows excluding a specific filter group to compute correct multi-select facet counts.
    """
    # 1. Category Filter
    if "category" in filters and filters["category"] and exclude_facet != "category":
        # Find category and its children to filter recursively
        cat = db.query(models.Category).filter(models.Category.slug == filters["category"]).first()
        if cat:
            cat_ids = [cat.id]
            # Include child categories if it's a parent
            children = db.query(models.Category).filter(models.Category.parent_id == cat.id).all()
            cat_ids.extend([c.id for c in children])
            query = query.filter(models.Product.category_id.in_(cat_ids))

    # 2. Search Text Query (q)
    if "q" in filters and filters["q"] and exclude_facet != "q":
        search_term = f"%{filters['q'].strip().lower()}%"
        # Match against Title, Brand, Category Name
        query = query.join(models.Category, models.Product.category_id == models.Category.id, isouter=True).filter(
            or_(
                func.lower(models.Product.title).like(search_term),
                func.lower(models.Product.brand).like(search_term),
                func.lower(models.Category.name).like(search_term)
            )
        )

    # 3. Price Filters
    if "price_min" in filters and filters["price_min"] is not None and exclude_facet != "price":
        query = query.filter(models.Product.selling_price >= filters["price_min"])
    if "price_max" in filters and filters["price_max"] is not None and exclude_facet != "price":
        query = query.filter(models.Product.selling_price <= filters["price_max"])

    # 4. Brand Filter (OR within group, list check)
    if "brand" in filters and filters["brand"] and exclude_facet != "brand":
        query = query.filter(models.Product.brand.in_(filters["brand"]))

    # 5. Rating Filter
    if "rating_min" in filters and filters["rating_min"] is not None and exclude_facet != "rating":
        query = query.filter(models.Product.rating_avg >= filters["rating_min"])

    # 6. Discount Filter
    if "discount_min" in filters and filters["discount_min"] is not None and exclude_facet != "discount":
        query = query.filter(models.Product.discount_percent >= filters["discount_min"])

    # 7. Color Filter (requires checking ProductVariant.color OR within group)
    if "color" in filters and filters["color"] and exclude_facet != "color":
        # Check if already joined with ProductVariant, if not, join
        # SQLite search color uses IN clause on ProductVariant
        query = query.filter(models.Product.variants.any(models.ProductVariant.color.in_(filters["color"])))

    return query

def search_products(db: Session, filters: dict, sort: str, page: int, page_size: int):
    # Determine stock constraint
    include_out_of_stock = filters.get("include_out_of_stock", False)
    
    # 1. Base Query
    base_query = get_base_search_query(db, include_out_of_stock)
    
    # 2. Apply Filters
    filtered_query = apply_catalog_filters(db, base_query, filters)
    
    # 3. Count Total matching products
    total_count = filtered_query.count()

    # 4. Apply Sorting
    if sort == "price_low_high":
        filtered_query = filtered_query.order_by(models.Product.selling_price.asc())
    elif sort == "price_high_low":
        filtered_query = filtered_query.order_by(models.Product.selling_price.desc())
    elif sort == "newest":
        filtered_query = filtered_query.order_by(models.Product.created_at.desc())
    elif sort == "rating":
        filtered_query = filtered_query.order_by(models.Product.rating_avg.desc())
    elif sort == "popularity":
        filtered_query = filtered_query.order_by(models.Product.units_sold_7d.desc())
    elif sort == "relevance" and filters.get("q"):
        # Relevance: simple sort by matches where exact starts-with prefix comes first
        search_q = filters["q"].strip().lower()
        filtered_query = filtered_query.order_by(
            models.Product.title.like(f"{search_q}%").desc(),
            models.Product.title.desc()
        )
    else:
        # Default sorting
        filtered_query = filtered_query.order_by(models.Product.units_sold_7d.desc())

    # 5. Paginate items
    offset = (page - 1) * page_size
    products = filtered_query.offset(offset).limit(page_size).all()
    items = [build_product_card(p) for p in products]
    has_more = offset + len(products) < total_count

    # 6. Calculate Live Facets (Multi-select facets query logic)
    facets = {
        "brand": get_brand_facets(db, filters, include_out_of_stock),
        "color": get_color_facets(db, filters, include_out_of_stock),
        "rating": get_rating_facets(db, filters, include_out_of_stock)
    }

    return {
        "items": items,
        "facets": facets,
        "total_count": total_count,
        "page": page,
        "has_more": has_more
    }

def get_brand_facets(db: Session, filters: dict, include_out_of_stock: bool):
    # Exclude brand filter to count available brands under current active filters
    query = get_base_search_query(db, include_out_of_stock)
    query = apply_catalog_filters(db, query, filters, exclude_facet="brand")
    
    # Run in-memory evaluation of matching IDs
    matching_ids = [r[0] for r in query.with_entities(models.Product.id).all()]
    if not matching_ids:
        return []
        
    counts = db.query(models.Product.brand, func.count(models.Product.id)).filter(
        models.Product.id.in_(matching_ids)
    ).group_by(models.Product.brand).all()
    
    return [{"value": brand, "count": count} for brand, count in counts if brand]

def get_color_facets(db: Session, filters: dict, include_out_of_stock: bool):
    # Exclude color filter to count available colors under current active filters
    query = get_base_search_query(db, include_out_of_stock)
    query = apply_catalog_filters(db, query, filters, exclude_facet="color")
    
    matching_ids = [r[0] for r in query.with_entities(models.Product.id).all()]
    if not matching_ids:
        return []
        
    counts = db.query(models.ProductVariant.color, func.count(models.ProductVariant.id)).filter(
        models.ProductVariant.product_id.in_(matching_ids)
    ).group_by(models.ProductVariant.color).all()
    
    return [{"value": color, "count": count} for color, count in counts if color]

def get_rating_facets(db: Session, filters: dict, include_out_of_stock: bool):
    # Exclude rating filter to count available ratings under current active filters
    query = get_base_search_query(db, include_out_of_stock)
    query = apply_catalog_filters(db, query, filters, exclude_facet="rating")
    
    matching_ids = [r[0] for r in query.with_entities(models.Product.id).all()]
    if not matching_ids:
        return [
            {"value": "4", "count": 0},
            {"value": "3", "count": 0},
            {"value": "2", "count": 0}
        ]
        
    # Categories: 4 stars & up, 3 stars & up, 2 stars & up
    r4 = db.query(func.count(models.Product.id)).filter(models.Product.id.in_(matching_ids), models.Product.rating_avg >= 4.0).scalar()
    r3 = db.query(func.count(models.Product.id)).filter(models.Product.id.in_(matching_ids), models.Product.rating_avg >= 3.0).scalar()
    r2 = db.query(func.count(models.Product.id)).filter(models.Product.id.in_(matching_ids), models.Product.rating_avg >= 2.0).scalar()

    return [
        {"value": "4", "count": r4 or 0},
        {"value": "3", "count": r3 or 0},
        {"value": "2", "count": r2 or 0}
    ]


def get_suggestions(db: Session, q: str):
    if not q or len(q.strip()) < 1:
        return {"products": [], "categories": []}
        
    search_term = f"%{q.strip().lower()}%"
    
    # Search Categories (Top 3)
    categories = db.query(models.Category).filter(
        func.lower(models.Category.name).like(search_term)
    ).limit(3).all()
    
    # Search Products (Top 5)
    products = db.query(models.Product).join(models.ProductVariant).filter(
        models.ProductVariant.stock_qty > 0,
        or_(
            func.lower(models.Product.title).like(search_term),
            func.lower(models.Product.brand).like(search_term)
        )
    ).distinct().limit(5).all()

    # Map output response
    category_suggestions = [{"name": c.name, "slug": c.slug} for c in categories]
    product_suggestions = []
    
    for p in products:
        first_img = "/static/images/placeholder.jpg"
        if p.variants:
            try:
                urls = json.loads(p.variants[0].image_urls_json)
                if urls and len(urls) > 0:
                    if isinstance(urls[0], dict) and "url" in urls[0]:
                        first_img = urls[0]["url"]
                    else:
                        first_img = urls[0]
            except Exception:
                pass
        slug = p.slug or p.title.lower().replace(" ", "-").replace("/", "-")
        product_suggestions.append({
            "id": p.id,
            "title": p.title,
            "thumbnail": first_img,
            "slug": slug
        })

    return {
        "products": product_suggestions,
        "categories": category_suggestions
    }
