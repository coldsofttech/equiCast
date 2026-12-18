import { describe, expect, it, vi } from 'vitest';
import userEvent from '@testing-library/user-event';
import { render, screen } from '@testing-library/react';
import { axe } from 'vitest-axe';
import config from '../../../../config/config.js';
import { DashboardCard } from './DashboardCard.jsx';

describe('DashboardCard', () => {
  it('offers every account sort and reports the choice', async () => {
    const onChange = vi.fn();
    render(
      <DashboardCard
        accountSort="value"
        goalSort={config.dashboard.goalSorts[0][0]}
        onAccountSort={onChange}
        onGoalSort={() => {}}
      />,
    );
    expect(screen.getAllByRole('option')).toHaveLength(
      config.dashboard.accountSorts.length + config.dashboard.goalSorts.length,
    );
    await userEvent.selectOptions(screen.getByLabelText('Show accounts by'), 'profit');
    expect(onChange).toHaveBeenCalled();
    expect(screen.getByRole('option', { name: 'Top total value' })).toBeInTheDocument();
  });

  it('has no accessibility violations', async () => {
    const { container } = render(
      <DashboardCard
        accountSort="value"
        goalSort={config.dashboard.goalSorts[0][0]}
        onAccountSort={() => {}}
        onGoalSort={() => {}}
      />,
    );
    expect(await axe(container)).toHaveNoViolations();
  });
});
