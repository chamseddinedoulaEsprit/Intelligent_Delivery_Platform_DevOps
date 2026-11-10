import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { viteSingleFile } from 'vite-plugin-singlefile';

// The build is a single HTML file (scripts, styles and fonts inlined): it opens offline by double-click,
// which is safer in a defense room without network.
export default defineConfig({
  plugins: [react(), viteSingleFile()],
  server: { port: 5173, open: true },
});
