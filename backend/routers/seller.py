from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..auth import require_role
from ..database import get_db
from ..models import Order, OrderItem, Product, Shop, User
from ..schemas import OrderOut, ProductOut
from .orders import _seller_order_ids

router = APIRouter()


def _seller_shop_ids(user: User, db: Session) -> list[int]:
    return [s.id for s in db.query(Shop).filter(Shop.owner_id == user.id).all()]


@router.get("/dashboard")
def seller_dashboard(db: Session = Depends(get_db), user: User = Depends(require_role("seller", "admin"))):
    shop_ids = _seller_shop_ids(user, db)
    products = db.query(Product).filter(Product.shop_id.in_(shop_ids)).all() if shop_ids else []
    product_ids = [p.id for p in products]
    order_ids = _seller_order_ids(user, db)
    orders = db.query(Order).filter(Order.id.in_(order_ids)).all() if order_ids else []
    total_sales = round(sum(o.total_amount for o in orders if o.status != "cancelled"), 2)
    # Sales attributable to this seller's items (more accurate when an order spans shops)
    if product_ids:
        seller_sales = (
            db.query(func.coalesce(func.sum(OrderItem.price * OrderItem.quantity), 0))
            .filter(OrderItem.product_id.in_(product_ids))
            .scalar()
        )
        total_sales = round(float(seller_sales or 0), 2)
    low_stock = [p for p in products if p.stock < 10]
    recent = sorted(orders, key=lambda o: o.created_at or o.id, reverse=True)[:5]
    return {
        "total_sales": total_sales,
        "total_orders": len(orders),
        "total_products": len(products),
        "low_stock": [{"id": p.id, "name": p.name, "stock": p.stock} for p in low_stock],
        "low_stock_count": len(low_stock),
        "recent_orders": [
            {"id": o.id, "order_number": o.order_number, "total_amount": o.total_amount, "status": o.status}
            for o in recent
        ],
    }


@router.get("/orders", response_model=list[OrderOut])
def seller_orders(db: Session = Depends(get_db), user: User = Depends(require_role("seller", "admin"))):
    ids = _seller_order_ids(user, db)
    if not ids:
        return []
    return db.query(Order).filter(Order.id.in_(ids)).order_by(Order.created_at.desc()).all()


@router.get("/products", response_model=list[ProductOut])
def seller_products(db: Session = Depends(get_db), user: User = Depends(require_role("seller", "admin"))):
    shop_ids = _seller_shop_ids(user, db)
    if not shop_ids:
        return []
    return db.query(Product).filter(Product.shop_id.in_(shop_ids)).order_by(Product.id).all()
