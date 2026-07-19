from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from ..database import get_db
from ..services import catalog_search

# We define the prefix at the router level, but we can also use root paths since some routes match /api/products directly
router = APIRouter(tags=["catalog"])

@router.get("/api/products")
def get_products(
    category: Optional[str] = None,
    price_min: Optional[int] = None,
    price_max: Optional[int] = None,
    brand: Optional[List[str]] = Query(None),
    rating_min: Optional[int] = None,
    color: Optional[List[str]] = Query(None),
    discount_min: Optional[int] = None,
    sort: Optional[str] = "popularity",
    page: int = Query(1, ge=1),
    page_size: int = Query(16, ge=1),
    q: Optional[str] = None,
    db: Session = Depends(get_db)
):
    # Construct filters dict
    filters = {}
    if category:
        filters["category"] = category
    if price_min is not None:
        filters["price_min"] = price_min
    if price_max is not None:
        filters["price_max"] = price_max
    if brand:
        filters["brand"] = brand
    if rating_min is not None:
        filters["rating_min"] = rating_min
    if color:
        filters["color"] = color
    if discount_min is not None:
        filters["discount_min"] = discount_min
    if q:
        filters["q"] = q

    return catalog_search.search_products(db, filters, sort, page, page_size)

@router.get("/api/search/suggest")
def get_search_suggestions(q: str = Query(""), db: Session = Depends(get_db)):
    return catalog_search.get_suggestions(db, q)

@router.get("/api/categories/{slug}/products")
def get_category_products(
    slug: str,
    sort: Optional[str] = "popularity",
    page: int = Query(1, ge=1),
    page_size: int = Query(16, ge=1),
    db: Session = Depends(get_db)
):
    filters = {"category": slug}
    return catalog_search.search_products(db, filters, sort, page, page_size)
