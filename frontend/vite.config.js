import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// outDir is outside frontend/ because uvicorn serves the built bundle from the
// repository root. port 5177 and the 8004 proxy are this app's slots in the
// box-wide allocation: uvicorn = the app's registry port, Vite = 5173 + (port
// - 8000), so every app runs at once without collisions.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  build: { outDir: '../frontend_dist', emptyOutDir: true },
  server: {
    port: 5177,
    strictPort: true,
    // /api alone: this app's health path is /api/health, under the same prefix.
    proxy: {
      '/api': 'http://localhost:8004',
    },
  },
  // The automatic JSX runtime under vitest, as art's and food's: Vite 8
  // compiles the app with oxc, vitest 3 still transforms with esbuild, whose
  // default is the classic runtime. Set only under vitest, because vite warns
  // when a build sees both options.
  ...(process.env.VITEST ? { esbuild: { jsx: 'automatic' } } : {}),
  test: {
    environment: 'jsdom',
    globals: false,
    include: ['src/**/*.test.{js,jsx}'],
  },
})
