import { useEffect, useState } from 'react'
import ProductCard from '../components/ProductCard.jsx'
import { cartApi, catalogApi, mlApi } from '../api.js'

function asList(data) {
  if (Array.isArray(data)) return data
  return data?.products || data?.items || data?.results || []
}

export default function ProductDetail({ productId, onAddToCart, onBack, onOpenProduct }) {
  const [product, setProduct] = useState(null)
  const [qty, setQty] = useState(1)
  const [recs, setRecs] = useState([])
  const [priceTrend, setPriceTrend] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!productId) return
    setLoading(true)
    setError('')
    catalogApi.product(productId)
      .then(setProduct)
      .catch((e) => setError(e.message || 'Could not load product.'))
      .finally(() => setLoading(false))
    mlApi.recommendations({ product_id: productId, limit: 5 })
      .then((d) => setRecs(asList(d))).catch(() => setRecs([]))
    mlApi.priceTrend(productId)
      .then(setPriceTrend).catch(() => setPriceTrend(null))
  }, [productId])

  if (loading) return <p>Loading product…</p>
  if (error || !product) return <div><div className="error">{error || 'Product not found.'}</div><button className="btn secondary" onClick={onBack}>← Back</button></div>

  const price = Number(product.price ?? 0)
  const trend = priceTrend?.trend || priceTrend?.direction || priceTrend?.summary || null
  const history = priceTrend?.history || priceTrend?.points || priceTrend?.prices || []

  return (
    <div>
      <button className="btn secondary" onClick={onBack}>← Back to shop</button>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 24, marginTop: 16 }} className="detail-grid">
        <div>
          {(product.image_url || product.image) && <img src={product.image_url || product.image} alt={product.name} style={{ width: '100%', borderRadius: 12 }} />}
        </div>
        <div>
          <h1>{product.name}</h1>
          <p className="price">${price.toFixed(2)}</p>
          <p>{product.description}</p>
          <p className="muted">
            {product.stock !== undefined ? `Stock: ${product.stock}` : ''}
            {product.category ? ` · Category: ${product.category.name || product.category}` : ''}
            {product.shop_name || product.shop?.name ? ` · Shop: ${product.shop_name || product.shop.name}` : ''}
          </p>
          <label>Quantity
            <input type="number" min="1" value={qty} onChange={(e) => setQty(Math.max(1, Number(e.target.value) || 1))} />
          </label>
          <div style={{ display: 'flex', gap: 8, marginTop: 12 }}>
            <button className="btn" onClick={async () => {
              try {
                await cartApi.add(product.id, qty)
                onAddToCart(product, qty, true)
              } catch (e) {
                // e.g. not logged in: let App handle the redirect/notice.
                onAddToCart(product, qty, false)
              }
            }}>Add to cart</button>
          </div>
          {trend && <p className="muted" style={{ marginTop: 16 }}>Price trend: {String(trend)}</p>}
          {Array.isArray(history) && history.length > 0 && (
            <div style={{ marginTop: 12 }}>
              <h3>Price history</h3>
              <ul>
                {history.map((h, i) => (
                  <li key={i}>{typeof h === 'object' ? `${h.date || h.created_at || ''} — $${Number(h.price ?? h.value ?? 0).toFixed(2)}` : `$${Number(h).toFixed(2)}`}</li>
                ))}
              </ul>
            </div>
          )}
          {priceTrend && !trend && Array.isArray(history) && history.length === 0 && (
            <pre className="muted">{JSON.stringify(priceTrend, null, 2)}</pre>
          )}
        </div>
      </div>

      {recs.length > 0 && (
        <section style={{ marginTop: 32 }}>
          <h2>You may also like (AI recommendations)</h2>
          <div className="grid">
            {recs.filter((r) => r.id !== product.id).map((r) => (
              <ProductCard key={r.id} product={r} onOpen={(prod) => onOpenProduct(prod.id)} onAddToCart={onAddToCart} />
            ))}
          </div>
        </section>
      )}
    </div>
  )
}
