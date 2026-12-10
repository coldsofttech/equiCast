import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { PasswordInput } from './PasswordInput.jsx';

describe('PasswordInput', () => {
  it('hides the password by default', () => {
    render(<PasswordInput aria-label="Password" />);
    expect(screen.getByLabelText('Password')).toHaveAttribute('type', 'password');
    expect(screen.getByRole('button', { name: 'Show password' })).toHaveAttribute(
      'aria-pressed',
      'false',
    );
  });

  it('reveals and hides the password when the button is clicked', async () => {
    render(<PasswordInput aria-label="Password" />);
    await userEvent.click(screen.getByRole('button', { name: 'Show password' }));
    expect(screen.getByLabelText('Password')).toHaveAttribute('type', 'text');
    const hide = screen.getByRole('button', { name: 'Hide password' });
    expect(hide).toHaveAttribute('aria-pressed', 'true');

    await userEvent.click(hide);
    expect(screen.getByLabelText('Password')).toHaveAttribute('type', 'password');
  });

  it('passes props through to the input', async () => {
    const onChange = vi.fn();
    render(
      <PasswordInput aria-label="Password" placeholder="Enter password" onChange={onChange} />,
    );
    const input = screen.getByLabelText('Password');
    expect(input).toHaveAttribute('placeholder', 'Enter password');
    await userEvent.type(input, 'abc');
    expect(onChange).toHaveBeenCalledTimes(3);
    expect(input).toHaveValue('abc');
  });

  it('keeps the type controlled by the reveal button', () => {
    render(<PasswordInput aria-label="Password" type="text" />);
    expect(screen.getByLabelText('Password')).toHaveAttribute('type', 'password');
  });

  it('has no accessibility violations', async () => {
    const { container } = render(<PasswordInput aria-label="Password" />);
    expect(await axe(container)).toHaveNoViolations();
  });
});
