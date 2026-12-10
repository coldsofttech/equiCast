import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ThemeMenu } from './ThemeMenu.jsx';

function setup(theme = 'dark') {
  const onChange = vi.fn();
  const view = render(<ThemeMenu theme={theme} onChange={onChange} className="button" />);
  return { ...view, onChange, user: userEvent.setup() };
}

describe('ThemeMenu', () => {
  it('names the current theme and marks it in the menu', async () => {
    const { user } = setup('system');

    await user.click(screen.getByRole('button', { name: 'Theme: System' }));

    expect(screen.getByRole('menuitemradio', { name: 'System' })).toBeChecked();
    expect(screen.getByRole('menuitemradio', { name: 'System' })).toHaveFocus();
  });

  it('chooses a theme with the keyboard and closes', async () => {
    const { user, onChange } = setup('dark');

    await user.click(screen.getByRole('button', { name: 'Theme: Dark' }));
    await user.keyboard('{ArrowDown}{Enter}');

    expect(onChange).toHaveBeenCalledWith('light');
    expect(screen.queryByRole('menu')).not.toBeInTheDocument();
  });

  it('closes on Escape and returns to the button', async () => {
    const { user } = setup();

    await user.click(screen.getByRole('button', { name: 'Theme: Dark' }));
    await user.keyboard('{Escape}');

    expect(screen.queryByRole('menu')).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Theme: Dark' })).toHaveFocus();
  });

  it('has no accessibility violations when open', async () => {
    const { user, container } = setup();

    await user.click(screen.getByRole('button', { name: 'Theme: Dark' }));

    expect(await axe(container)).toHaveNoViolations();
  });
});
