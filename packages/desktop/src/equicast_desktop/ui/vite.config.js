import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  // Cornea's content security policy forbids inline code, so nothing is inlined into the page.
  build: {
    assetsInlineLimit: 0,
    rolldownOptions: {
      output: {
        // Icons get their own assets/icons-*.js file, apart from the app code.
        codeSplitting: {
          groups: [{ name: 'icons', test: /node_modules[\\/]react-icons/ }],
        },
      },
    },
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['./vitest.setup.js'],
    include: ['src/**/*.test.{js,jsx}'],
  },
});
