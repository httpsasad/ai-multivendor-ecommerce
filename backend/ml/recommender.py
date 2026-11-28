"""TF-IDF content-based recommendations, trending products and price trends."""

from sqlalchemy import func
from sqlalchemy.orm import Session

from ..models import Category, OrderItem, Product


def _product_text(product: Product) -> str:
    category_name = product.category.name if product.category else ""
    return f"{product.name} {product.description or ''} {category_name}"


def get_recommendations(db: Session, product_id: int | None = None, limit: int = 5) -> list[Product]:
    """Content-based recommendations via TF-IDF + cosine similarity.

    If product_id is given, return products most similar to it.
    Otherwise fall back to trending products.
    """
    products = db.query(Product).all()
    if not products:
        return []
    if product_id is None:
        return get_trending(db)[:limit]

    target = next((p for p in products if p.id == product_id), None)
    if target is None:
        return get_trending(db)[:limit]
    if len(products) <= 1:
        return []

    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity

        texts = [_product_text(p) for p in products]
        tfidf = TfidfVectorizer(stop_words="english").fit_transform(texts)
        target_idx = products.index(target)
        sims = cosine_similarity(tfidf[target_idx], tfidf).flatten()
        ranked = sorted(
            [(float(sims[i]), products[i]) for i in range(len(products)) if i != target_idx],
            key=lambda x: x[0],
            reverse=True,
        )
        return [p for _, p in ranked[:limit]]
    except Exception:
        # Fallback: same-category products first, then highest rated.
        same = [p for p in products if p.id != product_id and p.category_id == target.category_id]
        others = [p for p in products if p.id != product_id and p.category_id != target.category_id]
        same.sort(key=lambda p: p.rating or 0, reverse=True)
        others.sort(key=lambda p: p.rating or 0, reverse=True)
        return (same + others)[:limit]


def get_trending(db: Session, limit: int = 5) -> list[Product]:
    """Products ranked by number of order items sold; falls back to rating/newest."""
    counts = (
        db.query(OrderItem.product_id, func.count(OrderItem.id).label("sold"))
        .group_by(OrderItem.product_id)
        .order_by(func.count(OrderItem.id).desc())
        .limit(limit)
        .all()
    )
    if counts:
        by_id = {p.id: p for p in db.query(Product).all()}
        ordered = [by_id[pid] for pid, _ in counts if pid in by_id]
        if len(ordered) < limit:
            seen = {p.id for p in ordered}
            rest = (
                db.query(Product)
                .filter(~Product.id.in_(seen))
                .order_by(Product.rating.desc(), Product.created_at.desc())
                .limit(limit - len(ordered))
                .all()
            )
            ordered.extend(rest)
        return ordered[:limit]
    return (
        db.query(Product)
        .order_by(Product.rating.desc(), Product.created_at.desc())
        .limit(limit)
        .all()
    )


def get_price_trend(db: Session, product_id: int) -> dict | None:
    """Compare a product's price with its category average."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        return None
    avg = (
        db.query(func.avg(Product.price))
        .filter(Product.category_id == product.category_id)
        .scalar()
    )
    category_avg = round(float(avg), 2) if avg else float(product.price)
    if category_avg:
        pct = round((product.price - category_avg) / category_avg * 100, 2)
    else:
        pct = 0.0
    if pct > 10:
        trend = "above_average"
    elif pct < -10:
        trend = "below_average"
    else:
        trend = "around_average"
    return {
        "product_id": product.id,
        "product_name": product.name,
        "price": product.price,
        "category_id": product.category_id,
        "category_name": product.category.name if product.category else None,
        "category_avg_price": category_avg,
        "price_vs_avg_pct": pct,
        "trend": trend,
    }
