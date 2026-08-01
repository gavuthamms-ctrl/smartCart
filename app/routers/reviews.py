import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from ..database import get_db
from .. import models
from .auth import get_current_user, require_roles

router = APIRouter(tags=["reviews"])

class CreateReviewInput(BaseModel):
    product_id: int
    rating: int # 1-5
    text: str
    photo_url: Optional[str] = None

class FlagReviewInput(BaseModel):
    reason: str

class SellerResponseInput(BaseModel):
    response_text: str

@router.post("/api/reviews")
def submit_product_review(
    req: CreateReviewInput,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401, detail="Please log in to submit a review.")

    # Check verified purchase status
    # Query delivered orders containing this product
    delivered_order_item = db.query(models.OrderItem).join(models.Order).filter(
        models.Order.user_id == user.id,
        models.Order.status == "delivered",
        models.OrderItem.product_id == req.product_id
    ).first()

    is_verified = delivered_order_item is not None

    # Review heuristics: Flag unverified 5-star reviews
    initial_status = "visible"
    if req.rating == 5 and not is_verified:
        initial_status = "flagged"

    review = models.Review(
        product_id=req.product_id,
        user_id=user.id,
        rating=req.rating,
        text=req.text,
        photo_url=req.photo_url,
        verified_purchase=is_verified,
        status=initial_status
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    return review

@router.post("/api/reviews/{review_id}/flag")
def flag_review_abuse(
    review_id: int,
    req: FlagReviewInput,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401, detail="Please log in to flag reviews.")

    review = db.query(models.Review).filter(models.Review.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found.")

    # Create flag record
    flag = models.ReviewFlag(
        review_id=review.id,
        flagged_by_user_id=user.id,
        reason=req.reason
    )
    db.add(flag)
    
    # Hide/flag review
    review.status = "flagged"
    db.commit()
    return {"status": "success", "message": "Review flagged for moderation."}

@router.post("/api/reviews/{review_id}/response")
def post_seller_response(
    review_id: int,
    req: SellerResponseInput,
    user: models.User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db)
):
    review = db.query(models.Review).filter(models.Review.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found.")

    # Gated to exactly one seller response
    if review.seller_response_text:
        raise HTTPException(status_code=400, detail="Seller has already responded to this review.")

    review.seller_response_text = req.response_text
    review.seller_responded_at = datetime.datetime.utcnow()
    db.commit()
    return {"status": "success", "message": "Response posted successfully."}

@router.get("/api/admin/reviews/moderation")
def list_flagged_reviews(
    user: models.User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db)
):
    reviews = db.query(models.Review).filter(models.Review.status == "flagged").all()
    return [{
        "id": r.id,
        "product_title": r.product.title,
        "rating": r.rating,
        "text": r.text,
        "user_name": r.user.name if r.user else "Anonymous",
        "verified_purchase": r.verified_purchase,
        "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S")
    } for r in reviews]

@router.post("/api/admin/reviews/{review_id}/approve")
def approve_review(
    review_id: int,
    user: models.User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db)
):
    review = db.query(models.Review).filter(models.Review.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found.")

    review.status = "visible"
    db.commit()
    return {"status": "success", "review_status": review.status}

@router.post("/api/admin/reviews/{review_id}/remove")
def remove_review(
    review_id: int,
    user: models.User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db)
):
    review = db.query(models.Review).filter(models.Review.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found.")

    review.status = "removed"
    db.commit()
    return {"status": "success", "review_status": review.status}
