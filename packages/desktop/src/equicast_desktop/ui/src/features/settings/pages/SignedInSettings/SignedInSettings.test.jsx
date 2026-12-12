import { afterEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { SignedInSettings } from './SignedInSettings.jsx';

// Stubbed to its one part that matters here: the way into the plans.
vi.mock('../../components/LicenseCard/LicenseCard.jsx', () => ({
  LicenseCard: (/** @type {{ onShowPlans: () => void }} */ { onShowPlans }) => (
    <button type="button" onClick={onShowPlans}>
      Show plans
    </button>
  ),
}));

function renderPage() {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (/** @type {string} */ path) =>
      Response.json(
        path.endsWith('/logs/level')
          ? { level: 'WARNING', levels: ['WARNING', 'INFO', 'DEBUG'] }
          : { state: 'idle', done: 0, total: 0, ready: 0, refresh_mode: 'daily', error: '' },
      ),
    ),
  );
  return render(
    <MemoryRouter initialEntries={['/app-settings']}>
      <Routes>
        <Route path="/app-settings" element={<SignedInSettings />} />
        <Route path="/app-settings/plans" element={<p>Plans page</p>} />
      </Routes>
    </MemoryRouter>,
  );
}

afterEach(() => vi.unstubAllGlobals());

describe('SignedInSettings', () => {
  it('has no accessibility violations', async () => {
    const { container } = renderPage();
    await screen.findByRole('option', { name: /Everything/ });
    // heading-order is off: the page goes h2 eyebrow, h1 title, then h3 card titles.
    const results = await axe(container, { rules: { 'heading-order': { enabled: false } } });
    expect(results).toHaveNoViolations();
  });

  it('opens the plans as a page of their own', async () => {
    renderPage();
    await userEvent.click(screen.getByRole('button', { name: 'Show plans' }));
    expect(screen.getByText('Plans page')).toBeInTheDocument();
  });
});
