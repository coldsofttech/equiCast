import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

// Names of the feature groups; each one's script and stylesheet are written into assets/features/.
const FEATURES = [
  'accounts',
  'auth',
  'dashboard',
  'goals',
  'holdings',
  'profile',
  'screener',
  'settings',
  'watchlists',
];

export default defineConfig({
  plugins: [react()],
  // Cornea's content security policy forbids inline code, so nothing is inlined into the page.
  build: {
    assetsInlineLimit: 0,
    rolldownOptions: {
      output: {
        // Features' scripts and stylesheets go into assets/features/; everything else stays flat in assets/.
        chunkFileNames: (chunk) =>
          FEATURES.includes(chunk.name)
            ? 'assets/features/[name]-[hash].js'
            : 'assets/[name]-[hash].js',
        assetFileNames: (asset) => {
          const style = asset.names?.find((name) => name.endsWith('.css'))?.replace(/\.css$/, '');
          return style && FEATURES.includes(style)
            ? 'assets/features/[name]-[hash][extname]'
            : 'assets/[name]-[hash][extname]';
        },
        // Third-party packages (apart from the icon library) go into assets/vendor-*.js.
        // Icons, the chart cards, the components, the shared components, the pages, the API client, the logger, the shared hooks and the shared helpers each get their own assets/<group>-*.js file, apart from the app code.
        codeSplitting: {
          groups: [
            {
              name: 'icons',
              test: /node_modules[\\/]react-icons|src[\\/]icons[\\/](?!.*\.test\.)/,
            },
            { name: 'vendor', test: /node_modules[\\/]/ },
            { name: 'charts', test: /src[\\/]charts[\\/](?!.*\.test\.)/ },
            { name: 'components', test: /src[\\/]features[\\/]components[\\/]/ },
            { name: 'shared', priority: 10, test: /src[\\/]shared[\\/](?!.*\.test\.)/ },
            { name: 'accounts', test: /src[\\/]features[\\/]accounts[\\/](?!.*\.test\.)/ },
            { name: 'auth', test: /src[\\/]features[\\/]auth[\\/](?!.*\.test\.)/ },
            { name: 'dashboard', test: /src[\\/]features[\\/]dashboard[\\/](?!.*\.test\.)/ },
            { name: 'goals', test: /src[\\/]features[\\/]goals[\\/](?!.*\.test\.)/ },
            { name: 'holdings', test: /src[\\/]features[\\/]holdings[\\/](?!.*\.test\.)/ },
            { name: 'profile', test: /src[\\/]features[\\/]profile[\\/](?!.*\.test\.)/ },
            { name: 'screener', test: /src[\\/]features[\\/]screener[\\/](?!.*\.test\.)/ },
            { name: 'settings', test: /src[\\/]features[\\/]settings[\\/](?!.*\.test\.)/ },
            { name: 'watchlists', test: /src[\\/]features[\\/]watchlists[\\/](?!.*\.test\.)/ },
            { name: 'pages', test: /src[\\/]features[\\/]pages[\\/]/ },
            { name: 'api', priority: 10, test: /src[\\/]api[\\/](?!.*\.test\.)/ },
            { name: 'logs', priority: 20, test: /src[\\/]logs[\\/](?!.*\.test\.)/ },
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
    reporters: ['default', ['html', { singleFile: true }]],
    outputFile: { html: 'test-report/index.html' },
    include: ['src/**/*.test.{js,jsx}'],
    coverage: {
      provider: 'v8',
      include: ['src/**/*.{js,jsx}'],
      exclude: ['src/**/*.test.{js,jsx}'],
      reporter: ['text', 'html', 'lcov'],
      thresholds: { lines: 80, functions: 80, branches: 80, statements: 80 },
    },
  },
});
