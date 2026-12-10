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
