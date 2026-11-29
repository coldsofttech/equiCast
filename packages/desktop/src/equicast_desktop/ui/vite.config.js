import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  // Cornea's content security policy forbids inline code, so nothing is inlined into the page.
  build: {
    assetsInlineLimit: 0,
    rolldownOptions: {
      output: {
        // Icons, the chart cards, the components, the pages and the API client each get their own assets/*.js file, apart from the app code.
        codeSplitting: {
          groups: [
            { name: 'icons', test: /node_modules[\\/]react-icons|src[\\/]icons[\\/]/ },
            { name: 'charts', test: /src[\\/]charts[\\/]/ },
            { name: 'components', test: /src[\\/]components[\\/]/ },
            { name: 'pages', test: /src[\\/]pages[\\/]/ },
            { name: 'api', test: /src[\\/]api[\\/]/ },
          ],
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
