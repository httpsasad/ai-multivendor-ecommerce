import { useCallback, useEffect, useState } from 'react'
import Header from './components/Header.jsx'
import Home from './pages/Home.jsx'
import ProductDetail from './pages/ProductDetail.jsx'
import Cart from './pages/Cart.jsx'
import Checkout from './pages/Checkout.jsx'
import Orders from './pages/Orders.jsx'
import SellerDashboard from './pages/SellerDashboard.jsx'
import DukaanAgent from './pages/DukaanAgent.jsx'
import AdminPanel from './pages/AdminPanel.jsx'
import Login from './pages/Login.jsx'
import Register from './pages/Register.jsx'
import { cartApi, getUser, logout as clearAuth } from './api.js'

// State-based navigation (no react-router, per spec).
// Views: home | product | cart | checkout | orders | seller | admin | login | register | dukaan-agent
export default function App() {
  const [view, setView] = useState('home')
  const [user, setUser] = useState(() => getUser())
  const [selectedProductId, setSelectedProductId] = useState(null)
  const [search, setSearch] = useState('')
  const [cartCount, setCartCount] = useState(0)
  const [notice, setNotice] = useState('')

  const refreshCartCount = useCallback(async () => {
    if (!getUser()) { setCartCount(0); return }
    try {
      const data = await cartApi.get()
      const items = Array.isArray(data) ? data : (data?.items || data?.cart_items || [])
      setCartCount(items.reduce((n, it) => n + Number(it.quantity || 1), 0))
    } catch {
      setCartCount(0)
    }
  }, [])

  useEffect(() => { refreshCartCount() }, [refreshCartCount, user, view])

  const navigate = (next, opts = {}) => {
    if (next === 'logout') {
      clearAuth()
      setUser(null)
      setCartCount(0)
      setView('home')
      setNotice('Logged out.')
      return
    }
    if (opts.productId !== undefined) setSelectedProductId(opts.productId)
    if (opts.search !== undefined) setSearch(opts.search)
    setView(next)
    window.scrollTo(0, 0)
  }

  const handleAuth = (loggedInUser) => {
    setUser(loggedInUser)
    setView('home')
    refreshCartCount()
  }

  const handleAddToCart = async (product, qty = 1, alreadyAdded = false) => {
    if (!user) { navigate('login'); setNotice('Please log in to add items to your cart.'); return }
    try {
      if (!alreadyAdded) await cartApi.add(product.id, qty)
      await refreshCartCount()
      setNotice(`Added “${product.name}” to cart.`)
    } catch (e) {
      setNotice(e.message || 'Could not add to cart.')
    }
  }

  return (
    <div>
      <Header
        user={user}
        cartCount={cartCount}
        view={view}
        onNavigate={navigate}
        onSearch={(q) => setSearch(q)}
      />
      <main className="container">
        {notice && <div className="success" role="status">{notice} <button style={{ float: 'right', background: 'none', border: 0 }} onClick={() => setNotice('')}>✕</button></div>}
        {view === 'home' && (
          <Home
            search={search}
            onSearchChange={setSearch}
            onOpenProduct={(id) => navigate('product', { productId: id })}
            onAddToCart={handleAddToCart}
            user={user}
          />
        )}
        {view === 'product' && (
          <ProductDetail
            productId={selectedProductId}
            onAddToCart={handleAddToCart}
            onBack={() => navigate('home')}
            onOpenProduct={(id) => navigate('product', { productId: id })}
          />
        )}
        {view === 'cart' && <Cart onCheckout={() => navigate('checkout')} onOpenProduct={(id) => navigate('product', { productId: id })} onCartChange={refreshCartCount} user={user} />}
        {view === 'checkout' && <Checkout onOrderCreated={() => navigate('orders')} onBack={() => navigate('cart')} user={user} />}
        {view === 'orders' && <Orders onOpenProduct={(id) => navigate('product', { productId: id })} />}
        {view === 'seller' && <SellerDashboard user={user} onOpenProduct={(id) => navigate('product', { productId: id })} />}
        {view === 'dukaan-agent' && <DukaanAgent user={user} />}
        {view === 'admin' && <AdminPanel user={user} />}
        {view === 'login' && <Login onAuth={handleAuth} onGoRegister={() => navigate('register')} />}
        {view === 'register' && <Register onAuth={handleAuth} onGoLogin={() => navigate('login')} />}
      </main>
    </div>
  )
}
