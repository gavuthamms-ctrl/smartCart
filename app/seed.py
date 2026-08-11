import datetime
import re
import json
from sqlalchemy.orm import Session
from .database import engine, Base, SessionLocal
from . import models
import bcrypt

def generate_slug(name: str) -> str:
    name = name.lower().strip()
    name = re.sub(r"[^\w\s-]", "", name)
    name = re.sub(r"[\s-]+", "-", name)
    return name

TAXONOMY = {
    "Earbuds": ["TWS", "Neckband-style", "Gaming", "ANC", "Sports"],
    "Neckbands": ["Bluetooth 5.x", "Magnetic", "Sports", "Long-battery"],
    "Smartwatches": ["Fitness", "AMOLED", "Calling", "Kids"],
    "Accessories": ["Cases", "Cables", "Chargers", "Replacement tips"]
}

# Image URLs using curated high-quality Unsplash URLs for products
PRODUCT_IMAGES = {
    "earbuds": [
        "https://images.unsplash.com/photo-1590658268037-6bf12165a8df?w=600&auto=format&fit=crop&q=60",
        "https://images.unsplash.com/photo-1608156639585-b3a032ef9689?w=600&auto=format&fit=crop&q=60"
    ],
    "neckbands": [
        "https://images.unsplash.com/photo-1613040809024-b4ef7ba99bc3?w=600&auto=format&fit=crop&q=60",
        "https://images.unsplash.com/photo-1546435770-a3e426bf472b?w=600&auto=format&fit=crop&q=60"
    ],
    "smartwatches": [
        "https://images.unsplash.com/photo-1542496658-e33a6d0d50f6?w=600&auto=format&fit=crop&q=60",
        "https://images.unsplash.com/photo-1508685096489-7aacd43bd3b1?w=600&auto=format&fit=crop&q=60"
    ],
    "accessories": [
        "https://images.unsplash.com/photo-1601524909162-be87252be298?w=600&auto=format&fit=crop&q=60",
        "https://images.unsplash.com/photo-1583863788434-e58a36330cf0?w=600&auto=format&fit=crop&q=60"
    ]
}

def seed_db(drop_existing: bool = True):
    if drop_existing:
        print("Recreating database tables...")
        Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        print("Seeding category taxonomy...")
        cat_map = {}
        for parent_name, children in TAXONOMY.items():
            parent_slug = generate_slug(parent_name)
            p_window = 10 if "Accessories" in parent_name else 7
            parent_cat = models.Category(name=parent_name, slug=parent_slug, parent_id=None, return_window_days=p_window)
            db.add(parent_cat)
            db.commit()
            db.refresh(parent_cat)
            cat_map[parent_name] = parent_cat

            for child_name in children:
                child_slug = generate_slug(child_name)
                child_cat = models.Category(
                    name=child_name,
                    slug=f"{parent_slug}-{child_slug}",
                    parent_id=parent_cat.id,
                    return_window_days=p_window
                )
                db.add(child_cat)
                db.commit()
                db.refresh(child_cat)
                cat_map[f"{parent_name}:{child_name}"] = child_cat

        print("Seeding test users...")
        admin_user = models.User(
            name="Admin User",
            email="admin@smartcart.com",
            phone="9999999999",
            password_hash=bcrypt.hashpw("adminpass".encode("utf-8"), bcrypt.gensalt()).decode("utf-8"),
            role="admin"
        )
        db.add(admin_user)

        customer_user = models.User(
            name="Test Customer",
            email="customer@smartcart.com",
            phone="8888888888",
            password_hash=bcrypt.hashpw("customerpass".encode("utf-8"), bcrypt.gensalt()).decode("utf-8"),
            role="customer"
        )
        db.add(customer_user)

        supplier_user = models.User(
            name="Alpha Suppliers",
            email="supplier@smartcart.com",
            phone="7777777777",
            password_hash=bcrypt.hashpw("supplierpass".encode("utf-8"), bcrypt.gensalt()).decode("utf-8"),
            role="supplier"
        )
        db.add(supplier_user)
        db.commit()
        db.refresh(customer_user)

        # Seed Address for test customer
        addr = models.Address(
            user_id=customer_user.id,
            name="Test Customer Home",
            phone="8888888888",
            pincode="110001",
            line1="123, Luxury Tower, Connaught Place",
            city="New Delhi",
            state="Delhi",
            is_default=True
        )
        db.add(addr)

        # Seed Coupons
        c1 = models.Coupon(
            code="SAVE10",
            type="percent",
            value=10,
            min_cart_value=100.0,
            starts_at=datetime.datetime.utcnow() - datetime.timedelta(days=1),
            expires_at=datetime.datetime.utcnow() + datetime.timedelta(days=30),
            usage_limit_total=1000,
            usage_limit_per_user=1
        )
        c2 = models.Coupon(
            code="FLAT500",
            type="flat",
            value=500,
            min_cart_value=2000.0,
            starts_at=datetime.datetime.utcnow() - datetime.timedelta(days=1),
            expires_at=datetime.datetime.utcnow() + datetime.timedelta(days=30),
            usage_limit_total=500,
            usage_limit_per_user=1
        )
        c3 = models.Coupon(
            code="EXPIRED50",
            type="percent",
            value=50,
            min_cart_value=100.0,
            starts_at=datetime.datetime.utcnow() - datetime.timedelta(days=5),
            expires_at=datetime.datetime.utcnow() - datetime.timedelta(days=1), # Expired yesterday
            usage_limit_total=100,
            usage_limit_per_user=1
        )
        db.add(c1)
        db.add(c2)
        db.add(c3)
        db.add(c3)
        db.commit()


        print("Seeding homepage slides...")
        # Hero Slides
        db.add(models.HomepageSlide(
            type="hero",
            image_url="https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=1200&auto=format&fit=crop&q=80",
            headline="SonicSound Airbud Pro",
            subheadline="Next-gen ANC with spatial awareness technology",
            discount_label="Flat 40% OFF",
            link_target="/products/sonicsound-airbud-pro",
            sort_order=1
        ))
        db.add(models.HomepageSlide(
            type="hero",
            image_url="https://images.unsplash.com/photo-1546868871-7041f2a55e12?w=1200&auto=format&fit=crop&q=80",
            headline="Aero Chrono Series 5",
            subheadline="Stunning AMOLED screen, calling & active vitals tracker",
            discount_label="Special Launch Offer",
            link_target="/products/aero-chrono-series-5",
            sort_order=2
        ))
        db.add(models.HomepageSlide(
            type="hero",
            image_url="https://images.unsplash.com/photo-1583394838336-acd977736f90?w=1200&auto=format&fit=crop&q=80",
            headline="Titan Bass Neckband",
            subheadline="Massive 60-hour playtime with instant magnetic controls",
            discount_label="Save ₹500",
            link_target="/products/titan-bass-neckband",
            sort_order=3
        ))
        # Feature Slide
        db.add(models.HomepageSlide(
            type="feature",
            image_url="https://images.unsplash.com/photo-1542496658-e33a6d0d50f6?w=1200&auto=format&fit=crop&q=80",
            headline="Future Vibe AMOLED Watch",
            subheadline="Discover spatial widgets, premium metal dial, and 7-day battery lifelog.",
            discount_label="Trending Now",
            link_target="/products/future-vibe-amoled-watch",
            sort_order=1
        ))
        db.commit()

        print("Seeding products & variants...")
        now = datetime.datetime.utcnow()
        products_data = [
            # Earbuds
            {
                "title": "SonicSound Airbud Pro",
                "brand": "SonicSound",
                "cat_key": "Earbuds:ANC",
                "description": "Active Noise Cancelling TWS with premium lightweight design.",
                "mrp": 4999, "selling_price": 2999, "discount_percent": 40,
                "rating_avg": 4.6, "rating_count": 128, "units_sold_7d": 540,
                "is_deal": True, "deal_end_time": now + datetime.timedelta(hours=6),
                "variants": [
                    {"color": "Charcoal Black", "sku": "SS-AP-BLK", "stock_qty": 45, "imgs": [PRODUCT_IMAGES["earbuds"][0]]},
                    {"color": "Frost White", "sku": "SS-AP-WHT", "stock_qty": 30, "imgs": [PRODUCT_IMAGES["earbuds"][1]]}
                ]
            },
            {
                "title": "Elite Buds Gaming Edition",
                "brand": "Elite",
                "cat_key": "Earbuds:Gaming",
                "description": "Low latency wireless gaming earbuds with RGB lights.",
                "mrp": 2999, "selling_price": 1499, "discount_percent": 50,
                "rating_avg": 4.2, "rating_count": 92, "units_sold_7d": 210,
                "is_deal": False, "deal_end_time": None,
                "variants": [
                    {"color": "Neon Green", "sku": "EL-BG-GRN", "stock_qty": 20, "imgs": [PRODUCT_IMAGES["earbuds"][0]]},
                    {"color": "Cyber Pink", "sku": "EL-BG-PNK", "stock_qty": 15, "imgs": [PRODUCT_IMAGES["earbuds"][1]]}
                ]
            },
            {
                "title": "Sports Grip Action TWS",
                "brand": "Grip",
                "cat_key": "Earbuds:Sports",
                "description": "Secure-fit ear hook sports TWS with deep bass booster.",
                "mrp": 3999, "selling_price": 2399, "discount_percent": 40,
                "rating_avg": 4.5, "rating_count": 64, "units_sold_7d": 98,
                "is_deal": True, "deal_end_time": now + datetime.timedelta(hours=8),
                "variants": [
                    {"color": "Athletic Blue", "sku": "GR-SA-BLU", "stock_qty": 0, "imgs": [PRODUCT_IMAGES["earbuds"][0]]}, # Out of stock variant
                    {"color": "Stealth Black", "sku": "GR-SA-BLK", "stock_qty": 25, "imgs": [PRODUCT_IMAGES["earbuds"][1]]}
                ]
            },
            # Neckbands
            {
                "title": "Titan Bass Neckband",
                "brand": "Titan",
                "cat_key": "Neckbands:Long-battery",
                "description": "Premium magnetic neckband earphone with 60-hour playtime.",
                "mrp": 1999, "selling_price": 999, "discount_percent": 50,
                "rating_avg": 4.4, "rating_count": 312, "units_sold_7d": 620,
                "is_deal": False, "deal_end_time": None,
                "variants": [
                    {"color": "Pitch Black", "sku": "TT-BN-BLK", "stock_qty": 80, "imgs": [PRODUCT_IMAGES["neckbands"][0]]},
                    {"color": "Ocean Blue", "sku": "TT-BN-BLU", "stock_qty": 50, "imgs": [PRODUCT_IMAGES["neckbands"][1]]}
                ]
            },
            {
                "title": "Magne-Link Pro Bluetooth",
                "brand": "Magne",
                "cat_key": "Neckbands:Magnetic",
                "description": "Quick sync magnetic switch bluetooth neckband with metallic driver shells.",
                "mrp": 2499, "selling_price": 1199, "discount_percent": 52,
                "rating_avg": 4.1, "rating_count": 80, "units_sold_7d": 45,
                "is_deal": False, "deal_end_time": None,
                "variants": [
                    {"color": "Gunmetal Grey", "sku": "MG-LP-GRY", "stock_qty": 30, "imgs": [PRODUCT_IMAGES["neckbands"][0]]}
                ]
            },
            # Smartwatches
            {
                "title": "Aero Chrono Series 5",
                "brand": "Aero",
                "cat_key": "Smartwatches:AMOLED",
                "description": "Chic smartwatch featuring full custom widgets and calling.",
                "mrp": 8999, "selling_price": 3599, "discount_percent": 60,
                "rating_avg": 4.7, "rating_count": 450, "units_sold_7d": 720,
                "is_deal": True, "deal_end_time": now + datetime.timedelta(hours=4),
                "variants": [
                    {"color": "Platinum Silver", "sku": "AE-C5-SLV", "stock_qty": 60, "imgs": [PRODUCT_IMAGES["smartwatches"][0]]},
                    {"color": "Rose Gold", "sku": "AE-C5-RGD", "stock_qty": 40, "imgs": [PRODUCT_IMAGES["smartwatches"][1]]}
                ]
            },
            {
                "title": "FitTrack Active Band",
                "brand": "FitTrack",
                "cat_key": "Smartwatches:Fitness",
                "description": "Waterproof fitness band with continuous heart rate tracker.",
                "mrp": 3499, "selling_price": 1799, "discount_percent": 48,
                "rating_avg": 4.3, "rating_count": 140, "units_sold_7d": 180,
                "is_deal": False, "deal_end_time": None,
                "variants": [
                    {"color": "Neon Orange", "sku": "FT-AB-ORG", "stock_qty": 55, "imgs": [PRODUCT_IMAGES["smartwatches"][0]]},
                    {"color": "Classic Black", "sku": "FT-AB-BLK", "stock_qty": 65, "imgs": [PRODUCT_IMAGES["smartwatches"][1]]}
                ]
            },
            {
                "title": "Future Vibe AMOLED Watch",
                "brand": "Future",
                "cat_key": "Smartwatches:AMOLED",
                "description": "Luxurious metal-crafted AMOLED smartwatch with spatial design widgets.",
                "mrp": 7999, "selling_price": 3999, "discount_percent": 50,
                "rating_avg": 4.8, "rating_count": 190, "units_sold_7d": 310,
                "is_deal": False, "deal_end_time": None,
                "variants": [
                    {"color": "Space Grey", "sku": "FV-AW-GRY", "stock_qty": 40, "imgs": [PRODUCT_IMAGES["smartwatches"][0]]}
                ]
            },
            # Accessories
            {
                "title": "Ultra-Tough Charging Cable",
                "brand": "Access",
                "cat_key": "Accessories:Cables",
                "description": "Nylon-braided 100W USB-C to USB-C fast charging cable.",
                "mrp": 999, "selling_price": 499, "discount_percent": 50,
                "rating_avg": 4.5, "rating_count": 310, "units_sold_7d": 450,
                "is_deal": False, "deal_end_time": None,
                "variants": [
                    {"color": "Braided Grey", "sku": "AC-CC-GRY", "stock_qty": 120, "imgs": [PRODUCT_IMAGES["accessories"][0]]},
                    {"color": "Carbon Black", "sku": "AC-CC-BLK", "stock_qty": 150, "imgs": [PRODUCT_IMAGES["accessories"][1]]}
                ]
            },
            {
                "title": "Dual-Port GaN Charger 65W",
                "brand": "Access",
                "cat_key": "Accessories:Chargers",
                "description": "Ultra-compact GaN fast wall charger for phones and laptops.",
                "mrp": 2999, "selling_price": 1499, "discount_percent": 50,
                "rating_avg": 4.6, "rating_count": 220, "units_sold_7d": 290,
                "is_deal": True, "deal_end_time": now + datetime.timedelta(hours=5),
                "variants": [
                    {"color": "Matte White", "sku": "AC-GC-WHT", "stock_qty": 80, "imgs": [PRODUCT_IMAGES["accessories"][0]]}
                ]
            },
            {
                "title": "Memory Foam Replacement Tips",
                "brand": "SoundSafe",
                "cat_key": "Accessories:Replacement tips",
                "description": "Premium isolation memory foam ear tips (Set of 3 sizes).",
                "mrp": 799, "selling_price": 399, "discount_percent": 50,
                "rating_avg": 4.1, "rating_count": 48, "units_sold_7d": 35,
                "is_deal": False, "deal_end_time": None,
                "variants": [
                    {"color": "Classic Black", "sku": "SS-RT-BLK", "stock_qty": 60, "imgs": [PRODUCT_IMAGES["accessories"][1]]}
                ]
            },
            # Fully Out of Stock Product (to test verification filtering rule)
            {
                "title": "Ghost Phantom Wireless Pro",
                "brand": "Ghost",
                "cat_key": "Earbuds:TWS",
                "description": "This product is completely out of stock and should never show in homepage rails.",
                "mrp": 5999, "selling_price": 2999, "discount_percent": 50,
                "rating_avg": 4.0, "rating_count": 10, "units_sold_7d": 120,
                "is_deal": False, "deal_end_time": None,
                "variants": [
                    {"color": "Phantom Black", "sku": "GH-PW-BLK", "stock_qty": 0, "imgs": [PRODUCT_IMAGES["earbuds"][0]]}
                ]
            }
        ]

        import re
        def generate_unique_product_slug(title: str, database) -> str:
            base_slug = re.sub(r'[^a-z0-9\-]', '', title.lower().replace(" ", "-"))
            base_slug = re.sub(r'-+', '-', base_slug).strip('-')
            slug_candidate = base_slug
            counter = 1
            while database.query(models.Product).filter(models.Product.slug == slug_candidate).first() is not None:
                slug_candidate = f"{base_slug}-{counter}"
                counter += 1
            return slug_candidate

        def get_hsn_code_for_cat(cat_key: str) -> str:
            cat_key_lower = cat_key.lower()
            if "earbud" in cat_key_lower or "neckband" in cat_key_lower:
                return "8518"
            elif "smartwatch" in cat_key_lower or "watch" in cat_key_lower:
                return "8517"
            elif "cable" in cat_key_lower:
                return "8544"
            elif "charger" in cat_key_lower:
                return "8504"
            return "8518"

        inserted_products = []
        for p_info in products_data:
            cat_obj = cat_map.get(p_info["cat_key"])
            p_slug = generate_unique_product_slug(p_info["title"], db)
            p_hsn = get_hsn_code_for_cat(p_info["cat_key"])
            p_model = models.Product(
                title=p_info["title"],
                brand=p_info["brand"],
                category_id=cat_obj.id if cat_obj else None,
                seller_id=1,
                description=p_info["description"],
                specs_json=json.dumps({"Warranty": "1 Year", "Brand": p_info["brand"]}),
                mrp=p_info["mrp"],
                selling_price=p_info["selling_price"],
                discount_percent=p_info["discount_percent"],
                rating_avg=p_info["rating_avg"],
                rating_count=p_info["rating_count"],
                units_sold_7d=p_info["units_sold_7d"],
                is_deal=p_info["is_deal"],
                deal_end_time=p_info["deal_end_time"],
                slug=p_slug,
                hsn_code=p_hsn
            )
            db.add(p_model)
            db.commit()
            db.refresh(p_model)
            inserted_products.append(p_model)

            total_stock = 0
            for v_info in p_info["variants"]:
                v_model = models.ProductVariant(
                    product_id=p_model.id,
                    color=v_info["color"],
                    sku=v_info["sku"],
                    stock_qty=v_info["stock_qty"],
                    image_urls_json=json.dumps([{"url": url, "public_id": None} for url in v_info["imgs"]])
                )
                db.add(v_model)
                total_stock += v_info["stock_qty"]
            db.commit()

            # Create default Offer for each product (representing Smart Cart's offer)
            offer_model = models.Offer(
                product_id=p_model.id,
                seller_id=1,
                price=p_model.selling_price,
                stock=total_stock,
                fulfillment_speed_days=2
            )
            db.add(offer_model)
            db.commit()

        print("Seeding reviews...")
        # Fetch seeded user for reviews
        seeded_user = db.query(models.User).filter(models.User.email == "customer@smartcart.com").first()
        
        reviews_data = [
            {"p_idx": 0, "rating": 5, "text": "Absolutely incredible sound! The ANC blocks out everything on my commute.", "verified": True, "img": "https://images.unsplash.com/photo-1590658268037-6bf12165a8df?w=200"},
            {"p_idx": 0, "rating": 4, "text": "Good fit, premium glass feel, battery lasts forever.", "verified": True, "img": "https://images.unsplash.com/photo-1608156639585-b3a032ef9689?w=200"},
            {"p_idx": 3, "rating": 5, "text": "60 hours is no joke. I charge this neckband once a month. Bass is superb.", "verified": True, "img": "https://images.unsplash.com/photo-1613040809024-b4ef7ba99bc3?w=200"},
            {"p_idx": 5, "rating": 5, "text": "The AMOLED screen is gorgeous! Calls are crystal clear. Matches my spatial desk look.", "verified": True, "img": "https://images.unsplash.com/photo-1542496658-e33a6d0d50f6?w=200"},
            {"p_idx": 7, "rating": 4, "text": "Very premium build, metallic bezel looks gorgeous on wrist.", "verified": True, "img": "https://images.unsplash.com/photo-1508685096489-7aacd43bd3b1?w=200"},
            {"p_idx": 8, "rating": 5, "text": "Heavy duty fast charge cable, worth every single rupee.", "verified": True, "img": "https://images.unsplash.com/photo-1601524909162-be87252be298?w=200"}
        ]

        for r_info in reviews_data:
            p_obj = inserted_products[r_info["p_idx"]]
            rev = models.Review(
                product_id=p_obj.id,
                user_id=seeded_user.id if seeded_user else None,
                rating=r_info["rating"],
                text=r_info["text"],
                photo_url=r_info["img"],
                verified_purchase=r_info["verified"]
            )
            db.add(rev)
        db.commit()

        print("Seeding suppliers & cost mappings...")
        s1 = models.Supplier(
            name="Apex Electronics",
            contact_email="apex@smartcart.com",
            contact_phone="9999988888",
            dispatch_pincode="110001",
            avg_dispatch_days=1,
            active=True
        )
        s2 = models.Supplier(
            name="Global Dropship",
            contact_email="global@smartcart.com",
            contact_phone="9999977777",
            dispatch_pincode="400001",
            avg_dispatch_days=3,
            active=True
        )
        db.add(s1)
        db.add(s2)
        db.commit()
        db.refresh(s1)
        db.refresh(s2)

        # Cost mappings (cost price is hidden from storefront APIs)
        # Map first 4 products, leave the rest unassigned
        cost_mappings = [
            {"p_idx": 0, "supplier_id": s1.id, "cost": 1500},
            {"p_idx": 1, "supplier_id": s2.id, "cost": 700},
            {"p_idx": 3, "supplier_id": s1.id, "cost": 450},
            {"p_idx": 5, "supplier_id": s2.id, "cost": 4000}
        ]
        for mapping in cost_mappings:
            if mapping["p_idx"] < len(inserted_products):
                m_obj = models.SupplierProduct(
                    supplier_id=mapping["supplier_id"],
                    product_id=inserted_products[mapping["p_idx"]].id,
                    cost_price=mapping["cost"]
                )
                db.add(m_obj)
        db.commit()


        print("Database seeded successfully with Product catalog, Slides, and Reviews!")
    except Exception as e:
        print(f"Error seeding database: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed_db()
