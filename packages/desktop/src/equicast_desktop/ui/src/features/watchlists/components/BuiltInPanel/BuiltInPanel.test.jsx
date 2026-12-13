import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import * as api from '../../../../api/watchlists/index.js';
import { BuiltInPanel } from './BuiltInPanel.jsx';

vi.mock('../../../../api/watchlists/index.js');

it('shows the holdings with nothing to move or remove', async () => {
  api.getBuiltInQuotes.mockResolvedValue([{ symbol: 'AAPL', name: 'Apple', price: 1 }]);
  const { container } = render(
    <MemoryRouter>
      <BuiltInPanel builtIn="holdings" />
    </MemoryRouter>,
  );
  expect(await screen.findByText('Apple')).toBeInTheDocument();
  expect(api.getBuiltInQuotes).toHaveBeenCalledWith('holdings');
  expect(screen.queryByRole('button', { name: /Move|Remove/ })).not.toBeInTheDocument();
  expect(await axe(container)).toHaveNoViolations();
});

it('shows a locked Pro list without reading its contents', async () => {
  const { container } = render(
    <MemoryRouter>
      <BuiltInPanel
        builtIn="ex-dividend"
        entry={{ key: 'ex-dividend', item_count: null, limit: null, pro_locked: true }}
      />
    </MemoryRouter>,
  );
  expect(screen.getByText(/Available with Pro/)).toBeInTheDocument();
  expect(api.getBuiltInQuotes).not.toHaveBeenCalledWith('ex-dividend');
  expect(await axe(container)).toHaveNoViolations();
});
