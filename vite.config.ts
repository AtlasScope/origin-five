import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

/** Link previews need the picture's full address. Vercel names the production domain while it builds. */
const card = (host?: string) => ({
  name: 'card-address',
  transformIndexHtml: { order: 'post' as const, handler: (html: string) => (host ? html.replace(/(property="og:image" content=")[^"]*(card\.jpg)/, `$1https://${host}/$2`) : html) },
})

// Relative paths, so the built site runs from any folder on any static host. Routes live after the #.
export default defineConfig(({ mode }) => ({
  base: './',
  plugins: [react(), card(loadEnv(mode, '.', 'VERCEL_').VERCEL_PROJECT_PRODUCTION_URL)],
  build: { target: 'es2022' },
}))
