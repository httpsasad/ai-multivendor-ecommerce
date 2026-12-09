"""DukaanAgent demo endpoints (CPCX 2026).

Mounted at /api/dukaanagent. Built on top of the existing multivendor
platform — reuses Product/Order/Shop/User, the seed data and the auth
system. Nothing here rewrites the core shop.

Honest labels, enforced in every response:
* listing generation = "heuristic-demo" (no live vision/LLM call)
* courier slip = DEMO (no real booking, no courier API call)
* COD risk = rule-based demo score (weights in backend/dukaanagent.py)
* dashboard margin / returns-prevented = labelled estimates
"""

import json
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import dukaanagent as da
from ..auth import get_current_user, require_role
from ..database import get_db
from ..models import Category, CodRiskAssessment, Order, OrderItem, Product, Shop, User
from ..schemas import ProductOut
from .orders import _seller_order_ids

router = APIRouter()

_CHAT_CONTEXT: dict[str, int] = {}  # session_id -> last product id (demo only)
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB, same as the platform's photo limit

DEMO_CUSTOMER_EMAIL = "customer@demo.com"
DEMO_SHOP_NAME = "DukaanAgent Demo Store"

# 12 real Pakistani demo products (PKR prices). Seeded via /seed-pakistani.
PAKISTANI_PRODUCTS = [
    ("Ladies Lawn 3pc Suit", "Unstitched lawn 3-piece suit, floral print, summer collection.", 2499.0, 40, 4.7, "Fashion"),
    ("Embroidered Kurti", "Cotton embroidered kurti, medium size, daily wear.", 1899.0, 60, 4.6, "Fashion"),
    ("Men's Shalwar Kameez", "Wash-n-wear shalwar kameez for men, stitched, summer fabric.", 2799.0, 35, 4.6, "Fashion"),
    ("Cotton Abaya", "Black cotton abaya with matching hijab, comfortable daily wear.", 3499.0, 25, 4.8, "Fashion"),
    ("GlowUp Vitamin C Serum", "30ml vitamin C serum for glowing skin, made for Pakistani weather.", 1499.0, 80, 4.6, "Beauty"),
    ("Herbal Face Cream", "Herbal moisturising face cream with natural ingredients.", 1199.0, 90, 4.5, "Beauty"),
    ("Running Sneakers", "Lightweight breathable running sneakers, comfortable for daily use.", 3999.0, 45, 4.7, "Sports"),
    ("Cricket Bat", "Kashmir willow cricket bat, full size, ready to play.", 2999.0, 30, 4.5, "Sports"),
    ("Wireless Earbuds", "Bluetooth 5.3 wireless earbuds with charging case, 20-hour battery.", 2999.0, 70, 4.5, "Electronics"),
    ("FitPak Smart Watch", "Fitness smart watch with heart-rate tracking and 7-day battery.", 4999.0, 40, 4.7, "Electronics"),
    ("Ceramic Dinner Set", "18-piece ceramic dinner set for family dining.", 5999.0, 20, 4.7, "Home & Kitchen"),
    ("King-Size Cotton Bed Sheet Set", "King-size 400-thread-count cotton bed sheet set with pillowcases.", 2499.0, 50, 4.6, "Home & Kitchen"),
]

MARGIN_ASSUMPTION = 0.20  # estimated gross margin — see dashboard note


@router.get("")
def dukaanagent_info():
    return {
        "name": "DukaanAgent",
        "tagline": "Agentic-AI store manager for Pakistani e-commerce sellers",
        "generation_mode": "heuristic-demo",
        "honest_labels": {
            "listing": "Local heuristic demo — no live vision/LLM call.",
            "courier": "Demo slip only — no real booking.",
            "cod_risk": "Rule-based demo score, not a trained model.",
            "margin": "Estimate at 20% assumed gross margin.",
            "returns_prevented": "Estimate = red-risk COD orders held for review.",
        },
        "endpoints": [
            "POST /listing/generate",
            "POST /chat",
            "POST /cod-risk",
            "POST /cod/confirm",
            "POST /seed-pakistani",
            "GET /dashboard",
            "GET /demo-products",
        ],
    }


# --------------------------------------------------------------------------
# (a) Photo -> listing
# --------------------------------------------------------------------------

@router.post("/listing/generate")
def generate_listing(
    hint: str = Form(default=""),
    category_id: Optional[int] = Form(default=None),
    image: UploadFile | None = File(default=None),
    db: Session = Depends(get_db),
):
    filename = image.filename if image else None
    image_info: dict = {"provided": False}
    if image is not None:
        data = image.file.read()
        if len(data) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=400, detail="Photo 5 MB se bari hai (max 5 MB).")
        image_info = {"provided": True, "filename": filename, "bytes": len(data)}
        try:
            from PIL import Image
            import io

            with Image.open(io.BytesIO(data)) as im:
                image_info.update({"format": im.format, "width": im.width, "height": im.height})
        except Exception:
            image_info["note"] = "Image dimensions nahi parh sake — file phir bhi accept hui."

    category = None
    if category_id is not None:
        category = db.query(Category).filter(Category.id == category_id).first()
        if not category:
            raise HTTPException(status_code=404, detail="Category not found")

    if category is None:
        guessed, _matched = da.guess_category(f"{hint} {filename or ''}")
        if guessed:
            category = db.query(Category).filter(Category.name == guessed).first()

    avg_price = None
    if category is not None:
        avg = (
            db.query(func.avg(Product.price))
            .filter(Product.category_id == category.id)
            .scalar()
        )
        avg_price = round(float(avg), 2) if avg else None

    listing = da.build_listing(
        hint=hint,
        filename=filename,
        category_name=category.name if category else None,
        category_avg_price=avg_price,
    )
    listing["category_id"] = category.id if category else None
    listing["image"] = image_info
    return listing


# --------------------------------------------------------------------------
# (b) Roman Urdu sales-agent chat
# --------------------------------------------------------------------------

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    product_id: Optional[int] = None


@router.post("/chat")
def chat(payload: ChatRequest, db: Session = Depends(get_db)):
    products = db.query(Product).all()
    context_product = None
    pid = payload.product_id
    if pid is None and payload.session_id:
        pid = _CHAT_CONTEXT.get(payload.session_id)
    if pid is not None:
        context_product = db.query(Product).filter(Product.id == pid).first()

    result = da.agent_reply(payload.message, products, context_product)
    if result.get("product_id") and payload.session_id:
        _CHAT_CONTEXT[payload.session_id] = result["product_id"]
    result["agent"] = "DukaanAgent (rule-based demo — live LLM nahi)"
    result["session_id"] = payload.session_id
    if result.get("product_id"):
        p = db.query(Product).filter(Product.id == result["product_id"]).first()
        if p:
            result["product"] = {"id": p.id, "name": p.name, "price": p.price, "stock": p.stock}
    return result


# --------------------------------------------------------------------------
# (c) COD risk score
# --------------------------------------------------------------------------

class CodRiskRequest(BaseModel):
    phone: str = ""
    city: str = ""
    address: str = ""
    order_value: float = Field(ge=0)
    quantity: int = Field(default=1, ge=1)
    is_new_number: bool = True
    prior_orders: int = Field(default=0, ge=0)


@router.post("/cod-risk")
def cod_risk(payload: CodRiskRequest):
    return da.score_cod_risk(
        phone=payload.phone,
        city=payload.city,
        address=payload.address,
        order_value=payload.order_value,
        quantity=payload.quantity,
        is_new_number=payload.is_new_number,
        prior_orders=payload.prior_orders,
    )


# --------------------------------------------------------------------------
# (d) COD confirm -> real order + risk assessment + DEMO courier slip
# --------------------------------------------------------------------------

class CodConfirmRequest(BaseModel):
    product_id: int
    quantity: int = Field(default=1, ge=1)
    customer_name: str
    phone: str
    city: str
    address: str
    is_new_number: bool = True
    prior_orders: int = Field(default=0, ge=0)


@router.post("/cod/confirm", status_code=201)
def confirm_cod(payload: CodConfirmRequest, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == payload.product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    if (product.stock or 0) < payload.quantity:
        raise HTTPException(status_code=400, detail=f"Not enough stock for {product.name}")

    total = round(product.price * payload.quantity, 2)
    risk = da.score_cod_risk(
        phone=payload.phone, city=payload.city, address=payload.address,
        order_value=total, quantity=payload.quantity,
        is_new_number=payload.is_new_number, prior_orders=payload.prior_orders,
    )

    customer = db.query(User).filter(User.email == DEMO_CUSTOMER_EMAIL).first()
    if not customer:
        raise HTTPException(status_code=500, detail="Demo customer account not seeded.")

    shipping = f"{payload.customer_name}, {payload.address}, {payload.city} — {payload.phone}"
    order = Order(
        order_number=f"DA-{uuid.uuid4().hex[:10].upper()}",
        user_id=customer.id,
        total_amount=total,
        status="pending",  # COD: unpaid until delivery
        shipping_address=shipping,
        payment_method="cod",
        payment_status="unpaid",
        source="dukaanagent",
    )
    db.add(order)
    db.flush()
    product.stock -= payload.quantity
    db.add(OrderItem(order_id=order.id, product_id=product.id,
                     quantity=payload.quantity, price=product.price))
    db.add(CodRiskAssessment(
        order_id=order.id, score=risk["score"], level=risk["level"],
        reasons=json.dumps(risk["reasons"], ensure_ascii=False),
        city=payload.city, phone_last4=payload.phone[-4:] if payload.phone else None,
    ))
    db.commit()
    db.refresh(order)

    slip = da.make_demo_courier_slip(order.order_number, payload.city)
    return {
        "order": {
            "id": order.id, "order_number": order.order_number,
            "total_amount": order.total_amount, "status": order.status,
            "payment_method": "cod", "payment_status": "unpaid",
            "product": {"id": product.id, "name": product.name, "price": product.price},
            "quantity": payload.quantity,
        },
        "risk": risk,
        "hold_for_review": risk["level"] == "red",
        "courier_slip": slip,
        "agent_message": (
            f"Shukriya {payload.customer_name}! Aapka COD order {order.order_number} "
            f"confirm ho gaya hai — {product.name} (Rs {total:,.0f}). "
            f"{'Risk RED hai, seller pehle aapko call kar ke confirm karega. ' if risk['level'] == 'red' else ''}"
            f"Delivery {slip['expected_delivery']} mein hogi, in sha Allah!"
        ),
    }


# --------------------------------------------------------------------------
# Seed 12 Pakistani demo products (PKR) — seller/admin only, idempotent
# --------------------------------------------------------------------------

@router.post("/seed-pakistani", response_model=list[ProductOut])
def seed_pakistani(db: Session = Depends(get_db),
                   user: User = Depends(require_role("seller", "admin"))):
    shop = db.query(Shop).filter(Shop.name == DEMO_SHOP_NAME).first()
    if not shop:
        shop = Shop(name=DEMO_SHOP_NAME,
                    description="DukaanAgent demo store — Pakistani products, PKR prices.",
                    owner_id=user.id)
        db.add(shop)
        db.flush()

    categories = {c.name: c for c in db.query(Category).all()}
    created = []
    for name, desc, price, stock, rating, cat_name in PAKISTANI_PRODUCTS:
        if db.query(Product).filter(Product.name == name).first():
            continue
        cat = categories.get(cat_name)
        p = Product(name=name, description=desc, price=price, stock=stock,
                    rating=rating, category_id=cat.id if cat else None,
                    shop_id=shop.id)
        db.add(p)
        db.flush()
        created.append(p)
    db.commit()
    for p in created:
        db.refresh(p)
    return created


@router.get("/demo-products", response_model=list[ProductOut])
def demo_products(db: Session = Depends(get_db)):
    shop = db.query(Shop).filter(Shop.name == DEMO_SHOP_NAME).first()
    if not shop:
        return []
    return db.query(Product).filter(Product.shop_id == shop.id).order_by(Product.id).all()


# --------------------------------------------------------------------------
# (e) DukaanAgent seller dashboard
# --------------------------------------------------------------------------

@router.get("/dashboard")
def dukaanagent_dashboard(db: Session = Depends(get_db),
                          user: User = Depends(require_role("seller", "admin"))):
    if user.role == "admin":
        order_ids = None  # all DukaanAgent orders
    else:
        order_ids = _seller_order_ids(user, db)

    q = db.query(Order).filter(Order.source == "dukaanagent")
    if order_ids is not None:
        q = q.filter(Order.id.in_(order_ids)) if order_ids else q.filter(Order.id == -1)
    orders = q.order_by(Order.created_at.desc()).all()

    revenue = round(sum(o.total_amount for o in orders if o.status != "cancelled"), 2)
    cod_orders = [o for o in orders if o.payment_method == "cod"]
    assessments = db.query(CodRiskAssessment).all()
    if order_ids is not None and order_ids:
        assessments = [a for a in assessments if a.order_id in order_ids]
    breakdown = {"green": 0, "amber": 0, "red": 0}
    for a in assessments:
        if a.level in breakdown:
            breakdown[a.level] += 1
    # Returns prevented (ESTIMATE): red-risk orders never shipped/delivered.
    shipped_ids = {o.id for o in orders if o.status in ("shipped", "delivered")}
    returns_prevented = len([a for a in assessments
                             if a.level == "red" and a.order_id not in shipped_ids])

    recent = []
    for o in orders[:10]:
        risk = next((a for a in assessments if a.order_id == o.id), None)
        recent.append({
            "id": o.id, "order_number": o.order_number,
            "total_amount": o.total_amount, "status": o.status,
            "payment_method": o.payment_method,
            "risk_level": risk.level if risk else None,
            "risk_score": risk.score if risk else None,
        })

    return {
        "total_orders": len(orders),
        "cod_orders": len(cod_orders),
        "revenue": revenue,
        "currency": "PKR (demo-store products; legacy catalogue uses USD-style prices — demo totals)",
        "estimated_margin": round(revenue * MARGIN_ASSUMPTION, 2),
        "margin_note": ("ESTIMATE: 20% assumed gross margin — real cost per product "
                        "set nahi hai. Faisla lene se pehle asli cost lagayein."),
        "returns_prevented_estimate": returns_prevented,
        "returns_prevented_note": ("ESTIMATE: red-risk COD orders jo ship nahi hue. "
                                   "Ye verified returns nahi hain."),
        "risk_breakdown": breakdown,
        "recent_orders": recent,
    }
