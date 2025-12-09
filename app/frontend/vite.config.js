import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/ai': 'http://localhost:5000',
      '/reviews': 'http://localhost:5000',
      '/api': 'http://localhost:5000'
    }
  }
})