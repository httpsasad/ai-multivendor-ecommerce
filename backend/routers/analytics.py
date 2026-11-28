from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Category, Order, OrderItem, Product, User

router = APIRouter()


@router.get("/overview")
def overview(db: Session = Depends(get_db)):
    total_revenue = db.query(func.coalesce(func.sum(Order.total_amount), 0)).scalar() or 0
    return {
        "total_revenue": round(float(total_revenue), 2),
        "total_orders": db.query(Order).count(),
        "total_products": db.query(Product).count(),
        "total_users": db.query(User).count(),
        "orders_by_status": {
            row[0]: row[1]
            for row in db.query(Order.status, func.count(Order.id)).group_by(Order.status).all()
        },
    }


@router.get("/top-products")
def top_products(db: Session = Depends(get_db), limit: int = 5):
    rows = (
        db.query(
            OrderItem.product_id,
            func.sum(OrderItem.quantity).label("total_sold"),
            func.sum(OrderItem.price * OrderItem.quantity).label("revenue"),
        )
        .group_by(OrderItem.product_id)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(limit)
        .all()
    )
    by_id = {p.id: p for p in db.query(Product).all()}
    result = []
    for product_id, total_sold, revenue in rows:
        p = by_id.get(product_id)
        if p:
            result.append(
                {
                    "product_id": p.id,
                    "name": p.name,
                    "price": p.price,
                    "total_sold": int(total_sold),
                    "revenue": round(float(revenue or 0), 2),
                }
            )
    if not result:
        # No sales yet: fall back to highest-rated products
        for p in db.query(Product).order_by(Product.rating.desc()).limit(limit).all():
            result.append(
                {"product_id": p.id, "name": p.name, "price": p.price, "total_sold": 0, "revenue": 0.0}
            )
    return result


@router.get("/category-sales")
def category_sales(db: Session = Depends(get_db)):
    rows = (
        db.query(
            Category.id,
            Category.name,
            func.coalesce(func.sum(OrderItem.quantity), 0).label("total_sold"),
            func.coalesce(func.sum(OrderItem.price * OrderItem.quantity), 0).label("revenue"),
        )
        .join(Product, Product.category_id == Category.id)
        .join(OrderItem, OrderItem.product_id == Product.id)
        .group_by(Category.id, Category.name)
        .all()
    )
    sold_by_cat = {r[0]: r for r in rows}
    return [
        {
            "category_id": c.id,
            "category_name": c.name,
            "total_sold": int(sold_by_cat[c.id][2]) if c.id in sold_by_cat else 0,
            "revenue": round(float(sold_by_cat[c.id][3]), 2) if c.id in sold_by_cat else 0.0,
        }
        for c in db.query(Category).order_by(Category.id).all()
    ]
