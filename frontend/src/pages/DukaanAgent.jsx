import { useEffect, useRef, useState } from 'react'
import { catalogApi, dukaanApi, getUser } from '../api.js'

// DukaanAgent demo page — CPCX 2026.
// Three steps on one page, matching the 90-second demo script:
//  1. Photo se listing  2. WhatsApp-style sales agent + COD confirm  3. Dashboard
// Honest labels are shown in the UI wherever something is a demo/heuristic.
export default function DukaanAgent({ user }) {
  const [categories, setCategories] = useState([])
  const [hint, setHint] = useState('ladies lawn kurti medium')
  const [categoryId, setCategoryId] = useState('')
  const [photo, setPhoto] = useState(null)
  const [listing, setListing] = useState(null)
  const [listingBusy, setListingBusy] = useState(false)
  const [seedMsg, setSeedMsg] = useState('')
  const [publishMsg, setPublishMsg] = useState('')

  const [messages, setMessages] = useState([
    { from: 'agent', text: 'Assalam-o-Alaikum! Main DukaanAgent hoon — aapki dukaan ka AI sales agent. Kisi product ke baare mein poochein!' },
  ])
  const [chatInput, setChatInput] = useState('')
  const [chatBusy, setChatBusy] = useState(false)
  const sessionRef = useRef(`demo-${Math.random().toString(36).slice(2, 8)}`)
  const [chatProduct, setChatProduct] = useState(null)

  const [products, setProducts] = useState([])
  const [confirm, setConfirm] = useState({ product_id: '', customer_name: '', phone: '0300', city: 'Lahore', address: '', is_new_number: true })
  const [confirmResult, setConfirmResult] = useState(null)
  const [confirmBusy, setConfirmBusy] = useState(false)

  const [dashboard, setDashboard] = useState(null)
  const [dashError, setDashError] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    catalogApi.categories().then(setCategories).catch(() => {})
    catalogApi.products({}).then((d) => setProducts(Array.isArray(d) ? d : [])).catch(() => {})
    dukaanApi.demoProducts().then((d) => {
      if (Array.isArray(d) && d.length) {
        setProducts((prev) => {
          const ids = new Set(prev.map((p) => p.id))
          return [...prev, ...d.filter((p) => !ids.has(p.id))]
        })
      }
    }).catch(() => {})
    if (user && (user.role === 'seller' || user.role === 'admin')) {
      dukaanApi.dashboard()
        .then((d) => { setDashboard(d); setDashError('') })
        .catch((e) => setDashError(e.message || 'Dashboard load nahi hua.'))
    }
  }, [user])

  async function handleGenerate(e) {
    e.preventDefault()
    setError('')
    setListingBusy(true)
    try {
      const fd = new FormData()
      fd.append('hint', hint)
      if (categoryId) fd.append('category_id', categoryId)
      if (photo) fd.append('image', photo)
      const data = await dukaanApi.generateListing(fd)
      setListing(data)
    } catch (err) {
      setError(err.message || 'Listing generate nahi hui.')
    } finally {
      setListingBusy(false)
    }
  }

  async function handleSeed() {
    setSeedMsg('')
    try {
      const created = await dukaanApi.seedPakistani()
      setSeedMsg(`Seed ho gaya: ${created.length} Pakistani products add hue (dobara dabane par 0 — idempotent).`)
      const all = await catalogApi.products({})
      setProducts(Array.isArray(all) ? all : [])
    } catch (err) {
      setSeedMsg(err.message || 'Seed nahi hua — seller login zaroori hai.')
    }
  }

  async function handlePublish() {
    if (!listing) return
    setPublishMsg('')
    try {
      const created = await catalogApi.createProduct({
        name: listing.title_en,
        description: listing.description_en,
        price: listing.suggested_price,
        stock: 10,
        category_id: listing.category_id || undefined,
      })
      setPublishMsg(`Publish ho gaya! Product #${created.id} — "${created.name}" shop mein live hai.`)
    } catch (err) {
      setPublishMsg(err.message || 'Publish nahi hua — seller login zaroori hai.')
    }
  }

  async function sendChat(text) {
    const msg = (text ?? chatInput).trim()
    if (!msg || chatBusy) return
    setChatInput('')
    setMessages((m) => [...m, { from: 'customer', text: msg }])
    setChatBusy(true)
    try {
      const data = await dukaanApi.chat({ message: msg, session_id: sessionRef.current, product_id: chatProduct?.id })
      if (data.product) setChatProduct(data.product)
      setMessages((m) => [...m, { from: 'agent', text: data.reply }])
      if (data.product_id && !confirm.product_id) {
        setConfirm((c) => ({ ...c, product_id: String(data.product_id) }))
      }
    } catch (err) {
      setMessages((m) => [...m, { from: 'agent', text: `Error: ${err.message || 'jawab nahi mila.'}` }])
    } finally {
      setChatBusy(false)
    }
  }

  async function handleConfirm(e) {
    e.preventDefault()
    setConfirmResult(null)
    setConfirmBusy(true)
    try {
      const data = await dukaanApi.confirmCod({
        product_id: Number(confirm.product_id),
        quantity: 1,
        customer_name: confirm.customer_name,
        phone: confirm.phone,
        city: confirm.city,
        address: confirm.address,
        is_new_number: confirm.is_new_number,
        prior_orders: confirm.is_new_number ? 0 : 2,
      })
      setConfirmResult(data)
      const d = await dukaanApi.dashboard().catch(() => null)
      if (d) setDashboard(d)
    } catch (err) {
      setConfirmResult({ error: err.message || 'Order confirm nahi hua.' })
    } finally {
      setConfirmBusy(false)
    }
  }

  const riskColor = (level) => (level === 'green' ? '#15803d' : level === 'amber' ? '#b45309' : '#b91c1c')
  const isSeller = user && (user.role === 'seller' || user.role === 'admin')

  return (
    <div>
      <h1>🤖 DukaanAgent <span className="muted" style={{ fontSize: 16 }}>— CPCX 2026 demo</span></h1>
      <p className="muted">
        Pakistani sellers ka agentic-AI store manager: photo se listing, Roman Urdu sales agent,
        COD risk check aur courier slip — aik hi demo mein.
      </p>
      <div className="error" style={{ background: '#fffbeb', color: '#92400e', borderColor: '#fde68a' }}>
        <b>Demo labels:</b> listing aik local heuristic se banti hai (live vision/LLM nahi) ·
        courier slip DEMO hai (koi real booking nahi) · COD risk aik rule-based score hai ·
        margin aur “returns prevented” estimates hain.
      </div>
      {error && <div className="error">{error}</div>}

      {/* Step 1 — photo -> listing */}
      <div className="card" style={{ marginTop: 16 }}>
        <h2>Step 1 — Photo se listing (90-sec demo: 0–30s)</h2>
        <form onSubmit={handleGenerate}>
          <label>Product photo (max 5 MB)</label>
          <input type="file" accept="image/*" onChange={(e) => setPhoto(e.target.files?.[0] || null)} />
          <label>Seller hint — Roman Urdu / English mein likhein</label>
          <input value={hint} onChange={(e) => setHint(e.target.value)} placeholder="e.g. ladies lawn kurti medium" />
          <label>Category (optional — hint se guess bhi ho jata hai)</label>
          <select value={categoryId} onChange={(e) => setCategoryId(e.target.value)}>
            <option value="">Auto-guess</option>
            {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <div style={{ marginTop: 12 }}>
            <button className="btn" type="submit" disabled={listingBusy}>{listingBusy ? 'Ban rahi hai…' : 'Listing banayein'}</button>{' '}
            <button className="btn secondary" type="button" onClick={handleSeed} disabled={!isSeller}>
              12 Pakistani products seed karein
            </button>
          </div>
        </form>
        {seedMsg && <p className="muted">{seedMsg}</p>}
        {!isSeller && <p className="muted">Seed / publish ke liye seller login zaroori hai (demo: seller@demo.com / Seller123!).</p>}
        {listing && (
          <div style={{ marginTop: 16 }}>
            <p><span className="muted">Mode:</span> <b>{listing.generation_mode}</b> — {listing.ai_note}</p>
            <p><b>{listing.title_en}</b></p>
            <p>{listing.title_roman_urdu}</p>
            <p>{listing.description_roman_urdu}</p>
            <p className="price">Rs {Number(listing.suggested_price).toLocaleString()}</p>
            <p className="muted">{listing.price_basis} · Category: {listing.category_guess} · Keywords: {(listing.matched_keywords || []).join(', ') || '—'}</p>
            {listing.image?.provided && <p className="muted">Photo: {listing.image.filename} ({listing.image.width}×{listing.image.height}, {listing.image.format})</p>}
            <button className="btn" onClick={handlePublish} disabled={!isSeller}>Shop mein publish karein</button>
            {publishMsg && <p className="success">{publishMsg}</p>}
          </div>
        )}
      </div>

      {/* Step 2 — chat + COD confirm */}
      <div className="card" style={{ marginTop: 16 }}>
        <h2>Step 2 — WhatsApp-style sales agent + COD order (30–90s)</h2>
        <div style={{ background: '#f0fdf4', border: '1px solid #bbf7d0', borderRadius: 12, padding: 12, maxHeight: 320, overflowY: 'auto' }}>
          {messages.map((m, i) => (
            <div key={i} style={{ textAlign: m.from === 'customer' ? 'right' : 'left', margin: '8px 0' }}>
              <span style={{
                display: 'inline-block', background: m.from === 'customer' ? '#2563eb' : '#fff',
                color: m.from === 'customer' ? '#fff' : '#111827',
                border: m.from === 'customer' ? 0 : '1px solid #e5e7eb',
                borderRadius: 12, padding: '8px 12px', maxWidth: '85%', textAlign: 'left',
              }}>{m.text}</span>
            </div>
          ))}
        </div>
        <div className="filters">
          {['Wireless Headphones ki price kya hai?', 'Smart Watch par COD available hai?', 'Ladies Lawn 3pc Suit ki delivery kab hogi?'].map((q) => (
            <button key={q} className="btn secondary" type="button" onClick={() => sendChat(q)} disabled={chatBusy}>{q}</button>
          ))}
        </div>
        <form onSubmit={(e) => { e.preventDefault(); sendChat(); }}>
          <div style={{ display: 'flex', gap: 8 }}>
            <input value={chatInput} onChange={(e) => setChatInput(e.target.value)} placeholder="Roman Urdu mein likhein… e.g. kurti ki price kya hai?" />
            <button className="btn" type="submit" disabled={chatBusy}>Bhejein</button>
          </div>
        </form>
        {chatProduct && <p className="muted">Agent is waqt is product par baat kar raha hai: <b>{chatProduct.name}</b> — Rs {Number(chatProduct.price).toLocaleString()}</p>}

        <h3 style={{ marginTop: 20 }}>COD order confirm karein</h3>
        <form onSubmit={handleConfirm}>
          <label>Product</label>
          <select value={confirm.product_id} onChange={(e) => setConfirm({ ...confirm, product_id: e.target.value })} required>
            <option value="">— product chunein —</option>
            {products.map((p) => <option key={p.id} value={p.id}>{p.name} — Rs {Number(p.price).toLocaleString()}</option>)}
          </select>
          <label>Customer naam</label>
          <input value={confirm.customer_name} onChange={(e) => setConfirm({ ...confirm, customer_name: e.target.value })} required placeholder="e.g. Ahmed Raza" />
          <label>Mobile number</label>
          <input value={confirm.phone} onChange={(e) => setConfirm({ ...confirm, phone: e.target.value })} required placeholder="03XXXXXXXXX" />
          <label>Sheher</label>
          <input value={confirm.city} onChange={(e) => setConfirm({ ...confirm, city: e.target.value })} required />
          <label>Poora address</label>
          <input value={confirm.address} onChange={(e) => setConfirm({ ...confirm, address: e.target.value })} required placeholder="House, street, area" />
          <label style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
            <input type="checkbox" style={{ width: 'auto' }} checked={confirm.is_new_number} onChange={(e) => setConfirm({ ...confirm, is_new_number: e.target.checked })} />
            Naya number hai (pehle kabhi order nahi kiya)
          </label>
          <div style={{ marginTop: 12 }}>
            <button className="btn" type="submit" disabled={confirmBusy}>{confirmBusy ? 'Confirm ho raha hai…' : 'COD order confirm karein'}</button>
          </div>
        </form>
        {confirmResult?.error && <div className="error">{confirmResult.error}</div>}
        {confirmResult && !confirmResult.error && (
          <div style={{ marginTop: 16 }}>
            <div className="success">{confirmResult.agent_message}</div>
            <p><b>Order:</b> {confirmResult.order.order_number} · Rs {Number(confirmResult.order.total_amount).toLocaleString()} · COD · {confirmResult.order.status}</p>
            <p><b>COD risk:</b>{' '}
              <span style={{ color: riskColor(confirmResult.risk.level), fontWeight: 800 }}>
                {confirmResult.risk.level.toUpperCase()} ({confirmResult.risk.score}/100)
              </span>{' '}— {confirmResult.risk.recommendation}
            </p>
            <ul className="muted">{confirmResult.risk.reasons.map((r, i) => <li key={i}>{r}</li>)}</ul>
            {confirmResult.hold_for_review && <div className="error"><b>RED — hold for review:</b> pehle customer ko call kar ke confirm karein, phir ship karein.</div>}
            <p><b>Courier slip (DEMO):</b> {confirmResult.courier_slip.courier} · Tracking {confirmResult.courier_slip.tracking_number} · {confirmResult.courier_slip.status} · Delivery {confirmResult.courier_slip.expected_delivery}</p>
            <p className="muted">{confirmResult.courier_slip.demo_note}</p>
          </div>
        )}
      </div>

      {/* Step 3 — dashboard */}
      <div className="card" style={{ marginTop: 16 }}>
        <h2>Step 3 — Seller dashboard</h2>
        {!isSeller && <p className="muted">Dashboard dekhne ke liye seller/admin login zaroori hai (demo: seller@demo.com / Seller123! ya admin@demo.com / Admin123!).</p>}
        {dashError && <div className="error">{dashError}</div>}
        {dashboard && (
          <div>
            <div className="stat-grid">
              <div className="stat"><span className="muted">Total orders</span><b>{dashboard.total_orders}</b></div>
              <div className="stat"><span className="muted">COD orders</span><b>{dashboard.cod_orders}</b></div>
              <div className="stat"><span className="muted">Revenue</span><b>Rs {Number(dashboard.revenue).toLocaleString()}</b></div>
              <div className="stat"><span className="muted">Est. margin (20%)</span><b>Rs {Number(dashboard.estimated_margin).toLocaleString()}</b></div>
              <div className="stat"><span className="muted">Returns prevented (est.)</span><b>{dashboard.returns_prevented_estimate}</b></div>
            </div>
            <p className="muted">{dashboard.margin_note}</p>
            <p className="muted">{dashboard.returns_prevented_note}</p>
            <p><b>COD risk:</b> 🟢 Green {dashboard.risk_breakdown.green} · 🟡 Amber {dashboard.risk_breakdown.amber} · 🔴 Red {dashboard.risk_breakdown.red}</p>
            <table className="table">
              <thead><tr><th>Order</th><th>Amount</th><th>Status</th><th>Risk</th></tr></thead>
              <tbody>
                {dashboard.recent_orders.map((o) => (
                  <tr key={o.id}>
                    <td>{o.order_number}</td>
                    <td>Rs {Number(o.total_amount).toLocaleString()}</td>
                    <td>{o.status} ({o.payment_method})</td>
                    <td style={{ color: o.risk_level ? riskColor(o.risk_level) : undefined, fontWeight: 700 }}>
                      {o.risk_level ? `${o.risk_level} (${o.risk_score})` : '—'}
                    </td>
                  </tr>
                ))}
                {dashboard.recent_orders.length === 0 && <tr><td colSpan="4" className="muted">Abhi koi DukaanAgent order nahi — Step 2 se aik COD order confirm karein.</td></tr>}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
