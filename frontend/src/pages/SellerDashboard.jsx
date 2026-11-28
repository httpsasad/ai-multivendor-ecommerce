import { useEffect, useState } from 'react'
import { catalogApi, sellerApi } from '../api.js'

function asList(data) {
  if (Array.isArray(data)) return data
  return data?.products || data?.orders || data?.items || []
}

const emptyForm = { name: '', description: '', price: '', stock: '', category_id: '', image_url: '' }

export default function SellerDashboard({ user, onOpenProduct }) {
  const [stats, setStats] = useState(null)
  const [products, setProducts] = useState([])
  const [orders, setOrders] = useState([])
  const [categories, setCategories] = useState([])
  const [shops, setShops] = useState([])
  const [form, setForm] = useState(emptyForm)
  const [shopForm, setShopForm] = useState({ name: '', description: '' })
  const [editingId, setEditingId] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const [dash, prods, ords, cats, shopList] = await Promise.allSettled([
        sellerApi.dashboard(), sellerApi.products(), sellerApi.orders(),
        catalogApi.categories(), catalogApi.shops(),
      ])
      if (dash.status === 'fulfilled') setStats(dash.value)
      if (prods.status === 'fulfilled') setProducts(asList(prods.value))
      if (ords.status === 'fulfilled') setOrders(asList(ords.value))
      if (cats.status === 'fulfilled') setCategories(asList(cats.value))
      if (shopList.status === 'fulfilled') setShops(asList(shopList.value))
    } catch (e) {
      setError(e.message || 'Could not load seller dashboard.')
    } finally { setLoading(false) }
  }

  useEffect(() => { load() }, []) // eslint-disable-line react-hooks/exhaustive-deps

  const submitProduct = async (e) => {
    e.preventDefault()
    setError(''); setNotice('')
    const payload = {
      ...form,
      price: Number(form.price),
      stock: Number(form.stock || 0),
      category_id: form.category_id ? Number(form.category_id) : undefined,
    }
    try {
      if (editingId) {
        await catalogApi.updateProduct(editingId, payload)
        setNotice('Product updated.')
      } else {
        await catalogApi.createProduct(payload)
        setNotice('Product created.')
      }
      setForm(emptyForm); setEditingId(null); load()
    } catch (err) { setError(err.message || 'Could not save product.') }
  }

  const startEdit = (p) => {
    setEditingId(p.id)
    setForm({
      name: p.name || '', description: p.description || '', price: String(p.price ?? ''),
      stock: String(p.stock ?? ''), category_id: String(p.category_id ?? p.category?.id ?? ''),
      image_url: p.image_url || p.image || '',
    })
    window.scrollTo(0, 0)
  }

  const removeProduct = async (id) => {
    if (!window.confirm('Delete this product?')) return
    await catalogApi.deleteProduct(id)
    setNotice('Product deleted.')
    load()
  }

  const createShop = async (e) => {
    e.preventDefault()
    try {
      await catalogApi.createShop(shopForm)
      setNotice('Shop created.')
      setShopForm({ name: '', description: '' })
      load()
    } catch (err) { setError(err.message || 'Could not create shop.') }
  }

  if (!user) return <div><h1>Seller dashboard</h1><p>Please log in as a seller.</p></div>
  if (loading) return <p>Loading seller dashboard…</p>

  const revenue = stats?.total_revenue ?? stats?.revenue ?? orders.reduce((s, o) => s + Number(o.total_amount ?? o.total ?? 0), 0)

  return (
    <div>
      <h1>Seller dashboard</h1>
      {error && <div className="error">{error}</div>}
      {notice && <div className="success">{notice}</div>}
      <div className="stat-grid">
        <div className="stat"><span className="muted">Revenue</span><b>${Number(revenue || 0).toFixed(2)}</b></div>
        <div className="stat"><span className="muted">Products</span><b>{stats?.total_products ?? products.length}</b></div>
        <div className="stat"><span className="muted">Orders</span><b>{stats?.total_orders ?? orders.length}</b></div>
        <div className="stat"><span className="muted">Shops</span><b>{shops.length}</b></div>
      </div>

      {shops.length === 0 && (
        <form className="form" onSubmit={createShop}>
          <h2>Create your shop first</h2>
          <label>Shop name<input value={shopForm.name} onChange={(e) => setShopForm({ ...shopForm, name: e.target.value })} required /></label>
          <label>Description<input value={shopForm.description} onChange={(e) => setShopForm({ ...shopForm, description: e.target.value })} /></label>
          <button className="btn" type="submit" style={{ marginTop: 12 }}>Create shop</button>
        </form>
      )}

      <h2>{editingId ? 'Edit product' : 'Add product'}</h2>
      <form className="form" onSubmit={submitProduct}>
        <label>Name<input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required /></label>
        <label>Description<textarea value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} rows={3} /></label>
        <label>Price ($)<input type="number" step="0.01" min="0" value={form.price} onChange={(e) => setForm({ ...form, price: e.target.value })} required /></label>
        <label>Stock<input type="number" min="0" value={form.stock} onChange={(e) => setForm({ ...form, stock: e.target.value })} /></label>
        <label>Category
          <select value={form.category_id} onChange={(e) => setForm({ ...form, category_id: e.target.value })}>
            <option value="">—</option>
            {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
        </label>
        <label>Image URL<input value={form.image_url} onChange={(e) => setForm({ ...form, image_url: e.target.value })} placeholder="https://…" /></label>
        <div style={{ display: 'flex', gap: 8, marginTop: 12 }}>
          <button className="btn" type="submit">{editingId ? 'Save changes' : 'Add product'}</button>
          {editingId && <button className="btn secondary" type="button" onClick={() => { setEditingId(null); setForm(emptyForm) }}>Cancel</button>}
        </div>
      </form>

      <h2 style={{ marginTop: 32 }}>Your inventory</h2>
      {products.length === 0 ? <p>No products yet.</p> : (
        <table className="table">
          <thead><tr><th>Name</th><th>Price</th><th>Stock</th><th></th></tr></thead>
          <tbody>
            {products.map((p) => (
              <tr key={p.id}>
                <td><a href="#" onClick={(e) => { e.preventDefault(); onOpenProduct(p.id) }}>{p.name}</a></td>
                <td>${Number(p.price ?? 0).toFixed(2)}</td>
                <td>{p.stock}</td>
                <td style={{ display: 'flex', gap: 8 }}>
                  <button className="btn secondary" onClick={() => startEdit(p)}>Edit</button>
                  <button className="btn danger" onClick={() => removeProduct(p.id)}>Delete</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      <h2 style={{ marginTop: 32 }}>Sales / orders</h2>
      {orders.length === 0 ? <p>No orders yet.</p> : (
        <table className="table">
          <thead><tr><th>Order</th><th>Status</th><th>Total</th><th>Date</th></tr></thead>
          <tbody>
            {orders.map((o) => (
              <tr key={o.id}>
                <td>#{o.id}</td><td>{o.status}</td>
                <td>${Number(o.total_amount ?? o.total ?? 0).toFixed(2)}</td>
                <td>{o.created_at ? new Date(o.created_at).toLocaleDateString() : ''}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  )
}
