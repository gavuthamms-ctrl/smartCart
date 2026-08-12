from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from .routers import auth, categories, pages, catalog, products, cart, wishlist, checkout, orders, admin, homepage
from .database import engine, Base

# Create DB Tables on startup if they don't exist
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Smart Cart API",
    description="Backend API foundation for the dropshipping consumer electronics store.",
    version="1.0.0"
)

@app.on_event("startup")
def startup_populate_db():
    from .database import SessionLocal
    from . import models
    from .seed import seed_db
    import datetime
    
    db = SessionLocal()
    try:
        # Ensure default seller exists
        seller_count = db.query(models.Seller).count()
        if seller_count == 0:
            default_seller = models.Seller(
                id=1,
                name="Smart Cart",
                type="smart_cart_direct",
                status="active"
            )
            db.add(default_seller)
            db.commit()

        product_count = db.query(models.Product).count()
        if product_count == 0:
            print("[STARTUP] Database is empty. Running auto-seeding...")
            from .database import DATABASE_URL
            is_sqlite = "sqlite" in DATABASE_URL
            seed_db(drop_existing=is_sqlite)
        else:
            now = datetime.datetime.utcnow()
            deals = db.query(models.Product).filter(models.Product.is_deal == True).all()
            for idx, d in enumerate(deals):
                if not d.deal_end_time or d.deal_end_time <= now:
                    d.deal_end_time = now + datetime.timedelta(hours=(4 + (idx % 3) * 2))
            db.commit()
    except Exception as e:
        print(f"[STARTUP] Error checking or seeding DB: {e}")
    finally:
        db.close()


# FastAPI static file serving — set explicit cache headers for /static/video/*
class CachedStaticFiles(StaticFiles):
    async def get_response(self, path: str, scope):
        response = await super().get_response(path, scope)
        if path.startswith("video/"):
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return response

app.mount("/static", CachedStaticFiles(directory="app/static"), name="static")

# Register Routers
app.include_router(auth.router)
app.include_router(categories.router)
app.include_router(homepage.router)
app.include_router(catalog.router)
app.include_router(products.router)
app.include_router(cart.router)
app.include_router(wishlist.router)
app.include_router(checkout.router)
app.include_router(orders.router)
app.include_router(admin.router)

from .routers import search, recommendations, qa, coupons, flash_sales, returns, tickets, fraud, reviews, admin_dashboard, jobs
app.include_router(search.router)
app.include_router(recommendations.router)
app.include_router(qa.router)
app.include_router(coupons.router)
app.include_router(flash_sales.router)
app.include_router(returns.router)
app.include_router(tickets.router)
app.include_router(fraud.router)
app.include_router(reviews.router)
app.include_router(admin_dashboard.router)
app.include_router(jobs.router)

# Mount pages rendering router last so it doesn't hijack API requests
app.include_router(pages.router)
