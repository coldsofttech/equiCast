import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

// Names of the code-splitting groups below; each one is written into its own assets/<name>/ folder.
const GROUPS = [
  'icons',
  'vendor',
  'charts',
  'components',
  'shared',
  'pages',
  'api',
  'logs',
  'hooks',
  'utils',
];

// Stylesheets written next to their group's script, in assets/<group>/.
const STYLE_FOLDERS = ['icons.css', 'charts.css', 'shared.css'];

// Names of the feature groups; each one's script and stylesheet are written into assets/features/<name>/.
const FEATURES = ['accounts', 'auth', 'dashboard', 'holdings', 'profile', 'screener', 'settings'];

export default defineConfig({
  plugins: [react()],
  // Cornea's content security policy forbids inline code, so nothing is inlined into the page.
  build: {
    assetsInlineLimit: 0,
    rolldownOptions: {
      output: {
        chunkFileNames: (chunk) => {
          if (GROUPS.includes(chunk.name)) return `assets/${chunk.name}/[name]-[hash].js`;
          if (FEATURES.includes(chunk.name))
            return `assets/features/${chunk.name}/[name]-[hash].js`;
          return 'assets/[name]-[hash].js';
        },
        // The group and feature stylesheets sit beside their scripts; every other asset stays flat in assets/.
        assetFileNames: (asset) => {
          const style = asset.names?.find((name) => name.endsWith('.css'))?.replace(/\.css$/, '');
          if (style && STYLE_FOLDERS.includes(`${style}.css`))
            return `assets/${style}/[name]-[hash][extname]`;
          if (style && FEATURES.includes(style))
            return `assets/features/${style}/[name]-[hash][extname]`;
          return 'assets/[name]-[hash][extname]';
        },
        // Third-party packages (apart from the icon library) go into assets/vendor/vendor-*.js.
        // Icons, the chart cards, the components, the shared components, the pages, the API client, the logger, the shared hooks and the shared helpers each get their own assets/<group>/*.js file, apart from the app code.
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
            { name: 'holdings', test: /src[\\/]features[\\/]holdings[\\/](?!.*\.test\.)/ },
            { name: 'profile', test: /src[\\/]features[\\/]profile[\\/](?!.*\.test\.)/ },
            { name: 'screener', test: /src[\\/]features[\\/]screener[\\/](?!.*\.test\.)/ },
            { name: 'settings', test: /src[\\/]features[\\/]settings[\\/](?!.*\.test\.)/ },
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
