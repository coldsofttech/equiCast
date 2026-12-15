import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { DelistedNotice } from './DelistedNotice.jsx';

function renderNotice(state) {
  return render(
    <MemoryRouter initialEntries={[{ pathname: '/accounts/1', state }]}>
      <DelistedNotice />
    </MemoryRouter>,
  );
}

describe('DelistedNotice', () => {
  it('names the holdings with no market data, with no accessibility violations', async () => {
    const { container } = renderNotice({ delisted: ['EA', 'RNO.L'] });
    expect(screen.getByText('2 holdings have no market data')).toBeInTheDocument();
    expect(screen.getByText(/EA, RNO\.L/)).toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('uses the singular for one holding', () => {
    renderNotice({ delisted: ['EA'] });
    expect(screen.getByText('1 holding has no market data')).toBeInTheDocument();
  });

  it('shows nothing when no holding is delisted', () => {
    renderNotice({ delisted: [] });
    expect(screen.queryByRole('status')).not.toBeInTheDocument();
  });

  it('goes away when dismissed', async () => {
    renderNotice({ delisted: ['EA'] });
    await userEvent.click(screen.getByRole('button', { name: 'Dismiss' }));
    expect(screen.queryByRole('status')).not.toBeInTheDocument();
  });
});
