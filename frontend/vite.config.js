import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Vite dev server on port 5173.
// /api is proxied to the FastAPI backend so relative calls work in dev;
// in production VITE_API_URL points at the backend directly (see src/api.js).
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    host: true,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
  preview: {
    port: 5173,
  },
})
