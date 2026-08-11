import os
import shutil
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# On Vercel, the only writeable directory is /tmp.
# Copy our pre-seeded database to /tmp so we can read/write successfully.
# Check environment variables for DB URL first
DATABASE_URL = os.environ.get("DATABASE_URL")

if DATABASE_URL:
    if DATABASE_URL.startswith("mysql://"):
        DATABASE_URL = DATABASE_URL.replace("mysql://", "mysql+pymysql://")
else:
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

from sqlalchemy import event

def trigram_similarity(s1, s2):
    if not s1 or not s2:
        return 0.0
    s1, s2 = str(s1).lower(), str(s2).lower()
    def get_trigrams(s):
        s_padded = f"  {s}  "
        return {s_padded[i:i+3] for i in range(len(s_padded) - 2)}
    t1 = get_trigrams(s1)
    t2 = get_trigrams(s2)
    union_len = len(t1.union(t2))
    if union_len == 0:
        return 0.0
    return len(t1.intersection(t2)) / union_len

if "sqlite" in DATABASE_URL:
    engine = create_engine(
        DATABASE_URL, connect_args={"check_same_thread": False}
    )
    @event.listens_for(engine, "connect")
    def connect(dbapi_connection, connection_record):
        dbapi_connection.create_function("similarity", 2, trigram_similarity)
else:
    engine = create_engine(
        DATABASE_URL, pool_pre_ping=True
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
                is_sqlite = "sqlite" in DATABASE_URL
                seed_db(drop_existing=is_sqlite)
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
