from fastapi import APIRouter, Depends, HTTPException, status, Body
from sqlalchemy.orm import Session
from typing import List, Optional
from ..database import get_db
from .. import models, schemas
from ..services import recommendation

router = APIRouter(prefix="/api/homepage", tags=["homepage"])

@router.get("/hero", response_model=List[schemas.HeroSlide])
def get_hero(db: Session = Depends(get_db)):
    return recommendation.get_hero_slides(db)

@router.get("/feature", response_model=Optional[schemas.FeatureSlide])
def get_feature(db: Session = Depends(get_db)):
    slide = recommendation.get_feature_slide(db)
    if not slide:
        return None
    return slide

@router.get("/deal-of-the-day", response_model=List[schemas.ProductCard])
def get_deals(db: Session = Depends(get_db)):
    return recommendation.get_deal_of_the_day(db)

@router.get("/trending", response_model=List[schemas.ProductCard])
def get_trending(db: Session = Depends(get_db)):
    return recommendation.get_trending_now(db)

@router.get("/top-picks", response_model=List[schemas.ProductCard])
def get_picks(user_id: Optional[int] = None, db: Session = Depends(get_db)):
    return recommendation.get_top_picks(db, user_id=user_id)

@router.get("/trust-reviews", response_model=List[schemas.ReviewCard])
def get_reviews(db: Session = Depends(get_db)):
    return recommendation.get_trust_reviews(db)

@router.post("/newsletter", status_code=status.HTTP_201_CREATED)
def subscribe_newsletter(email: str = Body(..., embed=True), db: Session = Depends(get_db)):
    if not email or "@" not in email:
        raise HTTPException(status_code=400, detail="Invalid email address.")
        
    existing = db.query(models.Subscriber).filter(models.Subscriber.email == email).first()
    if existing:
        return {"status": "already_subscribed", "message": "Email is already in our list!"}
        
    new_sub = models.Subscriber(email=email)
    db.add(new_sub)
    db.commit()
    return {"status": "subscribed", "message": "Subscribed successfully!"}
