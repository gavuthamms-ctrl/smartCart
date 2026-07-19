import json
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from ..database import get_db
from .. import models
from ..routers.auth import get_or_create_session_id
from ..services.pricing import calculate_cart_totals

router = APIRouter(tags=["cart"])

class AddCartItemRequest(BaseModel):
    product_id: int
    variant_id: int
    qty: int

class UpdateCartItemRequest(BaseModel):
    qty: int

def get_session_and_user(session_token: str, db: Session):
    db_session = db.query(models.Session).filter(models.Session.session_token == session_token).first()
    if not db_session:
        raise HTTPException(status_code=400, detail="Invalid session context")
    return db_session, db_session.user_id

def get_active_cart_items(db: Session, db_session, user_id):
    if user_id:
        return db.query(models.CartItem).filter(models.CartItem.user_id == user_id).all()
    else:
        return db.query(models.CartItem).filter(models.CartItem.session_id == db_session.id).all()

def serialize_cart_response(cart_items, db: Session):
    serialized_items = []
    for item in cart_items:
        first_img = "/static/images/placeholder.jpg"
        if item.variant.image_urls_json:
            try:
                urls = json.loads(item.variant.image_urls_json)
                if urls and len(urls) > 0:
                    first_img = urls[0]
            except Exception:
                pass
        
        serialized_items.append({
            "id": item.id,
            "product_id": item.product_id,
            "variant_id": item.variant_id,
            "qty": item.qty,
            "title": item.product.title,
            "brand": item.product.brand,
            "color": item.variant.color,
            "sku": item.variant.sku,
            "image": first_img,
            "selling_price": item.product.selling_price,
            "mrp": item.product.mrp,
            "stock_qty": item.variant.stock_qty
        })
        
    totals = calculate_cart_totals(cart_items)
    
    return {
        "items": serialized_items,
        "summary": totals
    }

@router.get("/api/cart")
def get_cart(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    session_token: str = Depends(get_or_create_session_id)
):
    db_session, user_id = get_session_and_user(session_token, db)
    items = get_active_cart_items(db, db_session, user_id)
    return serialize_cart_response(items, db)

@router.post("/api/cart")
def add_to_cart(
    req: AddCartItemRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    session_token: str = Depends(get_or_create_session_id)
):
    db_session, user_id = get_session_and_user(session_token, db)

    # Re-validate stock qty
    variant = db.query(models.ProductVariant).filter(models.ProductVariant.id == req.variant_id).first()
    if not variant:
        raise HTTPException(status_code=404, detail="Variant not found")

    if variant.stock_qty <= 0:
        raise HTTPException(status_code=400, detail="Item is out of stock")

    # Find if item already in active cart
    query = db.query(models.CartItem).filter(
        models.CartItem.product_id == req.product_id,
        models.CartItem.variant_id == req.variant_id
    )
    if user_id:
        existing_item = query.filter(models.CartItem.user_id == user_id).first()
    else:
        existing_item = query.filter(models.CartItem.session_id == db_session.id).first()

    warning_msg = None
    target_qty = req.qty
    if existing_item:
        target_qty += existing_item.qty

    # Cap target qty to available stock limit
    if target_qty > variant.stock_qty:
        warning_msg = f"Only {variant.stock_qty} items are available in stock. Capped count."
        target_qty = variant.stock_qty

    if existing_item:
        existing_item.qty = target_qty
    else:
        new_item = models.CartItem(
            session_id=None if user_id else db_session.id,
            user_id=user_id,
            product_id=req.product_id,
            variant_id=req.variant_id,
            qty=target_qty
        )
        db.add(new_item)

    db.commit()

    # Re-query items to return full cart
    items = get_active_cart_items(db, db_session, user_id)
    res = serialize_cart_response(items, db)
    if warning_msg:
        res["warning"] = warning_msg

    return res

@router.patch("/api/cart/{item_id}")
def update_cart_item(
    item_id: int,
    req: UpdateCartItemRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    session_token: str = Depends(get_or_create_session_id)
):
    db_session, user_id = get_session_and_user(session_token, db)
    
    # Query Cart item
    item = db.query(models.CartItem).filter(models.CartItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Cart item not found")

    # Re-validate stock
    variant = db.query(models.ProductVariant).filter(models.ProductVariant.id == item.variant_id).first()
    if not variant:
        raise HTTPException(status_code=404, detail="Product variant not found")

    warning_msg = None
    target_qty = req.qty
    if target_qty > variant.stock_qty:
        warning_msg = f"Only {variant.stock_qty} items are available in stock. Capped count."
        target_qty = variant.stock_qty

    if target_qty <= 0:
        db.delete(item)
    else:
        item.qty = target_qty
    
    db.commit()

    items = get_active_cart_items(db, db_session, user_id)
    res = serialize_cart_response(items, db)
    if warning_msg:
        res["warning"] = warning_msg
    return res

@router.delete("/api/cart/{item_id}")
def delete_cart_item(
    item_id: int,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    session_token: str = Depends(get_or_create_session_id)
):
    db_session, user_id = get_session_and_user(session_token, db)
    
    item = db.query(models.CartItem).filter(models.CartItem.id == item_id).first()
    if item:
        db.delete(item)
        db.commit()

    items = get_active_cart_items(db, db_session, user_id)
    return serialize_cart_response(items, db)

@router.post("/api/cart/merge")
def merge_cart(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    session_token: str = Depends(get_or_create_session_id)
):
    db_session, user_id = get_session_and_user(session_token, db)
    if not user_id:
        # Cannot merge if user is not logged in
        raise HTTPException(status_code=400, detail="Cannot merge guest cart. No authenticated user session.")

    # Find guest session items (CartItem lines matching session_id but with user_id=None)
    guest_items = db.query(models.CartItem).filter(
        models.CartItem.session_id == db_session.id,
        models.CartItem.user_id.is_(None)
    ).all()

    for item in guest_items:
        # Re-validate variant stock
        variant = db.query(models.ProductVariant).filter(models.ProductVariant.id == item.variant_id).first()
        if not variant:
            db.delete(item)
            continue

        # Look if item already exists in the logged-in user's cart
        user_item = db.query(models.CartItem).filter(
            models.CartItem.user_id == user_id,
            models.CartItem.variant_id == item.variant_id
        ).first()

        if user_item:
            target_qty = user_item.qty + item.qty
            if target_qty > variant.stock_qty:
                target_qty = variant.stock_qty
            user_item.qty = target_qty
            db.delete(item) # delete the guest cart item row
        else:
            item.user_id = user_id
            item.session_id = None # move to user

    db.commit()

    items = get_active_cart_items(db, db_session, user_id)
    return serialize_cart_response(items, db)
