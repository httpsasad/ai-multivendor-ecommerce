import { useEffect, useState } from 'react'
import ProductCard from '../components/ProductCard.jsx'
import { catalogApi, mlApi } from '../api.js'

function asList(data) {
  if (Array.isArray(data)) return data
  return data?.products || data?.items || data?.results || []
}

export default function Home({ search, onSearchChange, onOpenProduct, onAddToCart, user }) {
  const [products, setProducts] = useState([])
  const [categories, setCategories] = useState([])
  const [categoryId, setCategoryId] = useState('')
  const [minPrice, setMinPrice] = useState('')
  const [maxPrice, setMaxPrice] = useState('')
  const [sort, setSort] = useState('')
  const [trending, setTrending] = useState([])
  const [forYou, setForYou] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    catalogApi.categories().then((d) => setCategories(asList(d))).catch(() => setCategories([]))
  }, [])

  useEffect(() => {
    setLoading(true)
    setError('')
    catalogApi.products({ search, category_id: categoryId, min_price: minPrice, max_price: maxPrice, sort })
      .then((d) => setProducts(asList(d)))
      .catch((e) => setError(e.message || 'Could not load products. Is the backend running at http://localhost:8000?'))
      .finally(() => setLoading(false))
  }, [search, categoryId, minPrice, maxPrice, sort])

  useEffect(() => {
    mlApi.trending().then((d) => setTrending(asList(d))).catch(() => setTrending([]))
    if (user) {
      mlApi.forYou().then((d) => setForYou(asList(d))).catch(() => setForYou([]))
    } else {
      setForYou([])
    }
  }, [user])

  return (
    <div>
      <h1>Shop the marketplace</h1>
      <p className="muted">Products from every vendor, with AI recommendations powered by TF-IDF similarity.</p>

      <div className="filters">
        <input value={search} onChange={(e) => onSearchChange(e.target.value)} placeholder="Search products…" aria-label="Search" />
        <select value={categoryId} onChange={(e) => setCategoryId(e.target.value)} aria-label="Category">
          <option value="">All categories</option>
          {categories.map((c) => (
            <option key={c.id} value={c.id}>{c.name}</option>
          ))}
        </select>
        <input type="number" min="0" value={minPrice} onChange={(e) => setMinPrice(e.target.value)} placeholder="Min price" aria-label="Min price" />
        <input type="number" min="0" value={maxPrice} onChange={(e) => setMaxPrice(e.target.value)} placeholder="Max price" aria-label="Max price" />
        <select value={sort} onChange={(e) => setSort(e.target.value)} aria-label="Sort">
          <option value="">Sort: featured</option>
          <option value="price_asc">Price: low to high</option>
          <option value="price_desc">Price: high to low</option>
          <option value="newest">Newest</option>
          <option value="name">Name</option>
        </select>
      </div>

      {error && <div className="error">{error}</div>}
      {loading && <p>Loading products…</p>}
      {!loading && !error && products.length === 0 && <p>No products match those filters yet.</p>}

      <div className="grid">
        {products.map((p) => (
          <ProductCard key={p.id} product={p} onOpen={(prod) => onOpenProduct(prod.id)} onAddToCart={onAddToCart} />
        ))}
      </div>

      {forYou.length > 0 && (
        <section style={{ marginTop: 32 }}>
          <h2>Recommended for you</h2>
          <div className="grid">
            {forYou.map((p) => (
              <ProductCard key={p.id} product={p} onOpen={(prod) => onOpenProduct(prod.id)} onAddToCart={onAddToCart} />
            ))}
          </div>
        </section>
      )}

      {trending.length > 0 && (
        <section style={{ marginTop: 32 }}>
          <h2>Trending now</h2>
          <div className="grid">
            {trending.map((p) => (
              <ProductCard key={p.id} product={p} onOpen={(prod) => onOpenProduct(prod.id)} onAddToCart={onAddToCart} />
            ))}
          </div>
        </section>
      )}
    </div>
  )
}
