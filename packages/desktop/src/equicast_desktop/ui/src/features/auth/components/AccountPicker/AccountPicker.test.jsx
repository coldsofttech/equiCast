import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { AccountPicker } from './AccountPicker.jsx';

const props = { accounts: ['ada', 'bob'], pictures: { bob: 'bob.png' }, username: 'ada' };

describe('AccountPicker', () => {
  it('shows a tile per account and marks the chosen one', () => {
    render(<AccountPicker {...props} onPick={() => {}} />);
    expect(screen.getByRole('button', { name: /ada/ })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('button', { name: /bob/ })).toHaveAttribute('aria-pressed', 'false');
  });

  it('uses the initial when there is no picture', () => {
    render(<AccountPicker {...props} onPick={() => {}} />);
    expect(screen.getByRole('button', { name: /ada/ })).toHaveTextContent('Aada');
  });

  it('picks an account', async () => {
    const onPick = vi.fn();
    render(<AccountPicker {...props} onPick={onPick} />);
    await userEvent.click(screen.getByRole('button', { name: /bob/ }));
    expect(onPick).toHaveBeenCalledWith('bob');
  });

  it('has no accessibility violations', async () => {
    const { container } = render(<AccountPicker {...props} onPick={() => {}} />);
    expect(await axe(container)).toHaveNoViolations();
  });
});
