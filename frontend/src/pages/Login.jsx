import { useState } from 'react'
import { authApi } from '../api.js'

export default function Login({ onAuth, onGoRegister }) {
  const [email, setEmail] = useState('customer@demo.com')
  const [password, setPassword] = useState('Customer123!')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const data = await authApi.login({ email, password })
      onAuth(data.user || null)
    } catch (err) {
      setError(err.message || 'Login failed.')
    } finally { setLoading(false) }
  }

  const quickLogin = (demoEmail, demoPassword) => {
    setEmail(demoEmail)
    setPassword(demoPassword)
  }

  return (
    <div>
      <h1>Login</h1>
      {error && <div className="error">{error}</div>}
      <form className="form" onSubmit={submit}>
        <label>Email<input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required /></label>
        <label>Password<input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required /></label>
        <button className="btn" type="submit" disabled={loading} style={{ marginTop: 12 }}>{loading ? 'Logging in…' : 'Login'}</button>
      </form>
      <div className="card" style={{ maxWidth: 480, marginTop: 16 }}>
        <h3>Demo accounts</h3>
        <p className="muted">Click one to fill the form, then Login.</p>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
          <button className="btn secondary" type="button" onClick={() => quickLogin('admin@demo.com', 'Admin123!')}>Admin — admin@demo.com</button>
          <button className="btn secondary" type="button" onClick={() => quickLogin('seller@demo.com', 'Seller123!')}>Seller — seller@demo.com</button>
          <button className="btn secondary" type="button" onClick={() => quickLogin('customer@demo.com', 'Customer123!')}>Customer — customer@demo.com</button>
        </div>
      </div>
      <p style={{ marginTop: 16 }}>No account? <a href="#" onClick={(e) => { e.preventDefault(); onGoRegister() }}>Register</a></p>
    </div>
  )
}
