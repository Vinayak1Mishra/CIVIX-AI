import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// 127.0.0.1 rather than localhost: on Windows, Node may look for localhost on an address the backend does not use
const backend = process.env.VITE_BACKEND || 'http://127.0.0.1:8000'
const proxy = {
  '/api': backend,
  '/storage': backend,
  '/ws': { target: backend, ws: true },
}

export default defineConfig({
  // On Vercel a notification may be created on another server than the one a WebSocket is connected to,
  // so the site asks for news every few seconds instead
  define: { __POLL_NOTIFICATIONS__: JSON.stringify(Boolean(process.env.VERCEL)) },
  plugins: [react()],
  server: { proxy },
  preview: { proxy },
  build: {
    chunkSizeWarningLimit: 600,
    rollupOptions: {
      output: {
        manualChunks: {
          react: ['react', 'react-dom', 'react-router-dom', 'axios'],
          charts: ['recharts'],
          maps: ['leaflet', 'react-leaflet'],
        },
      },
    },
  },
})
