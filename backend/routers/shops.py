from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import require_role
from ..database import get_db
from ..models import Shop, User
from ..schemas import ShopCreate, ShopOut

router = APIRouter()


@router.get("", response_model=list[ShopOut])
@router.get("/", response_model=list[ShopOut])
def list_shops(db: Session = Depends(get_db)):
    return db.query(Shop).order_by(Shop.id).all()


@router.get("/{shop_id}", response_model=ShopOut)
def get_shop(shop_id: int, db: Session = Depends(get_db)):
    shop = db.query(Shop).filter(Shop.id == shop_id).first()
    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found")
    return shop


@router.post("", response_model=ShopOut, status_code=201)
@router.post("/", response_model=ShopOut, status_code=201)
def create_shop(
    payload: ShopCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_role("seller", "admin")),
):
    if db.query(Shop).filter(Shop.name == payload.name).first():
        raise HTTPException(status_code=400, detail="Shop name already exists")
    shop = Shop(name=payload.name, description=payload.description, owner_id=user.id)
    db.add(shop)
    db.commit()
    db.refresh(shop)
    return shop
