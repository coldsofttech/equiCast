import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { App } from './App.jsx';
import { ErrorBoundary } from './shared/components/ErrorBoundary/ErrorBoundary.jsx';
import { installGlobalHandlers } from './logs/logger.js';
import './styles/base.css';
import './styles/controls.css';
import './styles/layout.css';
import './styles/forms.css';
import './styles/cards.css';
import './styles/animations.css';
import './styles/reveal.css';

installGlobalHandlers();
const root = document.getElementById('root');
if (root) {
  createRoot(root).render(
    <StrictMode>
      <ErrorBoundary>
        <App />
      </ErrorBoundary>
    </StrictMode>,
  );
}
