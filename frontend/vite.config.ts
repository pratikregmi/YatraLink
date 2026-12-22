import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  // The backend dev server runs on 8010 (see README). Override with VITE_PROXY_TARGET.
  const apiTarget = env.VITE_PROXY_TARGET || 'http://127.0.0.1:8010'

  return {
    plugins: [react()],
    server: {
      host: '0.0.0.0',
      port: 5180,
      proxy: {
        '/api': {
          target: apiTarget,
          changeOrigin: true,
        },
      },
    },
  }
})
