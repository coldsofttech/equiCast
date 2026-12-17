import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { PieDetail } from './PieDetail.jsx';

const api = vi.hoisted(() => ({
  getAccount: vi.fn(),
  listHoldings: vi.fn(),
  listPieHoldings: vi.fn(),
  listPies: vi.fn(),
}));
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

const renderPage = () =>
  render(
    <MemoryRouter initialEntries={['/accounts/7/pies/3']}>
      <Routes>
        <Route
          path="/accounts/:accountId/pies/:pieId"
          element={<PieDetail user={{ id: 1, currency: 'GBP' }} />}
        />
      </Routes>
    </MemoryRouter>,
  );

beforeEach(() => {
  vi.resetAllMocks();
  vi.stubGlobal(
    'IntersectionObserver',
    class {
      observe() {}
      disconnect() {}
    },
  );
  api.getAccount.mockResolvedValue({ id: 7, name: 'Main ISA' });
  api.listHoldings.mockResolvedValue([]);
  api.listPieHoldings.mockResolvedValue([]);
});

describe('PieDetail while loading', () => {
  it('shows a skeleton until the pie arrives', () => {
    api.listPies.mockReturnValue(new Promise(() => {}));
    renderPage();
    expect(screen.getByRole('status')).toHaveTextContent('Loading pie…');
    expect(screen.queryByRole('heading', { name: 'Growth' })).not.toBeInTheDocument();
  });

  it('replaces the skeleton with the page, which fades in', async () => {
    api.listPies.mockResolvedValue([{ id: 3, name: 'Growth', description: '', icon: '' }]);
    renderPage();
    const heading = await screen.findByRole('heading', { name: 'Growth' });
    expect(screen.queryByText('Loading pie…')).not.toBeInTheDocument();
    expect(heading.closest('section')).toHaveClass('profile-reveal');
  });
});
