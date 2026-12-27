import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

import { serviceWorker } from './pwa/plugin.ts'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), serviceWorker()],
  server: {
    // Same idea as Caddy in production: the browser only talks to one origin,
    // and requests to /api are forwarded to the API.
    proxy: {
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
