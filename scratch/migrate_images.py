import json
from app.database import SessionLocal
from app.models import ProductVariant

def migrate():
    db = SessionLocal()
    try:
        variants = db.query(ProductVariant).all()
        migrated_count = 0
        for v in variants:
            try:
                data = json.loads(v.image_urls_json)
                # Check if it's already in the new format
                if isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict) and "url" in data[0]:
                    continue
                
                # If it's a list of strings
                if isinstance(data, list):
                    new_data = [{"url": url, "public_id": None} for url in data]
                    v.image_urls_json = json.dumps(new_data)
                    migrated_count += 1
            except Exception as e:
                print(f"Error migrating variant {v.id}: {e}")
        db.commit()
        print(f"Successfully migrated {migrated_count} variants to the new image URL structure.")
    finally:
        db.close()

if __name__ == "__main__":
    migrate()
