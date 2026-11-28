export default function ProductCard({ product, onOpen, onAddToCart }) {
  const price = Number(product.price ?? 0)
  const image = product.image_url || product.image || ''
  return (
    <article className="card">
      {image ? <img src={image} alt={product.name} onClick={() => onOpen?.(product)} /> : null}
      <h3 style={{ margin: '10px 0 4px', cursor: 'pointer' }} onClick={() => onOpen?.(product)}>
        {product.name}
      </h3>
      <p className="muted">{product.description ? product.description.slice(0, 90) : ''}</p>
      <p className="price">${price.toFixed(2)}</p>
      <p className="muted">
        {product.shop_name || product.shop?.name ? `Shop: ${product.shop_name || product.shop.name}` : ''}
        {product.stock !== undefined ? ` · Stock: ${product.stock}` : ''}
      </p>
      <div style={{ display: 'flex', gap: 8 }}>
        <button className="btn secondary" onClick={() => onOpen?.(product)}>View</button>
        <button className="btn" onClick={() => onAddToCart?.(product)}>Add to cart</button>
      </div>
    </article>
  )
}
