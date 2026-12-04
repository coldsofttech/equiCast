import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  // Cornea's content security policy forbids inline code, so nothing is inlined into the page.
  build: {
    assetsInlineLimit: 0,
    rolldownOptions: {
      output: {
        // Icons, the chart cards, the components, the pages, the API client, the logger, the shared hooks and the shared helpers each get their own assets/*.js file, apart from the app code.
        codeSplitting: {
          groups: [
            { name: 'icons', test: /node_modules[\\/]react-icons|src[\\/]icons[\\/](?!.*\.test\.)/ },
            { name: 'charts', test: /src[\\/]charts[\\/](?!.*\.test\.)/ },
            { name: 'components', test: /src[\\/]features[\\/]components[\\/]/ },
            { name: 'pages', test: /src[\\/]features[\\/]pages[\\/]/ },
            { name: 'api', priority: 10, test: /src[\\/]api[\\/](?!.*\.test\.)/ },
            { name: 'logs', priority: 10, test: /src[\\/]logs[\\/](?!.*\.test\.)/ },
            { name: 'hooks', priority: 10, test: /src[\\/]hooks[\\/](?!.*\.test\.)/ },
            { name: 'utils', priority: 10, test: /src[\\/]utils[\\/](?!.*\.test\.)/ },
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
