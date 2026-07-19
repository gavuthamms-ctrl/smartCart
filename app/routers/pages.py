from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from ..database import get_db
from .. import models
from .auth import get_current_user, require_roles, get_or_create_session_id

router = APIRouter(tags=["pages"])

templates = Jinja2Templates(directory="app/templates")
templates.env.cache = None

@router.get("/", response_class=HTMLResponse)
def index(request: Request, session_id: str = Depends(get_or_create_session_id)):
    return templates.TemplateResponse(request, "index.html")

@router.get("/products", response_class=HTMLResponse)
def products(request: Request, session_id: str = Depends(get_or_create_session_id)):
    return templates.TemplateResponse(request, "plp.html")

@router.get("/products/{slug}", response_class=HTMLResponse)
def pdp(slug: str, request: Request, session_id: str = Depends(get_or_create_session_id)):
    return templates.TemplateResponse(request, "pdp.html")

@router.get("/cart", response_class=HTMLResponse)
def cart(request: Request, session_id: str = Depends(get_or_create_session_id)):
    return templates.TemplateResponse(request, "cart.html")

@router.get("/checkout", response_class=HTMLResponse)
def checkout(request: Request, session_id: str = Depends(get_or_create_session_id)):
    return templates.TemplateResponse(request, "checkout.html")

@router.get("/order-confirmation/{order_id}", response_class=HTMLResponse)
def order_confirmation(order_id: str, request: Request, session_id: str = Depends(get_or_create_session_id)):
    return templates.TemplateResponse(request, "order_confirmation.html")


@router.get("/account", response_class=HTMLResponse)
@router.get("/account/orders", response_class=HTMLResponse)
@router.get("/account/addresses", response_class=HTMLResponse)
def account(request: Request, session_id: str = Depends(get_or_create_session_id)):
    return templates.TemplateResponse(request, "account.html")

@router.get("/wishlist", response_class=HTMLResponse)
def wishlist(request: Request, session_id: str = Depends(get_or_create_session_id)):
    return templates.TemplateResponse(request, "wishlist.html")

# Admin routes: protected by the admin role check
@router.get("/admin", response_class=HTMLResponse)
@router.get("/admin/products", response_class=HTMLResponse)
@router.get("/admin/orders", response_class=HTMLResponse)
@router.get("/admin/homepage-slides", response_class=HTMLResponse)
@router.get("/admin/coupons", response_class=HTMLResponse)
def admin_dashboard(
    request: Request,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_roles(["admin"])),
    session_id: str = Depends(get_or_create_session_id)
):
    return templates.TemplateResponse(request, "admin/dashboard.html")

