import re
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from .. import models, schemas
from .auth import require_roles

router = APIRouter(tags=["categories"])

def generate_slug(name: str) -> str:
    name = name.lower().strip()
    name = re.sub(r"[^\w\s-]", "", name)
    name = re.sub(r"[\s-]+", "-", name)
    return name

@router.get("/api/categories", response_model=List[schemas.CategoryResponse])
def get_categories(db: Session = Depends(get_db)):
    # Fetch all Level-1 categories (where parent_id is null)
    parents = db.query(models.Category).filter(models.Category.parent_id == None).all()
    
    # Map to nested tree structure
    result = []
    for parent in parents:
        children_objs = db.query(models.Category).filter(models.Category.parent_id == parent.id).all()
        result.append(schemas.CategoryResponse(
            id=parent.id,
            name=parent.name,
            slug=parent.slug,
            parent_id=parent.parent_id,
            children=[
                schemas.CategoryResponse(
                    id=c.id,
                    name=c.name,
                    slug=c.slug,
                    parent_id=c.parent_id,
                    children=[]
                ) for c in children_objs
            ]
        ))
    return result

@router.get("/api/categories/{slug}", response_model=schemas.CategoryResponse)
def get_category_by_slug(slug: str, db: Session = Depends(get_db)):
    category = db.query(models.Category).filter(models.Category.slug == slug).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found.")
        
    children_objs = db.query(models.Category).filter(models.Category.parent_id == category.id).all()
    
    return schemas.CategoryResponse(
        id=category.id,
        name=category.name,
        slug=category.slug,
        parent_id=category.parent_id,
        children=[
            schemas.CategoryResponse(
                id=c.id,
                name=c.name,
                slug=c.slug,
                parent_id=c.parent_id,
                children=[]
            ) for c in children_objs
        ]
    )

@router.post("/api/admin/categories", response_model=schemas.CategoryResponse, status_code=status.HTTP_201_CREATED)
def admin_create_category(
    cat_data: schemas.CategoryCreate,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_roles(["admin"]))
):
    slug = cat_data.slug if cat_data.slug else generate_slug(cat_data.name)
    existing = db.query(models.Category).filter(models.Category.slug == slug).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Category with slug '{slug}' already exists.")
        
    new_cat = models.Category(
        name=cat_data.name,
        slug=slug,
        parent_id=cat_data.parent_id
    )
    db.add(new_cat)
    db.commit()
    db.refresh(new_cat)
    return new_cat

@router.patch("/api/admin/categories/{id}", response_model=schemas.CategoryResponse)
def admin_update_category(
    id: int,
    cat_data: schemas.CategoryUpdate,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_roles(["admin"]))
):
    category = db.query(models.Category).filter(models.Category.id == id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found.")
        
    if cat_data.name is not None:
        category.name = cat_data.name
    if cat_data.slug is not None:
        category.slug = cat_data.slug
    if cat_data.parent_id is not None:
        # Check if parent exists
        if cat_data.parent_id != 0:
            parent = db.query(models.Category).filter(models.Category.id == cat_data.parent_id).first()
            if not parent:
                raise HTTPException(status_code=400, detail="Parent category does not exist.")
            category.parent_id = cat_data.parent_id
        else:
            category.parent_id = None
            
    db.commit()
    db.refresh(category)
    return category

@router.delete("/api/admin/categories/{id}", status_code=status.HTTP_204_NO_CONTENT)
def admin_delete_category(
    id: int,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_roles(["admin"]))
):
    category = db.query(models.Category).filter(models.Category.id == id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found.")
        
    db.delete(category)
    db.commit()
    return None
