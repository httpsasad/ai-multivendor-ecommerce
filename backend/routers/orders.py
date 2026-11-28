import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import get_current_user, require_role
from ..database import get_db
from ..models import CartItem, Order, OrderItem, Product, Shop, User
from ..schemas import OrderCreate, OrderOut, OrderStatusUpdate

router = APIRouter()

VALID_STATUSES = ["pending", "paid", "processing", "shipped", "delivered", "cancelled"]

STATUS_TIMELINE = {
    "pending": ["Order placed"],
    "paid": ["Order placed", "Payment received"],
    "processing": ["Order placed", "Payment received", "Processing"],
    "shipped": ["Order placed", "Payment received", "Processing", "Shipped"],
    "delivered": ["Order placed", "Payment received", "Processing", "Shipped", "Delivered"],
    "cancelled": ["Order placed", "Cancelled"],
}


def _seller_order_ids(user: User, db: Session) -> set[int]:
    shop_ids = [s.id for s in db.query(Shop).filter(Shop.owner_id == user.id).all()]
    if not shop_ids:
        return set()
    product_ids = [p.id for p in db.query(Product).filter(Product.shop_id.in_(shop_ids)).all()]
    if not product_ids:
        return set()
    return {
        row[0]
        for row in db.query(OrderItem.order_id)
        .filter(OrderItem.product_id.in_(product_ids))
        .distinct()
        .all()
    }


def _can_view_order(order: Order, user: User, db: Session) -> bool:
    if user.role == "admin" or order.user_id == user.id:
        return True
    if user.role == "seller":
        return order.id in _seller_order_ids(user, db)
    return False


@router.post("", response_model=OrderOut, status_code=201)
@router.post("/", response_model=OrderOut, status_code=201)
def create_order(
    payload: OrderCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    cart_items = db.query(CartItem).filter(CartItem.user_id == user.id).all()
    if not cart_items:
        raise HTTPException(status_code=400, detail="Cart is empty")
    total = 0.0
    for item in cart_items:
        product = db.query(Product).filter(Product.id == item.product_id).first()
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")
        if product.stock < item.quantity:
            raise HTTPException(
                status_code=400, detail=f"Not enough stock for {product.name}"
            )
        total += product.price * item.quantity

    order = Order(
        order_number=f"ORD-{uuid.uuid4().hex[:10].upper()}",
        user_id=user.id,
        total_amount=round(total, 2),
        status="paid",
        shipping_address=payload.shipping_address,
        payment_method=payload.payment_method,
        payment_status="paid",  # mock payment: paid on creation
    )
    db.add(order)
    db.flush()
    for item in cart_items:
        product = db.query(Product).filter(Product.id == item.product_id).first()
        product.stock -= item.quantity
        db.add(
            OrderItem(
                order_id=order.id,
                product_id=item.product_id,
                quantity=item.quantity,
                price=product.price,
            )
        )
    db.query(CartItem).filter(CartItem.user_id == user.id).delete()
    db.commit()
    db.refresh(order)
    return order


@router.get("", response_model=list[OrderOut])
@router.get("/", response_model=list[OrderOut])
def list_orders(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role == "admin":
        return db.query(Order).order_by(Order.created_at.desc()).all()
    if user.role == "seller":
        ids = _seller_order_ids(user, db)
        if not ids:
            return []
        return db.query(Order).filter(Order.id.in_(ids)).order_by(Order.created_at.desc()).all()
    return (
        db.query(Order)
        .filter(Order.user_id == user.id)
        .order_by(Order.created_at.desc())
        .all()
    )


@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if not _can_view_order(order, user, db):
        raise HTTPException(status_code=403, detail="Not allowed to view this order")
    return order


@router.put("/{order_id}/status", response_model=OrderOut)
def update_order_status(
    order_id: int,
    payload: OrderStatusUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_role("seller", "admin")),
):
    if payload.status not in VALID_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid status. Use one of {VALID_STATUSES}")
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if user.role == "seller" and order.id not in _seller_order_ids(user, db):
        raise HTTPException(status_code=403, detail="Not allowed to update this order")
    order.status = payload.status
    if payload.status == "paid":
        order.payment_status = "paid"
    if payload.status == "cancelled":
        order.payment_status = order.payment_status  # keep as-is
    db.commit()
    db.refresh(order)
    return order


@router.get("/{order_id}/tracking")
def get_tracking(order_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if not _can_view_order(order, user, db):
        raise HTTPException(status_code=403, detail="Not allowed to view this order")
    steps = STATUS_TIMELINE.get(order.status, ["Order placed"])
    timeline = [
        {"step": step, "completed": True, "timestamp": order.created_at.isoformat() if order.created_at else None}
        for step in steps
    ]
    return {
        "order_id": order.id,
        "order_number": order.order_number,
        "status": order.status,
        "payment_status": order.payment_status,
        "timeline": timeline,
    }


@router.post("/{order_id}/pay", response_model=OrderOut)
def pay_order(order_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if not _can_view_order(order, user, db):
        raise HTTPException(status_code=403, detail="Not allowed to pay this order")
    order.payment_status = "paid"
    if order.status == "pending":
        order.status = "paid"
    db.commit()
    db.refresh(order)
    return order
