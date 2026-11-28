from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..auth import require_role
from ..database import get_db
from ..models import Order, Product, Shop, User
from ..schemas import OrderOut, RoleUpdate, UserOut

router = APIRouter()


@router.get("/stats")
def admin_stats(db: Session = Depends(get_db), user: User = Depends(require_role("admin"))):
    total_revenue = db.query(func.coalesce(func.sum(Order.total_amount), 0)).scalar() or 0
    return {
        "total_users": db.query(User).count(),
        "total_products": db.query(Product).count(),
        "total_orders": db.query(Order).count(),
        "total_shops": db.query(Shop).count(),
        "total_revenue": round(float(total_revenue), 2),
        "users_by_role": {
            role: db.query(User).filter(User.role == role).count()
            for role in ("customer", "seller", "admin")
        },
    }


@router.get("/users", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), user: User = Depends(require_role("admin"))):
    return db.query(User).order_by(User.id).all()


@router.put("/users/{user_id}/role", response_model=UserOut)
def update_user_role(
    user_id: int,
    payload: RoleUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_role("admin")),
):
    if payload.role not in ("customer", "seller", "admin"):
        raise HTTPException(status_code=400, detail="Invalid role")
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    target.role = payload.role
    db.commit()
    db.refresh(target)
    return target


@router.get("/orders", response_model=list[OrderOut])
def list_all_orders(db: Session = Depends(get_db), user: User = Depends(require_role("admin"))):
    return db.query(Order).order_by(Order.created_at.desc()).all()
