import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Built into ../static/radar and served by SafeLink at /radar
export default defineConfig({ plugins: [react()], base: '/radar/', build: { outDir: '../static/radar', emptyOutDir: true } });
