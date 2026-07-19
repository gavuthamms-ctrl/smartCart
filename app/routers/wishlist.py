import json
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from ..database import get_db
from .. import models
from ..routers.auth import get_current_user
from ..services.recommendation import build_product_card

router = APIRouter(tags=["wishlist"])

class WishlistRequest(BaseModel):
    product_id: int

@router.get("/api/wishlist")
def get_wishlist(
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401, detail="Please log in to view your wishlist.")

    wishlist_items = db.query(models.WishlistItem).filter(models.WishlistItem.user_id == user.id).all()
    
    items = []
    for item in wishlist_items:
        card = build_product_card(item.product)
        items.append(card)

    return items

@router.post("/api/wishlist")
def add_to_wishlist(
    req: WishlistRequest,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401, detail="Please log in to add items to your wishlist.")

    # Check product exists
    product = db.query(models.Product).filter(models.Product.id == req.product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Check if already wishlisted
    existing = db.query(models.WishlistItem).filter(
        models.WishlistItem.user_id == user.id,
        models.WishlistItem.product_id == req.product_id
    ).first()

    if not existing:
        item = models.WishlistItem(
            user_id=user.id,
            product_id=req.product_id
        )
        db.add(item)
        db.commit()

    return {"message": "Product successfully added to your wishlist."}

@router.delete("/api/wishlist/{product_id}")
def remove_from_wishlist(
    product_id: int,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401, detail="Please log in to edit your wishlist.")

    item = db.query(models.WishlistItem).filter(
        models.WishlistItem.user_id == user.id,
        models.WishlistItem.product_id == product_id
    ).first()

    if item:
        db.delete(item)
        db.commit()

    return {"message": "Product successfully removed from your wishlist."}
