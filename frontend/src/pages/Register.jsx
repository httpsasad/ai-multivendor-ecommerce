import { useState } from 'react'
import { authApi } from '../api.js'

export default function Register({ onAuth, onGoLogin }) {
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState('customer')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await authApi.register({ email, password, full_name: fullName, role })
      // Register may not return a token; log in with the new credentials.
      const data = await authApi.login({ email, password })
      onAuth(data.user || null)
    } catch (err) {
      setError(err.message || 'Registration failed.')
    } finally { setLoading(false) }
  }

  return (
    <div>
      <h1>Register</h1>
      {error && <div className="error">{error}</div>}
      <form className="form" onSubmit={submit}>
        <label>Full name<input value={fullName} onChange={(e) => setFullName(e.target.value)} required /></label>
        <label>Email<input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required /></label>
        <label>Password<input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} /></label>
        <label>Role
          <select value={role} onChange={(e) => setRole(e.target.value)}>
            <option value="customer">Customer</option>
            <option value="seller">Seller</option>
            <option value="admin">Admin</option>
          </select>
        </label>
        <button className="btn" type="submit" disabled={loading} style={{ marginTop: 12 }}>{loading ? 'Creating account…' : 'Create account'}</button>
      </form>
      <p style={{ marginTop: 16 }}>Already have an account? <a href="#" onClick={(e) => { e.preventDefault(); onGoLogin() }}>Login</a></p>
    </div>
  )
}
