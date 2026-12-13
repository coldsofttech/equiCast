import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { LoginTabs } from './LoginTabs.jsx';

describe('LoginTabs', () => {
  it('marks the active tab', () => {
    render(<LoginTabs creating disabled={false} onChoose={() => {}} />);
    expect(screen.getByRole('tab', { name: 'Create account' })).toHaveAttribute(
      'aria-selected',
      'true',
    );
    expect(screen.getByRole('tab', { name: 'Sign in' })).toHaveAttribute('aria-selected', 'false');
  });

  it('chooses a mode', async () => {
    const onChoose = vi.fn();
    render(<LoginTabs creating={false} disabled={false} onChoose={onChoose} />);
    await userEvent.click(screen.getByRole('tab', { name: 'Create account' }));
    expect(onChoose).toHaveBeenCalledWith('create');
  });

  it('disables both tabs', () => {
    render(<LoginTabs creating={false} disabled onChoose={() => {}} />);
    screen.getAllByRole('tab').forEach((tab) => expect(tab).toBeDisabled());
  });

  it('has no accessibility violations', async () => {
    const { container } = render(
      <LoginTabs creating={false} disabled={false} onChoose={() => {}} />,
    );
    expect(await axe(container)).toHaveNoViolations();
  });
});
