import { defineConfig } from 'vitest/config';
import { loadEnv } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, '.', '');
  const apiOrigin = env.API_PROXY_TARGET || 'http://127.0.0.1:8000';

  return {
    plugins: [react()],
    server: {
      host: '127.0.0.1',
      port: 5173,
      strictPort: true,
      proxy: {
        '/api': { target: apiOrigin, changeOrigin: true },
        '/health': { target: apiOrigin, changeOrigin: true },
      },
    },
    test: { environment: 'jsdom', setupFiles: './src/test-setup.ts' },
  };
});
