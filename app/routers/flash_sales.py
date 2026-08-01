import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from ..database import get_db
from .. import models
from .auth import get_current_user

router = APIRouter(prefix="/api/flash-sales", tags=["flash-sales"])

class CreateFlashSaleRequest(BaseModel):
    product_id: int
    flash_price: float
    allocated_stock: int
    per_user_limit: int = 1
    starts_at: datetime.datetime
    expires_at: datetime.datetime

@router.get("/active")
def get_active_flash_sales(db: Session = Depends(get_db)):
    now = datetime.datetime.utcnow()
    sales = db.query(models.FlashSale).filter(
        models.FlashSale.starts_at <= now,
        models.FlashSale.expires_at >= now
    ).all()
    
    res = []
    for s in sales:
        res.append({
            "id": s.id,
            "product_id": s.product_id,
            "flash_price": s.flash_price,
            "allocated_stock": s.allocated_stock,
            "remaining_stock": s.remaining_stock,
            "per_user_limit": s.per_user_limit,
            "starts_at": s.starts_at,
            "expires_at": s.expires_at,
            "is_sold_out": s.remaining_stock <= 0
        })
    return res

@router.post("/create")
def create_flash_sale(
    req: CreateFlashSaleRequest,
    db: Session = Depends(get_db)
):
    product = db.query(models.Product).filter(models.Product.id == req.product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    new_sale = models.FlashSale(
        product_id=req.product_id,
        flash_price=req.flash_price,
        allocated_stock=req.allocated_stock,
        remaining_stock=req.allocated_stock,
        per_user_limit=req.per_user_limit,
        starts_at=req.starts_at,
        expires_at=req.expires_at
    )
    db.add(new_sale)
    db.commit()
    db.refresh(new_sale)
    return {"status": "created", "flash_sale_id": new_sale.id}
