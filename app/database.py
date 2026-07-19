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


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
