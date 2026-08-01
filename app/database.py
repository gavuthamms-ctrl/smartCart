import os
import shutil
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# On Vercel, the only writeable directory is /tmp.
# Copy our pre-seeded database to /tmp so we can read/write successfully.
if os.environ.get("VERCEL"):
    DATABASE_PATH = "/tmp/smart_cart.db"
    if not os.path.exists(DATABASE_PATH):
        src = os.path.join(os.path.dirname(__file__), "..", "smart_cart.db")
        if os.path.exists(src):
            shutil.copy(src, DATABASE_PATH)
    DATABASE_URL = f"sqlite:///{DATABASE_PATH}"
else:
    DATABASE_URL = "sqlite:///./smart_cart.db"

engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


_db_initialized = False

def get_db():
    global _db_initialized
    db = SessionLocal()
    if not _db_initialized:
        try:
            from . import models
            from .seed import seed_db
            import datetime
            Base.metadata.create_all(bind=engine)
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
                print("[LAZY STARTUP] Database is empty. Running auto-seeding...")
                seed_db()
            else:
                now = datetime.datetime.utcnow()
                deals = db.query(models.Product).filter(models.Product.is_deal == True).all()
                for idx, d in enumerate(deals):
                    if not d.deal_end_time or d.deal_end_time <= now:
                        d.deal_end_time = now + datetime.timedelta(hours=(4 + (idx % 3) * 2))
                db.commit()
            _db_initialized = True
        except Exception as e:
            print(f"[LAZY STARTUP] Error: {e}")
    try:
        yield db
    finally:
        db.close()
