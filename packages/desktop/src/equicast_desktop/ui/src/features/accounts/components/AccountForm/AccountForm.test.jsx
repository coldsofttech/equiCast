import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import config from '../../../../config/config.json';
import { AccountForm } from './AccountForm.jsx';

vi.mock('../../../../api/accounts/index.js', () => ({
  useAccountTypes: () => [
    { code: 'ISA', name: 'Individual Savings Account' },
    { code: 'SIPP', name: 'Self-Invested Personal Pension' },
  ],
}));

const account = {
  name: 'Main ISA',
  description: 'Long term',
  account_type: 'SIPP',
  vendor: 'Vanguard',
  icon: '',
};

function renderForm(props = {}) {
  const onSubmit = vi.fn(async () => {});
  const view = render(<AccountForm submitLabel="Save" onSubmit={onSubmit} {...props} />);
  return { ...view, onSubmit };
}

describe('AccountForm', () => {
  it('starts empty on the first account type and has no accessibility violations', async () => {
    const { container } = renderForm();
    expect(screen.getByRole('textbox', { name: /Name/ })).toHaveValue('');
    expect(screen.getByRole('combobox', { name: /Account type/ })).toHaveValue('ISA');
    expect(await axe(container)).toHaveNoViolations();
  });

  it('starts from the given account', () => {
    renderForm({ account });
    expect(screen.getByRole('textbox', { name: /Name/ })).toHaveValue('Main ISA');
    expect(screen.getByRole('textbox', { name: 'Description' })).toHaveValue('Long term');
    expect(screen.getByRole('combobox', { name: /Account type/ })).toHaveValue('SIPP');
    expect(screen.getByRole('textbox', { name: 'Vendor' })).toHaveValue('Vanguard');
  });

  it('limits the text fields to the configured lengths', () => {
    renderForm();
    expect(screen.getByRole('textbox', { name: /Name/ })).toHaveAttribute(
      'maxlength',
      String(config.accounts.nameMaxLength),
    );
    expect(screen.getByRole('textbox', { name: 'Description' })).toHaveAttribute(
      'maxlength',
      String(config.accounts.descriptionMaxLength),
    );
  });

  it('submits what was entered', async () => {
    const user = userEvent.setup();
    const { onSubmit } = renderForm();
    await user.type(screen.getByRole('textbox', { name: /Name/ }), 'Work pension');
    await user.type(screen.getByRole('textbox', { name: 'Description' }), 'Employer');
    await user.selectOptions(screen.getByRole('combobox', { name: /Account type/ }), 'SIPP');
    await user.type(screen.getByRole('textbox', { name: 'Vendor' }), 'Aviva');
    await user.click(screen.getByRole('button', { name: 'Save' }));
    expect(onSubmit).toHaveBeenCalledWith({
      name: 'Work pension',
      description: 'Employer',
      account_type: 'SIPP',
      vendor: 'Aviva',
      icon: null,
    });
  });

  it('does not submit without a name', async () => {
    const user = userEvent.setup();
    const { onSubmit } = renderForm();
    await user.click(screen.getByRole('button', { name: 'Save' }));
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it('shows a failed save and lets the user try again', async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn().mockRejectedValueOnce(new Error('Name already used'));
    renderForm({ account, onSubmit });
    await user.click(screen.getByRole('button', { name: 'Save' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Name already used');
    expect(screen.getByRole('button', { name: 'Save' })).toBeEnabled();
  });

  it('shows a non-Error rejection as text', async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn().mockRejectedValueOnce('offline');
    renderForm({ account, onSubmit });
    await user.click(screen.getByRole('button', { name: 'Save' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('offline');
  });
});
