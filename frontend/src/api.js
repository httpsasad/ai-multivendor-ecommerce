// Fetch wrapper for the FastAPI backend. No mock data: every function
// below calls the real API. Base URL comes from VITE_API_URL, defaulting
// to http://localhost:8000 (the Vite dev proxy also forwards /api there).
const API_BASE = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')

export function getToken() {
  return localStorage.getItem('token')
}
export function setToken(token) {
  if (token) localStorage.setItem('token', token)
  else localStorage.removeItem('token')
}
export function getUser() {
  try { return JSON.parse(localStorage.getItem('user') || 'null') } catch { return null }
}
export function setUser(user) {
  if (user) localStorage.setItem('user', JSON.stringify(user))
  else localStorage.removeItem('user')
}
export function logout() {
  setToken(null)
  setUser(null)
}

async function request(path, { method = 'GET', body, auth = false } = {}) {
  const headers = { 'Content-Type': 'application/json' }
  if (auth) {
    const token = getToken()
    if (token) headers.Authorization = `Bearer ${token}`
  }
  const res = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  })
  let data = null
  try { data = await res.json() } catch { /* empty / non-JSON body */ }
  if (!res.ok) {
    const detail = data?.detail
    const message = typeof detail === 'string' ? detail : (Array.isArray(detail) ? detail.map((d) => d.msg || JSON.stringify(d)).join('; ') : data?.message || `Request failed (${res.status})`)
    const err = new Error(message)
    err.status = res.status
    err.data = data
    throw err
  }
  return data
}

function qs(params = {}) {
  const q = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') q.set(k, String(v))
  })
  const s = q.toString()
  return s ? `?${s}` : ''
}

// Multipart (FormData) request — used by DukaanAgent photo upload.
async function requestForm(path, formData, { auth = false } = {}) {
  const headers = {}
  if (auth) {
    const token = getToken()
    if (token) headers.Authorization = `Bearer ${token}`
  }
  const res = await fetch(`${API_BASE}${path}`, { method: 'POST', headers, body: formData })
  let data = null
  try { data = await res.json() } catch { /* empty / non-JSON body */ }
  if (!res.ok) {
    const detail = data?.detail
    const message = typeof detail === 'string' ? detail : (data?.message || `Request failed (${res.status})`)
    const err = new Error(message)
    err.status = res.status
    err.data = data
    throw err
  }
  return data
}

// --- Auth ---
export const authApi = {
  register: (payload) => request('/api/auth/register', { method: 'POST', body: payload }),
  login: async (payload) => {
    const data = await request('/api/auth/login', { method: 'POST', body: payload })
    if (data?.access_token) setToken(data.access_token)
    if (data?.user) setUser(data.user)
    return data
  },
  me: () => request('/api/auth/me', { auth: true }),
}

// --- Catalogue ---
export const catalogApi = {
  categories: () => request('/api/categories'),
  products: (params) => request(`/api/products${qs(params)}`),
  product: (id) => request(`/api/products/${id}`),
  createProduct: (payload) => request('/api/products', { method: 'POST', body: payload, auth: true }),
  updateProduct: (id, payload) => request(`/api/products/${id}`, { method: 'PUT', body: payload, auth: true }),
  deleteProduct: (id) => request(`/api/products/${id}`, { method: 'DELETE', auth: true }),
  shops: () => request('/api/shops'),
  shop: (id) => request(`/api/shops/${id}`),
  createShop: (payload) => request('/api/shops', { method: 'POST', body: payload, auth: true }),
}

// --- Cart & orders ---
export const cartApi = {
  get: () => request('/api/cart', { auth: true }),
  add: (product_id, quantity = 1) => request('/api/cart', { method: 'POST', body: { product_id, quantity }, auth: true }),
  update: (item_id, quantity) => request(`/api/cart/${item_id}`, { method: 'PUT', body: { quantity }, auth: true }),
  remove: (item_id) => request(`/api/cart/${item_id}`, { method: 'DELETE', auth: true }),
}
export const orderApi = {
  create: (payload) => request('/api/orders', { method: 'POST', body: payload, auth: true }),
  list: () => request('/api/orders', { auth: true }),
  get: (id) => request(`/api/orders/${id}`, { auth: true }),
  tracking: (id) => request(`/api/orders/${id}/tracking`, { auth: true }),
}

// --- Seller / admin / analytics / ML ---
export const sellerApi = {
  dashboard: () => request('/api/seller/dashboard', { auth: true }),
  orders: () => request('/api/seller/orders', { auth: true }),
  products: () => request('/api/seller/products', { auth: true }),
}
export const adminApi = {
  stats: () => request('/api/admin/stats', { auth: true }),
  users: () => request('/api/admin/users', { auth: true }),
  orders: () => request('/api/admin/orders', { auth: true }),
}
export const analyticsApi = {
  overview: () => request('/api/analytics/overview', { auth: true }),
  topProducts: () => request('/api/analytics/top-products', { auth: true }),
}
export const mlApi = {
  recommendations: (params) => request(`/api/ml/recommendations${qs(params)}`),
  forYou: () => request('/api/ml/recommendations/for-you', { auth: true }),
  trending: () => request('/api/ml/trending'),
  priceTrend: (product_id) => request(`/api/ml/price-trend/${product_id}`),
}

// --- DukaanAgent (CPCX 2026 demo) ---
export const dukaanApi = {
  info: () => request('/api/dukaanagent'),
  generateListing: (formData) => requestForm('/api/dukaanagent/listing/generate', formData),
  chat: (payload) => request('/api/dukaanagent/chat', { method: 'POST', body: payload }),
  codRisk: (payload) => request('/api/dukaanagent/cod-risk', { method: 'POST', body: payload }),
  confirmCod: (payload) => request('/api/dukaanagent/cod/confirm', { method: 'POST', body: payload }),
  seedPakistani: () => request('/api/dukaanagent/seed-pakistani', { method: 'POST', auth: true }),
  dashboard: () => request('/api/dukaanagent/dashboard', { auth: true }),
  demoProducts: () => request('/api/dukaanagent/demo-products'),
}

export { API_BASE }
export default request
