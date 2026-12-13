import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import * as accounts from '../../../../api/accounts/index.js';
import { AccountSelect } from './AccountSelect.jsx';
import { PeriodSwitch } from './PeriodSwitch.jsx';

vi.mock('../../../../api/accounts/index.js');

it('chooses a period and an account', async () => {
  accounts.listAccounts.mockResolvedValue([
    { id: 1, name: 'ISA' },
    { id: 2, name: 'GIA' },
  ]);
  const onPeriod = vi.fn();
  const onAccount = vi.fn();
  const { container } = render(
    <>
      <PeriodSwitch value="day" onChange={onPeriod} />
      <AccountSelect value="" onChange={onAccount} />
    </>,
  );
  await userEvent.selectOptions(await screen.findByRole('combobox'), 'GIA');
  await userEvent.click(screen.getByRole('button', { name: '1W' }));
  expect(onAccount).toHaveBeenCalledWith('2');
  expect(onPeriod).toHaveBeenCalledWith('1w');
  expect(await axe(container)).toHaveNoViolations();
});
