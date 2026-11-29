import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// During development the interface runs on http://localhost:5173 and forwards
// API calls to the backend on port 8000, so the browser talks to a single origin.
const API = process.env.BAYYINAH_API || 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/analyze': { target: API, changeOrigin: true },
      '/health': { target: API, changeOrigin: true },
      '/pdf': { target: API, changeOrigin: true },
    },
  },
})
