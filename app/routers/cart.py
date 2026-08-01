import json
import datetime
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from ..database import get_db
from .. import models
from ..routers.auth import get_or_create_session_id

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

def get_or_create_cart(db: Session, session_token: str, user_id: Optional[int]) -> models.Cart:
    if user_id:
        cart = db.query(models.Cart).filter(models.Cart.user_id == user_id).first()
        if not cart:
            cart = models.Cart(user_id=user_id, session_id=session_token)
            db.add(cart)
            db.commit()
            db.refresh(cart)
        return cart
    else:
        cart = db.query(models.Cart).filter(models.Cart.session_id == session_token).first()
        if not cart:
            cart = models.Cart(user_id=None, session_id=session_token)
            db.add(cart)
            db.commit()
            db.refresh(cart)
        return cart

def get_product_current_price_and_offer(db: Session, product_id: int):
    now = datetime.datetime.utcnow()
    # Check flash sale
    flash_sale = db.query(models.FlashSale).filter(
        models.FlashSale.product_id == product_id,
        models.FlashSale.starts_at <= now,
        models.FlashSale.expires_at >= now,
        models.FlashSale.remaining_stock > 0
    ).first()
    
    # Get offer
    offer = db.query(models.Offer).filter(models.Offer.product_id == product_id).first()
    
    if flash_sale:
        return flash_sale.flash_price, offer, True
    return (offer.price if offer else 0.0), offer, False

def serialize_cart_response(cart: models.Cart, db: Session):
    serialized_items = []
    has_price_change = False
    
    # Re-validate all items
    for item in cart.items:
        first_img = "/static/images/placeholder.jpg"
        if item.variant.image_urls_json:
            try:
                urls = json.loads(item.variant.image_urls_json)
                if urls and len(urls) > 0:
                    first_img = urls[0]
            except Exception:
                pass
        
        current_price, offer, is_flash = get_product_current_price_and_offer(db, item.product_id)
        price_changed = abs(current_price - item.price_at_add_time) > 0.01
        if price_changed:
            has_price_change = True
            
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
            "selling_price": current_price,
            "price_at_add_time": item.price_at_add_time,
            "price_changed": price_changed,
            "is_flash": is_flash,
            "mrp": item.product.mrp,
            "stock_qty": item.variant.stock_qty
        })
        
    # Calculate summary
    subtotal = sum(x["selling_price"] * x["qty"] for x in serialized_items)
    mrp_total = sum(x["mrp"] * x["qty"] for x in serialized_items)
    discount = mrp_total - subtotal
    shipping = 0.0 if subtotal > 500.0 or subtotal == 0 else 99.0
    total = subtotal + shipping
    
    return {
        "items": serialized_items,
        "summary": {
            "mrp_total": mrp_total,
            "discount": discount,
            "subtotal": subtotal,
            "shipping": shipping,
            "total": total,
            "has_price_change": has_price_change
        }
    }

@router.get("/api/cart")
def get_cart(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    session_token: str = Depends(get_or_create_session_id)
):
    db_session, user_id = get_session_and_user(session_token, db)
    cart = get_or_create_cart(db, session_token, user_id)
    return serialize_cart_response(cart, db)

@router.post("/api/cart")
def add_to_cart(
    req: AddCartItemRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    session_token: str = Depends(get_or_create_session_id)
):
    db_session, user_id = get_session_and_user(session_token, db)
    cart = get_or_create_cart(db, session_token, user_id)

    # Re-validate variant stock
    variant = db.query(models.ProductVariant).filter(models.ProductVariant.id == req.variant_id).first()
    if not variant:
        raise HTTPException(status_code=404, detail="Variant not found")

    if variant.stock_qty <= 0:
        raise HTTPException(status_code=400, detail="Item is out of stock")

    current_price, offer, is_flash = get_product_current_price_and_offer(db, req.product_id)
    if not offer:
        raise HTTPException(status_code=400, detail="No active offer for this product")

    # Anti-hoarding check for flash sale limits
    if is_flash:
        now = datetime.datetime.utcnow()
        flash_sale = db.query(models.FlashSale).filter(
            models.FlashSale.product_id == req.product_id,
            models.FlashSale.starts_at <= now,
            models.FlashSale.expires_at >= now
        ).first()
        if flash_sale:
            # Check cart limit
            existing_qty = sum(item.qty for item in cart.items if item.product_id == req.product_id)
            if existing_qty + req.qty > flash_sale.per_user_limit:
                raise HTTPException(status_code=400, detail=f"Flash sale limit exceeded. Max {flash_sale.per_user_limit} units allowed per user.")

    # Find if item already in active cart
    existing_item = db.query(models.CartItem).filter(
        models.CartItem.cart_id == cart.id,
        models.CartItem.product_id == req.product_id,
        models.CartItem.variant_id == req.variant_id
    ).first()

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
        existing_item.price_at_add_time = current_price
    else:
        new_item = models.CartItem(
            cart_id=cart.id,
            product_id=req.product_id,
            offer_id=offer.id,
            variant_id=req.variant_id,
            qty=target_qty,
            price_at_add_time=current_price
        )
        db.add(new_item)

    db.commit()
    db.refresh(cart)

    res = serialize_cart_response(cart, db)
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
    cart = get_or_create_cart(db, session_token, user_id)
    
    # Query Cart item
    item = db.query(models.CartItem).filter(models.CartItem.id == item_id, models.CartItem.cart_id == cart.id).first()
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
    db.refresh(cart)

    res = serialize_cart_response(cart, db)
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
    cart = get_or_create_cart(db, session_token, user_id)
    
    item = db.query(models.CartItem).filter(models.CartItem.id == item_id, models.CartItem.cart_id == cart.id).first()
    if item:
        db.delete(item)
        db.commit()

    db.refresh(cart)
    return serialize_cart_response(cart, db)

@router.post("/api/cart/merge")
def merge_cart(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    session_token: str = Depends(get_or_create_session_id)
):
    db_session, user_id = get_session_and_user(session_token, db)
    if not user_id:
        raise HTTPException(status_code=400, detail="Cannot merge guest cart. No authenticated user session.")

    guest_cart = db.query(models.Cart).filter(
        models.Cart.session_id == session_token,
        models.Cart.user_id.is_(None)
    ).first()

    user_cart = get_or_create_cart(db, session_token, user_id)

    if guest_cart:
        for item in guest_cart.items:
            # Re-validate variant stock
            variant = db.query(models.ProductVariant).filter(models.ProductVariant.id == item.variant_id).first()
            if not variant:
                continue

            # Look if item already exists in user's cart
            user_item = db.query(models.CartItem).filter(
                models.CartItem.cart_id == user_cart.id,
                models.CartItem.variant_id == item.variant_id
            ).first()

            if user_item:
                target_qty = user_item.qty + item.qty
                if target_qty > variant.stock_qty:
                    target_qty = variant.stock_qty
                user_item.qty = target_qty
            else:
                new_item = models.CartItem(
                    cart_id=user_cart.id,
                    product_id=item.product_id,
                    offer_id=item.offer_id,
                    variant_id=item.variant_id,
                    qty=item.qty,
                    price_at_add_time=item.price_at_add_time
                )
                db.add(new_item)
        
        # Delete guest cart after merge
        db.delete(guest_cart)
        db.commit()

    db.refresh(user_cart)
    return serialize_cart_response(user_cart, db)
