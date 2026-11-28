import { useEffect, useState } from 'react'
import { adminApi, analyticsApi, catalogApi } from '../api.js'

function asList(data) {
  if (Array.isArray(data)) return data
  return data?.users || data?.orders || data?.products || data?.items || []
}

export default function AdminPanel({ user }) {
  const [stats, setStats] = useState(null)
  const [users, setUsers] = useState([])
  const [orders, setOrders] = useState([])
  const [products, setProducts] = useState([])
  const [topProducts, setTopProducts] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  useEffect(() => {
    const load = async () => {
      try {
        const [s, u, o, p, overview, top] = await Promise.allSettled([
          adminApi.stats(), adminApi.users(), adminApi.orders(),
          catalogApi.products({}), analyticsApi.overview(), analyticsApi.topProducts(),
        ])
        if (s.status === 'fulfilled') setStats(s.value)
        if (u.status === 'fulfilled') setUsers(asList(u.value))
        if (o.status === 'fulfilled') setOrders(asList(o.value))
        if (p.status === 'fulfilled') setProducts(asList(p.value))
        if (overview.status === 'fulfilled') setStats((prev) => ({ ...(overview.value || {}), ...(prev || {}) }))
        if (top.status === 'fulfilled') setTopProducts(asList(top.value))
      } catch (e) {
        setError(e.message || 'Could not load admin data.')
      } finally { setLoading(false) }
    }
    load()
  }, [])

  const deleteProduct = async (id) => {
    if (!window.confirm('Delete this product? This moderates it off the marketplace.')) return
    try {
      await catalogApi.deleteProduct(id)
      setProducts((ps) => ps.filter((p) => p.id !== id))
      setNotice('Product deleted.')
    } catch (e) { setError(e.message || 'Could not delete product.') }
  }

  if (!user) return <div><h1>Admin panel</h1><p>Please log in as an admin.</p></div>
  if (user.role !== 'admin') return <div><h1>Admin panel</h1><p>Admin access only.</p></div>
  if (loading) return <p>Loading admin panel…</p>

  return (
    <div>
      <h1>Admin panel</h1>
      {error && <div className="error">{error}</div>}
      {notice && <div className="success">{notice}</div>}
      <div className="stat-grid">
        <div className="stat"><span className="muted">Users</span><b>{stats?.total_users ?? stats?.users ?? users.length}</b></div>
        <div className="stat"><span className="muted">Products</span><b>{stats?.total_products ?? stats?.products ?? products.length}</b></div>
        <div className="stat"><span className="muted">Orders</span><b>{stats?.total_orders ?? stats?.orders ?? orders.length}</b></div>
        <div className="stat"><span className="muted">Revenue</span><b>${Number(stats?.total_revenue ?? stats?.revenue ?? 0).toFixed(2)}</b></div>
      </div>

      <h2>Top products (analytics)</h2>
      {topProducts.length === 0 ? <p className="muted">No analytics data yet.</p> : (
        <ul>{topProducts.map((p, i) => <li key={p.id || i}>{p.name || p.product_name} — {p.sales ?? p.total_sold ?? p.count ?? ''} sold</li>)}</ul>
      )}

      <h2>Users</h2>
      <table className="table">
        <thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Joined</th></tr></thead>
        <tbody>
          {users.map((u) => (
            <tr key={u.id}><td>{u.full_name || u.name || '—'}</td><td>{u.email}</td><td>{u.role}</td><td>{u.created_at ? new Date(u.created_at).toLocaleDateString() : ''}</td></tr>
          ))}
        </tbody>
      </table>

      <h2 style={{ marginTop: 24 }}>Orders</h2>
      <table className="table">
        <thead><tr><th>Order</th><th>User</th><th>Status</th><th>Total</th></tr></thead>
        <tbody>
          {orders.map((o) => (
            <tr key={o.id}><td>#{o.id}</td><td>{o.user?.email || o.user_id || ''}</td><td>{o.status}</td><td>${Number(o.total_amount ?? o.total ?? 0).toFixed(2)}</td></tr>
          ))}
        </tbody>
      </table>

      <h2 style={{ marginTop: 24 }}>Product moderation</h2>
      <table className="table">
        <thead><tr><th>Product</th><th>Price</th><th>Stock</th><th></th></tr></thead>
        <tbody>
          {products.map((p) => (
            <tr key={p.id}><td>{p.name}</td><td>${Number(p.price ?? 0).toFixed(2)}</td><td>{p.stock}</td><td><button className="btn danger" onClick={() => deleteProduct(p.id)}>Delete</button></td></tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
