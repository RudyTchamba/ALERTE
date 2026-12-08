/// <reference types="vitest/config" />
import { fileURLToPath, URL } from 'node:url'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Dev: the SPA runs on :5173 and proxies /api to the FastAPI backend (:8000).
// Prod: `frontend/dist` is served by FastAPI itself (same origin, no proxy needed).
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  server: {
    port: 5173,
    allowedHosts: [
      'serfish-dixie-dimensionally.ngrok-free.dev',
    ],
    proxy: {
      '/api': { target: process.env.ALERTE_API_URL ?? 'http://localhost:8000', changeOrigin: false },
    },
  },
  build: { sourcemap: false, chunkSizeWarningLimit: 900 },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/test/setup.ts'],
    css: false,
    testTimeout: 20000, // marge pour les machines chargées (CI, poste partagé)
    include: ['src/**/*.test.{ts,tsx}'],
  },
})
