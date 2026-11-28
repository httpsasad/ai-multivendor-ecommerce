from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..ml.recommender import get_price_trend, get_recommendations, get_trending
from ..models import CartItem, Order, OrderItem, Product, User
from ..schemas import ProductOut

router = APIRouter()


@router.get("/recommendations", response_model=list[ProductOut])
def recommendations(
    product_id: int | None = None,
    limit: int = Query(default=5, ge=1, le=20),
    db: Session = Depends(get_db),
):
    return get_recommendations(db, product_id=product_id, limit=limit)


@router.get("/recommendations/for-you", response_model=list[ProductOut])
def recommendations_for_you(
    limit: int = Query(default=5, ge=1, le=20),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    # Base on the most recent product in the user's cart or orders.
    product_id = None
    cart_item = (
        db.query(CartItem)
        .filter(CartItem.user_id == user.id)
        .order_by(CartItem.id.desc())
        .first()
    )
    if cart_item:
        product_id = cart_item.product_id
    else:
        order = (
            db.query(Order)
            .filter(Order.user_id == user.id)
            .order_by(Order.created_at.desc())
            .first()
        )
        if order and order.items:
            product_id = order.items[-1].product_id
    return get_recommendations(db, product_id=product_id, limit=limit)


@router.get("/trending", response_model=list[ProductOut])
def trending(limit: int = Query(default=5, ge=1, le=20), db: Session = Depends(get_db)):
    return get_trending(db, limit=limit)


@router.get("/price-trend/{product_id}")
def price_trend(product_id: int, db: Session = Depends(get_db)):
    result = get_price_trend(db, product_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return result
