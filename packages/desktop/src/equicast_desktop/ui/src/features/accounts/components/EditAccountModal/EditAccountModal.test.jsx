import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { updateAccount } from '../../../../api/accounts/index.js';
import { EditAccountModal } from './EditAccountModal.jsx';

vi.mock('../../../../api/accounts/index.js', () => ({ updateAccount: vi.fn() }));
vi.mock('../../../../shared/components/Spotlight/Spotlight.jsx', () => ({
  Spotlight: ({ open, label, children }) =>
    open ? <div aria-label={label}>{children}</div> : null,
}));
vi.mock('../AccountForm/AccountForm.jsx', () => ({
  AccountForm: ({ account, submitLabel, onSubmit }) => (
    <button type="button" onClick={() => onSubmit({ name: `${account.name}!` }).catch(() => {})}>
      {submitLabel}
    </button>
  ),
}));

const account = {
  id: 4,
  name: 'ISA',
  description: '',
  account_type: 'Stocks',
  vendor: '',
  icon: null,
};

beforeEach(() => {
  vi.mocked(updateAccount).mockReset();
});

describe('EditAccountModal', () => {
  it('saves the details, hands over the updated account and closes', async () => {
    vi.mocked(updateAccount).mockResolvedValue(/** @type {any} */ ({ id: 4, name: 'ISA!' }));
    const onSaved = vi.fn();
    const onClose = vi.fn();
    render(<EditAccountModal open account={account} onClose={onClose} onSaved={onSaved} />);
    await userEvent.click(screen.getByRole('button', { name: 'Save changes' }));
    expect(updateAccount).toHaveBeenCalledWith(4, { name: 'ISA!' });
    expect(onSaved).toHaveBeenCalledWith({ id: 4, name: 'ISA!' });
    expect(onClose).toHaveBeenCalledOnce();
  });

  it('stays open and does not report a save that failed', async () => {
    vi.mocked(updateAccount).mockRejectedValue(new Error('nope'));
    const onSaved = vi.fn();
    const onClose = vi.fn();
    render(<EditAccountModal open account={account} onClose={onClose} onSaved={onSaved} />);
    await userEvent.click(screen.getByRole('button', { name: 'Save changes' }));
    expect(onSaved).not.toHaveBeenCalled();
    expect(onClose).not.toHaveBeenCalled();
  });

  it('shows nothing while closed', () => {
    render(<EditAccountModal open={false} account={account} onClose={vi.fn()} onSaved={vi.fn()} />);
    expect(screen.queryByRole('heading')).not.toBeInTheDocument();
  });
});
