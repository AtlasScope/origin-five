import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Relative paths, so the built site runs from any folder on any static host. Routes live after the #.
export default defineConfig({
  base: './',
  plugins: [react()],
  build: { target: 'es2022' },
})
