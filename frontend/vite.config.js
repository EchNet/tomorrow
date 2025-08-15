import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { VitePWA } from 'vite-plugin-pwa'

export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      registerType: 'autoUpdate',
      manifest: false
    })
  ],
  server: {
    proxy: {
      '/suggestions': 'http://localhost:8080',
      '/weather': 'http://localhost:8080'
    }
  }
})
