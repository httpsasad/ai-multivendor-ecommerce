import { useState } from 'react'

export default function Header({ user, cartCount, view, onNavigate, onSearch }) {
  const [q, setQ] = useState('')
  const role = user?.role
  return (
    <header className="header">
      <div className="header-inner">
        <a className="logo" href="#" onClick={(e) => { e.preventDefault(); onNavigate('home') }}>
          🛍️ AI Marketplace
        </a>
        <form
          className="search-row"
          onSubmit={(e) => { e.preventDefault(); onSearch(q); onNavigate('home') }}
        >
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search products…"
            aria-label="Search products"
          />
          <button className="btn" type="submit">Search</button>
        </form>
        <nav className="nav">
          <button onClick={() => onNavigate('home')}>Home</button>
          <button onClick={() => onNavigate('dukaan-agent')}>🤖 DukaanAgent</button>
          <button onClick={() => onNavigate('cart')}>Cart ({cartCount})</button>
          {user && <button onClick={() => onNavigate('orders')}>Orders</button>}
          {(role === 'seller' || role === 'admin') && <button onClick={() => onNavigate('seller')}>Seller</button>}
          {role === 'admin' && <button onClick={() => onNavigate('admin')}>Admin</button>}
          {user ? (
            <>
              <span className="muted" style={{ color: '#e5e7eb' }}>{user.full_name || user.email} ({role})</span>
              <button onClick={() => onNavigate('logout')}>Logout</button>
            </>
          ) : (
            <>
              <button onClick={() => onNavigate('login')}>Login</button>
              <button onClick={() => onNavigate('register')}>Register</button>
            </>
          )}
        </nav>
      </div>
    </header>
  )
}
