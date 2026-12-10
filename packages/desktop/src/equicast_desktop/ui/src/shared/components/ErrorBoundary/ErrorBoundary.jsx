import { Component } from 'react';
import { logger } from '../../../logs/logger.js';

/** Logs an error thrown while rendering and shows a plain message instead of a blank page. */
export class ErrorBoundary extends Component {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  /** @param {Error} error */
  componentDidCatch(error) {
    logger.error(error.message || 'A page failed to render', {
      source: 'ErrorBoundary',
      error,
    });
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <main className="page">
        <section className="profile" role="alert">
          <h1 className="page-title">Something went wrong</h1>
          <p className="muted">The problem has been written to the log.</p>
          <button type="button" className="profile-button" onClick={() => window.location.reload()}>
            Reload
          </button>
        </section>
      </main>
    );
  }
}
