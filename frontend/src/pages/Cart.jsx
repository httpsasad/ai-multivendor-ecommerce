import { useEffect, useState } from 'react'
import { cartApi } from '../api.js'

function asList(data) {
  if (Array.isArray(data)) return data
  return data?.items || data?.cart_items || []
}

export default function Cart({ onCheckout, onOpenProduct, onCartChange, user }) {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const data = await cartApi.get()
      setItems(asList(data))
    } catch (e) {
      setError(e.message || 'Could not load cart.')
    } finally { setLoading(false) }
  }

  useEffect(() => { if (user) load(); else { setLoading(false); setItems([]) } }, [user]) // eslint-disable-line react-hooks/exhaustive-deps

  const total = items.reduce((sum, it) => {
    const price = Number(it.product?.price ?? it.price ?? 0)
    return sum + price * Number(it.quantity || 1)
  }, 0)

  const changeQty = async (item, qty) => {
    if (qty < 1) return removeItem(item)
    await cartApi.update(item.id, qty)
    await load(); onCartChange?.()
  }
  const removeItem = async (item) => {
    await cartApi.remove(item.id)
    await load(); onCartChange?.()
  }

  if (!user) return <div><h1>Your cart</h1><p>Please log in to view your cart.</p></div>
  if (loading) return <p>Loading cart…</p>
  if (error) return <div className="error">{error}</div>

  return (
    <div>
      <h1>Your cart</h1>
      {items.length === 0 ? (
        <p>Your cart is empty.</p>
      ) : (
        <>
          <table className="table">
            <thead><tr><th>Product</th><th>Price</th><th>Qty</th><th>Subtotal</th><th></th></tr></thead>
            <tbody>
              {items.map((it) => {
                const p = it.product || it
                const price = Number(p.price ?? it.price ?? 0)
                return (
                  <tr key={it.id}>
                    <td><a href="#" onClick={(e) => { e.preventDefault(); onOpenProduct(p.id) }}>{p.name}</a></td>
                    <td>${price.toFixed(2)}</td>
                    <td>
                      <input type="number" min="1" style={{ width: 70 }} value={it.quantity} onChange={(e) => changeQty(it, Number(e.target.value) || 1)} />
                    </td>
                    <td>${(price * Number(it.quantity || 1)).toFixed(2)}</td>
                    <td><button className="btn danger" onClick={() => removeItem(it)}>Remove</button></td>
                  </tr>
                )
              })}
            </tbody>
          </table>
          <p className="price" style={{ marginTop: 16 }}>Total: ${total.toFixed(2)}</p>
          <button className="btn" onClick={onCheckout}>Proceed to checkout</button>
        </>
      )}
    </div>
  )
}
