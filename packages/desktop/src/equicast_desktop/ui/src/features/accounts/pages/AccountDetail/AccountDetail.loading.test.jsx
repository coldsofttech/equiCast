import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { AccountDetail } from './AccountDetail.jsx';

const api = vi.hoisted(() => ({ getAccount: vi.fn(), getAccountInfo: vi.fn() }));
// Whatever a test does not set up stays pending, so cards that load their own figures stay quiet.
vi.mock('../../../../api/accounts/index.js', async (importOriginal) => ({
  ...Object.fromEntries(
    Object.keys(await importOriginal()).map((name) => [name, () => new Promise(() => {})]),
  ),
  ...api,
}));
vi.mock('../../components/DetailSkeleton/DetailSkeleton.jsx', () => ({
  DetailSkeleton: ({ label }) => <div role="status">{label}</div>,
}));

const account = {
  id: 7,
  name: 'Main ISA',
  description: '',
  icon: '',
  account_type: 'ISA',
  vendor: 'Vanguard',
  holdings: [],
  pies: [],
};

const renderPage = () =>
  render(
    <MemoryRouter initialEntries={['/accounts/7']}>
      <Routes>
        <Route
          path="/accounts/:accountId"
          element={<AccountDetail user={{ id: 1, currency: 'GBP' }} />}
        />
      </Routes>
    </MemoryRouter>,
  );

beforeEach(() => {
  vi.resetAllMocks();
  api.getAccount.mockReturnValue(new Promise(() => {}));
  vi.stubGlobal(
    'IntersectionObserver',
    class {
      observe() {}
      disconnect() {}
    },
  );
});

describe('AccountDetail while loading', () => {
  it('shows a skeleton until the account details arrive', () => {
    api.getAccountInfo.mockReturnValue(new Promise(() => {}));
    renderPage();
    expect(screen.getByRole('status')).toHaveTextContent('Loading account…');
    expect(screen.queryByRole('heading', { name: 'Main ISA' })).not.toBeInTheDocument();
  });

  it('replaces the skeleton with the page, which fades in', async () => {
    api.getAccountInfo.mockResolvedValue(account);
    api.getAccount.mockReturnValue(new Promise(() => {}));
    renderPage();
    const heading = await screen.findByRole('heading', { name: 'Main ISA' });
    expect(screen.queryByText('Loading account…')).not.toBeInTheDocument();
    expect(heading.closest('section')).toHaveClass('profile-reveal');
  });
});
