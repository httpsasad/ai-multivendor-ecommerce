from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..auth import get_current_user, require_role
from ..database import get_db
from ..models import Category, Product, Shop, User
from ..schemas import CategoryCreate, CategoryOut, ProductCreate, ProductOut, ProductUpdate

router = APIRouter()


# ---------- Categories ----------


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db)):
    return db.query(Category).order_by(Category.id).all()


@router.post("/categories", response_model=CategoryOut, status_code=201)
def create_category(
    payload: CategoryCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_role("admin")),
):
    if db.query(Category).filter(Category.name == payload.name).first():
        raise HTTPException(status_code=400, detail="Category already exists")
    cat = Category(name=payload.name, description=payload.description)
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


# ---------- Products ----------


@router.get("/products", response_model=list[ProductOut])
def list_products(
    search: str | None = None,
    category_id: int | None = None,
    shop_id: int | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
    sort: str | None = Query(default=None, pattern="^(price_asc|price_desc|newest)$"),
    db: Session = Depends(get_db),
):
    q = db.query(Product)
    if search:
        q = q.filter(
            or_(
                Product.name.ilike(f"%{search}%"),
                Product.description.ilike(f"%{search}%"),
            )
        )
    if category_id is not None:
        q = q.filter(Product.category_id == category_id)
    if shop_id is not None:
        q = q.filter(Product.shop_id == shop_id)
    if min_price is not None:
        q = q.filter(Product.price >= min_price)
    if max_price is not None:
        q = q.filter(Product.price <= max_price)
    if sort == "price_asc":
        q = q.order_by(Product.price.asc())
    elif sort == "price_desc":
        q = q.order_by(Product.price.desc())
    elif sort == "newest":
        q = q.order_by(Product.created_at.desc(), Product.id.desc())
    else:
        q = q.order_by(Product.id)
    return q.all()


@router.get("/products/{product_id}", response_model=ProductOut)
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@router.post("/products", response_model=ProductOut, status_code=201)
def create_product(
    payload: ProductCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_role("seller", "admin")),
):
    shop_id = payload.shop_id
    if user.role == "seller":
        # Seller must own the shop; default to their first shop if none given.
        if shop_id is not None:
            shop = db.query(Shop).filter(Shop.id == shop_id, Shop.owner_id == user.id).first()
            if not shop:
                raise HTTPException(status_code=403, detail="You do not own this shop")
        else:
            shop = db.query(Shop).filter(Shop.owner_id == user.id).first()
            if not shop:
                raise HTTPException(status_code=400, detail="Create a shop first")
            shop_id = shop.id
    if payload.category_id is not None and not db.query(Category).filter(Category.id == payload.category_id).first():
        raise HTTPException(status_code=400, detail="Category not found")
    product = Product(
        name=payload.name,
        description=payload.description,
        price=payload.price,
        stock=payload.stock,
        category_id=payload.category_id,
        shop_id=shop_id,
        image_url=payload.image_url,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


def _get_owned_product(product_id: int, user: User, db: Session) -> Product:
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    if user.role == "admin":
        return product
    shop = db.query(Shop).filter(Shop.id == product.shop_id, Shop.owner_id == user.id).first()
    if not shop:
        raise HTTPException(status_code=403, detail="You do not own this product")
    return product


@router.put("/products/{product_id}", response_model=ProductOut)
def update_product(
    product_id: int,
    payload: ProductUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_role("seller", "admin")),
):
    product = _get_owned_product(product_id, user, db)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(product, field, value)
    db.commit()
    db.refresh(product)
    return product


@router.delete("/products/{product_id}")
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_role("seller", "admin")),
):
    product = _get_owned_product(product_id, user, db)
    db.delete(product)
    db.commit()
    return {"detail": "Product deleted"}
