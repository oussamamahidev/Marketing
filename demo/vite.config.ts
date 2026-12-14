import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwind from '@tailwindcss/vite';
export default defineConfig({
  plugins: [react(), tailwind()],
  server: {
    cors: false,
    proxy: { '^/(api/v1|meta/connections|health|demo)(/|$)': 'http://api:8000' },
  },
});
