import { describe, expect, it, vi } from 'vitest';
import userEvent from '@testing-library/user-event';
import { render, screen } from '@testing-library/react';
import { axe } from 'vitest-axe';
import config from '../../../../config/config.js';
import { DashboardCard } from './DashboardCard.jsx';

describe('DashboardCard', () => {
  it('offers every account sort and reports the choice', async () => {
    const onChange = vi.fn();
    render(<DashboardCard accountSort="value" onChange={onChange} />);
    expect(screen.getAllByRole('option')).toHaveLength(config.dashboard.accountSorts.length);
    await userEvent.selectOptions(screen.getByLabelText('Show accounts by'), 'profit');
    expect(onChange).toHaveBeenCalled();
    expect(screen.getByRole('option', { name: 'Top total value' })).toBeInTheDocument();
  });

  it('has no accessibility violations', async () => {
    const { container } = render(<DashboardCard accountSort="value" onChange={() => {}} />);
    expect(await axe(container)).toHaveNoViolations();
  });
});
