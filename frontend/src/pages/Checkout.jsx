import { useState } from 'react'
import { orderApi } from '../api.js'

export default function Checkout({ onOrderCreated, onBack, user }) {
  const [shippingAddress, setShippingAddress] = useState('')
  const [paymentMethod, setPaymentMethod] = useState('card')
  const [cardNumber, setCardNumber] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    if (!shippingAddress.trim()) { setError('Shipping address is required.'); return }
    setLoading(true)
    try {
      // Mock payment: no real charge is made. The card fields are only
      // collected for the demo checkout form and are not sent to the API
      // beyond the chosen payment_method.
      await orderApi.create({ shipping_address: shippingAddress, payment_method: paymentMethod })
      onOrderCreated()
    } catch (err) {
      setError(err.message || 'Could not place the order.')
    } finally { setLoading(false) }
  }

  if (!user) return <div><h1>Checkout</h1><p>Please log in to check out.</p></div>

  return (
    <div>
      <h1>Checkout</h1>
      <p className="muted">Demo checkout — no real payment is processed.</p>
      {error && <div className="error">{error}</div>}
      <form className="form" onSubmit={submit}>
        <label>Shipping address
          <textarea value={shippingAddress} onChange={(e) => setShippingAddress(e.target.value)} rows={3} placeholder="Street, city, postcode, country" required />
        </label>
        <label>Payment method
          <select value={paymentMethod} onChange={(e) => setPaymentMethod(e.target.value)}>
            <option value="card">Card (demo)</option>
            <option value="cod">Cash on delivery</option>
            <option value="paypal">PayPal (demo)</option>
          </select>
        </label>
        {paymentMethod === 'card' && (
          <>
            <label>Card number (demo — use 4242 4242 4242 4242)
              <input value={cardNumber} onChange={(e) => setCardNumber(e.target.value)} placeholder="4242 4242 4242 4242" inputMode="numeric" />
            </label>
            <p className="muted">Demo only: this number is never sent to the server or charged.</p>
          </>
        )}
        <div style={{ display: 'flex', gap: 8, marginTop: 16 }}>
          <button className="btn secondary" type="button" onClick={onBack}>← Back to cart</button>
          <button className="btn" type="submit" disabled={loading}>{loading ? 'Placing order…' : 'Place order'}</button>
        </div>
      </form>
    </div>
  )
}
