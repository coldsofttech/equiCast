import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { PieDetail } from './PieDetail.jsx';

const api = vi.hoisted(() => ({
  getAccount: vi.fn(),
  listHoldings: vi.fn(),
  listPieHoldings: vi.fn(),
  listPies: vi.fn(),
  updatePie: vi.fn(),
}));
// Whatever a test does not set up stays pending, so cards that load their own figures stay quiet.
vi.mock('../../../../api/accounts/index.js', async (importOriginal) => ({
  ...Object.fromEntries(
    Object.keys(await importOriginal()).map((name) => [name, () => new Promise(() => {})]),
  ),
  ...api,
}));

const pie = { id: 3, name: 'Growth', description: 'Tech', icon: 'bs:BsBank' };

async function openModal() {
  const user = userEvent.setup();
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
  await user.click(await screen.findByRole('button', { name: 'Edit pie' }));
  return user;
}

describe('PieDetail editing the pie', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    vi.stubGlobal(
      'IntersectionObserver',
      class {
        observe() {}
        disconnect() {}
      },
    );
    api.listPies.mockResolvedValue([pie]);
    api.listPieHoldings.mockResolvedValue([]);
    api.listHoldings.mockResolvedValue([]);
    api.getAccount.mockResolvedValue({ id: 7, name: 'ISA' });
  });

  it('saves the new details and shows them at once', async () => {
    api.updatePie.mockResolvedValue({ ...pie, name: 'Income', description: '' });
    const user = await openModal();
    const name = screen.getByRole('textbox', { name: /Name/ });
    expect(name).toHaveValue('Growth');
    await user.clear(name);
    await user.type(name, 'Income');
    await user.clear(screen.getByRole('textbox', { name: 'Description' }));
    await user.click(screen.getByRole('button', { name: 'Save changes' }));
    expect(api.updatePie).toHaveBeenCalledWith(7, 3, {
      name: 'Income',
      description: '',
      icon: 'bs:BsBank',
    });
    expect(await screen.findByRole('heading', { name: 'Income' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Save changes' })).toBeNull();
  });

  it("keeps the modal open with the server's message when saving fails", async () => {
    api.updatePie.mockRejectedValue(new Error('pie already exists'));
    const user = await openModal();
    await user.click(screen.getByRole('button', { name: 'Save changes' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('pie already exists');
    expect(screen.getByRole('button', { name: 'Save changes' })).toBeEnabled();
    expect(screen.getByRole('heading', { name: 'Growth' })).toBeInTheDocument();
  });

  it('discards the changes when the modal is closed', async () => {
    const user = await openModal();
    await user.type(screen.getByRole('textbox', { name: /Name/ }), ' stocks');
    await user.keyboard('{Escape}');
    expect(api.updatePie).not.toHaveBeenCalled();
    await user.click(screen.getByRole('button', { name: 'Edit pie' }));
    expect(screen.getByRole('textbox', { name: /Name/ })).toHaveValue('Growth');
  });
});
