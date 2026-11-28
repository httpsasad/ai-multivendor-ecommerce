import { useEffect, useState } from 'react'
import { orderApi } from '../api.js'

function asList(data) {
  if (Array.isArray(data)) return data
  return data?.orders || data?.items || []
}

export default function Orders({ onOpenProduct }) {
  const [orders, setOrders] = useState([])
  const [tracking, setTracking] = useState({})
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    orderApi.list()
      .then((d) => setOrders(asList(d)))
      .catch((e) => setError(e.message || 'Could not load orders.'))
      .finally(() => setLoading(false))
  }, [])

  const loadTracking = async (orderId) => {
    try {
      const data = await orderApi.tracking(orderId)
      setTracking((t) => ({ ...t, [orderId]: data }))
    } catch (e) {
      setTracking((t) => ({ ...t, [orderId]: { error: e.message } }))
    }
  }

  if (loading) return <p>Loading orders…</p>
  if (error) return <div className="error">{error}</div>

  return (
    <div>
      <h1>Your orders</h1>
      {orders.length === 0 && <p>No orders yet.</p>}
      {orders.map((o) => {
        const total = o.total_amount ?? o.total ?? o.items?.reduce((s, it) => s + Number(it.price ?? it.product?.price ?? 0) * Number(it.quantity || 1), 0)
        const t = tracking[o.id]
        return (
          <article key={o.id} className="card" style={{ marginBottom: 16 }}>
            <h3>Order #{o.id} — {o.status || 'placed'}</h3>
            <p className="muted">
              {o.created_at ? new Date(o.created_at).toLocaleString() : ''}
              {total !== undefined ? ` · Total: $${Number(total).toFixed(2)}` : ''}
              {o.shipping_address ? ` · Ship to: ${o.shipping_address}` : ''}
            </p>
            {o.items?.length > 0 && (
              <ul>
                {o.items.map((it, i) => (
                  <li key={i}>{it.product?.name || it.name || `Product ${it.product_id}`} × {it.quantity} — ${Number(it.price ?? it.product?.price ?? 0).toFixed(2)}</li>
                ))}
              </ul>
            )}
            <button className="btn secondary" onClick={() => loadTracking(o.id)}>Track order</button>
            {t && (
              <div style={{ marginTop: 10 }}>
                {t.error ? <div className="error">{t.error}</div> : (
                  <>
                    <p><strong>Status:</strong> {t.status || t.current_status || o.status}</p>
                    {t.estimated_delivery && <p>Estimated delivery: {t.estimated_delivery}</p>}
                    {Array.isArray(t.events || t.history) && (
                      <ul>{(t.events || t.history).map((ev, i) => <li key={i}>{typeof ev === 'string' ? ev : `${ev.status || ev.event} — ${ev.timestamp || ev.date || ''}`}</li>)}</ul>
                    )}
                    {typeof t === 'object' && !t.status && !t.events && !t.history && <pre className="muted">{JSON.stringify(t, null, 2)}</pre>}
                  </>
                )}
              </div>
            )}
          </article>
        )
      })}
    </div>
  )
}
