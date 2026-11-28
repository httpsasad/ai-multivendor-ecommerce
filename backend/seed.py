"""Seed the database with demo users, shops, categories and 24 products.

Runnable as:  python -m backend.seed   (from the project root)
"""

from sqlalchemy.orm import Session

from .auth import hash_password
from .database import Base, SessionLocal, engine
from .models import Category, Product, Shop, User

DEMO_USERS = [
    ("admin@demo.com", "Admin123!", "Admin User", "admin"),
    ("seller@demo.com", "Seller123!", "TechZone Seller", "seller"),
    ("seller2@demo.com", "Seller123!", "FashionHub Seller", "seller"),
    ("seller3@demo.com", "Seller123!", "HomeEssentials Seller", "seller"),
    ("customer@demo.com", "Customer123!", "Demo Customer", "customer"),
]

CATEGORIES = [
    ("Electronics", "Gadgets, accessories and smart devices"),
    ("Fashion", "Clothing, footwear and accessories"),
    ("Home & Kitchen", "Home, kitchen and living essentials"),
    ("Sports", "Sports, fitness and outdoor gear"),
    ("Beauty", "Skincare and beauty products"),
]

# (name, description, price, stock, rating, category, shop)
PRODUCTS = [
    ("Wireless Headphones", "Noise-cancelling over-ear wireless headphones with 30-hour battery life and Bluetooth 5.3.", 79.99, 50, 4.6, "Electronics", "TechZone"),
    ("Laptop Stand", "Adjustable aluminium laptop stand for better posture and cooling, fits 11-17 inch laptops.", 34.99, 80, 4.5, "Electronics", "TechZone"),
    ("Smart Watch", "Fitness smart watch with heart-rate tracking, GPS and a 7-day battery life.", 129.99, 40, 4.7, "Electronics", "TechZone"),
    ("Bluetooth Speaker", "Portable waterproof Bluetooth speaker with deep bass and 12-hour playtime.", 49.99, 60, 4.4, "Electronics", "TechZone"),
    ("Mechanical Keyboard", "RGB mechanical keyboard with hot-swappable switches and a durable aluminium frame.", 89.99, 35, 4.6, "Electronics", "TechZone"),
    ("Wireless Mouse", "Ergonomic wireless mouse with silent clicks, adjustable DPI and 18-month battery life.", 24.99, 100, 4.3, "Electronics", "TechZone"),
    ("USB-C Hub", "7-in-1 USB-C hub with HDMI, USB 3.0 ports, SD card reader and 100W power delivery.", 39.99, 70, 4.5, "Electronics", "TechZone"),
    ("4K Webcam", "4K webcam with autofocus, noise-cancelling microphone and privacy shutter for video calls.", 69.99, 30, 4.4, "Electronics", "TechZone"),
    ("Cotton T-Shirt", "Soft breathable 100% cotton t-shirt with a regular fit, available in multiple colours.", 19.99, 120, 4.5, "Fashion", "FashionHub"),
    ("Denim Jeans", "Classic slim-fit stretch denim jeans with a comfortable waistband and durable stitching.", 49.99, 60, 4.4, "Fashion", "FashionHub"),
    ("Leather Jacket", "Premium faux-leather biker jacket with zip pockets and a quilted lining.", 149.99, 20, 4.8, "Fashion", "FashionHub"),
    ("Summer Dress", "Lightweight floral summer dress with a flattering fit and breathable fabric.", 39.99, 55, 4.6, "Fashion", "FashionHub"),
    ("Wool Sweater", "Warm knitted wool-blend sweater with a crew neck, perfect for cold weather.", 59.99, 35, 4.5, "Fashion", "FashionHub"),
    ("Canvas Backpack", "Durable canvas backpack with a padded laptop compartment and water bottle pockets.", 44.99, 40, 4.5, "Fashion", "FashionHub"),
    ("Ceramic Cookware Set", "10-piece non-stick ceramic cookware set with even heat distribution and cool-touch handles.", 119.99, 25, 4.7, "Home & Kitchen", "HomeEssentials"),
    ("Bamboo Cutting Board Set", "Set of 3 bamboo cutting boards in different sizes, knife-friendly and easy to clean.", 24.99, 90, 4.4, "Home & Kitchen", "HomeEssentials"),
    ("LED Desk Lamp", "Dimmable LED desk lamp with adjustable colour temperature and a USB charging port.", 32.99, 65, 4.5, "Home & Kitchen", "HomeEssentials"),
    ("Cotton Bed Sheet Set", "Soft 400-thread-count cotton bed sheet set with fitted sheet, flat sheet and pillowcases.", 54.99, 50, 4.6, "Home & Kitchen", "HomeEssentials"),
    ("Stainless Steel Water Bottle", "Insulated stainless steel water bottle that keeps drinks cold for 24 hours or hot for 12.", 18.99, 150, 4.7, "Home & Kitchen", "HomeEssentials"),
    ("Running Shoes", "Lightweight cushioned running shoes with breathable mesh and responsive foam soles.", 89.99, 45, 4.7, "Sports", "FashionHub"),
    ("Yoga Mat", "Non-slip 6mm thick yoga mat with carrying strap, ideal for yoga and home workouts.", 29.99, 80, 4.5, "Sports", "FashionHub"),
    ("Dumbbell Set 20kg", "Adjustable dumbbell set totalling 20kg with non-slip handles and weight plates.", 59.99, 30, 4.6, "Sports", "FashionHub"),
    ("Vitamin C Face Serum", "Brightening vitamin C face serum with hyaluronic acid for glowing, even-toned skin.", 22.99, 90, 4.6, "Beauty", "FashionHub"),
    ("Moisturizing Face Cream", "Hydrating face cream with shea butter and ceramides for soft, nourished skin all day.", 24.99, 75, 4.5, "Beauty", "FashionHub"),
]


def seed_db(db: Session) -> dict:
    # Users (idempotent by email)
    users = {}
    for email, password, full_name, role in DEMO_USERS:
        user = db.query(User).filter(User.email == email).first()
        if not user:
            user = User(
                email=email,
                hashed_password=hash_password(password),
                full_name=full_name,
                role=role,
            )
            db.add(user)
            db.flush()
        users[email] = user

    # Categories
    categories = {}
    for name, description in CATEGORIES:
        cat = db.query(Category).filter(Category.name == name).first()
        if not cat:
            cat = Category(name=name, description=description)
            db.add(cat)
            db.flush()
        categories[name] = cat

    # Shops
    shops = {}
    shop_defs = [
        ("TechZone", "Your destination for electronics and gadgets.", "seller@demo.com"),
        ("FashionHub", "Trendy fashion, clothing and accessories.", "seller2@demo.com"),
        ("HomeEssentials", "Quality home and kitchen essentials.", "seller3@demo.com"),
    ]
    for name, description, owner_email in shop_defs:
        shop = db.query(Shop).filter(Shop.name == name).first()
        if not shop:
            shop = Shop(name=name, description=description, owner_id=users[owner_email].id)
            db.add(shop)
            db.flush()
        shops[name] = shop

    # Products (idempotent by name)
    created = 0
    for name, description, price, stock, rating, cat_name, shop_name in PRODUCTS:
        existing = db.query(Product).filter(Product.name == name).first()
        if existing:
            continue
        db.add(
            Product(
                name=name,
                description=description,
                price=price,
                stock=stock,
                rating=rating,
                category_id=categories[cat_name].id,
                shop_id=shops[shop_name].id,
            )
        )
        created += 1

    db.commit()
    total_products = db.query(Product).count()
    return {
        "users": len(users),
        "categories": len(categories),
        "shops": len(shops),
        "products_created": created,
        "products_total": total_products,
    }


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        result = seed_db(db)
        print(f"Seeded: {result}")
    finally:
        db.close()
