import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwind from '@tailwindcss/vite';
import { fileURLToPath } from 'node:url';
const root = fileURLToPath(new URL('./tests/harness/', import.meta.url));
export default defineConfig({
  root,
  publicDir: '../../public',
  plugins: [react(), tailwind()],
  build: { outDir: '../../dist-harness', emptyOutDir: true },
});
