from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from ..database import get_db
from .. import models
from .auth import get_current_user, require_roles, get_or_create_session_id

router = APIRouter(tags=["pages"])

@router.get("/api/debug/db-check")
def debug_db_check(db: Session = Depends(get_db)):
    try:
        from ..database import DATABASE_URL
        from ..models import Product
        
        masked_url = DATABASE_URL
        if DATABASE_URL and "sqlite" not in DATABASE_URL:
            import re
            masked_url = re.sub(r"://[^:]+:[^@]+@", "://***:***@", DATABASE_URL)
            
        p_count = db.query(Product).count()
        active_p_count = db.query(Product).filter(Product.active == True).count()
        
        return {
            "database_url": masked_url,
            "dialect": db.bind.dialect.name,
            "products_count": p_count,
            "active_products_count": active_p_count
        }
    except Exception as e:
        return {"error": str(e)}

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
def checkout(
    request: Request,
    user: models.User = Depends(get_current_user),
    session_id: str = Depends(get_or_create_session_id)
):
    if not user:
        from fastapi.responses import RedirectResponse
        return RedirectResponse(url="/?login=true", status_code=status.HTTP_303_SEE_OTHER)
    return templates.TemplateResponse(request, "checkout.html")

@router.get("/order-confirmation/{order_id}", response_class=HTMLResponse)
def order_confirmation(
    order_id: str,
    request: Request,
    user: models.User = Depends(get_current_user),
    session_id: str = Depends(get_or_create_session_id)
):
    if not user:
        from fastapi.responses import RedirectResponse
        return RedirectResponse(url="/?login=true", status_code=status.HTTP_303_SEE_OTHER)
    return templates.TemplateResponse(request, "order_confirmation.html")


@router.get("/account", response_class=HTMLResponse)
@router.get("/account/orders", response_class=HTMLResponse)
@router.get("/account/addresses", response_class=HTMLResponse)
def account(
    request: Request,
    user: models.User = Depends(get_current_user),
    session_id: str = Depends(get_or_create_session_id)
):
    if not user:
        from fastapi.responses import RedirectResponse
        return RedirectResponse(url="/?login=true", status_code=status.HTTP_303_SEE_OTHER)
    return templates.TemplateResponse(request, "account.html")


@router.get("/wishlist", response_class=HTMLResponse)
def wishlist(request: Request, session_id: str = Depends(get_or_create_session_id)):
    return templates.TemplateResponse(request, "wishlist.html")

# Admin routes: protected by the admin role check
@router.get("/admin", response_class=HTMLResponse)
@router.get("/admin/{subpath:path}", response_class=HTMLResponse)
def admin_dashboard(
    request: Request,
    subpath: str = "",
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
    session_id: str = Depends(get_or_create_session_id)
):
    if not user or user.role != "admin":
        from fastapi.responses import RedirectResponse
        return RedirectResponse(url="/?login=true", status_code=status.HTTP_303_SEE_OTHER)
    return templates.TemplateResponse(request, "admin/dashboard.html")

@router.get("/support", response_class=HTMLResponse)
def support_page(request: Request):
    return templates.TemplateResponse(request, "static_page.html", {
        "page_title": "Support Hub",
        "paragraphs": [
            "Welcome to the Smart Cart Customer Support Hub. We are here to help you 24/7 with any inquiries regarding order fulfillment, technical queries, or refunds.",
            "Contact our support email at support@smartcart.com or phone our hotline at 1-800-SMART-CART.",
            "You can also resolve stock alert issues and variants availability queries via variant notifications directly on the detail pages."
        ]
    })

@router.get("/shipping-faq", response_class=HTMLResponse)
def shipping_faq_page(request: Request):
    return templates.TemplateResponse(request, "static_page.html", {
        "page_title": "Shipping FAQ",
        "paragraphs": [
            "We offer secure fast shipping across major cities via dropshipping fulfillment.",
            "Estimated delivery dates are calculated dynamically on product detail pages based on supplier locations and shipping dispatch metrics.",
            "Standard delivery is completely free for orders above ₹499. Otherwise, a flat shipping fee of ₹49 is automatically added at checkout."
        ]
    })

@router.get("/returns", response_class=HTMLResponse)
def returns_page(request: Request):
    return templates.TemplateResponse(request, "static_page.html", {
        "page_title": "Return Policy",
        "paragraphs": [
            "Smart Cart offers a simple 10-day return policy for all consumer electronics products.",
            "To initiate a return, navigate to your order history panel inside your account dashboard, select the order, and submit a return request. You can also contact support directly.",
            "All items must be returned in their original packaging and unused condition to qualify for full refunds."
        ]
    })

@router.get("/terms", response_class=HTMLResponse)
def terms_page(request: Request):
    return templates.TemplateResponse(request, "static_page.html", {
        "page_title": "Terms of Use",
        "paragraphs": [
            "These Terms of Use govern your access to and use of the Smart Cart e-commerce platform.",
            "By browsing our storefront, adding items to your cart, or placing orders, you agree to comply with all guidelines, coupon policies, and payment terms outlined on our site.",
            "All software, graphics, and brand tokens are intellectual property of Smart Cart and its partners."
        ]
    })

@router.get("/privacy", response_class=HTMLResponse)
def privacy_page(request: Request):
    return templates.TemplateResponse(request, "static_page.html", {
        "page_title": "Privacy Agreement",
        "paragraphs": [
            "Your privacy is highly important to us. Smart Cart protects all personal data, saved delivery addresses, and cart items history.",
            "We do not store plain text passwords; all credentials are encrypted using bcrypt hashing.",
            "Session cookies are strictly used to secure guest checkout merges and track cart persistence state."
        ]
    })


