
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    // Permite o acesso pelo link do túnel (Cloudflare) para testes do time.
    allowedHosts: ['.trycloudflare.com'],
    proxy: {
      // changeOrigin: o Django recebe "localhost" (já em ALLOWED_HOSTS).
      '/api': { target: 'http://localhost:8000', changeOrigin: true },
    },
  },
});
