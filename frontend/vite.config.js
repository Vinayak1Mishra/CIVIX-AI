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
